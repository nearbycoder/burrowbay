using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace BB
{
    /// Moving around any menu with a controller or the arrow keys. A ring glides to whatever is selected and a line at the
    /// bottom names the buttons.
    public partial class Ui
    {
        VisualElement at, ring, hints;
        Rect ringAt;
        string hintsFor, lastName;

        static bool Usable(VisualElement e) => e.enabledInHierarchy && e.resolvedStyle.display != DisplayStyle.None &&
                                               e.resolvedStyle.visibility == Visibility.Visible && e.worldBound.width > 0 && e.worldBound.height > 0;

        void Focus(VisualElement e)
        {
            at?.RemoveFromClassList("focus");
            at = e;
            if (e == null) return;
            lastName = e.name;
            e.AddToClassList("focus");
            for (var p = e.parent; p != null; p = p.parent)
                if (p is ScrollView v) { v.ScrollTo(e); break; }
            (e.userData as Nav)?.hover?.Invoke();
        }

        VisualElement First()
        {
            VisualElement first = null, on = null, keep = null;
            layer.Query(null, "nav").ForEach(e =>
            {
                if (!Usable(e) || e.ClassListContains("tab")) return;
                if (!string.IsNullOrEmpty(lastName) && e.name == lastName) keep = e;
                if (e.ClassListContains("first")) on ??= e;
                first ??= e;
            });
            return keep ?? on ?? first;
        }

        /// The button a push in this direction moves to.
        VisualElement Toward(VisualElement from, Vector2Int d)
        {
            Vector2 c = from.worldBound.center, dir = new Vector2(d.x, -d.y);
            VisualElement best = null;
            float score = 1e9f;
            layer.Query(null, "nav").ForEach(e =>
            {
                if (e == from || !Usable(e) || e.ClassListContains("tab")) return;
                var r = e.worldBound;
                var q = new Vector2(Mathf.Clamp(c.x, r.xMin, r.xMax), Mathf.Clamp(c.y, r.yMin, r.yMax));
                var v = (d.x != 0 ? new Vector2(r.center.x, q.y) : new Vector2(q.x, r.center.y)) - c;
                float ahead = Vector2.Dot(v, dir), side = Mathf.Abs(Vector2.Dot(v, new Vector2(dir.y, dir.x)));
                if (ahead < 6) return;
                float k = ahead + side * 2.6f;
                if (k < score) { score = k; best = e; }
            });
            return best;
        }

        void Navigate()
        {
            bool pad = In.PadOrKeys || In.Page != 0;
            if (!pad)
            {
                if (at != null) Focus(null);
                Ring();
                return;
            }
            if (at != null && (at.panel == null || !layer.Contains(at) || !Usable(at))) at = null;
            bool entering = at == null;
            if (entering) Focus(First());
            var d = entering ? Vector2Int.zero : In.Nav;
            var nav = at?.userData as Nav;
            if (d.x != 0 && nav?.adjust != null) nav.adjust(d.x);
            else if (at != null && d != Vector2Int.zero && Toward(at, d) is VisualElement to)
            {
                Focus(to);
                Sfx.Play("ui_hover", null, .35f);
            }
            if (Mathf.Abs(In.Reel) > .2f && layer.Q<ScrollView>() is ScrollView sv)
                sv.scrollOffset -= new Vector2(0, In.Reel * 1500 * Time.unscaledDeltaTime);
            nav = at?.userData as Nav;
            if (In.Submit) nav?.act?.Invoke();
            else if (In.Many) nav?.many?.Invoke();
            else if (In.All && allAction != null) allAction();
            else if (In.Back) Back();
            else if (In.Page != 0 || In.Category != 0) NextTab(In.Page != 0 ? In.Page : In.Category);
            Ring();
        }

        void NextTab(int dir)
        {
            var list = new List<VisualElement>();
            layer.Query(null, "tab").ForEach(list.Add);
            if (list.Count == 0) return;
            int i = list.FindIndex(e => e.ClassListContains("on"));
            var to = list[(i + dir + list.Count) % list.Count];
            (to.userData as Nav)?.act?.Invoke();
        }

        void Ring()
        {
            if (ring == null) ring = root.E("ring");
            bool on = In.PadOrKeys && at != null && at.panel != null && Usable(at);
            float dt = Time.unscaledDeltaTime, o = Mathf.MoveTowards(ring.style.opacity.value, on ? 1 : 0, dt * 9);
            ring.style.opacity = o;
            ring.BringToFront();
            if (!on) return;
            var r = root.WorldToLocal(at.worldBound);
            float k = ringAt.width < 1 || o < .2f ? 1 : 1 - Mathf.Exp(-dt * 26), m = 6 + Mathf.Sin(Time.unscaledTime * 5) * 1.2f;
            ringAt = new Rect(Vector2.Lerp(ringAt.position, r.position, k), Vector2.Lerp(ringAt.size, r.size, k));
            ring.style.left = ringAt.x - m;
            ring.style.top = ringAt.y - m;
            ring.style.width = ringAt.width + m * 2;
            ring.style.height = ringAt.height + m * 2;
        }

        /// The line at the bottom that says which controller button does what.
        void Hints()
        {
            hints ??= root.E("hints");
            string key = In.Device == Device.Pad ? screen : null;
            if (key == hintsFor) return;
            hintsFor = key;
            hints.Clear();
            hints.Show(key != null);
            if (key == null) return;
            void H(string b, string t) { hints.L(In.PadSay(b), "h"); hints.L(t); }
            H("[OK]", "Select");
            if (layer.Q(null, "tab") != null) H("[PAGE]", "Tabs");
            if (key == "settings") H("[ADJUST]", "Change");
            if (key != "title") H("[BACK]", "Back");
            hints.BringToFront();
        }
    }
}
