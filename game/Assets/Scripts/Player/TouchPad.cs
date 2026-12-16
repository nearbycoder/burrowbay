using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.UIElements;
using TouchPhase = UnityEngine.InputSystem.TouchPhase;

namespace BB
{
    /// On-screen controls. The left thumb walks, the right thumb looks, and the buttons sit under the right thumb. Glowing things
    /// can simply be tapped.
    [DefaultExecutionOrder(-200)]
    public class TouchPad : MonoBehaviour
    {
        public static Vector2 Move, Look;
        public static bool Run;
        public static int Slot = -1;
        static readonly HashSet<string> held = new HashSet<string>(), down = new HashSet<string>();
        public static bool Held(string b) => held.Contains(b);
        public static bool Down(string b) => down.Contains(b);

        class Finger
        {
            public string on;
            public Vector2 from, last;
            public float t;
        }
        readonly Dictionary<int, Finger> fingers = new Dictionary<int, Finger>();
        readonly Dictionary<string, VisualElement> buttons = new Dictionary<string, VisualElement>();
        VisualElement pad, stick, knob;
        bool shown;

        void Build()
        {
            pad = Ui.I.HudRoot.E("fill touchpad");
            stick = pad.E("stick hide");
            knob = stick.E("knob");
            void B(string id, string icon, string cls = "")
            {
                var b = pad.E("tbtn t-" + id + " " + cls);
                b.Ic(icon);
                buttons[id] = b;
            }
            B("fire", "touch_dig", "big");
            B("jump", "touch_jump");
            B("use", "touch_use");
            B("alt", "touch_alt");
            B("crouch", "touch_crouch", "small");
            B("shop", "touch_shop", "small");
            B("pause", "touch_pause", "small");
        }
        void Update()
        {
            In.Track();   // runs before Game.Update, including on desktop
            down.Clear();
            Look = Vector2.zero;
            Slot = -1;
            var g = Game.I;
            bool on = In.Device == Device.Touch && g && g.Playing && !Ui.Open && !In.Blocked && !Ui.HideHud;
            if (on && pad == null) Build();
            if (pad != null && on != shown)
            {
                shown = on;
                pad.Show(on);
            }
            if (on)
            {
                buttons["use"].Show(Interact.Current != null);
                buttons["alt"].Show(Ui.Selected != null);
                if (Ui.Selected != null) buttons["alt"].Q(null, "icon")?.SetIcon("item_" + Ui.Selected);
            }
            var ts = Touchscreen.current;
            if (!on || ts == null)
            {
                fingers.Clear();
                held.Clear();
                Move = Vector2.zero;
                Run = false;
                stick?.Show(false);
                foreach (var b in buttons.Values) b.On("on", false);
                return;
            }
            foreach (TouchControl t in ts.touches)
            {
                var ph = t.phase.ReadValue();
                int id = t.touchId.ReadValue();
                Vector2 p = t.position.ReadValue();
                if (ph == TouchPhase.Began)
                    Begin(id, p);
                else if (ph == TouchPhase.Moved || ph == TouchPhase.Stationary)
                    Drag(id, p);
                else if (ph == TouchPhase.Ended || ph == TouchPhase.Canceled)
                    End(id, p, ph == TouchPhase.Ended);
            }
        }
        Vector2 ToPanel(Vector2 p) => RuntimePanelUtils.ScreenToPanel(pad.panel, new Vector2(p.x, Screen.height - p.y));
        static Rect Grow(Rect r, float m) => new Rect(r.x - m, r.y - m, r.width + m * 2, r.height + m * 2);
        static bool Seen(VisualElement e) => e.resolvedStyle.display != DisplayStyle.None;
        void Begin(int id, Vector2 p)
        {
            if (fingers.ContainsKey(id)) return;
            var f = fingers[id] = new Finger { from = p, last = p, t = Time.unscaledTime };
            var q = ToPanel(p);
            foreach (var b in buttons)
                if (Seen(b.Value) && Grow(b.Value.worldBound, 16).Contains(q))
                {
                    f.on = b.Key;
                    held.Add(b.Key);
                    down.Add(b.Key);
                    b.Value.On("on", true);
                    return;
                }
            int slot = Ui.SlotAt(q);
            if (slot >= 0) { f.on = "ui"; Slot = slot; return; }
            if (p.x < Screen.width * .42f)
            {
                f.on = "stick";
                stick.Show(true);
                stick.style.left = q.x - 95;
                stick.style.top = q.y - 95;
                knob.style.translate = new Translate(0, 0);
            }
            else
                f.on = "look";
        }
        void Drag(int id, Vector2 p)
        {
            if (!fingers.TryGetValue(id, out var f)) return;
            if (f.on == "stick")
            {
                var d = ToPanel(p) - ToPanel(f.from);
                var k = Vector2.ClampMagnitude(d, 84);
                knob.style.translate = new Translate(k.x, k.y);
                Move = new Vector2(k.x, -k.y) / 84;
                Run = d.magnitude > 108;
            }
            else if (f.on == "look" || f.on == "fire" || f.on == "alt")
                Look += (p - f.last) * (165f / Mathf.Max(Screen.height, 1)); // the thumb on a button can keep aiming
            f.last = p;
        }
        void End(int id, Vector2 p, bool clean)
        {
            if (!fingers.TryGetValue(id, out var f)) return;
            fingers.Remove(id);
            if (f.on == "stick")
            {
                Move = Vector2.zero;
                Run = false;
                stick.Show(false);
            }
            else if (f.on != null && buttons.TryGetValue(f.on, out var b))
            {
                held.Remove(f.on);
                b.On("on", false);
            }
        }
    }
}
