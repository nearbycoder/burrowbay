using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// The play-test bot. It plays the real game: it aims the dig-gun, digs toward ore it can hear on the radar,
    /// sets sigil shards, sells, takes bounties, donates relics, runs the forge and spends money like a sensible
    /// player would. Walking back up and down the hole is skipped, but the time it would take is added to the clock
    /// so the pacing numbers stay honest. Writes a CSV timeline and an event log to build/playtest.
    public class Bot : MonoBehaviour
    {
        public static Bot I;
        public static bool On => I != null;

        public float Speed = 6;          // time scale
        public double StopAt = 6 * 3600;  // play-seconds
        public string Name = "run";
        /// The player who only wants the ending: straight down, the next head first, almost nothing else. Shows how early the game can be won.
        public static bool Rush;
        public const float TownTime = 18;   // seconds from stepping out of the lot to stepping back in: sell, shop, walk

        enum Mode { Dig, Town }
        Mode mode = Mode.Town;
        Vector3 digSpot;
        Node target;
        bool hadTarget;
        float thinkT, targetT, stuckT, lastDepth, logT, digStart, dogT, dogDepth;
        int lastHave;
        readonly HashSet<long> skip = new HashSet<long>();
        readonly Dictionary<Bounty, int> age = new Dictionary<Bounty, int>();
        readonly StringBuilder csv = new StringBuilder(), events = new StringBuilder();
        string dir;
        double travel;
        int trips;
        float firstStratumT;
        readonly HashSet<string> marks = new HashSet<string>();
        static State S => Game.S;
        static Game G => Game.I;

        /// Starts a fresh game and hands it to the bot.
        public static Bot Run(float speed = 6, float hours = 6, string name = "run", uint seed = 0)
        {
            if (I) Destroy(I);
            var b = Game.I.gameObject.AddComponent<Bot>();
            b.Speed = speed; b.StopAt = hours * 3600; b.Name = name;
            Saves.Off = true;   // the robot never touches your save
            Ui.Play(true);
            if (seed != 0) { Game.S.seed = seed; }
            return b;
        }

        void Awake()
        {
            I = this;
            dir = Path.GetFullPath(Path.Combine(Application.dataPath, "../../build/playtest"));
            Directory.CreateDirectory(dir);
            csv.AppendLine("min,depth,maxDepth,money,earned,sold,bounty,museum,forge,chest,level,head,size,motor,pack,hull,coolant,jetpack,radar,trips,travelMin");
        }

        void OnDestroy()
        {
            if (I == this) I = null;
            In.Bot = false;
            Time.timeScale = 1;
            Flush();
        }

        void Note(string s)
        {
            string line = $"[{S.clock / 60:0.0} min] {s}";
            events.AppendLine(line);
            Debug.Log("BOT " + line);
        }

        void Mark(string key, string s) { if (marks.Add(key)) Note(s); }

        void Update()
        {
            if (!G || !G.Playing || S == null) return;
            Time.timeScale = Speed;
            Time.maximumDeltaTime = .05f * Speed;
            In.Bot = true;
            In.bFire = In.bAlt = In.bJump = In.bSprint = In.bInteract = In.bCrouch = false;
            In.bMove = Vector2.zero; In.bLook = Vector2.zero;
            // nobody waits for dialogue
            if (Talk.Current != null) Talk.Stop();
            if (Ui.Open) Ui.Close();

            Milestones();
            logT -= Time.deltaTime;
            if (logT <= 0) { logT = 30; Row(); }
            if (S.clock >= StopAt) { Note("time's up"); Done(); return; }
            if (S.maxDepth >= 977 && Pins.Out) { Note("REACHED THE HEARTPEARL"); Row(); Done(); return; }
            if (S.endings.Count > 0) { Note("ENDING: " + string.Join(",", S.endings)); Done(); return; }

            if (mode == Mode.Town) Town();
            else Dig();
        }

        // ---------------------------------------------------------------- town: sell, buy, go back down
        void Town()
        {
            trips++;
            double before = S.earned;
            // bounties first: ore bounties take ore from the pack
            for (int pass = 0; pass < 3; pass++)
                foreach (var b in S.bounties.ToList()) if (G.CanTurnIn(b)) G.TurnIn(b);
            foreach (var r in G.Satchel.ToList()) G.Donate(r);
            Forge();
            G.SellPack();
            G.SellIngots();
            for (int pass = 0; pass < 2; pass++)
                foreach (var b in S.bounties.ToList()) if (G.CanTurnIn(b)) G.TurnIn(b);
            G.FillBounties();
            // a bounty that's sat there for ages gets swapped, like a player would
            foreach (var b in S.bounties.ToList())
            {
                if (!string.IsNullOrEmpty(b.story)) continue;
                age.TryGetValue(b, out int a);
                age[b] = ++a;
                if (a > 10 && G.RerollCost(b) < S.money * .03f) { G.Reroll(b); age.Remove(b); Note("rerolled " + b.title); }
            }
            Shop();
            double made = S.earned - before;
            if (trips % 5 == 1 || made > 0) Note($"trip {trips}: +${made:0} (money {S.money:0}, depth {S.maxDepth:0}, head {S.head} {S.HeadSize(S.head)}, motor {S.Gear("motor")}, pack {Stats.Pack})");
            Down();
        }

        /// Juni: keep what open orders need, smelt the best stack of metal, take on any order we can.
        void Forge()
        {
            var want = new Dictionary<string, int>();
            foreach (var r in Content.Recipes)
                if (!S.commissionsDone.Contains(r.id) && !r.story && S.maxDepth >= r.minDepth * .8f)
                    foreach (var (id, n) in r.needs) want[id] = Mathf.Max(want.TryGetValue(id, out var k) ? k : 0, n);
            void Move(string key, int n)
            {
                for (int i = 0; i < n && S.pack.Remove(key); i++) S.stock.Add(key);
            }
            foreach (var kv in want)
            {
                if (kv.Key.StartsWith("ore_")) Move(kv.Key, kv.Value - G.StockOf(kv.Key));
                else
                {
                    // an ingot we need: keep enough of its ore back to smelt
                    string ore = "ore_" + kv.Key.Substring(6);
                    int short_ = kv.Value - G.StockOf(kv.Key) - G.StockOf(ore) - S.forge.Where(j => j.kind == "smelt" && "ingot_" + j.id == kv.Key).Sum(j => j.n);
                    if (short_ > 0) Move(ore, short_);
                }
            }
            foreach (var r in Content.Recipes) if (!r.story && G.CanCommission(r)) G.Commission(r);
            // smelt: the stocked ore for orders first, then the most valuable stack in the pack
            for (int guard = 0; guard < 6 && G.ForgeFree; guard++)
            {
                var stocked = S.stock.Where(k => k.StartsWith("ore_") && Content.OreOf(k.Substring(4)).metal && want.ContainsKey("ingot_" + k.Substring(4)))
                                     .GroupBy(k => k).OrderByDescending(g => g.Count()).FirstOrDefault();
                if (stocked != null) { G.Smelt(stocked.Key.Substring(4), stocked.Count()); continue; }
                var best = S.pack.Where(k => k.StartsWith("ore_") && Content.OreOf(k.Substring(4)).metal)
                                 .GroupBy(k => k).OrderByDescending(g => g.Count() * Content.Worth(g.Key)).FirstOrDefault();
                if (best == null || best.Count() < 4) break;
                Move(best.Key, best.Count());
                G.Smelt(best.Key.Substring(4), best.Count());
            }
        }

        void Shop()
        {
            for (int guard = 0; guard < 200; guard++)
            {
                var pick = BestBuy(out float cost, out System.Action buy);
                if (pick == null || cost > S.money) break;
                buy();
                Note($"bought {pick} for ${cost:0}");
            }
            // knacks
            for (int guard = 0; guard < 20 && S.knackPoints > 0; guard++)
            {
                var k = Content.Knacks.Where(x => !S.knacks.Contains(x.id) && G.KnackOpen(x) && x.cost <= S.knackPoints)
                                      .OrderBy(x => KnackRank(x)).FirstOrDefault();
                if (k == null || !G.Learn(k)) break;
                Note($"learned {k.name}");
            }
        }

        static int KnackRank(KnackDef k) => (k.tree == "dig" ? 0 : k.tree == "trade" ? 1 : 2) * 10 + k.row;

        /// The thing a sensible player would buy next, or null: the same upgrades and the same order the goal on the HUD
        /// suggests, plus a few supplies.
        string BestBuy(out float cost, out System.Action buy)
        {
            var all = Goal.All();
            float depth = S.maxDepth;
            void Keep(string id, int n, float v)
            {
                var it = Content.ItemOf(id);
                if (depth >= it.minDepth && S.Items(id) < n) all.Add(new Goal { id = "item_" + id, name = id, cost = G.ItemCost(it), worth = v, buy = () => G.BuyItem(it) });
            }
            Keep("recall", depth > 120 ? 2 : 0, 3); Keep("medkit", 2, 1.5f); Keep("coolant", depth > 280 ? 4 : 0, 2);
            // when the rock below needs the next head, save for it and buy only what's small change next to it, or what the
            // goal says gets us there sooner
            var need = Goal.Stopped || Rush ? all.FirstOrDefault(g => g.id == "head_" + Goal.NextHead?.id) : null;
            if (need != null && !need.Ready) all.RemoveAll(g => g.cost > need.cost * .1f && g.worth < 50);
            var best = Goal.Best(all.Where(g => g.Ready));
            // don't nibble at cheap things while the best one is nearly in reach
            var dream = Goal.Best(all);
            if (best != null && dream != null && !dream.Ready && dream.cost < S.money * 1.5f && best.cost > dream.cost * .2f) best = null;
            cost = best?.cost ?? 0;
            buy = best == null ? null : () => best.buy();
            return best?.name;
        }

        /// Seconds to climb `rise` metres the way a player does: fly on a full tank, haul up the wall while it refills, fly again.
        public static float ClimbTime(float rise)
        {
            float t = 0, fuel = Stats.Jetpack ? Stats.Fuel : 0;
            const float dt = .25f;
            bool burn = fuel > 0, fast = Stats.Perk("jetpack", 10);
            for (; rise > 0 && t < 900; t += dt)
            {
                if (burn)
                {
                    rise -= Stats.FlySpeed * (fast ? 2 : 1) * dt;
                    burn = (fuel -= dt * (fast ? 1.4f : 1)) > 0;
                }
                else
                {
                    rise -= Stats.Climb * .8f * dt;   // ridges and bulges cost about a fifth of the climbing speed
                    fuel += dt * Stats.Fuel * .08f;
                    burn = Stats.Jetpack && fuel > Stats.Fuel * .35f;
                }
            }
            return t;
        }
        /// Seconds to get down `fall` metres of open shaft: sliding and short drops at first, near free fall once landings are safe.
        public static float DropTime(float fall) => fall / (Stats.Perk("jetpack", 5) || Stats.Perk("boots", 5) ? 26 : Stats.Jetpack ? 15 : 10);
        /// The deepest lift station above a depth (0 = none), and the seconds it takes to ride there.
        static float Station(float depth, out float ride)
        {
            float from = 0;
            foreach (var (_, sd) in Lift.Stops()) if (sd <= depth + 1) from = Mathf.Max(from, sd);
            ride = from > 0 ? 8 + Mathf.Clamp(from / 55f, 2.5f, 9) : 0;
            return from;
        }

        void Down()
        {
            // ride the lift to the deepest station above the dig spot, then drop
            float d = Mathf.Max(0, -digSpot.y);
            float from = Station(d, out float ride);
            Elapse(ride + DropTime(d - from));
            var spot = digSpot == Vector3.zero ? new Vector3(UnityEngine.Random.Range(-10f, 10f), .5f, UnityEngine.Random.Range(-10f, 10f)) : digSpot;
            G.P.Place(spot + Vector3.up * .3f, UnityEngine.Random.Range(0, 360f));
            G.P.heat = 0;
            mode = Mode.Dig;
            digStart = Time.time;
            digClock = S.clock;
            stuckT = 0; target = null; lastDepth = G.P.Depth; dogDepth = 0;
        }
        double digClock;

        void Up(string why)
        {
            digSpot = G.P.transform.position;
            float d = G.P.Depth, dug = (float)(S.clock - digClock);
            float from = Station(d, out float ride);
            float t = ride + ClimbTime(d - from);
            // a recall shell is worth it when the way up is long
            if (t > 35 && S.Items("recall") > 0) { S.Add(S.items, "recall", -1); t = 4; }
            Elapse(t);
            Note($"up from {d:0} m ({why}) pack {S.pack.Count}/{Stats.Pack} after {dug:0}s digging, {t:0}s up");
            G.P.Place(new Vector3(0, BB.Town.Deck + .1f, 26), 180);
            mode = Mode.Town;
            Elapse(TownTime);
        }

        void Elapse(double secs)
        {
            travel += secs;
            G.Elapse(secs);
        }

        // ---------------------------------------------------------------- the dig
        void Dig()
        {
            var p = G.P;
            float depth = p.Depth;
            float hpMax = Stats.Hp(depth);
            if (G.PackFree <= 0) { Up("pack full"); return; }
            if (p.hp < hpMax * .35f) { if (S.Items("medkit") > 0) { Gadgets.UseNow("medkit"); } else { Up("hurt"); return; } }
            if (p.heat > Stats.HeatMax * .8f) { if (S.Items("coolant") > 0 && G.CoolT <= 0) Gadgets.UseNow("coolant"); else { Up("hot"); return; } }

            // watchdog: nothing collected and no deeper for a minute means we're wedged somewhere
            int have = S.pack.Count + S.relics.Count + S.shards.Count;
            // its own depth mark: lastDepth isn't updated on the gate-walk path, which once kept this reset for 38 minutes
            if (have != lastHave || depth > dogDepth + .5f) { lastHave = have; dogDepth = Mathf.Max(dogDepth, depth); dogT = 0; }
            else if ((dogT += Time.deltaTime) > 60)
            {
                dogT = 0;
                Note($"wedged at {depth:0} m, trying somewhere else");
                Up("wedged");
                var spot = new Vector3(UnityEngine.Random.Range(-10f, 10f), -Mathf.Max(1, depth - 3), UnityEngine.Random.Range(-10f, 10f));
                Ground.I.Carve(spot + Vector3.up, 1.6f, 99, true);
                digSpot = spot;
                return;
            }

            // a sealed gate: set shards, or go find them
            for (int n = 1; n <= 4; n++)
            {
                float gd = Content.Gates[n - 1];
                if (S.gatesOpen.Contains(n) || depth < gd - 3) continue;
                if (Gates.Found(n) >= 3) { Gates.Offer(n); if (S.gatesOpen.Contains(n)) Note($"set shards in gate {n}"); else Note("gate " + n + " did not open!"); break; }
                if (target != null && target.kind == Kind.Shard) break;
                // walk to the nearest missing shard (the radar shows a player the way)
                var shard = Finds.I.Specials.Where(x => x.kind == Kind.Shard && x.key.StartsWith("g" + n + "_") && !S.Taken(x.id))
                                            .OrderBy(x => math.distance(x.p, (float3)p.transform.position)).FirstOrDefault();
                if (shard == null) break;
                float dist = math.distance(shard.p, (float3)p.transform.position);
                Elapse(8 + dist / 2.2f);   // a tunnel of their own, dug on the way
                var at = (Vector3)shard.p + Vector3.up * 1.2f;
                Ground.I.Carve(at, 1.3f, 99, true);
                p.Place(at - Vector3.up * .6f, p.yaw);
                target = shard; targetT = Time.time;
                Note($"went {dist:0} m to find shard {shard.key}");
                break;
            }

            // the anchor pins in the Heartstone: tunnel to the nearest, dig down alongside it, on to the next
            if (depth > Content.Gates[^1] + 3 && S.heads.Contains("quake") && !Pins.Out)
            {
                var pin = Finds.I.Specials.Where(x => x.kind == Kind.Pin && !S.Taken(x.id)).OrderBy(x => math.distance(x.p, (float3)p.transform.position)).FirstOrDefault();
                if (pin != null)
                {
                    float dist = math.distance(pin.p, (float3)p.transform.position);
                    Elapse(6 + dist / 2.2f + 12);
                    Note($"went {dist:0} m and dug out {pin.key}");
                    p.Place((Vector3)pin.p + new Vector3(0, 2, 1.5f), 180);
                    for (float y = 4; y > -5; y -= 1.4f) G.Dug(Ground.I.Carve(pin.p + new float3(0, y, 0), 2.4f, Stats.Tier), (Vector3)pin.p + Vector3.up * y, 2.4f);
                    target = null;
                    return;
                }
            }

            // standing on an open gate: the way down is the iris in the middle
            foreach (var gd in Content.Gates)
            {
                var flat = new Vector2(p.transform.position.x, p.transform.position.z);
                if (depth > gd - 2.5f && depth < gd + 1.2f && flat.magnitude > 2.2f && Content.Hardness(gd + 2) <= Stats.Tier)
                {
                    Look(p, new Vector3(-flat.x, -.4f, -flat.y));
                    In.bMove = new Vector2(0, 1);
                    In.bFire = true;
                    stuckT = 0; target = null;
                    return;
                }
            }

            // what's worth digging toward
            if (target != null && (S.Taken(target.id) || Time.time - targetT > 25)) { if (!S.Taken(target.id)) skip.Add(target.id); target = null; }
            if (target == null)
            {
                // a moment to look round and decide, as a person needs
                if (hadTarget) { hadTarget = false; thinkT = UnityEngine.Random.Range(.4f, 1f); }
                if ((thinkT -= Time.deltaTime) > 0) return;
                target = Pick(p);
                hadTarget = target != null;
            }

            var cam = p.cam.transform.position;
            Vector3 aim;
            if (target != null)
            {
                aim = (Vector3)target.p - cam;
                var flat = new Vector3(aim.x, 0, aim.z);
                if (flat.magnitude > 1.1f) In.bMove = new Vector2(0, 1);
                if (target.p.y > p.transform.position.y + 1.2f && p.grounded) In.bJump = true;
            }
            else
            {
                // straight down, with a slow turn so the shaft comes out round and wide
                float a = Time.time * .7f;
                aim = new Vector3(Mathf.Sin(a) * .35f, -1, Mathf.Cos(a) * .35f);
            }
            Look(p, aim);
            In.bFire = true;

            // stuck: nothing's changed for a while
            if (depth > lastDepth + .3f || p.DigHit) { if (depth > lastDepth + .3f) lastDepth = depth; }
            stuckT = p.DigHit ? 0 : stuckT + Time.deltaTime;
            if (stuckT > 6)
            {
                stuckT = 0;
                if (target != null) { skip.Add(target.id); target = null; }
                else { In.bJump = true; In.bMove = new Vector2(UnityEngine.Random.Range(-1f, 1f), 1); p.yaw += 90; }
            }
            // rock too hard for this head: go shopping
            if (Content.Hardness(depth + 4) > Stats.Tier && target == null && Time.time - digStart > 3)   // 4: standing on a seal counts
            {
                Up("too hard for " + S.head);
                // come back to the deepest rock this head can still cut, and mine there while saving up
                float ok = depth;
                while (ok > 0 && Content.Hardness(ok) > Stats.Tier) ok -= 5;
                // anywhere in the last 150 m this head can cut, so one thin band isn't mined bare
                ok = Mathf.Max(5, UnityEngine.Random.Range(ok - 150, ok - 15));
                var spot = new Vector3(UnityEngine.Random.Range(-11f, 11f), -ok, UnityEngine.Random.Range(-11f, 11f));
                Ground.I.Carve(spot + Vector3.up * 1f, 1.6f, 99, true);
                digSpot = spot;
                return;
            }
            // the edge of the lot: come back toward the middle
            var pos = p.transform.position;
            if (target == null && (Mathf.Abs(pos.x) > Vox.Half - 3f || Mathf.Abs(pos.z) > Vox.Half - 3f))
            {
                Look(p, new Vector3(-pos.x, -.6f, -pos.z));
                In.bMove = new Vector2(0, 1);
            }
        }

        Node Pick(Player p)
        {
            var pos = (float3)p.transform.position + new float3(0, .8f, 0);
            float range = Rush ? 4 : Mathf.Max(4, Stats.Radar * .6f);
            Node best = null; float bestScore = 0;
            foreach (var n in Finds.I.Around(pos, range, true, 24))
            {
                if (skip.Contains(n.id) || Gates.SealedAt(n.p) || Content.Hardness(-n.p.y) > Stats.Tier || math.abs(n.p.x) > Vox.Half - 1.2f || math.abs(n.p.z) > Vox.Half - 1.2f) continue;
                float dist = math.distance(n.p, pos);
                float up = n.p.y - pos.y;
                if (up > 2.5f) continue;   // the bot doesn't dig up
                float worth = n.kind == Kind.Ore ? Stats.Sell("ore_" + n.key) : n.kind == Kind.Shard ? 5000 : n.kind == Kind.Journal ? 800 : 400;
                float score = worth / (1 + dist * dist);
                if (score > bestScore) { bestScore = score; best = n; }
            }
            if (best != null) targetT = Time.time;
            return best;
        }

        /// Turns no faster than a person does when they're working, easing in at the end.
        static void Look(Player p, Vector3 dir)
        {
            if (dir.sqrMagnitude < 1e-4f) return;
            dir.Normalize();
            float yaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
            float pitch = -Mathf.Asin(Mathf.Clamp(dir.y, -1, 1)) * Mathf.Rad2Deg;
            float Turn(float from, float to) { float d = Mathf.DeltaAngle(from, to); return from + Mathf.Clamp(d * 5, -190, 190) * Time.deltaTime; }
            p.yaw = Turn(p.yaw, yaw);
            p.pitch = Mathf.Clamp(Turn(p.pitch, pitch), -85, 88);
        }

        // ---------------------------------------------------------------- notes
        void Milestones()
        {
            foreach (var st in Content.Strata) if (S.maxDepth >= st.top + 1) Mark("st" + st.n, $"reached {st.name} ({st.top:0} m)");
            foreach (var h in S.heads) Mark("h" + h, "head " + h);
            foreach (var g in S.gatesOpen) Mark("g" + g, "gate " + g + " open");
            foreach (var r in S.projects) Mark("p" + r, "project " + r);
            for (int l = 5; l <= S.level; l += 5) Mark("lv" + l, "level " + l);
            foreach (var m in new double[] { 1e3, 1e4, 1e5, 1e6, 1e7 }) if (S.earned >= m) Mark("e" + m, $"earned ${m:0}");
        }

        void Row()
        {
            var h = S.head;
            csv.AppendLine(string.Join(",", (S.clock / 60).ToString("0.0"), G.P.Depth.ToString("0"), S.maxDepth.ToString("0"), S.money.ToString("0"), S.earned.ToString("0"),
                S.soldTotal.ToString("0"), S.bountyTotal.ToString("0"), S.museumTotal.ToString("0"), S.forgeTotal.ToString("0"), S.chestTotal.ToString("0"),
                S.level, h, S.HeadSize(h), S.Gear("motor"), Stats.Pack, S.Gear("hull"), S.Gear("coolant"), S.Gear("jetpack"), S.Gear("radar"), trips, (travel / 60).ToString("0.0")));
            Flush();
        }

        // a build run has nothing left to do once the bot stops: quit rather than sit there using the machine
        void Done()
        {
            Flush();
            Destroy(this);
            if (!Application.isEditor) Application.Quit();
        }

        void Flush()
        {
            if (dir == null) return;
            File.WriteAllText(Path.Combine(dir, Name + ".csv"), csv.ToString());
            File.WriteAllText(Path.Combine(dir, Name + ".log"), events.ToString());
        }
    }
}
