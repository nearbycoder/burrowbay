"""Records Burrowbay's sound effects with ElevenLabs, picks the best takes and masters them to .ogg.

  ELEVENLABS_API_KEY=... uv run --python 3.12 --with numpy --with scipy --with librosa --with soundfile --with pyloudnorm \\
      --with torch --with transformers python art/audio/sfx.py [record|make|all] [ids]

`record` asks for takes of every id that has fewer than it needs (or, given ids, for a fresh set: old takes are kept and
the new ones added; odd takes use eleven_text_to_sound_v2, even ones v3, as neither is always better); `make` picks and masters; `all` (the default) does both. Takes live in build/sfx/<id>/ (git-ignored),
finished sounds in game/Assets/Resources/Audio/<id>.ogg, or <id>_1.. <id>_n for sounds with variations.
`check` re-reads every finished file and lists anything missing, too loud, in the wrong format or with a bumpy loop seam.

The best take is the one that sounds most like its description to CLAP (laion/larger_clap_general, a model that scores
how well audio matches text), after trimming, less a penalty for clipping, a second hit in a one-hit sound, or a bad
loop seam. build/sfx/report.json keeps every score. Sounds that ElevenLabs makes poorly (interface ticks, beeps,
pings) are synthesised with kit.py instead."""
import glob, json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from music import CEIL, limit, lufs, master, seam, true_peak, write_ogg

ROOT = os.path.dirname(os.path.dirname(HERE))
RAW, OUT = os.path.join(ROOT, 'build', 'sfx'), os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Audio')
SR = 44100
GAME = ', bright stylised seaside adventure video game sound effect, clean, close, no music, no voice'
VOX = ', stylised adventure video game sound effect, clean, close, no music, no words'          # a breath or grunt is fine
AMB = ', calm seamless video game ambience background, stereo, no music, no voice'

# id: (what to ask for, seconds to ask for, longest in the game, loudness, how many files, flags)
#   loudness: one-shots — loudest 50 ms in dBFS minus 5 (as in the last game); loops and ambiences — LUFS
#   flags: 1 = a single hit (cut before a second one), loop = mono loop, amb = stereo ambience loop (~55 s), vox = may breathe
SOUNDS = {
    # digging
    'dig_sand': ('shovel scoops into dry beach sand, one quick crunchy sandy scrape and pouring trickle', 1, .55, -16, 4, '1'),
    'dig_clay': ('tool gouges into wet dense clay, one thick squelchy chunk breaking off', 1, .55, -16, 4, '1'),
    'dig_loam': ('tool breaks into dark rooty soil, one crumbly crunch with snapping roots and pebbles', 1, .55, -16, 4, '1'),
    'dig_stone': ('tool chips hard rock, one crunchy stone crack with gravel falling', 1, .6, -15, 4, '1'),
    'dig_crystal': ('tool chips a large crystal, one glassy crack with tinkling crystal shards', 1, .7, -16, 4, '1'),
    'dig_metal': ('metal tool scrapes and clanks against an old brass plate, one gritty metallic scrape', 1, .6, -16, 4, '1'),
    'dig_flesh': ('spade sinks into soft warm mud, one soft muffled squelch, gentle, not gross', 1, .6, -17, 4, '1'),
    'toohard': ('tool bounces off unbreakable rock, sharp metal clank with a burst of sparks', 1, .7, -14, 3, '1'),
    'tool_whir_loop': ('small handheld electric dig-gun motor running at constant speed, steady whirring hum with light grit', 4, 4, -20, 1, 'loop'),
    'tool_spinup': ('handheld electric dig-gun motor spins up quickly from rest to full speed, rising whir', 1, .9, -18, 1, ''),
    'tool_spindown': ('handheld electric dig-gun motor winds down from full speed to a stop, falling whir', 1.2, 1.1, -19, 1, ''),
    'drill_loop': ('heavy auger drill boring steadily through rock, constant grinding rumble and churning', 4, 4, -19, 1, 'loop'),
    'lance_loop': ('thermal lance burning steadily, constant intense roaring hiss of superheated flame with crackle', 4, 4, -20, 1, 'loop'),
    'quake_hit': ('massive seismic pulse slams into rock, deep thumping boom with rumbling debris', 2.2, 2.0, -11, 1, ''),
    # pickups
    'ore_pop': ('small rock pops out of a wall and bounces on stone, one bright pop and tiny clatter', .7, .45, -17, 3, '1'),
    'ore_collect_common': ('small stone pebble sucked into a backpack, quick soft whoosh and a light clink', .7, .5, -20, 1, ''),
    'ore_collect_rare': ('shiny metal nugget collected, quick whoosh and a bright metallic ding', .9, .8, -19, 1, ''),
    'ore_collect_gem': ('precious gem collected, whoosh into a sparkling crystal chime', 1.3, 1.2, -18, 1, ''),
    'relic_found': ('ancient magical relic discovered, wondrous rising shimmer of harp, chimes and soft glow', 2.5, 2.4, -16, 1, ''),
    'journal_found': ('old paper journal page found, quick paper rustle then a gentle warm chime', 1.6, 1.5, -18, 1, ''),
    'chest_open_wood': ('small wooden crate pried open, wood creak and a thunk', 1.4, 1.3, -16, 1, ''),
    'chest_open_metal': ('heavy metal strongbox latch clicks and the lid swings open with a metallic creak', 1.5, 1.4, -16, 1, ''),
    'chest_open_ancient': ('ancient sealed vault pod unlocks, stone grinding, mechanical clicks, magical hum and a release of air', 2.5, 2.4, -15, 1, ''),
    'gull_bank_smash': ('ceramic piggy bank smashes, crisp shattering pottery and a burst of spilling coins', 1.6, 1.5, -14, 1, ''),
    'coins_small': ('a few coins jingle into a pouch', .7, .6, -20, 1, ''),
    'coins_big': ('large pile of gold coins pours out and cascades', 1.8, 1.7, -16, 1, ''),
    'cash_register': ('old brass cash register drawer opens with a ka-ching bell', 1.2, 1.1, -17, 1, ''),
    # player
    'step_sand': ('single footstep on soft dry beach sand, light crunch', .5, .32, -24, 4, '1'),
    'step_wood': ('single sneaker footstep on hollow wooden boardwalk planks, soft knock', .5, .3, -23, 4, '1'),
    'step_stone': ('single boot footstep on a hard rock cave floor, gritty tap', .5, .3, -23, 4, '1'),
    'step_crystal': ('single footstep on glass, light glassy crunch with a faint tinkle', .6, .45, -24, 3, '1'),
    'land_soft': ('person lands on soft sand after a small jump, soft thump with sand spray', .7, .5, -19, 1, '1'),
    'land_hard': ('person lands heavily on hard rock after a fall, heavy thud with gear rattle', .9, .7, -15, 1, '1'),
    'hurt': ('small painful bump, soft cartoon impact thump with a short muffled grunt', .6, .5, -16, 3, '1 vox'),
    'blackout': ('character faints, muffled heartbeat thump, ringing ears and a deep downward whoosh fading into silence', 3, 3, -16, 1, ''),
    'jump': ('quick jump, soft whoosh of cloth and a light push off the ground', .5, .35, -24, 1, '1'),
    'jetpack_loop': ('small jetpack thrusting steadily, constant rushing air with a warm rumbling burn', 4, 4, -20, 1, 'loop'),
    'jetpack_start': ('small jetpack ignites, quick pop and whoosh into thrust', 1, .9, -17, 1, ''),
    'jetpack_empty': ('small engine sputters and dies, coughing putter then silence', 1.4, 1.3, -18, 1, ''),
    'climb': ('climbing up rocks, one hand grab with a gritty scrape and a short cloth rustle', .7, .55, -22, 3, '1'),
    'ladder_place': ('rope ladder unrolling and dropping, wooden rungs clattering against each other', 1.6, 1.5, -18, 1, ''),
    'splash': ('person splashes into a pool of water', 1.2, 1.1, -16, 1, ''),
    'heartbeat_low': ('slow heavy heartbeat, muffled low thumps, steady constant tempo', 4, 4, -18, 1, 'loop'),
    # items
    'lamp_place': ('small metal lantern set down on a stone floor, one light metallic clink', 1, .9, -19, 1, ''),
    'flare_ignite': ('road flare struck and ignites, scratch and fizzing hiss', 1.5, 1.4, -17, 1, ''),
    'dynamite_fuse_loop': ('lit dynamite fuse burning, constant crackling sparkling sizzle', 3, 3, -21, 1, 'loop'),
    'explosion': ('dynamite explosion in an underground cave, big boom with rock debris falling', 2.5, 2.4, -10, 2, ''),
    'coolant_drink': ('fizzy soda can opened and gulped down, carbonated fizz, one big gulp and a refreshed sigh', 2, 1.9, -18, 1, 'vox'),
    'medkit': ('first aid kit opened, velcro rip, bandage wrap and a gentle healing chime', 1.5, 1.4, -18, 1, ''),
    'recall_whoosh': ('magical seashell teleport, swirling ocean whoosh rising into a bright shimmer', 2, 1.9, -16, 1, ''),
    'magnet_hum': ('powerful magnet switches on, rising electric hum and metal bits pulled in with clicks', 2, 1.9, -18, 1, ''),
    'sonar_ping': ('underwater sonar ping, one clear echoing ping', 2, 1.9, -17, 1, ''),
    'clam_lucky': ('magic clam opens, lucky sparkling twinkle and a soft pearl chime', 1.5, 1.4, -18, 1, ''),
    # world and interface
    'ui_open': ('menu panel opens, soft quick whoosh with a light wooden click', .6, .4, -23, 1, ''),
    'ui_close': ('menu panel closes, soft quick reverse whoosh with a light wooden thunk', .6, .4, -23, 1, ''),
    'ui_deny': ('two short low muted wooden knocks meaning no, gentle error', .6, .45, -21, 1, ''),
    'buy_upgrade': ('upgrade bought, mechanical ratchet clicks and a bright satisfying ding with coins', 1.5, 1.4, -17, 1, ''),
    'buy_item': ('item bought, quick coin clink and a paper bag rustle', .8, .7, -19, 1, ''),
    'levelup': ('level up, bright rising marimba and chime flourish', 1.6, 1.5, -16, 1, ''),
    'bounty_complete': ('task complete, rubber stamp thump on paper and a cheerful bell ring', 1.4, 1.3, -17, 1, ''),
    'museum_donate': ('relic placed into a museum glass display case, soft velvet thud, glass case closes and a gentle chime', 1.6, 1.5, -18, 1, ''),
    'forge_hiss': ('red hot metal quenched in water, loud steam hiss', 1.6, 1.5, -17, 1, ''),
    'forge_hammer': ('blacksmith hammer strikes hot iron on an anvil, one ringing clang', 1, .9, -14, 3, '1'),
    'forge_done_ding': ('small brass bell dings twice, job done', 1, .95, -18, 1, ''),
    'lift_start': ('old wooden mine elevator lurches into motion, clunk of gears and rattling chains', 1.8, 1.7, -16, 1, ''),
    'lift_loop': ('old wooden mine elevator moving steadily, rattling chains, creaking timber and humming winch motor', 4, 4, -21, 1, 'loop'),
    'lift_stop': ('old wooden mine elevator stops with a heavy clunk and a chain rattle', 1.5, 1.4, -16, 1, ''),
    'gate_rumble': ('enormous stone seal starts to shake, deep rumbling with grinding stone and trickling dust', 4, 4, -15, 1, ''),
    'gate_open': ('giant ancient round stone gate grinds open, deep rumble, mechanisms unlocking and a magical resonant boom', 6, 6, -13, 1, ''),
    'sigil_place': ('carved stone sigil slotted into a socket, heavy stone click and a magical resonant hum', 1.8, 1.7, -16, 1, ''),
    'bag_full': ('stuffed backpack thump with a dull wooden bonk, no more room', .8, .6, -19, 1, ''),
    'phone_ring': ('magic seashell telephone ringing, bubbly underwater trill ring, twice', 2.5, 2.4, -17, 1, ''),
    'phone_hangup': ('seashell phone hung up, hollow shell clack and a small bubble pop', .7, .6, -19, 1, ''),
    'cave_in_rumble': ('cave-in, deep rumble with rocks and gravel crashing down', 3.5, 3.4, -13, 1, ''),
    'lava_bubble_loop': ('thick molten lava bubbling and blooping steadily', 5, 5, -21, 1, 'loop'),
    'steam_vent': ('steam vent bursts, loud pressurised steam hiss fading out', 2.5, 2.4, -16, 1, ''),
    'gas_hiss': ('toxic gas pocket leaking, steady sinister hissing', 2, 1.9, -19, 1, ''),
    'water_drip': ('one water droplet drips into a small cave puddle, with echo', 1, .9, -21, 3, '1'),
    'gull': ('one seagull call', 1.2, 1.1, -18, 3, ''),
    'wave_wash': ('ocean wave washes up onto a sandy beach and slides back', 4, 4, -18, 2, ''),
    # ambiences: stereo, two 30-second takes joined into one ~55-second loop
    'amb_beach': ('sunny beach, gentle waves lapping, distant seagulls, faint distant boardwalk crowd', 30, 0, -24, 1, 'amb'),
    'amb_town': ('small seaside boardwalk town, relaxed distant chatter, wooden wind chimes, light sea breeze, gulls far away', 30, 0, -25, 1, 'amb'),
    'amb_s1': ('shallow sandy tunnel underground, soft trickling sand, quiet air, muffled waves far above', 30, 0, -28, 1, 'amb'),
    'amb_s2': ('damp clay cave, slow water drips, quiet earthy room tone', 30, 0, -28, 1, 'amb'),
    'amb_s3': ('dark underground soil cave, creaking roots and old timbers, faint dripping', 30, 0, -28, 1, 'amb'),
    'amb_s4': ('ancient limestone fossil cave, airy hollow echoes, soft distant trickling water', 30, 0, -28, 1, 'amb'),
    'amb_s5': ('volcanic cave, deep roaring vents, low rumble, crackling heat and bubbling lava', 30, 0, -25, 1, 'amb'),
    'amb_s6': ('huge glowing mushroom cavern, soft magical hum, gentle water drips, airy echoes', 30, 0, -27, 1, 'amb'),
    'amb_s7': ('shipwreck buried in a wet cave, creaking wooden hulls, sloshing water, distant groaning timber', 30, 0, -26, 1, 'amb'),
    'amb_s8': ('crystal cave, faint glassy chimes ringing in a cold wind, icy echoes', 30, 0, -27, 1, 'amb'),
    'amb_s9': ('inside an ancient giant machine, slow ticking clockwork, distant clanks and soft steam hisses', 30, 0, -26, 1, 'amb'),
    'amb_s10': ('inside a giant living creature, slow deep heartbeat, soft slow breathing, warm low hum', 30, 0, -25, 1, 'amb'),
}
# made with kit.py: id -> (files, description)
SYNTH = {'ui_click': (1, 'crisp shell-tap click'), 'ui_hover': (1, 'very soft tick'), 'ui_tab': (1, 'two-tone wooden tick'),
         'heat_warning': (1, 'two-tone alarm beep, loops every 0.8 s'), 'radar_ping_near': (1, 'bright high ping'),
         'radar_ping_far': (1, 'soft low ping with echo')}


def takes_needed(name):
    n, flags = SOUNDS[name][4], SOUNDS[name][5]
    return 3 if 'amb' in flags else n + 2 if n > 1 else 3


def files(name):
    n = SOUNDS[name][4] if name in SOUNDS else SYNTH[name][0]
    return [name] if n == 1 else [f'{name}_{i}' for i in range(1, n + 1)]


# ---------------------------------------------------------------- recording

def suffix(flags): return AMB if 'amb' in flags else VOX if 'vox' in flags else GAME


def record(name, k):
    text, secs, _, _, _, flags = SOUNDS[name]
    body = dict(text=text + suffix(flags), duration_seconds=secs, prompt_influence=.55 if 'amb' not in flags else .45,
                model_id=os.environ.get('SFX_MODEL', ('eleven_text_to_sound_v2', 'eleven_text_to_sound_v3')[k % 2 == 0]), loop=bool({'loop', 'amb'} & set(flags.split())))
    path = f'{RAW}/{name}/{k}.mp3'; os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(4):
        q = urllib.request.Request('https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_192', json.dumps(body).encode(),
                                   {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(q, timeout=300) as r: open(path, 'wb').write(r.read())
            return f'{name}/{k}'
        except urllib.error.HTTPError as e:
            err = f'{e.code} {e.read()[:200]}'
            if e.code not in (429, 500, 502, 503): break
        except Exception as e: err = repr(e)
        time.sleep(5 + 10 * attempt)
    return f'{name}/{k}: FAILED {err}'


def record_missing(names, fresh):
    jobs = []
    for n in names:
        if n not in SOUNDS: continue
        have = sorted(int(os.path.basename(p)[:-4]) for p in glob.glob(f'{RAW}/{n}/*.mp3'))
        want = takes_needed(n) if fresh else max(0, takes_needed(n) - len(have))
        top = max(have, default=0)
        jobs += [(n, top + i + 1) for i in range(want)]
    print(f'{len(jobs)} takes to record', flush=True)
    with ThreadPoolExecutor(int(os.environ.get('JOBS', 2))) as e:
        for r in e.map(lambda j: record(*j), jobs):
            if 'FAILED' in r: print(r, flush=True)


# ---------------------------------------------------------------- shaping one take

def load(path, mono=True):
    import librosa
    y = librosa.load(path, sr=SR, mono=False)[0]
    y = np.atleast_2d(y)
    return y.mean(0) if mono else (y if y.shape[0] == 2 else np.vstack([y, y]))


def hp(y, f=35):
    from scipy.signal import butter, sosfiltfilt
    return sosfiltfilt(butter(2, f, 'high', fs=SR, output='sos'), y, axis=-1)


def shape_oneshot(y, longest, single):
    """Trim the silence in front, cut before a second hit, end where it has died away, fade the tail; returns (audio, hits).
    Works on a 5 ms loudness envelope, so one sharp transient does not make the rest of the sound look like silence."""
    y = hp(y); h = int(.005 * SR)
    def rms(z): return np.sqrt(np.convolve(z ** 2, np.ones(h) / h, 'same')) + 1e-9
    e = rms(y); a = max(0, int(np.argmax(e > e.max() * 10 ** (-26 / 20))) - h); y = y[a:]; e = e[a:]
    hits = 1
    if single:      # a fresh rise to 70 % of the first hit, after it has fallen below 30 %, at least 0.2 s in
        first = e[:int(.15 * SR)].max(); low = False
        for i in range(0, len(e), h):
            if e[i] < first * .3 and i > int(.05 * SR): low = True
            if low and e[i] > first * .7:
                hits += 1
                if i > int(.2 * SR): y = y[:i - 2 * h]; e = e[:len(y)]
                break
    y = y[:int(longest * SR)]; e = e[:len(y)]
    alive = np.where(e > e.max() * 10 ** (-45 / 20))[0]; y = y[:alive[-1] + h].copy()
    k = min(len(y) // 3, int(SR * .25)); y[-k:] *= np.linspace(1, 0, k) ** 1.6
    n0 = int(.002 * SR); y[:n0] *= np.linspace(0, 1, n0)
    return y, hits


def norm_oneshot(y, db):
    w = int(SR * .05); loud = np.sqrt(np.convolve(y ** 2, np.ones(w) / w, 'same').max()) + 1e-9
    y = y * (10 ** ((db + 5) / 20) / loud)
    if np.abs(y).max() > CEIL: y = limit(y, SR, CEIL)[0]
    return y


def loopify(y, fade=.2):
    """Crossfade the end into the start (equal power), so the file loops even where the take's own loop is rough."""
    n = int(fade * SR); y = np.atleast_2d(y); out = y[:, :-n].copy(); w = np.linspace(0, 1, n)
    out[:, :n] = y[:, :n] * np.sqrt(w) + y[:, -n:] * np.sqrt(1 - w)
    return out


def join_amb(a, b, fade=2.5):
    """Two stereo takes into one long loop: a crossfades into b, and b's end crossfades into a's start."""
    n = int(fade * SR); w = np.linspace(0, 1, n)
    mid = a[:, -n:] * np.sqrt(1 - w) + b[:, :n] * np.sqrt(w)
    y = np.concatenate([a[:, :-n], mid, b[:, n:]], 1)
    return loopify(y, fade)


# ---------------------------------------------------------------- scoring

class Judge:
    def __init__(self):
        import torch
        from transformers import ClapModel, ClapProcessor
        self.torch = torch
        self.m = ClapModel.from_pretrained('laion/larger_clap_general').eval(); self.p = ClapProcessor.from_pretrained('laion/larger_clap_general')

    def __call__(self, text, clips):
        import librosa
        clips = [librosa.resample(np.atleast_2d(c).mean(0).astype(np.float32), orig_sr=SR, target_sr=48000) for c in clips]
        with self.torch.no_grad():
            t = self.m.get_text_features(**self.p(text=[text], return_tensors='pt', padding=True))
            a = self.m.get_audio_features(**self.p(audio=clips, sampling_rate=48000, return_tensors='pt', padding=True))
        t = getattr(t, 'pooler_output', t); a = getattr(a, 'pooler_output', a)
        t = t / t.norm(dim=-1, keepdim=True); a = a / a.norm(dim=-1, keepdim=True)
        return (a @ t.T)[:, 0].tolist()


def make(name, judge, report):
    if name in SYNTH:
        for f, y in synth(name).items():
            write_ogg(f'{OUT}/{f}.ogg', y, SR, .5)
        report[name] = dict(source='kit.py')
        return f'{name}: synthesised'
    text, _, longest, db, n, flags = SOUNDS[name]; flags = flags.split()
    paths = sorted(glob.glob(f'{RAW}/{name}/*.mp3'), key=lambda p: int(os.path.basename(p)[:-4]))
    if not paths: return f'{name}: NO TAKES'
    cands = []
    for p in paths:
        try: raw = load(p, mono='amb' not in flags)
        except Exception as e: print(f'{p}: {e}'); continue
        clip = float(np.mean(np.abs(raw) > .995))
        if 'amb' in flags: y, hits = hp(raw), 1
        elif 'loop' in flags: y, hits = loopify(hp(raw))[0], 1
        else: y, hits = shape_oneshot(raw, longest, '1' in flags)
        cands.append(dict(take=os.path.basename(p), y=y, hits=hits, clip=clip))
    sims = judge(text, [c['y'] for c in cands])
    for c, s in zip(cands, sims):
        short = 'loop' not in flags and 'amb' not in flags and c['y'].shape[-1] < .4 * longest * SR
        pen = (.04 if c['hits'] > 1 else 0) + min(.1, c['clip'] * 20) + (.06 if short else 0)
        if 'loop' in flags or 'amb' in flags:
            j, fl = seam(c['y'], SR); c['seam'] = round(fl); pen += .002 * max(0, fl - 90) + .02 * max(0, j - 1)
        c['clap'] = round(s, 3); c['score'] = round(s - pen, 3)
    cands.sort(key=lambda c: -c['score'])
    report[name] = dict(text=text, takes=[{k: v for k, v in c.items() if k != 'y'} for c in cands])
    for old in glob.glob(f'{OUT}/{name}.ogg') + glob.glob(f'{OUT}/{name}_[0-9].ogg'): os.remove(old)
    if 'amb' in flags:
        a, b = cands[0]['y'], cands[1]['y'] if len(cands) > 1 else cands[0]['y']
        y = master(join_amb(a, b), SR, db, circular=True)
        write_ogg(f'{OUT}/{name}.ogg', y, SR, .5)
        report[name]['chosen'] = [cands[0]['take'], cands[min(1, len(cands) - 1)]['take']]
        return f'{name}: {y.shape[1] / SR:.1f}s stereo loop from {report[name]["chosen"]}, clap {cands[0]["clap"]}'
    out = []
    for f, c in zip(files(name), cands[:n]):
        y = master(c['y'], SR, db, circular=True)[0] if 'loop' in flags else norm_oneshot(c['y'], db)
        write_ogg(f'{OUT}/{f}.ogg', y, SR, .5); out.append(f'{f} {len(y) / SR:.2f}s ({c["take"]} {c["clap"]})')
    report[name]['chosen'] = [c['take'] for c in cands[:n]]
    if len(cands) < n: out.append(f'ONLY {len(cands)} OF {n}')
    return f'{name}: ' + ', '.join(out)


# ---------------------------------------------------------------- synthesised interface sounds

def synth(name):
    from kit import bp, dec, env, hp as khp, lp, mix, at, noise, norm, rev, t
    def ping(f, d, k): x = t(d); return (np.sin(2 * np.pi * f * x) + .25 * np.sin(2 * np.pi * f * 2.01 * x) * np.exp(-x * k * 2)) * np.exp(-x * k) * env(d, .002, .05)
    def tick(f, d=.035, k=140): x = t(d); return (np.sin(2 * np.pi * f * x) * dec(d, k) + .4 * bp(noise(d), f * .8, min(f * 3, 15000)) * dec(d, k * 1.6)) * env(d, .0005, .01)
    if name == 'ui_click': y = mix(tick(2100, .05, 110), at(tick(3300, .03, 180) * .5, .006)); return {name: norm(rev(y, .25, .12), .6)}
    if name == 'ui_hover': return {name: norm(tick(2600, .03, 200), .22)}
    if name == 'ui_tab': y = mix(tick(1500, .05, 90), at(tick(2250, .05, 90) * .8, .045)); return {name: norm(rev(y, .25, .1), .5)}
    if name == 'heat_warning':     # 0.8 s cycle: two beeps then a rest, so it loops on its own
        def beep(f): x = t(.13); return (np.sign(np.sin(2 * np.pi * f * x)) * .35 + np.sin(2 * np.pi * f * x)) * env(.13, .004, .02)
        y = np.zeros(int(.8 * SR)); b1, b2 = lp(beep(1320), 5000), lp(beep(990), 5000)
        y[:len(b1)] += b1; o = int(.18 * SR); y[o:o + len(b2)] += b2
        return {name: norm(y, .55)}
    if name == 'radar_ping_near': y = mix(ping(1760, .5, 9), at(ping(2637, .4, 12) * .35, .0)); return {name: norm(rev(y, .5, .2), .6)}
    if name == 'radar_ping_far':
        y = ping(880, .9, 6); y = mix(y, at(y * .35, .22), at(y * .15, .44)); return {name: norm(lp(rev(y, .9, .3), 3500), .45)}


def check():
    """Re-read every finished file: format, length, true peak, loudness and, for loops, the seam."""
    import soundfile as sf
    bad = []
    for name in list(SOUNDS) + list(SYNTH):
        flags = SOUNDS[name][5].split() if name in SOUNDS else []
        for f in files(name):
            p = f'{OUT}/{f}.ogg'
            if not os.path.exists(p): bad.append(f'{f}: MISSING'); continue
            y, sr = sf.read(p, always_2d=True); y = y.T
            tp = 20 * np.log10(true_peak(y, sr) + 1e-12)
            row = f'{f:22} {y.shape[1] / sr:6.2f}s {y.shape[0]}ch {sr}  peak {tp:5.1f} dBTP  {lufs(y, sr):6.1f} LUFS'
            if 'loop' in flags or 'amb' in flags or name == 'heat_warning':
                j, pc = seam(y, sr); row += f'  seam jump {j:.2f} change pct {pc:.0f}'
                if j > 1.5: bad.append(row)          # a click; the change percentile is shown for reference
            if tp > -1 or sr != SR or y.shape[0] != (2 if 'amb' in flags else 1): bad.append(row)
            print(row)
    print('PROBLEMS:\n' + '\n'.join(bad) if bad else 'all files present and within limits')


# ---------------------------------------------------------------- main

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('record', 'make', 'all', 'check') else 'all'
    names = [a for a in sys.argv[1:] if a not in ('record', 'make', 'all', 'check')]
    if cmd == 'check': check(); sys.exit()
    every = list(SOUNDS) + list(SYNTH)
    if cmd in ('record', 'all'): record_missing(names or list(SOUNDS), fresh=bool(names))
    if cmd in ('make', 'all'):
        os.makedirs(OUT, exist_ok=True)
        rp = f'{RAW}/report.json'; report = json.load(open(rp)) if os.path.exists(rp) else {}
        judge = Judge()
        for n in names or every:
            try: print(make(n, judge, report), flush=True)
            except Exception as e: import traceback; traceback.print_exc(); print(f'{n}: FAILED {e}', flush=True)
            json.dump(report, open(rp, 'w'), indent=1)
