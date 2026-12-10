using System.Linq;
using UnityEngine;

namespace BB
{
    /// When each scene plays. Every beat plays once per save (State.seen) unless it's a bark.
    public static class Story
    {
        static State S => Game.S;
        static Game G => Game.I;
        public static bool Finale;          // standing in the Heartpearl's chamber
        static int lastStratum;
        static float barkT, nagT, heartNagT;

        public static bool Once(string beat, System.Action done = null, bool block = false, int freeAfter = 0, System.Action onFree = null)
        {
            if (S.Seen(beat)) return false;
            S.seen.Add(beat);
            Talk.Scene(beat, done, block, freeAfter, onFree);
            return true;
        }

        static void TipOnce(string key, string text)
        {
            if (S.Seen(key)) return;
            S.seen.Add(key);
            Ui.Tip(text);
        }

        public static void Begin(bool fresh)
        {
            Finale = false;
            lastStratum = Content.At(G.P.Depth).n;
            // Pike holds you for the welcome and the inheritance (four lines), then talks on while you walk to the lot
            if (fresh) Once("ch.arrival", null, true, 4, () => Ui.Tip("Walk to Lot 9 (the roped-off sand) and hold [FIRE] to dig."));
            barkT = 40;
        }

        /// Called when you reach a new max depth.
        public static void Deeper(float depth)
        {
            var st = Content.At(depth);
            if (st.n > lastStratum)
            {
                lastStratum = st.n;
                G.FillBounties();   // Pike's board catches up with how deep you dig
                if (Once("ch.strata." + st.n)) { }
                Ui.Banner(st.name, $"{st.top:0}–{st.bottom:0} m", st.glow.maxColorComponent > 0 ? st.glow : st.a);
                Music.Sting("sting_newstrata");
            }
            if (depth > 500 && !S.Seen("ch.wreck")) Once("ch.wreck");
        }

        public static void Tick(float dt)
        {
            var p = G.P.transform.position;
            float depth = G.P.Depth;
            // first steps into the lot
            if (Vox.InLot(p) && p.y < 1 && Mathf.Abs(p.z) < 15) Once("ch.lot9");
            // standing on a closed gate
            for (int g = 0; g < 4; g++)
            {
                float gd = Content.Gates[g];
                if (!S.gatesOpen.Contains(g + 1) && depth > gd - 4 && depth < gd + .5f) Once("ch.gate." + (g + 1));
            }
            if (depth > 362 && depth < 395 && S.gatesOpen.Contains(2) && Vector3.Distance(p, Pebble.Home) < 9) Once("ch.pebble");
            // the mayor finds out, next time you're up top after gate 3
            if (S.gatesOpen.Contains(3) && depth < 1 && p.z > 20) Once("ch.mayor_turn");
            // first-time tips, shown once a save, never over a conversation
            if (!Talk.I.Busy)
            {
                if (depth > 3.5f && depth < 40 && G.P.grounded && !Stats.Jetpack && S.Items("ladder") == 0)
                    TipOnce("tip.climb", "No way up? Dig a notch into the wall at chest height and walk into it to climb. Dex sells rope ladders, and a jetpack.");
                else if (S.items.Exists(e => e.v > 0) && depth > 2)
                    TipOnce("tip.gadget", "Pick a gadget with [SWAP], then use it with [SIG].");
                else if (S.level >= 2 && depth < 1)
                    TipOnce("tip.book", "[SHOP] opens your Field Book: knacks to spend, goals, relics and Nana's journal.");
            }
            // the Heartpearl
            Finale = depth > 970 && S.heads.Contains("quake");
            if (Finale) Once("ch.heart", () => Ui.Ending(), true);
            else if (depth > 965 && Time.time > heartNagT) { heartNagT = Time.time + 20; Ui.Toast("The Heartpearl hums, but won't wake for anything less than the Quake Bore.", "head_quake", "bad"); }

            barkT -= dt;
            if (barkT <= 0 && !Talk.I.Busy)
            {
                barkT = Random.Range(45, 90);
                if (depth > 850) Talk.Bark("hum.pulse");
                else if (depth > 370 && S.Seen("ch.pebble") && Random.value < .35f) Talk.Bark("pebble.deep");
            }
            // gentle phone nags
            nagT -= dt;
            if (nagT <= 0)
            {
                nagT = 6;
                if (G.P.heat > Stats.HeatMax * .7f) { Talk.Bark("dex.heat"); nagT = 40; }
                else if (G.P.hp < Stats.Hp(depth) * .3f) { Talk.Bark("dex.hurt"); nagT = 40; }
            }
        }

        /// The first visit to a shop plays its scene; later visits a greeting.
        public static void Visit(string who)
        {
            string scene = who switch
            {
                "marge" => null, "dex" => "ch.gearworks", "finch" => "ch.museum", "juni" => "ch.forge",
                "mayor" => "ch.mayor", "pike" => "ch.bounty", "pebble" => null, _ => null,
            };
            if (scene != null && Once(scene)) return;
            Talk.Bark(who + ".greet");
        }

        public static void Sold(double total)
        {
            Once("ch.first_sell");
        }

        public static void Journal(string key)
        {
            int n = int.Parse(key.Substring(key.IndexOf('_') + 1));
            Ui.Discover("Nana's journal", $"Page {n} of 12", "Read it any time in the Field Book [SHOP].", "journal_page", new Color(1, .92f, .7f));
            Music.Sting("sting_discovery");
            Once("journal." + n);
        }

        public static void GateOpened(int g)
        {
            Once("ch.gate_open." + g);
            G.Bounties("gate", g.ToString(), 1);
        }

        public static void SetDone(string set) { }

        /// Pike's gold bounties: one per gate.
        public static void StoryBounties()
        {
            for (int g = 1; g <= 4; g++)
            {
                string id = "gate" + g;
                if (S.storyDone.Contains(id) || S.bounties.Any(b => b.story == id)) continue;
                if (S.maxDepth < Content.Gates[g - 1] - 40) continue;
                S.bounties.Add(new Bounty
                {
                    kind = "gate", target = g.ToString(), need = 1, story = id, who = "pike",
                    have = S.gatesOpen.Contains(g) ? 1 : 0,
                    title = $"Open the seal at {Content.Gates[g - 1]:0} m",
                    line = "Three shards, three sockets. Whatever's under there, I want to see it.",
                    pay = Mathf.Round(40 * Mathf.Pow(1.0105f, Content.Gates[g - 1]) * 12 / 50) * 50,
                    xp = 400 * g,
                });
                break;   // one at a time
            }
        }

        public static void BountyDone(string story) { }

        // ---------------------------------------------------------------- endings
        public static bool CanWake => S.journal.Count >= 12 && Stats.SetDone("heart");
        public static bool CanCrown => S.commissionsDone.Contains("seacrown");

        public static void Crown()
        {
            Ui.Discover("The Sea Crown", "Juni's masterpiece", "Carry it down to the Heartpearl.", "recipe_seacrown", new Color(1, .7f, .85f));
            Music.Sting("sting_set");
        }

        public static void End(string which)
        {
            if (!S.endings.Contains(which)) S.endings.Add(which);
            Music.Want = "credits_song";
            // the same ending again: straight to the credits (and no second fortune)
            if (S.Seen("ch.end_" + which)) { Ui.Credits(which); return; }
            Once("ch.end_" + which, () =>
            {
                switch (which)
                {
                    case "take": G.Earn(25_000_000, "chest"); break;
                    case "wake": break;
                    case "crown": break;
                }
                Ui.Credits(which);
            }, true);
        }

        /// Tide Pearls a New Tide would give right now.
        public static int PearlsNow => Mathf.FloorToInt(Mathf.Sqrt((float)(S.earned / 250_000))) + S.endings.Count * 3;

        public static void NewTide()
        {
            int pearls = PearlsNow;
            var old = S;
            var fresh = new State
            {
                seed = old.seed + 977,
                tide = old.tide + 1,
                pearls = old.pearls + pearls,
                endings = old.endings,
                seenOres = old.seenOres,
                seen = old.seen.Where(b => b.StartsWith("journal") || b.StartsWith("ch.arrival") || b.StartsWith("ch.end")).ToList(),
                charms = old.charms,   // charms you found stay found
                level = old.level,
                knacks = old.knacks,
                knackPoints = old.knackPoints,
            };
            fresh.seen.Remove("ch.arrival");
            Game.S = fresh;
            Saves.Write(fresh, null);
            G.Begin(false, true);
            Once("ch.new_tide");
        }
    }
}
