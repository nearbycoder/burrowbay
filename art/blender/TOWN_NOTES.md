# Town & beach models — notes for the game

All models are built by Blender scripts. Each script can rebuild everything or just the models you name:
`blender -b --factory-startup -P art/blender/<script>.py [-- name ...]`

| Script | Models |
|---|---|
| `town_kit.py` | shared helpers (clapboard shacks, roofs, awnings, bunting, text, rocks, hulls…) and the `Town_*` palette |
| `town_shops.py` | shop_sell, chalkboard, shop_gear, shop_forge, shop_bounty, bounty_board, shop_mayor |
| `town_museum.py` | shop_museum, museum_plinth, museum_case |
| `town_lot9.py` | lot9_shed, fence_post, rope_span, lot9_sign, lift_tower, lift_cage |
| `town_projects.py` | town-project rewards: market_stall, museum_wing, forge_chimney, forge_bellows, charm_case, charm_cabinet, charm_vault, pebble_sign. A full run also tiles their previews into `art/previews/Town/_projects.png` (or run `-- _sheet` on its own). |
| `env_landmarks.py` | lighthouse, pier_section, pier_end, boat_dinghy, boat_fishing, boardwalk_tile, boardwalk_rail, boardwalk_stairs |
| `env_beach.py` | palms, umbrellas, chair, towel, rocks, grass, driftwood, crate, barrel, lantern_post, bench, buoy, lifeguard_tower, sandcastle, beach_ball, bucket_spade, trash_can, flower_planter, bunting |
| `town_overview.py` | imports the FBX files and renders `art/previews/Town/_overview.png` and `_overview_street.png` (run it last) |

Conventions: 1 unit = 1 m, the front (door, counter or sign side) faces Blender −Y, Z is up, and the pivot is at the base centre unless the table says otherwise. Each named child is its own mesh object in the FBX. Most children have their origin at the model pivot. The exceptions (Board, Wheel, Drum, Cable, BarFront, BarBack) are listed in the table.
Materials are flat palette colours. New ones are all prefixed `Town_` and added through `PALETTE.update` in `town_kit.py`. `common.export` writes them into the `Art/Palette/<sub>_<name>.json` fragments.
Emissive materials: `Town_Ember`, `Town_EmberHot`, `Town_Lamp`, `Town_Bulb`, and the charm gems `Town_CharmRuby`, `Town_CharmSapphire`, `Town_CharmJade` (emission 3). The transparent material is the existing `Glass`.
Vertex colour `Col` holds the baked AO (R), edge wear (G) and per-part random (B). Every mesh has box UVs at 0.5 tiles per metre. The two `Board` meshes have 0–1 UVs across the face instead.

## Town — `game/Assets/Art/Models/Town/`
Footprint is w × d × h in metres (X × Y × Z). It covers everything, including signs, smoke and porches.

| FBX | w × d × h | tris | Named children / notes |
|---|---|---|---|
| `shop_sell` | 6.3 × 6.1 × 5.6 | 25.8k | `Body`, `Sign` (shell + "SHELL & SELL"), `Deco` (bunting, starfish net). Porch deck top at z 0.35. The counter window faces −Y, with the counter top at z ≈ 1.4, x ≈ +0.55, y ≈ −1.45. |
| `chalkboard` | 0.8 × 0.6 × 1.2 | 2.0k | `Frame`, **`Board`**: the dark chalk face (Town_Chalk) with its origin at the face centre (≈ 0, −0.15, 0.60). It is 0.66 × 0.74 m. The A-frame leans the face back 12° (top towards +Y), so the face normal is −Y tilted 12° up. UVs are 0–1. |
| `shop_gear` | 7.0 × 6.4 × 8.3 | 28.5k | `Body`, `Sign` (big gear + "GEARWORKS"), `Chimney`, `Smoke` (puff spheres, safe to animate or hide), `Deco` (string lights, emissive bulbs). The service window is 3.4 m wide and shows the tool pegboard inside. Counter at z ≈ 1.3. |
| `shop_forge` | 7.1 × 6.4 × 9.6 | 23.5k | `Body`, **`Glow`** (emissive furnace mouth + embers, at ≈ x 2.45, y −2.6, z 0.6; a good spot for a point light), `Smoke` (on the 7 m chimney), `Sign`. The yard is a stone deck at z 0.3, and the anvil is at (0, −1.9). |
| `shop_bounty` | 5.0 × 5.1 × 6.2 | 20.1k | `Body`, `Sign` ("HARBOUR MASTER"), `Deco` (nautical bunting). Porch top at z 0.45. Place `bounty_board` next to it. |
| `bounty_board` | 3.1 × 1.0 × 3.2 | 3.1k | `Frame`, **`Board`**: the cork face (Town_Cork), 2.34 × 1.56 m, vertical, facing −Y. Origin at the face centre (0, −0.02, 1.55). UVs are 0–1. |
| `shop_mayor` | 5.1 × 5.5 × 7.0 | 17.5k | `Body` (octagonal kiosk, counter on the −Y half at z ≈ 1.5, resort model under a `Glass` dome at front-left), `Sign` ("TOWN PROJECTS" + ribbon & scissors), `Deco` (bunting). |
| `shop_museum` | 12.7 × 11.5 × 15.4 | 32.0k | `Body`. It is the hero building and runs over the 25k budget. Podium top at z 0.5, and the steps lead down to −Y. The double doors (2.2 × 3.0) are at (0, −2.8). The two ground-floor display windows use the transparent `Glass` material, with exhibits behind them at x ±3.6. The clock tower has 4 clock faces. |
| `museum_plinth` | 0.8 × 0.8 × 1.0 | 0.4k | `Plinth`. The red velvet top is at **z 1.015**, so exhibits go there. |
| `museum_case` | 1.4 × 0.8 × 1.4 | 1.0k | `Case`, **`Glass`** (the glass box, a separate child). The velvet bed is at **z 0.94**, and the inside is 1.24 × 0.69 × 0.4 m. |
| `lot9_shed` | 3.2 × 2.9 × 3.1 | 7.9k | `Body`. "NANA OTTILIE" is painted above the door, which faces −Y at x +0.35. |
| `fence_post` | 0.3 × 0.3 × 1.1 | 0.9k | `Post`. The rope lashing is at z 0.93, with a rope eye at (0, −0.16, 0.93). |
| `rope_span` | 4.0 × 0.1 × 0.5 | 1.6k | `Rope`. The pivot is the **midpoint between the two posts at ground level**. The rope ends are at (±2, 0, 0.93), which matches `fence_post`, so put posts at 4 m centres and a span at each midpoint, rotated along the line. |
| `lot9_sign` | 2.8 × 0.6 × 2.2 | 3.0k | `Sign` ("LOT 9" / "NANA'S CLAIM", with a spade and pail). |
| `lift_tower` | 4.6 × 5.8 × 13.9 | 29.5k | `Frame` (headframe, 4.4 × 4.4 ground collar, 0.3 high, around an open 3 × 3 shaft mouth at the origin), `Sign` ("THE LIFT" and lanterns at both ends). It is open at −Y and +Y, so you can walk straight through. **`Wheel`**: the sheave wheel, origin at its axle (0, 1.08, 12.75); spin it about local **X**. **`Drum`**: the winch drum, on a platform 5.5 m up at +Y, origin at its axle (0, 2.45, 6.35); spin it about local **X**, the other way and 1.9 times as fast. **`Cable`**: origin at (0, 0, 12.75), runs 1 m straight down the middle; scale Z to the cable length so it meets the cage hook (the cage hook is 2.98 m above the cage floor). |
| `lift_cage` | 2.7 × 2.7 × 3.1 | 5.4k | `Cage`. The floor bottom is the pivot and the walking surface is at z 0.18. Railings are on the two sides; −Y and +Y are open. **`BarFront`**, **`BarBack`**: the striped safety bars across the two ends, shut, with their origins at the hinges (1.14, ∓1.24, 1.02); turn them about Y to lift them. The hook ring is at (0, 0, 2.98). Lever post at front-right. |
| `_overview.png` | – | – | Preview only: the plaza layout, plus a street-level view in `_overview_street.png`. |

## Town projects — `game/Assets/Art/Models/Town/` (from `town_projects.py`)
These appear in town when the player funds a project at the Mayor's kiosk. Pivot is the base centre on the ground and the front faces −Y, as for the other town models. Sizes include smoke.

| FBX | w × d × h | tris | Named children / notes |
|---|---|---|---|
| `market_stall` | 3.0 × 1.9 × 2.9 | 8.2k | `Stall`. Marge's stall: coral/white striped awning on four white posts (high at the back), seafoam counter with starfish. The counter top is at **z 0.95**, spanning x ±1.3 and y −0.8…−0.04. It holds a crate of shells (x −0.82), fish on ice (x +0.12) and a small shell crate with a "$" tag (x +0.88). The two-sided "MARGE'S" sign hangs under the front beam at (0, −0.9, 1.66). The tub, crates and stool sit behind the counter. |
| `museum_wing` | 6.0 × 6.5 × 4.2 | 11.1k | `Wing`. Single-storey annex in the Curio Museum style: cream sandstone, white quoins and cornice, a sky-blue frieze with a gold fillet, and a teal pyramid roof with a gold finial. It is mirror-symmetric in X with no text, so the same FBX works on both sides of the museum (turn it 180° only if you want the portico facing the other way). The podium top is at z 0.4. The two-column portico with a pediment and gold shell is at y ≈ −2.6. The arched front display window (`Glass`) is centred at x 0 with an exhibit behind it: a marble plinth at (0, −1.5) with a gold urn on a red velvet top at z ≈ 1.32. Each side wall has one arched `Glass` window. |
| `forge_chimney` | 1.4 × 1.5 × 8.9 | 4.8k | `Chimney` (stone base, brick shaft, cap top at z 7.04), **`Glow`** (the emissive ember band behind iron grille bars at z 5.75–6.1, plus a glowing slit under the little clean-out door at (0, −0.72, 0.19)), `Smoke` (static puffs from z 7.1 up to 8.9; hide or bob them). The masonry is 7.0 m tall, close to the 7.2 m `shop_forge` chimney. |
| `forge_bellows` | 2.2 × 1.2 × 1.6 | 5.5k | `Bellows` (stone base with its top at z 0.55, a "III" brass plaque on the front, dark wood boards with pleated tan leather, brass nozzle, rocker post with lever, chain and stone counterweight), **`Glow`** (the coals in the iron pan centred at (−0.72, 0, 0.7); a good spot for a point light). The top board hinges at x −0.37 and opens 15°. To pump it, rotate the top board about Y at the hinge (it is part of `Bellows`, so you would need to split it first). |
| `charm_case` | 1.2 × 0.8 × 1.4 | 2.8k | `Case` (walnut stand on turned legs, brass frame, brass knob), `Charms` (3 gold-bezel gems, ruby/sapphire/jade, on red velvet cushions at x −0.3/0/+0.3, y −0.02, z ≈ 1.03, tilted back 35°), **`Glass`** (the glass box). The velvet bed top is at z ≈ 0.94. |
| `charm_cabinet` | 1.4 × 0.7 × 2.1 | 5.3k | `Cabinet` (walnut curio with an oak drawer, a purple velvet back, and a crest with a gold shell), `Charms` (9 gems, 3 per shelf on velvet stands at x −0.36/0/+0.36, y −0.02; shelf tops at z 0.60, 1.02 and 1.42; each gem is centred 0.135 above its shelf top), **`Glass`** (the two door panes, at y −0.33). |
| `charm_vault` | 1.6 × 1.1 × 2.3 | 8.4k | `Vault` (teal enamel safe with brass corner straps, rivets, side panels, a crest with a gold shell and finial, ball feet and a blank brass plate), `Charms` (3 gems behind the porthole at y −0.48, around (0, 1.02), plus the red lamp at (−0.52, −0.45, 1.68)), **`Glass`** (porthole disc, r 0.23, at y −0.56). The round door is centred at (0, −0.43…−0.57, 1.02) with r 0.52 and has a three-spoke gold handle. The hinges are on the left (−X). |
| `pebble_sign` | 1.0 × 0.5 × 1.5 | 2.7k | `Sign`. A post with three skew planks: "PEBBLE'S" (white) on the top plank at z 1.2, a pink mole paw print, and an arrow plank pointing +X with "SHOP". The board front is at y −0.045. A dug-earth mound and four pebbles sit at the foot (they make up the 0.5 m depth), so stand it straight on sand. |
| `_projects.png` | – | – | Preview contact sheet in this order: stall, wing, chimney, bellows / case, cabinet, vault, sign. |

## Environment — `game/Assets/Art/Models/Env/`
| FBX | w × d × h | tris | Named children / notes |
|---|---|---|---|
| `lighthouse` | 14.1 × 13.8 × 23.5 | 9.1k | `Tower` (rocks, striped tower, gallery, dome), **`Lamp`** (emissive, centre ≈ (0, 0, 19.25); a good spot for a rotating spotlight), `Glass` (lamp-room glazing). The door faces −Y. |
| `pier_section` | 4.5 × 6.1 × 6.6 | 7.4k | `Pier`. The **pivot is the deck-top centre**: the deck top is at z 0 and the pilings go down to −5. The deck is 4 m wide (X) by 6 m long (Y), so chain sections at 6 m along Y. There is a lantern on the +X rail. |
| `pier_end` | 4.7 × 6.3 × 8.1 | 11.0k | `Pier`. Same pivot as `pier_section`. The −Y end is closed, with bollards, a lamp post, a life ring, a bench, and a ladder down to the water at −Y. |
| `boat_dinghy` | 1.4 × 3.8 × 0.7 | 3.4k | `Hull`. The **pivot is at the height of the sides amidships**: the keel is at −0.5, the floor at −0.3 and the bow points −Y. She rides the swell with the water at −0.38 (`Swell.Float`), so her floor stays dry. |
| `boat_fishing` | 3.4 × 8.0 × 6.4 | 14.0k | `Boat` ("THE STUBBORN CLAM" on both bows and the stern). The **pivot is at the height of the sides amidships**: the keel is at −1.3, the deck at z −0.42 and the bow points −Y. She rides the swell with the water at −0.55. The mast lamp is emissive. |
| `boardwalk_tile` | 4.0 × 4.0 × 0.6 | 1.8k | `Tile`. Sand level is z 0, and the **deck top is at 0.6**. Tiles join seamlessly on a 4 m grid. |
| `boardwalk_rail` | 4.1 × 0.2 × 1.2 | 1.1k | `Rail`. Its base sits on the deck (z 0 = deck top), spanning x −2…+2, with posts at x −2 and 0. Put one every 4 m. |
| `boardwalk_stairs` | 2.3 × 1.4 × 1.9 | 0.6k | `Stairs`. The pivot is on the sand directly under the top edge. The steps run down towards −Y, from the 0.6 m deck to the sand. |
| `palm_a` / `palm_b` / `palm_c` | 5.3 × 5.2 × 8.5 / 6.5 × 6.9 × 10.2 / 4.3 × 4.1 × 6.6 | 3.6k / 3.9k / 3.3k | `Palm`. The fronds are two-sided leaf meshes. |
| `umbrella_a` / `umbrella_b` | 2.6 × 2.6 × 2.9 / 2.9 × 2.9 × 3.0 | 1.3k / 1.6k | `Umbrella` (red/white; blue/lemon tilted 10°). The pole goes 0.3 m into the sand. |
| `beach_chair` | 0.8 × 1.2 × 0.9 | 0.7k | `Chair` |
| `beach_towel` | 0.9 × 1.9 × 0.1 | 0.3k | `Towel` |
| `rock_a` … `rock_e` | 2.1 × 2.2 × 0.8 · 4.0 × 3.6 × 1.1 · 1.7 × 1.3 × 0.7 · 5.1 × 5.1 × 1.3 · 2.9 × 2.1 × 1.8 | 0.2–0.6k | `Rock` |
| `dune_grass_a` / `_b` | 1.5 × 1.4 × 0.9 / 2.3 × 2.4 × 1.3 | 0.9k / 1.4k | `Grass` (two-sided blades) |
| `driftwood_a` / `_b` | 2.8 × 0.7 × 0.6 / 1.8 × 1.6 × 0.5 | 0.8k / 1.4k | `Wood` |
| `crate` | 0.9 × 0.9 × 0.8 | 2.3k | `Crate` |
| `barrel` | 0.7 × 0.7 × 1.0 | 1.5k | `Barrel` |
| `lantern_post` | 5.2 × 0.4 × 3.8 | 2.5k | `Post` (3.2 m post, lantern on top), **`Bulbs`** (emissive string-light swags hanging to x ±2.6 at z 2.5). The hook rings for longer light strings are at (±0.62, 0, 2.75). |
| `bench` | 1.8 × 0.6 × 0.9 | 0.5k | `Bench` (seat faces −Y) |
| `buoy` | 1.0 × 1.0 × 2.6 | 0.7k | `Buoy`. The pivot is on the waterline. The light is emissive. |
| `lifeguard_tower` | 3.6 × 6.5 × 6.2 | 7.9k | `Tower` (the ramp runs down to −Y) |
| `sandcastle` | 2.7 × 2.7 × 1.6 | 2.1k | `Castle` |
| `beach_ball` | 0.4 × 0.4 × 0.4 | 0.7k | `Ball` |
| `bucket_spade` | 0.7 × 0.3 × 0.4 | 0.5k | `Bucket` |
| `trash_can` | 0.7 × 0.7 × 1.1 | 2.0k | `Bin` |
| `flower_planter` | 1.3 × 0.6 × 0.8 | 1.9k | `Planter` |
| `bunting` | 6.0 × 0.1 × 0.8 | 0.6k | `Bunting`. The **pivot is the midpoint between the two attach points**, which are at (±3, 0, 0). The flags hang down to −0.76. |

## Known limits
- Over budget: the museum (32k) and Gearworks (28.5k), against a target of about 25k. All props except the palms (3.3–3.9k) are under 3k. The other buildings range from 17.5k to 25.8k.
- `Glass` is opaque white in the EEVEE previews. Exhibits only show through the museum display windows if the Unity `Glass` material is transparent.
- Smoke puffs are static spheres. Hide them or bob them in code.
- Town projects: `museum_wing` (11.1k) is within its 15k allowance. `market_stall` (8.2k) and `charm_vault` (8.4k) are slightly over the 8k prop target. The others are 2.7k–5.5k.
