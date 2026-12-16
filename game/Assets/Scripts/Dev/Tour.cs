using System.Collections;
using System.Linq;
using UnityEngine;

namespace BB
{
    /// A fixed, real-time benchmark for builds (-bb-tour, usually with -bb-perf): loads a maxed-out run, then stands
    /// in each cavern for ten seconds turning slowly, then digs a long tunnel and drops down a shaft. Unlike the bot's
    /// fast mode it runs at normal speed, so the frame times are what a player would see. Quits when done.
    public class Tour : MonoBehaviour
    {
        public static void Run() => Game.I.gameObject.AddComponent<Tour>();
        public static bool DigOnly;   // skip the caverns: just the tunnel and the shaft (for profiling in the editor)

        IEnumerator Start()
        {
            Saves.Off = true;
            Ui.Play(true);
            yield return new WaitForSeconds(3);
            Talk.Stop();
            Max();
            var P = Game.I.P;
            var g = Ground.I;
            var caverns = Game.Caverns(Game.S.seed);
            Debug.Log("[bb] tour: " + caverns.Length + " caverns");
            if (Cli.Has("-bb-tour-menus")) { yield return Menus(); Application.Quit(); yield break; }
            int look = System.Array.IndexOf(Cli.Args, "-bb-tour-look");
            if (look >= 0) { yield return Pictures(Cli.Args[look + 1]); Application.Quit(); yield break; }
            // -bb-deep 450: just puts you in a small room that far down with everything you could own, and leaves you to it
            int deep = System.Array.IndexOf(Cli.Args, "-bb-deep");
            if (deep >= 0)
            {
                var room = new Vector3(4, -float.Parse(Cli.Args[deep + 1], System.Globalization.CultureInfo.InvariantCulture), 4);
                g.Carve(room, 2.6f, 99, true);
                P.Place(room + Vector3.down * 1.5f, 45);
                yield break;
            }

            // the surface first, then every cavern: stand off-centre and turn a full circle in ten seconds
            int stop = 0;
            foreach (var cv in DigOnly ? new Unity.Mathematics.float4[0] : caverns.Prepend(new Unity.Mathematics.float4(0, 6, 20, 14)))
            {
                // a development build records a few seconds of the profiler in the fourth stop (-bb-tour-raw path)
                int ra = System.Array.IndexOf(Cli.Args, "-bb-tour-raw");
                if (++stop == 4 && ra >= 0 && Debug.isDebugBuild) StartCoroutine(Record(Cli.Args[ra + 1]));
                if (stop == 5 && Cli.Has("-bb-tour-bisect")) { P.Place(new Vector3(cv.x - cv.w * .5f, cv.y - cv.w * .2f, cv.z - cv.w * .5f), 45); yield return Bisect(); }
                var at = new Vector3(cv.x - cv.w * .5f, cv.y - cv.w * .2f, cv.z - cv.w * .5f);
                P.Place(at, 45);
                float t = 0;
                while (t < 10)
                {
                    t += Time.deltaTime;
                    Talk.Stop();
                    P.yaw = 45 + t * 36; P.pitch = Mathf.Sin(t) * 12;
                    yield return null;
                }
            }

            // a ring tunnel at 120 m (the lot is only 32 m across), carving ahead every frame like the quake head
            bool bis = DigOnly && Cli.Has("-bb-tour-bisect");
            if (bis) StartCoroutine(Bisect());
            for (float t = 0; t < (bis ? 90 : 20); t += Time.deltaTime)
            {
                float a = t * .3f, ah = a + .25f;
                var p = new Vector3(Mathf.Cos(a) * 9, -120, Mathf.Sin(a) * 9);
                g.Carve(new Unity.Mathematics.float3(Mathf.Cos(ah) * 9, -120, Mathf.Sin(ah) * 9), 2.2f, 99, true);
                P.Place(p, 90 - (a + Mathf.PI / 2) * Mathf.Rad2Deg);
                Talk.Stop();
                yield return null;
            }

            // and a 200 m shaft, falling through fresh ground
            var start = new Vector3(6, -150, -6);
            for (float t = 0; t < 20; t += Time.deltaTime)
            {
                var p = start + Vector3.down * t * 10;
                g.Carve(new Unity.Mathematics.float3(p.x, p.y - 3, p.z), 2.5f, 99, true);
                P.Place(p, 0);
                P.pitch = -30;
                Talk.Stop();
                yield return null;
            }
            yield return new WaitForSeconds(1);
            Debug.Log("[bb] tour: done");
            if (Perf.I) Perf.I.enabled = false;
            if (!DigOnly || !Application.isEditor) Application.Quit();
        }

        /// -bb-tour-look <folder>: what this very build looks like, as pictures: the town, the sea, every layer, a seal, a pin
        /// and the shops. Works with -batchmode, so on a locked screen too. A build can lack a shader that the editor has.
        static IEnumerator Pictures(string dir)
        {
            System.IO.Directory.CreateDirectory(dir);
            const int W = 1600, H = 900;
            static RenderTexture Blank(RenderTextureFormat f = RenderTextureFormat.ARGB32, RenderTextureReadWrite c = RenderTextureReadWrite.sRGB) { var r = new RenderTexture(W, H, 24, f, c); r.Create(); return r; }
            // the camera works in the format of what it draws to, and lava and crystals only glow if that goes past white
            RenderTexture world = Blank(RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear), over = Blank(), shown = Blank();
            var P = Game.I.P;
            var cam = Game.I.Cam;
            var panel = Ui.I.doc.panelSettings;
            cam.targetTexture = world;
            panel.targetTexture = over; panel.clearColor = true; panel.colorClearValue = Color.clear;
            static Texture2D Read(RenderTexture r)
            {
                var old = RenderTexture.active;
                RenderTexture.active = r;
                var t = new Texture2D(W, H, TextureFormat.RGBA32, false);
                t.ReadPixels(new Rect(0, 0, W, H), 0, 0);
                RenderTexture.active = old;
                return t;
            }
            IEnumerator Shot(string name)
            {
                yield return new WaitForSecondsRealtime(1.6f);
                Talk.Stop();
                yield return new WaitForSecondsRealtime(.4f);
                cam.Render();
                yield return null;
                Graphics.Blit(world, shown);
                Texture2D a = Read(shown), b = Read(over);
                var pa = a.GetPixels32(); var pb = b.GetPixels32();
                for (int i = 0; i < pa.Length; i++)
                {
                    float k = 1 - pb[i].a / 255f;   // the interface is already multiplied by its alpha
                    pa[i] = new Color32((byte)Mathf.Min(255, pa[i].r * k + pb[i].r), (byte)Mathf.Min(255, pa[i].g * k + pb[i].g), (byte)Mathf.Min(255, pa[i].b * k + pb[i].b), 255);
                }
                a.SetPixels32(pa);
                System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir, name + ".png"), a.EncodeToPNG());
                Destroy(a); Destroy(b);
                Debug.Log("[bb] picture " + name);
            }
            P.Place(new Vector3(0, Town.Deck + .1f, 26), 0); yield return Shot("town");
            P.Place(new Vector3(0, Town.Deck + .1f, 26), 180); yield return Shot("lot");
            P.Place(new Vector3(26, 1, -32), 165); yield return Shot("sea");
            foreach (var l in Content.Strata)
            {
                var room = new Vector3(5, -(l.top + l.bottom) / 2, -5);
                Ground.I.Carve(room, 2.6f, 99, true);
                P.Place(room + Vector3.down * 1.5f, 200);
                yield return Shot("layer_" + l.n);
            }
            Game.S.gatesOpen.Clear(); Gates.Sync();
            var seal = new Vector3(0, -Content.Gates[0] + 2.6f, 0);
            Ground.I.Carve(seal, 3.4f, 99, true);
            P.Place(seal + Vector3.down * 1.4f, 30); P.pitch = 45; yield return Shot("seal");
            Vector3 pin = Pins.At(0);
            for (int i = 0; i < 4; i++) Ground.I.Carve(pin + new Vector3(-2.2f - i % 2 * 1.6f, 3 - i * 2, 0), 2.4f, 99, true);
            P.Place(pin + new Vector3(-4.2f, -4.4f, 0), 90); P.pitch = -24; yield return Shot("pin");
            P.Place(new Vector3(0, Town.Deck + .1f, 26), 0);
            foreach (var shop in new[] { "marge", "dex", "finch", "juni", "book" }) { Ui.Show(shop); yield return Shot("menu_" + shop); Ui.Close(); }
            Debug.Log("[bb] tour: done");
        }

        /// How long each menu takes to open, the first time and the second.
        static IEnumerator Menus()
        {
            yield return new WaitForSecondsRealtime(4);
            var w = new System.Diagnostics.Stopwatch();
            for (int round = 1; round <= 2; round++)
                foreach (var s in new[] { "marge", "dex", "finch", "juni", "mayor", "pike", "lift", "book", "pause", "settings" })
                {
                    double worst = 0;
                    w.Restart(); Ui.Show(s); double show = w.Elapsed.TotalMilliseconds;
                    for (int i = 0; i < 12; i++) { w.Restart(); yield return null; worst = System.Math.Max(worst, w.Elapsed.TotalMilliseconds); }
                    Debug.Log($"[bb] menu {s}, time {round}: built in {show:0.0} ms, worst frame after {worst:0.0} ms");
                    Ui.Close(); yield return null; yield return null;
                }
        }

        /// Turns off each kind of component in turn for a moment and logs the frame time without it, to find what a
        /// slow scene is spending its time on (works in release builds, unlike the profiler).
        static IEnumerator Bisect()
        {
            static IEnumerator Ms(float secs, System.Action<float> got)
            {
                yield return null; yield return null;
                float t = 0; int n = 0;
                while (t < secs) { t += Time.unscaledDeltaTime; n++; yield return null; }
                got(t * 1000 / n);
            }
            float baseMs = 0;
            yield return Ms(2, m => baseMs = m);
            var log = new System.Text.StringBuilder($"[bb] bisect base {baseMs:0.0} ms\n");
            var types = Object.FindObjectsByType<Behaviour>(FindObjectsSortMode.None)
                .Where(b => b.enabled && b.isActiveAndEnabled && !(b is Tour) && !(b is Camera))
                .GroupBy(b => b.GetType()).ToList();
            foreach (var grp in types)
            {
                var list = grp.ToList();
                foreach (var b in list) b.enabled = false;
                float m = 0;
                yield return Ms(1, x => m = x);
                foreach (var b in list) if (b) b.enabled = true;
                if (baseMs - m > .5f) log.AppendLine($"  {grp.Key.Name} x{list.Count}: {m:0.0} ms (saves {baseMs - m:0.0})");
            }
            var sim = Physics.simulationMode;
            Physics.simulationMode = SimulationMode.Script;
            float pm = 0;
            yield return Ms(1, x => pm = x);
            Physics.simulationMode = sim;
            log.AppendLine($"  physics off: {pm:0.0} ms");
            int rb = Object.FindObjectsByType<Rigidbody>(FindObjectsSortMode.None).Length;
            int cols = Object.FindObjectsByType<Collider>(FindObjectsSortMode.None).Length;
            int ps = Object.FindObjectsByType<ParticleSystem>(FindObjectsSortMode.None).Length;
            int au = Object.FindObjectsByType<AudioSource>(FindObjectsSortMode.None).Length;
            int go = Object.FindObjectsByType<Transform>(FindObjectsSortMode.None).Length;
            int li = Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Count(l => l.isActiveAndEnabled);
            int rn = Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None).Count(r => r.isVisible);
            log.AppendLine($"  rigidbodies {rb}, colliders {cols}, particle systems {ps}, audio sources {au}, objects {go}, lights {li}, visible renderers {rn}");
            Debug.Log(log.ToString());
        }

        static IEnumerator Record(string path)
        {
            yield return new WaitForSeconds(4);
            UnityEngine.Profiling.Profiler.logFile = path;
            UnityEngine.Profiling.Profiler.enableBinaryLog = true;
            UnityEngine.Profiling.Profiler.enabled = true;
            yield return new WaitForSeconds(2);
            UnityEngine.Profiling.Profiler.enabled = false;
            UnityEngine.Profiling.Profiler.logFile = "";
            Debug.Log("[bb] tour: recorded " + path);
        }

        /// Everything owned and maxed, every gate open (the same state the UI audit uses for late game).
        public static void Max()
        {
            var S = Game.S;
            S.money = 987654321; S.earned = 4.2e9; S.level = 99; S.maxDepth = 999;
            foreach (var h in Content.Heads) if (!S.heads.Contains(h.id)) S.heads.Add(h.id);
            S.head = "quake";
            foreach (var h in Content.Heads) S.Set(S.headSize, h.id, Content.MaxSize);
            foreach (var gi in Content.Gear) S.Set(S.gear, gi.id, 10);
            foreach (var it in Content.Items) S.Set(S.items, it.id, it.max);
            foreach (var p in Content.Projects) if (!S.projects.Contains(p.id)) S.projects.Add(p.id);
            for (int g = 1; g <= 4; g++) if (!S.gatesOpen.Contains(g)) S.gatesOpen.Add(g);
            foreach (var o in Content.Ores) if (!S.seenOres.Contains(o.id)) S.seenOres.Add(o.id);
            if (!Cli.Has("-bb-tour-look")) for (int i = 0; i < Pins.Count; i++) S.Take(Pins.Id(i));   // (one has to stand for its picture)
            Stats.Dirty(); Town.Sync(); Pins.Sync(); Lift.Sync(); ViewModel.Refresh();
        }
    }
}
