using System;
using System.Collections.Generic;
using System.IO;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.Rendering;

namespace BB
{
    /// Keeps the chunks around the camera made, meshed and solid, and does the digging.
    [DefaultExecutionOrder(-50)]
    public class Ground : MonoBehaviour
    {
        public static Ground I;
        public Material Mat;
        public uint Seed = 9;
        public int Up = 5, Down = 9;          // chunks drawn above and below the camera
        public int ColliderRange = 2;         // chunks around the player that get collision
        public event Action<Chunk> Made;      // a chunk's densities were just generated (ores hook in here)

        readonly Dictionary<int3, Chunk> chunks = new Dictionary<int3, Chunk>();
        readonly Dictionary<int3, Shown> shown = new Dictionary<int3, Shown>();
        readonly List<int3> want = new List<int3>(), work = new List<int3>(), few = new List<int3>();
        NativeArray<float4> caverns;
        NativeArray<float> gates;
        NativeArray<sbyte> samples;
        NativeArray<int> cells;
        NativeList<float3> v, n;
        NativeList<Color32> c;
        NativeList<int> t;
        readonly Stack<Shown> pool = new Stack<Shown>();
        public Func<float, int> Hardness;     // depth → hardness (from Content), set by Game
        public Func<float3, bool> Sealed;     // is this point inside a closed seal
        public int Meshed { get; private set; }
        public int Count => chunks.Count;

        class Shown
        {
            public GameObject go;
            public Mesh mesh;
            public MeshRenderer r;
            public MeshCollider col;
            public bool empty;
            public bool Colliding => col.enabled && col.sharedMesh == mesh;

            // Detach before clearing or writing the mesh, including when reusing a pooled chunk.
            public void Detach()
            {
                if (col.sharedMesh) col.sharedMesh = null;
                col.enabled = false;
            }
        }

        // collision meshes are cooked together on worker threads at the end of the frame instead of one by one on
        // the main thread, which is what used to make a fresh stretch of ground hitch
        readonly List<Shown> bake = new List<Shown>();
        NativeArray<int> bakeIds;
        // A cut exactly through a sample can produce coincident surface-net vertices.
        const MeshColliderCookingOptions Cook = MeshColliderCookingOptions.UseFastMidphase | MeshColliderCookingOptions.CookForFasterSimulation
                                             | MeshColliderCookingOptions.EnableMeshCleaning;
        readonly System.Diagnostics.Stopwatch clock = new System.Diagnostics.Stopwatch();
        public float MeshMs = 4f;   // meshing time per frame before far chunks wait for the next one
        public float MakeMs = 4f;   // the same for making new ground, when there's only one thread to do it on
        public float MakeTook, MeshTook, BakeTook;   // how long each part of the last frame was, for Perf
        // A browser has no worker threads, and a whole new layer of rock in one go is a stall of a quarter of a second there.
        static bool Alone => Unity.Jobs.LowLevel.Unsafe.JobsUtility.JobWorkerCount == 0;
        bool haveAll; int3 haveAt = new int3(int.MinValue);   // every chunk around haveAt exists
        bool opening = true;        // the world has just been (re)made, behind the loading screen or a fade: hurry, hitches don't show

        void Awake()
        {
            I = this;
            samples = new NativeArray<sbyte>(MeshJob.M * MeshJob.M * MeshJob.M, Allocator.Persistent);
            cells = new NativeArray<int>((Vox.N + 1) * (Vox.N + 1) * (Vox.N + 1), Allocator.Persistent);
            v = new NativeList<float3>(8192, Allocator.Persistent);
            n = new NativeList<float3>(8192, Allocator.Persistent);
            c = new NativeList<Color32>(8192, Allocator.Persistent);
            t = new NativeList<int>(32768, Allocator.Persistent);
            caverns = new NativeArray<float4>(0, Allocator.Persistent);
            gates = new NativeArray<float>(0, Allocator.Persistent);
        }

        public void Shape(float4[] cavernList, float[] gateDepths)
        {
            if (caverns.IsCreated) caverns.Dispose();
            if (gates.IsCreated) gates.Dispose();
            caverns = new NativeArray<float4>(cavernList, Allocator.Persistent);
            gates = new NativeArray<float>(gateDepths, Allocator.Persistent);
            shelf.Clear();   // it's another world now
        }

        /// The generated (undug) density at a point: >0 is rock. For placing things against cave walls.
        public float Base(Vector3 p, uint seed) => GenJob.Density(new float3(p.x, p.y, p.z), seed, caverns, gates);

        void OnDestroy()
        {
            samples.Dispose(); cells.Dispose(); v.Dispose(); n.Dispose(); c.Dispose(); t.Dispose();
            if (bakeIds.IsCreated) bakeIds.Dispose();
            if (caverns.IsCreated) caverns.Dispose();
            if (gates.IsCreated) gates.Dispose();
        }

        // ---------------------------------------------------------------- data

        public Chunk Get(int3 k)
        {
            if (chunks.TryGetValue(k, out var ch)) return Live(ch);
            Make(new List<int3> { k });
            return chunks[k];
        }
        public bool Has(int3 k) => chunks.ContainsKey(k);

        // What to make and mesh first: whatever touches the camera, then whatever is nearest to where it's heading. The faster
        // that is, the more the walls of the shaft matter and the less the rock off to the sides does.
        int3 sortFrom, sortAt; float sortSides = 1;
        float[] ranks = new float[1024]; int3[] ranked = new int3[1024];
        void Order(List<int3> l)
        {
            int n = l.Count;
            if (n < 2) return;
            if (ranks.Length < n) { ranks = new float[n * 2]; ranked = new int3[n * 2]; }
            for (int i = 0; i < n; i++)
            {
                var k = l[i];
                float near = math.distancesq(k, sortAt);
                var off = (float3)(k - sortFrom) * new float3(sortSides, 1, sortSides);
                ranks[i] = near <= 3 ? near - 9 : math.lengthsq(off);
                ranked[i] = k;
            }
            Array.Sort(ranks, ranked, 0, n);
            for (int i = 0; i < n; i++) l[i] = ranked[i];
        }

        /// Far-off dug chunks keep only their packed bytes (see Evict); this brings the densities back when needed.
        Chunk Live(Chunk ch)
        {
            if (ch.D != null) return ch;
            var d = spare.Count > 0 ? spare.Pop() : new sbyte[Vox.N * Vox.N * Vox.N];
            var p = ch.Packed;
            for (int o = 12, i = 0; o + 1 < p.Length; o += 2)
            {
                int run = p[o]; sbyte v = (sbyte)p[o + 1];
                for (int j = 0; j < run; j++) d[i++] = v;
            }
            ch.D = d;
            return ch;
        }
        public int Compacted { get { int n = 0; foreach (var c in chunks.Values) if (c.D == null) n++; return n; } }
        public IEnumerable<Chunk> All => chunks.Values;

        /// Most chunks are nothing but rock, or nothing but sky, and where they sit is enough to know it: 1 rock, -1 sky,
        /// 0 for the ones that have to be worked out (the surface, and anywhere a tunnel or a cavern could be). Has to agree
        /// with GenJob.Density; at the top of the world it saves nine tenths of the work, which a browser feels.
        public sbyte Sure(int3 k)
        {
            float low = -k.y * Vox.Chunk, top = low - Vox.Chunk + Vox.Size;   // how deep its lowest and highest samples are
            if (low < -2) return -1;
            if (top <= 2 || low > Vox.Bottom + 4) return 0;
            if (k.x <= Vox.MinCx || k.x >= Vox.MaxCx || k.z <= Vox.MinCx || k.z >= Vox.MaxCx) return 1;   // the bedrock round the lot
            bool still = low <= 100 || top >= 856;   // no tunnels near the top or in the Heartstone, nor within 8 m of a seal
            foreach (float g in gates) still |= top >= g - 8 && low <= g + 8;
            if (!still) return 0;
            float3 a = (float3)k * Vox.Chunk;
            foreach (var cv in caverns) if (GenJob.Reaches(cv, a, a + Vox.Chunk)) return 0;
            return 1;
        }

        // The shape of every chunk worked out so far, packed small. Going up and down the same shaft passes the same rock over
        // and over, and this way none of it is worked out twice.
        readonly Dictionary<int3, (sbyte all, byte[] runs)> shelf = new Dictionary<int3, (sbyte, byte[])>();
        /// Is a chunk as good as made already?
        bool Easy(int3 k) => shelf.ContainsKey(k) || Sure(k) != 0;

        /// Makes every chunk in the list that isn't there yet, in one parallel batch.
        readonly Stack<sbyte[]> spare = new Stack<sbyte[]>();   // data arrays from forgotten chunks, used again
        void Make(List<int3> keys)
        {
            for (int i = keys.Count - 1; i >= 0; i--)
            {
                var k = keys[i];
                Chunk ch;
                if (shelf.TryGetValue(k, out var kept)) ch = Live(new Chunk(k) { All = kept.all, Packed = kept.runs });
                else
                {
                    sbyte sure = Sure(k);
                    if (sure == 0) continue;
                    var d = spare.Count > 0 ? spare.Pop() : new sbyte[Vox.N * Vox.N * Vox.N];
                    Array.Fill(d, (sbyte)(sure * 127));
                    ch = new Chunk(k) { D = d, All = sure };
                }
                chunks[k] = ch;
                Made?.Invoke(ch);
                keys.RemoveAt(i);
            }
            if (keys.Count == 0) return;
            var jobs = new NativeArray<JobHandle>(keys.Count, Allocator.Temp);
            var outs = new NativeArray<sbyte>[keys.Count];
            var all = new NativeArray<sbyte>(keys.Count, Allocator.TempJob);
            for (int i = 0; i < keys.Count; i++)
            {
                outs[i] = new NativeArray<sbyte>(Vox.N * Vox.N * Vox.N, Allocator.TempJob);
                var made = new GenJob { Key = keys[i], Seed = Seed, Caverns = caverns, Gates = gates, Out = outs[i] }.Schedule();
                jobs[i] = new AllJob { D = outs[i], All = all, At = i }.Schedule(made);
            }
            JobHandle.CompleteAll(jobs);
            for (int i = 0; i < keys.Count; i++)
            {
                var d = spare.Count > 0 ? spare.Pop() : new sbyte[Vox.N * Vox.N * Vox.N];
                outs[i].CopyTo(d);
                var ch = new Chunk(keys[i]) { D = d, All = all[i] };
                outs[i].Dispose();
                ch.Packed = Rle(ch);
                shelf[keys[i]] = (ch.All, ch.Packed);
                chunks[keys[i]] = ch;
                Made?.Invoke(ch);
            }
            jobs.Dispose(); all.Dispose();
        }

        public sbyte At(int3 g)
        {
            int3 k = (int3)math.floor((float3)g / Vox.N);
            var ch = Get(k);
            int3 l = g - k * Vox.N;
            return ch.D[l.x + l.y * Vox.N + l.z * Vox.N * Vox.N];
        }
        public bool Solid(float3 p) => At(Vox.PointOf(p)) > 0;
        /// About how many metres inside the rock a point is (negative in the open), blended between the eight samples around it.
        public float Density(float3 p)
        {
            p /= Vox.Size;
            int3 i = (int3)math.floor(p);
            float3 f = p - i;
            float Row(int y, int z) => math.lerp(At(i + new int3(0, y, z)), At(i + new int3(1, y, z)), f.x);
            return math.lerp(math.lerp(Row(0, 0), Row(1, 0), f.y), math.lerp(Row(0, 1), Row(1, 1), f.y), f.z) / 96f;
        }

        // ---------------------------------------------------------------- digging

        public struct Dug
        {
            public int Removed;      // voxels that changed
            public bool TooHard;     // some rock needed a better head
            public int Hard;         // the hardest thing touched
            public bool Sealed;      // hit a closed seal
            public bool Edge;        // hit the bedrock round the lot
        }

        readonly HashSet<int3> carveTouched = new HashSet<int3>();   // reused: Carve runs every frame you dig
        readonly List<int3> rim = new List<int3>();
        /// Every chunk whose mesh samples this point: its own, and the one before or after on each axis.
        void Touch(int3 k, int3 l)
        {
            int x0 = l.x == 0 ? -1 : 0, x1 = l.x == Vox.N - 1 ? 1 : 0;
            int y0 = l.y == 0 ? -1 : 0, y1 = l.y == Vox.N - 1 ? 1 : 0;
            int z0 = l.z == 0 ? -1 : 0, z1 = l.z == Vox.N - 1 ? 1 : 0;
            for (int dz = z0; dz <= z1; dz++)
            for (int dy = y0; dy <= y1; dy++)
            for (int dx = x0; dx <= x1; dx++)
                carveTouched.Add(k + new int3(dx, dy, dz));
        }
        static readonly int3[] Sides = { new int3(0, -1, 0), new int3(0, 1, 0), new int3(1, 0, 0), new int3(-1, 0, 0), new int3(0, 0, 1), new int3(0, 0, -1) };
        /// Bites that overlap can leave a speck of rock hanging between them, too small to see or hit but enough to stop you
        /// walking. Brush off any that has come loose round the last bite.
        void Crumbs()
        {
            foreach (var g in rim)
            {
                if (At(g) <= 0) continue;
                int3 mate = default; int holds = 0;
                foreach (var d in Sides) if (At(g + d) > 0 && ++holds < 2) mate = g + d;
                if (holds > 1) continue;
                if (holds == 1)
                {
                    int more = 0;
                    foreach (var d in Sides) if (At(mate + d) > 0 && ++more > 1) break;
                    if (more > 1) continue;
                    Brush(mate);
                }
                Brush(g);
            }
            void Brush(int3 g)
            {
                int3 k = g >> 4, l = g - k * Vox.N;
                var ch = Get(k);
                ch.Dig(l.x + l.y * Vox.N + l.z * Vox.N * Vox.N, -24);
                Touch(k, l);
            }
        }
        /// A sphere, or a capsule when it's swept along `sweep`. Hardness still applies throughout.
        public Dug Carve(float3 centre, float radius, int tier, bool force = false, float3 sweep = default)
        {
            var r = new Dug();
            float3 end = centre + sweep;
            int3 lo = Vox.PointOf(math.min(centre, end) - radius - Vox.Size), hi = Vox.PointOf(math.max(centre, end) + radius + Vox.Size);
            var touched = carveTouched; touched.Clear();
            rim.Clear();
            float along = math.lengthsq(sweep), far = (radius + Vox.Size) * (radius + Vox.Size);
            int3 at = new int3(int.MinValue);
            Chunk ch = null;
            for (int z = lo.z; z <= hi.z; z++)
            for (int y = lo.y; y <= hi.y; y++)
            {
                float depth = -y * Vox.Size;
                int h = Hardness?.Invoke(depth) ?? 1;   // the same all the way across a layer
                for (int x = lo.x; x <= hi.x; x++)
                {
                    float3 p = new float3(x, y, z) * Vox.Size;
                    float3 offset = p - centre;
                    if (along > 0) offset -= sweep * math.saturate(math.dot(offset, sweep) / along);
                    float sq = math.lengthsq(offset);
                    if (sq > far) continue;
                    sbyte want = GenJob.Pack(math.sqrt(sq) - radius);
                    int3 g = new int3(x, y, z);
                    int3 k = g >> 4;   // Vox.N is 16
                    if (!math.all(k == at)) { ch = Get(k); at = k; }
                    int3 l = g - k * Vox.N;
                    int i = l.x + l.y * Vox.N + l.z * Vox.N * Vox.N;
                    sbyte old = ch.D[i];
                    bool stays = old > 0 && want > 0 && (p.y >= .5f || Vox.InLot(p));
                    if (want >= old) { if (stays) rim.Add(g); continue; }
                    if (!force)
                    {
                        if (!Vox.InLot(p) && p.y < .5f) { if (old > 0) r.Edge = true; continue; }
                        if (depth > Vox.Bottom - .2f) continue;
                        if (Sealed != null && old > 0 && Sealed(p)) { r.Sealed = true; continue; }
                        if (old > 0) r.Hard = math.max(r.Hard, h);
                        if (old > 0 && h > tier) { r.TooHard = true; continue; }
                    }
                    ch.Dig(i, want);
                    r.Removed++;
                    if (stays) rim.Add(g);
                    Touch(k, l);
                }
            }
            if (r.Removed > 0) Crumbs();
            foreach (var k in touched) if (chunks.TryGetValue(k, out var t)) t.Dirty = true;
            return r;
        }

        /// Fills a sphere back in (dynamite debris, ladders' footholds, the lift room). Never touches the outside.
        public void Fill(float3 centre, float radius)
        {
            int3 lo = Vox.PointOf(centre - radius - Vox.Size), hi = Vox.PointOf(centre + radius + Vox.Size);
            for (int z = lo.z; z <= hi.z; z++)
            for (int y = lo.y; y <= hi.y; y++)
            for (int x = lo.x; x <= hi.x; x++)
            {
                float3 p = new float3(x, y, z) * Vox.Size;
                sbyte want = GenJob.Pack(radius - math.distance(p, centre));
                int3 g = new int3(x, y, z), k = (int3)math.floor((float3)g / Vox.N), l = g - k * Vox.N;
                var ch = Get(k);
                int i = l.x + l.y * Vox.N + l.z * Vox.N * Vox.N;
                if (want <= ch.D[i]) continue;
                ch.Dig(i, want);
                for (int dz = -1; dz <= 1; dz++)
                for (int dy = -1; dy <= 1; dy++)
                for (int dx = -1; dx <= 1; dx++)
                    if (chunks.TryGetValue(k + new int3(dx, dy, dz), out var nb)) nb.Dirty = true;
            }
        }

        /// Marks everything for a new mesh (after a seal opens or a save loads).
        public void Refresh()
        {
            foreach (var ch in chunks.Values) ch.Dirty = true;
        }

        // ---------------------------------------------------------------- streaming

        public Transform Focus;   // usually the camera
        public int Budget = 24;   // meshes per frame

        static readonly Unity.Profiling.ProfilerMarker pWant = new("Ground.Want"), pMake = new("Ground.Make"),
            pMesh = new("Ground.Mesh"), pCol = new("Ground.Colliders");
        void LateUpdate()
        {
            if (!Focus || !Mat) return;
            pWant.Begin();
            float3 p = Focus.position;
            int3 fc = Vox.ChunkOf(p);
            // Falling down your own shaft passes a layer of chunks every few frames. Work a little ahead of the camera, and
            // do more in each frame when there are fewer of them, so the rock is there before you are.
            float dt = math.max(Time.deltaTime, .001f), speed = (p.y - wasY) / dt, pace = opening ? 4 : math.clamp(dt * 60, 1, 3);
            wasY = p.y;
            sortAt = fc;
            sortFrom = fc + new int3(0, (int)math.round(math.clamp(speed * .07f, -4, 2)), 0);
            sortSides = 1 + math.min(math.abs(speed) / 15, 3);
            // once everything around this spot exists there's nothing to look for until the camera changes chunk or
            // something is forgotten (forty thousand lookups a frame otherwise)
            bool same = haveAll && math.all(fc == haveAt);
            if (!math.all(fc == haveAt) || want.Count == 0)
            {
                want.Clear();
                for (int cy = math.max(Vox.MinCy, fc.y - Down); cy <= math.min(Vox.MaxCy, fc.y + Up); cy++)
                for (int cz = Vox.MinCx; cz <= Vox.MaxCx; cz++)
                for (int cx = Vox.MinCx; cx <= Vox.MaxCx; cx++)
                    want.Add(new int3(cx, cy, cz));
            }

            // make what's missing, and one more all round (meshing samples one voxel into its neighbours)
            work.Clear();
            if (!same)
            {
                for (int cy = math.max(Vox.MinCy, fc.y - Down) - 1; cy <= math.min(Vox.MaxCy, fc.y + Up) + 1; cy++)
                for (int cz = Vox.MinCx - 1; cz <= Vox.MaxCx + 1; cz++)
                for (int cx = Vox.MinCx - 1; cx <= Vox.MaxCx + 1; cx++)
                {
                    var o = new int3(cx, cy, cz);
                    if (!chunks.ContainsKey(o)) work.Add(o);
                }
                haveAll = work.Count == 0; haveAt = fc;
            }
            pWant.End();
            clock.Restart();
            if (work.Count > 0)
            {
                using var _ = pMake.Auto();
                Order(work);
                if (Alone && !opening)
                {   // a few at a time until the time is up, but always some, and never without the ones you're about to touch
                    double until = clock.Elapsed.TotalMilliseconds + MakeMs * pace;
                    for (int i = 0; i < work.Count && (i == 0 || clock.Elapsed.TotalMilliseconds < until || math.distancesq(work[i], fc) <= 3);)
                    {
                        few.Clear();
                        for (int hard = 0; i < work.Count && hard < 2 && few.Count < 24; i++) { few.Add(work[i]); if (!Easy(work[i])) hard++; }
                        Make(few);
                    }
                }
                else
                {
                    // a teleport or a long fall can want hundreds at once: make the nearest few each frame so it never hitches
                    // (the ones that don't need working out count for next to nothing)
                    float left = (math.distancesq(work[0], fc) <= 3 ? 64 : 40) * pace;
                    int take = 0;
                    while (take < work.Count && left > 0) left -= Easy(work[take++]) ? .1f : 1;
                    if (take < work.Count) work.RemoveRange(take, work.Count - take);
                    Make(work);
                }
            }
            MakeTook = (float)clock.Elapsed.TotalMilliseconds;

            // mesh the nearest dirty chunks first
            pMesh.Begin();
            work.Clear();
            foreach (var k in want)
                if (chunks.TryGetValue(k, out var ch) && (ch.Dirty || !shown.ContainsKey(k)) && Ready(k))
                    work.Add(k);
            Order(work);
            int done = 0, most2 = (int)(Budget * pace);
            double ms = MeshMs * pace;
            clock.Restart();
            bool late = !haveAll;
            foreach (var k in work)
            {
                if ((done >= most2 || clock.Elapsed.TotalMilliseconds > ms) && math.distancesq(k, fc) > 3) { late = true; break; }
                if (Build(k)) done++;
            }
            Meshed = done;
            opening &= late;
            MeshTook = (float)clock.Elapsed.TotalMilliseconds;
            pMesh.End();
            pCol.Begin();
            clock.Restart();

            // colliders near the player only: the chunks right around them always, the rest a few a frame
            int3 pc = Vox.ChunkOf(PlayerPos);
            int fresh = 0, atOnce = Alone && !opening ? 3 : 12;
            foreach (var kv in shown)
            {
                var s = kv.Value;
                bool near = math.all(math.abs(kv.Key - fc) <= ColliderRange) || math.all(math.abs(kv.Key - pc) <= ColliderRange);
                if (s.empty) continue;
                if (near && !s.Colliding)
                {
                    bool close = math.all(math.abs(kv.Key - pc) <= 1) || math.all(math.abs(kv.Key - fc) <= 1);
                    if (close || fresh < atOnce) { bake.Add(s); fresh++; }
                }
                else if (!near && s.col.enabled) s.Detach();
            }
            pCol.End();
            Bake();
            BakeTook = (float)clock.Elapsed.TotalMilliseconds;

            // forget what's far away
            if (Time.frameCount % 30 == 0) Evict(fc);
        }

        public float3 PlayerPos;
        float wasY;

        /// The entire swept capsule needs collision, including adjacent chunks whose quads extend a cell
        /// across a seam. A chunk with no faces can be air OR solid, so Player also checks the densities.
        public bool Ready(float3 min, float3 max)
        {
            int3 lo = Vox.ChunkOf(min - Vox.Size), hi = Vox.ChunkOf(max + Vox.Size);
            for (int z = lo.z; z <= hi.z; z++)
            for (int y = lo.y; y <= hi.y; y++)
            for (int x = lo.x; x <= hi.x; x++)
            {
                var k = new int3(x, y, z);
                if (!Vox.Valid(k)) continue;   // the boardwalk and outer beach use permanent colliders
                if (!chunks.TryGetValue(k, out var ch) || ch.Dirty || !shown.TryGetValue(k, out var s)
                    || !s.empty && !s.Colliding) return false;
            }
            return true;
        }

        bool Ready(int3 k)
        {
            for (int dz = -1; dz <= 1; dz++)
            for (int dy = -1; dy <= 1; dy++)
            for (int dx = -1; dx <= 1; dx++)
                if (!chunks.ContainsKey(k + new int3(dx, dy, dz))) return false;
            return true;
        }

        /// Is this chunk, and everything touching it, all rock or all air? Then it has no surface to draw.
        bool Plain(int3 k, sbyte all)
        {
            if (all == 0) return false;
            for (int dz = -1; dz <= 1; dz++)
            for (int dy = -1; dy <= 1; dy++)
            for (int dx = -1; dx <= 1; dx++)
                if (chunks[k + new int3(dx, dy, dz)].All != all) return false;
            return true;
        }

        readonly Chunk[] around = new Chunk[27];
        /// Makes a chunk's mesh. False if a glance was enough to see that it has none.
        bool Build(int3 k)
        {
            if (Plain(k, chunks[k].All))
            {
                chunks[k].Dirty = false;
                var none = Show(k);
                none.Detach();
                none.empty = true; none.mesh.Clear();
                none.r.enabled = false;
                return false;
            }
            var ch = Live(chunks[k]);
            ch.Dirty = false;
            // gather N+2 samples from up to 27 chunks
            for (int i = 0; i < 27; i++) around[i] = i == 13 ? ch : Live(chunks[k + new int3(i % 3 - 1, i / 3 % 3 - 1, i / 9 - 1)]);
            int rock = 0, M = MeshJob.M;
            for (int z = -1; z <= Vox.N; z++)
            for (int y = -1; y <= Vox.N; y++)
            {
                int row = ((y & 15) + (z & 15) * Vox.N) * Vox.N, to = 1 + (y + 1) * M + (z + 1) * M * M;   // Vox.N is 16
                int side = ((y >> 4) + 1) * 3 + ((z >> 4) + 1) * 9;
                sbyte d = samples[to - 1] = around[side].D[row + Vox.N - 1];
                if (d > 0) rock++;
                var mid = around[side + 1].D;
                for (int x = 0; x < Vox.N; x++) { samples[to + x] = d = mid[row + x]; if (d > 0) rock++; }
                samples[to + Vox.N] = d = around[side + 2].D[row];
                if (d > 0) rock++;
            }
            bool pos = rock > 0, neg = rock < M * M * M;
            var s = Show(k);
            s.Detach();
            if (!(pos && neg))
            {
                s.empty = true; s.mesh.Clear();
                s.r.enabled = false;
                return true;
            }
            new MeshJob { S = samples, Cell = cells, V = v, Nrm = n, Col = c, T = t }.Run();
            s.empty = t.Length == 0;
            var m = s.mesh;
            m.Clear();
            if (!s.empty)
            {
                m.indexFormat = v.Length > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
                m.SetVertices(v.AsArray());
                m.SetNormals(n.AsArray());
                m.SetColors(c.AsArray());
                m.SetIndices(t.AsArray(), MeshTopology.Triangles, 0, false);
                m.bounds = new Bounds(Vector3.one * Vox.Chunk * .5f, Vector3.one * (Vox.Chunk + Vox.Size * 2));
            }
            s.r.enabled = !s.empty;
            return true;
        }

        Shown Show(int3 k)
        {
            if (shown.TryGetValue(k, out var s)) return s;
            s = pool.Count > 0 ? pool.Pop() : NewShown();
            s.go.SetActive(true);
            s.go.transform.position = (float3)k * Vox.Chunk;
            return shown[k] = s;
        }

        /// Cooks every collision mesh waiting this frame in parallel, then hands them to their colliders (which then
        /// reuse the cooked data instead of cooking again on the main thread).
        void Bake()
        {
            if (bake.Count == 0) return;
            if (!bakeIds.IsCreated || bakeIds.Length < bake.Count)
            {
                if (bakeIds.IsCreated) bakeIds.Dispose();
                bakeIds = new NativeArray<int>(math.max(64, bake.Count * 2), Allocator.Persistent);
            }
            for (int i = 0; i < bake.Count; i++) bakeIds[i] = bake[i].mesh.GetInstanceID();
            new BakeAll { Ids = bakeIds, Opt = Cook }.Schedule(bake.Count, 1).Complete();
            foreach (var s in bake)
            {
                if (s.empty || !s.go.activeSelf) continue;
                // Enabled first: a switched-off collider given null and then the mesh comes back on with no mesh at
                // all, so ground you walked away from and back onto (the lot, coming down off the boardwalk) let you
                // fall straight through.
                s.col.enabled = true;
                s.col.sharedMesh = s.mesh;
            }
            bake.Clear();
        }

        Shown NewShown()
        {
            var go = new GameObject("Chunk", typeof(MeshFilter), typeof(MeshRenderer), typeof(MeshCollider));
            go.transform.SetParent(transform, false);
            go.layer = gameObject.layer;
            var m = new Mesh { name = "chunk" };
            m.MarkDynamic();
            go.GetComponent<MeshFilter>().sharedMesh = m;
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = Mat;
            r.shadowCastingMode = ShadowCastingMode.TwoSided;
            var col = go.GetComponent<MeshCollider>();
            col.enabled = false;
            col.cookingOptions = Cook;
            return new Shown { go = go, mesh = m, r = r, col = col };
        }

        void Evict(int3 fc)
        {
            work.Clear();
            foreach (var kv in shown)
                if (kv.Key.y < fc.y - Down - 2 || kv.Key.y > fc.y + Up + 2) work.Add(kv.Key);
            foreach (var k in work)
            {
                var s = shown[k];
                shown.Remove(k);
                s.Detach();
                s.go.SetActive(false);
                s.mesh.Clear();
                pool.Push(s);
                if (chunks.TryGetValue(k, out var ch)) ch.Dirty = true;
            }
            work.Clear();
            foreach (var kv in chunks)
                if (!kv.Value.Edited && (kv.Key.y < fc.y - Down - 6 || kv.Key.y > fc.y + Up + 6)) work.Add(kv.Key);
            foreach (var k in work)
            {
                if (spare.Count < 512 && chunks[k].D != null) spare.Push(chunks[k].D);
                chunks.Remove(k);
                haveAll = false;
            }
            // dug chunks well away from the camera shrink to their run-length bytes: a few hundred bytes instead of
            // 4 KB each, which over a whole run (thousands of dug chunks) is most of the terrain's memory
            foreach (var kv in chunks)
            {
                var ch = kv.Value;
                if (ch.Edited && ch.D != null && (kv.Key.y < fc.y - Down - 8 || kv.Key.y > fc.y + Up + 8))
                {
                    ch.Packed ??= Rle(ch);
                    if (spare.Count < 512) spare.Push(ch.D);
                    ch.D = null;
                }
            }
        }

        /// Drops every shown mesh and all unedited data (after loading a save or a seal opening changes the shape).
        public void Reset(bool keepEdits)
        {
            foreach (var s in shown.Values) { s.Detach(); s.go.SetActive(false); s.mesh.Clear(); pool.Push(s); }
            shown.Clear();
            haveAll = false; opening = true;
            if (!keepEdits) chunks.Clear();
            else
            {
                var drop = new List<int3>();
                foreach (var kv in chunks) if (!kv.Value.Edited) drop.Add(kv.Key);
                foreach (var k in drop) chunks.Remove(k);
                foreach (var ch in chunks.Values) ch.Dirty = true;
            }
        }

        // ---------------------------------------------------------------- saving

        /// Every row of chunks dug into since the last save (or ever, with `all`), as raw bytes: a version, a count, then the
        /// chunks run-length packed. A chunk keeps its packed bytes until it's dug again, so this only packs what changed.
        /// Saves deflates them, away from the main thread, before they hit the disk.
        public List<(int y, byte[] raw)> Save(bool all = false)
        {
            var dug = new HashSet<int>();
            foreach (var ch in chunks.Values) if (ch.Unsaved || all && ch.Edited) { dug.Add(ch.Key.y); ch.Unsaved = false; }
            var rows = new List<(int, byte[])>();
            var parts = new List<byte[]>();
            foreach (int y in dug)
            {
                parts.Clear();
                int size = 8, at = 8;
                for (int z = Vox.MinCx - 1; z <= Vox.MaxCx + 1; z++)
                for (int x = Vox.MinCx - 1; x <= Vox.MaxCx + 1; x++)
                {
                    if (!chunks.TryGetValue(new int3(x, y, z), out var ch) || !ch.Edited) continue;
                    parts.Add(ch.Packed ??= Rle(ch));
                    size += ch.Packed.Length;
                }
                var raw = new byte[size];
                BitConverter.TryWriteBytes(new Span<byte>(raw, 0, 4), 1);   // version
                BitConverter.TryWriteBytes(new Span<byte>(raw, 4, 4), parts.Count);
                foreach (var p in parts) { Buffer.BlockCopy(p, 0, raw, at, p.Length); at += p.Length; }
                rows.Add((y, raw));
            }
            return rows;
        }

        static readonly byte[] rleBuf = new byte[12 + Vox.N * Vox.N * Vox.N * 2];
        static byte[] Rle(Chunk ch)
        {
            var b = rleBuf; int o = 0;
            void Int(int v) { b[o++] = (byte)v; b[o++] = (byte)(v >> 8); b[o++] = (byte)(v >> 16); b[o++] = (byte)(v >> 24); }
            Int(ch.Key.x); Int(ch.Key.y); Int(ch.Key.z);
            var d = ch.D;
            for (int i = 0; i < d.Length;)
            {
                int run = 1;
                while (i + run < d.Length && d[i + run] == d[i] && run < 255) run++;
                b[o++] = (byte)run; b[o++] = (byte)d[i];
                i += run;
            }
            var r = new byte[o];
            Buffer.BlockCopy(b, 0, r, 0, o);
            return r;
        }

        /// Puts back the ground from a save: any number of Save's rows, deflated. (Older saves have one big one.)
        public void Load(List<byte[]> packed)
        {
            Reset(false);
            if (packed == null) return;
            foreach (var p in packed)
                // a damaged file costs you the holes in it, not the save
                try { Unpack(p); } catch (Exception e) { Debug.LogWarning("part of the ground didn't load: " + e.Message); }
        }
        void Unpack(byte[] packed)
        {
            using var ms = new MemoryStream();
            using (var z = new System.IO.Compression.DeflateStream(new MemoryStream(packed), System.IO.Compression.CompressionMode.Decompress)) z.CopyTo(ms);
            var raw = ms.ToArray();
            int Int(int at) => BitConverter.ToInt32(raw, at);
            for (int left = Int(4), at = 8; left > 0; left--)
            {
                int from = at, n = 0;
                for (at += 12; n < Vox.N * Vox.N * Vox.N; at += 2) n += raw[at];
                if (n > Vox.N * Vox.N * Vox.N || at > raw.Length) throw new InvalidDataException("a chunk is the wrong size");
                // it stays packed until something needs a proper look at it
                var ch = new Chunk(new int3(Int(from), Int(from + 4), Int(from + 8))) { Edited = true, Packed = raw.AsSpan(from, at - from).ToArray() };
                chunks[ch.Key] = ch;
                haveAll = false;
                Made?.Invoke(ch);
            }
        }
    }
}
