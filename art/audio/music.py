"""Records Burrowbay's score with Eleven Music, cuts the loops seamless and masters everything to .ogg.

  ELEVENLABS_API_KEY=... uv run --python 3.12 --with numpy --with scipy --with librosa --with soundfile --with pyloudnorm python art/audio/music.py record [ids]
  uv run --python 3.12 --with numpy --with scipy --with librosa --with soundfile --with pyloudnorm python art/audio/music.py make [ids]
  uv run --python 3.12 --with numpy --with scipy --with librosa --with soundfile --with pyloudnorm python art/audio/music.py check

`record` records the ids given, or every id without a take yet (SEED=n picks the take number, default 1); `title` goes
first because the leitmotif tracks are conditioned on it. `make` masters the newest take of each id (or a take such as
`s5_2`); stingers with several takes get the one CLAP's music model matches best to its description. `check` re-reads the finished files and reports loudness, peaks, seams and length.
`lyrics` (add --with mlx-whisper) transcribes the song, compares it with LYRICS and finds the final chorus for the
trailer cut; run it before `make credits_song`. `vocals` (add --with torch --with transformers) asks CLAP whether
any instrumental track sounds sung.

Takes are kept in build/score (git-ignored). The finished files go to game/Assets/Score, which is git-ignored too:
ElevenLabs lets the game use its music but not hand the raw files to other people."""
import glob, json, os, sys, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW, OUT = os.path.join(ROOT, 'build', 'score'), os.path.join(ROOT, 'game', 'Assets', 'Score')
SR = 48000
CEIL = 10 ** (-1.6 / 20)          # sample-peak ceiling before encoding; the check wants true peaks under -1 dBFS

HOOK = 'the Burrowbay hook (a hopeful tune that leaps up a sixth, then steps home)'
STYLE = ['instrumental video game background music', 'warm sunny seaside indie adventure', 'live acoustic band', 'great production quality',
         'warm intimate studio recording', 'steady tempo throughout', 'sits gently under dialogue', 'soft mid-range, no busy lead melody',
         'leaves space for sound effects']
AVOID = ['vocals', 'lyrics', 'singing', 'spoken word', 'fade out', 'tempo changes', 'harsh', 'shrill lead', 'busy solo', 'EDM', 'dubstep', 'trap']
LOOP = ('Theme', 'Variation', 'Interlude', 'Theme Return')

# id: kind, styles for the whole track, [(section, what happens, seconds)], extra styles to avoid, conditioned on the title?
#   kind: loop (cut seamless, -16 LUFS), once (plays through, -16), song (vocals, -14), sting (short cue, -14)
TRACKS = {
    'title': ('once', ['D major', '104 bpm', 'joyful seaside adventure main theme', 'ukulele', 'nylon guitar', 'marimba', 'tin whistle',
                       'steel drum touches', 'upright bass', 'brushed drums', 'accordion', 'light strings', 'memorable hummable melody'], [
        ('Intro', 'gentle ukulele strumming and lapping marimba, a solo tin whistle hints at ' + HOOK, 12),
        ('Main Theme', 'the full band kicks in, whistle and marimba play ' + HOOK + ' twice, bright and bouncy, steel drum answers', 24),
        ('Adventure', 'accordion and strings take ' + HOOK + ' bigger and braver, drums build, a sense of digging down into adventure', 22),
        ('Finale', 'everyone plays ' + HOOK + ' one last time, then a final big held chord that rings out completely, clean ending', 16)],
        ['vocals', 'lyrics', 'singing', 'fade out', 'tempo changes', 'EDM'], None),
    'town_day': ('loop', ['D major', '112 bpm', 'bright bouncy sunny boardwalk town', 'plucky ukulele', 'marimba', 'nylon guitar', 'upright bass',
                          'brushed drums', 'shakers', 'steel drum touches', 'cheerful and carefree'], [
        ('Theme', 'bouncy ukulele and marimba groove, the marimba quietly hides ' + HOOK + ' inside its pattern', 40),
        ('Variation', 'nylon guitar and steel drum take turns with light little phrases, shakers and handclaps', 40),
        ('Interlude', 'stripped back to ukulele, upright bass and soft marimba, relaxed seaside stroll', 40),
        ('Theme Return', 'the bouncy ukulele and marimba groove returns exactly as at the start, same tempo', 40)], [], 'low'),
    'town_evening': ('loop', ['D major', '84 bpm', 'mellow golden sunset on the boardwalk', 'soft nylon guitar', 'warm accordion', 'upright bass',
                              'gentle brushed drums', 'soft marimba', 'cosy and nostalgic', 'calm'], [
        ('Theme', 'slow fingerpicked nylon guitar and soft marimba, a warm accordion breathes ' + HOOK + ' slowly and quietly', 40),
        ('Variation', 'gentle brushes and upright bass, ukulele strums softly, waves of warm accordion chords', 40),
        ('Interlude', 'very calm, guitar and marimba alone, like lights coming on along the pier', 40),
        ('Theme Return', 'the slow fingerpicked guitar and soft marimba return exactly as at the start', 40)], [], 'low'),
    's1': ('loop', ['G major', '116 bpm', 'light playful sandy digging', 'plucky ukulele', 'marimba', 'kalimba', 'shakers', 'handclaps', 'woodblock',
                    'upright bass', 'bouncy and curious'], [
        ('Theme', 'playful plucked ukulele and marimba riff, shakers like trickling sand, curious and light', 40),
        ('Variation', 'kalimba and marimba trade little bouncy phrases, handclaps and woodblock', 40),
        ('Interlude', 'lighter, pizzicato bass and kalimba tiptoe, a soft whistle note now and then', 40),
        ('Theme Return', 'the playful ukulele and marimba riff returns exactly as at the start', 40)], [], None),
    's2': ('loop', ['A minor', '98 bpm', 'earthy warm hand percussion groove', 'djembe', 'udu clay pot drum', 'shakers', 'nylon guitar', 'upright bass',
                    'wooden flute in a low register', 'organic and grounded'], [
        ('Theme', 'udu clay pot drum and djembe groove, nylon guitar plays a warm repeating earthy pattern', 40),
        ('Variation', 'soft low wooden flute phrases over the hand drums, bass walks gently', 40),
        ('Interlude', 'drums thin out to udu and shakers, guitar harmonics, damp and earthy', 40),
        ('Theme Return', 'the udu and djembe groove with the earthy guitar pattern returns exactly as at the start', 40)], [], None),
    's3': ('loop', ['E minor', '6/8 time', '100 bpm', 'sneaky pirate smuggler sea shanty', 'accordion', 'pizzicato strings', 'upright bass', 'fiddle',
                    'foot stomps', 'tambourine', 'mischievous and sly'], [
        ('Theme', 'sneaky pizzicato and stomps in 6/8, accordion plays a sly tiptoeing shanty tune softly', 40),
        ('Variation', 'low fiddle answers the accordion, tambourine shakes, a bit bolder', 40),
        ('Interlude', 'creeping section, only pizzicato bass and soft accordion chords, hiding from the coast guard', 40),
        ('Theme Return', 'the sneaky pizzicato, stomps and sly accordion shanty return exactly as at the start', 40)], [], None),
    's4': ('loop', ['F major', 'lydian', '84 bpm', 'wondrous ancient fossil reef', 'marimba', 'vibraphone', 'glockenspiel', 'harp', 'soft strings',
                    'airy choir pads', 'gentle hand drums', 'sense of wonder'], [
        ('Theme', 'rolling marimba and vibraphone patterns, soft choir pads swell, wonder at ancient fossils', 40),
        ('Variation', 'harp arpeggios and glockenspiel sparkle over warm strings, gentle hand drums', 40),
        ('Interlude', 'spacious and echoing, choir pads and soft mallets in a huge limestone cave', 40),
        ('Theme Return', 'the rolling marimba and vibraphone patterns return exactly as at the start', 40)], [], None),
    's5': ('loop', ['C minor', '128 bpm', 'hot driving volcanic energy', 'taiko drums', 'distorted synth bass', 'low brass', 'big toms', 'dark steel drum stabs',
                    'pulsing and intense', 'cinematic'], [
        ('Theme', 'pounding taiko drums and a gritty distorted bass riff, low brass hits, heat and pressure', 40),
        ('Variation', 'toms and taiko drive harder, dark steel drum stabs, brass swells like lava', 40),
        ('Interlude', 'drums drop to a tense pulse, rumbling bass and hissing cymbals, smouldering', 40),
        ('Theme Return', 'the pounding taiko groove and distorted bass riff return exactly as at the start', 40)],
        ['vocals', 'lyrics', 'singing', 'fade out', 'tempo changes', 'shrill lead', 'busy solo', 'dubstep', 'heavy metal guitar'], None),
    's6': ('loop', ['B major', '90 bpm', 'dreamy bioluminescent cavern', 'soft synth arpeggios', 'harp', 'warm analog pads', 'felt piano', 'soft pulsing bass',
                    'gentle electronic percussion', 'glowing and floating', 'ambient'], [
        ('Theme', 'twinkling soft synth arpeggios and harp, warm glowing pads, floating through glowing moss', 40),
        ('Variation', 'felt piano notes drift over the arpeggios, a soft pulsing bass and gentle beat appear', 40),
        ('Interlude', 'beatless and dreamy, only pads, harp and slow sparkles like spores', 40),
        ('Theme Return', 'the twinkling synth arpeggios and harp return exactly as at the start', 40)], [], None),
    's7': ('loop', ['D minor', '3/4 waltz', '76 bpm', 'melancholic sunken ship sea shanty', 'cello', 'low fiddle', 'accordion', 'bowed upright bass',
                    'creaking string textures', 'distant ship bell', 'sad but beautiful'], [
        ('Theme', 'slow swaying waltz, cello and accordion play a melancholic sea shanty tune, creaking strings like old hulls', 40),
        ('Variation', 'low fiddle joins the cello, accordion chords breathe, a distant ship bell', 40),
        ('Interlude', 'underwater stillness, bowed bass and soft creaking strings, lost ships', 40),
        ('Theme Return', 'the slow swaying waltz with cello and accordion shanty returns exactly as at the start', 40)], [], None),
    's8': ('loop', ['F# minor', '80 bpm', 'cold glassy crystal cave', 'celesta', 'glass harmonica', 'crystal singing bowls', 'music box', 'icy synth pads',
                    'sparse soft percussion', 'fragile and shimmering'], [
        ('Theme', 'delicate celesta and glass harmonica patterns, icy pads, cold sparkling crystal', 40),
        ('Variation', 'music box and crystal bowls ring over soft pads, very gentle pulse', 40),
        ('Interlude', 'nearly still, singing bowls and glass harmonica drones, frozen silence between notes', 40),
        ('Theme Return', 'the delicate celesta and glass harmonica patterns return exactly as at the start', 40)], [], None),
    's9': ('loop', ['G minor', '108 bpm', 'clockwork steampunk machine', 'ticking mechanical percussion', 'tuba', 'french horns', 'muted trumpet', 'harpsichord',
                    'pizzicato strings', 'anvil clinks', 'precise and rhythmic'], [
        ('Theme', 'ticking clockwork percussion and harpsichord ostinato, tuba oom-pahs, gears turning', 40),
        ('Variation', 'french horns and muted trumpet play mechanical phrases, pizzicato strings tick along', 40),
        ('Interlude', 'only the ticking and a slow tuba, anvil clinks, steam between the gears', 40),
        ('Theme Return', 'the ticking clockwork percussion and harpsichord ostinato return exactly as at the start', 40)], [], None),
    's10': ('loop', ['D major', '60 bpm', 'vast awe-inspiring heart of the world', 'slow heartbeat pulse on low drum', 'wordless ethereal choir', 'deep strings',
                     'warm analog synth swells', 'soft french horns', 'huge reverb'], [
        ('Theme', 'a slow heartbeat pulse on a deep drum, wordless choir and deep strings swell, vast and gentle', 40),
        ('Variation', 'soft french horns play ' + HOOK + ' in slow augmentation, very broad, over the heartbeat', 40),
        ('Interlude', 'only the heartbeat and warm synth swells breathing slowly, ancient and alive', 40),
        ('Theme Return', 'the slow heartbeat pulse with wordless choir and deep strings returns exactly as at the start', 40)],
        ['lyrics', 'words', 'solo singer', 'spoken word', 'fade out', 'tempo changes', 'harsh', 'EDM', 'busy drums'], 'low'),
    'shop': ('loop', ['Bb major', '96 bpm', 'light breezy beach shop lounge', 'bossa nova', 'nylon guitar', 'vibraphone', 'soft upright bass', 'brushes',
                      'steel drum touches', 'relaxed and friendly'], [
        ('Theme', 'easy bossa nova nylon guitar and soft vibraphone chords, relaxed shop browsing', 40),
        ('Variation', 'a little steel drum phrase and soft vibraphone answers, brushes swish', 40),
        ('Interlude', 'guitar and bass alone, laid back and sunny', 40),
        ('Theme Return', 'the easy bossa nova guitar and vibraphone return exactly as at the start', 40)], [], None),
    'finale': ('once', ['D major', '68 bpm', 'emotional cinematic finale', 'slow heartbeat drum', 'celesta', 'strings', 'wordless choir', 'french horns',
                        'harp', 'ukulele', 'tin whistle', 'awe and warmth'], [
        ('Heartbeat', 'a slow heartbeat drum and soft celesta in a vast pearly chamber, quiet strings hold their breath', 30),
        ('Rising', 'harp and strings rise, the wordless choir enters, ' + HOOK + ' appears softly on french horns', 40),
        ('Revelation', 'full orchestra and choir play ' + HOOK + ' broad and glorious, overwhelming wonder', 42),
        ('Home', 'ukulele and tin whistle play ' + HOOK + ' once more, then a final chord rings out, clean ending', 36)],
        ['lyrics', 'words', 'solo singer', 'spoken word', 'fade out', 'EDM'], 'low'),
}

LYRICS = {
    'Verse 1': ["Nana left a shovel and a map drawn in the sand,", "A fence of driftwood posts around a little plot of land.",
                "She said, \"The sea keeps secrets and the sand keeps secrets too,", "So dig until you find the thing that's waiting there for you.\""],
    'Chorus': ["So heave, ho, down we go, deeper than the tide,", "Every layer tells a story with a lantern for a guide.",
               "Dig down, dig down, to the thing you love the most,", "Then climb back up to Burrowbay, the lights along the coast."],
    'Verse 2': ["Through sugar sand and driftclay, past the smugglers' rusty keys,", "Through fossil reefs and glowing moss and ships beneath the seas,",
                "The crystal caves are singing and the old machine's a-hum,", "And deeper still a heartbeat, like a far-off gentle drum."],
    'Bridge': ["Oh, Grandmother Burrow, asleep beneath the bay,", "You carried all our houses on your shell for many a day.",
               "We never knew the ground we walked was beating like a heart,", "So wake up slow and walk us home, and we will do our part."],
    'Final Chorus': ["So heave, ho, down we go, deeper than the tide,", "Every layer tells a story with a lantern for a guide.",
                     "Dig down, dig down, to the thing you love the most,", "Then come on home to Burrowbay, the lights along the coast."],
    'Outro': ["Come on home, come on home,", "Come on home to Burrowbay."],
}
SONG = (['D major', '108 bpm', 'warm catchy folk-pop sea shanty', 'friendly warm lead vocal', 'big gang vocals singing along on the chorus', 'ukulele',
         'accordion', 'acoustic guitar', 'upright bass', 'foot stomps and handclaps', 'fiddle', 'tin whistle', 'great production quality', 'joyful and heartfelt'],
        ['autotune', 'rap', 'EDM', 'trap', 'dubstep', 'fade out', 'tempo changes', 'screaming'],
        [('Intro', '{instrumental, tin whistle and ukulele play ' + HOOK + ', stomps and claps count in}', 10),
         ('Verse 1', None, 26), ('Chorus', None, 24), ('Verse 2', None, 26), ('Chorus', None, 24),
         ('Instrumental Break', '{instrumental, fiddle and tin whistle play ' + HOOK + ' over the stomping band}', 14),
         ('Bridge', '{softer, just voice, ukulele and accordion at first, then building}', 26), ('Final Chorus', '{everyone sings, biggest chorus}', 28),
         ('Outro', '{gentle, voice and ukulele, then the band plays ' + HOOK + ' and ends on a final strummed chord, clean ending}', 16)])

# stingers: styles, what happens, seconds requested, longest in the game
STING = ['short video game music stinger', 'instrumental', 'great production quality', 'warm seaside adventure', 'D major']
STINGERS = {
    'sting_discovery': (['harp glissando', 'glockenspiel', 'marimba', 'magical'], 'a quick magical discovery flourish, harp glissando up to a sparkling bright chord that rings', 4, 3.0),
    'sting_levelup': (['ukulele', 'tin whistle', 'marimba', 'triumphant'], 'a short triumphant level-up fanfare, rising marimba run, strummed ukulele and whistle land on a bright final chord', 4, 3.2),
    'sting_gate': (['orchestra', 'deep drums', 'brass', 'choir', 'epic'], 'a deep rumbling drum roll grows into a huge orchestral brass and choir swell as a giant ancient gate opens, ending on a grand held chord', 9, 8.0),
    'sting_newstrata': (['low strings', 'mallets', 'synth pad', 'mysterious'], 'a mysterious descending motif on low strings and mallets, then a wondrous open chord, entering a new unknown layer', 6, 5.0),
    'sting_bounty': (['accordion', 'tin whistle', 'stomp', 'cheerful'], 'a cheerful little sea shanty flourish on accordion and whistle ending on one big drum hit', 4, 3.0),
    'sting_set': (['brass', 'glockenspiel', 'strings', 'proud'], 'a proud little fanfare, brass and glockenspiel play ' + HOOK + ' and land on a warm final chord', 6, 5.0),
}
KIND = {**{k: v[0] for k, v in TRACKS.items()}, 'credits_song': 'song', **{k: 'sting' for k in STINGERS}}
LUFS = dict(loop=-16, once=-16, song=-14, sting=-14)


# ---------------------------------------------------------------- recording

def plan(name, title_ref):
    if name == 'credits_song':
        styles, avoid, parts = SONG
        chunks = []
        for sec, direction, s in parts:
            text = '[%s]' % sec + (' ' + direction if direction else '')
            if sec in LYRICS: text += '\n' + '\n'.join(LYRICS[sec])
            chunks.append(dict(text=text, duration_ms=s * 1000, positive_styles=styles if not chunks else styles[:6], negative_styles=avoid))
        return chunks, None
    if name in STINGERS:
        styles, what, s, _ = STINGERS[name]
        return [dict(text='[Stinger] {instrumental, %s}' % what, duration_ms=s * 1000, positive_styles=STING + styles,
                     negative_styles=['vocals', 'singing', 'fade out', 'long intro', 'silence'])], None
    kind, styles, parts, avoid, cond = TRACKS[name]
    base = STYLE if kind == 'loop' else ['instrumental video game music', 'great production quality', 'warm studio recording']
    return [dict(text='[%s] {instrumental, %s}' % (sec, what), duration_ms=s * 1000, positive_styles=base + styles, negative_styles=avoid or AVOID)
            for sec, what, s in parts], title_ref if cond else None


def title_ref():
    """The title's newest take, as a conditioning reference: its hook section."""
    for f in sorted(glob.glob(f'{RAW}/title_*.json'), key=os.path.getmtime, reverse=True):
        sid = json.load(open(f)).get('song_id')
        if sid: return dict(song_id=sid, range=dict(start_ms=12000, end_ms=36000))


def record(name, seed):
    ref = title_ref()
    chunks, cond = plan(name, ref)
    long = [l for c in chunks for l in c['text'].split('\n') if len(l) > 200]
    if long: return f'{name}: lines over 200 characters: {long}'
    strength = TRACKS.get(name, (0, 0, 0, 0, 'low'))[4] or 'low'
    if cond: chunks[0] = dict(chunks[0], conditioning_ref=cond, condition_strength=strength)
    for attempt in range(3):
        body = dict(model_id='music_v2_5', seed=seed, composition_plan=dict(chunks=chunks))
        q = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=mp3_48000_192', json.dumps(body).encode(),
                                   {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(q, timeout=900) as r: data, sid = r.read(), r.headers.get('song-id')
            break
        except urllib.error.HTTPError as e:
            err = f'{e.code} {e.read()[:400]}'
            if cond and e.code in (400, 404, 422):       # the reference may have expired: go without it
                chunks[0] = {k: v for k, v in chunks[0].items() if k not in ('conditioning_ref', 'condition_strength')}; cond = None; continue
            if e.code in (429, 500, 502, 503): import time; time.sleep(20); continue
            return f'{name} {seed}: {err}'
        except Exception as e:
            err = repr(e)
    else:
        return f'{name} {seed}: failed {err}'
    open(f'{RAW}/{name}_{seed}.mp3', 'wb').write(data)
    json.dump(dict(song_id=sid, conditioned=bool(cond), chunks=chunks), open(f'{RAW}/{name}_{seed}.json', 'w'), indent=1)
    return f'{name} {seed}: {len(data) // 1024} KB{" (conditioned on title)" if cond else ""}'


# ---------------------------------------------------------------- mastering helpers (sfx.py uses these too)

def lufs(y, sr):
    import pyloudnorm
    y = np.atleast_2d(y)
    if y.shape[1] < sr * .5: y = np.pad(y, ((0, 0), (0, int(sr * .5) - y.shape[1])))
    return pyloudnorm.Meter(sr).integrated_loudness(y.T)


def limit(y, sr, ceil=CEIL, circular=False):
    """Look-ahead peak limiter: gain never lets a sample past `ceil`, and moves smoothly over ~10 ms."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    y = np.atleast_2d(y); L = int(sr * .01); p = L * 3
    z = np.concatenate([y[:, -p:], y, y[:, :p]], 1) if circular else np.pad(y, ((0, 0), (p, p)))
    r = 1 - np.minimum(1, ceil / (np.abs(z).max(0) + 1e-12))
    r = uniform_filter1d(uniform_filter1d(maximum_filter1d(r, 4 * L + 1), 2 * L + 1), L + 1)
    return (z * (1 - r))[:, p:-p]


def peaking(y, sr, f0, gain_db, q, circular=False):
    from scipy.signal import lfilter
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / sr; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    y = np.atleast_2d(y); p = sr if circular else 0
    z = np.concatenate([y[:, -p:], y], 1) if p else y
    return lfilter(b / a[0], a / a[0], z, axis=1)[:, p:]


def master(y, sr, target, circular=False):
    """Bring to `target` LUFS, limiting any peaks that would pass the ceiling (a couple of passes, the limiter lowers loudness)."""
    y = np.atleast_2d(y).astype(np.float64)
    for _ in range(3):
        y = y * 10 ** ((target - lufs(y, sr)) / 20)
        if np.abs(y).max() > CEIL: y = limit(y, sr, CEIL, circular)
    return y


def true_peak(y, sr):
    from scipy.signal import resample_poly
    return float(np.abs(resample_poly(np.atleast_2d(y), 4, 1, axis=1)).max())


def write_ogg(path, y, sr, quality=.6):
    """Ogg Vorbis through libsndfile (ffmpeg here has no libvorbis). quality .6 is oggenc -q 6."""
    import soundfile as sf
    y = np.atleast_2d(y)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(4):        # encoding can push inter-sample peaks up: re-read, and turn down until under -1 dBTP
        z = np.ascontiguousarray(np.clip(y.T, -1, 1).astype('float32'))
        with sf.SoundFile(path, 'w', sr, z.shape[1], format='OGG', subtype='VORBIS', compression_level=1 - quality) as f:
            for k in range(0, len(z), sr // 2): f.write(z[k:k + sr // 2])  # in small blocks: big writes crash libsndfile's vorbis
        tp = 20 * np.log10(true_peak(sf.read(path, always_2d=True)[0].T, sr) + 1e-12)
        if tp <= -1.05: break
        y = y * 10 ** ((-1.25 - tp) / 20)


def seam(y, sr, beats=False):
    """How much the join at the end of a loop stands out against every other moment of the track, measured the same way:
    the sample jump across it (in units of the track's 99.9th-percentile step) and the percentile of the spectral change
    across it among all points in the track, or all its beats (50 = ordinary, 99+ = an audible bump)."""
    y = np.atleast_2d(y).mean(0)
    d = np.abs(np.diff(y)); jump = abs(y[0] - y[-1]) / (np.percentile(d, 99.9) + 1e-9)
    n = 1024; win = np.hanning(n)
    def flux(z, i):            # change across point i: window before it vs window after it
        return np.linalg.norm(np.log(np.abs(np.fft.rfft(z[i - n:i] * win)) + 1e-4) - np.log(np.abs(np.fft.rfft(z[i:i + n] * win)) + 1e-4))
    z = np.concatenate([y[-n:], y[:n]])
    at = flux(z, n)
    if beats:                  # music loops start on a beat, so compare with the other beats
        import librosa
        bt = librosa.beat.beat_track(y=y.astype(np.float32), sr=sr, hop_length=512)[1] * 512
        pts = [int(i) for i in bt if n < i < len(y) - n]
    else: pts = range(n, len(y) - n, max(n // 2, (len(y) - 2 * n) // 2000))
    rest = [flux(y, i) for i in pts]
    return jump, 100 * float(np.mean(np.array(rest) < at))


# ---------------------------------------------------------------- cutting

def cut_loop(y, name):
    """score.py's search: two moments far apart that sound alike for a few seconds either side, joined with a crossfade."""
    import librosa
    m = y.mean(0); hop = 512; fps = SR / hop
    f = np.vstack([librosa.util.normalize(librosa.feature.chroma_cqt(y=m, sr=SR, hop_length=hop), axis=0) * 1.5,
                   librosa.util.normalize(librosa.power_to_db(librosa.feature.melspectrogram(y=m, sr=SR, hop_length=hop, n_mels=40)) + 80, axis=0)])
    f = f - f.mean(1, keepdims=True); f /= np.linalg.norm(f, axis=0) + 1e-9
    tempo, beats = librosa.beat.beat_track(y=m, sr=SR, hop_length=hop); n = f.shape[1]
    back, fwd = int(2.5 * fps), int(5 * fps); fade = int(4 * SR); best = []
    grid = np.arange(0, n, int(fps / 4))                       # slow or beatless music: try every quarter second instead
    for marks in (beats, grid):
        for a in marks[(marks > back + fade / hop) & (marks < n * .35)]:
            for b in marks[(marks > n * .5) & (marks < n - fwd)]:
                L = (b - a) / fps
                if not 92 <= L <= 148: continue
                s = (f[:, a - back:a + fwd] * f[:, b - back:b + fwd]).sum(0).mean()
                best.append((s + .002 * min(L, 120), s, a, b))  # a little preference for longer loops
        if best: break
    _, s, a, b = max(best); a, b = int(a * hop), int(b * hop)
    w = int(.4 * SR); k = int(.04 * SR); ref = m[a - w:a + w]           # line the two up to the sample
    c = [np.dot(ref, m[b + d - w:b + d + w]) / (np.linalg.norm(ref) * np.linalg.norm(m[b + d - w:b + d + w]) + 1e-9) for d in range(-k, k, 2)]
    b += int(np.argmax(c)) * 2 - k
    fade = int((1.2 if s > .6 else 4) * SR)                    # where the two moments differ more, blend them for longer
    out = y[:, a:b].copy(); t = np.linspace(0, 1, fade)
    out[:, -fade:] = out[:, -fade:] * np.cos(t * np.pi / 2) + y[:, a - fade:a] * np.sin(t * np.pi / 2)
    return out, f'{float(np.atleast_1d(tempo)[0]):.0f} bpm, loop {a / SR:.1f}-{b / SR:.1f}s, match {s:.2f}, wave {max(c):.2f}, crossfade {fade / SR:.1f}s'


def cut_once(y, longest=None):
    """Lose the silence in front, end where the sound has died away; if the take stops abruptly, fade it."""
    import librosa
    m = np.abs(y).max(0); thr = m.max() * 10 ** (-50 / 20)
    a = max(0, int(np.argmax(m > thr)) - int(.01 * SR)); y = y[:, a:]
    if longest: y = y[:, :int(longest * SR)]
    rms = librosa.feature.rms(y=y.mean(0), frame_length=2048, hop_length=512)[0]
    alive = np.where(rms > rms.max() * 10 ** (-48 / 20))[0]
    y = y[:, :min(y.shape[1], (alive[-1] + 4) * 512)]
    tail = np.sqrt((y[:, -SR // 4:] ** 2).mean()); body = np.sqrt((y ** 2).mean())
    note = ''
    fade = int(SR * (.05 if tail < body * .1 else min(2.5, y.shape[1] / SR * .2)))
    if tail >= body * .1: note = ' (ending faded: take stopped while still sounding)'
    y[:, -fade:] *= np.linspace(1, 0, fade) ** 2
    y[:, :int(.005 * SR)] *= np.linspace(0, 1, int(.005 * SR))
    return y, note


def newest(name):
    takes = glob.glob(f'{RAW}/{name}.mp3') or glob.glob(f'{RAW}/{name}_[0-9]*.mp3')
    return sorted(takes, key=os.path.getmtime)[-1] if takes else None


def make(arg):
    """Master the newest take of an id, or a given take such as s5_2."""
    import librosa
    name, path = (arg, newest(arg)) if arg in KIND else (arg.rsplit('_', 1)[0], f'{RAW}/{arg}.mp3')
    if arg in STINGERS and len(glob.glob(f'{RAW}/{arg}_[0-9]*.mp3')) > 1: path = best_sting(arg)
    if not path or not os.path.exists(path): return f'{arg}: no take'
    kind = KIND[name]
    y = librosa.load(path, sr=SR, mono=False)[0]
    if y.ndim == 1: y = np.stack([y, y])
    if kind == 'loop':
        y, info = cut_loop(y, name)
        y = peaking(y, SR, 2500, -2.5, .8, circular=True)      # a little room for voices
        y = master(y, SR, LUFS[kind], circular=True)
    else:
        y, info = cut_once(y, STINGERS[name][3] if name in STINGERS else None)
        y = master(y, SR, LUFS[kind])
    write_ogg(f'{OUT}/{name}.ogg', y, SR)
    if name == 'credits_song': info += '; ' + trailer(y)
    return f'{name} <- {os.path.basename(path)}: {y.shape[1] / SR:.1f}s, {info}'


def best_sting(name):
    """Of several stinger takes, the one CLAP (music model) finds closest to its description."""
    import librosa, torch
    from transformers import ClapModel, ClapProcessor
    m = ClapModel.from_pretrained('laion/larger_clap_music_and_speech').eval(); p = ClapProcessor.from_pretrained('laion/larger_clap_music_and_speech')
    takes = sorted(glob.glob(f'{RAW}/{name}_[0-9]*.mp3'))
    clips = [cut_once(np.atleast_2d(librosa.load(t, sr=48000, mono=False)[0]), STINGERS[name][3])[0].mean(0) for t in takes]
    with torch.no_grad(): o = m(**p(text=[STINGERS[name][1]], audio=clips, sampling_rate=48000, return_tensors='pt', padding=True))
    sc = o.logits_per_audio[:, 0].tolist(); print(f'  {name}: ' + ', '.join(f'{os.path.basename(t)} {v:.1f}' for t, v in zip(takes, sc)))
    return takes[int(np.argmax(sc))]


def trailer(song):
    """30 s from the final chorus to the website: found by the words the singer sings, if whisper is about, else by the plan."""
    start = None
    try:
        start = json.load(open(f'{RAW}/credits_song_words.json'))['final_chorus']
    except Exception: pass
    if start is None:
        start = sum(s for _, _, s in SONG[2][:7])
    a = max(0, int((start - .35) * SR)); y = song[:, a:a + 30 * SR].copy()
    y[:, :int(.3 * SR)] *= np.linspace(0, 1, int(.3 * SR)); f = int(3 * SR); y[:, -f:] *= np.linspace(1, 0, f) ** 1.5
    y = master(y, SR, -14)
    write_ogg(f'{OUT}/trailer_cut.ogg', y, SR)
    return f'trailer_cut from {start:.1f}s'


# ---------------------------------------------------------------- checking

def check(names):
    import soundfile as sf
    rows = []
    for name in names:
        p = f'{OUT}/{name}.ogg'
        if not os.path.exists(p): rows.append(f'{name:16} MISSING'); continue
        y, sr = sf.read(p, always_2d=True); y = y.T
        tp = 20 * np.log10(true_peak(y, sr) + 1e-12); L = lufs(y, sr)
        band = speech_share(y, sr)
        s = ''
        if KIND.get(name) == 'loop':
            j, fl = seam(y, sr, beats=True); s = f'seam jump {j:.2f}, spectral change percentile {fl:.0f}'
        rows.append(f'{name:16} {y.shape[1] / sr:6.1f}s {L:6.1f} LUFS  true peak {tp:5.1f} dBFS  1-4k share {band:.2f}  {s}')
    print('\n'.join(rows))


def speech_share(y, sr):
    from scipy.signal import welch
    f, p = welch(np.atleast_2d(y).mean(0), sr, nperseg=4096)
    return float(p[(f > 1000) & (f < 4000)].sum() / p[f > 40].sum())


def lyrics():
    """Transcribe the song (mlx-whisper), compare with the lyrics, and note where the final chorus starts for the trailer."""
    import difflib, re, mlx_whisper
    path = newest('credits_song')
    r = mlx_whisper.transcribe(path, path_or_hf_repo='mlx-community/whisper-large-v3-turbo', word_timestamps=True, language='en')
    words = [(w['word'].strip(), w['start']) for seg in r['segments'] for w in seg.get('words', [])]
    said = ' '.join(w for w, _ in words); clean = lambda x: re.sub(r'[^a-z ]', '', x.lower()).split()
    sung = [l for sec, _, _ in SONG[2] if sec in LYRICS for l in LYRICS[sec]]
    ratio = difflib.SequenceMatcher(None, clean(' '.join(sung)), clean(said)).ratio()
    heave = [t for w, t in words if 'heave' in w.lower()]
    final = None
    if len(heave) >= 3: final = heave[-1]
    elif heave and heave[-1] > 120: final = heave[-1]
    if final is not None:                       # step back to the "So" in front of it
        before = [t for w, t in words if t < final and t > final - 2.5 and w.lower().strip(',.') == 'so']
        final = before[-1] if before else final - .6
    json.dump(dict(file=os.path.basename(path), words=words, final_chorus=final, match=ratio), open(f'{RAW}/credits_song_words.json', 'w'), indent=1)
    print(f'{os.path.basename(path)}: lyric match {ratio:.2f}, "heave" at {[round(h, 1) for h in heave]}, final chorus {final}')
    print(said)


def vocals(names):
    """CLAP (music model) zero-shot: how likely each finished track has someone singing in it."""
    import soundfile as sf, librosa, torch
    from transformers import ClapModel, ClapProcessor
    m = ClapModel.from_pretrained('laion/larger_clap_music_and_speech').eval(); p = ClapProcessor.from_pretrained('laion/larger_clap_music_and_speech')
    texts = ['instrumental music with no vocals', 'music with a person singing lyrics', 'music with a choir singing']
    for n in names:
        f = f'{OUT}/{n}.ogg'
        if not os.path.exists(f): continue
        y, sr = sf.read(f, always_2d=True); y = librosa.resample(y.mean(1).astype(np.float32), orig_sr=sr, target_sr=48000)
        clips = [y[i:i + 10 * 48000] for i in range(0, max(1, len(y) - 10 * 48000), 10 * 48000)]
        with torch.no_grad(): o = m(**p(text=texts, audio=clips, sampling_rate=48000, return_tensors='pt', padding=True))
        pr = o.logits_per_audio.softmax(-1)
        print(f'{n:16} singing max {pr[:, 1].max():.2f} mean {pr[:, 1].mean():.2f}   choir max {pr[:, 2].max():.2f}')


if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True)
    cmd, names = (sys.argv[1] if len(sys.argv) > 1 else 'make'), sys.argv[2:]
    ALL = list(TRACKS) + ['credits_song'] + list(STINGERS)
    if cmd == 'record':
        seed = int(os.environ.get('SEED', 1))
        names = names or [n for n in ALL if not newest(n)]
        if 'title' in names:
            print(record('title', seed), flush=True); names.remove('title')
        with ThreadPoolExecutor(int(os.environ.get('JOBS', 2))) as e:
            for r in e.map(lambda n: record(n, seed), names): print(r, flush=True)
    elif cmd == 'make':
        for n in names or ALL: print(make(n), flush=True)
    elif cmd == 'check':
        check(names or ALL + ['trailer_cut'])
    elif cmd == 'lyrics':
        lyrics()
    elif cmd == 'vocals':
        vocals(names or [n for n in ALL if KIND[n] != 'song'])
