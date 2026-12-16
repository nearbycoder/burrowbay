using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace BB
{
    [Serializable] public class KV { public string k; public int v; public KV(string k, int v) { this.k = k; this.v = v; } }
    [Serializable] public class KF { public string k; public float v; public KF(string k, float v) { this.k = k; this.v = v; } }

    [Serializable]
    public class Bounty
    {
        public string kind;     // deliver, depth, relic, lamps, chests, heat, sell, banks
        public string target;   // ore id / set id / depth
        public int need, have;
        public float pay;
        public string who, title, line, story;   // story: id of a story bounty, else empty
        public int xp;
    }

    [Serializable]
    public class ForgeJob
    {
        public string kind;     // smelt or commission
        public string id;       // ore id or recipe id
        public int n = 1;
        public double start, end;   // in play-seconds (State.clock)
    }

    [Serializable]
    public class Placed
    {
        public string kind;     // lamp, ladder
        public Vector3 p;
        public Quaternion r;
    }

    [Serializable]
    public class HotPick
    {
        public string ore;
        public float mul;
    }

    /// Everything that gets saved. Kept flat so JsonUtility can write it.
    [Serializable]
    public class State
    {
        public int version = 2;
        public uint seed = 9;
        public double money, earned, clock, lastReal;   // clock: seconds played this save
        public double soldTotal, bountyTotal, museumTotal, forgeTotal, chestTotal;
        public int level = 1, knackPoints;
        public int pointsSeen;          // how many of those you had when you last looked at the knacks
        public float xp;
        public float maxDepth;
        public List<string> knacks = new List<string>();
        public List<string> charms = new List<string>(), worn = new List<string>();
        public List<string> heads = new List<string> { "trowel" };
        public string head = "trowel";
        public List<KV> headSize = new List<KV>(), headSpeed = new List<KV>();   // headSpeed: only in saves from before the Motor
        public List<KV> gear = new List<KV>();
        public List<KV> items = new List<KV>();
        public List<string> pack = new List<string>();          // ores and finds carried
        public List<string> stock = new List<string>();         // ores and ingots stored at the forge
        public List<string> seenOres = new List<string>();
        public List<string> relics = new List<string>();        // found (in pack, donated or kept)
        public List<string> donated = new List<string>();
        public List<string> journal = new List<string>();
        public List<string> shards = new List<string>();        // sigil shards carried: "g1_0" …
        public List<string> placedShards = new List<string>();
        public List<int> gatesOpen = new List<int>();
        public List<string> projects = new List<string>();
        public List<Bounty> bounties = new List<Bounty>();
        public List<string> storyDone = new List<string>();
        public int bountiesDone;
        public List<ForgeJob> forge = new List<ForgeJob>();
        public List<string> commissionsDone = new List<string>();
        public List<HotPick> hot = new List<HotPick>();
        public double hotUntil;
        public List<string> seen = new List<string>();          // dialogue beats and tutorial tips shown
        public bool tutorial;                                  // follows your position and pack until a sale
        public string goal = "";                                // the upgrade you chose to save for (see Goal)
        public List<long> taken = new List<long>();             // world nodes collected
        public List<Placed> placed = new List<Placed>();
        public List<string> endings = new List<string>();
        public int tide;                                        // New Tide count
        public int pearls;                                      // Tide Pearls
        public Vector3 pos = new Vector3(0, 1, 26);
        public float yaw = 180;
        public float hp = -1, heat, fuel;
        public List<KF> stats = new List<KF>();
        public int lampsPlaced, chestsOpened, banksSmashed, blackouts;

        // -------------------------------------------------------------- helpers
        public int Get(List<KV> l, string k) { foreach (var e in l) if (e.k == k) return e.v; return 0; }
        public void Set(List<KV> l, string k, int v)
        {
            foreach (var e in l) if (e.k == k) { e.v = v; return; }
            l.Add(new KV(k, v));
        }
        public void Add(List<KV> l, string k, int d) => Set(l, k, Get(l, k) + d);
        public float Stat(string k) { foreach (var e in stats) if (e.k == k) return e.v; return 0; }
        public void Bump(string k, float d = 1)
        {
            foreach (var e in stats) if (e.k == k) { e.v += d; return; }
            stats.Add(new KF(k, d));
        }

        public int Gear(string id) => Get(gear, id);
        public int Items(string id) => Get(items, id);
        public int HeadSize(string id) => Math.Clamp(Get(headSize, id), 1, Content.MaxSize);
        public bool Has(string project) => projects.Contains(project);
        public bool Seen(string beat) => seen.Contains(beat);

        /// Version 1 heads had ten size levels and their own ten speed levels. Give back at least the width and speed that was
        /// paid for: sizes are out of five now, and speed belongs to the Motor.
        public void Upgrade()
        {
            if (version >= 2) return;
            version = 2;
            (string id, float r0, float r1, float rate0, float rate1)[] was =
            {
                ("trowel", .55f, 1.05f, 3.2f, 6), ("spade", .8f, 1.4f, 3.6f, 6.6f), ("pick", .95f, 1.65f, 4, 7.2f),
                ("auger", 1.15f, 1.95f, 4.6f, 8.2f), ("lance", 1.35f, 2.3f, 5.2f, 9), ("quake", 1.6f, 2.8f, 5.6f, 10),
            };
            float speed = 0;
            foreach (var h in was)
            {
                if (!heads.Contains(h.id)) continue;
                float wide = Mathf.Lerp(h.r0, h.r1, (Math.Max(1, Get(headSize, h.id)) - 1) / 9f);
                speed = Math.Max(speed, Mathf.Lerp(h.rate0, h.rate1, (Math.Max(1, Get(headSpeed, h.id)) - 1) / 9f));
                int size = 1;
                while (size < Content.MaxSize && Content.HeadOf(h.id).Radius(size) < wide - .01f) size++;
                Set(headSize, h.id, size);
            }
            headSpeed.Clear();
            int lv = 0;
            var motor = Content.GearOf("motor").values;
            while (lv < 10 && motor[lv] < speed - .25f) lv++;
            Set(gear, "motor", lv);
        }

        HashSet<long> takenSet;
        public bool Taken(long id) => (takenSet ??= new HashSet<long>(taken)).Contains(id);
        public void Take(long id)
        {
            takenSet ??= new HashSet<long>(taken);
            if (takenSet.Add(id)) taken.Add(id);
        }
    }

    /// Reads and writes the save: the state in one file, and the dug ground beside it in a folder, a small packed file for each
    /// row of chunks. Only the rows dug since the last save get written; by the end of a game all of them together are 10 MB.
    public static class Saves
    {
        public static string Dir => Application.persistentDataPath;
        public static string Slot = "slot1";
        static string StatePath => Path.Combine(Dir, Slot + ".json");
        static string RowsPath => Path.Combine(Dir, Slot + ".rows");
        static string GroundPath => Path.Combine(Dir, Slot + ".ground");   // where older versions kept all of it in one file
        public static bool Off;   // the robot never touches your save
        public static volatile bool WriteAll;   // the next save has to write every dug row, not just what changed

        public static bool Exists { get { if (Off) return false; Settle(); Mend(StatePath); return File.Exists(StatePath); } }   // only asked on the title and at the start

        // Writes happen in order on a worker thread so an autosave never stalls a frame. WebGL has no threads, so there it's
        // done a little each frame (see Tick).
        public static bool Threads = Application.platform != RuntimePlatform.WebGLPlayer;
        static System.Threading.Tasks.Task pending = System.Threading.Tasks.Task.CompletedTask;
        static readonly object gate = new object();
        static readonly Queue<System.Collections.IEnumerator> steps = new Queue<System.Collections.IEnumerator>();

        /// The state is turned into JSON here; `rows` is what Ground.Save gave (null leaves the ground alone).
        public static void Write(State s, List<(int y, byte[] raw)> rows)
        {
            if (Off) return;
            s.lastReal = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
            var work = Writing(StatePath, JsonUtility.ToJson(s), RowsPath, rows, GroundPath);
            if (Threads) lock (gate) pending = pending.ContinueWith(_ => { while (Step(work)) { } });
            else if (Step(work)) steps.Enqueue(work);
        }
        static System.Collections.IEnumerator Writing(string state, string json, string folder, List<(int y, byte[] raw)> rows, string ground)
        {
            Put(state, System.Text.Encoding.UTF8.GetBytes(json));
            if (rows == null || rows.Count == 0) yield break;
            var files = new List<(string path, byte[] bytes)>();
            foreach (var (y, raw) in rows)
            {
                var packed = new MemoryStream();
                using (var z = new System.IO.Compression.DeflateStream(packed, System.IO.Compression.CompressionLevel.Fastest, true))
                    for (int at = 0; at < raw.Length; at += 8192) { yield return null; z.Write(raw, at, Math.Min(8192, raw.Length - at)); }
                files.Add((Path.Combine(folder, y + ".row"), packed.ToArray()));
            }
            Directory.CreateDirectory(folder);
            foreach (var (path, bytes) in files) Put(path, bytes);
            // an older save's one big file has just been written out as rows: keep it, but out of the way
            if (!File.Exists(ground)) yield break;
            if (File.Exists(ground + ".old")) File.Delete(ground + ".old");
            File.Move(ground, ground + ".old");
        }
        static void Put(string path, byte[] bytes)
        {
            File.WriteAllBytes(path + ".tmp", bytes);
            if (File.Exists(path)) File.Delete(path);
            File.Move(path + ".tmp", path);
        }
        /// If the computer went off in the moment between the last two steps of Put, the new file is there but still has its
        /// working name.
        static void Mend(string path) { if (!File.Exists(path) && File.Exists(path + ".tmp")) File.Move(path + ".tmp", path); }
        static bool Step(System.Collections.IEnumerator work)
        {
            try { return work.MoveNext(); }
            catch (Exception e) { Debug.LogWarning("save failed: " + e.Message); WriteAll = true; return false; }
        }
        /// Once a frame: a millisecond or so of saving, where there's no other thread to do it.
        public static void Tick(float ms = 1)
        {
            if (steps.Count == 0) return;
            var t = System.Diagnostics.Stopwatch.StartNew();
            do { if (!Step(steps.Peek())) steps.Dequeue(); } while (steps.Count > 0 && t.Elapsed.TotalMilliseconds < ms);
        }

        /// Blocks until every queued write is on disk (before reading, wiping or quitting).
        public static void Settle()
        {
            Tick(float.MaxValue);
            System.Threading.Tasks.Task t;
            lock (gate) t = pending;
            try { t.Wait(); } catch (Exception e) { Debug.LogWarning("save failed: " + e.Message); }
        }

        /// The state and the dug ground, as packed as it was on disk (see Ground.Load).
        public static (State, List<byte[]>) Read()
        {
            Settle();
            WriteAll = false;
            try
            {
                Mend(StatePath);
                if (Directory.Exists(RowsPath)) foreach (var f in Directory.GetFiles(RowsPath, "*.tmp")) Mend(f.Substring(0, f.Length - 4));
                var s = JsonUtility.FromJson<State>(File.ReadAllText(StatePath));
                s.Upgrade();
                var g = new List<byte[]>();
                if (File.Exists(GroundPath)) { g.Add(File.ReadAllBytes(GroundPath)); WriteAll = true; }
                else if (Directory.Exists(RowsPath)) foreach (var f in Directory.GetFiles(RowsPath, "*.row")) g.Add(File.ReadAllBytes(f));
                return (s, g);
            }
            catch (Exception e)
            {
                Debug.LogWarning("load failed: " + e.Message);
                // keep the broken file beside the new game, in case it can be rescued by hand
                try { if (File.Exists(StatePath)) File.Copy(StatePath, StatePath + ".bad", true); } catch { }
                return (null, null);
            }
        }

        /// The saved state without loading the ground, for the title's "where you were" line. Cached until the file changes.
        static State peeked; static DateTime peekedAt;
        public static State Peek()
        {
            if (!Exists) return null;
            Settle();
            try
            {
                var at = File.GetLastWriteTimeUtc(StatePath);
                if (peeked == null || at != peekedAt) { peeked = JsonUtility.FromJson<State>(File.ReadAllText(StatePath)); peekedAt = at; }
                return peeked;
            }
            catch { return null; }
        }

        public static void Wipe()
        {
            if (Off) return;
            Settle();
            WriteAll = false;
            foreach (var f in new[] { StatePath, StatePath + ".tmp", GroundPath, GroundPath + ".old" }) if (File.Exists(f)) File.Delete(f);
            if (Directory.Exists(RowsPath)) Directory.Delete(RowsPath, true);
        }
    }
}
