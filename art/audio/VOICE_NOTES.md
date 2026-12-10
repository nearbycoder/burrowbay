# Burrowbay voices

All dialogue is written in `art/audio/lines.py` (the one source of truth). `voices.py` turns it into
`game/Assets/Resources/Dialog/dialog.json` and records each line with ElevenLabs **eleven_v3** into
`game/Assets/Resources/Voice/<id>.ogg`.

## Re-running

```sh
# 1. edit art/audio/lines.py, then regenerate dialog.json
uv run python art/audio/voices.py json
# 2. record two takes of every line that is new or whose words changed (takes are cached in build/voice/)
ELEVENLABS_API_KEY=$(cat ~/.config/burrowbay/elevenlabs) uv run python art/audio/voices.py record [who|id-prefix ...]
# 3. pick the best take, process it and write the .ogg (and voice_manifest.json)
uv run --python 3.12 --with librosa --with soundfile --with scipy --with mlx-whisper --with pyloudnorm \
    python art/audio/voices.py mix [who|id-prefix ...]
# 4. optional: a third take for lines whose best take scored weakly, then mix those again
ELEVENLABS_API_KEY=... uv run python art/audio/voices.py retake [...]
# 5. verify: every beat in docs/DIALOG_BEATS.md is covered, word limits hold, dialog.json is current,
#    and no line lacks audio or changed since it was recorded
uv run python art/audio/voices.py check
```

Filters such as `pike`, `ch.end_` or `dex.heat` limit `record`, `retake` and `mix` to one character or beat.
Takes are named `build/voice/<id>/<hash>_<seed>.mp3`, where the hash covers the voice and the performed words, so
editing a line automatically means new takes. `art/audio/voice_manifest.json` stores, per clip, a stamp of the words,
voice, phone flag and processing version (`FX` in voices.py); `check` reports any line whose stamp no longer matches.
Bump `FX` when changing the processing so `check` asks for a re-mix.

## Writing conventions

- Ids: scenes are `<beat>.1, .2, …` in play order; barks are `<beat>.1 … <beat>.N`. Most barks have one to three
  variants more than DIALOG_BEATS.md asks for, so the game should pick among every `<beat>.<n>` that exists.
- Lines are ≤16 words (barks ≤14); `check` enforces it.
- Performance tags (`[laughs]`, `[sighs]`, `[whispers]`, `[gasps]`, `[slowly]` …) go in the text in lines.py. They
  are sent to the voice but stripped from the on-screen text in dialog.json. Use them sparingly.
- Running jokes and arcs are listed at the top of lines.py. Keep them consistent when adding lines.

## Cast

Voices come from the ElevenLabs voice library and are used by id (nothing is added to the account). Each character
had three candidates, each reading the same three test lines in character. The takes were transcribed with Whisper
(clarity), and pitch, pitch range and pace were measured; the descriptions were weighed against the brief.

| Character | Voice (library id) | Why | Also auditioned |
|---|---|---|---|
| Pike | Matthew Schmitz – Old Pirate Captain (`4Vl3K2x290GidNvuaLm7`) | gruff, gravelly West Country old sailor, ~121 Hz | Captain Bramble (a bit too posh), Adam – Scottish Storyteller (higher, less salt) |
| Marge | Jarin – Sarcastic and Raspy (`lRGgBdmdfHYNiqPVpbiS`) | low, raspy, brisk (13.8 chars/s), wide range for the soft moments | Lizzie – Cockney (flat range, 6.5 st), Faye – raspy (slower, too comforting) |
| Dex | Alan Ace – Nerdy Cartoon Character (`1riC9LCgsmhq4ZULTvAz`) | eccentric, quick, nerdy young man; sped up 5 % in the mix | Goofy – nasal (reads as a child), Jack – fast British (too smooth) |
| Finch | Harriet – British Actress (`aAsWcN5jdLdiYG7Hq0YL`) | refined, bossy, theatrical: widest range (18 st), perfect clarity | Jane – audiobook (flat), Nan – vintage storyteller (warmer, less crisp) |
| Juni | Juno – Dry, Detached, Maritime (`3T3dPoABJjGZZAI1eif7`) | young, deadpan, unhurried, a harbour-town voice | Emma – Wry Gritty Hero (too close to Marge), Isabel – teen (flat, too sweet) |
| Mayor | Tarquin – Posh & English RP (`7cOBG34AiHrAzs842Rdi`) | plummy RP with the biggest swings (22 st): pomposity | AK – posh old man (too calm), Well Spoken English Man (dull) |
| Pebble | Beezle Wheezelby – soft, wizened (`BBfN7Spa3cqLPH1xAS22`) | soft, very old, kind, slightly breathy; slowed 6 % | Potato – earthy German (gruff), Everett – sweet grandpa (too human) |
| Nana | Carol – Likeable Grandma (`5u41aNhyCU6hXOcjPPv0`) | lively, warm, smart grandmother, clear | Grandma Rachel (Southern, slower), Dio – cheerful (thinner) |
| The Hum | Eldrin – Wise Ancient Storyteller (`LvmvHEBEmMJBJw9UuhwO`) | deep (~80 Hz), slow, warm, never menacing, so it stays gentle once enlarged | Ancient Beast (deepest, but a monster), Michael Moody (less clear) |

The account's existing "Beets2 …" voices belong to another project and were deliberately not reused.

## Takes and choosing the best

Each line gets two takes: stability 0.5 (natural) seed 1, and stability 0.0 (creative) seed 2. The Hum and Pebble get
1.0 (robust) for the second take, to keep them slow and even. `retake` adds a third (0.5, seed 3) for lines whose best
take scored under 9. Every take is trimmed and transcribed with Whisper (small.en), then scored:

- **clarity**: letter-level similarity of the transcript to the line (×10, capped at 0.95)
- **expressiveness**: pitch range in semitones (small bonus)
- **pace**: characters per second inside the character's comfortable band (Hum 4–11, Pebble 7–15, Nana 8–17,
  everyone else 9–19); outside it costs points
- **no garbage**: long silences inside the take (over 1 s, or 2.2 s for the Hum) and near-empty takes are penalised

## Processing

All clips: silence trimmed, light EQ (75 Hz high-pass, −1.5 dB at 260 Hz, +2 dB presence at 3.4 kHz, −1.5 dB at
8 kHz), a touch of room, loudness normalised to **−18 LUFS** (pyloudnorm) with a soft knee into −1 dBFS, 30 ms
fade-out, written as mono 44.1 kHz Ogg Vorbis at quality ≈5.

- **Pike**: gentler high-pass (60 Hz), +1.5 dB warmth at 140 Hz.
- **Dex**: 5 % faster (pitch kept), because he talks a mile a minute.
- **Mayor**: +1.5 dB at 180 Hz for extra plum.
- **Pebble**: 6 % slower, softened top end, small earthy burrow reverb.
- **Nana**: warm, slightly softened journal voice in a small room. In `ch.heart` and the endings she is an echo
  kept by the island: 2.8 s reverb.
- **The Hum**: pitched down 4 semitones and slowed 8 % (ffmpeg asetrate + atempo), layered with an octave-down copy
  (low-passed at 900 Hz, 35 %), presence lifted at 2.5 kHz so the words survive, then a 5 s cathedral reverb at 38 % wet (80 ms pre-delay). Through it, Whisper still hears 93 % of the Hum's words.
- **Conch-Phone ("shell radio")**: steep band-pass 300–3400 Hz, +4 dB at 1.5 kHz, a 5.5 Hz pitch warble, a tiny shell
  resonance (6 and 11 ms echoes), soft clipping and a faint band-limited hiss. Applied to the town characters (Dex,
  Pike, Finch, Marge, Juni, Mayor) on underground beats: `ch.strata.*`, `ch.gate.*`, `ch.gate_open.*`, `ch.pebble`,
  `ch.wreck`, plus the barks `dex.heat`, `dex.bagfull`, `dex.hurt`, `dex.toohard`, `juni.done` and `any.*`.
  The clean take stays in build/voice; only the filtered clip ships under the line's id.
