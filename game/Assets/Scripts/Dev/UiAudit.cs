using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.UIElements;

namespace BB
{
    /// Dev only: opens every menu and tab at several interface sizes and reports text that's cut off, elements that
    /// spill out of their panel, and things drawn on top of each other. `BB.Ui.Audit()` in play mode; the report goes to
    /// build/playtest/ui_audit.txt and AuditDone turns true.
    public partial class Ui
    {
        public static bool AuditDone;
        static readonly string[] AuditScreens = { "title", "pause", "guide", "settings", "marge", "dex", "finch", "juni", "mayor", "pike", "pebble", "lift", "book", "ending", "credits", null };

        public static void Audit(params float[] scales)
        {
            if (!I) return;
            AuditDone = false;
            I.StartCoroutine(I.AuditRun(scales.Length > 0 ? scales : new[] { .75f, 1f, 1.4f }));
        }

        IEnumerator AuditRun(float[] scales)
        {
            var report = new StringBuilder();
            float keepScale = Settings.Ui;
            int issues = 0;
            report.AppendLine($"screen {Screen.width}x{Screen.height}");
            foreach (var sc in scales)
            {
                Settings.Ui = sc;
                yield return null;
                foreach (var s in AuditScreens)
                {
                    if (s == null) { Close(); HideHud = false; }
                    else Show(s);
                    yield return null; yield return null;
                    var ids = s == null ? new List<string> { null } : layer.Query<VisualElement>().ToList().Where(e => e.name != null && e.name.StartsWith("tab-")).Select(e => e.name.Substring(4)).ToList();
                    if (ids.Count == 0) ids.Add(null);
                    foreach (var id in ids)
                    {
                        if (id != null) { tab = id; tabs[screen] = id; Build(); yield return null; yield return null; }
                        var where = $"[ui {sc:0.##}] {s ?? "hud"}{(id != null ? "/" + id : "")}";
                        foreach (var line in AuditTree(s == null ? hud : layer)) { report.AppendLine(where + ": " + line); issues++; }
                    }
                }
            }
            Settings.Ui = keepScale;
            Close();
            report.Insert(0, $"{issues} issues\n");
            var dir = Path.GetFullPath(Path.Combine(Application.dataPath, "../../build/playtest"));
            Directory.CreateDirectory(dir);
            File.WriteAllText(Path.Combine(dir, "ui_audit.txt"), report.ToString());
            AuditDone = true;
        }

        static bool Shown(VisualElement e)
        {
            for (var x = e; x != null; x = x.parent)
                if (x.resolvedStyle.display == DisplayStyle.None || x.resolvedStyle.visibility == Visibility.Hidden || x.resolvedStyle.opacity < .05f) return false;
            return e.worldBound.width > 0.5f && e.worldBound.height > 0.5f;
        }

        static string Trail(VisualElement e)
        {
            var parts = new List<string>();
            for (var x = e; x != null && parts.Count < 5; x = x.parent)
            {
                var c = string.Join(".", x.GetClasses().Where(k => !k.StartsWith("unity-")).Take(2));
                parts.Add(c.Length > 0 ? c : x.GetType().Name);
            }
            parts.Reverse();
            string t = e is Label l ? $" \"{(l.text.Length > 40 ? l.text.Substring(0, 40) + "…" : l.text)}\"" : "";
            return string.Join(">", parts) + t;
        }

        static IEnumerable<string> AuditTree(VisualElement root)
        {
            var all = root.Query<VisualElement>().ToList().Where(Shown).ToList();
            // where each element can be seen: the panel it sits in, cut down to any scroll view's window
            Rect Clip(VisualElement e)
            {
                var r = new Rect(0, 0, Screen.width, Screen.height);
                r = e.panel != null ? e.panel.visualTree.worldBound : r;
                for (var x = e.parent; x != null; x = x.parent)
                    if (x is ScrollView sv) { r = Intersect(r, sv.contentViewport.worldBound); }
                return r;
            }

            // 1) text that doesn't fit its box
            foreach (var l in all.OfType<Label>())
            {
                if (string.IsNullOrEmpty(l.text) || !Visible(l, Clip(l))) continue;
                var cr = l.contentRect;
                bool wrap = l.resolvedStyle.whiteSpace != WhiteSpace.NoWrap;
                var m = wrap ? l.MeasureTextSize(l.text, cr.width + 2, VisualElement.MeasureMode.Exactly, 0, VisualElement.MeasureMode.Undefined)
                             : l.MeasureTextSize(l.text, 0, VisualElement.MeasureMode.Undefined, 0, VisualElement.MeasureMode.Undefined);
                if (!wrap && m.x > cr.width + 2) yield return $"text cut off ({m.x:0} > {cr.width:0}px wide): {Trail(l)}";
                else if (wrap && m.y > cr.height + 3) yield return $"wrapped text cut off ({m.y:0} > {cr.height:0}px tall): {Trail(l)}";
            }

            // 1b) characters the label's font can't draw (they vanish silently)
            foreach (var l in all.OfType<Label>())
            {
                if (string.IsNullOrEmpty(l.text) || l.enableRichText && l.text.Contains("<sprite")) continue;
                var fa = l.resolvedStyle.unityFontDefinition.fontAsset;
                if (fa == null) continue;
                foreach (char ch in l.text)
                    if (ch > 127 && !char.IsSurrogate(ch) && !fa.HasCharacter(ch, true, true)) { yield return $"missing glyph '{ch}' (U+{(int)ch:X4}) in {fa.name}: {Trail(l)}"; break; }
            }

            // 2) spilling out of the panel or off the screen sideways
            var screenR = root.panel.visualTree.worldBound;
            foreach (var e in all)
            {
                var b = e.worldBound;
                if (b.xMin < screenR.xMin - 1 || b.xMax > screenR.xMax + 1 || (b.yMax > screenR.yMax + 1 && !InScroll(e)) || b.yMin < screenR.yMin - 1)
                    if (!(e.parent != null && OffscreenOk(e))) yield return $"off screen {Fmt(b)}: {Trail(e)}";
                var panel = Ancestor(e, "panel");
                if (panel != null && panel != e)
                {
                    var p = panel.worldBound;
                    if (b.xMin < p.xMin - 1 || b.xMax > p.xMax + 1 || (!InScroll(e) && (b.yMin < p.yMin - 1 || b.yMax > p.yMax + 1)))
                        yield return $"outside its panel {Fmt(b)} vs {Fmt(p)}: {Trail(e)}";
                }
            }

            // 3) text drawn over other text
            var labels = all.OfType<Label>().Where(l => !string.IsNullOrEmpty(l.text) && Visible(l, Clip(l))).ToList();
            for (int i = 0; i < labels.Count; i++)
                for (int j = i + 1; j < labels.Count; j++)
                {
                    var a = TextRect(labels[i]); var c = TextRect(labels[j]);
                    var x = Intersect(a, c);
                    if (x.width > 3 && x.height > 3) yield return $"text overlaps: {Trail(labels[i])}  ×  {Trail(labels[j])}";
                }
        }

        // the part of a label the glyphs actually cover (a wide label with short text doesn't overlap its neighbour)
        static Rect TextRect(Label l)
        {
            var b = l.worldBound;
            var cr = l.contentRect;
            bool wrap = l.resolvedStyle.whiteSpace != WhiteSpace.NoWrap;
            var m = l.MeasureTextSize(l.text, wrap ? cr.width + 2 : 0, wrap ? VisualElement.MeasureMode.Exactly : VisualElement.MeasureMode.Undefined, 0, VisualElement.MeasureMode.Undefined);
            float w = Mathf.Min(m.x, cr.width), h = Mathf.Min(m.y, cr.height);
            float x0 = b.x + l.resolvedStyle.paddingLeft + l.resolvedStyle.borderLeftWidth;
            var align = l.resolvedStyle.unityTextAlign;
            if (align is TextAnchor.UpperCenter or TextAnchor.MiddleCenter or TextAnchor.LowerCenter) x0 += (cr.width - w) / 2;
            if (align is TextAnchor.UpperRight or TextAnchor.MiddleRight or TextAnchor.LowerRight) x0 += cr.width - w;
            float y0 = b.y + l.resolvedStyle.paddingTop + l.resolvedStyle.borderTopWidth;
            if (align is TextAnchor.MiddleLeft or TextAnchor.MiddleCenter or TextAnchor.MiddleRight) y0 += (cr.height - h) / 2;
            if (align is TextAnchor.LowerLeft or TextAnchor.LowerCenter or TextAnchor.LowerRight) y0 += cr.height - h;
            return new Rect(x0, y0, w, h);
        }

        static bool Visible(VisualElement e, Rect clip) { var r = Intersect(e.worldBound, clip); return r.width > 2 && r.height > 2; }
        static bool InScroll(VisualElement e) { for (var x = e.parent; x != null; x = x.parent) if (x is ScrollView) return true; return false; }
        static bool OffscreenOk(VisualElement e) => e.ClassListContains("toast") || e.ClassListContains("out") || Ancestor(e, "toasts") != null || e.ClassListContains("topshade") || e.ClassListContains("titleshade");
        static VisualElement Ancestor(VisualElement e, string cls) { for (var x = e; x != null; x = x.parent) if (x.ClassListContains(cls)) return x; return null; }
        static Rect Intersect(Rect a, Rect b)
        {
            float x0 = Mathf.Max(a.xMin, b.xMin), y0 = Mathf.Max(a.yMin, b.yMin), x1 = Mathf.Min(a.xMax, b.xMax), y1 = Mathf.Min(a.yMax, b.yMax);
            return x1 > x0 && y1 > y0 ? new Rect(x0, y0, x1 - x0, y1 - y0) : Rect.zero;
        }
        static string Fmt(Rect r) => $"({r.x:0},{r.y:0} {r.width:0}x{r.height:0})";
    }
}
