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
        public float Climb = 1.6f;       // m/s walking up a dug staircase, before jetpack and lift

        enum Mode { Dig, Town }
        Mode mode = Mode.Town;
        Vector3 digSpot;
        Node target;
        float targetT, stuckT, lastDepth, logT, digStart, dogT, dogDepth;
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
            csv.AppendLine("min,depth,maxDepth,money,earned,sold,bounty,museum,forge,chest,level,head,size,speed,pack,hull,coolant,jetpack,radar,trips,travelMin");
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
            if (S.maxDepth >= 985) { Note("REACHED THE HEARTPEARL"); Row(); Done(); return; }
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
            if (trips % 5 == 1 || made > 0) Note($"trip {trips}: +${made:0} (money {S.money:0}, depth {S.maxDepth:0}, head {S.head} {S.HeadSize(S.head)}/{S.HeadSpeed(S.head)}, pack {Stats.Pack})");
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

        /// The thing a sensible player would buy next, or null.
        string BestBuy(out float cost, out System.Action buy)
        {
            var c = new List<(string name, float cost, float value, System.Action buy)>();
            float depth = S.maxDepth;
            var head = Stats.Head;
            // a better head when it's affordable, and always when the rock below needs it
            var next = Content.Heads.FirstOrDefault(h => !S.heads.Contains(h.id));
            bool needHead = next != null && Content.Hardness(depth + 4) > head.tier;
            if (next != null) c.Add(("head " + next.id, G.HeadCost(next), needHead ? 50 : 3, () => G.BuyHead(next)));
            if (S.HeadSize(head.id) < 10) c.Add(($"{head.id} size {S.HeadSize(head.id) + 1}", G.LevelCost(head, true), 2.2f, () => G.LevelHead(head, true)));
            if (S.HeadSpeed(head.id) < 10) c.Add(($"{head.id} speed {S.HeadSpeed(head.id) + 1}", G.LevelCost(head, false), 2.4f, () => G.LevelHead(head, false)));
            foreach (var g in Content.Gear)
            {
                if (S.Gear(g.id) >= 10 || depth < g.minDepth) continue;
                float v = g.id switch
                {
                    "pack" => 2.6f, "hull" => depth > 150 ? 1.8f : 1, "coolant" => depth > 260 ? 2.5f : .2f,
                    "jetpack" => 1.6f, "radar" => 1.4f, "magnet" => 1.2f, "lantern" => .7f, "boots" => .5f, _ => 1
                };
                var gg = g;
                c.Add(($"{g.id} {S.Gear(g.id) + 1}", G.GearCost(g), v, () => G.BuyGear(gg)));
            }
            foreach (var ch in Content.Charms.Where(x => x.price > 0 && !S.charms.Contains(x.id)))
            {
                var cc = ch;
                c.Add(("charm " + ch.id, Stats.UpCost(ch.price), 1.3f, () => G.BuyCharm(cc)));
            }
            foreach (var p in Content.Projects.Where(x => G.ProjectOpen(x)))
            {
                var pp = p;
                c.Add(("project " + p.id, Stats.ProjectCost(p), p.id.StartsWith("lift") ? 2.2f : 1.5f, () => G.Build(pp)));
            }
            // consumables: keep a couple of recall shells and lamps
            void Keep(string id, int n, float v)
            {
                var it = Content.ItemOf(id);
                if (depth >= it.minDepth && S.Items(id) < n) c.Add(("item " + id, G.ItemCost(it), v, () => G.BuyItem(it)));
            }
            Keep("recall", depth > 120 ? 2 : 0, 3); Keep("medkit", 2, 1.5f); Keep("coolant", depth > 280 ? 4 : 0, 2);

            cost = 0; buy = null;
            if (c.Count == 0) return null;
            // when the next head is needed to keep going, save for it
            if (needHead)
            {
                float hc = G.HeadCost(next);
                if (S.money >= hc) { cost = hc; buy = () => G.BuyHead(next); return "head " + next.id; }
                // a lift to where we dig pays for itself in saved travel, so a person would still buy it
                c.RemoveAll(x => x.cost > hc * .02f && !(x.name.StartsWith("project lift") && x.cost < S.money * .5f));
            }
            var best = c.Where(x => x.cost <= S.money).OrderByDescending(x => x.value / Mathf.Sqrt(Mathf.Max(1, x.cost))).FirstOrDefault();
            if (best.name == null) return null;
            cost = best.cost; buy = best.buy;
            return best.name;
        }

        void Down()
        {
            // ride the lift to the deepest station above the dig spot, then drop
            float d = Mathf.Max(0, -digSpot.y);
            float from = 0;
            foreach (var (_, sd) in Lift.Stops()) if (sd <= d + 1) from = Mathf.Max(from, sd);
            double t = (from > 0 ? 12 + Mathf.Clamp(from / 55f, 2.5f, 9) : 6) + (d - from) / 9f;
            Elapse(t);
            var spot = digSpot == Vector3.zero ? new Vector3(UnityEngine.Random.Range(-10f, 10f), .5f, UnityEngine.Random.Range(-10f, 10f)) : digSpot;
            G.P.Place(spot + Vector3.up * .3f, UnityEngine.Random.Range(0, 360f));
            G.P.heat = 0;
            mode = Mode.Dig;
            digStart = Time.time;
            stuckT = 0; target = null; lastDepth = G.P.Depth; dogDepth = 0;
        }

        void Up(string why)
        {
            digSpot = G.P.transform.position;
            float d = G.P.Depth;
            double t;
            float from = 0;
            foreach (var (_, sd) in Lift.Stops()) if (sd <= d + 1) from = Mathf.Max(from, sd);
            float climb = Climb * (1 + Stats.Jump * .1f) + (Stats.Jetpack ? Stats.Fuel * .25f : 0);
            t = 6 + (d - from) / climb + (from > 0 ? 12 + Mathf.Clamp(from / 55f, 2.5f, 9) : 0);
            // a recall shell is worth it when the walk is long
            if (t > 50 && S.Items("recall") > 0) { S.Add(S.items, "recall", -1); t = 4; }
            Elapse(t);
            if (d > 5) Note($"up from {d:0} m ({why}) pack {S.pack.Count}/{Stats.Pack}, {t:0}s travel");
            G.P.Place(new Vector3(0, BB.Town.Deck + .1f, 26), 180);
            mode = Mode.Town;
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
                if (S.shards.Count(s => s.StartsWith("g" + n + "_")) >= 3) { Gates.Offer(n); if (S.gatesOpen.Contains(n)) Note($"set shards in gate {n}"); else Note("gate " + n + " did not open!"); break; }
                if (target != null && target.kind == Kind.Shard) break;
                // walk to the nearest missing shard (the radar and Pike's map would show a player the way)
                var shard = Finds.I.Specials.Where(x => x.kind == Kind.Shard && x.key.StartsWith("g" + n + "_") && !S.Taken(x.id))
                                            .OrderBy(x => math.distance(x.p, (float3)p.transform.position)).FirstOrDefault();
                if (shard == null) break;
                float dist = math.distance(shard.p, (float3)p.transform.position);
                Elapse(8 + dist / Climb);
                var at = (Vector3)shard.p + Vector3.up * 1.2f;
                Ground.I.Carve(at, 1.3f, 99, true);
                p.Place(at - Vector3.up * .6f, p.yaw);
                target = shard; targetT = Time.time;
                Note($"went {dist:0} m to find shard {shard.key}");
                break;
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
            if (target == null) target = Pick(p);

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
            if (Content.Hardness(depth + 1.5f) > Stats.Tier && target == null && Time.time - digStart > 3)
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
            float range = Mathf.Max(4, Stats.Radar * .6f);
            Node best = null; float bestScore = 0;
            foreach (var n in Finds.I.Around(pos, range, true, true, 24))
            {
                if (skip.Contains(n.id) || Gates.SealedAt(n.p) || math.abs(n.p.x) > Vox.Half - 1.2f || math.abs(n.p.z) > Vox.Half - 1.2f) continue;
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

        static void Look(Player p, Vector3 dir)
        {
            if (dir.sqrMagnitude < 1e-4f) return;
            dir.Normalize();
            float yaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
            float pitch = -Mathf.Asin(Mathf.Clamp(dir.y, -1, 1)) * Mathf.Rad2Deg;
            p.yaw = Mathf.LerpAngle(p.yaw, yaw, .35f);
            p.pitch = Mathf.Clamp(Mathf.Lerp(p.pitch, pitch, .35f), -85, 88);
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
                S.level, h, S.HeadSize(h), S.HeadSpeed(h), Stats.Pack, S.Gear("hull"), S.Gear("coolant"), S.Gear("jetpack"), S.Gear("radar"), trips, (travel / 60).ToString("0.0")));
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
