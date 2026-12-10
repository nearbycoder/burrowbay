# Town & beach models — notes for the game

All models are built by Blender scripts. Each script can rebuild everything or just the models you name:
`blender -b --factory-startup -P art/blender/<script>.py [-- name ...]`

| Script | Models |
|---|---|
| `town_kit.py` | shared helpers (clapboard shacks, roofs, awnings, bunting, text, rocks, hulls…) and the `Town_*` palette |
| `town_shops.py` | shop_sell, chalkboard, shop_gear, shop_forge, shop_bounty, bounty_board, shop_mayor |
| `town_museum.py` | shop_museum, museum_plinth, museum_case |
| `town_lot9.py` | lot9_shed, fence_post, rope_span, lot9_sign, lift_tower, lift_cage |
| `env_landmarks.py` | lighthouse, pier_section, pier_end, boat_dinghy, boat_fishing, boardwalk_tile, boardwalk_rail, boardwalk_stairs |
| `env_beach.py` | palms, umbrellas, chair, towel, rocks, grass, driftwood, crate, barrel, lantern_post, bench, buoy, lifeguard_tower, sandcastle, beach_ball, bucket_spade, trash_can, flower_planter, bunting |
| `town_overview.py` | imports the FBX files and renders `art/previews/Town/_overview.png` and `_overview_street.png` (run it last) |

Conventions: 1 unit = 1 m, the front (door, counter or sign side) faces Blender −Y, Z is up, and the pivot is at the base centre unless the table says otherwise. Each named child is its own mesh object in the FBX. Most children have their origin at the model pivot. The exceptions (Board, Wheel, Cable) are listed in the table.
Materials are flat palette colours. New ones are all prefixed `Town_` and added through `PALETTE.update` in `town_kit.py`. `common.export` writes them into the `Art/Palette/<sub>_<name>.json` fragments.
Emissive materials: `Town_Ember`, `Town_EmberHot`, `Town_Lamp`, `Town_Bulb`. The transparent material is the existing `Glass`.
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
| `lift_tower` | 4.6 × 9.7 × 13.9 | 21.1k | `Frame` (headframe, 4.4 × 4.4 ground collar around a 3 × 3 dark shaft mouth at the origin, winch house behind at +Y ≈ 6.4), `Sign` ("THE LIFT", lanterns). **`Wheel`**: the sheave wheel, origin at its axle (0, 0, 12.75); spin it about local **X**. **`Cable`**: origin at (0, −1.08, 12.75), runs 1 m straight down; scale Z to the cable length so it meets the cage hook (the cage hook is 2.98 m above the cage floor). The chained entrance faces −Y. |
| `lift_cage` | 2.7 × 2.7 × 3.1 | 4.7k | `Cage`. The floor bottom is the pivot and the walking surface is at z 0.18. Railings are on the back and sides, and the open front (−Y) has a drop bar. The hook ring is at (0, 0, 2.98). Lever post at front-right. |
| `_overview.png` | – | – | Preview only: the plaza layout, plus a street-level view in `_overview_street.png`. |

## Environment — `game/Assets/Art/Models/Env/`
| FBX | w × d × h | tris | Named children / notes |
|---|---|---|---|
| `lighthouse` | 14.1 × 13.8 × 23.5 | 9.1k | `Tower` (rocks, striped tower, gallery, dome), **`Lamp`** (emissive, centre ≈ (0, 0, 19.25); a good spot for a rotating spotlight), `Glass` (lamp-room glazing). The door faces −Y. |
| `pier_section` | 4.5 × 6.1 × 6.6 | 7.4k | `Pier`. The **pivot is the deck-top centre**: the deck top is at z 0 and the pilings go down to −5. The deck is 4 m wide (X) by 6 m long (Y), so chain sections at 6 m along Y. There is a lantern on the +X rail. |
| `pier_end` | 4.7 × 6.3 × 8.1 | 11.0k | `Pier`. Same pivot as `pier_section`. The −Y end is closed, with bollards, a lamp post, a life ring, a bench, and a ladder down to the water at −Y. |
| `boat_dinghy` | 1.4 × 3.8 × 0.7 | 3.4k | `Hull`. The **pivot is on the waterline**: the keel is at −0.5 and the bow points −Y. |
| `boat_fishing` | 3.4 × 8.0 × 6.4 | 14.0k | `Boat` ("THE STUBBORN CLAM" on both bows and the stern). The **pivot is on the waterline**: the keel is at −1.3, the deck at z −0.42 and the bow points −Y. The mast lamp is emissive. |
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
