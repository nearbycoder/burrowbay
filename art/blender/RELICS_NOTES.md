# Relics — art notes

Every relic is built by a Blender script in `art/blender/` on top of `relic_kit.py` (which itself uses `common.py`).

## Running

```
blender -b --factory-startup -P art/blender/relic_<set>.py            # whole set: FBX + icons + contact sheet
ONLY=duck_admiral,sand_pail blender -b --factory-startup -P art/blender/relic_beachcomber.py
NOICON=1 ...   # export only, skip icon renders
DEBUG=1 ...    # print the heaviest parts of each relic (triangle budget)
blender -b --factory-startup -P art/blender/relic_sheets.py -- out.png fossils embers   # stack sheets for review
```

## Outputs per relic

- Model: `game/Assets/Art/Models/Relics/relic_<id>.fbx` — one mesh object named `relic_<id>`, pivot at the bounding-box centre, front faces Blender -Y (axis conversion is handled by `common.export`). Vertex colour `Col`: R = baked AO, G = edge wear, B = per-part random (same convention as the rest of the project).
- Palette fragment: `game/Assets/Art/Palette/Relics_relic_<id>.json` (written automatically by `common.export`). All new materials are prefixed `Relic_` and live in `relic_kit.py`'s `PALETTE.update`.
- Icon: `game/Assets/Resources/Icons/relic_<id>.png` — 512×512, transparent, 3/4 view, same camera/light rig for every relic, object fills ~80 %.
- Silhouette: `game/Assets/Resources/Icons/relic_<id>_sil.png` — same render flattened to #24365E at 85 % alpha (glass parts are made solid).
- Contact sheet: `art/previews/Relics/_<set>.png` — top: icons at 512; bottom: on navy at 256, at 128, silhouette at 128.

## Notes

- Glass: `message_bottle`, `glowcap_jar`, `snow_globe` and `pressure_gauge` use the shared `Glass` material, which Unity maps to `BB/Glass` (transparent), so their contents are visible in game. Icons render that glass a little denser/tinted so it reads on any UI colour.
- Emissive (palette emission > 0): spore_crown, glowcap_jar, lanternfish lure/photophores, cave_pearl, singing_crystal, crystal_harp strings, frost_rose, geode amethyst, prism rainbow, tide_rune, lullaby_stone, cog_heart core, fire_opal_idol, salamander_scale rims, ember_lantern, melted_bell hot spot, tin_robot eyes, star_sapphire star, gems, relic_buried halo. Icons render emission at ~25 % strength so colours stay saturated instead of clipping to white.
- Size: anything that came out smaller than 0.2 m on its longest side is scaled up uniformly to 0.21 m in `finalize()` (the island's trinkets are toy-sized-up).
- Triangle budget: target ~3k. A few busy pieces land at 3.2–3.5k (listed below); nothing is above 3.5k.
- Extras: `journal_page.fbx` + `Icons/journal.png` (no silhouette), `relic_buried.fbx` (the in-world 'something's buried here' pickup: twine-tied cloth bundle in a sand mound with a gold emissive halo ring and sparkles) + `Icons/relic_buried.png` as a UI stand-in.

## Inventory (id — tris — size x × y × z m)

### beachcomber — `art/blender/relic_beachcomber.py`

| id | tris | size (m) |
|---|---|---|
| message_bottle | 1442 | 0.287 × 0.14 × 0.144 |
| duck_admiral | 3038 | 0.223 × 0.248 × 0.253 |
| lost_flipflop | 1794 | 0.14 × 0.268 × 0.059 |
| sand_pail | 1598 | 0.204 × 0.204 × 0.251 |
| retro_shades | 2212 | 0.227 × 0.155 × 0.089 |

### clayfolk — `art/blender/relic_clayfolk.py`

| id | tris | size (m) |
|---|---|---|
| clay_whistle | 3128 | 0.249 × 0.141 × 0.112 |
| painted_bead | 3208 | 0.141 × 0.141 × 0.35 |
| handprint_tile | 3202 | 0.2 × 0.029 × 0.2 |
| clay_gull | 2868 | 0.148 × 0.241 × 0.149 |
| fisher_charm | 1354 | 0.21 × 0.031 × 0.167 |

### smugglers — `art/blender/relic_smugglers.py`

| id | tris | size (m) |
|---|---|---|
| brass_compass | 3276 | 0.141 × 0.238 × 0.16 |
| spyglass | 3390 | 0.409 × 0.25 × 0.193 |
| rum_jug | 1922 | 0.19 × 0.176 × 0.272 |
| smuggler_ledger | 2226 | 0.242 × 0.162 × 0.309 |
| lockpick_roll | 2058 | 0.296 × 0.07 × 0.158 |

### fossils — `art/blender/relic_fossils.py`

| id | tris | size (m) |
|---|---|---|
| ammonite | 2136 | 0.231 × 0.056 × 0.197 |
| shark_tooth | 926 | 0.196 × 0.058 × 0.21 |
| trilobite | 3206 | 0.15 × 0.22 × 0.032 |
| fossil_fern | 2706 | 0.233 × 0.042 × 0.289 |
| seacow_skull | 2936 | 0.122 × 0.215 × 0.142 |

### embers — `art/blender/relic_embers.py`

| id | tris | size (m) |
|---|---|---|
| fire_opal_idol | 2610 | 0.124 × 0.104 × 0.228 |
| obsidian_blade | 988 | 0.246 × 0.046 × 0.226 |
| melted_bell | 1758 | 0.187 × 0.178 × 0.275 |
| salamander_scale | 2114 | 0.224 × 0.083 × 0.227 |
| ember_lantern | 2530 | 0.122 × 0.122 × 0.286 |

### glowmoss — `art/blender/relic_glowmoss.py`

| id | tris | size (m) |
|---|---|---|
| glowcap_jar | 3352 | 0.138 × 0.138 × 0.22 |
| lanternfish | 2824 | 0.262 × 0.098 × 0.152 |
| spore_crown | 3300 | 0.208 × 0.218 × 0.138 |
| cave_pearl | 2956 | 0.204 × 0.2 × 0.125 |
| miner_helmet | 1670 | 0.25 × 0.28 × 0.187 |

### fleet — `art/blender/relic_fleet.py`

| id | tris | size (m) |
|---|---|---|
| captain_hat | 3252 | 0.257 × 0.258 × 0.134 |
| wheel_spoke | 2424 | 0.367 × 0.061 × 0.356 |
| golden_cutlass | 1132 | 0.385 × 0.044 × 0.291 |
| figurehead | 3046 | 0.197 × 0.157 × 0.236 |
| marigold_bell | 2914 | 0.186 × 0.186 × 0.392 |

### crystal — `art/blender/relic_crystal.py`

| id | tris | size (m) |
|---|---|---|
| singing_crystal | 1272 | 0.176 × 0.144 × 0.217 |
| prism_lens | 960 | 0.338 × 0.208 × 0.164 |
| geode_egg | 2470 | 0.251 × 0.142 × 0.199 |
| frost_rose | 2814 | 0.192 × 0.192 × 0.22 |
| crystal_harp | 1104 | 0.304 × 0.068 × 0.26 |

### machine — `art/blender/relic_machine.py`

| id | tris | size (m) |
|---|---|---|
| clockwork_bird | 3362 | 0.099 × 0.239 × 0.173 |
| cog_heart | 3482 | 0.186 × 0.068 × 0.214 |
| pressure_gauge | 2782 | 0.148 × 0.057 × 0.204 |
| gear_key | 2418 | 0.225 × 0.022 × 0.168 |
| automaton_hand | 3488 | 0.155 × 0.075 × 0.205 |

### heart — `art/blender/relic_heart.py`

| id | tris | size (m) |
|---|---|---|
| tide_rune | 1260 | 0.15 × 0.081 × 0.2 |
| barnacle_crown | 3288 | 0.207 × 0.21 × 0.132 |
| pearl_comb | 2930 | 0.2 × 0.021 × 0.166 |
| lullaby_stone | 1410 | 0.21 × 0.119 × 0.164 |
| shell_scale | 1612 | 0.217 × 0.042 × 0.12 |

### oddities — `art/blender/relic_oddities.py`

| id | tris | size (m) |
|---|---|---|
| toy_digger | 2934 | 0.274 × 0.138 × 0.187 |
| windup_crab | 2304 | 0.238 × 0.209 × 0.098 |
| yoyo | 1652 | 0.129 × 0.1 × 0.202 |
| snow_globe | 2448 | 0.194 × 0.194 × 0.21 |
| tin_robot | 3232 | 0.144 × 0.092 × 0.246 |

### treasure — `art/blender/relic_treasure.py`

| id | tris | size (m) |
|---|---|---|
| jeweled_egg | 3388 | 0.133 × 0.133 × 0.256 |
| ruby_ring | 1304 | 0.155 × 0.075 × 0.21 |
| golden_idol | 2752 | 0.225 × 0.15 × 0.205 |
| diamond_tiara | 2756 | 0.21 × 0.147 × 0.108 |
| star_sapphire | 1912 | 0.21 × 0.183 × 0.129 |

### misc — `art/blender/relic_misc.py`

| id | tris | size (m) |
|---|---|---|
| journal_page | 1910 | 0.23 × 0.051 × 0.243 |
| relic_buried | 3062 | 0.414 × 0.414 × 0.298 |
