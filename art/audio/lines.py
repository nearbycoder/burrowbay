"""Every spoken line in Burrowbay: the source of truth for game/Assets/Resources/Dialog/dialog.json and the voice recordings.

Write a line as (who, mood, text). Text may hold ElevenLabs v3 performance tags like [laughs]; they are spoken to the
voice actor but stripped from the words on screen. A scene's lines get ids <beat>.1, .2, ... in order; a bark's
variants get <beat>.1 ... <beat>.N. Run `uv run python art/audio/voices.py json` after editing, then `record` and `mix`.

Running jokes, so new lines keep them straight:
  Marge   everything is "junk" until it's shiny; secretly kept Nana's first sea glass in a jar; "hon", "kid"
  Dex     puns; "safety third"; an ever-growing numbered list of features for Old Bess; "buddy"; he's a Kettleby
  Pike    tall tales (the squid that kept his hat); his grandad's ship the Marigold, "lost to a kraken"; "sprout"
  Finch   gasps; "older than <something silly>"; measures the island breathing; wants it noted that she was right
  Juni    dry; "rookie"; a crown fit for the sea, one day; today, spoons; Aunt Marge
  Mayor   ribbons and his golden scissors, Lady Snips; Pudge Point Paradise and its pylons; Nana refused his pocket money
  Pebble  slow riddles in food; the earth is a layered cake / pie; Nana's cucumber sandwiches, no crusts
  Nana    "sweet pea"; Bess named after a cow; Hollis carrying her home; "dig kind"
  Hum     "small one"; slow, vast, kind; once pinned down and slept three hundred years; dreams of walking
"""
import re

LINES = []          # dicts: id, who, mood, text (on screen), say (to the voice actor), phone (radio filter)
MOODS = {'neutral', 'happy', 'angry', 'sad', 'surprised', 'thinking'}
WHO = {'pike', 'marge', 'dex', 'finch', 'juni', 'mayor', 'pebble', 'nana', 'hum'}
# Scenes that happen underground: anyone up in town is talking to you on the Conch-Phone.
UNDERGROUND = ('ch.strata.', 'ch.gate.', 'ch.gate_open.', 'ch.pebble', 'ch.wreck')
TOWN = {'pike', 'marge', 'dex', 'finch', 'juni', 'mayor'}
PHONE_BARKS = ('dex.heat', 'dex.bagfull', 'dex.hurt', 'dex.toohard', 'juni.done', 'any.')


def screen(say):
    return re.sub(r'\s+', ' ', re.sub(r'\[[^\]]*\]', '', say)).strip()


def add(i, who, mood, say, phone):
    assert who in WHO and mood in MOODS, (i, who, mood)
    LINES.append(dict(id=i, who=who, mood=mood, text=screen(say), say=say, phone=phone))


def scene(beat, *lines):
    for n, (who, mood, say) in enumerate(lines, 1):
        add(f'{beat}.{n}', who, mood, say, beat.startswith(UNDERGROUND) and who in TOWN)


def bark(beat, who, *lines):
    for n, (mood, say) in enumerate(lines, 1):
        add(f'{beat}.{n}', who, mood, say, beat.startswith(PHONE_BARKS))


# ================================================================ STORY SCENES
scene('ch.arrival',
      ('pike', 'happy', "[warmly] Ahoy there, sprout! Welcome to Burrowbay. Mind the gulls, they've learned to open wallets."),
      ('pike', 'sad', "Captain Hollis Pike. Knew your Nana Ottilie sixty years. I'm sorry, sprout. Truly."),
      ('pike', 'happy', "[laughs] Finest digger that ever lived. Once dug to the bottom of a pond. From underneath."),
      ('pike', 'neutral', "She left you Lot Nine. That fenced patch of sand yonder, with the rope round it."),
      ('pike', 'neutral', "And this old girl. Old Bess. Your Nana's dig-gun. Named her after a cow."),
      ('pike', 'thinking', "Very good cow, mind. Dug a well once. I don't ask questions."),
      ('pike', 'thinking', "[quietly] Your Nana went deep once, sprout. Deeper than anyone. Never said what she found."),
      ('pike', 'happy', "Haul your finds to Marge at the Shell and Sell. She'll pay. Grudgingly."))

scene('ch.lot9',
      ('pike', 'neutral', "Here she is. Lot Nine. Your Nana's driftwood fence, every post hammered by hand."),
      ('pike', 'happy', "Point Old Bess at the ground and hold the trigger. She does the rest. Mostly."),
      ('pike', 'neutral', "Fill your pack, then take it to Marge. Up the boardwalk. Smells of vinegar."))

scene('ch.first_sell',
      ('marge', 'neutral', "So you're Ottilie's grandkid. Same squint. Let's see what you've dragged in."),
      ('marge', 'angry', "Junk. Junk. Junk. Wet junk. Junk with a crab in it."),
      ('marge', 'surprised', "Ooh. Hang on. That one's shiny. Fine. I'll take the junk too."),
      ('marge', 'thinking', "Three Hot Picks on my chalkboard, changing all day. Bring those, I pay double. Or triple."),
      ('marge', 'sad', "[softer] Your Nana sold me her first sea glass, right here. Still got it. In a jar."),
      ('marge', 'neutral', "Don't tell anyone I said something nice. Now shoo, hon. Go dig."))

scene('ch.gearworks',
      ('dex', 'surprised', "[excited] Whoa, a customer! A real one! Not a gull in a hat! Dex Kettleby, Gearworks!"),
      ('dex', 'happy', "Is that Old Bess? Ottilie's Bess? Oh, she's gorgeous. Can I... can I touch her?"),
      ('dex', 'thinking', "I've got a list of upgrades for her. Feature one: bigger head. Feature two: cup holder."),
      ('dex', 'neutral', "Tool heads, gear, gadgets, all here. Better head, harder rock. Simple as that."),
      ('dex', 'happy', "And take this! The Conch-Phone. Hold it to your ear, I'll radio you down the hole."),
      ('dex', 'neutral', "If you get hot, hurt, or lost, I'm on the line. Safety first!"),
      ('dex', 'happy', "Well. Safety third. But it's definitely on the list."))

scene('ch.museum',
      ('finch', 'surprised', "[gasps] A visitor! Quickly, wipe your feet. History is terribly sensitive to sand."),
      ('finch', 'neutral', "Professor Odile Finch, curator of the Curio Museum. Mind the ammonite. It bites. Metaphorically."),
      ('finch', 'thinking', "Bring me relics, any relics. Each exhibit draws visitors, and visitors buy tickets."),
      ('finch', 'happy', "Complete a set of five, and the whole display sings. Figuratively. Usually."),
      ('finch', 'thinking', "[lowers voice] Between us, I have a theory. The town calls it my nonsense."),
      ('finch', 'surprised', "This island is alive. Twice a day the sand rises and falls. It breathes!"),
      ('finch', 'neutral', "Bring me proof from below, my dear. I intend to be insufferably right."))

scene('ch.forge',
      ('juni', 'neutral', "[flatly] Oh. A customer. Try not to touch anything glowing. Or anything."),
      ('juni', 'neutral', "Juni Vale. Ember and Anvil. Aunt Marge says be polite, so: hello. Done."),
      ('juni', 'thinking', "Bring me ore, I smelt it into ingots. Ingots sell for way more. It's called value."),
      ('juni', 'happy', "Folks pay big for commissions. Rings, pendants, fancy stuff. I make it. They swoon."),
      ('juni', 'thinking', "Someday I'm forging a crown fit for the sea itself. Today I'm making spoons."),
      ('juni', 'sad', "Don't laugh. Your Nana didn't laugh. She said, always aim for the deep end."))

scene('ch.mayor',
      ('mayor', 'happy', "Ah! A citizen! Mayor Bartholomew Pudge, at your service, and occasionally your expense."),
      ('mayor', 'neutral', "Behold, the town projects! Lifts, wings, stalls. You fund them, and I cut the ribbon."),
      ('mayor', 'happy', "[delighted] I do love a ribbon. These are my golden scissors. Her name is Lady Snips."),
      ('mayor', 'surprised', "And behold! My resort model! Pudge Point Paradise! Note the tasteful waterslide."),
      ('mayor', 'thinking', "Note also the pylons. Forty great pylons, driven deep, to hold the island still."),
      ('mayor', 'neutral', "Some developer friends of mine are terribly keen. Terribly rich, too. Pure coincidence."),
      ('mayor', 'happy', "Now, your little lot sits right where the lobby goes. No rush. Think it over."))

scene('ch.bounty',
      ('pike', 'happy', "That's my Bounty Board, sprout. Folk pin up the jobs, I pin up the pay."),
      ('pike', 'neutral', "Three contracts at a time. Fetch ore, reach a depth, find a trinket. Honest coin."),
      ('pike', 'thinking', "The gold pins are story bounties. Those matter. Folk round here need things doing."),
      ('pike', 'happy', "[laughs] Posted one for my lost hat once. Turned out it was on my head."),
      ('pike', 'happy', "Twenty years it was up there. Best hat I ever lost."))

scene('ch.strata.2',
      ('dex', 'surprised', "Bzzt! Dex here! Your sand just turned orange. That's Driftclay. Very pottery. Very sticky."),
      ('dex', 'neutral', "Clay's firm, so drops hurt now. If you fall, land on your feet. Or someone else's."),
      ('dex', 'happy', "Also, somebody made little clay people down there, way back. Bring 'em to Finch!"))

scene('ch.strata.3',
      ('dex', 'neutral', "A hundred metres! Smuggler's Loam. Dark dirt, old roots, buried planks. Pirate stuff!"),
      ('pike', 'happy', "[laughs] Smugglers, sprout! My great-uncle was one. Smuggled cheese. Very smelly crimes."),
      ('dex', 'surprised', "Heads up, gas pockets! If the air goes green, go anywhere else."),
      ('dex', 'neutral', "Rock's tougher too. You'll want a Spade head soon. I happen to sell those!"))

scene('ch.gate.1',
      ('dex', 'surprised', "Whoa. You're standing on something smooth. Pearly. Huge. That's not rock, buddy."),
      ('dex', 'thinking', "Three sockets in the middle. Your Nana's old notes say three sigil shards per seal."),
      ('dex', 'neutral', "The shards are hidden in the layer above. Find all three, slot 'em in. Open sesame!"))

scene('ch.gate_open.1',
      ('dex', 'surprised', "[excited] It's opening! It's actually opening! Feature nine for Bess: door knocker. Adding it."),
      ('finch', 'surprised', "[gasps] A seal of solid pearl? Bring me a sample! Bring me ten!"),
      ('pike', 'thinking', "Your Nana went through that door once, sprout. Never said one word about it."))

scene('ch.strata.4',
      ('finch', 'surprised', "[gasps] Fossils! An entire reef! Do you know how old that is? Older than gossip!"),
      ('dex', 'neutral', "Hardness three, buddy. You'll want a Pickaxe head. Pick. Axe. Pick-axe. I'll stop."),
      ('finch', 'happy', "Bring me every tooth and shell. Carefully. They have waited a very long time."))

scene('ch.strata.5',
      ('dex', 'surprised', "Whoa, readings are spiking! Basalt Vents. Black rock, glowing cracks, lava pockets!"),
      ('dex', 'neutral', "Heat builds down here. Watch your heat meter, buddy. Coolant is your best friend."),
      ('dex', 'happy', "Second best friend. I'm your best friend. Coolant's third. After safety. Wait."))

scene('ch.gate.2',
      ('dex', 'surprised', "Another seal! Bigger. Shinier. Somebody really doesn't want visitors."),
      ('dex', 'thinking', "Same deal. Three shards, hidden in the vents above. Hot shards. Literally."),
      ('dex', 'neutral', "Also, my scanner says there's a mole next to you. A big one. Wearing glasses?"))

scene('ch.pebble',
      ('pebble', 'happy', "Ah. Hello, little digger. Do not be alarmed. I am only a mole. An old one."),
      ('pebble', 'neutral', "My name is Pebble. I have lived in this crust for two hundred years."),
      ('pebble', 'thinking', "You smell of sunlight, and seaweed... and Bess. You are Ottilie's, aren't you?"),
      ('pebble', 'happy', "She brought me cucumber sandwiches. No crusts. I have thought about them for forty years."),
      ('pebble', 'thinking', "Listen. The earth is a layered cake, and you have only tasted the icing."),
      ('pebble', 'thinking', "Every layer is richer. Every door is a slice. And someone... baked this cake."),
      ('pebble', 'neutral', "I shall open a little burrow-shop further down. Charms, trinkets, advice. The advice is free."),
      ('pebble', 'happy', "Go gently, little digger. Chew slowly. The best layers are at the bottom."))

scene('ch.gate_open.2',
      ('pebble', 'thinking', "Ah. The second door. Did you hear it sigh? Doors do not usually sigh."),
      ('dex', 'surprised', "Uh, the seal just... exhaled? Buddy, that's a weird thing for a door to do."),
      ('finch', 'surprised', "Sighed? Sighed! Write that down! No, I'll write it down! Where is my pen?"),
      ('pebble', 'happy', "Below are the Glowmoss Caverns. My pantry. Please do not eat the walls."))

scene('ch.strata.6',
      ('dex', 'surprised', "Whoa. Giant caves. Glowing moss. It's like a party for mushrooms."),
      ('pebble', 'neutral', "Breathe lightly near the moss, little digger. Its spores make you sneeze for a week."),
      ('dex', 'neutral', "Rock's tier four now. Auger head time. It's auger-some. Sorry. Not sorry."))

scene('ch.strata.7',
      ('dex', 'surprised', "Uh, buddy? There's a boat in the wall. Several boats. That's not normal geology."),
      ('pebble', 'thinking', "Ships sink. Islands drift over them. Like crumbs under a very slow tablecloth."),
      ('dex', 'neutral', "Water pockets ahead, they'll slow you down. And Pebble's Burrow is open down here!"))

scene('ch.wreck',
      ('pike', 'surprised', "Sprout. That bow. Painted marigolds on the bow. Don't tell me that's..."),
      ('pike', 'sad', "[quietly] That's the Marigold. My grandad's ship. Lost a hundred years back."),
      ('pike', 'thinking', "Grandad swore a mountain rolled over under him. Folk laughed. So I said kraken."),
      ('pike', 'sad', "Find her bell for me, sprout? The Marigold's bell. I'd like to ring it home."),
      ('pike', 'happy', "[clears throat] Right. Enough blubbering. Salt in me eye. I'm a sailor, it happens."))

scene('ch.gate.3',
      ('pebble', 'thinking', "The third door, little digger. Thicker than the others. She is guarding something."),
      ('pebble', 'neutral', "Three shards again, baked into the wrecks above. Like raisins in a ship-shaped bun."),
      ('pebble', 'thinking', "Who is 'she'? Hm. Ask the cake who baked it. Then listen very, very carefully."))

scene('ch.gate_open.3',
      ('finch', 'surprised', "Wait. Seals at regular depths. Pearly walls. Those aren't doors, they're septa!"),
      ('dex', 'thinking', "Septa? Is that a sauce? Small words, Professor. I'm holding a phone in a hole."),
      ('finch', 'surprised', "Chambers! Like the inside of a seashell! We are not under an island!"),
      ('finch', 'thinking', "[whispers] We're inside a shell. Come up, my dear. The Mayor must hear this."))

scene('ch.strata.8',
      ('dex', 'surprised', "Brr! Temperature's dropping! Crystal Hollow. Big purple geodes. Very fancy. Very cold."),
      ('pebble', 'thinking', "Listen. The crystals hum. They are humming along with something deeper."),
      ('dex', 'neutral', "Tier five rock. Thermal Lance time. It's a lance. It's thermal. It's lance-tastic."))

scene('ch.mayor_turn',
      ('finch', 'angry', "Bartholomew. Put down the scissors. You need to see this."),
      ('mayor', 'surprised', "Professor! I was just admiring my resort. Look, I added a second waterslide!"),
      ('finch', 'neutral', "Chambers. Breathing. A heartbeat, far below. Burrowbay is a shell. And someone lives in it."),
      ('finch', 'sad', "Your pylons would pin her down. She would sleep, and sleep, and never wake."),
      ('mayor', 'sad', "[quietly] I was going to build a waterslide... on somebody's grandmother."),
      ('mayor', 'thinking', "Your Nana refused my pocket money for that lot. I was nine. I've sulked since."),
      ('mayor', 'happy', "Well! The resort is cancelled. Lady Snips, fetch the contract. We have some shredding to do."))

scene('ch.strata.9',
      ('dex', 'surprised', "Gears? Giant gears? Buddy, these are bigger than my shop. Bigger than my ego!"),
      ('finch', 'thinking', "Anchor chains, my dear. Great iron pins. Someone tried to hold this island down, long ago."),
      ('pebble', 'sad', "They nailed the pie to the table once. The pie fell asleep. For three hundred years."),
      ('dex', 'thinking', "Pin it down? Like the Mayor's pylons? Oh. Oh, I don't like that at all."))

scene('ch.gate.4',
      ('pebble', 'thinking', "The last door. Feel it, little digger. It is warm. It is beating."),
      ('pebble', 'neutral', "Three shards hide among the gears above. The final ingredients."),
      ('pebble', 'sad', "Ottilie stood right here. She sat a long while. Then she knocked. Very politely."))

scene('ch.gate_open.4',
      ('hum', 'neutral', "[slowly] Who... knocks?"),
      ('dex', 'surprised', "Did the... did the floor just talk? Buddy? Tell me the floor didn't talk."),
      ('pebble', 'happy', "She speaks. Oh, my. She has not spoken since Ottilie. Mind your manners."),
      ('pike', 'thinking', "Sprout. Whatever's down there, your Nana trusted it. So I will too."))

scene('ch.strata.10',
      ('dex', 'thinking', "Okay. Pink rock. Pulsing. Warm. I'm a scientist, and I'm saying that's a heart."),
      ('hum', 'neutral', "[slowly] Small one... you dig... like she did."),
      ('dex', 'neutral', "Heat and pulse, buddy. Quake Bore for this rock. Then come home. Please."),
      ('hum', 'happy', "Come down... I will not crush you. I am only... very large."))

scene('ch.heart',
      ('hum', 'neutral', "[slowly] Here... is my heart. The Heartpearl. Look, small one."),
      ('nana', 'happy', "[softly] Hello, sweet pea. If you can hear me, the old girl kept my voice."),
      ('hum', 'thinking', "She sat... where you stand. She asked me... what I dream of."),
      ('hum', 'happy', "I dream... of walking. New sand. New water. A bigger shell, someday."),
      ('nana', 'thinking', "Her heart is worth more than our whole town, darling. I know. I did the sums."),
      ('hum', 'sad', "Once... they drove great nails into me. I slept... three hundred years."),
      ('nana', 'sad', "I left it, sweet pea. But I'm not you. You have to choose for yourself."),
      ('hum', 'neutral', "Take my heart... and be rich. I will settle. Your town will shrink."),
      ('hum', 'happy', "Or wake me... gently. Her twelve pages. My treasures, kept safe. Then... I walk."),
      ('nana', 'happy', "[laughs softly] Whatever you choose, I'm proud of you. Dig kind, my darling."))

scene('ch.end_take',
      ('hum', 'sad', "[slowly] Take it, small one. I am... so tired, anyway."),
      ('hum', 'neutral', "Spend it... kindly. That is all... I ask."),
      ('marge', 'surprised', "Hon. Hon. That is not junk. That's the shiniest thing I've ever seen."),
      ('pike', 'sad', "Tide's coming in to stay, sprout. Burrowbay's settling. Smaller every day."),
      ('marge', 'sad', "Town's a sandbar now. I'll keep the shop open. Shell and Sell. Mostly shell."),
      ('pike', 'thinking', "Your Nana chose different. Doesn't make you wrong, sprout. Makes you you."),
      ('marge', 'happy', "[sniffs] I'm not crying. It's sand. I live on a beach. It's always sand."),
      ('pike', 'happy', "Come on. I'll tell you about the time I wrestled a squid. The squid won."))

scene('ch.end_wake',
      ('hum', 'happy', "[slowly] Her pages... my treasures... you kept them all. Thank you, small one."),
      ('hum', 'happy', "Hold on... to something. I am... waking up."),
      ('finch', 'surprised', "She's moving! The whole island! I was right! Somebody write down that I was right!"),
      ('mayor', 'neutral', "Professor, I have one final ribbon to cut. The anchor rope. Lady Snips?"),
      ('mayor', 'happy', "I hereby declare this island... free to go! Best ribbon of my entire career."),
      ('pike', 'surprised', "She's walking, sprout! Burrowbay's walking! Grandad, you weren't telling tales after all!"),
      ('hum', 'thinking', "Sorry... about the little ship. I rolled over... in my sleep."),
      ('pike', 'happy', "[laughs] Apology accepted, old girl. Grandad would've loved this."),
      ('finch', 'happy', "New waters, new strata, new relics. My dear, we'll need a much bigger museum."),
      ('hum', 'happy', "Dig with me, small one. There is always... more below."))

scene('ch.end_crown',
      ('juni', 'neutral', "Okay. Sixty relics, one crown. Told you I'd make a crown fit for the sea."),
      ('juni', 'happy', "Fine. Fit for a crab. A very big crab. Go on, rookie. Put it on her."),
      ('hum', 'surprised', "[slowly] A crown... for me? No one... has ever..."),
      ('marge', 'happy', "That's my niece! She made that! Juni, I'm putting your name on the chalkboard!"),
      ('dex', 'surprised', "Feature one thousand: she sings? Wait. She sings? Buddy, she's singing!"),
      ('hum', 'happy', "[sings softly] Mmm... la, la... laaa... home... home... home..."),
      ('mayor', 'sad', "I'm not even cutting anything. I'm just standing here, weeping. Magnificently."),
      ('pebble', 'happy', "Ah. And now... dessert. Ottilie would have brought sandwiches."),
      ('nana', 'happy', "[softly] Oh, sweet pea. You did it better than I ever could."),
      ('pike', 'happy', "Hear that, sprout? The whole island, singing. Now that's a tale worth telling."))

scene('ch.new_tide',
      ('pike', 'happy', "Morning, sprout! Look at that. New sky, new sea, same old Burrowbay."),
      ('pike', 'thinking', "She's walked us somewhere new. Ground's all shuffled. Ores in odd places."),
      ('pike', 'happy', "Lot Nine's still yours, and Old Bess is still hungry. Your Nana would've loved this."),
      ('pike', 'happy', "[laughs] Grab your dig-gun. A fresh tide's a terrible thing to waste."))

# ================================================================ NANA'S JOURNAL
scene('journal.1',
      ('nana', 'happy', "Day one! I've bought Lot Nine for a song. Literally. The clerk liked my singing."),
      ('nana', 'happy', "My dig-gun is called Bess, after the finest cow I ever knew. She'd approve."),
      ('nana', 'thinking', "Hollis says nobody's ever dug past forty metres. Hollis says a lot of things."),
      ('nana', 'happy', "If you've found this journal, hello! Please return it. Or keep reading. Up to you."))
scene('journal.2',
      ('nana', 'happy', "Sold my first sea glass to young Marge Tolliver. She called it junk, then kept it."),
      ('nana', 'thinking', "Odd thing. At night, the sand on my lot rises and falls. Like breathing."),
      ('nana', 'happy', "[laughs] Probably the tide. Probably. I'm going to dig and find out."))
scene('journal.3',
      ('nana', 'happy', "Clay at forty metres! Little clay people, little clay gulls. Somebody lived down here once."),
      ('nana', 'sad', "Took a tumble today. Hollis carried me home, complaining the entire way."),
      ('nana', 'happy', "He says I'm heavier than his anchor. Rude. Accurate, but rude."),
      ('nana', 'thinking', "Bought proper boots. Hollis says he'll not carry me twice. He will, though."))
scene('journal.4',
      ('nana', 'thinking', "Found a smuggler's ledger. The last page says: below the reef, a door of pearl."),
      ('nana', 'surprised', "And today, a shard. Curved, pearly, warm as toast. It hums when I hold it."),
      ('nana', 'thinking', "Three notches on it, like keyholes. I think I'll need three shards. And a bigger pocket."))
scene('journal.5',
      ('nana', 'surprised', "Three shards, three sockets. The seal shivered like a sleeper rolling over. Then it opened."),
      ('nana', 'thinking', "Doors don't do that. Doors are wood and hinges. That was more like a yawn."),
      ('nana', 'happy', "Fossils everywhere below. Odile will faint. I'll bring her a shark tooth and smelling salts."))
scene('journal.6',
      ('nana', 'sad', "Hot down here. Bess is grumbling, my eyebrows are leaving, and the rock glows."),
      ('nana', 'thinking', "I put my ear to the basalt. A beat. Slow. Once a minute, maybe less."),
      ('nana', 'thinking', "Rocks don't have pulses, Ottilie. Write it down anyway."),
      ('nana', 'happy', "Bought a crate of coolant from old Mister Kettleby. Bless that whole clattering family."))
scene('journal.7',
      ('nana', 'happy', "Met a mole today! Spectacles, a waistcoat, terribly old. The dear thing's called Pebble."),
      ('nana', 'happy', "Pebble talks in riddles about pies. I shared my cucumber sandwich. Friends for life."),
      ('nana', 'thinking', "Pebble says the island is a 'she.' Won't say more. Just: chew slowly."),
      ('nana', 'happy', "Promised Pebble more sandwiches someday. If I can't, sweet pea, would you?"))
scene('journal.8',
      ('nana', 'surprised', "Ships! Whole ships in the rock! One has marigolds painted on its bow."),
      ('nana', 'sad', "It's the Marigold. Hollis's grandad's ship. The one he says a kraken took."),
      ('nana', 'thinking', "No kraken. She's crushed from below, like something rolled over in bed."),
      ('nana', 'sad', "I won't tell him yet. He loves that kraken. Sometimes a tall tale keeps you warm."))
scene('journal.9',
      ('nana', 'happy', "Crystal Hollow. Purple as plums, cold as a landlord's heart. And it sings."),
      ('nana', 'thinking', "No. It hums along. With something far below. Something very, very big."),
      ('nana', 'thinking', "The shards for each seal hide in the layer above. The island leaves keys for friends."),
      ('nana', 'sad', "I miss the sun. I miss Hollis's terrible stories. Don't you dare tell him."))
scene('journal.10',
      ('nana', 'surprised', "Gears the size of houses. Chains. Great iron pins driven deep into the rock."),
      ('nana', 'sad', "Someone tried to pin her down, long ago. She fell asleep, and couldn't wake."),
      ('nana', 'sad', "Pinned things sleep. Then they starve. I'll not let anyone do that again."),
      ('nana', 'happy', "Little Bartholomew Pudge offered his pocket money for my lot. I said no. He sulked."))
scene('journal.11',
      ('nana', 'surprised', "[whispers] Pink stone. Warm stone. And today, it spoke. It called me small one."),
      ('nana', 'happy', "She's a crab! A hermit crab big as a town. We live on her shell!"),
      ('nana', 'thinking', "Grandmother Burrow, Pebble calls her. Asleep three hundred years. She dreams of walking."),
      ('nana', 'thinking', "Her old treasures belong in Odile's museum. Hearts like to know their things are loved."))
scene('journal.12',
      ('nana', 'thinking', "I found her heart. The Heartpearl. Big as a rowboat, glowing like a lighthouse."),
      ('nana', 'thinking', "Take it, and I'm rich. Burrowbay settles and shrinks. She'd never walk again."),
      ('nana', 'sad', "So I left it. I came home poor and happy. Mostly happy. Very poor."),
      ('nana', 'happy', "Sweet pea, if you're reading this, the choice is yours now. Choose kind. Love, Nana."))

# ================================================================ BARKS
bark('marge.greet', 'marge',
     ('neutral', "Shell and Sell. Whatcha got, hon? And don't say 'nothing much.'"),
     ('happy', "Back again, kid? Let's see the junk. I love junk. Don't quote me."),
     ('neutral', "Wipe your boots. I just swept that sand. Back onto the beach."),
     ('thinking', "Hot Picks are on the board, hon. I don't chalk for my health."),
     ('happy', "There's my favourite digger. Don't get a big head. You're my only digger."),
     ('neutral', "Prices are fair, hon. Fair to me. Let's see it."),
     ('angry', "If that's another crab in a bucket, I'm charging you."),
     ('happy', "Kid! Perfect timing. I was just pretending to be busy."))
bark('marge.sell_small', 'marge',
     ('neutral', "Junk. But it's junk I can sell. Here's your coins."),
     ('thinking', "Small potatoes, hon. Mind you, I like potatoes."),
     ('neutral', "That'll buy you a sandwich. A small one. Hold the filling."),
     ('angry', "Mostly sand, kid. I can get sand for free. I live on it."),
     ('happy', "Every coin counts. That's what your Nana said. Then she bought a cow."),
     ('neutral', "Pocket change. Keep digging, hon. The shiny stuff's deeper."),
     ('thinking', "Junk, junk, and a little bit of junk. Fine. Paid."))
bark('marge.sell_big', 'marge',
     ('surprised', "Oh. Oh my. That's not junk. That's shiny, hon. That's very shiny."),
     ('surprised', "[gasps] Kid! Where'd you find all this? Never mind. Don't tell me. Tell me."),
     ('happy', "Now that's a haul! I might have to sit down. Pass me that crate."),
     ('happy', "[laughs] You just paid my rent for a year. I'm almost hugging you."),
     ('surprised', "Shiny. Shiny. Shiny! I've run out of words. Here's a mountain of coins."),
     ('happy', "Your Nana'd be grinning ear to ear. I am too. Inside. Deep inside."),
     ('surprised', "Hold on, I need the big cash box. The one with two locks."),
     ('happy', "Not junk! Not one bit! Kid, you're ruining my whole personality."))
bark('marge.hotpick', 'marge',
     ('happy', "Hot Pick! Told you the chalkboard knows things. Double money, hon."),
     ('happy', "Ooh, that's on the board! Lucky you. Lucky me, actually. I've got a buyer."),
     ('neutral', "Hot Pick bonus. Don't spend it all at once. Spend it here."),
     ('thinking', "Board says hot, I pay hot. Fair's fair. Mostly."),
     ('happy', "Ding ding! Hot Pick! I don't have a bell. I just say ding."),
     ('happy', "That's exactly what I wanted. How'd you know? Oh. The giant chalkboard."))
bark('marge.empty', 'marge',
     ('neutral', "Empty pack, hon. I buy rocks, not good intentions."),
     ('thinking', "Nothing to sell? Then you're just here to admire me. Fair enough."),
     ('angry', "That's lint, kid. I don't buy lint. Not since the incident."),
     ('neutral', "Go dig something up. That beach won't empty itself."))

bark('dex.greet', 'dex',
     ('happy', "Gearworks! Where dreams come true and eyebrows grow back!"),
     ('happy', "Buddy! Bess looks great. I've got ideas. So many ideas. Feature forty: a horn."),
     ('surprised', "Oh hey! Don't touch that. Or that. Actually, that one's fine."),
     ('happy', "Welcome back! Everything's on sale! Not really. But it's priced with love."),
     ('thinking', "Feature fifty-two for Old Bess: a tiny umbrella. For underground rain. It happens!"),
     ('neutral', "Dex Kettleby, at your service! Upgrades, gadgets, and only mild explosions."),
     ('happy', "You're alive! That's great! I mean, I expected it. Mostly. Hi!"),
     ('thinking', "Been thinking about Bess. Feature sixty-one: a little kettle. For tea breaks."),
     ('happy', "Feature eighty-eight for Bess: a little flag that says Bess. For clarity."))
bark('dex.buy', 'dex',
     ('happy', "Upgrade installed! It's ore-some. I'm sorry. I'm not sorry."),
     ('happy', "Ka-chunk! Hear that? That's the sound of progress. And a loose bolt. It's fine."),
     ('surprised', "Oh, that's a good one. That's a really good one. I'm jealous."),
     ('neutral', "Done! Safety tested! Well. Safety glanced at."),
     ('happy', "You're gonna dig so fast. Faster than gossip. Faster than Marge's eyebrows."),
     ('happy', "Bolted on! Hear her purr? Bess purrs now. That's feature seventy."),
     ('thinking', "Installed! It's mine-blowing. Get it? Mine? I'll see myself out."),
     ('happy', "Upgrade complete! Rock doesn't stand a chance. Rock never stands. It just sits there."))
bark('dex.head', 'dex',
     ('surprised', "New head! A drill-iant choice! Okay, that one was good."),
     ('happy', "Screw it on, buddy! Harder rock, bigger holes. Bigger dreams!"),
     ('happy', "Look at that shine. I'm getting emotional. I'm a sucker for a good head."),
     ('thinking', "Fresh head! Old Bess just got an upgrade, and I just got a feeling."),
     ('surprised', "Oh, she's beautiful. Point it down and hold on to something."),
     ('happy', "Bigger head, deeper hole! That's science. I think. I failed science. Twice."),
     ('happy', "Feature ninety-nine: a head that eats rock for breakfast. And lunch."))
bark('dex.broke', 'dex',
     ('sad', "Oof. Not enough coin, buddy. I'd give you credit, but Marge says I can't."),
     ('thinking', "Short on cash? Go dig! Then come back! I'll be here. Polishing."),
     ('sad', "I can't take IOUs anymore. Pike paid me in seashells. Twice."),
     ('neutral', "That's a bit out of budget. Bounties pay well. Just saying."),
     ('sad', "Ahh, so close! Sell some ore and come back. I'll keep it warm."),
     ('thinking', "No coin, no upgrade. That's the rule. I wrote it. I hate it."))
bark('dex.heat', 'dex',
     ('surprised', "Heat's climbing, buddy! You're basically a toasted sandwich. Cool down!"),
     ('surprised', "Whoa, readings say you're medium-rare. Pop a coolant or head up!"),
     ('neutral', "You're overheating! Find cooler rock, or drink something cold. Something not lava."),
     ('surprised', "Hot, hot, hot! That's not a compliment! Get out of there!"),
     ('thinking', "Your heat's spiking. Safety third, sure, but it's still on the list!"),
     ('surprised', "Buddy, you're steaming like a kettle! I'd know. I'm a Kettleby!"))
bark('dex.bagfull', 'dex',
     ('neutral', "Pack's full, buddy! Anything else just falls on the floor."),
     ('thinking', "You're stuffed! Like a turkey! Head up and sell, or ditch the junk."),
     ('happy', "Full pack! Great news! Go cash in. Marge is waiting."),
     ('surprised', "Your bag's bursting! Ore's popping out like popcorn!"),
     ('neutral', "No more room, buddy. Go sell, then come back down."))
bark('dex.hurt', 'dex',
     ('surprised', "Buddy! You're hurt! Med kit, now! Or go up! Or both!"),
     ('sad', "Your health's low. I'm worried. My hands are sweating on the phone."),
     ('surprised', "You're blinking red! That's bad! Red is the bad colour!"),
     ('neutral', "Easy, buddy. Back off, patch up. The hole's not going anywhere."),
     ('sad', "Please don't black out. I don't want to do the paperwork."),
     ('surprised', "Ow! I felt that through the phone! Get somewhere safe!"))
bark('dex.toohard', 'dex',
     ('neutral', "Rock's too hard for that head, buddy. You'll need an upgrade."),
     ('thinking', "Boing! Yeah, that's not gonna work. Come see me for a bigger head."),
     ('neutral', "Tough rock. Your head's just tickling it. Swing by Gearworks."),
     ('happy', "Hear that sparking? That's the rock laughing at you. Let's fix that."),
     ('thinking', "Too hard! Even Bess is wincing. Time for a better head."),
     ('neutral', "Wrong head for this rock, buddy. Like using a spoon on a castle."))
bark('dex.blackout', 'dex',
     ('sad', "Hey, you're awake! You blacked out. Lost half your pack, but not your face!"),
     ('sad', "Welcome back! Your pack's lighter. Your dignity too. I fished you out."),
     ('thinking', "You fainted. Bess carried you up. Okay, a rope did. But Bess helped."),
     ('happy', "You're alive! Feature one-twenty for Bess: a little bed. You need naps."))

bark('finch.greet', 'finch',
     ('happy', "Welcome to the Curio Museum! Mind the exhibits. They're older than you."),
     ('surprised', "Ah! My favourite donor! My only donor, but still my favourite."),
     ('thinking', "Come in, my dear. History waits for no one. Except me."),
     ('happy', "Ah, visitors! The till is singing. Mostly ticket stubs, but they sing."),
     ('thinking', "The island breathed twice this morning. I measured it. Nobody believes me. Yet."),
     ('neutral', "Wipe your feet, my dear. Sand is history's natural enemy."),
     ('happy', "Back again! What have you brought me? Please say teeth. I love teeth."))
bark('finch.donate', 'finch',
     ('surprised', "[gasps] Oh! Oh, it's exquisite! I need to sit down. I need a chair!"),
     ('surprised', "Do you know how old this is? Older than manners! Older than soup!"),
     ('happy', "Into the case it goes. Visitors will weep. I'm weeping. It's allowed."),
     ('thinking', "Fascinating. Truly. I'll write eleven pages about it. Twelve. Fourteen."),
     ('surprised', "[gasps] My dear! This belongs in a museum! Fortunately, it's in one!"),
     ('happy', "Catalogued! Labelled! Spotlit! It's having a lovely day. So am I."),
     ('surprised', "Gasp! I said gasp out loud. That's how good it is."),
     ('thinking', "Curious little thing. The island kept it safe all this time. Like a pocket."))
bark('finch.set', 'finch',
     ('surprised', "A complete set! Five of five! Ring the bell! We have no bell! Shout!"),
     ('happy', "The collection is whole! Visitors will queue for miles. Short miles. It's an island."),
     ('happy', "Set complete! Do you hear that? That's history, applauding."),
     ('surprised', "All five! I'm going to faint. Catch me. No, catch the relics!"),
     ('happy', "Finished! A whole exhibit! You've made an old professor very loud."))
bark('finch.rare', 'finch',
     ('surprised', "[gasps] Treasure! Real treasure! I've only ever read about pieces like this!"),
     ('surprised', "Oh. Oh my. I need my good gloves. My very good gloves."),
     ('happy', "This goes in the centre of the hall. Under a spotlight. Under two spotlights!"),
     ('surprised', "Do you know what this is worth? Neither do I! It's priceless! Literally!"))

bark('juni.greet', 'juni',
     ('neutral', "Ember and Anvil. Don't touch the anvil. It's hot. Everything's hot."),
     ('neutral', "Oh, it's you. Good. You're less annoying than the other customers."),
     ('thinking', "Back again? Bring ore. I'll make it worth more. Basically magic. With hammers."),
     ('neutral', "Hey, rookie. The forge is lit. My patience is not."),
     ('happy', "Rookie! Got anything sparkly? I've got a crown to design. Someday."),
     ('neutral', "Aunt Marge says be friendly. This is me being friendly. Enjoy it."),
     ('thinking', "Welcome. Mind the sparks. They don't mind you."),
     ('happy', "Hi. Don't tell Aunt Marge I said hi. She'll think I'm going soft."))
bark('juni.smelt', 'juni',
     ('neutral', "Smelting. Go dig. Watching ore melt is not a spectator sport."),
     ('thinking', "Into the fire. Comes out an ingot. Worth way more. You're welcome in advance."),
     ('happy', "Smelting now. It'll be beautiful. Like me, but heavier."),
     ('neutral', "On it. I'll radio when it's done. Try not to die meanwhile."),
     ('thinking', "Heat it, pour it, cool it. Easy. Unless you're bad at it. I'm not."),
     ('neutral', "Smelting. If it explodes, it was like that when I found it."))
bark('juni.commission', 'juni',
     ('happy', "Commission delivered. The customer cried. Happy crying. Probably."),
     ('happy', "Another masterpiece. Someone frame me. Not the ring. Me."),
     ('neutral', "Paid in full. Aunt Marge is pretending she isn't proud. Badly."),
     ('thinking', "Every ring is practice. For the crown. The one fit for the sea."),
     ('happy', "Delivered! I'm getting good at this. I was already good. Now I'm better."),
     ('neutral', "They loved it. Of course they did. I made it."),
     ('thinking', "Keep bringing relics, rookie. A crown that big needs a bit of everything."))
bark('juni.done', 'juni',
     ('neutral', "Forge here. Your ingots are done. You're welcome. I'm amazing."),
     ('neutral', "Ding. That's me, being a bell. Your job's finished."),
     ('happy', "Ingots are ready. They're gorgeous. Come get them before I keep them."),
     ('neutral', "Job's done, rookie. The forge is empty and I'm bored. Fix both."),
     ('thinking', "Your order's cooling on the rack. Don't make me come down there."),
     ('neutral', "Hey. Your stuff's done. Also, Aunt Marge says eat something. Bye."))

bark('mayor.greet', 'mayor',
     ('happy', "Ah, citizen! Welcome to the projects kiosk. Bring coin, and civic pride."),
     ('neutral', "Good day, good day! Have you considered funding a ribbon? I mean, a project?"),
     ('happy', "Ah! My favourite constituent! You haven't voted for me yet. But you will."),
     ('thinking', "Lady Snips is polished and ready. She lives for ribbons. As do I."),
     ('happy', "Citizen! Burrowbay grows, thanks to you. And me. Mostly me. Partly you."),
     ('neutral', "Mayor Pudge, at your service. Projects funded, ribbons cut, speeches lengthy."),
     ('thinking', "I've prepared a short speech. Forty minutes. Shall we fund something first?"),
     ('surprised', "Citizen! Have you seen my scissors? Oh. They're in my hand. Carry on."))
bark('mayor.project', 'mayor',
     ('happy', "[excited] Fetch the scissors! The big ones! Ribbon-cutting time! Oh, glorious day!"),
     ('happy', "Snip! Ahh. Nothing in this world beats a fresh ribbon. Nothing."),
     ('happy', "I hereby declare this project... open! Applause, please. More applause."),
     ('surprised', "Done! Funded! Lady Snips, my darling, we have work to do!"),
     ('happy', "On behalf of Burrowbay, thank you. On behalf of my scissors, thank you more."),
     ('thinking', "A plaque! It needs a plaque. With my name. And yours. Smaller."),
     ('happy', "Snip! Three hundred ribbons cut, and this one's my favourite. They're all my favourite."),
     ('surprised', "Wonderful! A speech! No time? A short one, then. Ahem. Hooray! There."))
bark('mayor.lift', 'mayor',
     ('happy', "A lift station! Down you go, in comfort and style! Mostly comfort."),
     ('surprised', "Going down! A lift! I'd ride it myself, but I'm afraid of holes."),
     ('happy', "Snip! Lift open! Mind the gap. The gap is very, very deep."),
     ('thinking', "Another lift! Burrowbay goes deeper. My speeches go longer. Balance!"),
     ('happy', "Lift open! Smooth as one of my speeches. One of the short ones."))

bark('pike.greet', 'pike',
     ('happy', "Ahoy, sprout! Board's full of jobs. Pick one before the gulls do."),
     ('thinking', "Did I tell you I once out-swam a shark? The shark was asleep, mind."),
     ('happy', "There's my sprout! Bounties pay well and keep you out of trouble. Somewhat."),
     ('neutral', "Morning, sprout. Or evening. Down that hole, who can tell?"),
     ('thinking', "Sailed so far north once, the compass got homesick and pointed back."),
     ('happy', "Ahoy! Come for a tall tale, or for coin? Why not both."),
     ('thinking', "Your Nana beat me at arm-wrestling once. Twice. I let her. The first time."),
     ('happy', "Ahoy! Grandad always said: work hard, sail easy, and never trust a gull."))
bark('pike.bounty_done', 'pike',
     ('happy', "Job's done and the pay's yours. Fair winds, sprout."),
     ('happy', "Ha! Neat work. Your Nana'd be proud. I'm proud. The gulls don't care."),
     ('neutral', "Contract closed. Here's your coin. Don't spend it on squid. Long story."),
     ('happy', "Well dug, sprout! I'll pin up another. There's always another."),
     ('surprised', "Already? Blistering barnacles, you're quicker than a crab at a picnic."),
     ('happy', "Paid in full! That's how legends start. Small legends. Growing ones."),
     ('thinking', "Nicely done. Reminds me of the time I caught a whale. With a teaspoon."),
     ('happy', "Tick that one off. Coin's in your pocket, smile's on my face."))
bark('pike.story_bounty', 'pike',
     ('happy', "A gold one, done! That'll matter to folk, sprout. Means more than coin."),
     ('sad', "[quietly] Good work, sprout. Your Nana did that one too. Long time ago."),
     ('happy', "Gold pin, done and dusted! I'll tell this one down the harbour. Bigger."),
     ('happy', "One for the legends, sprout. I know legends. I make most of 'em up."))

bark('pebble.greet', 'pebble',
     ('happy', "Welcome, little digger. Come in. The tea is brewing. It is mostly mud."),
     ('thinking', "Ah. You smell of the surface. Like toast, left too near the sea."),
     ('neutral', "Hello again. Browse slowly. Good things, like gravy, take time."),
     ('happy', "Little digger! Sit. Rest your paws. Your hands. Whatever you have."),
     ('thinking', "Welcome to my burrow. Every trinket here is a crumb of the great pie."),
     ('happy', "Ah, the little digger returns. Did you bring a sandwich? No? Next time."),
     ('thinking', "Come in, come in. Mind the roots. They are older than both of us."))
bark('pebble.buy', 'pebble',
     ('happy', "A fine choice. Like taking the biggest slice, and not apologising."),
     ('thinking', "Take it. Wear it well. Trinkets, like stews, improve with use."),
     ('happy', "Thank you, little digger. I shall buy cucumbers. I shall dream of sandwiches."),
     ('thinking', "Good. It will help you. Not much. Just enough. That is the best amount."),
     ('neutral', "Sold, with gratitude. And crumbs. Sorry about the crumbs."),
     ('happy', "A good trade. Like swapping a crumb for a cake. You are the cake."))

bark('any.levelup', 'dex',
     ('happy', "Level up! Ding! That's you! You did the ding!"),
     ('happy', "You're getting better, buddy! Spend a Knack point. Go on, treat yourself."),
     ('surprised', "Whoa, level up! I'm adding you to Bess's feature list. Feature: you."),
     ('happy', "Another level! You're practically a professional. Practically."),
     ('happy', "Level up! I'd throw confetti, but it's mostly gravel down there."),
     ('happy', "Level up! Bess is proud. I'm proud. Mostly of me, for the upgrades."))
bark('any.relic', 'finch',
     ('surprised', "[gasps] A relic! I heard it through the phone! Bring it to me immediately!"),
     ('surprised', "Is that what I think? I don't even know what I think! Bring it!"),
     ('happy', "A new relic! History, dug fresh! Don't drop it. Or sneeze on it."),
     ('thinking', "Ooh. Wrap it carefully, my dear. In something soft. Your sock will do."),
     ('surprised', "My dear! A relic! My heart is racing. Quite dangerous at my age."),
     ('happy', "Another piece of the puzzle! The museum thanks you. I thank you louder."),
     ('thinking', "Mark where you found it! Depth matters! Everything matters! Bring it!"))
bark('any.chest', 'marge',
     ('surprised', "A chest? Ooh, I heard the lid creak. Hon, bring me the shiny bits."),
     ('happy', "Chest opened! If it's junk, it's my junk now. Bring it up."),
     ('thinking', "Treasure chest, kid? Pirates always hid the good stuff. Then forgot where."),
     ('happy', "That's a chest! I can smell coins over the phone. Don't ask how."),
     ('surprised', "A chest! Lovely! Now don't go spending it all at Dex's."),
     ('thinking', "Ooh, a chest! If there's a gull bank in there, smash it. Gently."))
bark('any.prismite', 'marge',
     ('surprised', "Prismite? Is that prismite? Hon! Hold it like a baby! A rich baby!"),
     ('surprised', "[gasps] That's not junk! That's the opposite of junk! Get it up here!"),
     ('happy', "Prismite! Kid, I may have to hug you. Don't make it weird."),
     ('surprised', "Shiny! Rainbow shiny! I'm sitting down. I sat on a crab. Worth it."))

bark('hum.pulse', 'hum',
     ('neutral', "[slowly] Small one..."),
     ('thinking', "[slowly] Deeper... warmer... closer..."),
     ('happy', "[slowly] I feel you... digging. It tickles."),
     ('sad', "[slowly] I have slept... so long."),
     ('thinking', "[slowly] Do you hear... my heart?"),
     ('happy', "[slowly] She dug here too... the kind one."),
     ('thinking', "[slowly] The sea... is calling. Can you hear it?"),
     ('neutral', "[slowly] Gently, small one... gently."),
     ('happy', "[slowly] Warm... is it not? I keep it warm... for you."),
     ('sad', "[slowly] Mind my heart, small one. It is the only one... I have."))
bark('pebble.deep', 'pebble',
     ('thinking', "Little digger. A deep hole is like a good soup. Never rush the bottom."),
     ('thinking', "The rock above is crust. Below is filling. Below that... pudding, perhaps."),
     ('neutral', "If you meet a door, knock. If it knocks back, say please."),
     ('thinking', "Ottilie dug here. I can still smell her sandwiches. Cucumber. No crusts."),
     ('happy', "You are doing well, little digger. Like good bread, you are rising."),
     ('thinking', "Everything down here is someone's leftovers. Be respectful of old lunches."),
     ('thinking', "Listen. She is snoring. Softly. Like a kettle on a low flame."),
     ('happy', "Hungry? The moss is edible. It tastes of pepper, and regret."))
