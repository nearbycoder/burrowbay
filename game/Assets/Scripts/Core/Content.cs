using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace BB
{
    /// A change to one stat. `mul` multiplies (0.1 = +10 %), `add` adds. Charms, knacks, sets and projects are lists of these.
    public struct Mod
    {
        public string stat;
        public float mul, add;
        public Mod(string s, float m = 0, float a = 0) { stat = s; mul = m; add = a; }
        public static Mod P(string s, float pct) => new Mod(s, pct);
        public static Mod A(string s, float v) => new Mod(s, 0, v);
    }

    public class Stratum
    {
        public int n;
        public string id, name, blurb;
        public float top, bottom;
        public int hard;
        public Color a, b, glow;
        public float glowAmt, heat;   // heat per second gained (negative cools)
        public float tough;           // how many times longer a bite takes than in the sand up top
        public Color fog, ambient;
        public string music, amb, dig;
    }

    public class OreDef
    {
        public string id, name;
        public float value, min, max, weight, size = 1;
        public bool metal, gem;
        public Color tint;
        public int Index;
    }

    public class RelicDef
    {
        public string id, name, set, blurb;
        public float min, max;
        public int Index;
    }

    public class SetDef
    {
        public string id, name, perk;
        public int tier;               // 1…10: how deep it comes from, and so what its exhibits earn
        public Mod[] mods;
        public Color color;
    }

    public class HeadDef
    {
        public string id, name, blurb;
        public int tier;
        public float price, r0, r1;        // how wide a bite is (its radius) at size 1 and size 5
        public string dig;                 // sound family
        public string trick, trickBlurb;   // what this head does that the others don't
        public float Radius(int size) => Mathf.Lerp(r0, r1, (size - 1) / (Content.MaxSize - 1f));
        public float Deepest => Content.Strata.Last(s => s.hard <= tier).bottom;
        public float SizeCost(int size) => (price > 0 ? price : 50) * .25f * Mathf.Pow(2.2f, size - 1);
    }

    /// Ten levels of one thing, with a new ability at level 5 and another at level 10.
    public class GearDef
    {
        public string id, name, blurb, unit;
        public float[] values;    // level 0…10
        public float cost0, growth;
        public int minDepth;      // shown from this depth reached
        public Perk five, ten;
        public float Cost(int lv) => cost0 * Mathf.Pow(growth, lv);
        public string Icon => id == "motor" ? "dig_gun" : "gear_" + id;
        public GearDef At5(string name, string blurb) { five = new Perk { name = name, blurb = blurb }; return this; }
        public GearDef At10(string name, string blurb) { ten = new Perk { name = name, blurb = blurb }; return this; }
        public Perk At(int level) => level == 5 ? five : level == 10 ? ten : null;
    }
    public class Perk { public string name, blurb; }

    public class ItemDef
    {
        public string id, name, blurb;
        public float price;
        public int max = 20, minDepth;
    }

    public class CharmDef
    {
        public string id, name, blurb;
        public Mod[] mods;
        public float price;   // 0 = found only
    }

    public class KnackDef
    {
        public string id, tree, name, blurb;
        public int cost, row;
        public Mod[] mods;
    }

    public class ProjectDef
    {
        public string id, name, blurb;
        public float cost, depth;   // needs this depth reached
        public string needs;        // another project first
        public Mod[] mods;
    }

    public class RecipeDef
    {
        public string id, name, who, blurb;
        public (string id, int n)[] needs;
        public float time;          // seconds at Forge I
        public float minDepth;
        public bool story;
    }

    public static class Content
    {
        // ------------------------------------------------------------ strata
        public static readonly Stratum[] Strata =
        {
            S(1, "sand", "Sugar Sand", 0, 40, 1, 1.0f, "#E8C88A", "#D2A866", "#000000", 0, 0, "#F4E3C0", "Soft gold sand, shell grit and lost sunglasses.", "sand"),
            S(2, "clay", "Driftclay", 40, 100, 1, 1.2f, "#C0673F", "#9C4C2E", "#000000", 0, 0, "#3A1E14", "Wavy terracotta clay. Watch your landing.", "clay"),
            S(3, "loam", "Smuggler's Loam", 100, 180, 2, 1.5f, "#5A3E2C", "#3E2A1E", "#000000", 0, 0, "#1E1510", "Dark loam, roots and buried planks.", "loam"),
            S(4, "reef", "Fossil Reef", 180, 270, 3, 1.9f, "#E2D6BC", "#BFAE8E", "#000000", 0, 0, "#2A2620", "An ancient reef turned to stone.", "stone"),
            S(5, "vents", "Basalt Vents", 270, 370, 3, 2.3f, "#3A3540", "#211E27", "#FF6A1F", 2.6f, 3.2f, "#2A120A", "Black basalt. Hot. Very hot.", "stone"),
            S(6, "moss", "Glowmoss Caverns", 370, 480, 4, 2.9f, "#2D4F5A", "#1F3A44", "#5CFFB0", 1.8f, .6f, "#06201C", "Glowing caverns big enough to echo.", "stone"),
            S(7, "fleet", "Sunken Fleet", 480, 600, 4, 3.5f, "#3B4650", "#28313A", "#4FB9FF", .25f, .3f, "#08141C", "Wet slate and the ships that sank into it.", "stone"),
            S(8, "crystal", "Crystal Hollow", 600, 720, 5, 4.3f, "#4A3A6E", "#2F2550", "#8FD8FF", 1.5f, -1.6f, "#100A24", "Cold, singing crystal.", "crystal"),
            S(9, "machine", "Old Machine", 720, 850, 5, 5.3f, "#4E6B60", "#34463F", "#7FFFD4", .7f, 2.2f, "#0A1A16", "Somebody built something down here.", "metal"),
            S(10, "heart", "The Heartstone", 850, 1000, 6, 6.5f, "#E9B7C6", "#C98AA0", "#FF8FC0", 1.7f, 4.4f, "#2A0E1A", "Warm, pearly rock. It's breathing.", "flesh"),
        };
        public static readonly float[] Gates = { 180, 370, 600, 850 };

        static Stratum S(int n, string id, string name, float top, float bottom, int hard, float tough, string a, string b, string glow, float ga, float heat, string fog, string blurb, string dig)
        {
            var s = new Stratum { n = n, id = id, name = name, top = top, bottom = bottom, hard = hard, tough = tough, a = C(a), b = C(b), glow = C(glow), glowAmt = ga, heat = heat, fog = C(fog), blurb = blurb, dig = dig };
            s.ambient = Color.Lerp(s.a, s.fog, .5f) * .22f;
            s.music = "s" + n; s.amb = "amb_s" + n;
            return s;
        }
        public static Color C(string hex) { ColorUtility.TryParseHtmlString(hex, out var c); return c; }

        public static Stratum At(float depth)
        {
            var s = Strata[0];
            foreach (var t in Strata) if (depth >= t.top) s = t;
            return s;
        }
        public static int Hardness(float depth) => depth < 0 ? 1 : At(depth).hard;

        // ------------------------------------------------------------ ores
        public static readonly OreDef[] Ores =
        {
            O("sea_glass", "Sea Glass", 3, 0, 60, 10, "#8FE3CF", gem: true),
            O("sand_dollar", "Sand Dollar", 4, 0, 42, 8, "#F3E4C8"),
            O("coal", "Coal", 5, 14, 150, 8, "#2B2B30"),
            O("copper", "Copper", 9, 38, 150, 9, "#D97A4A", metal: true),
            O("tin", "Tin", 12, 50, 170, 7, "#B9C2C9", metal: true),
            O("amber", "Amber", 17, 80, 210, 5, "#F2A33A", gem: true),
            O("iron", "Iron", 23, 100, 270, 8, "#8C7468", metal: true),
            O("silver", "Silver", 34, 125, 290, 6, "#DDE3EA", metal: true),
            O("pearl", "Pearl", 48, 180, 300, 5, "#FFF3F6", gem: true),
            O("coralite", "Coralite", 56, 180, 285, 6, "#FF7F66", gem: true),
            O("gold", "Gold", 66, 190, 390, 6, "#FFC23D", metal: true),
            O("obsidian", "Obsidian", 90, 270, 400, 7, "#251E33", gem: true),
            O("ruby", "Ruby", 125, 285, 430, 5, "#F0304A", gem: true),
            O("glowcap_emerald", "Glowcap Emerald", 170, 370, 520, 6, "#2FE08A", gem: true),
            O("moonstone", "Moonstone", 195, 380, 500, 4, "#CFE0FF", gem: true),
            O("doubloon", "Doubloon", 300, 480, 640, 7, "#FFCF4A", metal: true),
            O("platinum", "Platinum", 370, 485, 710, 6, "#E6EAF2", metal: true),
            O("amethyst", "Amethyst", 580, 600, 745, 6, "#B07CFF", gem: true),
            O("sapphire", "Sapphire", 680, 600, 765, 5, "#3AA7FF", gem: true),
            O("mythril", "Mythril", 1050, 720, 905, 6, "#9FF5E9", metal: true),
            O("aurum_gear", "Aurum Gear", 1250, 720, 865, 5, "#E8B13A", metal: true),
            O("starmetal", "Starmetal", 1900, 850, 1000, 6, "#3B3E66", metal: true),
            O("heartstone_shard", "Heartstone Shard", 2500, 860, 1000, 5, "#FF8FC0", gem: true),
            O("prismite", "Prismite", 4000, 270, 1000, .18f, "#FFFFFF", gem: true),
        };
        static OreDef O(string id, string name, float v, float min, float max, float w, string tint, bool metal = false, bool gem = false) =>
            new OreDef { id = id, name = name, value = Mathf.Round(v * (min < 40 ? 1 : min < 100 ? 1.3f : min < 270 ? 1.6f : 2f)), min = min, max = max, weight = w, tint = C(tint), metal = metal, gem = gem };

        // ------------------------------------------------------------ relics
        public static readonly SetDef[] Sets =
        {
            Set("beachcomber", "Beachcomber's Haul", 1, "Sell prices +4%", "#58B7E8", Mod.P("sell", .04f)),
            Set("clayfolk", "The Clay Folk", 2, "Dig speed +5%", "#C0673F", Mod.P("digRate", .05f)),
            Set("smugglers", "Smugglers' Stash", 3, "Pack +3 slots", "#8A5A22", Mod.A("pack", 3)),
            Set("fossils", "Fossil Record", 4, "Radar range +15%", "#E2D6BC", Mod.P("radar", .15f)),
            Set("embers", "Ember Relics", 5, "Heat capacity +12%", "#FF6A1F", Mod.P("heatMax", .12f)),
            Set("glowmoss", "Glowmoss Wonders", 6, "Lantern +20%", "#5CFFB0", Mod.P("light", .2f)),
            Set("fleet", "The Lost Fleet", 7, "Bounties pay +12%", "#4FB9FF", Mod.P("bounty", .12f)),
            Set("crystal", "Crystal Choir", 8, "Gems worth +10%", "#8FD8FF", Mod.P("gem", .1f)),
            Set("machine", "The Old Machine", 9, "Forge 20% faster", "#7FFFD4", Mod.P("forge", .2f)),
            Set("heart", "Heart of the Island", 10, "Health +20%", "#FF8FC0", Mod.P("hp", .2f)),
            Set("oddities", "Odds & Ends", 5, "XP +10%", "#FFD84A", Mod.P("xp", .1f)),
            Set("treasure", "The Royal Hoard", 9, "Museum income +25%", "#FFC23D", Mod.P("museum", .25f)),
        };
        static SetDef Set(string id, string name, int tier, string perk, string col, params Mod[] m) => new SetDef { id = id, name = name, tier = tier, perk = perk, mods = m, color = C(col) };

        public static readonly RelicDef[] Relics = BuildRelics();
        static RelicDef[] BuildRelics()
        {
            var l = new List<RelicDef>();
            void R(string set, float min, float max, params (string id, string name, string blurb)[] items)
            {
                foreach (var it in items) l.Add(new RelicDef { id = it.id, name = it.name, blurb = it.blurb, set = set, min = min, max = max });
            }
            R("beachcomber", 2, 40,
              ("message_bottle", "Message in a Bottle", "\"Whoever finds this: the island hums at night. — O.\""),
              ("duck_admiral", "Rubber Duck Admiral", "Commanded the bathtub fleet with distinction."),
              ("lost_flipflop", "The Lost Flip-Flop", "Its partner is still out there. Somewhere."),
              ("sand_pail", "Tiny Sand Pail", "Every great dig starts with one of these."),
              ("retro_shades", "Retro Shades", "Too cool to stay buried."));
            R("clayfolk", 40, 100,
              ("clay_whistle", "Clay Whistle", "Plays one note. It's a very good note."),
              ("painted_bead", "Painted Bead", "Blue and gold, like the bay at noon."),
              ("handprint_tile", "Handprint Tile", "A child's hand, pressed in clay 400 years ago."),
              ("clay_gull", "Little Clay Gull", "Even ancient gulls wanted your chips."),
              ("fisher_charm", "Fisher's Charm", "Carved to bring the boats home."));
            R("smugglers", 100, 180,
              ("brass_compass", "Brass Compass", "Points down. Always down."),
              ("spyglass", "Smuggler's Spyglass", "For spotting the harbour master first."),
              ("rum_jug", "Stoneware Jug", "Empty. Suspiciously empty."),
              ("smuggler_ledger", "Smuggler's Ledger", "Every page says \"the Mayor's grandad owes us\"."),
              ("lockpick_roll", "Lockpick Roll", "Leather, oiled, and very well used."));
            R("fossils", 180, 270,
              ("ammonite", "Ammonite", "A spiral that's been spinning for a hundred million years."),
              ("shark_tooth", "Giant Shark Tooth", "The size of your hand. The shark was not small."),
              ("trilobite", "Trilobite", "The original bottom-dweller."),
              ("fossil_fern", "Fossil Fern", "A leaf from a forest that lived under the sea."),
              ("seacow_skull", "Sea Cow Skull", "Gentle giant. Big teeth for grass."));
            R("embers", 270, 370,
              ("fire_opal_idol", "Fire Opal Idol", "Warm to the touch. Always."),
              ("obsidian_blade", "Obsidian Blade", "Sharper than Marge's tongue."),
              ("melted_bell", "Melted Bell", "It rang once, then the vents rang back."),
              ("salamander_scale", "Salamander Scale", "Shed by something that liked it hot."),
              ("ember_lantern", "Ember Lantern", "Never needed oil. Never went out."));
            R("glowmoss", 370, 480,
              ("glowcap_jar", "Glowcap Jar", "A jar of light that someone saved for later."),
              ("lanternfish", "Fossil Lanternfish", "It brought its own light to the party."),
              ("spore_crown", "Spore Crown", "Royalty, as far as mushrooms are concerned."),
              ("cave_pearl", "Cave Pearl", "Grown drip by drip in the dark."),
              ("miner_helmet", "Old Miner's Helmet", "Stamped O.B. — Nana's?"));
            R("fleet", 480, 600,
              ("captain_hat", "Captain's Hat", "Salt-stiff, proud, and too big for anyone alive."),
              ("wheel_spoke", "Wheel Spoke", "From the wheel of the Marigold."),
              ("golden_cutlass", "Golden Cutlass", "For ceremonies. Mostly."),
              ("figurehead", "Figurehead Fragment", "She led the fleet into the deep."),
              ("marigold_bell", "Bell of the Marigold", "Pike's grandad rang this as she went down."));
            R("crystal", 600, 720,
              ("singing_crystal", "Singing Crystal", "Hum at it. It hums back."),
              ("prism_lens", "Prism Lens", "Makes rainbows out of lantern light."),
              ("geode_egg", "Geode Egg", "Plain outside. Not inside."),
              ("frost_rose", "Frost Rose", "A rose of ice that never melts."),
              ("crystal_harp", "Crystal Harp", "Three strings. Each one sounds like a sigh."));
            R("machine", 720, 850,
              ("clockwork_bird", "Clockwork Bird", "Wind it up and it sings the island's song."),
              ("cog_heart", "Cog Heart", "Ticks in time with something much bigger."),
              ("pressure_gauge", "Pressure Gauge", "The needle points to \"ASLEEP\"."),
              ("gear_key", "Gear Key", "Opens something. Somewhere. Probably."),
              ("automaton_hand", "Automaton Hand", "It waves if you wave first."));
            R("heart", 850, 1000,
              ("tide_rune", "Tide Rune", "Glows brighter at high tide."),
              ("barnacle_crown", "Barnacle Crown", "Grown, not made."),
              ("pearl_comb", "Mother-of-Pearl Comb", "For combing very large hair. Or seaweed."),
              ("lullaby_stone", "Lullaby Stone", "Hold it to your ear: a song for sleeping giants."),
              ("shell_scale", "Shell Scale", "A flake of the island's own shell."));
            R("oddities", 10, 900,
              ("toy_digger", "Toy Digger", "Your first excavator, probably."),
              ("windup_crab", "Wind-up Crab", "Walks sideways. Of course it does."),
              ("yoyo", "Glow Yo-Yo", "Still has its string. Still has its glow."),
              ("snow_globe", "Lighthouse Snow Globe", "Shake it and it snows on Burrowbay."),
              ("tin_robot", "Tin Robot", "Beep boop. Mostly boop."));
            R("treasure", 300, 1000,
              ("jeweled_egg", "Jeweled Egg", "Too fancy to have come from any bird."),
              ("ruby_ring", "Ruby Ring", "Engraved: \"To O., from the sea.\""),
              ("golden_idol", "Golden Crab Idol", "The island's first fan club made this."),
              ("diamond_tiara", "Diamond Tiara", "Finch had to sit down."),
              ("star_sapphire", "Star Sapphire", "There's a six-pointed star trapped inside."));
            for (int i = 0; i < l.Count; i++) l[i].Index = i;
            return l.ToArray();
        }

        // ------------------------------------------------------------ the dig-gun's heads
        // A new head at size 1 already cuts wider than the last one at its widest, so buying one is never a step back.
        public const int MaxSize = 5;
        public static readonly HeadDef[] Heads =
        {
            new HeadDef { id = "trowel", name = "Trowel", tier = 1, price = 0, r0 = 0.62f, r1 = 0.86f, dig = "scoop", blurb = "Nana's old scoop. Sand and clay only." },
            new HeadDef { id = "spade", name = "Spade", tier = 2, price = 320, r0 = 0.93f, r1 = 1.14f, dig = "scoop", blurb = "Bites through loam and roots.",
                          trick = "Heave", trickBlurb = "Every fourth scoop is a huge one." },
            new HeadDef { id = "pick", name = "Pickaxe", tier = 3, price = 8000, r0 = 1.22f, r1 = 1.46f, dig = "pick", blurb = "Cracks fossil reef and basalt.",
                          trick = "Shatter", trickBlurb = "One hit in three cracks the rock behind it too." },
            new HeadDef { id = "auger", name = "Auger", tier = 4, price = 100000, r0 = 1.55f, r1 = 1.82f, dig = "drill", blurb = "Spins through glowmoss and slate.",
                          trick = "Bore", trickBlurb = "Every bite drills in far deeper." },
            new HeadDef { id = "lance", name = "Thermal Lance", tier = 5, price = 1200000, r0 = 1.92f, r1 = 2.22f, dig = "lance", blurb = "Melts crystal and old metal.",
                          trick = "Long Reach", trickBlurb = "Melts rock from nine metres away." },
            new HeadDef { id = "quake", name = "Quake Bore", tier = 6, price = 5000000, r0 = 2.32f, r1 = 2.75f, dig = "quake", blurb = "Hums at the island's own pitch.",
                          trick = "Aftershock", trickBlurb = "Keep digging and every tenth bite shakes loose all the ore around it." },
        };

        // ------------------------------------------------------------ gear
        public static readonly GearDef[] Gear =
        {
            G("motor", "Motor", "Old Bess digs faster, whatever head is on her.", "bites/s", 30, 3.5f, 0, 3.4f, 3.8f, 4.2f, 4.7f, 5.2f, 5.8f, 6.4f, 7.1f, 7.9f, 8.8f, 9.8f)
                .At5("Momentum", "Keep digging and the motor winds up, to 25% faster.").At10("Overdrive", "It winds up to 50% faster."),
            G("pack", "Dig Pack", "Carry more before you head up.", "finds", 30, 3.45f, 0, 12, 16, 22, 30, 40, 54, 73, 98, 132, 178, 240)
                .At5("Picky Pocket", "When it's full, a better find pushes out your cheapest one.").At10("Gull Courier", "When it's full, a gull flies it all to Marge for 90% of the price. She needs 2 minutes between trips."),
            G("boots", "Spring Boots", "Jump higher, climb faster and survive bigger drops.", "m jump", 45, 3f, 0, 1.15f, 1.3f, 1.45f, 1.6f, 1.75f, 1.9f, 2.05f, 2.2f, 2.35f, 2.5f, 2.7f)
                .At5("Ground Pound", "Press [DUCK] in the air to slam down. It digs a crater, and the fall can't hurt you.").At10("Wall Runner", "Climb walls twice as fast."),
            G("jetpack", "Jetpack", "Hold [JUMP] in the air to fly. Refuels when it's off.", "s fuel", 140, 3.1f, 12, 0, 2.5f, 3.5f, 4.5f, 6, 7.5f, 9, 11, 13.5f, 16, 20)
                .At5("Soft Landing", "It fires by itself to catch a dangerous fall.").At10("Afterburner", "Hold [RUN] while flying to go twice as fast."),
            G("lantern", "Helmet Lantern", "See further in the dark.", "m light", 40, 2.9f, 10, 9, 11, 13, 15, 17.5f, 20, 23, 26, 29, 32, 36)
                .At5("Glint", "Ore within 4 m shines through the rock.").At10("Deep Glint", "Ore within 8 m shines through the rock."),
            G("radar", "Ore Radar", "Marks nearby ore right through the rock.", "m range", 70, 3f, 20, 6, 8, 10, 12.5f, 15, 18, 21, 25, 29, 34, 40)
                .At5("Nose for Money", "Tags the richest find in range and how far it is.").At10("Full Picture", "Tags the three richest."),
            G("hull", "Padded Vest", "More health.", "hp", 70, 3f, 30, 100, 125, 150, 180, 215, 255, 300, 350, 410, 480, 560)
                .At5("Quick Healer", "Stay out of trouble for four seconds and you heal fast.").At10("Hard Case", "Everything hurts half as much."),
            G("magnet", "Magnet Glove", "Pulls loose ore to you.", "m pull", 90, 3f, 50, 1, 1.6f, 2.2f, 2.9f, 3.6f, 4.4f, 5.2f, 6, 7, 8, 9)
                .At5("Rip", "Pulls ore out of solid rock, half a metre past every bite.").At10("Big Rip", "Reaches more than a metre past every bite."),
            G("coolant", "Coolant Rig", "Stay cool in the vents and below.", "heat", 1500, 2.6f, 240, 100, 140, 185, 240, 300, 370, 450, 540, 640, 760, 900)
                .At5("Lava Boots", "Lava can't heat you up.").At10("Cold Front", "Digging cools you down."),
        };
        static GearDef G(string id, string name, string blurb, string unit, float c0, float g, int minDepth, params float[] v) =>
            new GearDef { id = id, name = name, blurb = blurb, unit = unit, cost0 = c0, growth = g, minDepth = minDepth, values = v };
        static Dictionary<string, GearDef> gearMap;
        public static GearDef GearOf(string id) => Find(ref gearMap, Gear, g => g.id, id);

        // ------------------------------------------------------------ consumables
        public static readonly ItemDef[] Items =
        {
            new ItemDef { id = "lamp", name = "Lamp", blurb = "Sticks to any wall and lights it up.", price = 6, max = 30 },
            new ItemDef { id = "ladder", name = "Rope Ladder", blurb = "Point at a wall and it hangs from the top, 8 m long.", price = 14, max = 20 },
            new ItemDef { id = "flare", name = "Flare", blurb = "Throw it down a shaft to see the bottom.", price = 8, max = 20, minDepth = 20 },
            new ItemDef { id = "medkit", name = "Med Kit", blurb = "Heals you right up.", price = 30, max = 10, minDepth = 30 },
            new ItemDef { id = "dynamite", name = "Dynamite", blurb = "Blows a big hole. Stand back.", price = 55, max = 15, minDepth = 60 },
            new ItemDef { id = "sonar", name = "Sonar Ping", blurb = "Shows every ore nearby for a while.", price = 40, max = 10, minDepth = 60 },
            new ItemDef { id = "recall", name = "Recall Shell", blurb = "Blow into it to wake up at the surface.", price = 90, max = 5, minDepth = 100 },
            new ItemDef { id = "magnet", name = "Magnet Bomb", blurb = "Pulls in every loose ore around you.", price = 70, max = 10, minDepth = 100 },
            new ItemDef { id = "coolant", name = "Coolant Pop", blurb = "Fizzy. Cold. Takes the heat right off.", price = 25, max = 5, minDepth = 240 },
            new ItemDef { id = "clam", name = "Lucky Clam", blurb = "Doubles ore for 60 seconds.", price = 300, max = 5, minDepth = 180 },
        };
        static Dictionary<string, ItemDef> itemMap;
        public static ItemDef ItemOf(string id) => Find(ref itemMap, Items, i => i.id, id);

        // ------------------------------------------------------------ charms
        public static readonly CharmDef[] Charms =
        {
            Ch("sandpiper", "Sandpiper Feather", "Move 10% faster.", 0, Mod.P("speed", .1f)),
            Ch("penny", "Lucky Penny", "Sell for 5% more.", 400, Mod.P("sell", .05f)),
            Ch("whisker", "Mole Whisker", "Dig 12% faster.", 0, Mod.P("digRate", .12f)),
            Ch("frost", "Frost Pebble", "Heat builds 20% slower.", 0, Mod.P("heatGain", -.2f)),
            Ch("tide", "Tide Charm", "+5 pack slots.", 2500, Mod.A("pack", 5)),
            Ch("quill", "Gull Quill", "Earn 15% more XP.", 0, Mod.P("xp", .15f)),
            Ch("barnacle", "Barnacle Badge", "Take 30% less fall damage.", 600, Mod.P("fall", -.3f)),
            Ch("ember", "Ember Heart", "Dig 20% faster below 270 m.", 0, Mod.P("digDeep", .2f)),
            Ch("moth", "Glow Moth", "Lantern reaches 30% further.", 0, Mod.P("light", .3f)),
            Ch("rose", "Compass Rose", "Radar reaches 30% further.", 3500, Mod.P("radar", .3f)),
            Ch("lodestone", "Lodestone Shell", "Magnet pulls 50% further.", 0, Mod.P("magnet", .5f)),
            Ch("ticket", "Hot Pick Ticket", "Hot Picks pay 40% more.", 8000, Mod.P("hot", .4f)),
            Ch("monocle", "Curator's Monocle", "Museum income +20%.", 0, Mod.P("museum", .2f)),
            Ch("bellows", "Bellows Pin", "Forge jobs 25% faster.", 0, Mod.P("forge", .25f)),
            Ch("coin", "Captain's Coin", "Bounties pay 20% more.", 0, Mod.P("bounty", .2f)),
            Ch("ribbon", "Pudge's Ribbon", "Town projects 10% cheaper.", 0, Mod.P("projectCost", -.1f)),
            Ch("cog", "Kettleby Cog", "Upgrades 8% cheaper.", 12000, Mod.P("upCost", -.08f)),
            Ch("sock", "Featherfall Sock", "Fall slower and safer.", 0, Mod.P("fall", -.5f), Mod.P("gravity", -.25f)),
            Ch("wind", "Second Wind", "Once per trip, a blackout leaves you standing.", 0, Mod.A("secondWind", 1)),
            Ch("bell", "Diver's Bell", "Jetpack fuel +30%.", 30000, Mod.P("fuel", .3f)),
            Ch("splinter", "Prism Splinter", "Prismite turns up twice as often.", 0, Mod.P("prism", 1f)),
            Ch("clampearl", "Clam Pearl", "12% chance to get two of an ore.", 0, Mod.A("double", .12f)),
            Ch("hermit", "Hermit's Shell", "Below 850 m: 30% less heat, 20% more health.", 0, Mod.P("heartHeat", -.3f), Mod.P("heartHp", .2f)),
            Ch("whisper", "Grandmother's Whisper", "Ore within 4 m glows through walls.", 0, Mod.A("xray", 4)),
        };
        static CharmDef Ch(string id, string name, string blurb, float price, params Mod[] m) => new CharmDef { id = id, name = name, blurb = blurb, price = price, mods = m };
        static Dictionary<string, CharmDef> charmMap;
        public static CharmDef CharmOf(string id) => Find(ref charmMap, Charms, c => c.id, id);

        // ------------------------------------------------------------ knacks (skill trees)
        public static readonly KnackDef[] Knacks =
        {
            K("grip", "dig", 0, 1, "Firm Grip", "Dig 10% faster.", Mod.P("digRate", .1f)),
            K("swing", "dig", 0, 1, "Wide Swing", "Dig holes 8% wider.", Mod.P("digSize", .08f)),
            K("footing", "dig", 1, 1, "Sure Footing", "30% less fall damage.", Mod.P("fall", -.3f)),
            K("rat", "dig", 1, 2, "Tunnel Rat", "Move 12% faster underground.", Mod.P("speedDeep", .12f)),
            K("hardened", "dig", 2, 2, "Heat Hardened", "Heat capacity +20%.", Mod.P("heatMax", .2f)),
            K("hide", "dig", 2, 2, "Tough Hide", "Health +20%.", Mod.P("hp", .2f)),
            K("tap", "dig", 3, 3, "Double Tap", "8% of digs bite 60% wider.", Mod.A("doubleTap", .08f)),
            K("breaker", "dig", 3, 3, "Rockbreaker", "Dig 25% faster in the hardest rock you can dig.", Mod.P("digHard", .25f)),

            K("eye", "find", 0, 1, "Keen Eye", "Radar range +20%.", Mod.P("radar", .2f)),
            K("pockets", "find", 0, 1, "Deep Pockets", "+4 pack slots.", Mod.A("pack", 4)),
            K("lamp", "find", 1, 1, "Long Lamp", "Lantern +25%.", Mod.P("light", .25f)),
            K("strike", "find", 1, 2, "Lucky Strike", "8% chance to get two of an ore.", Mod.A("double", .08f)),
            K("relic", "find", 2, 2, "Relic Sense", "Relics and journal pages show on radar.", Mod.A("relicRadar", 1)),
            K("nose", "find", 2, 2, "Treasure Nose", "Chests and gull banks show on radar.", Mod.A("chestRadar", 1)),
            K("cutter", "find", 3, 3, "Gem Cutter", "Gems are worth 15% more.", Mod.P("gem", .15f)),
            K("magnetic", "find", 3, 3, "Magnetic Personality", "Magnet +40%.", Mod.P("magnet", .4f)),

            K("haggle", "trade", 0, 1, "Haggler", "Sell for 6% more.", Mod.P("sell", .06f)),
            K("hands", "trade", 0, 1, "Hot Hands", "Hot Picks pay 25% more.", Mod.P("hot", .25f)),
            K("hunter", "trade", 1, 2, "Bounty Hunter", "Bounties pay 15% more.", Mod.P("bounty", .15f)),
            K("patron", "trade", 1, 2, "Patron of the Arts", "Museum income +15%.", Mod.P("museum", .15f)),
            K("blast", "trade", 2, 2, "Blast Furnace", "Forge jobs 20% faster.", Mod.P("forge", .2f)),
            K("eye2", "trade", 2, 2, "Smith's Eye", "Commissions pay 15% more.", Mod.P("commission", .15f)),
            K("coupon", "trade", 3, 3, "Coupon Clipper", "Upgrades 7% cheaper.", Mod.P("upCost", -.07f)),
            K("interest", "trade", 3, 3, "Compound Interest", "Museum keeps earning up to 4 h while away.", Mod.A("offline", 2)),
        };
        static KnackDef K(string id, string tree, int row, int cost, string name, string blurb, params Mod[] m) =>
            new KnackDef { id = id, tree = tree, row = row, cost = cost, name = name, blurb = blurb, mods = m };
        public static readonly (string id, string name, string who)[] Trees = { ("dig", "Digger", "Dex"), ("find", "Prospector", "Finch"), ("trade", "Merchant", "Marge") };

        // ------------------------------------------------------------ town projects (the Mayor's kiosk)
        public static readonly ProjectDef[] Projects =
        {
            P("lift_1", "Lift Station: 100 m", "A cage that drops you to 100 m.", 1800, 100, null),
            P("market", "Market Stall", "Marge gets a fourth Hot Pick and better prices.", 3500, 60, null, Mod.A("hotPicks", 1), Mod.P("sell", .03f)),
            P("charm_1", "Charm Case", "A second charm slot.", 6000, 120, null, Mod.A("charms", 1)),
            P("forge_2", "Forge II", "A second forge slot and 25% faster jobs.", 9000, 120, null, Mod.A("forgeSlots", 1), Mod.P("forge", .25f)),
            P("board_2", "Bounty Board II", "A fourth bounty and richer rewards.", 14000, 180, null, Mod.A("bounties", 1), Mod.P("bounty", .15f)),
            P("lift_2", "Lift Station: 270 m", "Straight down to the vents.", 32000, 270, "lift_1"),
            P("museum_east", "Museum East Wing", "Museum income +30%.", 25000, 270, null, Mod.P("museum", .3f)),
            P("charm_2", "Charm Cabinet", "A third charm slot.", 120000, 370, "charm_1", Mod.A("charms", 1)),
            P("lift_3", "Lift Station: 480 m", "Down to the Sunken Fleet.", 120000, 480, "lift_2"),
            P("burrow", "Pebble's Burrow", "Pebble opens a shop down in her burrow, just under the second seal.", 60000, 470, null),
            P("forge_3", "Forge III", "A third forge slot and 30% faster jobs.", 420000, 480, "forge_2", Mod.A("forgeSlots", 1), Mod.P("forge", .3f)),
            P("museum_west", "Museum West Wing", "Museum income +40%.", 200000, 600, "museum_east", Mod.P("museum", .4f)),
            P("lift_4", "Lift Station: 720 m", "Down to the Old Machine.", 320000, 720, "lift_3"),
            P("charm_3", "Charm Vault", "A fourth charm slot.", 600000, 720, "charm_2", Mod.A("charms", 1)),
            P("lift_5", "Lift Station: 845 m", "To the Heartstone's door.", 600000, 850, "lift_4"),
        };
        static ProjectDef P(string id, string name, string blurb, float cost, float depth, string needs, params Mod[] m) =>
            new ProjectDef { id = id, name = name, blurb = blurb, cost = cost, depth = depth, needs = needs, mods = m };
        public static readonly float[] LiftDepths = { 100, 270, 480, 720, 850 };

        // ------------------------------------------------------------ the forge
        public static readonly RecipeDef[] Recipes =
        {
            Rc("bangle", "Copper Bangle", "Gertie at the ice-cream cart", 40, 40, ("ingot_copper", 3)),
            Rc("whistle", "Tin Whistle", "the lifeguard", 45, 50, ("ingot_tin", 2)),
            Rc("lantern", "Sea Glass Lantern", "the lighthouse keeper", 60, 50, ("ore_sea_glass", 5), ("ingot_tin", 1)),
            Rc("pendant", "Amber Pendant", "A honeymooning couple", 70, 80, ("ore_amber", 1), ("ingot_copper", 2)),
            Rc("anchor", "Iron Anchor Charm", "Pike's crew", 80, 100, ("ingot_iron", 3)),
            Rc("tidering", "Silver Tide Ring", "A nervous fisherman (it's a proposal)", 90, 125, ("ingot_silver", 2), ("ore_pearl", 1)),
            Rc("coralpin", "Coral Crown Pin", "the harbour choir", 110, 180, ("ore_coralite", 2), ("ingot_gold", 1)),
            Rc("locket", "Gold Locket", "Marge (don't tell her you know)", 130, 285, ("ingot_gold", 2), ("ore_ruby", 1)),
            Rc("dagger", "Obsidian Letter-Opener", "Mayor Pudge", 130, 270, ("ore_obsidian", 2), ("ingot_iron", 2)),
            Rc("circlet", "Glowcap Circlet", "the night-market dancers", 150, 370, ("ore_glowcap_emerald", 2), ("ingot_silver", 2)),
            Rc("brooch", "Moonstone Brooch", "Professor Finch", 160, 380, ("ore_moonstone", 1), ("ingot_platinum", 1)),
            Rc("medal", "Captain's Medal", "Pike, for his grandad", 180, 480, ("ore_doubloon", 3), ("ingot_gold", 1)),
            Rc("scepter", "Sapphire Scepter", "the resort developers (Juni overcharges)", 210, 600, ("ore_sapphire", 2), ("ingot_platinum", 2)),
            Rc("chalice", "Amethyst Chalice", "the museum gala", 200, 600, ("ore_amethyst", 2), ("ingot_silver", 2)),
            Rc("mail", "Mythril Mail Charm", "Dex (for \"safety third\")", 240, 720, ("ingot_mythril", 3)),
            Rc("clockheart", "Clockwork Heart", "Pebble", 260, 720, ("ore_aurum_gear", 2), ("ingot_mythril", 1)),
            Rc("starcompass", "Star Compass", "Every sailor in town", 300, 850, ("ingot_starmetal", 2), ("ore_sapphire", 1)),
            new RecipeDef { id = "seacrown", name = "The Sea Crown", who = "Grandmother Burrow", time = 600, minDepth = 900, story = true, blurb = "Juni's masterpiece.",
                            needs = new[] { ("ore_heartstone_shard", 3), ("ingot_mythril", 3), ("ingot_starmetal", 2), ("ore_prismite", 1), ("ore_pearl", 3) } },
        };
        static RecipeDef Rc(string id, string name, string who, float time, float depth, params (string, int)[] needs) =>
            new RecipeDef { id = id, name = name, who = who, time = time, minDepth = depth, needs = needs };

        /// Smelting turns one ore into one ingot worth this much more.
        public const float IngotMul = 1.65f, SmeltSeconds = 14, CommissionMul = 2.4f;
        public static float IngotValue(string oreId) => OreOf(oreId).value * IngotMul;

        // ------------------------------------------------------------ lookups
        static Dictionary<string, OreDef> oreMap;
        static Dictionary<string, RelicDef> relicMap;
        public static OreDef OreOf(string id)
        {
            if (oreMap == null)
            {
                oreMap = new Dictionary<string, OreDef>();
                for (int i = 0; i < Ores.Length; i++) { Ores[i].Index = i; oreMap[Ores[i].id] = Ores[i]; }
            }
            return oreMap.TryGetValue(id, out var o) ? o : null;
        }
        public static RelicDef RelicOf(string id)
        {
            if (relicMap == null) relicMap = Relics.ToDictionary(r => r.id);
            return relicMap.TryGetValue(id, out var r) ? r : null;
        }
        static Dictionary<string, SetDef> setMap;
        static Dictionary<string, HeadDef> headMap;
        public static SetDef SetOf(string id) => Find(ref setMap, Sets, s => s.id, id);
        public static HeadDef HeadOf(string id) => Find(ref headMap, Heads, h => h.id, id);

        /// These are looked up every frame (the held head, mostly): a dictionary built once instead of a LINQ search,
        /// which allocated a closure each call. Throws on an unknown id, as First did.
        static T Find<T>(ref Dictionary<string, T> map, T[] all, Func<T, string> key, string id)
        {
            map ??= all.ToDictionary(key);
            return map.TryGetValue(id ?? "", out var v) ? v : throw new InvalidOperationException("no " + typeof(T).Name + " " + id);
        }

        /// Base worth of a stack key such as ore_gold or ingot_gold.
        public static float Worth(string key)
        {
            if (key.StartsWith("ore_")) return OreOf(key.Substring(4))?.value ?? 0;
            if (key.StartsWith("ingot_")) return IngotValue(key.Substring(6));
            return 0;
        }
        public static string NameOf(string key)
        {
            if (key.StartsWith("ore_")) return OreOf(key.Substring(4))?.name ?? key;
            if (key.StartsWith("ingot_")) return (OreOf(key.Substring(6))?.name ?? key) + " Ingot";
            if (key.StartsWith("relic_")) return RelicOf(key.Substring(6))?.name ?? key;
            return key;
        }
        static readonly HashSet<string> counted = new HashSet<string> { "sand_dollar", "pearl", "ruby", "glowcap_emerald", "moonstone", "doubloon", "amethyst", "sapphire", "aurum_gear", "heartstone_shard" };
        /// "1 Ruby", "3 Rubies", "3 Iron", "2 Iron Ingots".
        public static string Some(int n, string key)
        {
            string name = NameOf(key);
            bool many = n != 1 && (key.StartsWith("ingot_") || key.StartsWith("ore_") && counted.Contains(key.Substring(4)));
            return $"{n} {(!many ? name : name.EndsWith("y") ? name.Substring(0, name.Length - 1) + "ies" : name + "s")}";
        }
        public static string IconOf(string key) => key.StartsWith("ingot_") ? "ingot" : key;

        public static float RecipePay(RecipeDef r) => r.needs.Sum(n => Worth(n.id) * n.n) * CommissionMul;

        // ------------------------------------------------------------ levels
        public static float XpFor(int level) => Mathf.Round(80 * Mathf.Pow(1.33f, level - 1) / 5) * 5;
        /// Dollars a minute for one exhibit: about a fiftieth of what digging earns where it came from, so a finished set (which
        /// pays double) brings in a fifth.
        public static float MuseumRate(SetDef s) => 8 * Mathf.Pow(2.5f, s.tier - 1);
    }
}
