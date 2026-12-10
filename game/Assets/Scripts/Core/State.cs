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
        public int version = 1;
        public uint seed = 9;
        public double money, earned, clock, lastReal;   // clock: seconds played this save
        public double soldTotal, bountyTotal, museumTotal, forgeTotal, chestTotal;
        public int level = 1, knackPoints;
        public float xp;
        public float maxDepth;
        public List<string> knacks = new List<string>();
        public List<string> charms = new List<string>(), worn = new List<string>();
        public List<string> heads = new List<string> { "trowel" };
        public string head = "trowel";
        public List<KV> headSize = new List<KV>(), headSpeed = new List<KV>();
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
        public int HeadSize(string id) => Math.Max(1, Get(headSize, id));
        public int HeadSpeed(string id) => Math.Max(1, Get(headSpeed, id));
        public bool Has(string project) => projects.Contains(project);
        public bool Seen(string beat) => seen.Contains(beat);

        HashSet<long> takenSet;
        public bool Taken(long id) => (takenSet ??= new HashSet<long>(taken)).Contains(id);
        public void Take(long id)
        {
            takenSet ??= new HashSet<long>(taken);
            if (takenSet.Add(id)) taken.Add(id);
        }
    }

    /// Reads and writes the save. The dug ground is kept beside it in its own packed file.
    public static class Saves
    {
        public static string Dir => Application.persistentDataPath;
        public static string Slot = "slot1";
        static string StatePath => Path.Combine(Dir, Slot + ".json");
        static string GroundPath => Path.Combine(Dir, Slot + ".ground");
        public static bool Off;   // the robot never touches your save

        public static bool Exists => !Off && File.Exists(StatePath);

        // Writes happen in order on a worker thread so an autosave never stalls a frame. WebGL has no threads,
        // so it writes in place.
        static System.Threading.Tasks.Task pending = System.Threading.Tasks.Task.CompletedTask;
        static readonly object gate = new object();

        /// The state is turned into JSON here; `ground` is Ground.Save's raw bytes (null leaves the ground file alone).
        public static void Write(State s, byte[] ground)
        {
            if (Off) return;
            s.lastReal = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
            string json = JsonUtility.ToJson(s), state = StatePath, groundPath = GroundPath;
            void Go()
            {
                try
                {
                    string tmp = state + ".tmp";
                    File.WriteAllText(tmp, json);
                    if (File.Exists(state)) File.Delete(state);
                    File.Move(tmp, state);
                    if (ground != null)
                    {
                        File.WriteAllBytes(groundPath + ".tmp", Ground.Pack(ground));
                        if (File.Exists(groundPath)) File.Delete(groundPath);
                        File.Move(groundPath + ".tmp", groundPath);
                    }
                }
                catch (Exception e) { Debug.LogWarning("save failed: " + e.Message); }
            }
            if (Application.platform == RuntimePlatform.WebGLPlayer) { Go(); return; }
            lock (gate) pending = pending.ContinueWith(_ => Go());
        }

        /// Blocks until every queued write is on disk (before reading, wiping or quitting).
        public static void Settle()
        {
            System.Threading.Tasks.Task t;
            lock (gate) t = pending;
            try { t.Wait(); } catch (Exception e) { Debug.LogWarning("save failed: " + e.Message); }
        }

        public static (State, byte[]) Read()
        {
            Settle();
            try
            {
                var s = JsonUtility.FromJson<State>(File.ReadAllText(StatePath));
                byte[] g = File.Exists(GroundPath) ? File.ReadAllBytes(GroundPath) : null;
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
            if (File.Exists(StatePath)) File.Delete(StatePath);
            if (File.Exists(GroundPath)) File.Delete(GroundPath);
        }
    }
}
