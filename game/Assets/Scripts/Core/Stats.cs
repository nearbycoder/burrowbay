using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace BB
{
    /// Everything the player is able to do right now, worked out from upgrades, charms, knacks, finished sets,
    /// town projects and Tide Pearls. Call Dirty() after anything changes.
    public static class Stats
    {
        static State S => Game.S;
        static readonly Dictionary<string, (float mul, float add)> mods = new Dictionary<string, (float, float)>();
        static bool dirty = true;
        public static void Dirty() => dirty = true;

        static void Build()
        {
            dirty = false;
            museum = -1;
            mods.Clear();
            void Apply(IEnumerable<Mod> list)
            {
                foreach (var m in list)
                {
                    mods.TryGetValue(m.stat, out var v);
                    mods[m.stat] = (v.mul + m.mul, v.add + m.add);
                }
            }
            foreach (var c in S.worn) Apply(Content.CharmOf(c).mods);
            foreach (var k in S.knacks) Apply(Content.Knacks.First(x => x.id == k).mods);
            foreach (var p in S.projects) { var d = Content.Projects.FirstOrDefault(x => x.id == p); if (d?.mods != null) Apply(d.mods); }
            foreach (var set in Content.Sets) if (SetDone(set.id)) Apply(set.mods);
            // Tide Pearls: +4 % income and +2 % dig speed each
            if (S.pearls > 0) Apply(new[] { Mod.P("sell", .04f * S.pearls), Mod.P("museum", .04f * S.pearls), Mod.P("bounty", .04f * S.pearls), Mod.P("digRate", .02f * S.pearls) });
        }

        public static float Mul(string stat) { if (dirty) Build(); return mods.TryGetValue(stat, out var v) ? 1 + v.mul : 1; }
        public static float Add(string stat) { if (dirty) Build(); return mods.TryGetValue(stat, out var v) ? v.add : 0; }
        static float G(string id) => Content.GearOf(id).values[Mathf.Clamp(S.Gear(id), 0, 10)];

        public static bool SetDone(string set) => Content.Relics.Where(r => r.set == set).All(r => S.donated.Contains(r.id));

        // ---------------------------------------------------------------- the dig-gun
        public static HeadDef Head => Content.HeadOf(S.head);
        public static int Tier => Head.tier;
        public static float DigRadius
        {
            get
            {
                var h = Head; float t = (S.HeadSize(h.id) - 1) / 9f;
                return Mathf.Lerp(h.r0, h.r1, t) * Mul("digSize");
            }
        }
        public static float DigRate(float depth, int hardness)
        {
            var h = Head; float t = (S.HeadSpeed(h.id) - 1) / 9f;
            float r = Mathf.Lerp(h.rate0, h.rate1, t) * Mul("digRate");
            if (depth > 270) r *= Mul("digDeep");
            if (hardness >= h.tier) r *= Mul("digHard") * .8f;   // your hardest rock is a bit slower
            return r;
        }

        // ---------------------------------------------------------------- body
        public static int Pack => Mathf.RoundToInt(G("pack") + Add("pack"));
        public static float Jump => G("boots");
        public static float Light => G("lantern") * Mul("light");
        public static float Hp(float depth) => G("hull") * Mul("hp") * (depth > 850 ? Mul("heartHp") : 1);
        public static float Radar => G("radar") * Mul("radar");
        public static float Magnet => G("magnet") * Mul("magnet");
        public static float Fuel => G("jetpack") * Mul("fuel");
        public static bool Jetpack => S.Gear("jetpack") > 0;
        public static float HeatMax => G("coolant") * Mul("heatMax");
        public static float HeatGain(float depth) => Mul("heatGain") * (depth > 850 ? Mul("heartHeat") : 1);
        public static float Speed(float depth) => 5.2f * Mul("speed") * (depth > 2 ? Mul("speedDeep") : 1);
        public static float FallMul => Mathf.Max(.25f, Mul("fall"));
        public static float Gravity => Mathf.Max(.4f, Mul("gravity"));
        public static float Double => Add("double");
        public static float DoubleTap => Add("doubleTap");
        public static float Xray => Add("xray");
        public static bool RelicRadar => Add("relicRadar") > 0;
        public static bool ChestRadar => Add("chestRadar") > 0;
        public static int CharmSlots => 1 + Mathf.RoundToInt(Add("charms"));
        public static int ForgeSlots => 1 + Mathf.RoundToInt(Add("forgeSlots"));
        public static int BountySlots => 3 + Mathf.RoundToInt(Add("bounties"));
        public static int HotPicks => 3 + Mathf.RoundToInt(Add("hotPicks"));
        public static float PrismChance => Mul("prism");
        public static float PrismChanceSafe => Game.S == null ? 1 : PrismChance;
        public static float SecondWind => Add("secondWind");

        // ---------------------------------------------------------------- money
        public static float Sell(string key)
        {
            float v = Content.Worth(key) * Mul("sell");
            if (key.StartsWith("ore_"))
            {
                var o = Content.OreOf(key.Substring(4));
                if (o.gem) v *= Mul("gem");
                foreach (var h in S.hot) if (h.ore == o.id) v *= 1 + (h.mul - 1) * Mul("hot");
            }
            return v;
        }
        /// Prices steepen past $2,000 so the late game's bigger income still has something to chase.
        public static float Steep(float c) => c <= 2000 ? c : c * Mathf.Pow(c / 2000f, .40f);
        public static float Nice(float c) { float m = Mathf.Pow(10, Mathf.Max(0, Mathf.Floor(Mathf.Log10(Mathf.Max(1, c))) - 1)); return Mathf.Round(c / m) * m; }
        public static float UpCost(float c) => Nice(Steep(c) * Mathf.Max(.5f, Mul("upCost")));
        /// Town projects steepen far more gently than gear: they are one-off, and the lifts in particular have to land
        /// while the stop they serve is still where you dig (Steep priced the 850 m lift at $61M, more than a whole run earns).
        public static float ProjectCurve(ProjectDef p) => p.cost <= 20000 ? p.cost : p.cost * Mathf.Pow(p.cost / 20000f, p.id.StartsWith("lift") ? .15f : .25f);
        public static float ProjectCost(ProjectDef p) => Nice(ProjectCurve(p) * Mathf.Max(.5f, Mul("projectCost")));
        public static float BountyMul => Mul("bounty");
        public static float CommissionMul => Mul("commission");
        public static float ForgeSpeed => Mul("forge");
        public static float XpMul => Mul("xp");
        public static float OfflineHours => 2 + Add("offline");

        /// Museum dollars per minute (worked out again only when something changes).
        static float museum = -1;
        public static float MuseumRate
        {
            get
            {
                if (dirty) Build();
                if (museum >= 0) return museum;
                float r = 0;
                foreach (var set in Content.Sets)
                {
                    int n = Content.Relics.Count(x => x.set == set.id && S.donated.Contains(x.id));
                    if (n == 0) continue;
                    r += n * Content.MuseumRate(set) * (n == 5 ? 2 : 1);
                }
                return museum = r * Mul("museum");
            }
        }
    }
}
