using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace BB
{
    /// Something worth saving for: its price right now, and how much it would help at this point in the dig.
    /// The HUD tracks one goal, the shops let you pick your own, and the play-test bot buys by the same suggestions.
    public class Goal
    {
        public string id, name, icon, shop;
        public float cost, worth;
        public Func<bool> buy;
        public bool Ready => S.money >= cost;

        static State S => Game.S;
        static Game G => Game.I;

        public static HeadDef NextHead => Content.Heads.FirstOrDefault(h => !S.heads.Contains(h.id));
        public static HeadDef BestHead => Content.Heads.Last(h => S.heads.Contains(h.id));
        /// The rock just below your deepest point is harder than anything you own can cut.
        public static bool Stopped => Content.Hardness(S.maxDepth + 4) > BestHead.tier;

        /// Every upgrade on sale right now (not the supplies).
        public static List<Goal> All()
        {
            var l = new List<Goal>();
            void A(string id, string name, string icon, string shop, float cost, float worth, Func<bool> buy) =>
                l.Add(new Goal { id = id, name = name, icon = icon, shop = shop, cost = cost, worth = worth, buy = buy });
            float depth = S.maxDepth;
            var next = NextHead;
            // While you save for the head that cuts what's below, a bigger pack or a lift that costs a small part of what would
            // still be missing gets you there sooner, so those come first. (The larger of the two, so that a suggestion
            // doesn't change its mind while you're earning the money for it.)
            float saving = next != null && Stopped ? G.HeadCost(next) : 0;
            float First(float cost, float share, float worth) => cost < share * (saving - Mathf.Max((float)S.money, cost)) ? 50 : worth;
            if (next != null) A("head_" + next.id, next.name, "head_" + next.id, "dex", G.HeadCost(next), Stopped ? 50 : 4, () => G.BuyHead(next));
            var best = BestHead;
            int size = S.HeadSize(best.id);
            if (size < Content.MaxSize) A("size_" + best.id, $"{best.name} size {size + 1}", "head_" + best.id, "dex", G.SizeCost(best), 2.4f, () => G.LevelHead(best));
            foreach (var g in Content.Gear)
            {
                int lv = S.Gear(g.id);
                if (lv >= 10 || depth < g.minDepth) continue;
                float worth = g.id switch
                {
                    "motor" => 2.4f, "pack" => First(G.GearCost(g), .25f, 2.6f), "jetpack" => lv == 0 ? 2.2f : 1.5f, "boots" => Stats.Jetpack ? .7f : 1.2f,
                    "radar" => 1.3f, "magnet" => 1, "hull" => depth > 150 ? 1.5f : .9f, "coolant" => depth > 262 ? 2.6f : .3f, "lantern" => .8f, _ => 1,
                };
                if (g.At(lv + 1) != null && worth < 50) worth *= 1.4f;   // the level that brings a new ability
                A("gear_" + g.id, lv == 0 && g.values[0] == 0 ? g.name : $"{g.name} {lv + 1}", g.Icon, "dex", G.GearCost(g), worth, () => G.BuyGear(g));
            }
            foreach (var c in Content.Charms)
                if (c.price > 0 && !S.charms.Contains(c.id)) A("charm_" + c.id, c.name, "charm_" + c.id, "dex", Stats.UpCost(c.price), 1.1f, () => G.BuyCharm(c));
            foreach (var p in Content.Projects)
                if (G.ProjectOpen(p)) A("project_" + p.id, p.name, "project_" + p.id, "mayor", Stats.ProjectCost(p), p.id.StartsWith("lift") ? First(Stats.ProjectCost(p), .35f, 2.6f) : 1.4f, () => G.Build(p));
            return l;
        }

        /// The goal you picked, or else whatever helps most for its price.
        public static Goal Current(List<Goal> all)
        {
            foreach (var g in all) if (g.id == S.goal) return g;
            return Best(all);
        }
        public static Goal Best(IEnumerable<Goal> all)
        {
            Goal best = null;
            foreach (var g in all) if (best == null || g.Score > best.Score) best = g;
            return best;
        }
        public float Score => worth / Mathf.Sqrt(Mathf.Max(20, cost));

        /// Pick what to save for. Picking it again goes back to the suggestions.
        public static void Pin(string id)
        {
            S.goal = S.goal == id ? "" : id;
            Sfx.Play("ui_tab", null, .8f);
            Game.Poke();
        }
    }
}
