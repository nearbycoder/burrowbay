using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace BB
{
    /// Over each shopkeeper's head: who they are, and what they have for you right now. From down in the lot only the ones
    /// with something for you show, so you know where you're going before you're up the stairs.
    public partial class Ui
    {
        class Sign
        {
            public string who, news;
            public VisualElement e, box;
            public Label name, text;
            public float alpha, away, lift;
            public bool crowded;   // no room for it that isn't under the HUD
            public Vector3 at;
        }
        readonly List<Rect> taken = new List<Rect>(), boxes = new List<Rect>();
        VisualElement[] panels;   // the HUD's boxes, which no sign may slide behind
        readonly List<Sign> signs = new List<Sign>();
        bool signsDirty = true;
        float signsT;

        void Signs()
        {
            if (signs.Count == 0)
                foreach (var who in Town.Folk.Keys)
                {
                    var e = board.E("sign");
                    var box = e.E("signbox");
                    signs.Add(new Sign { who = who, e = e, box = box, text = box.L("", "news"), name = box.L(Talk.NameOf(who), "who outline") });
                }
            bool up = G.P.Depth < 1 && !Talk.I.Blocking;
            if ((signsT -= Time.unscaledDeltaTime) <= 0 && up && signsDirty)
            {
                signsT = .3f;
                signsDirty = false;
                foreach (var s in signs)
                {
                    s.news = News(s.who);
                    s.text.Show(s.news != null);
                    if (s.news != null) s.text.Set(s.news);
                }
            }
            var cam = G.Cam;
            var size = hud.layout.size;
            if (!(size.y > 10)) return;
            bool plaza = G.P.transform.position.z > 22;
            foreach (var s in signs)
            {
                if (!Town.Folk.TryGetValue(s.who, out var npc) || !npc) { s.away = 1e6f; continue; }
                s.at = cam.WorldToViewportPoint(npc.transform.position + Vector3.up * 2.15f);
                s.away = s.at.z > 0 ? s.at.z : 1e6f;
            }
            // nearest first: where two would overlap, the further one moves up out of the way
            signs.Sort((a, b) => a.away.CompareTo(b.away));
            taken.Clear(); boxes.Clear();
            foreach (var p in panels)
                if (p.resolvedStyle.display != DisplayStyle.None && p.resolvedStyle.opacity > .1f && p.worldBound.height > 1) boxes.Add(board.WorldToLocal(p.worldBound));
            foreach (var s in signs)
            {
                var v = s.at;
                bool seen = up && v.z > 1 && v.z < 60 && v.x > -.05f && v.x < 1.05f && v.y > -.1f && v.y < 1.1f && (s.news != null || plaza && v.z < 26)
                            && !(s.who == "marge" && S.tutorial);   // the tutorial has its own marker over her
                if (!seen && s.alpha <= 0 || v.z <= 0) { s.alpha = 0; s.e.Show(false); continue; }
                s.e.Show(true);
                float k = Mathf.Clamp(11 / v.z, .62f, 1), x = v.x * size.x, y = (1 - v.y) * size.y;
                float w = s.box.layout.width * k, h = s.box.layout.height * k, up1 = 0;
                if (w > 0)
                {
                    var r = new Rect(x - w / 2, y - h, w, h);
                    foreach (var b in boxes) if (r.Overlaps(b)) r.y = b.yMax + 4;
                    for (int i = 0; i < taken.Count; i++)
                        if (r.Overlaps(taken[i])) { r.y = taken[i].yMin - h - 3; i = -1; }
                    s.crowded = false;
                    foreach (var b in boxes) s.crowded |= r.Overlaps(b);
                    if (!s.crowded) taken.Add(r);
                    up1 = y - h - r.y;
                }
                s.alpha = Mathf.MoveTowards(s.alpha, seen && !s.crowded ? 1 : 0, Time.unscaledDeltaTime * 5);
                s.lift = Mathf.Lerp(s.lift, up1, 1 - Mathf.Exp(-Time.unscaledDeltaTime * 12));
                s.e.style.opacity = s.alpha;
                s.e.style.translate = new Translate(x, y - s.lift);
                s.e.style.scale = new Scale(new Vector3(k, k, 1));
            }
        }

        static string News(string who)
        {
            switch (who)
            {
                case "marge":
                    double worth = G.PackWorth;
                    return worth > 0 ? $"Sell your pack  +${Money(worth)}" : null;
                case "dex":
                    int ups = Goal.All().Count(g => g.Ready && g.shop == "dex");
                    return ups > 0 ? $"{ups} upgrade{(ups > 1 ? "s" : "")} ready" : null;
                case "mayor":
                    var plans = Goal.All().Where(g => g.Ready && g.shop == "mayor").ToList();
                    return plans.Count == 0 ? null : plans.Count == 1 ? plans[0].name : $"{plans.Count} projects ready";
                case "pike":
                    int done = S.bounties.Count(G.CanTurnIn);
                    return done > 0 ? done > 1 ? $"{done} bounties to claim" : "Bounty to claim" : null;
                case "finch":
                    int finds = G.Satchel.Count;
                    return finds > 0 ? $"{finds} relic{(finds > 1 ? "s" : "")} to donate" : null;
                case "juni":
                    return Content.Recipes.Any(r => (!r.story || S.gatesOpen.Contains(4)) && G.CanCommission(r)) ? "Commission ready to forge" : null;
                default: return null;
            }
        }
    }
}
