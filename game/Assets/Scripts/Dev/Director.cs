using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Unity.Collections;
using UnityEngine;

namespace BB
{
    /// Records a gameplay trailer from inside the game: a scripted run through the title, the first dig, the shops,
    /// the deep caverns, the finished town and the Heartpearl. It locks the clock to 30 fps, saves every frame as a JPG
    /// and the game's own audio mix as a WAV into build/video, ready for ffmpeg. Dev only: `BB.Director.Go()` in play mode.
    public class Director : MonoBehaviour
    {
        public static Director I;
        public static bool Done { get; private set; }
        const int Fps = 30;

        string dir;
        int frame;
        bool rec;
        bool audioOn;
        readonly List<float> samples = new List<float>(1 << 22);
        static State S => Game.S;
        static Player P => Player.I;

        public static void Go()
        {
            if (I) Destroy(I.gameObject);
            Done = false;
            new GameObject("Director").AddComponent<Director>();
        }

        void Awake()
        {
            I = this;
            // a build records wherever -bb-film points (the editor uses build/video)
            int at = Array.IndexOf(Cli.Args, "-bb-film");
            dir = at >= 0 && at + 1 < Cli.Args.Length ? Cli.Args[at + 1] : Path.GetFullPath(Path.Combine(Application.dataPath, "../../build/video"));
            Directory.CreateDirectory(dir);
            var frames = Path.Combine(dir, "frames");
            if (Directory.Exists(frames)) Directory.Delete(frames, true);
            Directory.CreateDirectory(frames);
            File.Delete(Path.Combine(dir, "done.txt"));
            Time.captureFramerate = Fps;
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
        IEnumerator Capture()
        {
            var eof = new WaitForEndOfFrame();
            int channels = AudioSettings.speakerMode == AudioSpeakerMode.Mono ? 1 : 2;
            while (true)
            {
                yield return eof;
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
                var tex = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(dir, "frames", $"f{++frame:00000}.jpg"), tex.EncodeToJPG(93));
                Destroy(tex);
            }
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
            int n = Mathf.RoundToInt(sec * Fps);
            for (int i = 0; i < n; i++)
            {
                float t = i / (float)(n - 1), e = t * t * (3 - 2 * t);
                Aim(Mathf.LerpAngle(y0, y1, e), Mathf.Lerp(p0, p1, e));
                each?.Invoke(t);
                yield return null;
            }
        }

        static float YawTo(Vector3 from, Vector3 to) => Mathf.Atan2(to.x - from.x, to.z - from.z) * Mathf.Rad2Deg;

        static void Quiet()
        {
            In.bFire = In.bAlt = In.bJump = In.bSprint = In.bInteract = In.bCrouch = false;
            In.bMove = In.bLook = Vector2.zero;
        }

        /// No stratum banners or first-find cards while we hop around the deep.
        static void Hush()
        {
            foreach (var o in Content.Ores) if (!S.seenOres.Contains(o.id)) S.seenOres.Add(o.id);
            for (int i = 1; i <= 10; i++) S.seen.Add("ch.strata." + i);
            S.maxDepth = 1000;
            S.Set(S.gear, "lantern", Mathf.Max(S.Gear("lantern"), 7));   // a mid-game player has the helmet lantern up
            Stats.Dirty();
            typeof(Story).GetField("lastStratum", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static)?.SetValue(null, 10);
        }

        /// Moves off camera: stops the recording while the new spot streams in, then rolls again.
        IEnumerator Cut(Vector3 at, float yaw, float pitch, bool physics, float settle = .6f)
        {
            rec = false;
            Talk.Stop();
            Quiet();
            P.enabled = true;
            P.Place(at, yaw);
            P.enabled = physics;
            Look.Depth = Mathf.Max(0, -at.y);   // skip the smoothed depth's catch-up so the set pieces are awake
            Aim(yaw, pitch);
            if (!physics && P.lantern && P.Depth > 6) { P.lantern.range = Stats.Light; P.lantern.intensity = 2.4f; P.lantern.enabled = true; }
            yield return Hold(settle);
            Aim(yaw, pitch);
            rec = true;
        }

        // ---------------------------------------------------------------- the run
        IEnumerator Script()
        {
            // the title, as you'd first see it
            yield return Hold(1.5f);
            rec = true;
            yield return Hold(4.5f);

            // a new game: Pike meets you on the boardwalk
            Ui.Play(true);
            yield return Hold(1.4f);
            In.Bot = true;
            Quiet();
            var start = new Vector3(0, Town.Deck + .1f, 28);
            var pike = new Vector3(-8, Town.Deck + 1.4f, 27.5f);
            yield return Pan(1.5f, 180, YawTo(start, pike), 0, 4);
            float waited = 0;
            while (In.Blocked && waited < 9) { waited += 1f / Fps; Aim(YawTo(P.transform.position, pike) + Mathf.Sin(waited * .7f) * 4, 4); yield return null; }
            if (In.Blocked) Talk.Stop();

            // walk to Lot 9 and dig
            yield return Pan(1.2f, P.yaw, 180, 4, 8);
            In.bMove = new Vector2(0, 1);
            yield return Pan(3.2f, 180, 182, 8, 20);
            In.bMove = Vector2.zero;
            yield return Pan(.8f, 182, 180, 20, 58);
            In.bFire = true;
            yield return Pan(5f, 180, 205, 58, 52);
            yield return Pan(3f, 205, 165, 52, 60);
            In.bMove = new Vector2(0, .5f);
            yield return Pan(4f, 165, 180, 60, 50);
            Quiet();
            yield return Pan(1.5f, 180, 180, 50, 25);

            // sell to Marge, then window-shop at Dex's
            S.money = Math.Max(S.money, 2600);
            var marge = new Vector3(-19, Town.Deck, 30);
            var atMarge = new Vector3(-13.5f, Town.Deck + .1f, 29);
            yield return Cut(atMarge, YawTo(atMarge, marge) - 25, 2, true);
            yield return Pan(1.6f, P.yaw, YawTo(atMarge, marge), 2, 4);
            Story.Visit("marge");
            Ui.Show("marge");
            yield return Hold(3.5f);
            Ui.Close();
            var dex = new Vector3(19, Town.Deck, 30);
            var atDex = new Vector3(13.5f, Town.Deck + .1f, 29);
            yield return Cut(atDex, YawTo(atDex, dex) + 25, 2, true);
            yield return Pan(1.4f, P.yaw, YawTo(atDex, dex), 2, 4);
            Story.Visit("dex");
            Ui.Show("dex");
            yield return Hold(4.5f);
            Ui.Close();

            // hours later: a bigger head, deep in the smugglers' den
            Hush();
            foreach (var h in new[] { "spade", "pick", "auger" }) if (!S.heads.Contains(h)) S.heads.Add(h);
            S.head = "auger";
            Stats.Dirty();
            ViewModel.Refresh();
            var cav = Game.Caverns(S.seed);
            var den = cav[1];
            var denC = new Vector3(den.x, den.y, den.z);
            yield return Cut(denC, 30, 10, true, 1.2f);
            In.bFire = true;
            yield return Pan(2.5f, 30, 70, 10, 25);
            yield return Pan(2.5f, 70, 20, 25, 5);
            Quiet();

            // the deep: whale ribs, lava hall, glowmoss, the wreck, the geode, the old machine
            for (int k = 2; k <= 7; k++)
            {
                var cv = cav[k];
                if (k == 5)
                {
                    // the galleon nearly fills its cavern: look down on the deck from the stern
                    var stern = new Vector3(cv.x - 2, cv.y - cv.w * Vox.CavernFloor + 5, cv.z - cv.w * .85f);
                    yield return Cut(stern, 15, 24, false, 1f);
                    yield return Pan(3.6f, 15, -10, 24, 18);
                    continue;
                }
                var at = new Vector3(cv.x - cv.w * .62f, cv.y - cv.w * .1f, cv.z - cv.w * .62f);
                yield return Cut(at, 30, 18, false, 1f);
                yield return Pan(3.6f, 30, 62, 18, 14);
            }

            // the Heartpearl
            var heart = cav[8];
            var hc = new Vector3(heart.x, heart.y, heart.z);
            var atHeart = hc + new Vector3(0, 0.6f, -10.5f);
            yield return Cut(atHeart, -20, -4, false, 1.2f);
            yield return Pan(5f, -20, 15, -4, -12);

            // back up top: the town, every project built and the museum full
            foreach (var p in Content.Projects) if (!S.projects.Contains(p.id)) S.projects.Add(p.id);
            foreach (var r in Content.Relics.Take(8)) { if (!S.relics.Contains(r.id)) S.relics.Add(r.id); if (!S.donated.Contains(r.id)) S.donated.Add(r.id); }
            Stats.Dirty();
            Town.Sync();
            Lift.Sync();
            var deck = new Vector3(2, Town.Deck + .1f, 34);
            yield return Cut(deck, 285, 0, true, 1f);
            yield return Pan(4.5f, 285, 330, 0, 4);
            var museum = new Vector3(-16, Town.Deck, 45);
            var atMuseum = new Vector3(-12.5f, Town.Deck + .1f, 38.5f);
            yield return Cut(atMuseum, YawTo(atMuseum, museum) - 15, 6, true, .8f);
            yield return Pan(3.5f, P.yaw, YawTo(atMuseum, museum) + 10, 6, 9);
            var lot = new Vector3(8, .6f, 2);
            yield return Cut(lot, -45, -6, true, .8f);
            yield return Pan(5f, -45, 5, -6, -10);

            // fade out on the title
            Quiet();
            In.Bot = false;
            Ui.Title();
            yield return Hold(4f);
            rec = false;
            yield return null;

            if (samples.Count > 0) WriteWav(Path.Combine(dir, "audio.wav"));
            File.WriteAllText(Path.Combine(dir, "done.txt"), $"frames={frame} audio={samples.Count}");
            Debug.Log($"[bb] director done: {frame} frames, {samples.Count} samples");
            Done = true;
            Destroy(gameObject);
            if (!Application.isEditor) Application.Quit();
        }
    }
}
