# Burrowbay — design bible

A first-person digging incremental. You inherit Lot 9, a fenced patch of beach in the boardwalk town of Burrowbay, and
your late Nana Ottilie's dig-gun, *Old Bess*. Dig straight down through ten strata to 1000 m, haul what you find back
up, turn it into money four different ways, upgrade everything, and learn what Nana found at the bottom.

Everything here is original. It is a game in the same genre as *A Game About Digging A Hole* and shares its basic loop
(dig → carry → sell → upgrade → go deeper), but no names, characters, art, text, music or layout are taken from it.

## Pillars
1. **The dig feels physical.** Smooth carved voxel terrain, chunky debris, screen-shake, material-specific sound, ores that pop
   out and fly into your pack.
2. **Always a next thing.** At any moment there is something affordable within ~90 seconds, a bounty half done, a forge job
   finishing, a museum set one relic short, and a deeper layer teasing a new colour.
3. **A town you care about.** Eight voiced characters with arcs that pay off at 1000 m.
4. **Five times the original.** The play-test robot, which never stops to read, talk or look around, needs an hour and a
   half to two hours to reach the first ending; a person should take two to three times that. Then there are two better
   endings to gather for, everything else to finish, and New Tide prestige.

## World layout (metres, Unity: +Y up, 1 unit = 1 m)
- Beach surface is y = 0. **Lot 9** (the diggable claim) is x,z ∈ [-16, 16], centred on the origin. Outside it the ground is
  ordinary static terrain. The claim is ringed by Nana's driftwood fence posts with rope, with a gap at the foot of the stairs.
- **Boardwalk town** sits north of the claim (z ≈ 24…70) on raised boardwalk planks (y ≈ 0.6). Ocean to the south (z < -40),
  dunes and palms east/west. A lighthouse on the rocks to the south-east. A pier runs south from the town's west end.
- The **Lift** (built by the Mayor's projects) is a timber headframe tower at the claim's north edge (x 0, z 15) with stations
  that drop to each unlocked depth.

### Strata (each 0.25 m voxel knows its depth; hardness = minimum tool tier)
| # | Name | Depth (m) | Hardness | Look | Hazard |
|---|------|-----------|----------|------|--------|
| 1 | Sugar Sand | 0–40 | 1 | pale gold sand, shell flecks | none |
| 2 | Driftclay | 40–100 | 1 | terracotta clay, wavy bands | falls hurt |
| 3 | Smuggler's Loam | 100–180 | 2 | dark loam, roots, buried planks | gas pockets |
| 4 | Fossil Reef | 180–270 | 3 | cream limestone with coral fossils | gate 1 at 180 |
| 5 | Basalt Vents | 270–370 | 3 | black hex basalt, glowing cracks | **heat**, lava pockets |
| 6 | Glowmoss Caverns | 370–480 | 4 | blue-green rock, glowing moss, big open caves | gate 2 at 370, spores |
| 7 | Sunken Fleet | 480–600 | 4 | wet slate, wrecked galleons embedded | water pockets (slow) |
| 8 | Crystal Hollow | 600–720 | 5 | violet/blue crystal geodes | gate 3 at 600, cold |
| 9 | Old Machine | 720–850 | 5 | verdigris metal plates, giant gears | steam vents |
| 10 | The Heartstone | 850–1000 | 6 | pearly pink living rock, slow pulse | gate 4 at 850, **heat+pulse** |

**Gates** are horizontal seals spanning the claim at 180, 370, 600 and 850 m. Each needs a **Sigil** assembled from three
**Sigil Shards** found in the stratum above it; you slot the shards into three sockets on the seal. The radar marks a shard
of the seal in your way from 22 m off, and from anywhere once you've stood at that seal. A row under the depth counts them.

**Anchor pins** (`Pins.cs`): four great iron pins at the corners of the lot, 876 to 945 m down, nail Grandmother Burrow in
place. Dig the rock away all round one and she pushes it out, and Juni pays for the iron. The Heartpearl stays dim until all
four are gone. They stand in the Heartstone, so only the Quake Bore can do it: that's what the last and dearest tool is for.

## Core loop and meters
- **Dig**: hold fire. Each bite carves a sphere: its width comes from the head and its size level, and bites a second from
  the Motor, divided by how tough the rock is (`Stratum.tough`). An outline on the rock shows what the next bite takes, and
  goes red where this head can't cut. Looking down, bites are shallow and wide, so you sink with the floor.
- **Pack**: ores go into the pack (slots, upgradeable). Full pack → ore pops loose and stays on the ground. Ore a bounty
  wants is put by for Pike instead of being sold with the rest.
- **Heat**: rises below 270 m, faster near lava; above max you take damage. Coolant upgrades, Coolant Pops, and the
  *Frost* charm help.
- **Health**: fall damage, heat, gas, steam. At 0 you black out and wake at the surface, losing half your pack.
- **Fuel**: jetpack fuel (once bought). Recharges whenever it's off, fully at the surface or a lift station.
- Getting up: hold jump against any dug wall to climb it, or use a rope ladder, the jetpack, a Recall Shell or a Lift station.

## Four ways to earn money
1. **Sell** — Marge's *Shell & Sell* shack buys ores and spare relics. Three **Hot Picks** a day (×2–×3) rotate every
   8 minutes of play, shown on her chalkboard and the HUD.
2. **Bounties** — Captain Pike's *Bounty Board* at the harbour hut. Three open contracts: deliver N of an ore (pays 2–3×
   value), reach a depth, find a relic, place lamps, open chests, survive heat for N seconds. Story bounties from every
   character are pinned in gold.
3. **Museum** — Professor Finch's *Curio Museum*. Donate relics (60 relics in 12 sets of 5). Each exhibit brings visitors
   who pay **tickets every few seconds while you play** (and up to 2 hours while away). A finished set doubles that set's
   income and grants a permanent perk.
4. **Forge** — Juni's *Ember & Anvil*. Smelt ores into ingots (worth ×1.6, takes time) and craft **Commissions**: jewelry
   recipes (e.g. 2 Silver ingots + 1 Pearl → Tide Ring) that townsfolk pay big for. Up to 3 forge slots run while you dig.

Bonus money: buried chests (crate, strongbox, pirate chest, vault-pod), ceramic **Gull Banks** (smash for cash), and the
daily *Lucky Dig* pocket.

## Upgrades (five layers deep)
1. **Tool heads (6)** at Dex's *Gearworks*: Trowel (tier 1) → Spade (2) → Pickaxe (3) → Auger (4) → Thermal Lance (5) →
   Quake Bore (6). Each has five **sizes**, and a new head's smallest bite is already wider than the last one's widest. All
   but the Trowel have a **trick** (Heave, Shatter, Bore, Long Reach, Aftershock). Every head taken to size 5 makes all of
   them 5% faster for good.
2. **Gear (9 lines × 10 levels)**: Motor (bites a second with any head), Pack, Boots (jump, climb & fall), Jetpack (fuel &
   speed), Lantern, Radar, Vest (health), Magnet, Coolant. Levels 5 and 10 of each bring a new **ability**, such as Ground
   Pound, Glint or the Gull Courier (`GearDef.At5` / `At10`).
3. **Consumables (10)**: Lamp, Rope Ladder, Dynamite, Coolant Pop, Med Kit, Flare, Recall Shell, Magnet Bomb, Sonar Ping,
   Lucky Clam. Hotbar slots 1–0.
4. **Charms (24)**: found in chests, bought from Pebble, or rewarded by bounties. 1 slot at start, up to 5 (Knacks + projects).
5. **Knacks (3 trees × 8)**: Digger, Prospector, Merchant. You earn a Knack point every level; XP comes from digging,
   selling and finding things.
6. **Town projects (12)** funded at the Mayor's kiosk: five Lift stations (100/270/480/720/845 m), Forge II/III, Museum East
   & West wings, Market Stall (more Hot Picks), Bounty Board II (4 contracts), Pebble's Burrow shop at 480 m.
   The HUD tracks one **goal** under the wallet (`Goal.cs`): whatever helps most for its price, or the upgrade you click in a
   shop while you're short of it. The play-test robot buys by the same suggestions.
7. **New Tide** (prestige) after an ending: the island drifts; keep your level, charms and knacks, earn **Tide Pearls** for
   permanent multipliers, ore layouts reshuffle. Money, gear and the museum start over: a full museum would pay for the first
   three heads before you'd dug a hole.

## Content tables (ids are used by code, art and audio — keep them)
### Ores (24) — `ore_<id>`
sea_glass, sand_dollar, coal, copper, tin, amber, iron, silver, pearl, gold, coralite, obsidian, ruby, glowcap_emerald,
moonstone, doubloon, platinum, sapphire, amethyst, mythril, aurum_gear, starmetal, heartstone_shard, prismite (rare, any depth below 270 m).

### Relics (60, 12 sets) — `relic_<id>`
- **beachcomber** (S1): message_bottle, duck_admiral, lost_flipflop, sand_pail, retro_shades
- **clayfolk** (S2): clay_whistle, painted_bead, handprint_tile, clay_gull, fisher_charm
- **smugglers** (S3): brass_compass, spyglass, rum_jug, smuggler_ledger, lockpick_roll
- **fossils** (S4): ammonite, shark_tooth, trilobite, fossil_fern, seacow_skull
- **embers** (S5): fire_opal_idol, obsidian_blade, melted_bell, salamander_scale, ember_lantern
- **glowmoss** (S6): glowcap_jar, lanternfish, spore_crown, cave_pearl, miner_helmet
- **fleet** (S7): captain_hat, wheel_spoke, golden_cutlass, figurehead, marigold_bell
- **crystal** (S8): singing_crystal, prism_lens, geode_egg, frost_rose, crystal_harp
- **machine** (S9): clockwork_bird, cog_heart, pressure_gauge, gear_key, automaton_hand
- **heart** (S10): tide_rune, barnacle_crown, pearl_comb, lullaby_stone, shell_scale
- **oddities** (any): toy_digger, windup_crab, yoyo, snow_globe, tin_robot
- **treasure** (rare, deep): jeweled_egg, ruby_ring, golden_idol, diamond_tiara, star_sapphire

Also: **Nana's journal pages** `journal_1…12` (one or two per stratum, voiced by Nana), **Sigil shards** `sigil_<gate>_<1-3>`,
chests `chest_crate|strongbox|pirate|vault`, `gull_bank`.

### Tool heads — `head_trowel, head_spade, head_pick, head_auger, head_lance, head_quake`
### Consumables — `item_lamp, item_ladder, item_dynamite, item_coolant, item_medkit, item_flare, item_recall, item_magnet, item_sonar, item_clam`

## Characters (all voiced)
| id | Name | Role | Voice / personality |
|----|------|------|---------------------|
| `pike` | Captain Hollis "Barnacle" Pike | Harbour master, bounty board, Nana's old friend, narrator of legends | gravelly old sailor, warm, tall tales, calls you "sprout" |
| `marge` | Marge Tolliver | Runs Shell & Sell; buys everything | brisk, sharp-tongued, secretly soft, haggler, calls everything "junk" until it's shiny |
| `dex` | Dex Kettleby | Inventor at Gearworks; sells heads/gear; radios you underground on the Conch-Phone | fast-talking, excitable, puns, safety-third |
| `finch` | Prof. Odile Finch | Curator of the Curio Museum; believes the island is alive | precise, dramatic about history, gasps at relics |
| `juni` | Juniper "Juni" Vale | Teen smith at Ember & Anvil, Marge's niece | dry wit, ambitious, wants to forge a crown fit for the sea |
| `mayor` | Mayor Bartholomew Pudge | Town projects; scheming to sell the island to resort developers, comes around | pompous, verbose, ribbon-cutting obsessed |
| `pebble` | Pebble | Ancient talking mole with spectacles; meets you at 370 m; runs Pebble's Burrow shop | slow, kind, speaks in riddles and food metaphors |
| `nana` | Nana Ottilie | Your late grandmother, heard only in journal pages | cheerful, adventurous, loving, a little mysterious |
| `hum` | The Hum (Grandmother Burrow) | The island itself: a colossal sleeping hermit crab; speaks only at 850 m+ | vast, slow, echoing, gentle |

**The secret**: Burrowbay is the shell of Grandmother Burrow, a colossal hermit crab asleep for 300 years. Nana reached
her heart — the **Heartpearl** — and chose to leave it. The Mayor's resort plan would anchor the island with pylons and
kill her. Ending A (**Take the Heartpearl**): you're rich; the island settles and the town shrinks to a sandbar (bittersweet).
Ending B (**Wake her gently**, needs all 12 journal pages + museum Heart set): she wakes, walks the island to new
waters → **New Tide**. Ending C (secret, all 60 relics): Juni's Sea Crown is placed on the Heartpearl; Grandmother Burrow
sings; true credits with the vocal song.

## Dialogue system
Lines live in `game/Assets/Resources/Dialog/dialog.json`:
```json
{ "lines": [ { "id": "marge.greet.1", "who": "marge", "text": "...", "mood": "neutral|happy|angry|sad|surprised|thinking" } ] }
```
Voice clips are `game/Assets/Resources/Voice/<id>.ogg` (or .mp3). The code plays a **beat** by id prefix: `marge.greet`
picks one of `marge.greet.1…N` at random; a **scene** (`ch.arrival`) plays `ch.arrival.1, .2, …` in order (each line has
its own speaker). Required beats are listed in `docs/DIALOG_BEATS.md`.

## Art pipeline
- Every model is a Python script in `art/blender/` built on `common.py` (metres, Z up, −Y is the model's front, pivot at
  the base centre). Run `blender -b --factory-startup -P art/blender/<script>.py`.
- `common.export(name, objs, sub='<Group>')` writes `game/Assets/Art/Models/<Group>/<name>.fbx` and a palette fragment
  in `game/Assets/Art/Palette/`. Materials are flat palette colours (+ vertex AO from `bake_ao`), turned into `BB/Prop`
  materials in Unity by name. Add new palette entries in your own script with `common.PALETTE.update({...})` — never
  rename existing ones.
- Look: bright, chunky, stylised "toy-premium" (rounded bevels, saturated sunny colours, soft AO), readable silhouettes.
- Preview every model with `common.preview(...)` into `art/previews/<Group>/<name>.png` and check it.
- Icons: transparent 512² renders in `game/Assets/Resources/Icons/<id>.png`. Portraits: `game/Assets/Resources/Portraits/<who>_<mood>.png` (1024², transparent).

## Audio pipeline (ElevenLabs)
- Scripts in `art/audio/`: `music.py` (Eleven Music), `sfx.py` (sound generation), `voices.py` (eleven_v3 TTS).
  The API key comes from the `ELEVENLABS_API_KEY` environment variable — never commit it.
- Music → `game/Assets/Score/<id>.ogg` (git-ignored; ElevenLabs terms), SFX → `game/Assets/Resources/Audio/<id>.ogg`,
  voices → `game/Assets/Resources/Voice/<id>.ogg`.
