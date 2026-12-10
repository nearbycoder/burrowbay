using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace BB
{
    /// The heads-up display, dialogue, discovery cards and pop-ups. Menus live in Menus.cs.
    [DefaultExecutionOrder(-90)]
    public partial class Ui : MonoBehaviour
    {
        public static Ui I;
        public UIDocument doc;
        VisualElement root, hud, layer, flash, fade, toasts, card, banner, talk, tipbox, pops, radar, cross, digbar, digbarF, promptBox, hotbar;
        Label cardGo;
        Device goDevice = (Device)(-1);
        Label cash, lvlT, museumT, depthM, depthS, talkN, talkT, talkGo, promptT, banA, banB, cardK, cardT, cardD, tipT, headT, headS;
        VisualElement xpF, depthF, face, cardPic, headIc, lvlBox;
        readonly Dictionary<string, (VisualElement e, VisualElement f, Label n)> meters = new Dictionary<string, (VisualElement, VisualElement, Label)>();
        readonly List<VisualElement> blips = new List<VisualElement>();
        double shownCash;
        string screen;

        public VisualElement HudRoot => hud;
        /// The hotbar slot under a point on the panel (for touch), or -1.
        public static int SlotAt(Vector2 panelPoint)
        {
            if (!I) return -1;
            for (int i = 0; i < I.hotbar.childCount; i++)
                if (I.hotbar[i].worldBound.Contains(panelPoint)) return i;
            return -1;
        }
        public static bool Open => I && I.screen != null;
        public static bool ShopOpen => I && I.screen != null && I.screen != "pause" && I.screen != "title" && I.screen != "book" && I.screen != "settings";

        void Awake()
        {
            I = this;
            if (!doc) doc = GetComponent<UIDocument>();
            // a copy, so the interface-size setting never writes into the project's asset
            if (doc.panelSettings) { doc.panelSettings = Instantiate(doc.panelSettings); doc.panelSettings.scale = Settings.Ui; }
            root = doc.rootVisualElement;
            var ss = Resources.Load<StyleSheet>("UI/Main");
            if (ss) root.styleSheets.Add(ss);
            root.Cls("root");
            root.pickingMode = PickingMode.Ignore;
            BuildHud();
            layer = root.E("layer hide", true);
            pops = root.E("pops");
            flash = root.E("flash");
            fade = root.E("fade");
            Talk.LineStarted += OnLine;
            Talk.Ended += OnTalkEnded;
            Game.Changed += OnChanged;
            Game.MoneyTicked += OnMoneyTicked;
        }
        void OnChanged() => dirty = true;
        void OnMoneyTicked() => moneyDirty = true;
        bool moneyDirty;

        void OnDestroy() { Talk.LineStarted -= OnLine; Talk.Ended -= OnTalkEnded; Game.Changed -= OnChanged; Game.MoneyTicked -= OnMoneyTicked; }
        bool onPhone;
        void OnTalkEnded() { if (onPhone) Sfx.Play("phone_hangup", null, .45f); onPhone = false; }

        // ---------------------------------------------------------------- building the HUD
        void BuildHud()
        {
            hud = root.E("hud");
            hud.E("topshade");
            hud.E("footshade");
            cross = hud.E("cross");
            radar = hud.E("radar");
            for (int i = 0; i < 8; i++) { var b = radar.E("blip"); b.Show(false); blips.Add(b); }
            var db = hud.Bar("digbar"); digbar = db.r; digbarF = db.f;

            var tl = hud.E("tl");
            var w = tl.E("wallet");
            cash = w.L("$0", "cash h");
            var lr = w.E("row");
            lvlBox = lr.E("lvl");
            lvlT = lvlBox.L("1", "h");
            xpF = lr.Bar("xp").f;
            museumT = tl.L("", "museum");

            var dbx = hud.E("depthbox");
            var d = dbx.E("depth");
            depthM = d.L("0 m", "m h outline");
            depthS = d.L("THE BEACH", "s");
            depthF = d.Bar("rule").f;

            var tr = hud.E("tr");
            var mt = tr.E("meters");
            Meter(mt, "pack", "gear_pack", "PACK");
            Meter(mt, "hp", "gear_hull", "HEALTH");
            Meter(mt, "heat", "gear_coolant", "HEAT");
            Meter(mt, "fuel", "gear_jetpack", "JETPACK");
            toasts = tr.E("toasts");
            fpsT = hud.L("", "fps outline");

            tipbox = hud.E("tipbox");
            tipT = tipbox.L("", "");

            var bl = hud.E("bl");
            var hc = bl.E("headchip row");
            headIc = hc.Ic("head_trowel");
            var hcol = hc.E("col");
            headT = hcol.L("Trowel", "h");
            headS = hcol.L("", "tiny");

            hotbar = hud.E("hotbar");
            promptBox = hud.E("prompt");
            promptT = promptBox.L("", "h");
            promptBox.Show(false);

            banner = root.E("banner");
            banA = banner.L("", "a outline");
            banB = banner.L("", "b outline");

            talk = root.E("talk");
            face = talk.E("face");
            var sp = talk.E("speech");
            talkN = sp.L("", "n h");
            talkT = sp.L("", "t");
            talkGo = sp.L("", "go");

            card = root.E("card");
            cardK = card.L("", "k h");
            cardPic = card.E("pic");
            cardT = card.L("", "t");
            cardD = card.L("", "d");
            cardGo = card.L("", "go");
        }

        Label fpsT;
        float fpsAcc, fpsShow; int fpsN;
        void Fps()
        {
            bool on = Gfx.ShowFps;
            fpsT.Show(on);
            if (!on) return;
            fpsAcc += Time.unscaledDeltaTime; fpsN++;
            if ((fpsShow -= Time.unscaledDeltaTime) > 0) return;
            fpsShow = .5f;
            float ms = fpsAcc / Mathf.Max(1, fpsN) * 1000;
            fpsT.Set($"{1000 / Mathf.Max(.01f, ms):0} fps  ·  {ms:0.0} ms");
            fpsAcc = 0; fpsN = 0;
        }

        // icon, then a caption and the number over the bar: the gear icons alone didn't say what was running low
        void Meter(VisualElement p, string id, string icon, string caption)
        {
            var m = p.E("meter " + id);
            m.Ic(icon);
            var c = m.E("col grow");
            var top = c.E("mtop");
            top.L(caption, "cap");
            var n = top.L("", "n");
            var b = c.Bar();
            meters[id] = (m, b.f, n);
        }

        // ---------------------------------------------------------------- every frame
        bool dirty = true;
        float toastT, cardT2, bannerT, tipLeft, pingT;
        readonly Queue<(string t, string icon, string cls)> toastQ = new Queue<(string, string, string)>();
        readonly Queue<(string k, string t, string d, string icon, Color c)> cardQ = new Queue<(string, string, string, string, Color)>();
        bool cardOn;
        int slot;
        public static string Selected => I && I.owned.Count > 0 ? I.owned[Mathf.Clamp(I.slot, 0, I.owned.Count - 1)] : null;
        readonly List<string> owned = new List<string>();

        void LateUpdate()
        {
            var g = Game.I;
            var S = Game.S;
            if (g == null || S == null) return;
            bool play = g.Playing;
            hud.Show(play && screen == null && !HideHud);
            In.Menu = screen != null;
            if (In.Device != goDevice)
            {
                // "press to go on" in the words of whatever you're holding
                goDevice = In.Device;
                string next = goDevice == Device.Keys ? "E / click" : goDevice == Device.Touch ? "Tap" : In.Say("[NEXT]");
                talkGo.Set(next + " to skip");
                cardGo.Set(next + " to continue");
                hotbarKey = 0;
            }
            In.Scene = Talk.I && Talk.I.Blocking;
            if (screen != null) { Navigate(); Hints(); }
            else if (ring != null || hints != null) { at = null; Ring(); Hints(); }   // menu closed: let the ring fade and the hints go

            // cards and talk can be skipped with the same press
            if (cardOn && cardT2 < Time.unscaledTime - .4f && (In.Next || Time.unscaledTime - cardT2 > 6)) CloseCard();
            else if (!cardOn && cardQ.Count > 0 && screen == null && bannerT < 2) ShowCard();   // let a new stratum's banner land first
            else if (!cardOn && Talk.I && Talk.I.Busy && screen == null && (In.Interact && Talk.I.Blocking || In.Next && Talk.I.Blocking)) Talk.Skip();
            Talking();

            // banner, tip, toasts
            if (bannerT > 0) { bannerT -= Time.unscaledDeltaTime; banner.On("on", bannerT > 0); }
            if (tipLeft > 0) { tipLeft -= Time.unscaledDeltaTime; tipbox.On("on", tipLeft > 0); }
            toastT -= Time.unscaledDeltaTime;
            if (toastQ.Count > 0 && toastT <= 0) ShowToast();
            Pops();
            Effects();
            float fl = Mathf.MoveTowards(flash.resolvedStyle.backgroundColor.a, 0, Time.unscaledDeltaTime * 1.6f);
            flash.style.backgroundColor = new Color(flashC.r, flashC.g, flashC.b, fl);
            Fading();

            if (g.Blur) g.Blur.active = screen != null && screen != "title" && Gfx.Get(Gfx.O.MenuBlur) > 0;
            if (doc.panelSettings && !Mathf.Approximately(doc.panelSettings.scale, Settings.Ui)) doc.panelSettings.scale = Settings.Ui;
            Fps();
            AudioListener.volume = Settings.MuteAway && !Application.isFocused && !Application.isEditor ? 0 : Settings.Master;

            if (!play) return;
            var p = g.P;
            float depth = p.Depth;
            // money ticks up
            shownCash = Math.Abs(S.money - shownCash) < 1 ? S.money : shownCash + (S.money - shownCash) * (1 - Math.Exp(-Time.unscaledDeltaTime * 9));
            if (shownCash != lastCash) { lastCash = shownCash; cash.Set("$" + Money(shownCash)); }
            // the rest of the HUD's text changes slowly: 15 times a second is plenty
            hudT -= Time.unscaledDeltaTime;
            if (hudT > 0) { digbar.Show(p.Digging && p.DigHit); digbarF.Frac(p.DigAmount); cross.On("hit", p.DigHit || Interact.Current != null); Hotbar(); Radar(); return; }
            hudT = 1 / 15f;
            lvlT.Set(S.level.ToString());
            xpF.Frac(S.xp / Content.XpFor(S.level));
            float mr = Stats.MuseumRate;
            museumT.Set(mr > 0 ? $"Museum  +${Money(mr)}/min" : "");
            museumT.Show(mr > 0);
            depthM.Set(depth < .5f ? "0 m" : $"{depth:0} m");
            var st = Content.At(depth);
            depthS.Set(depth < .5f ? (p.transform.position.z > 18 ? "BURROWBAY" : "LOT 9") : st.name.ToUpperInvariant());
            depthF.Frac(depth / 1000f);

            // meters
            // the numbers are only formatted when they change: four new strings a frame added up
            int cap = Stats.Pack;
            if (M("pack", S.pack.Count / (float)Mathf.Max(1, cap), S.pack.Count * 10000 + cap, S.pack.Count >= cap)) meters["pack"].n.text = $"{S.pack.Count}/{cap}";
            float hpMax = Stats.Hp(depth);
            int hpN = Mathf.CeilToInt(p.hp);
            if (M("hp", p.hp / hpMax, hpN, p.hp < hpMax * .3f)) meters["hp"].n.text = hpN.ToString();
            float hm = Stats.HeatMax;
            meters["heat"].e.Show(p.heat > 1 || depth > 250);
            int heatN = Mathf.RoundToInt(p.heat / hm * 100);
            if (M("heat", p.heat / hm, heatN, p.heat > hm * .75f)) meters["heat"].n.text = heatN + "%";
            meters["fuel"].e.Show(Stats.Jetpack);
            int fuelN = Mathf.RoundToInt(p.fuel * 10);
            if (M("fuel", p.fuel / Mathf.Max(.01f, Stats.Fuel), fuelN, p.fuel < 1)) meters["fuel"].n.text = (fuelN / 10f).ToString("0.0") + "s";

            // crosshair and dig bar
            cross.On("hit", p.DigHit || Interact.Current != null);
            digbar.Show(p.Digging && p.DigHit);
            digbarF.Frac(p.DigAmount);

            // the tool
            var h = Stats.Head;
            headIc.SetIcon("head_" + h.id);
            headT.Set(h.name);
            headS.Set($"SIZE {S.HeadSize(h.id)}  SPEED {S.HeadSpeed(h.id)}");

            Hotbar();
            Radar();
            var spot = Interact.Current;
            promptBox.Show(spot != null && !Talk.I.Blocking);
            if (spot != null) promptT.Set(In.Say("[USE] ") + spot.Label());
        }

        readonly Dictionary<string, int> meterKey = new Dictionary<string, int>();
        /// Moves the bar; true when the number shown has changed and needs new text.
        bool M(string id, float frac, int key, bool warn)
        {
            var m = meters[id];
            m.f.Frac(frac);
            m.e.On("warn", warn);
            if (meterKey.TryGetValue(id, out int k) && k == key) return false;
            meterKey[id] = key;
            return true;
        }

        // ---------------------------------------------------------------- hotbar: consumables
        int hotbarKey = -1;
        float radarT;
        readonly List<Node> radarNodes = new List<Node>();
        double lastCash = -1;
        float hudT;
        void Hotbar()
        {
            var S = Game.S;
            owned.Clear();
            foreach (var it in Content.Items) if (S.Items(it.id) > 0) owned.Add(it.id);
            int pick = In.Slot;
            if (pick >= 0 && pick < owned.Count) { slot = pick; Sfx.Play("ui_tab", null, .4f); }
            int cy = In.Cycle;
            if (cy != 0 && owned.Count > 0) { slot = (slot + cy + owned.Count) % owned.Count; Sfx.Play("ui_tab", null, .4f); }
            slot = Mathf.Clamp(slot, 0, Mathf.Max(0, owned.Count - 1));
            int key = slot * 7 + (int)In.Device;
            foreach (var o in owned) key = key * 31 + o.GetHashCode() * 7 + S.Items(o);
            if (key == hotbarKey) return;
            hotbarKey = key;
            hotbar.Clear();
            for (int i = 0; i < owned.Count; i++)
            {
                var it = Content.ItemOf(owned[i]);
                var s = hotbar.E("slot" + (i == slot ? " on" : ""));
                s.Ic("item_" + it.id);
                s.L(S.Items(it.id).ToString(), "n h outline");
                if (i < 10 && In.Device == Device.Keys) s.L(((i + 1) % 10).ToString(), "k");
                s.L(In.Say(it.name + "  [SIG]"), "nm outline");
            }
        }

        // ---------------------------------------------------------------- the ore radar
        void Radar()
        {
            var g = Game.I;
            var cam = g.Cam.transform;
            // the scan walks thousands of chunks, so it runs 8 times a second; the blips still move every frame
            radarT -= Time.unscaledDeltaTime;
            if (radarT <= 0 && Finds.I)
            {
                radarT = .125f;
                radarNodes.Clear();
                radarNodes.AddRange(Finds.I.Around(cam.position, Mathf.Max(Stats.Radar, g.SonarT > 0 ? 30 : 0), Stats.RelicRadar, Stats.ChestRadar, blips.Count));
            }
            for (int i = radarNodes.Count - 1; i >= 0; i--) if (Game.S.Taken(radarNodes[i].id)) radarNodes.RemoveAt(i);
            var near = Finds.I ? radarNodes : null;
            float closest = 999;
            for (int i = 0; i < blips.Count; i++)
            {
                var b = blips[i];
                if (near == null || i >= near.Count || g.P.Depth < 1) { b.Show(false); continue; }
                var n = near[i];
                var v = cam.InverseTransformDirection((Vector3)n.p - cam.position);
                float dist = v.magnitude;
                closest = Mathf.Min(closest, dist);
                var dir = new Vector2(v.x, v.y);
                if (dir.sqrMagnitude < .0001f) dir = Vector2.up;
                float ang = Mathf.Atan2(dir.x, dir.y);
                float rr = 85 * (v.z < 0 ? 1 : Mathf.Clamp01(dir.magnitude / Mathf.Max(.5f, v.z) * 1.6f));
                rr = Mathf.Max(rr, 30);
                b.Show(true);
                b.style.left = 85 + Mathf.Sin(ang) * rr;
                b.style.top = 85 - Mathf.Cos(ang) * rr;
                float k = 1 - Mathf.Clamp01(dist / Mathf.Max(6, Stats.Radar));
                b.style.opacity = .35f + k * .65f;
                float sz = 12 + k * 14;
                b.style.width = b.style.height = sz;
                b.style.marginLeft = b.style.marginTop = -sz / 2;
                b.style.borderTopLeftRadius = b.style.borderTopRightRadius = b.style.borderBottomLeftRadius = b.style.borderBottomRightRadius = sz / 2;
                b.On("relic", n.kind == Kind.Relic || n.kind == Kind.Journal || n.kind == Kind.Shard);
                b.On("chest", n.kind == Kind.Chest || n.kind == Kind.Bank);
                if (n.kind == Kind.Ore) b.style.borderTopColor = b.style.borderBottomColor = b.style.borderLeftColor = b.style.borderRightColor = Content.Ores[n.ore].tint;
                else b.style.borderTopColor = b.style.borderBottomColor = b.style.borderLeftColor = b.style.borderRightColor = StyleKeyword.Null;
            }
            pingT -= Time.deltaTime;
            if (closest < 900 && pingT <= 0)
            {
                pingT = Mathf.Lerp(.35f, 1.6f, closest / Mathf.Max(6, Stats.Radar));
                Sfx.Play(closest < 4 ? "radar_ping_near" : "radar_ping_far", null, .18f);
            }
        }

        // ---------------------------------------------------------------- talking
        Talk.Line shown;
        void OnLine(Talk.Line l)
        {
            shown = l;
            talkN.Set(Talk.NameOf(l.who));
            face.style.backgroundImage = Portrait(l.who, l.mood);
            bool phone = Game.I && Game.I.P && Game.I.P.Depth > 3 && l.who != "nana" && l.who != "hum" && l.who != "pebble";
            talk.On("phone", phone);
            onPhone = phone;
            if (phone) talkN.Set(Talk.NameOf(l.who) + "  (Conch-Phone)");
        }
        void Talking()
        {
            var l = Talk.Current;
            bool on = l != null && (screen == null || ShopOpen);
            talk.On("on", on);
            hotbar.On("hush", on);   // the slot name would peek out under the speaker's portrait
            if (l == null) return;
            // type the line out
            string text = l.text;
            // strip performance tags like [laughs]
            text = System.Text.RegularExpressions.Regex.Replace(text, @"\[[a-z ]+\]\s*", "");
            int n = Mathf.Clamp(Mathf.CeilToInt(text.Length * Mathf.Min(1, Talk.Progress * 2.2f + .05f)), 0, text.Length);
            talkT.Set(text.Substring(0, n));
            talkGo.Show(Talk.I.Blocking);
        }
        static readonly Dictionary<string, Texture2D> faces = new Dictionary<string, Texture2D>();
        public static Texture2D Portrait(string who, string mood)
        {
            string k = who + "_" + (string.IsNullOrEmpty(mood) ? "neutral" : mood);
            if (faces.TryGetValue(k, out var t)) return t;
            t = Resources.Load<Texture2D>("Portraits/" + k) ?? Resources.Load<Texture2D>("Portraits/" + who + "_neutral");
            return faces[k] = t;
        }

        // ---------------------------------------------------------------- toasts, banners, cards, tips
        public static void Toast(string text, string icon = null, string cls = null)
        {
            if (!I) return;
            I.toastQ.Enqueue((text, icon, cls));
        }
        void ShowToast()
        {
            var (t, icon, cls) = toastQ.Dequeue();
            toastT = .35f;
            // the same kind of news again replaces the old toast instead of stacking up
            string key = (icon ?? "") + "|" + (t.Length > 12 ? t.Substring(0, 12) : t);
            for (int i = toasts.childCount - 1; i >= 0; i--)
                if (toasts[i].userData as string == key) toasts.RemoveAt(i);
            var e = toasts.E("toast out " + (cls ?? ""));
            e.userData = key;
            if (icon != null && X.Tex(icon)) e.Ic(icon);
            e.L(In.Say(t), "t");
            e.schedule.Execute(() => e.RemoveFromClassList("out")).StartingIn(20);
            e.schedule.Execute(() => e.AddToClassList("out")).StartingIn(4200);
            e.schedule.Execute(() => e.RemoveFromHierarchy()).StartingIn(4700);
            while (toasts.childCount > 5) toasts.RemoveAt(0);
        }

        public static void Banner(string a, string b, Color c)
        {
            if (!I) return;
            I.banA.Set(a);
            I.banA.style.color = Color.Lerp(c, Color.white, .35f);
            I.banB.Set(b);
            I.bannerT = 4;
        }

        public static void Tip(string text)
        {
            if (!I) return;
            I.tipT.Set(In.Say(text));
            I.tipLeft = 9;
        }

        public static void Discover(string kicker, string title, string body, string icon, Color c)
        {
            if (!I) return;
            I.cardQ.Enqueue((kicker, title, body, icon, c));
        }
        void ShowCard()
        {
            var (k, t, d, icon, c) = cardQ.Dequeue();
            cardOn = true;
            cardT2 = Time.unscaledTime;
            cardK.Set(k.ToUpperInvariant());
            cardT.Set(t);
            cardD.Set(In.Say(d));
            cardPic.style.backgroundImage = X.Tex(icon);
            card.style.borderTopColor = card.style.borderBottomColor = card.style.borderLeftColor = card.style.borderRightColor = c;
            cardK.style.color = c;
            card.On("on", true);
            Sfx.Play("ui_open", null, .6f);
        }
        void CloseCard()
        {
            cardOn = false;
            card.On("on", false);
        }

        public static void LevelUp(int level)
        {
            if (!I) return;
            I.lvlBox.On("pop", true);
            I.lvlBox.schedule.Execute(() => I.lvlBox.On("pop", false)).StartingIn(400);
            Toast($"Level {level}!  +1 knack point to spend: [SHOP] Field Book", "levelup");
            Music.Sting("sting_levelup");
        }

        // ---------------------------------------------------------------- world pop-ups
        class PopL { public Label l; public Vector3 w; public float t; }
        readonly List<PopL> popL = new List<PopL>();
        public static void Pop(Vector3 world, string text, Color c)
        {
            if (!I) return;
            var l = I.pops.L(text, "popl");
            l.style.color = c;
            I.popL.Add(new PopL { l = l, w = world, t = 0 });
        }
        void Pops()
        {
            var cam = Game.I ? Game.I.Cam : null;
            for (int i = popL.Count - 1; i >= 0; i--)
            {
                var p = popL[i];
                p.t += Time.deltaTime;
                if (p.t > 1.6f || cam == null) { p.l.RemoveFromHierarchy(); popL.RemoveAt(i); continue; }
                var sp = cam.WorldToViewportPoint(p.w + Vector3.up * p.t * .8f);
                if (sp.z < 0) { p.l.style.opacity = 0; continue; }
                var size = root.layout.size;
                p.l.style.left = sp.x * size.x - 60;
                p.l.style.top = (1 - sp.y) * size.y - 20;
                p.l.style.opacity = 1 - Mathf.Clamp01((p.t - 1.1f) / .5f);
            }
        }

        // a menu purchase: the price floats up off the button and a few sparks burst from it
        class Fx { public VisualElement e; public Vector2 p, v; public float t, life; public bool spark; }
        readonly List<Fx> fx = new List<Fx>();
        public static void Bought(VisualElement from, string text, Color c)
        {
            if (!I || from == null || from.panel == null) return;
            var r = from.worldBound;
            var l = I.pops.L(text, "uipop");
            l.style.color = c;
            I.fx.Add(new Fx { e = l, p = new Vector2(r.center.x - 100, r.yMin - 18), v = new Vector2(0, -70), life = 1.1f });
            for (int i = 0; i < 10; i++)
            {
                float a = (i / 10f + UnityEngine.Random.value * .08f) * Mathf.PI * 2;
                var s = I.pops.E("spark" + (i % 3 == 0 ? " mint" : ""));
                var dir = new Vector2(Mathf.Cos(a), Mathf.Sin(a) * .6f);
                I.fx.Add(new Fx { e = s, p = r.center + new Vector2(dir.x * r.width * .3f, dir.y * r.height * .4f), v = dir * UnityEngine.Random.Range(220, 380), life = .55f + UnityEngine.Random.value * .2f, spark = true });
            }
        }
        void Effects()
        {
            float dt = Time.unscaledDeltaTime;
            for (int i = fx.Count - 1; i >= 0; i--)
            {
                var f = fx[i];
                f.t += dt;
                if (f.t >= f.life) { f.e.RemoveFromHierarchy(); fx.RemoveAt(i); continue; }
                f.p += f.v * dt;
                if (f.spark) { f.v *= Mathf.Exp(-dt * 5); f.v.y += 500 * dt; }
                f.e.style.left = f.p.x; f.e.style.top = f.p.y;
                float k = f.t / f.life;
                f.e.style.opacity = f.spark ? 1 - k * k : 1 - Mathf.Clamp01((k - .55f) / .45f);
                if (f.spark) f.e.style.scale = new Scale(Vector3.one * (1 - k * .6f));
            }
        }

        // ---------------------------------------------------------------- flash and fade
        Color flashC;
        public static void Flash(Color c)
        {
            if (!I) return;
            I.flashC = c;
            I.flash.style.backgroundColor = c;
        }
        Action fadeMid;
        float fadeT = -1;
        public static void Fade(Action mid)
        {
            if (!I) { mid(); return; }
            I.fadeMid = mid;
            I.fadeT = 0;
        }
        void Fading()
        {
            if (fadeT < 0) return;
            fadeT += Time.unscaledDeltaTime;
            float a = fadeT < .45f ? fadeT / .45f : fadeT < .75f ? 1 : 1 - (fadeT - .75f) / .5f;
            fade.style.opacity = Mathf.Clamp01(a);
            if (fadeT >= .45f && fadeMid != null) { var m = fadeMid; fadeMid = null; m(); }
            if (fadeT > 1.25f) { fadeT = -1; fade.style.opacity = 0; }
        }

        public static bool HideHud;
        public static void Hud(bool on) { HideHud = !on; }

        // ---------------------------------------------------------------- numbers
        public static string Money(double v)
        {
            if (v < 0) return "-" + Money(-v);
            if (v < 10_000) return Math.Floor(v).ToString("#,0");
            if (v < 1_000_000) return (v / 1000).ToString(v < 100_000 ? "0.0" : "0") + "K";
            if (v < 1_000_000_000) return (v / 1_000_000).ToString(v < 10_000_000 ? "0.00" : "0.0") + "M";
            return (v / 1_000_000_000).ToString("0.00") + "B";
        }
        public static string Time2(double secs)
        {
            var t = TimeSpan.FromSeconds(Math.Max(0, secs));
            return t.TotalHours >= 1 ? $"{(int)t.TotalHours}h {t.Minutes}m" : t.TotalMinutes >= 1 ? $"{t.Minutes}m {t.Seconds:00}s" : $"{t.Seconds}s";
        }
    }
}
