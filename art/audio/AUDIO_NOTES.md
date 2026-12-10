# Burrowbay — audio notes

Music: `art/audio/music.py` (Eleven Music, `music_v2_5` composition plans). Sound effects: `art/audio/sfx.py`
(ElevenLabs sound generation, plus a few synthesised with `kit.py`). Both read the key from `ELEVENLABS_API_KEY`. Never
write the key into the repository.

| What | Where | In git? |
|---|---|---|
| Music takes (mp3 + plan/song-id json) | `build/score/` | no (`build/` is ignored) |
| Finished music, stingers, song, trailer cut | `game/Assets/Score/<id>.ogg` (Vorbis q6, 48 kHz stereo) | **no**. ElevenLabs terms let the game use the music but not hand out the raw files |
| SFX takes, CLAP scores (`report.json`) | `build/sfx/<id>/<n>.mp3` | no |
| Finished SFX | `game/Assets/Resources/Audio/<id>.ogg` (Vorbis q5, 44.1 kHz, mono; ambiences stereo) | yes |

**Variations:** a sound with variations ships as `<id>_1 … <id>_n`, and the game should pick one at random. For example,
`dig_sand_1..4`, `toohard_1..3`, `step_wood_1..4`. Every other sound is a single `<id>.ogg`.
**Loops:** every file marked *loop* below loops seamlessly from its last sample back to its first. Set `loop = true` on
the AudioSource and don't fade it at the seam.

## Music — `game/Assets/Score/`

Sound identity: sunny seaside indie (ukulele, nylon guitar, marimba, tin whistle, steel drum touches, upright bass,
brushed drums, accordion for the shanty moments). It grows stranger, deeper, more orchestral and more synth as you
descend, and ends in awe. All loops are mastered to −16 LUFS, with a gentle −2.5 dB dip around 2.5 kHz so they sit under
dialogue. The song and stingers are mastered to −14 LUFS. Every file's true peak is −1.2 dBTP or lower.

**Leitmotif.** The title is recorded first. `town_day`, `town_evening`, `s10` and `finale` are conditioned on its
hook section (Eleven Music `conditioning_ref` on the title's song-id, 12–36 s, strength *low*). Every hook-bearing
prompt also describes the same "Burrowbay hook" (a hopeful tune that leaps up a sixth, then steps home). `s10`
asks for the hook in slow augmentation on horns. The credits song and `sting_set` quote it from the description alone.

| id | length | loop? | use | notes |
|---|---|---|---|---|
| `title` | 73.6 s | no | title screen / main menu | D major, 104 bpm, full arrangement, clean final chord |
| `town_day` | 110.8 s | loop | boardwalk town by day | bouncy ukulele + marimba, hook hidden in the marimba |
| `town_evening` | 110.8 s | loop | town after long sessions / at the end | mellow nylon guitar, accordion, sunset |
| `s1` | 115.9 s | loop | Sugar Sand (0–40 m) | playful ukulele, marimba, kalimba, shakers |
| `s2` | 120.0 s | loop | Driftclay (40–100 m) | udu, djembe, nylon guitar, low wooden flute |
| `s3` | 96.0 s | loop | Smuggler's Loam (100–180 m) | sneaky 6/8 shanty, accordion, pizzicato, stomps |
| `s4` | 114.3 s | loop | Fossil Reef (180–270 m) | wondrous mallets, harp, choir pads |
| `s5` | 120.0 s | loop | Basalt Vents (270–370 m) | taiko, distorted synth bass, low brass, 128 bpm |
| `s6` | 128.0 s | loop | Glowmoss Caverns (370–480 m) | dreamy synth arps, harp, felt piano |
| `s7` | 134.9 s | loop | Sunken Fleet (480–600 m) | melancholic 3/4 shanty, cello, accordion, creaking strings |
| `s8` | 96.0 s | loop | Crystal Hollow (600–720 m) | celesta, glass harmonica, singing bowls, icy |
| `s9` | 120.0 s | loop | Old Machine (720–850 m) | clockwork ticks, harpsichord ostinato, tuba, horns |
| `s10` | 92.2 s | loop | The Heartstone (850–1000 m) | slow heartbeat pulse, wordless choir, hook in augmentation |
| `shop` | 120.0 s | loop | any shop menu open | breezy bossa nova, nylon guitar, vibraphone |
| `finale` | 146.4 s | no | Heartpearl chamber | heartbeat → choir → full orchestra with the hook → warm ending |
| `credits_song` | 192.4 s | no | true credits (Ending C) | vocal folk-pop shanty "Burrowbay", lyrics below |
| `trailer_cut` | 30.0 s | no | website / trailer | final chorus + outro of the song, 0.3 s fade in, 3 s fade out |
| `sting_discovery` | 3.0 s | no | new relic found | harp glissando to a bright chord |
| `sting_levelup` | 3.1 s | no | level up | marimba run, ukulele, whistle |
| `sting_gate` | 8.0 s | no | gate opens | drum roll into orchestral brass + choir swell |
| `sting_newstrata` | 5.0 s | no | entering a new layer | mysterious descending motif, open chord |
| `sting_bounty` | 3.0 s | no | bounty complete | accordion + whistle shanty flourish, drum hit |
| `sting_set` | 5.0 s | no | museum set complete | brass + glockenspiel fanfare on the hook |

Takes used: everything is take `_1` except `s10` (take 2, whose loop match is better), `sting_newstrata` and `sting_set`
(take 2, chosen by CLAP).

### How the music was checked
- **Loops** are cut as in the last game's `score.py`. The script searches for two beat-aligned moments 92–148 s apart that
  sound alike (chroma + mel), aligns them to the sample, and crossfades with equal power: 1.2 s, or 4 s where the match is
  weaker (s4, s8, s10, all ambient pieces). The last samples before the seam are the take's own audio from just before
  the loop start, so the seam plays the way the take played there. A `check` run measures the sample jump at every seam
  at ≤ 0.72× the track's own 99.9th-percentile step, so none of them click. On `town_day`, the spectral change across the
  seam (53) matches the change at that same downbeat in the original take (55).
- **Vocals:** CLAP (`laion/larger_clap_music_and_speech`) rates "singing" at ≤ 0.08 on every instrumental track. The
  credits song scores 0.98, which shows the test works. `s10` and `finale` show a little "choir" (0.13–0.18), as intended
  (wordless).
- **Song:** Whisper (large-v3-turbo) transcribes the song at a 0.91 match to the lyrics. Every verse, chorus and the
  bridge is sung as written ("Burrowbay" comes out as "Borough Bay" in the transcript). The one difference is that the
  final chorus repeats "Then climb back up to Burrowbay" instead of "Then come on home…". The outro does sing "Come on
  home to Burrowbay". The trailer cut starts at the "So" of the last "heave, ho" (155.9 s), which Whisper's word
  timestamps locate.

## Lyrics — "Burrowbay" (credits song)

Original lyrics written for this game. Style: warm, catchy folk-pop sea shanty, D major, 108 bpm. Instruments: lead
vocal with gang vocals on the choruses, ukulele, accordion, fiddle, tin whistle, stomps and claps.

> *[Intro — tin whistle and ukulele play the Burrowbay hook]*
>
> **Verse 1**
> Nana left a shovel and a map drawn in the sand,
> A fence of driftwood posts around a little plot of land.
> She said, "The sea keeps secrets and the sand keeps secrets too,
> So dig until you find the thing that's waiting there for you."
>
> **Chorus**
> So heave, ho, down we go, deeper than the tide,
> Every layer tells a story with a lantern for a guide.
> Dig down, dig down, to the thing you love the most,
> Then climb back up to Burrowbay, the lights along the coast.
>
> **Verse 2**
> Through sugar sand and driftclay, past the smugglers' rusty keys,
> Through fossil reefs and glowing moss and ships beneath the seas,
> The crystal caves are singing and the old machine's a-hum,
> And deeper still a heartbeat, like a far-off gentle drum.
>
> **Chorus**
>
> *[Instrumental break — fiddle and whistle on the hook]*
>
> **Bridge**
> Oh, Grandmother Burrow, asleep beneath the bay,
> You carried all our houses on your shell for many a day.
> We never knew the ground we walked was beating like a heart,
> So wake up slow and walk us home, and we will do our part.
>
> **Final Chorus** (everyone)
> So heave, ho, down we go, deeper than the tide,
> Every layer tells a story with a lantern for a guide.
> Dig down, dig down, to the thing you love the most,
> Then come on home to Burrowbay, the lights along the coast.
> *(the recording sings "Then climb back up to Burrowbay" here)*
>
> **Outro**
> Come on home, come on home,
> Come on home to Burrowbay.

## Sound effects — `game/Assets/Resources/Audio/`

Every prompt ends with the same short "world" suffix (*bright stylised seaside adventure video game sound effect,
clean, close, no music, no voice*). Ambiences use a calm-ambience suffix instead. For each sound, the script records
3 takes, or n+2 takes for a sound with n variations. Odd-numbered takes use `eleven_text_to_sound_v2` and even-numbered
ones use `v3`, because neither model is better every time.

Each take is shaped before scoring:
- A 35 Hz high-pass filter removes rumble.
- Leading silence is trimmed on a 5 ms loudness envelope.
- One-hit sounds are cut before a second hit.
- The take ends where it falls 45 dB below its peak, with a faded tail.

Each take is then scored by CLAP (`laion/larger_clap_general`) on how closely it matches its description, less a few
penalties: clipping, a second hit, coming out too short, or a click at a loop seam. The best take wins (the best n, for
sounds with variations). Takes that scored poorly were re-prompted and recorded again: the dig sounds, ore_pop,
step_crystal, climb, lamp_place, ladder_place, jump and jetpack_empty.

Loudness:
- One-shots are set by their loudest 50 ms (per-sound target in `SOUNDS`).
- Loops and ambiences are set by LUFS.
- Every file is ≤ −1 dBTP, measured after encoding.

Mono loops are re-crossfaded over 0.2 s. Each ambience joins two 30 s stereo takes with 2.5 s crossfades into a 55 s
loop.

| id | length | loop? | use |
|---|---|---|---|
| **Digging** | | | |
| `dig_sand_1..4` | 0.55 s | no | carving Sugar Sand |
| `dig_clay_1..4` | 0.46–0.55 s | no | Driftclay |
| `dig_loam_1..4` | 0.31–0.55 s | no | Smuggler's Loam |
| `dig_stone_1..4` | 0.49–0.60 s | no | limestone and basalt (S4, S5) |
| `dig_crystal_1..4` | 0.49–0.70 s | no | Crystal Hollow |
| `dig_metal_1..4` | 0.60 s | no | Old Machine |
| `dig_flesh_1..4` | 0.45–0.60 s | no | Heartstone (soft, muffled, not gross) |
| `toohard_1..3` | 0.54–0.68 s | no | rock too hard for the head: clank + sparks |
| `tool_whir_loop` | 3.8 s | loop | dig-gun motor while firing |
| `tool_spinup` / `tool_spindown` | 0.90 / 0.87 s | no | start / stop firing |
| `drill_loop` | 3.8 s | loop | Auger head |
| `lance_loop` | 3.8 s | loop | Thermal Lance hiss |
| `quake_hit` | 1.54 s | no | Quake Bore pulse |
| **Pickups** | | | |
| `ore_pop_1..3` | 0.26–0.42 s | no | ore pops loose |
| `ore_collect_common` / `_rare` / `_gem` | 0.42 / 0.64 / 1.01 s | no | ore into the pack, by rarity |
| `relic_found` | 1.94 s | no | relic picked up (magic shimmer) |
| `journal_found` | 1.45 s | no | Nana's journal page (paper + chime) |
| `chest_open_wood` / `_metal` / `_ancient` | 1.25 / 0.98 / 1.64 s | no | crate / strongbox / vault-pod (pirate chest: use wood or metal) |
| `gull_bank_smash` | 1.18 s | no | ceramic Gull Bank smashed, coins spill |
| `coins_small` / `coins_big` | 0.59 / 1.44 s | no | money gained |
| `cash_register` | 0.97 s | no | selling at Shell & Sell |
| **Player** | | | |
| `step_sand_1..4` | 0.32 s | no | footsteps on sand |
| `step_wood_1..4` | 0.15–0.30 s | no | boardwalk, lift, wrecks |
| `step_stone_1..4` | 0.22–0.28 s | no | rock floors |
| `step_crystal_1..3` | 0.45 s | no | Crystal Hollow floors |
| `land_soft` / `land_hard` | 0.38 / 0.67 s | no | landing; hard = fall damage |
| `hurt_1..3` | 0.15–0.50 s | no | taking damage (bump + short grunt) |
| `blackout` | 2.27 s | no | health 0 (heartbeat, ringing, whoosh down) |
| `jump` | 0.28 s | no | jump |
| `jetpack_loop` | 3.8 s | loop | jetpack thrust |
| `jetpack_start` / `jetpack_empty` | 0.33 / 1.20 s | no | ignition / out of fuel (sputter) |
| `climb_1..3` | 0.54–0.55 s | no | climbing a ledge |
| `ladder_place` | 1.20 s | no | rope ladder dropped |
| `splash` | 1.10 s | no | water pockets (S7) |
| `heartbeat_low` | 3.8 s | loop | low health |
| **Items** | | | |
| `lamp_place` | 0.81 s | no | Lamp |
| `flare_ignite` | 1.32 s | no | Flare |
| `dynamite_fuse_loop` | 2.8 s | loop | lit Dynamite |
| `explosion_1..2` | 1.77 / 2.02 s | no | Dynamite blast |
| `coolant_drink` | 1.43 s | no | Coolant Pop (fizz, gulp, sigh) |
| `medkit` | 1.15 s | no | Med Kit |
| `recall_whoosh` | 1.59 s | no | Recall Shell |
| `magnet_hum` | 1.34 s | no | Magnet Bomb |
| `sonar_ping` | 1.48 s | no | Sonar Ping |
| `clam_lucky` | 1.04 s | no | Lucky Clam |
| **World / interface** | | | |
| `ui_click` / `ui_hover` / `ui_tab` | 0.30 / 0.03 / 0.34 s | no | buttons. Synthesised with kit.py |
| `ui_open` / `ui_close` / `ui_deny` | 0.32 / 0.35 / 0.17 s | no | panels open/close, can't afford / not allowed |
| `buy_upgrade` / `buy_item` | 1.33 / 0.39 s | no | purchases |
| `levelup` | 1.11 s | no | level up (SFX layer; `sting_levelup` is the music cue) |
| `bounty_complete` | 0.70 s | no | bounty turned in (stamp + bell) |
| `museum_donate` | 1.03 s | no | relic donated |
| `forge_hiss` | 1.44 s | no | quench |
| `forge_hammer_1..3` | 0.37–0.42 s | no | anvil strikes |
| `forge_done_ding` | 0.70 s | no | forge job finished |
| `lift_start` / `lift_loop` / `lift_stop` | 1.31 / 3.8 / 1.09 s | `lift_loop` loops | the Lift |
| `gate_rumble` / `gate_open` | 3.18 / 4.95 s | no | gate seal shaking / opening |
| `sigil_place` | 1.37 s | no | shard slotted into a gate socket |
| `heat_warning` | 0.80 s | loop | over-heat alarm (two-tone beep cycle). Synthesised |
| `bag_full` | 0.29 s | no | pack full |
| `radar_ping_near` / `radar_ping_far` | 1.00 / 2.24 s | no | radar contacts. Synthesised |
| `phone_ring` / `phone_hangup` | 2.18 / 0.28 s | no | Dex's Conch-Phone |
| `cave_in_rumble` | 2.66 s | no | cave-in / quake |
| `lava_bubble_loop` | 4.8 s | loop | positional, near lava pockets |
| `steam_vent` | 1.91 s | no | steam vents (S9) |
| `gas_hiss` | 1.90 s | no | gas pockets (S3) |
| `water_drip_1..3` | 0.74–0.90 s | no | cave drips (random, positional) |
| `gull_1..3` | 0.52–1.04 s | no | surface gulls |
| `wave_wash_1..2` | 3.55 / 3.20 s | no | shoreline waves |
| **Ambience (stereo)** | | | |
| `amb_beach` | 55 s | loop | beach / Lot 9 surface (−24 LUFS) |
| `amb_town` | 55 s | loop | boardwalk town (−25 LUFS) |
| `amb_s1` … `amb_s10` | 55 s each | loop | one per stratum: sand trickle, clay drips, loam creaks, reef echoes, vents roar, glowmoss hum & drips, wreck creaks & water, crystal chimes & wind, machine ticks & steam, heartbeat & breathing (−25 to −28 LUFS) |

## Re-running

Python 3.12 via uv. The CLAP and Whisper models download from Hugging Face the first time.

```sh
export ELEVENLABS_API_KEY=$(cat ~/.config/burrowbay/elevenlabs)
PY="uv run --python 3.12 --with numpy --with scipy --with librosa --with soundfile --with pyloudnorm --with torch --with transformers"

# music
$PY python art/audio/music.py record                 # every id without a take (title first); SEED=2 for a second take
$PY python art/audio/music.py record s5 finale        # fresh takes of these ids (with SEED=n)
$PY --with mlx-whisper python art/audio/music.py lyrics   # transcribe the song, find the final chorus for the trailer
$PY python art/audio/music.py make [ids|take]         # cut loops / master; 'make s5_2' uses that particular take
$PY python art/audio/music.py check                   # LUFS, true peak, 1-4 kHz share, loop seams
$PY python art/audio/music.py vocals                  # CLAP: any singing in the instrumentals?

# sound effects
$PY python art/audio/sfx.py                           # record whatever is missing, then pick and master all
$PY python art/audio/sfx.py record dig_sand climb     # extra takes of these (old takes are kept)
$PY python art/audio/sfx.py make [ids]                # re-pick and re-master from the takes
$PY python art/audio/sfx.py check                     # every file present, format, ≤ −1 dBTP, seams
```

Practical notes:
- The ElevenLabs account allows **2 concurrent requests**. Keep `JOBS=2` (sfx.py retries on 429; music.py does too, but
  a failed track simply needs `record <id>` again).
- Each Eleven Music text line must be ≤ 200 characters; `music.py` refuses longer ones before sending.
- This machine's ffmpeg has no libvorbis, so files are encoded with libsndfile (`soundfile`) in small blocks: one big
  write makes it crash.
- Conditioning on the title uses the newest `build/score/title_*.json` song-id. If you re-record the title, re-record
  `town_day`, `town_evening`, `s10` and `finale` too, so they keep the same hook.
