using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Unity.Collections;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.UIElements;

namespace BB
{
    /// Films the game from inside it, for the trailer and the website: the title, the first dig, the shops, every dig head,
    /// the deep caverns, the Heartpearl and the finished town, each as a take of its own. It locks the clock to 30 fps and
    /// saves every frame as a JPG, the game's own sound as a WAV and the first frame of each take in takes.txt, ready for
    /// ffmpeg. Dev only: start a build with `-bb-film <folder>`, or call `BB.Director.Go()` in play mode (build/video).
    /// `-bb-takes climb,radar` films only those, `-bb-no-music` leaves the music out so a trailer can have its own, and
    /// `-bb-no-hud` leaves the interface out.
    /// With -batchmode it needs no window, so it works on a locked screen too.
    [DefaultExecutionOrder(1000)]
    public class Director : MonoBehaviour
    {
        public static Director I;
        public static bool Done { get; private set; }
        const int Fps = 30, W = 1920, H = 1080;
        const uint Seed = 9;

        string dir;
        string[] only;
        int frame;
        bool rec, audioOn;
        readonly List<float> samples = new List<float>(1 << 22);
        readonly System.Text.StringBuilder log = new System.Text.StringBuilder();
        static State S => Game.S;
        static Player P => Player.I;
        static Ground G => Ground.I;

        public static void Go()
        {
            if (I) Destroy(I.gameObject);
            Done = false;
            new GameObject("Director").AddComponent<Director>();
        }

        static string Arg(string name)
        {
            int at = Array.IndexOf(Cli.Args, name);
            return at >= 0 && at + 1 < Cli.Args.Length ? Cli.Args[at + 1] : null;
        }

        void Awake()
        {
            I = this;
            dir = Arg("-bb-film") ?? Path.GetFullPath(Path.Combine(Application.dataPath, "../../build/video"));
            only = Arg("-bb-takes")?.Split(',');
            Directory.CreateDirectory(dir);
            var frames = Path.Combine(dir, "frames");
            if (Directory.Exists(frames)) Directory.Delete(frames, true);
            Directory.CreateDirectory(frames);
            File.Delete(Path.Combine(dir, "done.txt"));
            Time.captureFramerate = Fps;
            // the interface's own little animations run on the real clock, so don't get ahead of it
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = Fps;
            if (Application.isBatchMode) Offscreen();
            if (Array.IndexOf(Cli.Args, "-bb-no-music") >= 0) Settings.Music = 0;
            bare = Array.IndexOf(Cli.Args, "-bb-no-hud") >= 0;
            audioOn = AudioRenderer.Start();
            Saves.Off = true;
            StartCoroutine(Capture());
            StartCoroutine(Script());
        }

        void OnDestroy()
        {
            if (I == this) I = null;
            Time.captureFramerate = 0;
            In.Bot = false;
            if (audioOn) AudioRenderer.Stop();
        }

        // ---------------------------------------------------------------- capture
        RenderTexture world, over, film;
        Texture2D page;
        Material lay;

        /// Without a window the camera and the interface each draw a picture of their own, and one gets laid over the other.
        void Offscreen()
        {
            static RenderTexture Blank(RenderTextureFormat f = RenderTextureFormat.ARGB32, RenderTextureReadWrite c = RenderTextureReadWrite.sRGB) { var r = new RenderTexture(W, H, 24, f, c); r.Create(); return r; }
            // the camera works in the format of what it draws to, and lava and crystals only glow if that goes past white
            world = Blank(RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear); over = Blank(); film = Blank();
            page = new Texture2D(W, H, TextureFormat.RGB24, false);
            lay = new Material(Shader.Find("Hidden/BB/Over"));
            var panel = Ui.I.doc.panelSettings;
            panel.targetTexture = over; panel.clearColor = true; panel.colorClearValue = Color.clear;
            Game.I.Cam.targetTexture = world;
        }

        /// The last thing in a frame, once everyone has moved.
        void LateUpdate()
        {
            if (!chat && Talk.I && Game.I.Playing) Talk.Stop();
            if (!film) return;
            var w = System.Diagnostics.Stopwatch.StartNew();
            Game.I.Cam.Render();
            if (w.Elapsed.TotalMilliseconds > 25) Debug.Log($"[bb] slow picture: {w.Elapsed.TotalMilliseconds:0} ms, {frame} frames in, at {P.Depth:0} m");
        }

        IEnumerator Capture()
        {
            var eof = new WaitForEndOfFrame();   // (which never comes without a window)
            int channels = AudioSettings.speakerMode == AudioSpeakerMode.Mono ? 1 : 2;
            while (true)
            {
                yield return film ? null : eof;
                if (audioOn)
                {
                    int n = AudioRenderer.GetSampleCountForCaptureFrame();
                    if (n > 0)
                    {
                        using var buf = new NativeArray<float>(n * channels, Allocator.Temp);
                        AudioRenderer.Render(buf);
                        if (rec) samples.AddRange(buf);
                    }
                }
                if (!rec) continue;
                var tex = film ? Page() : ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(dir, "frames", $"f{++frame:00000}.jpg"), tex.EncodeToJPG(93));
                if (!film) Destroy(tex);
            }
        }

        bool bare, chat;   // leave the interface out; let people talk
        Texture2D Page()
        {
            Graphics.Blit(world, film);
            if (!bare) Graphics.Blit(over, film, lay);
            var old = RenderTexture.active;
            RenderTexture.active = film;
            page.ReadPixels(new Rect(0, 0, W, H), 0, 0);
            RenderTexture.active = old;
            return page;
        }

        void WriteWav(string path)
        {
            int ch = AudioSettings.speakerMode == AudioSpeakerMode.Mono ? 1 : 2, rate = AudioSettings.outputSampleRate;
            using var w = new BinaryWriter(File.Create(path));
            int bytes = samples.Count * 2;
            w.Write("RIFF".ToCharArray()); w.Write(36 + bytes); w.Write("WAVE".ToCharArray());
            w.Write("fmt ".ToCharArray()); w.Write(16); w.Write((short)1); w.Write((short)ch);
            w.Write(rate); w.Write(rate * ch * 2); w.Write((short)(ch * 2)); w.Write((short)16);
            w.Write("data".ToCharArray()); w.Write(bytes);
            foreach (var s in samples) w.Write((short)Mathf.Clamp(s * 32767f, -32768, 32767));
        }

        // ---------------------------------------------------------------- camera helpers
        static IEnumerator Hold(float sec) { for (int i = 0, n = Mathf.RoundToInt(sec * Fps); i < n; i++) yield return null; }

        static void Aim(float yaw, float pitch)
        {
            P.yaw = yaw; P.pitch = pitch;
            P.transform.rotation = Quaternion.Euler(0, yaw, 0);
            P.head.localRotation = Quaternion.Euler(pitch, 0, 0);
        }

        /// Eases the view from one heading to another over `sec`, calling `each(t)` every frame.
        static IEnumerator Pan(float sec, float y0, float y1, float p0, float p1, Action<float> each = null)
        {
            int n = Mathf.Max(2, Mathf.RoundToInt(sec * Fps));
            for (int i = 0; i < n; i++)
            {
                float t = i / (float)(n - 1), e = t * t * (3 - 2 * t);
                Aim(Mathf.LerpAngle(y0, y1, e), Mathf.Lerp(p0, p1, e));
                each?.Invoke(t);
                yield return null;
            }
        }
        /// The same, from wherever you're looking now.
        static IEnumerator Turn(float sec, float yaw, float pitch, Action<float> each = null) => Pan(sec, P.yaw, yaw, P.pitch, pitch, each);

        static float YawTo(Vector3 from, Vector3 to) => Mathf.Atan2(to.x - from.x, to.z - from.z) * Mathf.Rad2Deg;
        static float PitchTo(Vector3 from, Vector3 to) => -Mathf.Asin((to - from).normalized.y) * Mathf.Rad2Deg;

        /// Turns toward something the way a hand does: quick when far off, easing in.
        static void Toward(Vector3 at, float speed = 5)
        {
            var eye = P.cam.transform.position;
            float k = 1 - Mathf.Exp(-speed / Fps);
            Aim(Mathf.LerpAngle(P.yaw, YawTo(eye, at), k), Mathf.Lerp(P.pitch, PitchTo(eye, at), k));
        }

        static void Quiet()
        {
            In.bFire = In.bAlt = In.bJump = In.bSprint = In.bInteract = In.bCrouch = false;
            In.bMove = In.bLook = Vector2.zero;
        }

        /// No stratum banners, tips or first-find cards while we hop around the deep.
        static void Hush()
        {
            S.tutorial = false;
            foreach (var o in Content.Ores) if (!S.seenOres.Contains(o.id)) S.seenOres.Add(o.id);
            for (int i = 1; i <= 10; i++) S.seen.Add("ch.strata." + i);
            for (int i = 1; i <= 4; i++) S.seen.Add("ch.gate_open." + i);
            S.seen.AddRange(new[] { "ch.lot9", "ch.first_sell", "ch.wreck", "ch.pebble", "ch.mayor_turn", "tip.climb", "tip.shard", "tip.pins", "tip.gadget", "tip.book" });
            typeof(Story).GetField("lastStratum", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static)?.SetValue(null, 10);
        }

        /// Dresses you as someone this far along: what you own shows in every shot.
        static void Kit(string head, int size, int gear, double money, int level, float deepest, float full = .4f)
        {
            Hush();
            var best = Content.HeadOf(head);
            S.heads = Content.Heads.Where(h => h.tier <= best.tier).Select(h => h.id).ToList();
            S.head = head;
            foreach (var h in S.heads) S.Set(S.headSize, h, h == head ? size : Content.MaxSize);
            foreach (var g in Content.Gear) S.Set(S.gear, g.id, deepest >= g.minDepth ? gear : 0);
            S.money = money; S.level = level; S.xp = 0; S.maxDepth = deepest; S.knackPoints = 0; S.goal = "";
            S.gatesOpen = Enumerable.Range(1, 4).Where(n => Content.Gates[n - 1] < deepest - 2).ToList();
            Found(S.gatesOpen.SelectMany(n => new[] { $"g{n}_0", $"g{n}_1", $"g{n}_2" }).ToArray());
            S.seen.RemoveAll(b => b.StartsWith("ch.gate."));
            foreach (int n in S.gatesOpen) S.seen.Add("ch.gate." + n);
            Stats.Dirty();
            S.pack.Clear();
            var around = Content.Ores.Where(o => o.min < deepest && o.max > deepest - 120).ToList();
            for (int i = 0; i < Mathf.RoundToInt(Stats.Pack * full); i++) S.pack.Add("ore_" + around[i * 7 % around.Count].id);
            P.hp = Stats.Hp(0); P.heat = 0; P.fuel = Stats.Fuel;
            // you'd have bought the small things on the way, and be most of the way to the next big one
            foreach (var c in Content.Charms) if (c.price > 0 && Stats.UpCost(c.price) < money * .7f && !S.charms.Contains(c.id)) S.charms.Add(c.id);
            foreach (var p in Content.Projects) if (Game.I.ProjectOpen(p) && Stats.ProjectCost(p) < money * .7f) S.projects.Add(p.id);
            Stats.Dirty();
            for (int i = 0; i < 6; i++) { var next = Goal.Current(Goal.All()); if (next == null || !next.Ready) break; S.money = Math.Round(next.cost * .83f); }
            ViewModel.Refresh(); Gates.Sync(); Pins.Sync(); Town.Sync(); Lift.Sync();
            Game.Poke();
        }

        /// The shards you've dug up so far. They're gone from the rock as well.
        static void Found(params string[] shards)
        {
            S.shards = shards.ToList();
            S.placedShards = new List<string>();
            foreach (var n in Game.I.F.Specials) if (n.kind == Kind.Shard && shards.Contains(n.key)) S.Take(n.id);
        }

        /// Leaves only ore, shards and pins near here: no chest, relic or page pops up in the middle of a take.
        static void Plain(Vector3 at, float r)
        {
            static bool Pops(Node n) => n.kind is not (Kind.Ore or Kind.Shard or Kind.Pin);
            foreach (var n in Game.I.F.Specials) if (Pops(n) && Vector3.Distance(n.p, at) < r) S.Take(n.id);
            for (float y = -r; y <= r; y += 4) for (float x = -r; x <= r; x += 4) for (float z = -r; z <= r; z += 4)
            {
                var k = Vox.ChunkOf((float3)at + new float3(x, y, z));
                if (G.Has(k)) G.Get(k).Nodes?.RemoveAll(Pops);
            }
        }

        /// Moves off camera: stops the recording while the new spot streams in, then rolls again.
        IEnumerator Cut(Vector3 at, float yaw, float pitch, bool physics = true, float settle = 1)
        {
            rec = false;
            Talk.Stop();
            Quiet();
            Plain(at, 16);
            P.enabled = true;
            P.Place(at, yaw);
            P.enabled = physics;
            Look.Depth = Mathf.Max(0, -at.y);   // skip the smoothed depth's catch-up so the set pieces are awake
            Aim(yaw, pitch);
            if (!physics && P.lantern && P.Depth > 6) { P.lantern.range = Stats.Light; P.lantern.intensity = 2.4f; P.lantern.enabled = true; }
            yield return Hold(settle);
            Talk.Stop();
            Plain(at, 16);
            Ui.Clean();
            Aim(yaw, pitch);
            yield return null;
            rec = true;
        }

        static void Press(string label)
        {
            var b = Ui.I.doc.rootVisualElement.Query(className: "btn").ToList().Find(x => x.enabledInHierarchy && x.Q<Label>(null, "bt")?.text.StartsWith(label) == true);
            if (b == null) { Debug.LogWarning("[bb] film: no button " + label); return; }
            using var e = ClickEvent.GetPooled();
            e.target = b;
            b.SendEvent(e);
        }

        static void Room(Vector3 at, float r) => G.Carve(at, r, 99, true);
        static float4 Cave(int k) => Game.Caverns(S.seed)[k];

        // ---------------------------------------------------------------- the takes
        IEnumerator Script()
        {
            yield return Hold(2);
            var takes = new (string name, Func<IEnumerator> play)[]
            {
                ("title", Title), ("arrive", Arrive), ("firstdig", FirstDig), ("climb", Climb), ("sell", Sell), ("dex", Dex),
                ("spade", () => Dig("spade", 3, 3, 1180, 6, 64, 225)), ("radar", Follow), ("pick", () => Dig("pick", 3, 5, 21400, 13, 196, 232)),
                ("seal", Seal), ("lift", Ride),
                ("den", () => Cavern(1)), ("ribs", () => Cavern(2)), ("lava", () => Cavern(3)),
                ("auger", () => Dig("auger", 3, 7, 262000, 24, 462, 218)), ("glow", () => Cavern(4)), ("wreck", () => Cavern(5)),
                ("lance", () => Dig("lance", 3, 8, 2100000, 33, 702, 228)), ("geode", () => Cavern(6)), ("machine", () => Cavern(7)),
                ("quake", () => Dig("quake", 2, 9, 6400000, 41, 905, 222)), ("pin", Pin), ("heart", Heart),
                ("town", Deck), ("museum", Museum), ("lot", Lot), ("fly", Fly), ("island", Island), ("end", End),
            };
            foreach (var (name, play) in takes)
            {
                if (only != null && !only.Contains(name)) continue;
                if (!Game.I.Playing && name != "title" && name != "arrive" && name != "end") yield return New();
                int from = frame + 1, sound = samples.Count;
                rec = false;
                chat = name is "arrive" or "dex" or "pin";
                yield return play();
                rec = false;
                yield return null;
                log.AppendLine($"{name} {from} {frame} {sound} {samples.Count}");
                Debug.Log($"[bb] take {name}: frames {from} to {frame}");
            }
            if (samples.Count > 0) WriteWav(Path.Combine(dir, "audio.wav"));
            File.WriteAllText(Path.Combine(dir, "takes.txt"), log.ToString());
            File.WriteAllText(Path.Combine(dir, "done.txt"), $"frames={frame} audio={samples.Count}");
            Debug.Log($"[bb] director done: {frame} frames, {samples.Count} samples");
            Done = true;
            Destroy(gameObject);
            if (!Application.isEditor) Application.Quit();
        }

        static IEnumerator New()
        {
            Ui.Play(true);
            while (!Game.I.Playing) yield return null;   // it begins behind a fade
            // the same island every time, so a take can be shot again
            S.seed = Seed;
            G.Seed = Seed;
            G.Shape(Game.Caverns(Seed), Content.Gates);
            Game.I.F.Begin(G, Seed);
            G.Reset(false);
            Deep.Build(Game.Caverns(Seed));
            Gates.Sync(); Pins.Sync();
            In.Bot = true;
            Game.I.God = true;
            Quiet();
            yield return Hold(1);
        }

        IEnumerator Title()
        {
            Ui.Title();   // again, now that saves are off: it's your first time here
            yield return Hold(1.2f);
            rec = true;
            yield return Hold(4);
        }

        /// A new game: Pike meets you on the boardwalk and you walk down to Lot 9.
        IEnumerator Arrive()
        {
            yield return New();
            var start = new Vector3(0, Town.Deck + .1f, 30);
            var pike = Town.Folk["pike"].transform.position + Vector3.up * 1.4f;
            yield return Cut(start, 175, 2);
            Talk.Scene("ch.arrival");
            yield return Turn(1.6f, YawTo(start, pike), 3);
            yield return Hold(1.3f);
            yield return Turn(.9f, 180, 7);
            In.bMove = Vector2.up;
            yield return Turn(3.4f, 180, 16);
            Quiet();
        }

        IEnumerator FirstDig()
        {
            S.tutorial = true;
            var glass = (Vector3)Game.I.F.FirstGlass.p;
            var at = new Vector3(glass.x, .2f, glass.z + 1.9f);
            yield return Cut(at, 180, 24);
            yield return Pan(.9f, 180, 180, 24, 48);
            In.bFire = true;
            for (int i = 0; i < 60 && !S.Taken(Game.I.F.FirstGlass.id); i++) { Toward(glass, 6); yield return null; }
            yield return Turn(1.1f, 172, 62);
            In.bMove = new Vector2(0, .35f);
            yield return Turn(1.6f, 205, 64);
            yield return Turn(1.6f, 160, 60);
            yield return Turn(1.6f, 185, 66);
            Quiet();
            yield return Hold(.3f);
        }

        /// Out of a hole you dug, by hand.
        IEnumerator Climb()
        {
            Kit("spade", 2, 3, 310, 4, 46, .9f);
            var c = new Vector3(5, 0, 2);
            for (float y = .8f; y > -8.5f; y -= .7f) Room(c + new Vector3(Mathf.Sin(y * 1.7f) * .4f, y, Mathf.Cos(y * 1.3f) * .3f), 1.35f);
            yield return Cut(c + Vector3.down * 9, 0, -20, true, 1.5f);
            yield return Turn(.7f, 0, -48);
            In.bMove = Vector2.up; In.bJump = true;
            for (int i = 0; i < 150 && P.transform.position.y < .05f; i++)
            {
                float up = Mathf.InverseLerp(-4, 0, P.transform.position.y);
                Aim(Mathf.Sin(i * .05f) * 4, Mathf.Lerp(P.pitch, Mathf.Lerp(-48, 4, up), .12f));
                yield return null;
            }
            In.bJump = false;
            yield return Turn(.8f, 4, 0);
            Quiet();
            yield return Turn(.9f, 22, -2);
        }

        /// Up to the counter, and the shop opens.
        IEnumerator Visit(string who, float side)
        {
            var keeper = Town.Folk[who].transform;
            var at = keeper.position + keeper.forward * 6.4f + keeper.right * side;
            at.y = Town.Deck + .1f;
            float yaw = YawTo(at, keeper.position);
            yield return Cut(at, yaw + side * 6, -3);
            In.bMove = Vector2.up;
            yield return Turn(.7f, yaw, 0);
            Quiet();
            yield return Hold(.5f);
            Ui.Show(who);
        }

        IEnumerator Sell()
        {
            Kit("spade", 2, 3, 310, 4, 46, .9f);
            S.bounties.Clear();   // nothing put by: it all goes to Marge
            yield return Visit("marge", 1.2f);
            yield return Hold(1.2f);
            Press("Sell everything");
            yield return Hold(1.6f);
            rec = false;
            Ui.Close();
        }

        IEnumerator Dex()
        {
            Kit("trowel", 3, 2, 345, 3, 38, 0);
            S.money = 345; S.goal = "head_spade"; Game.Poke();
            yield return Visit("dex", -1.2f);
            yield return Hold(1.6f);
            Press("Buy");
            yield return Hold(1.5f);
            Ui.Close();
            yield return Hold(1.2f);
        }

        /// One dig head at work in the rock it was made for.
        IEnumerator Dig(string head, int size, int gear, double money, int level, float depth, float yaw)
        {
            Kit(head, size, gear, money, level, depth + 6, .15f);
            var at = new Vector3(7, -depth, 7);
            Room(at + Vector3.up * 1.2f, 2.3f);
            Room(at + Vector3.up * 1.2f + Quaternion.Euler(0, yaw, 0) * Vector3.forward * 2, 1.9f);
            yield return Cut(at, yaw, 10, true, 1.5f);
            In.bFire = true;
            In.bMove = new Vector2(0, .5f);
            yield return Pan(1.7f, yaw, yaw + 24, 10, 0);
            yield return Pan(2.1f, yaw + 24, yaw - 14, 0, 16);
            Quiet();
            yield return Hold(.2f);
        }

        /// The radar finds a sigil shard in the rock. Follow the ring and dig it out.
        IEnumerator Follow()
        {
            Kit("pick", 4, 6, 18900, 12, 179);
            Found("g1_0");
            S.seen.Add("ch.gate.1");   // you've stood on the seal, so the radar knows its shards
            var shard = Game.I.F.Specials.First(n => n.key == "g1_1");
            var p = (Vector3)shard.p;
            // seven metres off, on the side away from the edge of the lot
            var away = new Vector3(-p.x, 0, -p.z).normalized;
            var at = p + away * 7 + Vector3.up * .2f;
            for (float k = 0; k < 2.2f; k += .6f) Room(at + away * k + Vector3.up * .6f, 1.9f);
            yield return Cut(at + away * 1.4f + Vector3.down * 1.1f, YawTo(at, p) - 55, 12, true, 1.5f);
            yield return Turn(1.3f, YawTo(P.transform.position, p), PitchTo(P.cam.transform.position, p));
            yield return Hold(.5f);
            In.bFire = true; In.bMove = Vector2.up;
            for (int i = 0; i < 200 && !S.Taken(shard.id); i++) { Toward(p); yield return null; }
            Quiet();
            yield return Hold(1.6f);
        }

        IEnumerator Seal()
        {
            Kit("auger", 2, 6, 118000, 19, 596);
            Found("g1_0", "g1_1", "g1_2", "g2_0", "g2_1", "g2_2", "g3_0", "g3_1", "g3_2");
            S.placedShards = new List<string> { "g3_0", "g3_1" };
            S.seen.Add("ch.gate.3");
            Gates.Sync();
            var c = new Vector3(0, -Content.Gates[2] + 3, 0);
            for (int i = 0; i < 6; i++) { float a = i * Mathf.PI / 3; Room(c + new Vector3(Mathf.Sin(a) * 3.2f, .6f, Mathf.Cos(a) * 3.2f), 3); }
            Room(c + Vector3.up, 4);
            yield return Cut(c + new Vector3(0, -1.2f, -4.9f), 0, 34, true, 2);
            yield return Turn(.9f, 4, 38);
            Gates.Offer(3);
            yield return Turn(4.2f, -6, 46);
        }

        IEnumerator Ride()
        {
            Kit("pick", 4, 6, 33000, 15, 290, 0);
            foreach (var l in new[] { "lift_1", "lift_2" }) if (!S.projects.Contains(l)) S.projects.Add(l);
            Town.Sync(); Lift.Sync();
            yield return Cut(Lift.Shaft + Vector3.up * .3f, 180, 4, true, 2);
            Lift.Ride(270);
            yield return Turn(2.2f, 150, 12);
            yield return Turn(2.6f, 200, 6);
            while (Game.I.Riding) yield return null;
            yield return Hold(.3f);
        }

        /// A hole anyone would be proud of: 58 metres, wide open to the sky.
        static readonly Vector3 Hole = new Vector3(3, 0, -4);
        static void DigPit() { for (float y = 1; y > -58; y -= 2) Room(Hole + new Vector3(Mathf.Sin(y * .4f) * .8f, y, Mathf.Cos(y * .3f) * .8f), Mathf.Lerp(4, 5.6f, (y + 58) / 59)); }

        /// Out of it on the jetpack, through every layer, till the whole town lies under your boots.
        IEnumerator Fly()
        {
            Built();
            S.bounties.Clear();
            DigPit();
            for (float y = 0; y > -64; y -= 8) Plain(Hole + Vector3.up * y, 12);
            yield return Cut(Hole + Vector3.down * 57, -20, -72, true, 3);
            In.bJump = true;
            for (int i = 0; i < 260 && P.transform.position.y < 15; i++)
            {
                float up = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(-16, 9, P.transform.position.y));
                Aim(Mathf.Lerp(-20 + i * .12f, 4, up), Mathf.Lerp(-72, 17, up));
                if (P.transform.position.y > 4) In.bMove = new Vector2(0, .5f);
                yield return null;
            }
            yield return Turn(1.6f, 14, 22);
            Quiet();
        }

        /// The finished town from the air, with nothing written over it.
        IEnumerator Island()
        {
            Built();
            Quiet();
            In.Bot = false;
            Game.I.Quit();
            yield return Hold(2);
            bool was = bare;
            bare = true;
            rec = true;
            yield return Hold(8);
            rec = false;
            bare = was;
        }

        /// The set pieces: the smugglers' den, whale ribs, lava hall, glowmoss, the wreck, the geode and the old machine, each
        /// from the side it looks best from.
        IEnumerator Cavern(int k)
        {
            var (head, gear, money, level) = k switch { 1 => ("pick", 4, 7200d, 10), 2 => ("pick", 5, 24300d, 14), 3 => ("pick", 6, 47800d, 17), 4 => ("auger", 7, 214000d, 23), 5 => ("auger", 8, 655000d, 27), 6 => ("lance", 8, 1840000d, 32), _ => ("lance", 9, 3900000d, 37) };
            var cv = Cave(k);
            Kit(head, 4, gear, money, level, -cv.y + 12);
            float from = 45 * k switch { 1 or 5 => 5, 2 => 6, _ => 3 };
            var mid = new Vector3(cv.x, cv.y - cv.w * Vox.CavernFloor + 2.2f, cv.z);
            var side = Quaternion.Euler(0, from, 0) * Vector3.forward * cv.w;
            yield return Cut(mid + side * .84f, from + 182, 3, false, 2);
            yield return Pan(4, from + 182, from + 194, 3, 5, t => P.transform.position = mid + side * Mathf.Lerp(.84f, .66f, t));
        }

        /// The last iron pin, dug free.
        IEnumerator Pin()
        {
            Kit("quake", 3, 9, 8200000, 43, 950);
            for (int i = 1; i < Pins.Count; i++) S.Take(Pins.Id(i));
            Pins.Sync();
            Vector3 pin = Pins.At(0);
            // most of the way there already: what's left is on the side you're looking at
            for (int i = 0; i < 5; i++) Room(pin + new Vector3(-2.6f - i % 2 * 1.4f, 3.6f - i * 1.9f, (i % 3 - 1) * 1.1f), 2.4f);
            yield return Cut(pin + new Vector3(-4.8f, -4.6f, 0), 78, -18, true, 2);
            In.bFire = true;
            yield return Turn(1.1f, 98, -8);
            for (int i = 0; i < 6; i++) { float a = i * Mathf.PI / 3; for (float y = -3.6f; y < 3.4f; y += 1.6f) Room(pin + new Vector3(Mathf.Sin(a) * 1.9f, y, Mathf.Cos(a) * 1.9f), 1.3f); }
            yield return Turn(.5f, 90, -16);
            Quiet();
            yield return Turn(1.1f, 90, -24);
            yield return Turn(1.8f, 90, -52);
        }

        IEnumerator Heart()
        {
            Kit("quake", 5, 10, 12600000, 47, 999);
            for (int i = 0; i < Pins.Count; i++) S.Take(Pins.Id(i));   // the Heartpearl only lights up once she's free
            S.seen.Add("ch.heart");
            Pins.Sync();
            var cv = Cave(8);
            yield return Cut(new Vector3(cv.x, cv.y + .6f, cv.z - 10.5f), -20, -4, false, 2);
            yield return Pan(5, -20, 15, -4, -12);
        }

        /// Back up top: every project built and the museum full.
        static void Built()
        {
            Kit("quake", 5, 10, 18400000, 50, 999);
            foreach (var p in Content.Projects) if (!S.projects.Contains(p.id)) S.projects.Add(p.id);
            foreach (var r in Content.Relics) { if (!S.relics.Contains(r.id)) S.relics.Add(r.id); if (!S.donated.Contains(r.id)) S.donated.Add(r.id); }
            Stats.Dirty();
            Town.Sync();
            Lift.Sync();
        }
        IEnumerator Deck()
        {
            Built();
            yield return Cut(new Vector3(2, Town.Deck + .1f, 34), 285, 0, true, 1.5f);
            yield return Pan(4, 285, 330, 0, 4);
        }
        IEnumerator Museum()
        {
            Built();
            var museum = new Vector3(-16, Town.Deck, 45);
            var at = new Vector3(-5, Town.Deck + .1f, 40.5f);
            yield return Cut(at, YawTo(at, museum) - 14, -5, true, 1.5f);
            yield return Pan(3.4f, P.yaw, YawTo(at, museum) + 6, -5, -9);
        }
        IEnumerator Lot()
        {
            Built();
            yield return Cut(new Vector3(8, .6f, 2), -45, -6, true, 1.5f);
            yield return Pan(4, -45, 5, -6, -10);
        }
        IEnumerator End()
        {
            Quiet();
            In.Bot = false;
            if (Game.I.Playing) Game.I.Quit();
            yield return Hold(2);
            rec = true;
            yield return Hold(4);
        }
    }
}
