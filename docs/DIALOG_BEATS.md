# Dialogue beats the game triggers

`scene` = lines `id.1, id.2, …` play in order (any speaker per line, max ~16 words per line, 2–10 lines per scene).
`bark` = the game picks one of `id.1 … id.N` at random (give the count shown, one speaker, ≤ 14 words each).
Keep each line short and punchy, written for performance with ElevenLabs v3 audio tags allowed sparingly
(`[laughs]`, `[sighs]`, `[whispers]`, `[excited]`). Use the player's nickname "sprout" (Pike) or "kid"/"hon" (Marge) etc.
Never mention real games, brands or places.

## Story scenes (chapter order)
| id | When | Who |
|----|------|-----|
| `ch.arrival` | New game, on the pier | pike (6–8 lines: welcome, Nana, Lot 9, Old Bess, "go see Marge") |
| `ch.lot9` | First time standing in Lot 9 | pike, 2–3 lines: this is Nana's lot, hold the trigger to dig, bring finds to Marge |
| `ch.first_sell` | First sale | marge 4–6 lines |
| `ch.gearworks` | First visit to Dex | dex 5–7 lines, gives the Conch-Phone |
| `ch.museum` | First visit to Finch | finch 5–7 lines, the "island is alive" theory |
| `ch.forge` | First visit to Juni (unlocks at 40 m or first copper) | juni 4–6 lines |
| `ch.mayor` | First visit to Mayor | mayor 5–7 lines, resort plans + projects |
| `ch.bounty` | First look at the board | pike 3–5 lines |
| `ch.strata.2` … `ch.strata.10` | First time entering each stratum | dex on Conch-Phone (2–4 lines each; strata 6+ can include pebble; 10 includes hum) |
| `ch.gate.1` … `ch.gate.4` | Standing on a closed seal the first time | dex or pebble, explains sigil shards (2–3 lines) |
| `ch.gate_open.1` … `ch.gate_open.4` | Seal opens | 2–4 lines, mixed speakers, rising stakes |
| `ch.pebble` | Meeting Pebble at 370 m | pebble 6–8 lines |
| `ch.wreck` | First seeing the Sunken Fleet | pike on phone, 3–5 lines (his grandad's ship!) |
| `ch.mayor_turn` | After gate 3 opens, next time at surface | mayor + finch, 5–7 lines (mayor learns the truth) |
| `ch.heart` | Reaching the Heartpearl chamber at ~1000 m | hum + nana echoes, 6–10 lines |
| `ch.end_take` | Ending A | hum, marge, pike — 6–8 lines |
| `ch.end_wake` | Ending B | hum, finch, pike, mayor — 8–10 lines |
| `ch.end_crown` | Ending C | hum, juni, everyone — 8–10 lines |
| `ch.new_tide` | Starting a New Tide | pike 3–4 lines |

## Journal pages (Nana, scene of 2–4 lines each)
`journal.1` … `journal.12` — found one or two per stratum (1–2 in S1, then roughly one per stratum, 12 at 850 m+).
They tell Nana's dig from start to the Heartpearl, hint at gates/sigils, and end with her choice to leave it.

## Barks (give N variants)
| id | N | Who | When |
|----|---|-----|------|
| `marge.greet` | 6 | marge | open her shop |
| `marge.sell_small` | 5 | marge | sale < $100 |
| `marge.sell_big` | 6 | marge | sale ≥ 10× the last average |
| `marge.hotpick` | 4 | marge | sale included a Hot Pick |
| `marge.empty` | 3 | marge | nothing to sell |
| `dex.greet` | 6 | dex | open Gearworks |
| `dex.buy` | 6 | dex | bought an upgrade |
| `dex.head` | 5 | dex | bought a new tool head |
| `dex.broke` | 4 | dex | can't afford |
| `dex.heat` | 4 | dex (phone) | heat > 70 % |
| `dex.bagfull` | 4 | dex (phone) | pack full |
| `dex.hurt` | 4 | dex (phone) | health < 30 % |
| `dex.toohard` | 4 | dex (phone) | hit rock too hard for the head |
| `dex.blackout` | 3 | dex | woke up at the surface after blacking out |
| `finch.greet` | 5 | finch | open museum |
| `finch.donate` | 6 | finch | donated a relic |
| `finch.set` | 4 | finch | finished a set |
| `finch.rare` | 3 | finch | donated a treasure-set relic |
| `juni.greet` | 5 | juni | open forge |
| `juni.smelt` | 4 | juni | started smelting |
| `juni.commission` | 5 | juni | delivered a commission |
| `juni.done` | 4 | juni (phone) | forge job finished while away |
| `mayor.greet` | 5 | mayor | open kiosk |
| `mayor.project` | 6 | mayor | funded a project (ribbon cutting!) |
| `mayor.lift` | 3 | mayor | funded a lift station |
| `pike.greet` | 5 | pike | open board |
| `pike.bounty_done` | 6 | pike | turned in a bounty |
| `pike.story_bounty` | 3 | pike | turned in a gold story bounty |
| `pebble.greet` | 5 | pebble | open Pebble's Burrow |
| `pebble.buy` | 4 | pebble | bought from Pebble |
| `any.levelup` | 4 | dex (phone) | player level up |
| `any.relic` | 5 | finch (phone) | found a new relic |
| `any.chest` | 4 | marge (phone) | opened a chest |
| `any.prismite` | 3 | marge (phone) | found prismite |
| `hum.pulse` | 6 | hum | random while below 850 m |
| `pebble.deep` | 5 | pebble | random while 370–850 m, rare |
