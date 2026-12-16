using System.IO;
using System.Text;
using Unity.Profiling;
using UnityEngine;

namespace BB
{
    /// Logs frame time, garbage, draw calls and triangles against depth (for the bot's runs and for builds started
    /// with -bb-perf). Writes build/playtest/perf_<name>.csv, or perf.csv next to the player's log in a build.
    public class Perf : MonoBehaviour
    {
        public static Perf I;
        ProfilerRecorder main, gc, batches, setpass, tris, gcCount;
        readonly StringBuilder csv = new StringBuilder("realSec,depth,fpsAvg,msAvg,msP99,msMax,gcKBperFrame,gcCollects,batches,setpass,trisK,chunks,memMB,cpuMs,gpuMs\n");
        readonly float[] ms = new float[8192];
        int n;
        float t, start;
        long gcBase;
        string file;

        public static Perf Start(string name)
        {
            if (I) Destroy(I);
            I = Game.I.gameObject.AddComponent<Perf>();
            var dir = Application.isEditor ? Path.GetFullPath(Path.Combine(Application.dataPath, "../../build/playtest")) : Application.persistentDataPath;
            Directory.CreateDirectory(dir);
            I.file = Path.Combine(dir, $"perf_{name}.csv");
            return I;
        }

        void OnEnable()
        {
            main = ProfilerRecorder.StartNew(ProfilerCategory.Internal, "Main Thread", 15);
            gc = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Allocated In Frame");
            batches = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Batches Count");
            setpass = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
            tris = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            start = Time.realtimeSinceStartup;
            gcBase = System.GC.CollectionCount(0);
        }

        void OnDisable()
        {
            main.Dispose(); gc.Dispose(); batches.Dispose(); setpass.Dispose(); tris.Dispose();
            Flush();
        }

        long gcSum; int gcN;
        readonly FrameTiming[] ft = new FrameTiming[1];
        double cpuSum, gpuSum; int ftN;
        void Update()
        {
            FrameTimingManager.CaptureFrameTimings();
            if (FrameTimingManager.GetLatestTimings(1, ft) > 0) { cpuSum += ft[0].cpuMainThreadFrameTime; gpuSum += ft[0].gpuFrameTime; ftN++; }
            float f = Time.unscaledDeltaTime * 1000;
            if (n < ms.Length) ms[n++] = f;
            if (f > 25 && Time.realtimeSinceStartup - start > 5)
                Debug.Log($"[bb] slow frame: {f:0} ms at {Time.realtimeSinceStartup - start:0.0} s, {(Game.I ? Game.I.P.Depth : 0):0} m, {(Ground.I ? $"made ground for {Ground.I.MakeTook:0} ms, meshed {Ground.I.Meshed} for {Ground.I.MeshTook:0}, colliders {Ground.I.BakeTook:0}" : "")}, {(Ui.Open ? "menu open" : Game.I && Game.I.P.Digging ? "digging" : "moving")}; {Time.frameCount - eventAt} frames after {lastEvent}");
            if (gc.Valid) { gcSum += gc.LastValue; gcN++; }
            t += Time.unscaledDeltaTime;
            if (t < 10 || n == 0) return;
            t = 0;
            var s = new float[n];
            System.Array.Copy(ms, s, n);
            System.Array.Sort(s);
            float sum = 0; foreach (var x in s) sum += x;
            float avg = sum / n;
            csv.AppendLine(string.Join(",",
                (Time.realtimeSinceStartup - start).ToString("0"),
                Game.I && Game.I.P ? Game.I.P.Depth.ToString("0") : "0",
                (1000 / avg).ToString("0"), avg.ToString("0.0"), s[(int)(n * .99f)].ToString("0.0"), s[n - 1].ToString("0.0"),
                gcN > 0 ? (gcSum / gcN / 1024f).ToString("0.0") : "?", (System.GC.CollectionCount(0) - gcBase).ToString(),
                batches.Valid ? batches.LastValue.ToString() : "?", setpass.Valid ? setpass.LastValue.ToString() : "?",
                tris.Valid ? (tris.LastValue / 1000).ToString() : "?",
                Ground.I ? Ground.I.Count.ToString() : "?",
                (UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() / 1048576).ToString(),
                ftN > 0 ? (cpuSum / ftN).ToString("0.0") : "?", ftN > 0 ? (gpuSum / ftN).ToString("0.0") : "?"));
            n = 0; gcSum = 0; gcN = 0; cpuSum = gpuSum = 0; ftN = 0;
            Flush();
        }

        static string lastEvent = "the start"; static int eventAt;
        /// Remembers the last thing that happened, to put beside a slow frame.
        public static void Note(string what) { if (!I) return; lastEvent = what.Replace('\n', ' '); eventAt = Time.frameCount; }

        /// Runs something that only happens once in a while, and while frame times are being logged, says so if it was slow.
        public static T Took<T>(string what, System.Func<T> f)
        {
            if (!I) return f();
            var w = System.Diagnostics.Stopwatch.StartNew();
            var r = f();
            if (w.Elapsed.TotalMilliseconds > 2) Debug.Log($"[bb] {what} took {w.Elapsed.TotalMilliseconds:0.0} ms");
            return r;
        }

        void Flush() { if (file != null) File.WriteAllText(file, csv.ToString()); }
    }
}
