# Burrowbay characters — notes

All characters are built from Blender Python scripts (`art/blender/char_<id>.py`). They share a toolkit (`char_kit.py`) for SDF sculpting, faces, hands, the rig, the FBX export, previews and portraits. `common.py` is not modified, and every new material is a `Char_*` entry added in `char_kit.py`.

```
blender -b --factory-startup -P art/blender/char_<id>.py   # export FBX + preview + 6 portraits (1024) + FBX round-trip check
VIEW=prev  ...                                             # full-body preview only
VIEW=port ONLY=happy,sad ...                               # quick 512 test portraits
blender -b --factory-startup -P art/blender/char_lineup.py # re-imports every FBX -> art/previews/Chars/_lineup.png
blender -b --factory-startup -P art/blender/char_hum.py    # Portraits/hum_neutral.png
```

## Exported models — `game/Assets/Art/Models/Chars/`

| FBX | Who | Height | Tris | Extra pivots |
|---|---|---|---|---|
| `pike.fbx` | Captain Pike: peacoat, captain's cap, beard, barnacled pipe | 1.93 m | 23.3k | Hat |
| `marge.fbx` | Marge: bandana, curls, half-moon glasses on a chain, berry dress, apron with shell pockets | 1.68 m | 26.1k | — |
| `dex.fbx` | Dex: wild hair, goggles, greasy overalls, tool belt, bandaged finger, buck teeth | 1.88 m | 25.2k | — |
| `finch.fbx` | Finch: silver bun with a pencil, round spectacles, tweed coat, magnifier on a ribbon | 1.80 m | 23.4k | — |
| `juni.fbx` | Juni: copper bob, freckles and soot, leather apron, heavy gloves, hammer | 1.56 m | 22.6k | — |
| `mayor.fbx` | The Mayor: egg body, top hat, sash and medallion, handlebar moustache, pocket watch | 1.66 m | 23.5k | Hat |
| `pebble.fbx` | Pebble (mole): star nose, spectacles, striped scarf, digging claws, lantern | 0.90 m | 25.8k | — |
| `nana.fbx` | Nana Ottilie: dig helmet with lamp and goggles, sheepskin flight jacket, Old Bess in her right hand | 1.66 m | 26.7k | Hat (helmet) |
| `player_arms.fbx` | First-person arms: rolled sky-blue sleeves, work gloves, watch on the left wrist | — | 9.0k | see below |

Heights run to the top of the head, not counting hats. The NPCs come in at 22.6k–26.7k tris, a little over the ~20k target. The biggest parts are the sculpted torso and clothing, plus props held in a hand (Old Bess alone is about 3k on `HandR`).

Each export also writes the material palette to `game/Assets/Art/Palette/Chars_<id>.json` (through `common.write_palette`). It writes the pivot world positions and parents to `art/previews/Chars/<id>_pivots.json`. The round-trip check re-imports every FBX and compares its pivots with that file; the worst error across all characters is 0.008 mm.

### Rig (all NPCs)
There is no skinning. Each body part is a rigid mesh parented under an empty pivot placed at the joint:

```
Root (between the feet, at the origin)
└ Hips
  ├ Torso (waist)
  │ ├ Neck (base of the neck)
  │ │ └ Head
  │ │   ├ EyeL, EyeR   (eye centre)  — blink: scale local Y (Unity) → ~0.1
  │ │   ├ BrowL, BrowR (brow centre) — raise/lower and roll for mood
  │ │   ├ Mouth        (mouth centre) — talk: scale local Y; ~0.15 reads as closed
  │ │   └ Hat          (pike, mayor, nana only)
  │ ├ ArmL, ArmR (shoulder) → ForearmL/R (elbow) → HandL/R (wrist)
  └ LegL, LegR (hip) → FootL/R (ankle)
```
- Mesh names: `<Pivot>_Mesh` (for example `Torso_Mesh`, `HandR_Mesh`). The Head pivot carries two meshes, `Head_Skin` and `Head_Hair`. Pebble has a Neck pivot but no `Neck_Mesh`.
- Unity axes: every pivot imports with identity rotation; +Y is up, +Z is the character's front, and −X is the character's left. Rotating a pivot turns everything under it.
- Rest pose: arms hang about 18–20° out from the body, facing +Z in Unity. Prop-holding hands are modelled closed: Pebble's lantern (right), Nana's Old Bess (right) and Juni's hammer at the hip.
- Vertex colours (`Col`): R = baked AO, G = edge wear, B = random per part (the same convention as `common.bake_ao`).

### player_arms
```
Root (= the camera / eye point; arms are posed in camera space, looking along +Z in Unity)
├ ArmL (left elbow end)  → HandL (left wrist)
└ ArmR (right elbow end) → HandR (right wrist)
```
- `ArmL_Mesh` / `ArmR_Mesh` hold the forearm, rolled sleeve and (left only) the watch. `HandL_Mesh` / `HandR_Mesh` hold the gloves.
- Pivot positions (Unity, metres, relative to Root): ArmL (−0.215, −0.330, 0.085), HandL (−0.165, −0.190, 0.345), ArmR (0.215, −0.320, 0.095), HandR (0.150, −0.170, 0.365).
- The right hand is a closed fist around a vertical handle (radius ~19 mm). The handle's centre is at **(−0.045, 0.028, 0.065) in HandR local space** (Unity), which is (0.106, −0.142, 0.430) from Root. Parent the tool to HandR and put its grip centre there, with the grip axis along local +Y.
- The left hand is relaxed with its back up. The watch face is turned toward the camera.

## Portraits — `game/Assets/Resources/Portraits/`
These are 1024×1024 transparent PNGs: a head-and-shoulders bust at a slight 3/4 angle, with a key light and a rim light. Each mood poses the eyes, lids, brows, mouth and head tilt, and some moods add an arm pose (crossed arms, hand to chin).

`<id>_<mood>.png` for id ∈ {pike, marge, dex, finch, juni, mayor, pebble, nana} and mood ∈ {neutral, happy, angry, sad, surprised, thinking} — 48 files.

`hum_neutral.png` is Grandmother Burrow: a huge pearly eye, glowing and half-open, set in dark pink living rock with glowing veins and pearl nodules.

## Previews — `art/previews/Chars/`
- `<id>.png` shows each character full body from front-3/4, front, side and back.
- `player_arms.png` shows the in-game camera view plus two outside views, with a stand-in handle in the right fist.
- `_lineup.png` shows every NPC as re-imported from its FBX.
