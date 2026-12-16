using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;
using Cursor = UnityEngine.Cursor;

namespace BB
{
    /// Every menu: the title, pause, settings, the six shops, the lift, Pebble, the Field Book and the ending.
    public partial class Ui
    {
        static Game G => Game.I;
        static State S => Game.S;
        string tab;
        readonly Dictionary<string, string> tabs = new Dictionary<string, string>();
        Action allAction;

        // ---------------------------------------------------------------- opening and closing
        // Read the edge once. Previously Game opened a menu, then Ui closed it on the very same press.
        public static void Shortcuts()
        {
            if (!I) return;
            if (Open)
            {
                if (In.Esc || I.screen == "book" && In.Shop) I.Back();
            }
            else if (G.Playing)
            {
                if (In.Esc) Pause();
                else if (In.Shop && !G.Busy) Book();
            }
        }

        // Pause and the book are safe to read mid-fall. Shop timers still run while shopping.
        public static bool Paused { get; private set; }
        static float previousSpeed;
        static void Freeze(bool pause)
        {
            if (Paused == pause) return;
            Paused = pause;
            if (pause) { previousSpeed = Time.timeScale; Time.timeScale = 0; }
            else Time.timeScale = previousSpeed;
        }

        public static void Show(string which)
        {
            if (!I) return;
            Freeze(G.Playing && which is "pause" or "book" or "settings" or "guide");
            I.screen = which;
            if (which == "marge") I.soldHere = 0;
            // a knack point you haven't looked at yet is what you open the book for
            if (which == "book" && !S.tutorial && S.knackPoints > S.pointsSeen && CanLearn) I.tabs[which] = "knacks";
            I.tab = I.tabs.TryGetValue(which, out var t) ? t : null;
            I.Build(false);
            I.layer.Show(true);
            In.TakeMouse(false);
            Sfx.Play("ui_open", null, .6f);
        }

        public static void Close()
        {
            if (!I || I.screen == null) return;
            if (I.screen == "title" || I.screen == "ending") return;
            I.Leave();
            Sfx.Play("ui_close", null, .5f);
            G?.Save();
        }

        void Back()
        {
            if (screen == "guide") { Show("pause"); return; }
            if (screen == "settings" && settingsFrom != null) { var f = settingsFrom; settingsFrom = null; Show(f); return; }
            if (screen == "credits") { CreditsBack(); return; }
            if (screen == "book" && bookFromPause) { bookFromPause = false; Show("pause"); return; }
            Close();
        }

        void Update()
        {
            if (screen == null) return;
            if (dirty && screen != "title") Build();
            // live numbers in shops (forge timers, museum)
            // timers and the balance update in place: a redraw would restart hover lifts and transitions
            liveT -= Time.unscaledDeltaTime;
            if (liveT <= 0)
            {
                liveT = .25f;
                foreach (var (l, f) in liveLabels) l.Set(f());
                foreach (var (bar, f) in liveBars) bar.Frac(f());
            }
            if (moneyDirty)
            {
                moneyDirty = false;
                moneyL?.Set("$" + Money(S.money));
                foreach (var o in buys) o.Show();
            }
        }
        float liveT;
        readonly List<(Label, Func<string>)> liveLabels = new List<(Label, Func<string>)>();
        readonly List<(VisualElement, Func<float>)> liveBars = new List<(VisualElement, Func<float>)>();
        readonly List<Offer> buys = new List<Offer>();
        Label moneyL;
        Label Live(VisualElement p, Func<string> f, string cls = "") { var l = p.L(f(), cls); liveLabels.Add((l, f)); return l; }

        void Build() => Build(true);
        void Build(bool keepScroll)
        {
            dirty = false;
            float scrollKeep = keepScroll ? layer.Q<ScrollView>()?.scrollOffset.y ?? 0 : 0;
            layer.Clear();
            allAction = null;
            liveLabels.Clear(); liveBars.Clear(); buys.Clear(); moneyL = null;
            switch (screen)
            {
                case "title": TitleScreen(); break;
                case "pause": PauseScreen(); break;
                case "guide": GuideScreen(); break;
                case "settings": SettingsScreen(); break;
                case "marge": MargeScreen(); break;
                case "dex": DexScreen(); break;
                case "finch": FinchScreen(); break;
                case "juni": JuniScreen(); break;
                case "mayor": MayorScreen(); break;
                case "pike": PikeScreen(); break;
                case "pebble": PebbleScreen(); break;
                case "lift": LiftScreen(); break;
                case "book": BookScreen(); break;
                case "ending": EndingScreen(); break;
                case "credits": CreditsScreen(); break;
            }
            var nsv = layer.Q<ScrollView>();
            if (nsv != null && scrollKeep > 0) { float k = scrollKeep; nsv.schedule.Execute(() => nsv.scrollOffset = new Vector2(0, k)).StartingIn(1); }
        }

        // ---------------------------------------------------------------- shared pieces
        // the screen whose panel last played its entrance: shops rebuild every second for their live numbers, and a
        // tab click rebuilds too, so only a new screen pops in
        string entered;
        static void Enter(VisualElement e, string cls, long delayMs)
        {
            e.AddToClassList(cls);
            e.schedule.Execute(() => e.RemoveFromClassList(cls)).StartingIn(delayMs);
        }

        VisualElement Panel(string who, string title, string sub, string cls = "")
        {
            var p = layer.E("panel " + cls);
            if (entered != screen) { entered = screen; Enter(p, "enter", 16); }
            var h = p.E("phead");
            if (who != null)
            {
                var f = h.E("face");
                f.style.backgroundImage = Portrait(who, "happy");
            }
            var c = h.E("col grow");
            c.L(title, "t");
            if (sub != null) c.L(sub, "s wrap");
            if (G && G.Playing && screen is not ("settings" or "pause" or "guide" or "ending" or "credits")) moneyL = h.L("$" + Money(S.money), "money");
            // the Heartpearl's choice and the credits have their own buttons out; settings steps back to where you came from
            bool back = screen is "settings" or "guide" || screen == "book" && bookFromPause;
            if (screen is not ("ending" or "credits")) h.B(back ? "Back" : "Close", back ? Back : Close, "close alt");
            return p;
        }

        VisualElement Tabs(VisualElement panel, params (string id, string name)[] list) => Tabs(panel, null, list);
        /// `ready` counts what you could buy under each tab right now, shown as a badge on it.
        VisualElement Tabs(VisualElement panel, Func<string, int> ready, params (string id, string name)[] list)
        {
            var row = panel.E("tabs");
            if (tab == null || list.All(t => t.id != tab)) tab = list[0].id;
            foreach (var (id, name) in list)
            {
                var t = row.E("tab row" + (id == tab ? " on" : ""), true);
                t.name = "tab-" + id;
                t.L(name);
                int n = ready?.Invoke(id) ?? 0;
                if (n > 0) t.L(n.ToString(), "badge");
                t.Go(() => { tab = id; tabs[screen] = id; Sfx.Play("ui_tab", null, .5f); Build(false); });
            }
            var body = panel.E("body");
            var sv = new ScrollView(ScrollViewMode.Vertical);
            body.Add(sv);
            return sv.contentContainer;
        }

        VisualElement Body(VisualElement panel)
        {
            var body = panel.E("body flat");
            var sv = new ScrollView(ScrollViewMode.Vertical);
            body.Add(sv);
            return sv.contentContainer;
        }

        // a stocked-up supply: a chip says so instead of a buy button that can't do anything
        static void Full(VisualElement t) => t.L("Stocked up", "chip mint inline");

        static VisualElement Tile(VisualElement p, string icon, string title, string desc, string cls = "")
        {
            var t = p.E("tile " + cls);
            var r = t.E("row");
            if (icon != null && X.Tex(icon)) r.E("plate").Ic(icon);   // the picture sits on a round plate
            var c = r.E("col grow");
            c.L(title, "t");
            if (!string.IsNullOrEmpty(desc)) c.L(desc, "d");
            return t;
        }

        /// A price on a button. When you're short it fills up as you earn, and if the thing is a `goal` a click saves for it:
        /// the HUD then tracks it wherever you are.
        static VisualElement Buy(VisualElement p, string label, double cost, Func<bool> act, string cls = "", string goal = null)
        {
            bool mine = goal != null && S.goal == goal;
            VisualElement b = null;
            b = p.B($"{label}  ${Money(cost)}", () =>
            {
                if (goal != null && S.money < cost - .001) { Goal.Pin(goal); return; }
                if (!act()) return;
                if (S.goal == goal) S.goal = "";
                bought = goal;
                Bought(b, "-$" + Money(cost), new Color(1f, .62f, .5f));
                Game.Poke();
            }, cls + (mine ? " pinned" : ""));
            var fill = b.E("fund");
            fill.SendToBack();
            var offer = new Offer { b = b, fill = fill, cost = cost };
            offer.Show();
            I?.buys.Add(offer);
            return b;
        }
        static string bought;   // the upgrade just bought, so its new pip can pop in when the shop redraws
        class Offer
        {
            public VisualElement b, fill;
            public double cost;
            public void Show()
            {
                bool can = S.money >= cost;
                b.EnableInClassList("off", !can);
                fill.Show(!can);
                fill.Frac((float)(S.money / Math.Max(1, cost)));
            }
        }

        // ---------------------------------------------------------------- title
        void TitleScreen()
        {
            layer.style.backgroundColor = new Color(0, 0, 0, 0);
            layer.E("titleshade");
            var t = layer.E("title");
            var logo = Resources.Load<Texture2D>("UI/logo");
            if (logo) { var l = t.E("logo"); l.style.backgroundImage = logo; }
            else t.L("Burrowbay", "logotext");
            t.L("Dig down. Get rich. Wake the island.", "tagline h");
            // each with its picture, and a chevron that slides in on hover
            if (Saves.Exists)
            {
                t.B("Continue", () => Begin(false), "big first", "dig_gun").L("›", "chev h");
                // where you left off, so Continue and New Game aren't a guess
                var sv = Saves.Peek();
                if (sv != null) t.L($"Level {sv.level}  ·  {(sv.maxDepth < 1 ? "still on the beach" : $"{sv.maxDepth:0} m deep")}  ·  ${Money(sv.money)}  ·  {Time2(sv.clock)} played", "savesum");
            }
            t.B(Saves.Exists ? "New Game" : "Start Digging", () =>
            {
                if (Saves.Exists) Confirm("lot9", "Start over?", "Your current dig will be lost: the money, the gear, the relics, all of it.", "Start over", "Keep my dig", () => Begin(true));
                else Begin(true);
            }, Saves.Exists ? "big alt" : "big first", Saves.Exists ? "lot9" : "dig_gun").L("›", "chev h");
            t.B("Settings", () => { settingsFrom = "title"; screen = "settings"; Build(); }, "big alt", "charm_cog").L("›", "chev h");
            t.B("Credits", () => { screen = "credits"; Build(); }, "big alt", "journal").L("›", "chev h");
            if (!Application.isMobilePlatform && Application.platform != RuntimePlatform.WebGLPlayer) t.B("Quit", Application.Quit, "big alt", "gate").L("›", "chev h");
            if (entered != "title")
            {
                entered = "title";
                int i = 0;
                foreach (var e in t.Children()) Enter(e, "enter", 120 + 70 * i++);
            }
            layer.L($"v{Application.version}  ·  Lot Nine Games", "ver");
        }
        void Begin(bool fresh)
        {
            screen = null;
            layer.Clear();
            layer.Show(false);
            layer.style.backgroundColor = StyleKeyword.Null;
            Fade(() => G.Begin(fresh));
        }
        /// For tests and the robot: start or continue without clicking.
        public static void Play(bool fresh) { if (I) I.Begin(fresh); }
        public static void Title()
        {
            if (!I) return;
            Show("title");
        }

        /// A question before something that can't be undone: a picture, a plain question, what happens, and buttons
        /// that say what they do. "No" (the safe one) has the focus.
        void Confirm(string icon, string title, string text, string yes, string no, Action act)
        {
            layer.Clear();
            var p = layer.E("panel narrow confirm");
            Enter(p, "enter", 16);
            var b = p.E("body flat");
            if (icon != null && X.Tex(icon)) b.E("plate big").Ic(icon);
            b.L(title, "ctitle h");
            b.L(text, "ctext");
            var r = b.E("row cbuttons");
            r.B(yes, act, "coral big");
            r.B(no, Build, "alt big first");
        }

        // ---------------------------------------------------------------- pause and settings
        public static void Pause() => Show("pause");
        string settingsFrom;
        void PauseScreen()
        {
            var p = Panel(null, "Paused", $"Played {Time2(S.clock)}  ·  Deepest {S.maxDepth:0} m  ·  Level {S.level}", "narrow");
            var b = p.E("body flat");
            b.B("Resume", Close, "big first", "dig_gun");
            b.B("Field Book", () => { bookFromPause = true; Show("book"); }, "big alt", "journal");
            b.B("How to play", () => Show("guide"), "big alt", "ore_sea_glass");
            b.B("Settings", () => { settingsFrom = "pause"; Show("settings"); }, "big alt", "charm_cog");
            // a way out when you're truly stuck, priced like a blackout so it isn't a free trip home with a full pack
            b.B("Unstuck (back to the surface)", () =>
            {
                int lose = S.pack.Count / 2;
                if (G.P.Depth < 3 || lose == 0) { Close(); G.Recall(); }
                else Confirm("conch_phone", "Call Pike's crew?", $"They'll winch you up to the surface, but {lose} of your {S.pack.Count} finds will fall back down the hole.", "Call them", "Stay down here", () => { Close(); G.Rescue(); });
            }, "big alt", "lot9");
            b.B("Save & Quit to Title", () => { G.Save(); G.Quit(); }, "big coral", "gate");
        }

        void SettingsScreen()
        {
            var p = Panel(null, "Settings", null, "settings");
            var b = Tabs(p, ("graphics", "Graphics"), ("display", "Display"), ("audio", "Audio"), ("controls", "Controls"), ("interface", "Interface"));
            void Row(string name, Func<string> v, Action<int> adj, string help = null)
            {
                var r = b.E("set nav", true);
                var c0 = r.E("col grow");
                c0.L(name, "h");
                if (help != null) c0.L(help, "help wrap");
                var c = r.E("row");
                var l = c.E("arrow nav", true); l.Add(new Label("‹")); l.Go(() => { adj(-1); Sfx.Play("ui_tab", null, .35f); Build(); });
                c.L(v(), "v");
                var rr = c.E("arrow nav", true); rr.Add(new Label("›")); rr.Go(() => { adj(1); Sfx.Play("ui_tab", null, .35f); Build(); });
                r.Go(null, null, null, d => { adj(d); Build(); });
            }
            void Opt(Gfx.O o, string name, string help) => Row(name, () => Gfx.Levels[o][Gfx.Get(o)], d => Gfx.Set(o, Gfx.Get(o) + d), help);
            string Pct(float x) => Mathf.RoundToInt(x * 100) + "%";
            string OnOff(bool x) => x ? "On" : "Off";
            switch (tab)
            {
                case "graphics":
                    Row("Quality preset", () => Gfx.PresetNames[Gfx.Preset], d => Gfx.SetPreset((Gfx.Preset == Gfx.Custom ? Gfx.DefaultPreset : Gfx.Preset) + d),
                        Gfx.Preset == Gfx.Custom ? "You've changed options below. Pick a preset to reset them." : PresetBlurb(Gfx.Preset));
                    b.L("Detail", "section");
                    Row("Resolution scale", () => Pct(Gfx.Scale), d => Gfx.Scale += d * .05f, "How many pixels the world is drawn with. Over 100% sharpens, under 100% speeds things up.");
                    Row("Dynamic resolution", () => OnOff(Gfx.Dynamic), d => Gfx.Dynamic = !Gfx.Dynamic, "Drops the scale a little when frames get slow, and brings it back.");
                    Opt(Gfx.O.Shadows, "Shadows", "Sun shadow sharpness and reach.");
                    Opt(Gfx.O.AA, "Anti-aliasing", "Smooths jagged edges. TAA is the softest; MSAA the sharpest.");
                    Opt(Gfx.O.AO, "Ambient occlusion", "Soft shade in corners, cracks and tunnel walls.");
                    Opt(Gfx.O.Lights, "Lighting", "Rich: your lantern casts shadows. Ultimate: every cavern lamp does too.");
                    Opt(Gfx.O.Bloom, "Bloom", "Glow around lava, crystals and bright sky.");
                    Opt(Gfx.O.View, "View distance", "How much of the hole is kept drawn above and below you.");
                    Opt(Gfx.O.Effects, "Effects", "How much sand and rock flies when you dig.");
                    b.L("Camera", "section");
                    Row("Field of view", () => Settings.Fov.ToString("0") + "°", d => Settings.Fov = Mathf.Clamp(Settings.Fov + d * 2, 60, 110));
                    Row("Brightness", () => (Gfx.Brightness >= 0 ? "+" : "") + Mathf.RoundToInt(Gfx.Brightness * 100), d => Gfx.Brightness += d * .05f, "Raise it if the deep caves are too dark on your screen.");
                    Opt(Gfx.O.Motion, "Motion blur", null);
                    Opt(Gfx.O.MenuBlur, "Blur behind menus", null);
                    break;
                case "display":
                    if (Gfx.HasDisplay)
                    {
                        Row("Display mode", () => Gfx.ModeNames[Gfx.Mode], d => Gfx.Mode = (Gfx.Mode + d + 3) % 3);
                        var res = Gfx.Resolutions;
                        int ri = Mathf.Max(0, res.FindIndex(x => x == Gfx.Resolution));
                        Row("Resolution", () => $"{Gfx.Resolution.x} × {Gfx.Resolution.y}", d => Gfx.Resolution = res[Mathf.Clamp(ri - d, 0, res.Count - 1)],
                            Application.isEditor ? "Applies in the built game." : null);
                        Row("V-Sync", () => OnOff(Gfx.VSync), d => Gfx.VSync = !Gfx.VSync, "Locks to your screen's refresh rate. No tearing.");
                    }
                    int ci = Mathf.Max(0, Array.IndexOf(Gfx.Caps, Gfx.Cap));
                    Row("Frame-rate limit", () => Gfx.CapName(Gfx.Cap), d => Gfx.Cap = Gfx.Caps[Mathf.Clamp(ci + d, 0, Gfx.Caps.Length - 1)],
                        Gfx.HasDisplay && Gfx.VSync ? "Used when V-Sync is off." : Lite.On ? "Lower saves battery." : null);
                    Row("Show frame rate", () => OnOff(Gfx.ShowFps), d => Gfx.ShowFps = !Gfx.ShowFps);
                    break;
                case "audio":
                    Row("Master volume", () => Pct(Settings.Master), d => Settings.Master = Mathf.Clamp01(Settings.Master + d * .05f));
                    Row("Music", () => Pct(Settings.Music), d => Settings.Music = Mathf.Clamp01(Settings.Music + d * .05f));
                    Row("Sound effects", () => Pct(Settings.Sfx), d => Settings.Sfx = Mathf.Clamp01(Settings.Sfx + d * .05f));
                    Row("Voices", () => Pct(Settings.Voice), d => Settings.Voice = Mathf.Clamp01(Settings.Voice + d * .05f));
                    Row("Mute when in background", () => OnOff(Settings.MuteAway), d => Settings.MuteAway = !Settings.MuteAway);
                    break;
                case "controls":
                    Row("Look sensitivity", () => Settings.Sens.ToString("0.0"), d => Settings.Sens = Mathf.Clamp(Settings.Sens + d * .1f, .2f, 4));
                    Row("Invert look", () => OnOff(Settings.InvertY), d => Settings.InvertY = !Settings.InvertY);
                    Row("Controller rumble", () => OnOff(Settings.Rumble), d => Settings.Rumble = !Settings.Rumble);
                    b.L("Keys", "section");
                    var kg = b.E("keys");
                    foreach (var (k, what) in new[] {
                        ("WASD", "Walk"), ("Mouse", "Look"), ("Left click", "Dig (hold)"), ("Right click", "Use the selected gadget"),
                        ("Space", "Jump · jetpack (hold)"), ("Shift", "Sprint"), ("Ctrl / C", "Crouch"), ("E", "Talk · use · skip"),
                        ("1–0 · wheel", "Pick a gadget"), ("Tab", "Field Book"), ("Esc", "Pause"), ("PgUp / PgDn", "Switch tabs") })
                    {
                        var kr = kg.E("key row");
                        kr.L(k, "k");
                        kr.L(what, "w");
                    }
                    b.L("Controllers work too: triggers dig and use, A jumps, X talks, Y opens the Field Book.", "note");
                    break;
                case "interface":
                    Row("Interface size", () => Pct(Settings.Ui), d => Settings.Ui = Mathf.Clamp(Settings.Ui + d * .05f, .75f, 1.4f));
                    Row("Screen shake", () => Pct(Settings.Shake), d => Settings.Shake = Mathf.Clamp01(Settings.Shake + d * .25f));
                    Row("Camera movement", () => OnOff(Settings.Bob), d => Settings.Bob = !Settings.Bob, "The bob of your steps, the lean of a strafe and the dip of a landing.");
                    Row("Dig outline", () => OnOff(Settings.Outline), d => Settings.Outline = !Settings.Outline, "Shows on the rock exactly what your next bite will take. Red means it's too hard.");
                    break;
            }
        }

        static string PresetBlurb(int p) => p switch
        {
            0 => "For older laptops and phones. No shadows, smaller picture.",
            1 => "Shadows and smooth edges. Good for most laptops.",
            2 => "The game as designed: soft shadows, ambient occlusion, lantern shadows.",
            3 => "Sharper shadows further out, MSAA, high-quality bloom.",
            4 => "Everything on: supersampling, ultra shadows, every lamp casts shadows.",
            _ => "",
        };

        // ---------------------------------------------------------------- 1. Marge's Shell & Sell
        double soldHere;
        void MargeScreen()
        {
            var p = Panel("marge", "Marge's Shell & Sell", "\"Ore in, money out, hon. Hot Picks pay extra.\"");
            var b = Body(p);
            b.L("Your pack", "section");
            var pike = G.PutBy();
            if (S.pack.Any(k => k.StartsWith("ore_")))
            {
                var sale = S.pack.Where(k => k.StartsWith("ore_")).ToList();
                foreach (var k in pike) sale.Remove(k);
                string worth = "$" + Money(G.PackWorth);
                if (sale.Count > 0)
                {
                    var t = Tile(b, "gear_pack", "Ore worth " + worth, Summary(sale), "full");
                    t.B("Sell everything  +" + worth, () => soldHere = G.SellPack(), "big first");
                }
                if (pike.Count > 0)
                {
                    // bounty ore is worth about three times as much to Pike, so it doesn't go in with the rest
                    var jobs = pike.Distinct().Select(G.JobFor).ToList();
                    double extra = pike.Sum(k => (double)Stats.Sell(k));
                    var t = Tile(b, "bounty", "Put by for Captain Pike", string.Join("\n", jobs.Select(j => $"{Content.Some(pike.Count(k => k == "ore_" + j.target), "ore_" + j.target)}. That makes {Math.Min(j.need, G.Has(j))} of {j.need}, and he pays ${Money(j.pay * Stats.BountyMul)}.")), "full");
                    if (sale.Count == 0) t.B("Leave it with Marge for Pike", () => G.SellPack(), "first");
                    t.B($"Sell it anyway  +${Money(extra)}", () => soldHere += G.SellPutBy(), "alt");
                }
            }
            else if (soldHere > 0)
                Tile(b, "bounty_sell", $"Sold for ${Money(soldHere)}!", "Your pack is empty. Dex sells upgrades across the boardwalk at the Gearworks.", "full on");
            else Tile(b, "gear_pack", "Your pack is empty", "Dig up ore in Lot 9 and bring it here.", "full");
            var spare = G.SpareIngots();
            if (spare.Count > 0)
            {
                var ti = Tile(b, "ingot", $"{spare.Count} spare ingots at Juni's worth ${Money(G.IngotWorth)}", Summary(spare) + "\nIngots for Juni's open orders are kept back.", "full");
                ti.B($"Sell ingots  +${Money(G.IngotWorth)}", () => G.SellIngots(), "");
            }
            Live(b, () => $"Hot Picks  ·  new picks in {Time2(S.hotUntil - S.clock)}", "section");
            b.L("These sell for more today. Marge's customers are fickle.", "note");
            var gr = b.E("grid");
            foreach (var h in S.hot)
            {
                var o = Content.OreOf(h.ore);
                float mul = 1 + (h.mul - 1) * Stats.Mul("hot");
                var x = Tile(gr, "ore_" + o.id, $"{o.name}  ×{mul:0.0}", $"${Money(Stats.Sell("ore_" + o.id))} each\n{o.min:0}–{o.max:0} m down", "gold small");
            }
            b.L("Price list", "section");
            var gl = b.E("grid");
            foreach (var o in Content.Ores.Where(o => S.seenOres.Contains(o.id)))
                Tile(gl, "ore_" + o.id, o.name, $"${Money(Stats.Sell("ore_" + o.id))} · {o.min:0}–{o.max:0} m · sold {S.Stat("sold_" + o.id):0}", "small");
            int unknown = Content.Ores.Count(o => !S.seenOres.Contains(o.id));
            if (unknown > 0) b.L($"{unknown} more ores are still down there somewhere.", "note");
        }

        static string Summary(IEnumerable<string> keys) =>
            string.Join(", ", keys.GroupBy(k => k).OrderByDescending(g => Content.Worth(g.Key) * g.Count()).Select(g => $"{Content.Some(g.Count(), g.Key)}"));

        // ---------------------------------------------------------------- Dex's Gearworks
        void DexScreen()
        {
            var p = Panel("dex", "Dex's Gearworks", "\"Safety third!\"");
            var sale = Goal.All();
            var b = Tabs(p, t => sale.Count(g => g.Ready && g.shop == "dex" && TabOf(g.id) == t), ("gun", "Dig-gun"), ("gear", "Gear"), ("items", "Supplies"), ("charms", "Charms"));
            switch (tab)
            {
                case "gun":
                {
                    var gr = b.E("grid");
                    GearCard(gr, Content.GearOf("motor"));
                    // what you dig with and what you're saving for come first; heads you've outgrown sink to the bottom
                    var next = Goal.NextHead;
                    foreach (var h in Content.Heads.OrderBy(x => S.head == x.id ? 0 : x == next ? 1 : S.heads.Contains(x.id) ? 2 : 3)
                                                   .ThenBy(x => S.heads.Contains(x.id) ? -x.tier : x.tier))
                        HeadCard(gr, h, next);
                    b.L($"Every head you take to size {Content.MaxSize} is mastered: all of them dig {Stats.MasteryBonus * 100:0}% faster for good. {Stats.Mastered} of {Content.Heads.Length} mastered.", "note");
                    break;
                }
                case "gear":
                {
                    var gg = b.E("grid");
                    bool Hidden(GearDef g) => S.maxDepth < g.minDepth && S.Gear(g.id) == 0;
                    foreach (var g in Content.Gear.Where(g => g.id != "motor" && !Hidden(g))) GearCard(gg, g);
                    foreach (var g in Content.Gear.Where(Hidden)) Tile(gg, null, "???", $"Dig past {g.minDepth} m to unlock.", "dim small");
                    break;
                }
                case "items":
                    var gi = b.E("grid");
                    foreach (var it in Content.Items)
                    {
                        if (S.maxDepth < it.minDepth) continue;
                        // the count sits under the blurb: in the title it pushed longer names onto two lines
                        var t = Tile(gi, "item_" + it.id, it.name, $"{it.blurb}\nCarrying {S.Items(it.id)} of {it.max}", "");
                        if (S.Items(it.id) >= it.max) { Full(t); continue; }
                        var r = t.E("row");
                        Buy(r, "+1", G.ItemCost(it), () => G.BuyItem(it, 1));
                        if (it.max - S.Items(it.id) >= 5) Buy(r, "+5", G.ItemCost(it) * 5, () => G.BuyItem(it, 5));
                    }
                    b.L(In.Say(In.Device == Device.Keys ? "Use supplies with [SIG]. Pick with 1–0 or the scroll wheel." : "Use supplies with [SIG]. Pick with [SWAP]."), "note");
                    break;
                case "charms":
                    b.L($"Wear up to {Stats.CharmSlots} charm{(Stats.CharmSlots > 1 ? "s" : "")}. More slots come from the Mayor's projects. Most charms are only found in chests.", "note");
                    var gc = b.E("grid");
                    foreach (var c in Content.Charms)
                    {
                        bool own = S.charms.Contains(c.id), worn = S.worn.Contains(c.id);
                        if (!own && c.price <= 0) continue;
                        var t = Tile(gc, "charm_" + c.id, c.name + (worn ? "  (worn)" : ""), c.blurb, worn ? "on" : "");
                        if (!own) Buy(t, "Buy", Stats.UpCost(c.price), () => G.BuyCharm(c), "", "charm_" + c.id);
                        else t.B(worn ? "Take off" : "Wear", () => G.Wear(c.id), worn ? "alt" : "mint");
                    }
                    int hidden = Content.Charms.Count(c => c.price <= 0 && !S.charms.Contains(c.id));
                    if (hidden > 0) b.L($"{hidden} charms are still buried in chests.", "note");
                    break;
            }
            bought = null;
        }
        static string TabOf(string goal) => goal == "gear_motor" || goal.StartsWith("head_") || goal.StartsWith("size_") ? "gun" : goal.StartsWith("charm_") ? "charms" : "gear";

        static string Green(string s) => $"<color=#5fe3b0>{s}</color>";
        static string Now(string now, string next, string unit) => next == null ? $"{now} {unit}" : $"{now}  ›  {Green(next)} {unit}";

        /// The picture, the name, what it does now and after one more level, and the button beside them. Room underneath for abilities.
        (VisualElement card, VisualElement side) Card(VisualElement grid, string icon, string title, string blurb, string now, string cls)
        {
            var t = grid.E("tile wide upgrade " + cls);
            var r = t.E("row");
            r.E("plate").Ic(icon);
            var c = r.E("col grow words");
            c.L(title, "t");
            c.L(In.Say(blurb), "d");
            c.L(now, "now h");
            return (t, r.E("side"));
        }
        /// Level pips. The ones that bring an ability stand out, and the one just bought pops in.
        static void Steps(VisualElement p, int lv, int max, bool fresh, params int[] special)
        {
            var r = p.E("pips");
            for (int i = 1; i <= max; i++)
            {
                var e = r.E("pip" + (i <= lv ? " on" : "") + (special.Contains(i) ? " star" : ""));
                if (fresh && i == lv) Enter(e, "fresh", 60);
            }
        }
        static void Ability(VisualElement t, Perk k, string when, bool own)
        {
            if (k == null) return;
            var r = t.E("row ability" + (own ? " own" : ""));
            r.L(when, "when");
            r.L($"<b>{k.name}</b>  {In.Say(k.blurb)}", "what wrap");
        }

        void GearCard(VisualElement grid, GearDef g)
        {
            int lv = S.Gear(g.id);
            string goal = "gear_" + g.id;
            bool none = lv == 0 && g.values[0] == 0;   // a jetpack you don't have yet
            string V(int i) => g.id == "pack" ? (g.values[i] + Stats.Add("pack")).ToString("0") : g.values[i].ToString("0.##");
            string now = none ? "Not bought yet" : Now(V(lv), lv < 10 ? V(lv + 1) : null, g.unit);
            var (t, side) = Card(grid, g.Icon, g.name, g.blurb, now, S.goal == goal ? "gold" : "");
            Steps(t.Q(className: "words"), lv, 10, bought == goal, 5, 10);
            if (lv < 10) Buy(side, none ? "Buy" : "Upgrade", G.GearCost(g), () => G.BuyGear(g), "", goal);
            else side.L("Maxed", "chip mint inline");
            Ability(t, g.five, "Level 5", lv >= 5);
            Ability(t, g.ten, "Level 10", lv >= 10);
        }

        void HeadCard(VisualElement grid, HeadDef h, HeadDef next)
        {
            bool own = S.heads.Contains(h.id), on = S.head == h.id;
            int size = S.HeadSize(h.id);
            string goal = (own ? "size_" : "head_") + h.id;
            string Wide(HeadDef d, int s) => (d.Radius(s) * 2 * Stats.Mul("digSize")).ToString("0.0");
            string now = own ? Now(Wide(h, size), size < Content.MaxSize ? Wide(h, size + 1) : null, "m bites") : Now(Wide(Stats.Head, S.HeadSize(S.head)), Wide(h, 1), "m bites");
            var (t, side) = Card(grid, "head_" + h.id, h.name, $"{h.blurb} Digs down to {h.Deepest:0} m.", now,
                                 (on ? "on" : S.goal == goal || !own && h == next ? "gold" : "") + (!own && h != next ? " dim" : ""));
            if (on) t.Q<Label>(null, "t").text += $"  <size=70%>{Green("in use")}</size>";
            if (own)
            {
                Steps(t.Q(className: "words"), size, Content.MaxSize, bought == goal, Content.MaxSize);
                if (size < Content.MaxSize) Buy(side, "Wider", G.SizeCost(h), () => G.LevelHead(h), "", goal);
                else side.L("Mastered", "chip mint inline");
                if (!on) side.B("Use this", () => G.Equip(h.id), "alt");
            }
            else Buy(side, "Buy", G.HeadCost(h), () => G.BuyHead(h), "", goal);
            if (h.trick != null) Ability(t, new Perk { name = h.trick, blurb = h.trickBlurb }, "Trick", own);
        }

        // ---------------------------------------------------------------- Prof. Finch's museum
        void FinchScreen()
        {
            var p = Panel("finch", "Burrowbay Museum", Stats.MuseumRate > 0
                ? $"Exhibits earn ${Money(Stats.MuseumRate)} a minute, even while you dig (and up to {Stats.OfflineHours:0} h while you're away)."
                : "Donate the odd things you dig up. Every exhibit pays you a little each minute, even while you're away.");
            var b = Body(p);
            var satchel = G.Satchel;
            if (satchel.Count > 0)
            {
                b.L("In your satchel", "section");
                var gs = b.E("grid");
                bool first = true;
                foreach (var r in satchel)
                {
                    var rd = Content.RelicOf(r);
                    var set = Content.SetOf(rd.set);
                    var t = Tile(gs, "relic_" + r, rd.name, $"{set.name}\n+${Money(Content.MuseumRate(set) * Stats.Mul("museum"))}/min", "gold");
                    t.B("Donate", () => G.Donate(r), first ? "first" : "");
                    first = false;
                }
                if (satchel.Count > 1) b.B("Donate everything", () => { foreach (var r in satchel) G.Donate(r); }, "mint");
            }
            b.L($"Collection  {S.donated.Count}/60", "section");
            foreach (var set in Content.Sets)
            {
                var rs = Content.Relics.Where(r => r.set == set.id).ToList();
                int have = rs.Count(r => S.donated.Contains(r.id));
                bool done = have == rs.Count;
                var t = b.E("tile full" + (done ? " on" : ""));
                var hr = t.E("row");
                hr.L($"{set.name}", "t grow");
                hr.L(done ? $"COMPLETE · {set.perk} · income ×2" : $"{have}/{rs.Count} · complete for: {set.perk}", "small");
                var row = t.E("row");
                foreach (var r in rs)
                {
                    bool d = S.donated.Contains(r.id), found = S.relics.Contains(r.id);
                    var cell = row.E("col");
                    // the set's relics share the row, however wide the panel is at this screen size and interface scale
                    cell.style.flexGrow = 1; cell.style.flexBasis = 0; cell.style.minWidth = 0; cell.style.alignItems = Align.Center; cell.style.marginLeft = cell.style.marginRight = 4;
                    var ic = cell.Ic(d || found ? "relic_" + r.id : "relic_" + r.id + "_sil", "exhibit" + (d || found ? "" : " unknown"));
                    cell.L(d ? r.name : found ? r.name + " (satchel)" : $"??? ({r.min:0}–{r.max:0} m)", "small c wrap").style.flexShrink = 0;
                }
            }
        }

        // ---------------------------------------------------------------- Juni's forge
        void JuniScreen()
        {
            var p = Panel("juni", "Juni's Forge", "Smelt metal ore into ingots (worth 65% more), or fill commissions for big money.");
            var b = Tabs(p, ("smelt", "Smelting"), ("commission", "Commissions"));
            // jobs running
            b.L($"Forge slots  {S.forge.Count}/{Stats.ForgeSlots}", "section");
            var gj = b.E("grid");
            foreach (var j in S.forge)
            {
                string name = j.kind == "smelt" ? $"{j.n}× {Content.OreOf(j.id).name} ingot" : Content.Recipes.First(r => r.id == j.id).name;
                var t = Tile(gj, j.kind == "smelt" ? "ingot" : "recipe_" + j.id, name, $"Ready in {Time2(j.end - S.clock)}", "on");
                var job = j;
                liveLabels.Add((t.Q<Label>(null, "d"), () => $"Ready in {Time2(job.end - S.clock)}"));
                var bar = t.Bar();
                Func<float> frac = () => (float)((S.clock - job.start) / Math.Max(1, job.end - job.start));
                bar.f.Frac(frac());
                liveBars.Add((bar.f, frac));
            }
            for (int i = S.forge.Count; i < Stats.ForgeSlots; i++) Tile(gj, null, "Empty slot", "Start a job below.", "dim small");

            int packOres = S.pack.Count(k => k.StartsWith("ore_"));
            if (packOres > 0)
            {
                var st = Tile(b, "gear_pack", $"Stash your pack here ({packOres})", "Juni keeps ore and ingots safe for smelting, commissions and Pike's bounties.", "full");
                st.B("Stash pack", G.Stash, "first");
            }
            if (tab == "smelt")
            {
                b.L("Your stock", "section");
                var gs = b.E("grid");
                var groups = S.stock.GroupBy(k => k).OrderBy(g => g.Key).ToList();
                if (groups.Count == 0) b.L("Nothing stashed yet. Bring metal ore up in your pack and stash it here, then pick what to smelt.", "note");
                foreach (var g in groups)
                {
                    bool ore = g.Key.StartsWith("ore_");
                    string id = ore ? g.Key.Substring(4) : g.Key.Substring(6);
                    var od = Content.OreOf(id);
                    var t = Tile(gs, ore ? g.Key : "ingot", $"{g.Count()}× {Content.NameOf(g.Key)}", $"${Money(Stats.Sell(g.Key))} each", "");
                    if (ore && od.metal)
                    {
                        var r = t.E("row");
                        r.B("Smelt 1", () => G.Smelt(id, 1), G.ForgeFree ? "" : "off");
                        if (g.Count() > 1) r.B($"Smelt {g.Count()}", () => G.Smelt(id, g.Count()), G.ForgeFree ? "mint" : "off");
                    }
                }
            }
            else
            {
                b.L("Commissions pay 2.4× what the materials are worth. Each customer only orders once.", "note");
                var gc = b.E("grid");
                foreach (var r in Content.Recipes)
                {
                    if (S.maxDepth < r.minDepth * .8f && !r.story) continue;
                    if (r.story && !S.gatesOpen.Contains(4)) continue;
                    bool done = S.commissionsDone.Contains(r.id);
                    string needs = string.Join("\n", r.needs.Select(n => $"{G.StockOf(n.id)}/{n.n} {Content.NameOf(n.id)}"));
                    var t = Tile(gc, "recipe_" + r.id, r.name + (done ? "  ·  Done" : ""), $"For {r.who}\n{needs}", "wide" + (done ? " dim" : r.story ? " gold" : ""));
                    if (done) continue;
                    t.L(r.story ? "Takes " + Time2(r.time / Stats.ForgeSpeed) : $"Pays ${Money(Content.RecipePay(r) * Stats.CommissionMul)} · {Time2(r.time / Stats.ForgeSpeed)}", "small gold");
                    t.B("Forge it", () => G.Commission(r), G.CanCommission(r) ? "mint" : "off");
                }
            }
        }

        // ---------------------------------------------------------------- the Mayor's kiosk
        void MayorScreen()
        {
            var p = Panel("mayor", "Town Projects", "Mayor Pudge's grand plans. Every project makes digging better for good.");
            var b = Body(p);
            int nb = Content.Projects.Count(x => S.Has(x.id));
            b.L(nb == Content.Projects.Length ? $"Every project built  ·  {nb} of {nb}. Burrowbay's never looked better." : $"{nb} of {Content.Projects.Length} built", "section");
            var gp = b.E("grid");
            // fundable first, then ones still locked, then what's already built
            foreach (var pr in Content.Projects.OrderBy(x => S.Has(x.id) ? 2 : G.ProjectOpen(x) ? 0 : 1))
            {
                bool built = S.Has(pr.id);
                bool open = G.ProjectOpen(pr);
                int seal = G.SealAbove(pr);
                string why = built ? "" : pr.needs != null && !S.Has(pr.needs) ? $"Needs {Content.Projects.First(x => x.id == pr.needs).name} first."
                           : S.maxDepth < pr.depth * .8f ? $"Dig to {pr.depth * .8f:0} m first." : seal > 0 ? $"Open the seal at {Content.Gates[seal - 1]:0} m first." : "";
                var t = Tile(gp, "project_" + pr.id, pr.name, pr.blurb + (why.Length > 0 ? "\n" + why : ""), "wide" + (built ? " on" : open ? "" : " dim"));
                if (built) { t.L("Built", "chip mint"); t.AddToClassList("chipped"); }
                else if (open) Buy(t, "Fund it", Stats.ProjectCost(pr), () => G.Build(pr), "", "project_" + pr.id);
            }
            if (S.endings.Count > 0)
            {
                b.L("A New Tide", "section");
                b.L($"Start the island over with everything you've learned. You keep your level, knacks, found charms and endings, and earn {Story.PearlsNow} Tide Pearls (+4% income and +2% dig speed each, forever). You have {S.pearls}.", "note");
                b.B($"Begin a New Tide (+{Story.PearlsNow} pearls)", () => Confirm("tide_pearl", "Begin a New Tide?", $"Money, gear, relics and the lot start over on a fresh island. You keep your level, knacks, charms and pearls, plus {Story.PearlsNow} new ones.", "Begin the Tide", "Not yet", () => { Close(); screen = null; layer.Show(false); Story.NewTide(); }), "coral big");
            }
        }

        // ---------------------------------------------------------------- Captain Pike's bounty board
        void PikeScreen()
        {
            var p = Panel("pike", "Bounty Board", $"Captain Pike pays for jobs done. {S.bountiesDone} bounties finished.");
            var b = Body(p);
            var gb = b.E("grid");
            // the ones you can turn in right now come first
            foreach (var bo in S.bounties.OrderBy(x => G.CanTurnIn(x) ? 0 : 1).ToList())
            {
                bool gold = !string.IsNullOrEmpty(bo.story);
                bool ready = G.CanTurnIn(bo);
                double have = G.Has(bo);
                string prog = bo.kind == "sell" ? $"${Money(Math.Min(have, bo.need))} of ${Money(bo.need)}" : $"{Math.Min(have, bo.need):0} of {bo.need}";
                var t = Tile(gb, bo.kind == "ore" ? "ore_" + bo.target : "bounty_" + bo.kind, bo.title, bo.line, "wide" + (gold ? " gold" : ready ? " on" : ""));
                if (ready) { t.L("Ready", "chip mint"); t.AddToClassList("chipped"); }
                else if (gold) { t.L("Story", "chip sun"); t.AddToClassList("chipped"); }
                var pr = t.E("row prog");
                pr.Bar("grow" + (ready ? " done" : "")).f.Frac((float)(have / Math.Max(1, bo.need)));
                pr.L(prog, "small");
                t.L($"Pays ${Money(bo.pay * Stats.BountyMul)} + {bo.xp} XP", "small gold");
                var r = t.E("row");
                r.B("Turn in", () => G.TurnIn(bo), ready ? "mint" : "off");
                if (!gold) r.B($"Swap  ${Money(G.RerollCost(bo))}", () => G.Reroll(bo), "alt");
            }
        }

        // ---------------------------------------------------------------- Pebble's Burrow
        void PebbleScreen()
        {
            var p = Panel("pebble", "Pebble's Burrow", "\"You're a long way down, surface-kid. Pebble buys, Pebble sells.\"");
            var b = Body(p);
            int ores = S.pack.Count(k => k.StartsWith("ore_"));
            double worth = G.PackWorth * .85;
            var t = Tile(b, "gear_pack", ores > 0 ? $"Sell {ores} finds for ${Money(worth)} (85%)" : "Nothing to sell", "Saves you the trip up.", "full");
            if (ores > 0) t.B("Sell to Pebble", () => G.SellDeep(), "first");
            b.L("Supplies", "section");
            var gi = b.E("grid");
            foreach (var it in Content.Items)
            {
                if (S.maxDepth < it.minDepth) continue;
                var x = Tile(gi, "item_" + it.id, it.name, $"{it.blurb}\nCarrying {S.Items(it.id)} of {it.max}");
                if (S.Items(it.id) >= it.max) { Full(x); continue; }
                Buy(x, "+1", G.ItemCost(it) * 1.2f, () => { bool ok = G.BuyItem(it, 1, 1.2f); if (ok) Talk.Bark("pebble.buy"); return ok; });
            }
            var lifts = b.E("row");
            if (S.Has("lift_3") || S.Has("lift_2")) b.B("Take the lift up", () => Show("lift"), "alt");
        }

        // ---------------------------------------------------------------- the lift
        void LiftScreen()
        {
            var p = Panel(null, "Lift", "Pick a stop.", "narrow");
            var b = Body(p);
            var stops = Lift.Stops();
            foreach (var (name, depth) in stops)
            {
                bool here = Mathf.Abs(G.P.Depth - depth) < 6;
                b.B(here ? name + "  ·  you are here" : name, () => { Close(); Lift.Ride(depth); }, here ? "off" : "big");
            }
        }

        // ---------------------------------------------------------------- the Field Book
        public static void Book() { if (I) I.bookFromPause = false; Show("book"); }
        bool bookFromPause;
        static bool CanLearn => Content.Knacks.Any(k => !S.knacks.Contains(k.id) && G.KnackOpen(k) && S.knackPoints >= k.cost);
        void BookScreen()
        {
            var p = Panel(null, "Field Book", $"Level {S.level}  ·  {S.knackPoints} knack point{(S.knackPoints == 1 ? "" : "s")}  ·  Deepest {S.maxDepth:0} m");
            bool learn = CanLearn;
            var b = Tabs(p, t => t == "knacks" && learn ? S.knackPoints : 0, ("pack", "Pack"), ("knacks", "Knacks"), ("charms", "Charms"), ("journal", "Journal"), ("ores", "Ores"), ("stats", "Stats"));
            switch (tab)
            {
                case "pack":
                    b.L($"Pack  {S.pack.Count}/{Stats.Pack}  ·  worth ${Money(G.PackWorth)} at Marge's", "section");
                    b.L(In.Say(SellDirections), "note");
                    var gp = b.E("grid");
                    foreach (var g in S.pack.GroupBy(k => k))
                        Tile(gp, g.Key, $"{g.Count()}× {Content.NameOf(g.Key)}", $"${Money(Stats.Sell(g.Key))} each", "small");
                    if (G.Satchel.Count > 0)
                    {
                        b.L("Satchel (relics for Finch)", "section");
                        var gs = b.E("grid");
                        foreach (var r in G.Satchel) Tile(gs, "relic_" + r, Content.RelicOf(r).name, Content.RelicOf(r).blurb, "small");
                    }
                    var shards = Enumerable.Range(1, 4).SelectMany(n => Enumerable.Repeat("g" + n, Mathf.Max(0, Gates.Carried(n)))).ToList();
                    if (shards.Count > 0)
                    {
                        b.L("Sigil shards", "section");
                        var gh = b.E("grid");
                        foreach (var s in shards) Tile(gh, "sigil_" + s[1], $"Shard for gate {s[1]}", $"Set it in the seal at {Content.Gates[s[1] - '1']:0} m.", "small");
                    }
                    break;
                case "knacks":
                    S.pointsSeen = S.knackPoints;
                    b.L($"{S.knackPoints} point{(S.knackPoints == 1 ? "" : "s")} to spend. You get one each level. Each row needs two knacks from the row above.", "note");
                    var row = b.E("row");
                    row.style.alignItems = Align.FlexStart;
                    foreach (var (tid, tname, who) in Content.Trees)
                    {
                        var col = row.E("col grow");
                        col.L($"{tname}  ({who})", "section");
                        foreach (var k in Content.Knacks.Where(k => k.tree == tid))
                        {
                            bool have = S.knacks.Contains(k.id), open = G.KnackOpen(k);
                            var t = Tile(col, "knack_" + k.id, k.name, k.blurb, (have ? "on" : open ? "" : "dim"));
                            t.style.width = 440;
                            if (!have) t.B($"Learn ({k.cost} pt{(k.cost == 1 ? "" : "s")})", () => G.Learn(k), open && S.knackPoints >= k.cost ? "mint" : "off");
                        }
                    }
                    break;
                case "charms":
                    b.L($"Wearing {S.worn.Count}/{Stats.CharmSlots}", "section");
                    var gc = b.E("grid");
                    foreach (var c in Content.Charms.Where(c => S.charms.Contains(c.id)))
                    {
                        bool worn = S.worn.Contains(c.id);
                        var t = Tile(gc, "charm_" + c.id, c.name, c.blurb, worn ? "on" : "");
                        t.B(worn ? "Take off" : "Wear", () => G.Wear(c.id), worn ? "alt" : "mint");
                    }
                    if (S.charms.Count == 0) Tile(b, "charm_penny", "No charms yet", "Charms turn up in buried chests, and Dex sells a few at the Gearworks. You can wear " + Stats.CharmSlots + " at once.", "full small dim");
                    break;
                case "journal":
                    b.L($"Nana Ottilie's journal  {S.journal.Count}/12", "section");
                    for (int i = 1; i <= 12; i++)
                    {
                        string key = "journal_" + i;
                        if (!S.journal.Contains(key))
                        {
                            var mp = b.E("page missing");
                            mp.L($"Page {i}", "t");
                            mp.L($"Still lost. Somewhere near {Finds.JournalDepths[i - 1]:0} m.");
                            continue;
                        }
                        var pg = b.E("page");
                        pg.L($"Page {i}", "t");
                        foreach (var l in Talk.LinesOf("journal." + i)) pg.L(System.Text.RegularExpressions.Regex.Replace(l.text, @"\[[a-z ]+\]\s*", ""));
                        var replay = pg.B("Listen to Nana", () => Talk.Scene("journal." + i), "alt", "conch_phone");
                    }
                    break;
                case "ores":
                    var go = b.E("grid");
                    foreach (var o in Content.Ores)
                    {
                        bool seen = S.seenOres.Contains(o.id);
                        Tile(go, seen ? "ore_" + o.id : null, seen ? o.name : "???", seen ? $"${Money(Stats.Sell("ore_" + o.id))} · {o.min:0}–{o.max:0} m{(o.metal ? " · smeltable" : "")}" : $"Somewhere below {o.min:0} m", seen ? "small" : "dim small");
                    }
                    break;
                case "stats":
                {
                    // the headline numbers as cards, where the money came from as bars, then the collection counts
                    var top = b.E("grid");
                    Tile(top, "levelup", Time2(S.clock), "Time played", "small stat-card");
                    Tile(top, "bounty_depth", $"{S.maxDepth:0} m", "Deepest", "small stat-card");
                    Tile(top, "dig_gun", $"{S.Stat("dug") * Vox.Size * Vox.Size * Vox.Size:#,0} m³", "Ground dug", "small stat-card");
                    Tile(top, "xp", $"Level {S.level}", $"{S.knacks.Count} knacks learned", "small stat-card");
                    b.L($"Money earned  ·  ${Money(S.earned)}", "section");
                    var src = new (string name, double v)[] { ("Marge's counter", S.soldTotal), ("Pike's bounties", S.bountyTotal), ("The museum", S.museumTotal), ("Juni's forge", S.forgeTotal), ("Chests and gull banks", S.chestTotal) };
                    double most = Math.Max(1, src.Max(x => x.v));
                    foreach (var (name, v) in src)
                    {
                        var r = b.E("stat srcrow");
                        r.L(name, "sname");
                        r.Bar("grow").f.Frac((float)(v / most));
                        r.L("$" + Money(v), "gold sval");
                    }
                    b.L("Finds", "section");
                    var fg = b.E("grid");
                    Tile(fg, "museum", $"{S.relics.Count}/60", "Relics found", "small stat-card");
                    Tile(fg, "chest_pirate", S.chestsOpened.ToString(), "Chests opened", "small stat-card");
                    Tile(fg, "gull_bank", S.banksSmashed.ToString(), "Gull banks smashed", "small stat-card");
                    Tile(fg, "bounty", S.bountiesDone.ToString(), "Bounties done", "small stat-card");
                    Tile(fg, "tide_pearl", $"Tide {S.tide}", $"{S.pearls} pearls", "small stat-card");
                    Tile(fg, "bad", S.blackouts.ToString(), "Blackouts", "small stat-card");
                    Tile(fg, "journal", $"{S.endings.Count}/3", S.endings.Count == 0 ? "Endings: none yet" : "Endings: " + string.Join(", ", S.endings), "small stat-card");
                    break;
                }
            }
        }

        // ---------------------------------------------------------------- the ending
        public static void Ending() => Show("ending");
        void EndingScreen()
        {
            var p = Panel("hum", "The Heartpearl", "Grandmother Burrow is asleep. What will you do?", "narrow ending");
            var b = p.E("body flat");
            Choice(b, "ore_heartstone_shard", "Take the Heartpearl", "Be very, very rich. Grandmother Burrow sleeps forever.", "Take it", "coral first", true, () => { Leave(); Story.End("take"); });
            Choice(b, "relic_lullaby_stone", "Wake her gently", Story.CanWake ? "Nana's way. She'll carry the whole town somewhere warmer."
                   : "Nana's way. You need all 12 journal pages and the Heart of the Island set.", "Wake her", "mint", Story.CanWake, () => { Leave(); Story.End("wake"); });
            Choice(b, "recipe_seacrown", "Give her the Sea Crown", Story.CanCrown ? "A gift worthy of her. Juni made it for exactly this."
                   : "Juni could make something worthy of her, if you bring the right things.", "Crown her", "alt", Story.CanCrown, () => { Leave(); Story.End("crown"); });
            b.B("Not yet. Keep digging.", () => { Leave(); G.Recall(); }, "alt");
        }

        // one way the story can end: what it costs you, and a button if you've earned it
        static void Choice(VisualElement p, string icon, string title, string desc, string btn, string cls, bool can, Action act)
        {
            var t = Tile(p, icon, title, desc, "full choice" + (can ? "" : " dim"));
            var r = t.Q(className: "row");
            if (can) r.B(btn, act, cls + " cbtn");
            else r.L("Locked", "chip grey inline");
        }

        public static void Credits(string ending) { if (I) { I.creditsFor = ending; Show("credits"); } }
        string creditsFor;
        void CreditsScreen()
        {
            var p = Panel(null, "Burrowbay", creditsFor != null ? "Thank you for playing." : null, "narrow");
            var b = Body(p);
            if (creditsFor != null)
            {
                string end = creditsFor == "take" ? "You took the Heartpearl. The island sleeps forever, and you're the richest digger who ever lived."
                           : creditsFor == "wake" ? "Grandmother Burrow woke gently and swam the town to warmer water. Nana would be proud."
                           : "The Sea Crown fit perfectly. The island hummed a song only you could hear.";
                b.L(end, "note c");
                b.L($"Endings found: {S.endings.Count}/3. Start a New Tide from the Mayor's kiosk to earn Tide Pearls.", "note c");
            }
            foreach (var (role, who) in new[] { ("A game by", "Lot Nine Games"), ("Design, code and art", "Made with Unity and Blender"), ("Music, voices and sound", "Made with ElevenLabs"), ("Fonts", "Lilita One and Nunito, SIL Open Font License") })
            {
                b.L(role, "crole");
                b.L(who, "cname");
            }
            b.L("Thanks for digging.", "cthanks");
            b.B("Back", CreditsBack, "big first");
        }
        /// Out of a menu that Close() won't shut (the ending, the credits), back to playing.
        void Leave()
        {
            Freeze(false);
            In.Hush();
            screen = null;
            entered = null;
            layer.Clear();
            layer.Show(false);
            if (G && G.Playing) In.TakeMouse(true);
        }
        void CreditsBack()
        {
            if (creditsFor != null) { creditsFor = null; Leave(); G.Recall(); Music.Want = null; }
            else { screen = "title"; Build(); }
        }

        // ---------------------------------------------------------------- for shops opened by walking up to someone
        public static void Shop(string who)
        {
            Story.Visit(who);
            Show(who);
        }
    }
}
