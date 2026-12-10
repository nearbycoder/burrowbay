"""Records Burrowbay's cast with ElevenLabs v3, picks the best take of every line and gives each character their sound.

  uv run python art/audio/voices.py json              write game/Assets/Resources/Dialog/dialog.json from lines.py
  uv run python art/audio/voices.py check             beats vs docs/DIALOG_BEATS.md, line lengths, and which lines
                                                      lack audio or changed since they were recorded
  ELEVENLABS_API_KEY=... uv run python art/audio/voices.py record [who|id-prefix ...]   two takes of whatever is missing
  ELEVENLABS_API_KEY=... uv run python art/audio/voices.py retake [...]                 a third take where the best is weak
  uv run --python 3.12 --with librosa --with soundfile --with scipy --with mlx-whisper --with pyloudnorm \\
      python art/audio/voices.py mix [who|id-prefix ...]                                pick, process, write .ogg

Takes live in build/voice/<id>/<hash>_<seed>.mp3; the hash covers the voice and the performed words, so editing a line
makes new takes. The finished clip is game/Assets/Resources/Voice/<id>.ogg (mono 44.1 kHz Vorbis, about -18 LUFS).
art/audio/voice_manifest.json remembers which words each clip was made from, which is how `check` spots stale audio."""
import glob, hashlib, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lines import LINES

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RAW, OUT = f'{ROOT}/build/voice', f'{ROOT}/game/Assets/Resources/Voice'
DIALOG = f'{ROOT}/game/Assets/Resources/Dialog/dialog.json'
MANIFEST = f'{HERE}/voice_manifest.json'
SR = 44100
FX = 5                      # bump when the processing below changes, so `check` asks for a re-mix

# The cast, from the ElevenLabs voice library (auditions in VOICE_NOTES.md)
VOICE = dict(
    pike='4Vl3K2x290GidNvuaLm7',    # Matthew Schmitz - Old Pirate Captain
    marge='lRGgBdmdfHYNiqPVpbiS',   # Jarin - Sarcastic and Raspy
    dex='1riC9LCgsmhq4ZULTvAz',     # Alan Ace - Nerdy Cartoon Character
    finch='aAsWcN5jdLdiYG7Hq0YL',   # Harriet - British Actress
    juni='3T3dPoABJjGZZAI1eif7',    # Juno - Dry, Detached, Maritime
    mayor='7cOBG34AiHrAzs842Rdi',   # Tarquin - Posh & English RP
    pebble='BBfN7Spa3cqLPH1xAS22',  # Beezle Wheezelby - soft, wizened
    nana='5u41aNhyCU6hXOcjPPv0',    # Carol - Likeable Grandma
    hum='LvmvHEBEmMJBJw9UuhwO',     # Eldrin - Wise Ancient Storyteller (then made enormous)
)
TAKES = ((0.5, 1), (0.0, 2), (0.5, 3))      # (stability: 0 creative / .5 natural / 1 robust, seed); the 3rd is a retake
STEADY = {'hum': ((0.5, 1), (1.0, 2), (0.5, 3)), 'pebble': ((0.5, 1), (1.0, 2), (0.5, 3))}
PACE = dict(hum=(4, 11), pebble=(7, 15), nana=(8, 17))     # comfortable characters per second, default (9, 19)


def h(l):
    return hashlib.sha1(f"{VOICE[l['who']]}|{l['say']}".encode()).hexdigest()[:10]


def stamp(l):
    return f"{h(l)}-{int(l['phone'])}-{FX}"


def pick(args):
    def hit(l, a):
        return l['who'] == a or l['id'] == a or l['id'].startswith(a + '.') or (a[-1] in '._' and l['id'].startswith(a))
    return [l for l in LINES if not args or any(hit(l, a) for a in args)]


# ------------------------------------------------------------------ dialog.json
def write_json():
    os.makedirs(os.path.dirname(DIALOG), exist_ok=True)
    rows = ',\n'.join('    ' + json.dumps({k: l[k] for k in ('id', 'who', 'text', 'mood')}, ensure_ascii=False) for l in LINES)
    open(DIALOG, 'w').write('{\n  "lines": [\n' + rows + '\n  ]\n}\n')
    print(f'{len(LINES)} lines -> {os.path.relpath(DIALOG, ROOT)}')


# ------------------------------------------------------------------ check
def beats_from_doc():
    doc = open(f'{ROOT}/docs/DIALOG_BEATS.md').read()
    barks = {b: int(n) for b, n in re.findall(r'^\| `([a-z_.]+)` \| (\d+) \|', doc, re.M)}
    scenes = set()
    for base, lo, hi in re.findall(r'`([a-z_]+(?:\.[a-z_]+)*)\.(\d+)` … `[a-z_.]+?\.(\d+)`', doc):
        scenes |= {f'{base}.{n}' for n in range(int(lo), int(hi) + 1)}
    scenes |= set(re.findall(r'^\| `(ch\.[a-z_]+)` \|', doc, re.M))
    return scenes, barks


def check():
    bad, warn = [], []
    scenes, barks = beats_from_doc()
    ids = [l['id'] for l in LINES]
    if len(set(ids)) != len(ids): bad.append('duplicate ids')
    count = lambda beat: sum(1 for i in ids if re.fullmatch(re.escape(beat) + r'\.\d+', i))
    for s in sorted(scenes):
        if count(s) < 2: bad.append(f'scene {s}: {count(s)} lines')
    for b, n in barks.items():
        if count(b) < n: bad.append(f'bark {b}: {count(b)} of {n}')
    for l in LINES:
        beat = l['id'].rsplit('.', 1)[0]
        limit = 14 if beat in barks else 16
        if len(l['text'].split()) > limit: bad.append(f"{l['id']}: {len(l['text'].split())} words (max {limit})")
    try:
        on_disk = [(x['id'], x['who'], x['text'], x['mood']) for x in json.load(open(DIALOG))['lines']]
        if on_disk != [(l['id'], l['who'], l['text'], l['mood']) for l in LINES]: bad.append('dialog.json is out of date: run `json`')
    except FileNotFoundError: bad.append('no dialog.json: run `json`')
    made = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    missing = [l['id'] for l in LINES if not os.path.exists(f"{OUT}/{l['id']}.ogg")]
    changed = [l['id'] for l in LINES if l['id'] not in missing and made.get(l['id'], {}).get('stamp') != stamp(l)]
    orphans = sorted(set(os.path.basename(f)[:-4] for f in glob.glob(f'{OUT}/*.ogg')) - set(ids))
    if missing: bad.append(f'{len(missing)} lines lack audio: ' + ' '.join(missing))
    if changed: bad.append(f'{len(changed)} lines changed since recording: ' + ' '.join(changed))
    if orphans: warn.append(f'{len(orphans)} clips no line uses: ' + ' '.join(orphans))
    weak = [f"{i} ({m['match']:.2f})" for i, m in made.items() if i in ids and m.get('match', 1) < .8]
    if weak: warn.append(f'{len(weak)} clips whose best take was heard poorly: ' + ' '.join(weak))
    who = {}
    for l in LINES: who[l['who']] = who.get(l['who'], 0) + 1
    print(f"{len(LINES)} lines: " + ', '.join(f'{k} {v}' for k, v in sorted(who.items(), key=lambda kv: -kv[1])))
    secs = sum(m.get('secs', 0) for i, m in made.items() if i in ids)
    print(f'{len(LINES) - len(missing)} clips, {secs / 60:.1f} minutes of audio')
    for w in warn: print('warning:', w)
    print('\n'.join(bad) or 'all lines written, recorded and current')
    return not bad


# ------------------------------------------------------------------ record
def take(job):
    l, (freedom, seed) = job
    f = f"{RAW}/{l['id']}/{h(l)}_{seed}.mp3"
    if os.path.exists(f): return
    os.makedirs(os.path.dirname(f), exist_ok=True)
    body = dict(text=l['say'], model_id='eleven_v3', voice_settings=dict(stability=freedom, similarity_boost=.75), seed=seed)
    q = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE[l['who']]}?output_format=mp3_44100_128",
                               json.dumps(body).encode(), {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(q, timeout=300) as r: data = r.read()
            open(f + '.part', 'wb').write(data); os.replace(f + '.part', f); return
        except urllib.error.HTTPError as e:
            msg = e.read()[:200]
            if e.code in (429, 500, 502, 503) and attempt < 5: time.sleep(4 * 2 ** attempt); continue
            return f"{l['id']}: {e.code} {msg}"
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < 5: time.sleep(4 * 2 ** attempt); continue
            return f"{l['id']}: {e}"


def record(lines, which):
    jobs = [(l, t) for l in lines for t in [STEADY.get(l['who'], TAKES)[k] for k in which]]
    errors = 0
    with ThreadPoolExecutor(4) as e:
        for r in e.map(take, jobs):
            if r: print(r, flush=True); errors += 1
    print(f'{len(jobs)} takes wanted, {errors} failed')


def retake(lines):
    made = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    weak = [l for l in lines if made.get(l['id'], {}).get('score', 0) < 9.0 or made.get(l['id'], {}).get('stamp') != stamp(l)]
    print(f'{len(weak)} lines get a third take')
    record(weak, (2,))


# ------------------------------------------------------------------ mix
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()


def spell(n):
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ('' if n % 10 == 0 else ' ' + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + ' hundred' + ('' if n % 100 == 0 else ' ' + spell(n % 100))
    return spell(n // 1000) + ' thousand' + ('' if n % 1000 == 0 else ' ' + spell(n % 1000))


def words(s):
    s = re.sub(r'\d+', lambda m: ' ' + spell(m.group()) + ' ', s.lower().replace(',', ''))
    return re.sub(r"[^a-z ]", '', s.replace('-', ' ')).split()


def mix(lines):
    import difflib
    import librosa, mlx_whisper, numpy as np, pyloudnorm, soundfile as sf
    from scipy.signal import butter, fftconvolve, sosfilt
    os.makedirs(OUT, exist_ok=True)
    made = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    meter = pyloudnorm.Meter(SR)
    rng = np.random.default_rng(7)

    def ffmpeg(y, chain):
        with tempfile.TemporaryDirectory() as d:
            sf.write(f'{d}/a.wav', y, SR, subtype='FLOAT')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{d}/a.wav', '-filter_complex', chain, '-ac', '1', '-ar', str(SR),
                            '-c:a', 'pcm_f32le', f'{d}/b.wav'], check=True)
            return sf.read(f'{d}/b.wav', dtype='float32')[0]

    def room(y, seconds, wet, bright=5000, pre=0.0, seed=1):
        n = int(SR * seconds)
        ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-np.linspace(0, 7, n))
        ir = sosfilt(butter(2, [120, bright], 'band', fs=SR, output='sos'), ir)
        ir = np.concatenate([np.zeros(int(pre * SR)), ir / np.sqrt((ir ** 2).sum())])
        y = np.pad(y, (0, len(ir)))
        return y + fftconvolve(y, ir)[:len(y)] * wet

    EQ = 'highpass=f=75,equalizer=f=260:t=q:w=1:g=-1.5,equalizer=f=3400:t=q:w=1.2:g=2,equalizer=f=8000:t=q:w=1.5:g=-1.5'
    CHAR = dict(pike='highpass=f=60,equalizer=f=140:t=q:w=1:g=1.5,equalizer=f=3000:t=q:w=1.2:g=1.5',
                marge=EQ, finch=EQ, juni=EQ,
                dex=EQ + ',atempo=1.05',
                mayor=EQ + ',equalizer=f=180:t=q:w=1:g=1.5',
                pebble=EQ + ',atempo=0.94,lowpass=f=9000',
                nana=EQ + ',lowpass=f=10000,equalizer=f=200:t=q:w=1:g=1')
    PHONE = ('highpass=f=300,highpass=f=300,highpass=f=300,lowpass=f=3400,lowpass=f=3400,lowpass=f=3400,equalizer=f=1500:t=q:w=1:g=4,'
             'vibrato=f=5.5:d=0.06,aecho=0.8:0.7:6|11:0.22|0.12,asoftclip=type=tanh')
    k = 2 ** (-4 / 12)          # the Hum: four semitones down, a little slower, plus an octave below and a cathedral
    HUM = (f'asplit=2[a][b];[a]asetrate={SR * k:.0f},aresample={SR},atempo={0.92 / k:.4f},lowpass=f=7000,lowpass=f=7000[x];'
           f'[b]asetrate={SR // 2},aresample={SR},atempo=1.84,lowpass=f=900[y];[x][y]amix=inputs=2:weights=1 0.35:normalize=0,'
           'highpass=f=40,equalizer=f=2500:t=q:w=1.5:g=5,equalizer=f=400:t=q:w=1:g=-2')

    def sound(l, y):
        who = l['who']
        if who == 'hum':
            y = ffmpeg(y, HUM)
            return room(y, 5.0, .38, bright=3500, pre=.08, seed=3)
        y = ffmpeg(y, CHAR[who])
        if l['phone']:
            y = ffmpeg(y, PHONE)
            hiss = sosfilt(butter(2, [400, 3200], 'band', fs=SR, output='sos'), rng.standard_normal(len(y))) * 10 ** (-52 / 20)
            return y + hiss
        if who == 'pebble': return room(y, .7, .22, bright=3500, seed=5)
        if who == 'nana':
            memory = l['id'].startswith(('ch.heart', 'ch.end_'))
            return room(y, 2.8, .40, bright=4500, pre=.03, seed=6) if memory else room(y, .45, .10, seed=7)
        return room(y, .3, .05, seed=8)

    for l in lines:
        takes = sorted(glob.glob(f"{RAW}/{l['id']}/{h(l)}_*.mp3"))
        if not takes: print('no takes:', l['id']); continue
        lo, hi = PACE.get(l['who'], (9, 19))
        best = None
        for f in takes:
            y = librosa.load(f, sr=SR, mono=True)[0]
            y, _ = librosa.effects.trim(y, top_db=40)
            secs = len(y) / SR
            heard = mlx_whisper.transcribe(f, path_or_hf_repo='mlx-community/whisper-small.en-mlx')['text']
            match = difflib.SequenceMatcher(None, ''.join(words(l['text'])), ''.join(words(heard)), autojunk=False).ratio()   # letters, so 'Burrow Bay' is fine
            if match < .85:     # the small model sometimes stops listening after a long pause: ask the big one
                heard = mlx_whisper.transcribe(f, path_or_hf_repo='mlx-community/whisper-large-v3-turbo')['text']
                match = max(match, difflib.SequenceMatcher(None, ''.join(words(l['text'])), ''.join(words(heard)), autojunk=False).ratio())
            pace = len(l['text']) / max(secs, .1)
            # longest stretch of silence inside the take (v3 sometimes stalls or trails off)
            env = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]
            quiet = env < env.max() * .03
            run = gap = 0
            for q in quiet: run = run + 1 if q else 0; gap = max(gap, run)
            gap *= 512 / SR
            f0 = librosa.yin(librosa.resample(y, orig_sr=SR, target_sr=16000), fmin=50, fmax=500, sr=16000)
            f0 = f0[(f0 > 55) & (f0 < 480)]
            move = 0 if len(f0) < 10 else float(np.subtract(*np.percentile(12 * np.log2(f0), [90, 10])))
            score = (min(match, .97) * 10 + min(move, 16) * .08 - max(0, lo - pace) * .3 - max(0, pace - hi) * .25
                     - max(0, gap - (2.2 if l['who'] == 'hum' else 1.0)) * 2 - (5 if secs < .4 else 0))
            if not best or score > best[0]: best = (score, match, y, os.path.basename(f), heard.strip())
        score, match, y, name, heard = best
        y = y / (np.abs(y).max() + 1e-9) * .7
        y = sound(l, y)
        y = np.concatenate([np.zeros(int(.04 * SR), 'float32'), y.astype('float32')])
        y = y * 10 ** ((-18 - meter.integrated_loudness(y)) / 20) if len(y) > SR * .45 else y / (np.sqrt((y ** 2).mean()) + 1e-9) * .125
        ceiling = 10 ** (-1 / 20)                     # soft knee into -1 dBFS
        a = np.abs(y); y = np.where(a > .7 * ceiling, np.sign(y) * (.7 * ceiling + .3 * ceiling * np.tanh((a - .7 * ceiling) / (.3 * ceiling))), y)
        n = int(SR * .03); y[-n:] *= np.linspace(1, 0, n)
        sf.write(f"{OUT}/{l['id']}.ogg", y.astype('float32'), SR, format='OGG', subtype='VORBIS', compression_level=.5)
        made[l['id']] = dict(stamp=stamp(l), take=name, score=round(score, 2), match=round(match, 2), secs=round(len(y) / SR, 2))
        print(f"{l['id']:22s} {l['who']:6s} {name[-5]} score {score:5.2f} match {match:.2f} {len(y) / SR:4.1f}s  {heard if match < .9 else ''}", flush=True)
        json.dump(made, open(MANIFEST, 'w'), indent=0, sort_keys=True)


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'json': write_json()
    elif cmd == 'check': sys.exit(not check())
    elif cmd == 'record': record(pick(args), (0, 1))
    elif cmd == 'retake': retake(pick(args))
    elif cmd == 'mix': mix(pick(args))
    else: sys.exit(__doc__)
