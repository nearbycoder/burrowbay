using System;
using System.Collections.Generic;
using System.Linq;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// The four ways to make money (Marge, Pike, Finch, Juni), the bonus money (chests, gull banks), XP and everything you can buy.
    public partial class Game
    {
        public static event Action Changed;           // money, pack or upgrades changed: menus redraw
        public static event Action MoneyTicked;       // only the balance moved (museum income): menus update numbers, no redraw
        public static void Poke() { Stats.Dirty(); Changed?.Invoke(); }

        // ---------------------------------------------------------------- digging results
        float tooHardT, sealT, edgeT;
        public void Dug(Ground.Dug res, Vector3 c, float r, Vector3 sweep = default, float rip = 0)
        {
            var st = Content.At(Mathf.Max(0, -c.y));
            if (res.TooHard && res.Removed < 3 && Time.time > tooHardT)
            {
                tooHardT = Time.time + 4;
                var need = Content.Heads.FirstOrDefault(h => h.tier >= res.Hard + (res.Hard > Stats.Tier ? 0 : 1)) ?? Content.Heads[^1];
                need = Content.Heads.FirstOrDefault(h => h.tier >= Content.Hardness(-c.y)) ?? need;
                Ui.Toast($"Too hard! You need the {need.name}.", "head_" + need.id, "bad");
                Sfx.Play("toohard", c, .8f);
                Talk.Bark("dex.toohard");
            }
            if (res.Sealed && Time.time > sealT)
            {
                sealT = Time.time + 6;
                int gate = Mathf.Max(1, Gates.Next), have = Gates.Found(gate);
                Ui.Toast(have < 3 ? $"Sealed shut. {have} of its 3 shards found: your radar shows the rest." : "Sealed shut. Set your three shards in its sockets.", "sigil_" + gate);
                Sfx.Play("gate_rumble", c, .7f);
            }
            if (res.Edge && res.Removed == 0 && Time.time > edgeT)
            {
                edgeT = Time.time + 8;
                Ui.Toast("That's the edge of Lot 9. Dig down, not out.", "lot9");
            }
            if (res.Removed > 0)
            {
                Vfx.Debris(c, Color.Lerp(st.a, st.b, UnityEngine.Random.value), Mathf.Clamp(res.Removed / 6, 3, 18), r);
                Sfx.Play("dig_" + st.dig, c, .55f, UnityEngine.Random.Range(.9f, 1.1f), .06f);
                if (Content.Heads.FirstOrDefault(h => h.id == S.head)?.dig == "quake") Sfx.Play("quake_hit", c, .3f, UnityEngine.Random.Range(.95f, 1.05f), .35f);
                S.Bump("dug", res.Removed);
                AddXp(res.Removed * .012f * st.n);
                P.ShakeAmt = Mathf.Max(P.ShakeAmt, .12f);
                In.Rumble(.15f, .25f, .06f);
            }
            foreach (var n in F.Hit(c, r * 1.05f, sweep, rip + Stats.Rip).ToArray()) Collect(n);
        }

        // ---------------------------------------------------------------- picking things up
        public int PackFree => Stats.Pack - S.pack.Count;
        float fullT;
        public bool Pocket(string key, Vector3 from)
        {
            if (PackFree <= 0) Courier();
            if (PackFree <= 0 && !Swap(key, from)) { Full(); return false; }
            S.pack.Add(key);
            Ui.Picked(key);
            Vfx.Fly(from, key);
            if (PackFree <= 0 && CourierIn != 0) Full();   // say so the moment it fills, not when the next find bounces off
            Changed?.Invoke();
            return true;
        }
        void Full()
        {
            if (Time.time < fullT) return;
            fullT = Time.time + 12;
            Ui.Toast(S.soldTotal > 500 ? "Pack full. Time to head up and sell." : "Pack full! Sell to Marge at Shell & Sell, left at the top of the boardwalk stairs.", "gear_pack", "bad");
            Sfx.Play("bag_full", null, .8f);
            Talk.Bark("dex.bagfull");
        }

        /// Picky Pocket: the cheapest thing in a full pack makes way for something better.
        bool Swap(string key, Vector3 from)
        {
            if (!Stats.Perk("pack", 5)) return false;
            float worth = Stats.Sell(key), least = worth;
            string worst = null;
            foreach (var g in S.pack.Where(k => k.StartsWith("ore_")).Distinct())
                if (JobFor(g) == null && Stats.Sell(g) is var v && v < least) { least = v; worst = g; }
            if (worst == null) return false;
            S.pack.Remove(worst);
            Vfx.Toss(worst, P.head.position - P.head.up * .3f);
            return true;
        }

        /// Gull Courier: a full pack flies to Marge while you keep digging.
        double courierAt;
        public float CourierIn => Stats.Perk("pack", 10) ? Mathf.Max(0, (float)(courierAt - S.clock)) : -1;
        void Courier()
        {
            if (!Stats.Perk("pack", 10) || S.clock < courierAt) return;
            double got = SellAway(CourierShare);
            if (got <= 0) return;
            courierAt = S.clock + 120;
            Sfx.Play("gull", P.transform.position + Vector3.up * 3, .9f);
            Ui.Toast($"A gull flew your pack to Marge: +${Ui.Money(got)}", "gear_pack");
        }

        // semitone steps of a major scale, as pitch multipliers
        static readonly float[] Run = { 1f, 1.1225f, 1.2599f, 1.3348f, 1.4983f, 1.6818f };
        int run; float runT = -9;

        public void Collect(Node n)
        {
            var at = (Vector3)n.p;
            switch (n.kind)
            {
                case Kind.Ore:
                {
                    var o = Content.Ores[n.ore];
                    int count = 1;
                    if (UnityEngine.Random.value < Stats.Double) count++;
                    if (ClamT > 0) count *= 2;
                    for (int i = 0; i < count; i++)
                        if (!Pocket("ore_" + o.id, at)) Vfx.Loose("ore_" + o.id, at + UnityEngine.Random.insideUnitSphere * .3f);
                    // ore picked up in quick succession climbs a major scale, so working a vein sounds like a payout
                    run = Time.time - runT < 1.6f ? Mathf.Min(run + 1, Run.Length - 1) : 0;
                    runT = Time.time;
                    Sfx.Chime(o.gem ? "ore_collect_gem" : "ore_collect_common", at, .75f, (1 + Mathf.Min(.25f, o.value / 3000)) * Run[run], o.gem);
                    AddXp(1 + Mathf.Sqrt(o.value) * .6f * count);
                    var job = JobFor("ore_" + o.id);
                    if (job != null && Has(job) >= job.need && Has(job) - count < job.need) { Ui.Toast($"Bounty ready: {job.title}. See Captain Pike.", "bounty"); Sfx.Play("phone_ring", null, .7f); }
                    if (!S.seenOres.Contains(o.id))
                    {
                        S.seenOres.Add(o.id);
                        string price = Ui.Money(Stats.Sell("ore_" + o.id));
                        if (S.tutorial) Ui.Toast($"{o.name} · ${price} each at Marge's Shell & Sell", "ore_" + o.id);
                        else Ui.Discover("New ore", o.name, $"Worth ${price} each at Marge's.", "ore_" + o.id, o.tint);
                    }
                    if (o.id == "prismite") { Talk.Bark("any.prismite"); Music.Sting("sting_discovery"); }
                    break;
                }
                case Kind.Relic:
                {
                    var rd = Content.RelicOf(n.key);
                    if (rd == null) break;
                    if (!S.relics.Contains(rd.id)) S.relics.Add(rd.id);
                    var set = Content.SetOf(rd.set);
                    Ui.Discover("Relic found  ·  " + set.name, rd.name, rd.blurb + "\nTake it to Finch at the museum.", "relic_" + rd.id, set.color);
                    Sfx.Play("relic_found", at, .9f);
                    Music.Sting("sting_discovery");
                    Talk.Bark("any.relic", true);
                    AddXp(40 + set.tier * 25);
                    Bounties("relic", rd.set, 1);
                    break;
                }
                case Kind.Journal:
                {
                    if (!S.journal.Contains(n.key)) S.journal.Add(n.key);
                    Sfx.Play("journal_found", at, .9f);
                    AddXp(60);
                    Story.Journal(n.key);
                    break;
                }
                case Kind.Shard:
                {
                    if (!S.shards.Contains(n.key)) S.shards.Add(n.key);
                    int gate = n.key[1] - '0';
                    int have = Gates.Found(gate);
                    string seal = $"the seal at {Content.Gates[gate - 1]:0} m";
                    Ui.Discover("Sigil shard", $"Shard {have} of 3", have >= 3 ? $"That's all of them. Set them in {seal}!" : Gates.Stood(gate) ? "Your radar shows the rest." : $"Three of them open {seal}. Your radar hears the others when you dig near them.", "sigil_" + gate, new Color(.6f, .95f, 1));
                    Sfx.Play("sigil_place", at, 1);
                    Music.Sting("sting_gate");
                    AddXp(120 * gate);
                    break;
                }
                case Kind.Chest: OpenChest(n); break;
                case Kind.Bank:
                {
                    float depth = Mathf.Max(0, -at.y);
                    float cash = Mathf.Round(ChestWorth(depth) * .45f);
                    Earn(cash, "chest");
                    S.banksSmashed++;
                    Sfx.Play("gull_bank_smash", at, 1);
                    Sfx.Play("coins_big", at, .8f);
                    Vfx.Coins(at, 18);
                    Ui.Pop(at, "+$" + Ui.Money(cash), new Color(1, .85f, .3f));
                    Bounties("banks", null, 1);
                    break;
                }
            }
            Changed?.Invoke();
        }

        /// What a plain crate holds: more than half the pack you'd be carrying at this depth, so chests, gull banks and
        /// bounties are worth a detour the whole way down.
        static float ChestWorth(float depth) => 40 + depth * 3 + .6f * Finds.Typical(depth) * (10 + depth * .2f);

        void OpenChest(Node n)
        {
            var at = (Vector3)n.p;
            float depth = Mathf.Max(0, -at.y);
            string type = n.key.Split('_')[1];   // chest_crate3_1 → crate3
            type = new string(type.TakeWhile(char.IsLetter).ToArray());
            float mul = type switch { "crate" => 1, "strongbox" => 1.2f, "pirate" => 1.4f, "vault" => 1.7f, _ => 1 };
            float cash = Mathf.Round(ChestWorth(depth) * mul / 5) * 5;
            Earn(cash, "chest");
            S.chestsOpened++;
            Sfx.Play(type == "crate" ? "chest_open_wood" : type == "vault" ? "chest_open_ancient" : "chest_open_metal", at, 1);
            Vfx.Coins(at, 12 + (int)(mul * 4));
            Ui.Pop(at, "+$" + Ui.Money(cash), new Color(1, .85f, .3f));
            Talk.Bark("any.chest", true);
            Bounties("chests", null, 1);
            var got = new List<string> { "$" + Ui.Money(cash) };
            // an item or two
            var pool = Content.Items.Where(i => i.minDepth <= depth + 20).ToArray();
            int items = type == "crate" ? 1 : 2;
            for (int i = 0; i < items; i++)
            {
                var it = pool[UnityEngine.Random.Range(0, pool.Length)];
                int k = it.price < 30 ? 3 : 1;
                S.Add(S.items, it.id, k);
                got.Add($"{k}× {it.name}");
            }
            // some chests hold a charm you can't buy
            var charm = Finds.ChestCharm(n.key);
            if (charm != null && !S.charms.Contains(charm))
            {
                S.charms.Add(charm);
                var cd = Content.CharmOf(charm);
                Ui.Discover("Charm found", cd.name, cd.blurb + "\nWear it from the Field Book [SHOP].", "charm_" + charm, new Color(1, .8f, .4f));
                Music.Sting("sting_discovery");
                got.Add(cd.name);
            }
            Ui.Toast("Chest: " + string.Join(", ", got), "chest_" + type);
            AddXp(30 * mul);
        }

        // ---------------------------------------------------------------- money in
        public void Earn(double amount, string how)
        {
            if (amount <= 0) return;
            S.money += amount;
            S.earned += amount;
            switch (how)
            {
                case "sell": S.soldTotal += amount; break;
                case "bounty": S.bountyTotal += amount; break;
                case "museum": S.museumTotal += amount; break;
                case "forge": S.forgeTotal += amount; break;
                case "chest": S.chestTotal += amount; break;
            }
            // museum income lands every few frames late in a run; redrawing an open menu that often made it flicker
            if (how == "museum") MoneyTicked?.Invoke();
            else Changed?.Invoke();
        }

        public bool Spend(double amount)
        {
            if (S.money < amount - .001)
            {
                Sfx.Play("ui_deny", null, .7f);
                Talk.Bark("dex.broke");
                return false;
            }
            S.money -= amount;
            Changed?.Invoke();
            return true;
        }

        // ---------------------------------------------------------------- 1. Marge: sell (with Hot Picks)
        /// What the pack sells for. Ore one of Pike's bounties still wants isn't in it: he pays about three times as much, so it's put by.
        public double PackWorth => ForSale().Sum(k => (double)Stats.Sell(k));

        /// The open bounty that wants this ore, if any.
        public Bounty JobFor(string key)
        {
            if (S.tutorial || !key.StartsWith("ore_")) return null;
            foreach (var b in S.bounties) if (b.kind == "ore" && b.have < b.need && key.Length == 4 + b.target.Length && key.EndsWith(b.target)) return b;
            return null;
        }
        /// How far along a bounty is. For ore that's what is put by, plus what's in the pack and at Juni's.
        public int Has(Bounty b) => b.kind != "ore" ? b.have : b.have + S.pack.Count(k => k == "ore_" + b.target) + StockOf("ore_" + b.target);
        /// The ore in the pack that's promised to a bounty.
        public List<string> PutBy()
        {
            var l = new List<string>();
            foreach (var b in S.bounties)
                if (b.kind == "ore" && JobFor("ore_" + b.target) == b && b.pay * Stats.BountyMul / b.need > Stats.Sell("ore_" + b.target) * 1.15f)   // not when a Hot Pick pays better
                    l.AddRange(S.pack.Where(k => k == "ore_" + b.target).Take(Mathf.Max(0, b.need - b.have - StockOf("ore_" + b.target))));
            return l;
        }
        List<string> ForSale()
        {
            var l = S.pack.Where(k => k.StartsWith("ore_")).ToList();
            foreach (var k in PutBy()) l.Remove(k);
            return l;
        }
        /// Takes the bounties' share out of the pack and puts it by.
        void SetAside()
        {
            foreach (var k in PutBy())
            {
                JobFor(k).have++;
                S.pack.Remove(k);
            }
        }
        /// You'd rather have the money: what's promised to Pike gets sold after all.
        public double SellPutBy()
        {
            var l = PutBy();
            double total = l.Sum(k => (double)Stats.Sell(k));
            if (total <= 0) return 0;
            foreach (var k in l) { S.pack.Remove(k); S.Bump("sold_" + k.Substring(4)); }
            Earn(total, "sell");
            Bounties("sell", null, (int)total);
            Sfx.Play("cash_register", null, .9f);
            Poke();
            return total;
        }
        public double IngotWorth => SpareIngots().Sum(k => (double)Stats.Sell(k));

        public double SellPack()
        {
            var sold = ForSale();
            SetAside();
            if (sold.Count == 0) { Talk.Bark("marge.empty"); Poke(); return 0; }
            double total = sold.Sum(k => (double)Stats.Sell(k));
            bool hot = sold.Any(k => S.hot.Any(h => "ore_" + h.ore == k));
            S.pack.RemoveAll(k => k.StartsWith("ore_"));
            foreach (var k in sold) S.Bump("sold_" + k.Substring(4));
            Earn(total, "sell");
            // a record haul gets its own moment (the first sale only sets the bar)
            float best = S.Stat("best_haul");
            if (total > best)
            {
                if (best > 0) { Ui.Toast($"New best haul! ${Ui.Money(total)} (was ${Ui.Money(best)})", "gear_pack"); Music.Sting("sting_discovery"); }
                S.Bump("best_haul", (float)total - best);
            }
            Bounties("sell", null, (int)total);
            Sfx.Play("cash_register", null, .9f);
            Sfx.Play(total > 500 ? "coins_big" : "coins_small", null, .7f);
            Talk.Bark(hot ? "marge.hotpick" : total > 300 + S.maxDepth * 4 ? "marge.sell_big" : "marge.sell_small");
            AddXp((float)Math.Sqrt(total) * 1.5f);
            Story.Sold(total);
            Poke();
            return total;
        }

        /// Pebble and the Gull Courier buy for a little less, so you don't have to go up.
        public const double PebbleShare = .85, CourierShare = .9;
        public double SellDeep()
        {
            double total = SellAway(PebbleShare);
            if (total > 0) Talk.Bark("pebble.buy");
            return total;
        }
        public double SellAway(double share)
        {
            var sold = ForSale();
            SetAside();
            if (sold.Count == 0) { Poke(); return 0; }
            double total = Math.Floor(sold.Sum(k => (double)Stats.Sell(k)) * share);
            S.pack.RemoveAll(k => k.StartsWith("ore_"));
            Earn(total, "sell");
            Bounties("sell", null, (int)total);
            Sfx.Play("coins_big", null, .8f);
            Poke();
            return total;
        }

        /// Ingots Juni needs for a commission you can take on are kept back.
        public List<string> SpareIngots()
        {
            var keep = new Dictionary<string, int>();
            foreach (var r in Content.Recipes)
                if (!S.commissionsDone.Contains(r.id) && S.maxDepth >= r.minDepth * .8f)
                    foreach (var (id, n) in r.needs) if (id.StartsWith("ingot_")) keep[id] = Math.Max(keep.TryGetValue(id, out var k) ? k : 0, n);
            var spare = new List<string>();
            foreach (var g in S.stock.Where(k => k.StartsWith("ingot_")).GroupBy(k => k))
            {
                int kept = keep.TryGetValue(g.Key, out var k) ? k : 0;
                spare.AddRange(g.Skip(kept));
            }
            return spare;
        }

        public double SellIngots()
        {
            var sold = SpareIngots();
            if (sold.Count == 0) return 0;
            double total = sold.Sum(k => (double)Stats.Sell(k));
            foreach (var k in sold) S.stock.Remove(k);
            Earn(total, "forge");
            Bounties("sell", null, (int)total);
            Sfx.Play("cash_register", null, .9f);
            Sfx.Play("coins_big", null, .7f);
            Talk.Bark("marge.sell_big");
            Poke();
            return total;
        }

        float hotEvery => 8 * 60;
        public void RollHotPicks()
        {
            var pool = Content.Ores.Where(o => o.min <= Mathf.Max(30, S.maxDepth + 40) && o.id != "prismite").OrderBy(_ => UnityEngine.Random.value).Take(Stats.HotPicks).ToList();
            S.hot.Clear();
            foreach (var o in pool) S.hot.Add(new HotPick { ore = o.id, mul = Mathf.Round(UnityEngine.Random.Range(1.5f, 2.6f) * 10) / 10 });
            S.hotUntil = S.clock + hotEvery;
            Changed?.Invoke();
        }

        // ---------------------------------------------------------------- 2. Pike: bounties
        public void FillBounties()
        {
            S.bounties.RemoveAll(b => b == null);
            // a job you never started that now pays pocket change for how deep you dig makes way for a fresh one
            float worth = ChestWorth(Mathf.Max(20, S.maxDepth));
            S.bounties.RemoveAll(b => string.IsNullOrEmpty(b.story) && b.have == 0 && b.kind != "depth" && b.pay < worth * .12f);
            int want = Stats.BountySlots;
            int guard = 0;
            while (S.bounties.Count(b => string.IsNullOrEmpty(b.story)) < want && guard++ < 20) S.bounties.Add(MakeBounty());
            Story.StoryBounties();
        }

        Bounty MakeBounty()
        {
            float d = Mathf.Max(20, S.maxDepth);
            var r = UnityEngine.Random.value;
            var b = new Bounty { who = "pike" };
            float scale = ChestWorth(d);
            var kinds = new List<string> { "ore", "ore", "ore", "sell", "chests" };
            // only ask for depth the current head and the open seals can actually reach
            float reach = Content.Strata.Where(x => x.hard <= Stats.Tier).Last().bottom - 2;
            for (int g = 0; g < Content.Gates.Length; g++)
                if (!S.gatesOpen.Contains(g + 1) && Content.Gates[g] > d - 1) reach = Mathf.Min(reach, Content.Gates[g] - 2);
            if (S.maxDepth > 25 && reach - d >= 10) kinds.Add("depth");
            if (S.maxDepth > 60) kinds.Add("lamps");
            if (S.maxDepth > 40) kinds.Add("banks");
            if (S.relics.Count > 0) kinds.Add("relic");
            string kind = kinds[UnityEngine.Random.Range(0, kinds.Count)];
            if (S.bounties.Count(x => x.kind == kind) >= 2) kind = "ore";
            b.kind = kind;
            switch (kind)
            {
                case "ore":
                {
                    var pool = Content.Ores.Where(o => o.min <= d && o.max >= d * .5f && o.id != "prismite").ToArray();
                    // two bounties for the same ore read like a mistake
                    var fresh = pool.Where(o => !S.bounties.Any(x => x != null && x.kind == "ore" && x.target == o.id)).ToArray();
                    if (fresh.Length > 0) pool = fresh;
                    var o = pool[UnityEngine.Random.Range(0, pool.Length)];
                    b.target = o.id;
                    b.need = Mathf.Clamp(Mathf.RoundToInt(UnityEngine.Random.Range(6, 16) * Mathf.Clamp(20 / Mathf.Sqrt(o.value), .4f, 2f)), 3, 30);
                    // cheap ores still have to be worth the trip, so the pay has a floor set by how deep you dig
                    b.pay = Mathf.Round(Mathf.Max(o.value * b.need * UnityEngine.Random.Range(3f, 4.2f), scale * UnityEngine.Random.Range(.3f, .5f)) / 5) * 5;
                    b.title = $"Bring {Content.Some(b.need, "ore_" + o.id)}";
                    b.line = "Pike needs it for the boat. Don't ask.";
                    break;
                }
                case "sell":
                    b.need = Mathf.RoundToInt(scale * UnityEngine.Random.Range(3, 6) / 10) * 10;
                    b.pay = Mathf.Round(b.need * .6f / 5) * 5;
                    b.title = $"Sell ${Ui.Money(b.need)} at Marge's";
                    b.line = "Keep the town's money moving.";
                    break;
                case "chests":
                    b.need = UnityEngine.Random.Range(1, 3);
                    b.pay = Mathf.Round(scale * 1.6f * b.need / 5) * 5;
                    b.title = $"Open {b.need} buried chest{(b.need > 1 ? "s" : "")}";
                    b.line = "My grandad buried a lot of stuff. Badly.";
                    break;
                case "banks":
                    b.need = UnityEngine.Random.Range(1, 3);
                    b.pay = Mathf.Round(scale * 1.2f * b.need / 5) * 5;
                    b.title = $"Smash {b.need} gull bank{(b.need > 1 ? "s" : "")}";
                    b.line = "The gulls have been hiding coins again.";
                    break;
                case "lamps":
                    b.need = UnityEngine.Random.Range(4, 9);
                    b.pay = Mathf.Round(scale * .5f / 5) * 5 + b.need * 10;
                    b.title = $"Place {b.need} lamps below {Mathf.RoundToInt(d * .6f)} m";
                    b.target = Mathf.RoundToInt(d * .6f).ToString();
                    b.line = "Light the way for the next fool.";
                    break;
                case "depth":
                {
                    float goal = Mathf.Min(990, reach, Mathf.Round((d + UnityEngine.Random.Range(15, 40)) / 5) * 5);
                    goal = Mathf.Floor(goal / 5) * 5;
                    b.target = goal.ToString();
                    b.need = 1;
                    b.pay = Mathf.Round(scale * 2.5f / 5) * 5;
                    b.title = $"Reach {goal} m";
                    b.line = "I want to know what's down there. From up here.";
                    break;
                }
                case "relic":
                {
                    var sets = Content.Sets.Where(s => Content.Relics.Any(x => x.set == s.id && x.min <= d + 30 && !S.relics.Contains(x.id))).ToArray();
                    if (sets.Length == 0) return MakeBounty();
                    var s = sets[UnityEngine.Random.Range(0, sets.Length)];
                    b.target = s.id;
                    b.need = 1;
                    b.pay = Mathf.Round(scale * 3.2f / 5) * 5;
                    b.title = $"Find a relic from {s.name}";
                    b.line = "Finch says it's for science. I say it's for money.";
                    break;
                }
            }
            b.xp = Mathf.RoundToInt(30 + Mathf.Sqrt(b.pay) * 3);
            return b;
        }

        /// Progress on bounties. `what` is the kind; `target` narrows it (ore id, relic set).
        public void Bounties(string what, string target, int n)
        {
            foreach (var b in S.bounties)
            {
                if (b.kind == "ore") continue;   // ore bounties are delivered by hand
                if (b.kind != what) continue;
                if (b.kind == "relic" && b.target != target) continue;
                if (b.kind == "lamps" && P.Depth < float.Parse(b.target)) continue;
                bool was = b.have >= b.need;
                b.have = Mathf.Min(b.need, b.have + n);
                if (!was && b.have >= b.need) { Ui.Toast($"Bounty ready: {b.title}. See {Talk.NameOf(b.who)}.", "bounty"); Sfx.Play("phone_ring", null, .7f); }
            }
        }

        public bool CanTurnIn(Bounty b) => Has(b) >= b.need;

        public void TurnIn(Bounty b)
        {
            if (!S.bounties.Contains(b) || !CanTurnIn(b)) return;
            if (b.kind == "ore")
                for (int i = b.have; i < b.need; i++)
                    if (!S.pack.Remove("ore_" + b.target)) S.stock.Remove("ore_" + b.target);
            float pay = b.pay * Stats.BountyMul;
            Earn(pay, "bounty");
            AddXp(b.xp);
            S.bountiesDone++;
            S.bounties.Remove(b);
            Sfx.Play("bounty_complete", null, 1);
            Music.Sting("sting_bounty");
            if (!string.IsNullOrEmpty(b.story)) { S.storyDone.Add(b.story); Story.BountyDone(b.story); Talk.Bark("pike.story_bounty"); }
            else Talk.Bark("pike.bounty_done");
            FillBounties();
            Poke();
        }

        public void Reroll(Bounty b)
        {
            if (!string.IsNullOrEmpty(b.story)) return;
            if (!Spend(RerollCost(b))) return;
            if (b.kind == "ore" && b.have > 0)   // Marge buys what was put by for it
            {
                double back = b.have * (double)Stats.Sell("ore_" + b.target);
                Earn(back, "sell");
                Ui.Toast($"Marge bought the {Content.Some(b.have, "ore_" + b.target)} you'd put by: +${Ui.Money(back)}", "gear_pack");
            }
            int i = S.bounties.IndexOf(b);
            S.bounties[i] = MakeBounty();
            Changed?.Invoke();
        }
        /// Never more than a third of what the bounty pays, so swapping a cheap one is never a bad trade.
        public float RerollCost(Bounty b) => Mathf.Max(5, Mathf.Round(Mathf.Min(ChestWorth(S.maxDepth) * .3f, b.pay * .3f) / 5) * 5);

        void DepthBounties()
        {
            foreach (var b in S.bounties)
                if (b.kind == "depth" && b.have < b.need && P.Depth >= float.Parse(b.target))
                {
                    b.have = b.need;
                    Ui.Toast($"Bounty ready: {b.title}", "bounty");
                    Sfx.Play("phone_ring", null, .7f);
                }
        }

        // ---------------------------------------------------------------- 3. Finch: the museum
        public List<string> Satchel => S.relics.Where(r => !S.donated.Contains(r)).ToList();

        public void Donate(string relic)
        {
            if (S.donated.Contains(relic) || !S.relics.Contains(relic)) return;
            var rd = Content.RelicOf(relic);
            bool before = Stats.SetDone(rd.set);
            S.donated.Add(relic);
            Town.Sync();   // the new exhibit goes up on a plinth outside
            Sfx.Play("museum_donate", null, .9f);
            AddXp(50);
            Poke();
            if (!before && Stats.SetDone(rd.set))
            {
                var set = Content.SetOf(rd.set);
                Ui.Discover("Set complete!", set.name, $"Perk unlocked: {set.perk}\nIts exhibits now earn double.", "set_" + set.id, set.color);
                Music.Sting("sting_set");
                Talk.Bark("finch.set");
                AddXp(300 * set.tier);
                Story.SetDone(set.id);
            }
            else Talk.Bark(rd.set == "treasure" ? "finch.rare" : "finch.donate");
        }

        // ---------------------------------------------------------------- 4. Juni: the forge
        public void Stash()
        {
            var moved = S.pack.Where(k => k.StartsWith("ore_")).ToList();
            if (moved.Count == 0) return;
            S.stock.AddRange(moved);
            S.pack.RemoveAll(k => k.StartsWith("ore_"));
            Sfx.Play("buy_item", null, .8f);
            Changed?.Invoke();
        }

        public int StockOf(string key) => S.stock.Count(k => k == key);
        public bool ForgeFree => S.forge.Count < Stats.ForgeSlots;

        public bool Smelt(string oreId, int n)
        {
            n = Mathf.Min(n, StockOf("ore_" + oreId));
            if (n <= 0 || !ForgeFree || !Content.OreOf(oreId).metal) return false;
            for (int i = 0; i < n; i++) S.stock.Remove("ore_" + oreId);
            float time = Content.SmeltSeconds * Mathf.Pow(n, .8f) / Stats.ForgeSpeed;
            S.forge.Add(new ForgeJob { kind = "smelt", id = oreId, n = n, start = S.clock, end = S.clock + time });
            Sfx.Play("forge_hammer", null, .6f);
            Sfx.Play("forge_hiss", null, .9f);
            Talk.Bark("juni.smelt");
            Changed?.Invoke();
            return true;
        }

        public bool CanCommission(RecipeDef r) => ForgeFree && !S.commissionsDone.Contains(r.id) && r.needs.All(n => StockOf(n.id) >= n.n);

        public bool Commission(RecipeDef r)
        {
            if (!CanCommission(r)) return false;
            foreach (var (id, n) in r.needs) for (int i = 0; i < n; i++) S.stock.Remove(id);
            S.forge.Add(new ForgeJob { kind = "commission", id = r.id, start = S.clock, end = S.clock + r.time / Stats.ForgeSpeed });
            Sfx.Play("forge_hammer", null, .6f);
            Sfx.Play("forge_hiss", null, .9f);
            Talk.Bark("juni.commission");
            Changed?.Invoke();
            return true;
        }

        void ForgeTick()
        {
            for (int i = S.forge.Count - 1; i >= 0; i--)
            {
                var j = S.forge[i];
                if (S.clock < j.end) continue;
                S.forge.RemoveAt(i);
                if (j.kind == "smelt")
                {
                    for (int k = 0; k < j.n; k++) S.stock.Add("ingot_" + j.id);
                    Ui.Toast($"Juni smelted {j.n} {Content.OreOf(j.id).name} ingot{(j.n > 1 ? "s" : "")}.", "ingot");
                    Sfx.Play("forge_done_ding", null, .6f);
                }
                else
                {
                    var r = Content.Recipes.First(x => x.id == j.id);
                    S.commissionsDone.Add(r.id);
                    float pay = Content.RecipePay(r) * Stats.CommissionMul;
                    if (r.story) { Story.Crown(); }
                    else
                    {
                        Earn(pay, "forge");
                        Ui.Toast($"{r.name} delivered to {r.who}: +${Ui.Money(pay)}", "recipe_" + r.id);
                        AddXp(80 + Mathf.Sqrt(pay) * 2);
                    }
                    Sfx.Play("forge_done_ding", null, .8f);
                    Sfx.Play("coins_big", null, .6f);
                    Talk.Bark("juni.done");
                }
                Poke();
            }
        }

        // ---------------------------------------------------------------- XP and levels
        public void AddXp(float x)
        {
            S.xp += x * Stats.XpMul;
            while (S.xp >= Content.XpFor(S.level))
            {
                S.xp -= Content.XpFor(S.level);
                S.level++;
                S.knackPoints++;
                Ui.LevelUp(S.level);
                Sfx.Play("levelup", null, .9f);
                Talk.Bark("any.levelup", true);
                Changed?.Invoke();
            }
        }

        // ---------------------------------------------------------------- Dex: buying
        public float HeadCost(HeadDef h) => Stats.UpCost(h.price);
        public bool BuyHead(HeadDef h)
        {
            if (S.heads.Contains(h.id) || !Spend(HeadCost(h))) return false;
            S.heads.Add(h.id);
            S.head = h.id;
            Sfx.Play("buy_upgrade", null, .9f);
            Music.Sting("sting_levelup");
            Talk.Bark("dex.head");
            ViewModel.Refresh();
            ViewModel.Flaunt();
            P.Debut = true;
            Ui.Discover("New dig head", h.name, $"{h.trick}: {h.trickBlurb}\nDigs down to {h.Deepest:0} m.", "head_" + h.id, new Color(1, .78f, .3f));
            Poke();
            return true;
        }
        public float SizeCost(HeadDef h) => Stats.UpCost(h.SizeCost(S.HeadSize(h.id)));
        public bool LevelHead(HeadDef h)
        {
            int lv = S.HeadSize(h.id);
            if (lv >= Content.MaxSize || !S.heads.Contains(h.id) || !Spend(SizeCost(h))) return false;
            S.Set(S.headSize, h.id, lv + 1);
            ViewModel.Refresh();
            if (h.id == S.head) ViewModel.Flaunt();
            Sfx.Play("buy_upgrade", null, .8f);
            if (lv + 1 == Content.MaxSize)
            {
                Music.Sting("sting_levelup");
                Ui.Toast($"{h.name} mastered! Every head digs {Stats.MasteryBonus * 100:0}% faster.", "head_" + h.id);
            }
            Talk.Bark("dex.buy");
            Poke();
            return true;
        }
        public void Equip(string head)
        {
            if (!S.heads.Contains(head)) return;
            S.head = head;
            Sfx.Play("ui_tab", null, .8f);
            ViewModel.Refresh();
            Poke();
        }
        public float GearCost(GearDef g) => Stats.UpCost(g.Cost(S.Gear(g.id)));
        public bool BuyGear(GearDef g)
        {
            int lv = S.Gear(g.id);
            if (lv >= 10 || !Spend(GearCost(g))) return false;
            S.Set(S.gear, g.id, lv + 1);
            if (g.id == "jetpack") P.fuel = Stats.Fuel;
            if (g.id == "hull") P.hp = Stats.Hp(P.Depth);
            Sfx.Play("buy_upgrade", null, .8f);
            if (g.At(lv + 1) is Perk perk)
            {
                Music.Sting("sting_levelup");
                Ui.Discover($"{g.name} level {lv + 1}", perk.name, perk.blurb, g.Icon, new Color(1, .78f, .3f));
            }
            Talk.Bark("dex.buy");
            Poke();
            return true;
        }
        public float ItemCost(ItemDef i) => Stats.UpCost(i.id == "recall" ? i.price * Mathf.Pow(1.006f, Mathf.Max(0, S.maxDepth - 100)) : i.price);
        // mark is a shop's markup (Pebble charges 20% for the trip down); nothing is taken unless there's room
        public bool BuyItem(ItemDef i, int n = 1, float mark = 1f)
        {
            n = Mathf.Min(n, i.max - S.Items(i.id));
            if (n <= 0 || !Spend(ItemCost(i) * n * mark)) return false;
            S.Add(S.items, i.id, n);
            Sfx.Play("buy_item", null, .7f);
            Changed?.Invoke();
            return true;
        }
        public bool BuyCharm(CharmDef c)
        {
            if (c.price <= 0 || S.charms.Contains(c.id) || !Spend(Stats.UpCost(c.price))) return false;
            S.charms.Add(c.id);
            if (S.worn.Count < Stats.CharmSlots) S.worn.Add(c.id);
            Sfx.Play("buy_upgrade", null, .8f);
            Poke();
            return true;
        }
        public void Wear(string charm)
        {
            if (!S.charms.Contains(charm)) return;
            if (S.worn.Contains(charm)) S.worn.Remove(charm);
            else
            {
                if (S.worn.Count >= Stats.CharmSlots) S.worn.RemoveAt(0);
                S.worn.Add(charm);
            }
            Sfx.Play("ui_tab", null, .8f);
            Poke();
        }

        // ---------------------------------------------------------------- knacks
        public int KnacksIn(string tree) => S.knacks.Count(k => Content.Knacks.First(x => x.id == k).tree == tree);
        public bool KnackOpen(KnackDef k) => KnacksIn(k.tree) >= k.row * 2;
        public bool Learn(KnackDef k)
        {
            if (S.knacks.Contains(k.id) || !KnackOpen(k) || S.knackPoints < k.cost) { Sfx.Play("ui_deny", null, .6f); return false; }
            S.knackPoints -= k.cost;
            S.knacks.Add(k.id);
            Sfx.Play("levelup", null, .9f);
            Poke();
            return true;
        }

        // ---------------------------------------------------------------- the Mayor: town projects
        public bool ProjectOpen(ProjectDef p) => !S.Has(p.id) && S.maxDepth >= p.depth * .8f && (p.needs == null || S.Has(p.needs)) && SealAbove(p) == 0;
        /// A lift can't go below a seal you haven't opened: the first closed seal above its station, or 0.
        public int SealAbove(ProjectDef p)
        {
            if (!p.id.StartsWith("lift_") || !int.TryParse(p.id.Substring(5), out int k) || k < 1 || k > Lift.Stations.Length) return 0;
            for (int g = 0; g < Content.Gates.Length; g++)
                if (Content.Gates[g] < Lift.Stations[k - 1] && !S.gatesOpen.Contains(g + 1)) return g + 1;
            return 0;
        }
        public bool Build(ProjectDef p)
        {
            if (!ProjectOpen(p) || !Spend(Stats.ProjectCost(p))) return false;
            S.projects.Add(p.id);
            Sfx.Play("buy_upgrade", null, 1);
            Music.Sting("sting_levelup");
            Talk.Bark(p.id.StartsWith("lift") ? "mayor.lift" : "mayor.project");
            if (p.id.StartsWith("lift")) Lift.Sync();
            Town.Sync();
            AddXp(Mathf.Sqrt(p.cost) * 2);
            Poke();
            return true;
        }

        // ---------------------------------------------------------------- the clock
        void Tick(float dt)
        {
            float rate = Stats.MuseumRate;
            if (rate > 0) { museumAcc += rate / 60 * dt; if (museumAcc >= 1) { Earn(Math.Floor(museumAcc), "museum"); museumAcc -= Math.Floor(museumAcc); } }
            ForgeTick();
            if (S.clock > S.hotUntil) { RollHotPicks(); if (P.Depth < 3) Ui.Toast("Marge has new Hot Picks!", "hot"); }
            worldT += dt;
            if (worldT > 1) { worldT = 0; DepthBounties(); }
        }
        double museumAcc;

        /// Lets play-time pass without playing it (the bot's walk up and down the hole).
        public void Elapse(double secs)
        {
            S.clock += secs;
            museumAcc += Stats.MuseumRate / 60 * secs;
            if (museumAcc >= 1) { Earn(Math.Floor(museumAcc), "museum"); museumAcc -= Math.Floor(museumAcc); }
        }

        void Offline()
        {
            if (S.lastReal <= 0) return;
            double away = DateTimeOffset.UtcNow.ToUnixTimeSeconds() - S.lastReal;
            if (away < 60) return;
            double secs = Math.Min(away, Stats.OfflineHours * 3600);
            double cash = Math.Floor(Stats.MuseumRate / 60 * secs);
            // forge jobs keep running too
            foreach (var j in S.forge) { j.end -= secs; j.start -= secs; }
            if (cash >= 1)
            {
                Earn(cash, "museum");
                Ui.Toast($"While you were away the museum made ${Ui.Money(cash)}.", "museum");
            }
        }
    }
}
