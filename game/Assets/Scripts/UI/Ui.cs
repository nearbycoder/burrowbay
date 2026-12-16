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
        VisualElement root, hud, depthBox, board, layer, flash, fade, toasts, card, cardBox, banner, talk, tipbox, pops, cross, digbar, digbarF, promptBox, hotbar;
        Device goDevice = (Device)(-1);
        Label cash, lvlT, museumT, depthM, depthS, talkN, talkT, talkGo, promptT, banA, banB, cardK, cardT, cardD, tipT, headT, headS, goalT, goalS, goalN, knackN;
        VisualElement xpF, depthF, face, cardPic, headIc, lvlBox, goalBox, goalIc, goalF, goalP, feed;
        readonly Dictionary<string, (VisualElement e, VisualElement f, Label n)> meters = new Dictionary<string, (VisualElement, VisualElement, Label)>();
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
        public static bool ShopOpen => Open && !Paused && I.screen != "title" && I.screen != "settings";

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
        void OnChanged() => dirty = goalDirty = signsDirty = true;
        void OnMoneyTicked() => moneyDirty = true;
        bool moneyDirty;

        void OnDestroy() { Freeze(false); Talk.LineStarted -= OnLine; Talk.Ended -= OnTalkEnded; Game.Changed -= OnChanged; Game.MoneyTicked -= OnMoneyTicked; }
        bool onPhone;
        void OnTalkEnded() { if (onPhone) Sfx.Play("phone_hangup", null, .45f); onPhone = false; }

        // ---------------------------------------------------------------- building the HUD
        void BuildHud()
        {
            hud = root.E("hud");
            hud.E("topshade");
            hud.E("footshade");
            board = hud.E("board");
            radar = hud.E("radar");
            cross = hud.E("cross");
            var db = hud.Bar("digbar"); digbar = db.r; digbarF = db.f;
            feed = hud.E("feed");

            var tl = hud.E("tl");
            var w = tl.E("wallet");
            cash = w.L("$0", "cash h");
            var lr = w.E("row");
            lvlBox = lr.E("lvl");
            lvlT = lvlBox.L("1", "h");
            xpF = lr.Bar("xp").f;
            knackN = lr.L("", "badge knack hide");
            museumT = tl.L("", "museum");
            goalBox = tl.E("goal row hide");
            goalIc = goalBox.Ic("dig_gun");
            var gc = goalBox.E("col grow");
            goalT = gc.L("", "h");
            var gb = gc.Bar();
            goalP = gb.r.E("p"); goalF = gb.f;
            goalF.BringToFront();
            var gs = gc.E("row");
            goalS = gs.L("", "s grow");
            goalN = gs.L("", "badge");

            var dbx = hud.E("depthbox");
            var d = depthBox = dbx.E("depth");
            depthM = d.L("0 m", "m h outline");
            depthS = d.L("THE BEACH", "s");
            depthF = d.Bar("rule").f;
            sealBox = d.E("seal row hide");
            for (int i = 0; i < 4; i++) sealIc[i] = sealBox.Ic("sigil_1", i == 3 ? "hide" : "");
            sealT = sealBox.L("", "s");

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
            BuildGuide();
            panels = new[] { w, museumT, goalBox, lesson, tipbox, d, mt, toasts };

            var bl = hud.E("bl");
            var hc = bl.E("headchip row");
            headIc = hc.Ic("head_trowel");
            var hcol = hc.E("col");
            headT = hcol.L("Trowel", "h");
            headS = hcol.L("", "tiny");

            hotbar = hud.E("hotbar");
            promptBox = hud.E("prompt");
            promptT = promptBox.L("", "h");
            promptT.RegisterCallback<GeometryChangedEvent>(_ => Beside());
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
            cardBox = card.E("cardbox");
            cardPic = cardBox.E("pic");
            var cc = cardBox.E("col");
            cardK = cc.L("", "k h");
            cardT = cc.L("", "t");
            cardD = cc.L("", "d");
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
        float toastT, cardT2, cardLife, bannerT, tipLeft;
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
            if (In.Device != goDevice)
            {
                // "press to go on" in the words of whatever you're holding
                goDevice = In.Device;
                string next = goDevice == Device.Keys ? "E / click" : goDevice == Device.Touch ? "Tap" : In.Say("[NEXT]");
                talkGo.Set(next + " to skip");
                if (screen == "guide" || screen == "book" && tab == "pack") dirty = true;
                hotbarKey = 0;
            }
            In.Scene = Talk.I && Talk.I.Blocking;
            if (screen != null) { Navigate(); Hints(); }
            else if (ring != null || hints != null) { at = null; Ring(); Hints(); }   // menu closed: let the ring fade and the hints go

            Cards();
            if (Talk.I && Talk.I.Busy && Talk.I.Blocking && screen == null && (In.Interact || In.Next)) Talk.Skip();
            Talking();

            // banner, tip, toasts
            if (bannerT > 0 && !cardOn) { bannerT -= Time.unscaledDeltaTime; banner.On("on", bannerT > 0); }
            if (tipLeft > 0) { tipLeft -= Time.unscaledDeltaTime; tipbox.On("on", tipLeft > 0); }
            toastT -= Time.unscaledDeltaTime;
            if (Room() && toastQ.Count > 0 && toastT <= 0) ShowToast();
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
            if (screen == null && !HideHud) Guide();
            var p = g.P;
            float depth = p.Depth;
            // money ticks up
            shownCash = Math.Abs(S.money - shownCash) < 1 ? S.money : shownCash + (S.money - shownCash) * (1 - Math.Exp(-Time.unscaledDeltaTime * 9));
            if (shownCash != lastCash) { lastCash = shownCash; cash.Set("$" + Money(shownCash)); }
            // the rest of the HUD's text changes slowly: 15 times a second is plenty
            hudT -= Time.unscaledDeltaTime;
            Aim(p);
            Feed();
            Hotbar();
            Radar();
            Signs();
            if (hudT > 0) return;
            hudT = 1 / 15f;
            GoalTick();
            lvlT.Set(S.level.ToString());
            xpF.Frac(S.xp / Content.XpFor(S.level));
            knackN.Show(S.knackPoints > 0);
            if (S.knackPoints > 0) knackN.Set("+" + S.knackPoints);
            float mr = Stats.MuseumRate;
            museumT.Set(mr > 0 ? $"Museum  +${Money(mr)}/min" : "");
            museumT.Show(mr > 0);
            depthM.Set(depth < .5f ? "0 m" : $"{depth:0} m");
            var st = Content.At(depth);
            depthS.Set(depth >= .5f ? st.name.ToUpperInvariant() : p.transform.position.z > 18 ? "BURROWBAY" : Vox.InLot(p.transform.position) ? "LOT 9" : "THE BEACH");
            depthF.Frac(depth / 1000f);
            SealTick(depth);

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

            // the tool
            var h = Stats.Head;
            headIc.SetIcon("head_" + h.id);
            headT.Set(h.name);
            headS.Set($"SIZE {S.HeadSize(h.id)}  ·  MOTOR {S.Gear("motor")}");

            var spot = Interact.Current;
            promptBox.Show(spot != null && !Talk.I.Blocking);
            if (spot != null) promptT.Set(In.Say("[USE] ") + spot.Label());
        }

        /// The crosshair opens up on ground you can dig, and turns red when a bite bounces off. The bar under it is the
        /// Motor winding up (from level 5).
        void Aim(Player p)
        {
            cross.On("hit", p.DigHit || Interact.Current != null);
            cross.On("bad", p.Denied);
            bool wound = p.Wind > .02f && Stats.Perk("motor", 5);
            digbar.Show(wound);
            if (wound) digbarF.Frac(p.Wind);
        }

        // ---------------------------------------------------------------- the seal in your way
        VisualElement sealBox;
        readonly VisualElement[] sealIc = new VisualElement[4];
        Label sealT;
        int sealN = 1;
        /// Under the depth, from the first metre its shards could be in: the three of them, the ones you've found lit up.
        /// Past the last seal it's the anchor pins.
        void SealTick(float depth)
        {
            int n = Gates.Next;
            bool pins = n == 0, show = depth >= 1 && (pins ? Game.S.maxDepth > Content.Gates[^1] + 1 && !Pins.Out : Game.S.maxDepth >= Gates.Top(n));
            sealBox.Show(show);
            if (!cardOn) card.On("low", show);   // discovery cards drop in just under the panel
            if (!show) return;
            int found = pins ? Pins.Pulled : Gates.Found(n);
            if (n != sealN) { sealN = n; foreach (var i in sealIc) i.SetIcon(pins ? "anchor_pin" : "sigil_" + n); }
            for (int i = 0; i < 4; i++) { sealIc[i].On("got", i < found); sealIc[i].Show(i < 3 || pins); }
            sealBox.On("ready", !pins && found >= 3);
            sealT.Set(pins ? "ANCHOR PINS" : $"{(found >= 3 ? "OPEN THE SEAL" : "SEAL")} AT {Content.Gates[n - 1]:0} m");
        }

        // ---------------------------------------------------------------- what you're saving for
        bool goalDirty = true;
        Goal goal;
        double goalPack;
        int goalMore;
        /// Under the wallet: the next upgrade, how close you are, and (paler) how close the pack on your back would get you.
        void GoalTick()
        {
            var S = Game.S;
            if (goalDirty)
            {
                goalDirty = false;
                var all = Goal.All();
                goal = Goal.Current(all);
                goalPack = Game.I.PackWorth;
                goalMore = all.Count(g => g.Ready) - (goal != null && goal.Ready ? 1 : 0);
                if (goal != null) { goalIc.SetIcon(goal.icon); goalT.Set(goal.name); }
            }
            bool show = goal != null && !S.tutorial;
            goalBox.Show(show);
            if (!show) return;
            bool ready = goal.Ready, sell = !ready && S.money + goalPack >= goal.cost;
            goalF.Frac((float)(S.money / goal.cost));
            goalP.Frac((float)((S.money + goalPack) / goal.cost));
            goalBox.On("ready", ready || sell);
            string at = goal.shop == "dex" ? "at Dex's" : "at the Mayor's";
            goalS.Set(ready ? $"Ready {at}!" : sell ? "Sell your pack for it" : $"${Money(Math.Max(0, S.money))} of ${Money(goal.cost)}");
            goalN.Show(goalMore > 0);
            if (goalMore > 0) goalN.Set(ready ? "+" + goalMore : goalMore + " ready");
        }

        // ---------------------------------------------------------------- what you just picked up
        class Got { public VisualElement e, ic; public Label t; public string key; public int n; public float left; }
        readonly List<Got> got = new List<Got>();
        /// A line beside the crosshair for each find. The same ore again counts up instead of adding another line.
        public static void Picked(string key)
        {
            if (!I) return;
            var g = I.got.Find(x => x.key == key && x.left > 0);
            if (g == null)
            {
                g = I.got.Find(x => x.left <= 0);
                if (g == null && I.got.Count < 5)
                {
                    var e = I.feed.E("got row");
                    g = new Got { e = e, ic = e.Ic(key), t = e.L("", "h outline") };
                    I.got.Add(g);
                }
                if (g == null) { g = I.got[0]; foreach (var x in I.got) if (x.left < g.left) g = x; }
                g.key = key; g.n = 0;
                g.ic.SetIcon(Content.IconOf(key));
                g.e.SendToBack();   // newest on top
            }
            g.n++;
            g.left = 1.9f;
            var job = Game.I.JobFor(key);   // one of Pike's bounties wants these
            g.t.Set($"{(g.n > 1 ? g.n + "× " : "")}{Content.NameOf(key)}  " + (job != null ? $"<color=#5fe3b0>{Mathf.Min(job.need, Game.I.Has(job))}/{job.need} for Pike</color>" : $"<color=#ffd97a>${Money(Stats.Sell(key) * g.n)}</color>"));
            g.e.On("pop", true);
            g.e.schedule.Execute(() => g.e.On("pop", false)).StartingIn(40);
        }
        float feedX = 96;
        bool feeding;
        void Feed()
        {
            feeding = false;
            foreach (var g in got)
            {
                if (g.left <= -1) continue;
                g.left -= Time.deltaTime;
                g.e.style.opacity = Mathf.Clamp01(g.left / .4f);
                if (g.left <= 0) { g.left = -1; g.e.Show(false); } else { g.e.Show(true); feeding = true; }
            }
            Beside();
        }
        /// A long prompt under the crosshair moves the list over, in the same frame, and it stays there till it's empty.
        void Beside()
        {
            float w = promptBox.resolvedStyle.display == DisplayStyle.None ? 0 : promptT.layout.width, x = w > 1 ? Mathf.Max(96, w * .5f + 22) : 96;
            if (x == feedX || feeding && x < feedX) return;
            feed.style.marginLeft = feedX = x;
        }
        bool Prompting => promptBox.resolvedStyle.display != DisplayStyle.None && promptT.worldBound.width > 1;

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
            t = Perf.Took("portrait " + k, () => Resources.Load<Texture2D>("Portraits/" + k) ?? Resources.Load<Texture2D>("Portraits/" + who + "_neutral"));
            return faces[k] = t;
        }

        // ---------------------------------------------------------------- toasts, banners, cards, tips
        public static void Toast(string text, string icon = null, string cls = null)
        {
            if (!I) return;
            I.toastQ.Enqueue((text, icon, cls));
            Perf.Note("toast " + text);
        }
        /// On a big interface the news reaches down to where people talk. Then it makes way for them, and what's next waits its turn.
        bool Room()
        {
            if (toasts.childCount == 0) return true;
            var t = talk.worldBound;
            bool on = talk.ClassListContains("on") && toasts.worldBound.xMin < t.xMax, room = true;
            for (int i = 0; i < toasts.childCount; i++)
            {
                float end = toasts[i].worldBound.yMax;
                toasts[i].On("hush", on && end > t.yMin);
                if (on && end + 80 > t.yMin) room = false;
            }
            return room;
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
            Perf.Note("banner " + a);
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
            Perf.Note("card " + title);
        }
        // Finds, perks and new heads, one at a time under the depth. A card never waits for a press and never
        // covers the crosshair: your hands are on the drill. It takes turns with the banner of a new stratum.
        void Cards()
        {
            card.On("on", cardOn && screen == null);
            if (screen != null) { cardT2 += Time.unscaledDeltaTime; return; }
            float t = Time.unscaledTime - cardT2;
            if (cardOn)
            {
                if (t < (cardQ.Count > 0 || bannerT > 0 ? Mathf.Min(cardLife, 3.2f) : cardLife)) return;
                cardOn = false;
                cardT2 = Time.unscaledTime;
            }
            else if (cardQ.Count > 0 && bannerT <= 0 && t > .3f) ShowCard();
        }
        void ShowCard()
        {
            var (k, t, d, icon, c) = cardQ.Dequeue();
            d = In.Say(d);
            Color.RGBToHSV(c, out float hue, out float sat, out float val);
            c = Color.HSVToRGB(hue, Mathf.Min(sat, .75f), Mathf.Max(val, .9f));   // a black ore's heading still has to be read
            cardOn = true;
            cardT2 = Time.unscaledTime;
            cardLife = Mathf.Clamp(2.6f + (t.Length + d.Length) * .035f, 4, 8);   // long enough to read it
            cardK.Set(k.ToUpperInvariant());
            cardT.Set(t);
            cardD.Set(d);
            cardPic.style.backgroundImage = X.Tex(icon);
            cardBox.style.borderTopColor = cardBox.style.borderBottomColor = cardBox.style.borderLeftColor = cardBox.style.borderRightColor = c;
            cardK.style.color = c;
            Sfx.Play("ui_open", null, .6f);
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
        class PopL { public Label l; public Vector3 w; public float t, off; }
        readonly List<PopL> popL = new List<PopL>();
        readonly List<Rect> floats = new List<Rect>();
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
            floats.Clear();
            for (int i = 0; i < popL.Count; i++)
            {
                var p = popL[i];
                p.t += Time.deltaTime;
                if (p.t > 1.6f || cam == null) { p.l.RemoveFromHierarchy(); popL.RemoveAt(i--); continue; }
                var sp = cam.WorldToViewportPoint(p.w + Vector3.up * p.t * .8f);
                if (sp.z < 0) { p.l.style.opacity = 0; continue; }
                var size = root.layout.size;
                var at = new Vector2(sp.x * size.x - 60, (1 - sp.y) * size.y - 20);
                // it keeps off the cards, the talk and the lists: over or under them, whichever is nearer the middle
                float wide = p.l.layout.width;
                var r = new Rect(at - middle, new Vector2(wide > 1 ? wide : 130, 42));
                for (int k = 0; k < 3; k++) { Aside(walls, ref r); Aside(covers, ref r); Aside(lines, ref r); Aside(floats, ref r); }
                float off = r.y + middle.y - at.y;
                p.off = Mathf.Abs(off) >= Mathf.Abs(p.off) ? off : Mathf.MoveTowards(p.off, off, Time.deltaTime * 160);
                r.y = at.y - middle.y + p.off;
                floats.Add(r);
                p.l.style.left = at.x;
                p.l.style.top = at.y + p.off;
                p.l.style.opacity = 1 - Mathf.Clamp01((p.t - 1.1f) / .5f);
            }
        }

        static void Aside(List<Rect> l, ref Rect r) { foreach (var w in l) if (w.Overlaps(r)) r.y = w.center.y < 0 ? w.yMax + 6 : w.yMin - r.height - 6; }

        /// Wipes the notices, cards, floats and lists off the screen, for a new scene.
        public static void Clean()
        {
            if (!I) return;
            I.toastQ.Clear(); I.toasts.Clear(); I.cardQ.Clear();
            I.cardOn = false; I.card.On("on", false);
            I.bannerT = I.tipLeft = 0; I.banner.On("on", false); I.tipbox.On("on", false);
            foreach (var p in I.popL) p.l.RemoveFromHierarchy();
            I.popL.Clear();
            foreach (var g in I.got) { g.left = -1; g.e.Show(false); }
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
