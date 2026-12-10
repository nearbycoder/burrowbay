using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace LT
{
    /// Moving around any menu with a controller or the arrow keys. A ring glides to whatever is selected and a line at the bottom
    /// names the buttons.
    public partial class Ui
    {
        VisualElement at, ring, hints;
        Rect ringAt;
        string hintsFor;
        static bool Usable(VisualElement e) => e.enabledInHierarchy && e.resolvedStyle.display != DisplayStyle.None
                                               && e.resolvedStyle.visibility == Visibility.Visible
                                               && e.worldBound.width > 0 && e.worldBound.height > 0;

        void Focus(VisualElement e)
        {
            at?.RemoveFromClassList("focus");
            at = e;
            if (e == null) return;
            lastName = e.name;
            e.AddToClassList("focus");
            for (var p = e.parent; p != null; p = p.parent)
                if (p is ScrollView v)
                {
                    v.ScrollTo(e);
                    break;
                }
            (e.userData as Nav)?.hover?.Invoke();
        }
        VisualElement First()
        {
            VisualElement first = null, on = null, keep = null;
            layer.Query(null, "nav")
                .ForEach(e =>
                         {
                             if (!Usable(e)) return;
                             if (!string.IsNullOrEmpty(lastName) && e.name == lastName) keep = e;
                             if (e.ClassListContains("first")) on ??= e;
                             first ??= e;
                         });
            if (keep == null && lastName?.StartsWith("detail-") == true) keep = CurrentItem();
            return keep ?? on ?? first;
        }
        VisualElement CurrentItem() => screen == "shop" && sel != null      ? layer.Q("u-" + sel.id)
                                       : screen == "knacks" && ksel != null ? layer.Q("k-" + ksel.id)
                                                                            : null;
        /// The button a push in this direction moves to.
        VisualElement Toward(VisualElement from, Vector2Int d)
        {
            if (d == Vector2Int.left && from.parent.ClassListContains("detail")) return CurrentItem();
            if (from.ClassListContains("cat"))
            {
                if (d == Vector2Int.right) return CurrentItem() ?? layer.Q("buy-all");
                if (d == Vector2Int.left) return null;
                int row = from.parent.IndexOf(from) - d.y;
                if (row >= 0 && row < from.parent.childCount) return from.parent[row];
                if (d == Vector2Int.down) return null;
            }
            Vector2 c = from.worldBound.center, dir = new Vector2(d.x, -d.y);
            VisualElement best = null;
            float score = 1e9f;
            layer.Query(null, "nav")
                .ForEach(e =>
                         {
                             if (e == from || !Usable(e)) return;
                             var r = e.worldBound;
                             // the nearest edge counts, so wide buttons are easy to reach from any column
                             var q = new Vector2(Mathf.Clamp(c.x, r.xMin, r.xMax), Mathf.Clamp(c.y, r.yMin, r.yMax));
                             var v = (d.x != 0 ? new Vector2(r.center.x, q.y) : new Vector2(q.x, r.center.y)) - c;
                             float ahead = Vector2.Dot(v, dir), side = Mathf.Abs(Vector2.Dot(v, new Vector2(dir.y, dir.x)));
                             if (ahead < 6) return;
                             float k = ahead + side * 2.6f;
                             if (k < score)
                             {
                                 score = k;
                                 best = e;
                             }
                         });
            if (d == Vector2Int.left && (from.ClassListContains("card") && best?.ClassListContains("card") != true ||
                                         from.ClassListContains("node") && best?.ClassListContains("node") != true))
                return layer.Q("category-" + (screen == "shop" ? cat : kcat));
            // Past the last column, Right goes to the panel's main button, however far down a tall screen puts it.
            if (d == Vector2Int.right && (from.ClassListContains("card") || from.ClassListContains("node")) &&
                best?.ClassListContains("card") != true && best?.ClassListContains("node") != true &&
                (layer.Q("detail-buy") ?? layer.Q("detail-learn")) is VisualElement main && Usable(main))
                return main;
            return best;
        }
        static readonly Vector2Int[] Directions = { Vector2Int.up, Vector2Int.down, Vector2Int.left, Vector2Int.right };
        // The controller test uses these routes to send real presses through each panel.
        Dictionary<VisualElement, Vector2Int> Routes(VisualElement start)
        {
            var steps = new Dictionary<VisualElement, Vector2Int>();
            if (start == null) return steps;
            var go = new Queue<VisualElement>();
            go.Enqueue(start);
            steps.Add(start, Vector2Int.zero);
            while (go.Count > 0)
            {
                var e = go.Dequeue();
                foreach (var d in Directions)
                {
                    if (d.x != 0 && (e.userData as Nav)?.adjust != null || d.y < 0 && e.ClassListContains("ledger-tab")) continue;
                    var n = Toward(e, d);
                    if (n != null && steps.TryAdd(n, e == start ? d : steps[e])) go.Enqueue(n);
                }
            }
            return steps;
        }
        internal Vector2Int StepTo(string name) => layer.Q(name) is VisualElement e && Routes(at).TryGetValue(e, out var step)
                                                       ? step
                                                       : Vector2Int.zero;
        public (int all, List<string> lost) Audit()
        {
            var routes = Routes(First());
            var lost = new List<string>();
            int count = 0;
            layer.Query<VisualElement>().ForEach(e =>
                                                 {
                                                     if (!(e.userData is Nav) || !Usable(e)) return;
                                                     count++;
                                                     if (!routes.ContainsKey(e)) lost.Add(e.name + ":" + e.Q<Label>()?.text);
                                                 });
            return (count, lost);
        }
        public string Selected => at == null ? "nothing" : (at.name ?? "") + ":" + (at.Q<Label>()?.text ?? "");
        /// Screens rebuild themselves when they change, so the selection is remembered by name.
        string lastName;

        void Navigate()
        {
            bool pad = In.PadOrKeys && screen != null;
            if (!pad)
            {
                if (at != null) Focus(null);
                Ring();
                return;
            }
            if (at != null && (at.panel == null || !layer.Contains(at) || !Usable(at))) at = null;
            bool entering = at == null;
            if (entering) Focus(First());
            var d = In.Nav;
            // D-pad Up and Right also open books during play. Consume that first push before moving the new focus.
            if (entering) d = Vector2Int.zero;
            var nav = at?.userData as Nav;
            if (screen == "ledger" && at?.ClassListContains("ledger-tab") == true && d.y != 0 &&
                layer.Q<ScrollView>() is ScrollView page && (d.y < 0 || page.scrollOffset.y > 0))
                page.scrollOffset -= new Vector2(0, d.y * 160);
            else if (d.x != 0 && nav?.adjust != null)
                nav.adjust(d.x);
            else if (at != null && d != Vector2Int.zero && Toward(at, d) is VisualElement to)
            {
                Focus(to);
                Sfx.Play("hover", .35f);
            }
            if (Mathf.Abs(In.Reel) > .2f && layer.Q<ScrollView>() is ScrollView sv)
                sv.scrollOffset -= new Vector2(0, In.Reel * 1500 * Time.unscaledDeltaTime);
            nav = at?.userData as Nav;
            if (In.Submit)
                nav?.act?.Invoke();
            else if (In.Many)
                nav?.many?.Invoke();
            else if (In.All && allAction != null)
                allAction();
            else if (In.Back)
                Back();
            else if (In.Page != 0)
                Page(In.Page);
            else if (In.Category != 0)
                Category(In.Category);
            Ring();
        }
        void Ring()
        {
            if (ring == null) ring = root.E("ring");
            bool on = In.PadOrKeys && at != null && at.panel != null && Usable(at);
            float dt = Time.unscaledDeltaTime, o = Mathf.MoveTowards(ring.style.opacity.value, on ? 1 : 0, dt * 9);
            ring.style.opacity = o;
            if (!on) return;
            var r = root.WorldToLocal(at.worldBound);
            float k = ringAt.width < 1 || o < .2f ? 1 : 1 - Mathf.Exp(-dt * 26),
                  m = (at.ClassListContains("set") ? 0 : 7) + Mathf.Sin(Time.unscaledTime * 5) * 1.2f;
            ringAt = new Rect(Vector2.Lerp(ringAt.position, r.position, k), Vector2.Lerp(ringAt.size, r.size, k));
            ring.style.left = ringAt.x - m;
            ring.style.top = ringAt.y - m;
            ring.style.width = ringAt.width + m * 2;
            ring.style.height = ringAt.height + m * 2;
        }
        /// The line at the bottom that says which controller button does what on this screen.
        void Hints()
        {
            hints ??= root.E("hints");
            string k = In.Device == Device.Pad ? screen : null;
            bool card = at?.ClassListContains("card") == true, node = at?.ClassListContains("node") == true;
            string key = k == null ? null : card ? k + "-card" : node ? k + "-node" : k;
            if (key == hintsFor) return;
            hintsFor = key;
            hints.Clear();
            hints.Show(k != null);
            if (k == null) return;
            void H(string b, string t)
            {
                hints.L(In.PadSay(b), "pic");
                hints.L(t, "h");
            }
            bool shop = k == "shop", kn = k == "knacks";
            H("[OK]", card ? "Buy" : node ? "Learn" : "Select");
            if (k == "ledger") H("[SCROLL]", "Scroll");
            if (card || node) H("[MANY]", card ? "Buy max" : "Learn max");
            if (shop) H("[ALL]", "Buy everything");
            if (shop || kn || k == "ledger")
            {
                H("[CAT]", "Category");
                H("[PAGE]", "Page");
            }
            if (k == "settings") H("[ADJUST]", "Change");
            if (k != "menu" && k != "credits") H("[BACK]", k == "pause" ? "Resume" : "Back");
            ring?.BringToFront();
            hints.BringToFront();
            flash.BringToFront();
        }
    }
}
