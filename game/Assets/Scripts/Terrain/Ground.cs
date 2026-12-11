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
        readonly List<int3> want = new List<int3>(), work = new List<int3>();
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
            public MeshCollider col;
            public bool hasCol, empty;
        }

        // collision meshes are cooked together on worker threads at the end of the frame instead of one by one on
        // the main thread, which is what used to make a fresh stretch of ground hitch
        readonly List<Shown> bake = new List<Shown>();
        NativeArray<int> bakeIds;
        const MeshColliderCookingOptions Cook = MeshColliderCookingOptions.UseFastMidphase | MeshColliderCookingOptions.CookForFasterSimulation;
        readonly System.Diagnostics.Stopwatch clock = new System.Diagnostics.Stopwatch();
        public float MeshMs = 4f;   // meshing time per frame before far chunks wait for the next one
        bool haveAll; int3 haveAt = new int3(int.MinValue);   // every chunk around haveAt exists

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

        // nearest-first ordering for the build queue, without a new closure every frame
        static int3 sortFrom;
        static readonly Comparison<int3> byDistance = (a, b) => math.distancesq(a, sortFrom).CompareTo(math.distancesq(b, sortFrom));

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

        /// Generates every missing chunk in the list in one parallel batch.
        readonly Stack<sbyte[]> spare = new Stack<sbyte[]>();   // data arrays from forgotten chunks, used again
        void Make(List<int3> keys)
        {
            var jobs = new NativeArray<JobHandle>(keys.Count, Allocator.Temp);
            var outs = new NativeArray<sbyte>[keys.Count];
            for (int i = 0; i < keys.Count; i++)
            {
                outs[i] = new NativeArray<sbyte>(Vox.N * Vox.N * Vox.N, Allocator.TempJob);
                jobs[i] = new GenJob { Key = keys[i], Seed = Seed, Caverns = caverns, Gates = gates, Out = outs[i] }
                    .Schedule(outs[i].Length, 256);
            }
            JobHandle.CompleteAll(jobs);
            for (int i = 0; i < keys.Count; i++)
            {
                var d = spare.Count > 0 ? spare.Pop() : new sbyte[Vox.N * Vox.N * Vox.N];
                outs[i].CopyTo(d);
                var ch = new Chunk(keys[i]) { D = d };
                outs[i].Dispose();
                chunks[keys[i]] = ch;
                Made?.Invoke(ch);
            }
            jobs.Dispose();
        }

        public sbyte At(int3 g)
        {
            int3 k = (int3)math.floor((float3)g / Vox.N);
            var ch = Get(k);
            int3 l = g - k * Vox.N;
            return ch.D[l.x + l.y * Vox.N + l.z * Vox.N * Vox.N];
        }
        public bool Solid(float3 p) => At(Vox.PointOf(p)) > 0;

        // ---------------------------------------------------------------- digging

        public struct Dug
        {
            public int Removed;      // voxels that changed
            public bool TooHard;     // some rock needed a better head
            public int Hard;         // the hardest thing touched
            public bool Sealed;      // hit a closed seal
            public bool Edge;        // hit the bedrock round the lot
        }

        /// Carves a sphere. Voxels harder than `tier` are left alone.
        readonly HashSet<int3> carveTouched = new HashSet<int3>();   // reused: Carve runs every frame you dig
        public Dug Carve(float3 centre, float radius, int tier, bool force = false)
        {
            var r = new Dug();
            int3 lo = Vox.PointOf(centre - radius - Vox.Size), hi = Vox.PointOf(centre + radius + Vox.Size);
            var touched = carveTouched; touched.Clear();
            for (int z = lo.z; z <= hi.z; z++)
            for (int y = lo.y; y <= hi.y; y++)
            for (int x = lo.x; x <= hi.x; x++)
            {
                float3 p = new float3(x, y, z) * Vox.Size;
                float dist = math.distance(p, centre);
                if (dist > radius + Vox.Size) continue;
                sbyte want = GenJob.Pack(dist - radius);
                int3 g = new int3(x, y, z);
                int3 k = (int3)math.floor((float3)g / Vox.N);
                var ch = Get(k);
                int3 l = g - k * Vox.N;
                int i = l.x + l.y * Vox.N + l.z * Vox.N * Vox.N;
                sbyte old = ch.D[i];
                if (want >= old) continue;
                if (!force)
                {
                    if (!Vox.InLot(p) && p.y < .5f) { if (old > 0) r.Edge = true; continue; }
                    float depth = -p.y;
                    if (depth > Vox.Bottom - .2f) continue;
                    if (Sealed != null && old > 0 && Sealed(p)) { r.Sealed = true; continue; }
                    int h = Hardness?.Invoke(depth) ?? 1;
                    if (old > 0) r.Hard = math.max(r.Hard, h);
                    if (old > 0 && h > tier) { r.TooHard = true; continue; }
                }
                ch.D[i] = want;
                ch.Edited = true; ch.Packed = null;
                r.Removed++;
                // every chunk whose mesh samples this point (its own, and the one before or after on each axis)
                int x0 = l.x == 0 ? -1 : 0, x1 = l.x == Vox.N - 1 ? 1 : 0;
                int y0 = l.y == 0 ? -1 : 0, y1 = l.y == Vox.N - 1 ? 1 : 0;
                int z0 = l.z == 0 ? -1 : 0, z1 = l.z == Vox.N - 1 ? 1 : 0;
                for (int dz = z0; dz <= z1; dz++)
                for (int dy = y0; dy <= y1; dy++)
                for (int dx = x0; dx <= x1; dx++)
                    touched.Add(k + new int3(dx, dy, dz));
            }
            foreach (var k in touched) if (chunks.TryGetValue(k, out var ch)) ch.Dirty = true;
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
                ch.D[i] = want; ch.Edited = true; ch.Packed = null;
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

            // make what's missing, plus their neighbours (meshing samples one voxel into them)
            work.Clear();
            if (!same)
            {
                var need = needSet;
                need.Clear();
                foreach (var k in want)
                    for (int dz = -1; dz <= 1; dz++)
                    for (int dy = -1; dy <= 1; dy++)
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        var o = k + new int3(dx, dy, dz);
                        if (!chunks.ContainsKey(o) && need.Add(o)) work.Add(o);
                    }
                haveAll = work.Count == 0; haveAt = fc;
            }
            pWant.End();
            if (work.Count > 0)
            {
                using var _ = pMake.Auto();
                sortFrom = fc; work.Sort(byDistance);
                // a teleport or a long fall can want hundreds at once: make the nearest few each frame so it never hitches
                int most = work.Count > 0 && math.distancesq(work[0], fc) <= 3 ? 64 : 40;
                if (work.Count > most) work.RemoveRange(most, work.Count - most);
                Make(work);
            }

            // mesh the nearest dirty chunks first
            pMesh.Begin();
            work.Clear();
            foreach (var k in want)
                if (chunks.TryGetValue(k, out var ch) && (ch.Dirty || !shown.ContainsKey(k)) && Ready(k))
                    work.Add(k);
            sortFrom = fc; work.Sort(byDistance);
            int done = 0;
            clock.Restart();
            foreach (var k in work)
            {
                if ((done >= Budget || clock.Elapsed.TotalMilliseconds > MeshMs) && math.distancesq(k, fc) > 3) break;
                Build(k);
                done++;
            }
            Meshed = done;
            pMesh.End();
            pCol.Begin();

            // colliders near the player only: the chunks right around them always, the rest a few a frame
            int3 pc = Vox.ChunkOf(PlayerPos);
            int fresh = 0;
            foreach (var kv in shown)
            {
                var s = kv.Value;
                bool near = math.all(math.abs(kv.Key - fc) <= ColliderRange) || math.all(math.abs(kv.Key - pc) <= ColliderRange);
                if (near && !s.hasCol && !s.empty && !bake.Contains(s))
                {
                    bool close = math.all(math.abs(kv.Key - pc) <= 1) || math.all(math.abs(kv.Key - fc) <= 1);
                    if (close || fresh < 12) { bake.Add(s); fresh++; }
                }
                else if (!near && s.hasCol) { s.col.enabled = false; s.hasCol = false; }
            }
            pCol.End();
            Bake();

            // forget what's far away
            if (Time.frameCount % 30 == 0) Evict(fc);
        }

        public float3 PlayerPos;

        /// Has the ground at p been made, meshed and given collision? Falling into ground that isn't ready yet would
        /// drop you straight through it, so the player waits a frame or two instead.
        public bool Ready(float3 p)
        {
            var k = Vox.ChunkOf(p);
            if (k.y > Vox.MaxCy || k.y < Vox.MinCy || k.x < Vox.MinCx || k.x > Vox.MaxCx || k.z < Vox.MinCx || k.z > Vox.MaxCx) return true;
            if (!chunks.TryGetValue(k, out var ch) || ch.Dirty) return false;
            return shown.TryGetValue(k, out var s) && (s.empty || s.hasCol && s.col.sharedMesh);
        }
        readonly HashSet<int3> needSet = new HashSet<int3>();

        bool Ready(int3 k)
        {
            for (int dz = -1; dz <= 1; dz++)
            for (int dy = -1; dy <= 1; dy++)
            for (int dx = -1; dx <= 1; dx++)
                if (!chunks.ContainsKey(k + new int3(dx, dy, dz))) return false;
            return true;
        }

        void Build(int3 k)
        {
            var ch = Live(chunks[k]);
            ch.Dirty = false;
            // gather N+2 samples from up to 27 chunks
            bool pos = false, neg = false;
            int M = MeshJob.M;
            for (int z = -1; z <= Vox.N; z++)
            for (int y = -1; y <= Vox.N; y++)
            {
                int cz = z < 0 ? -1 : z >= Vox.N ? 1 : 0, cy = y < 0 ? -1 : y >= Vox.N ? 1 : 0;
                int lz = z - cz * Vox.N, ly = y - cy * Vox.N;
                for (int x = -1; x <= Vox.N; x++)
                {
                    int cx = x < 0 ? -1 : x >= Vox.N ? 1 : 0;
                    var src = cx == 0 && cy == 0 && cz == 0 ? ch : Live(chunks[k + new int3(cx, cy, cz)]);
                    int lx = x - cx * Vox.N;
                    sbyte d = src.D[lx + ly * Vox.N + lz * Vox.N * Vox.N];
                    samples[(x + 1) + (y + 1) * M + (z + 1) * M * M] = d;
                    if (d > 0) pos = true; else neg = true;
                }
            }
            if (!shown.TryGetValue(k, out var s))
            {
                s = pool.Count > 0 ? pool.Pop() : NewShown();
                s.go.SetActive(true);
                s.go.name = $"Chunk {k.x},{k.y},{k.z}";
                s.go.transform.position = (float3)k * Vox.Chunk;
                shown[k] = s;
            }
            if (!(pos && neg))
            {
                s.empty = true; s.mesh.Clear();
                s.go.GetComponent<MeshRenderer>().enabled = false;
                if (s.hasCol) { s.col.enabled = false; s.hasCol = false; }
                return;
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
            s.go.GetComponent<MeshRenderer>().enabled = !s.empty;
            if (s.hasCol)
            {
                if (s.empty) { s.col.enabled = false; s.hasCol = false; }
                else if (!bake.Contains(s)) bake.Add(s);
            }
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
                s.col.sharedMesh = null;   // the same Mesh object, rebuilt, so make the collider take it again
                s.col.sharedMesh = s.mesh;
                s.hasCol = true;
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
            return new Shown { go = go, mesh = m, col = col };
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
                s.go.SetActive(false);
                s.mesh.Clear();
                if (s.hasCol) { s.col.enabled = false; s.hasCol = false; }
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
            foreach (var s in shown.Values) { s.go.SetActive(false); s.mesh.Clear(); s.col.enabled = false; s.hasCol = false; pool.Push(s); }
            shown.Clear();
            haveAll = false;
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

        /// Every dug chunk, run-length packed. Each chunk keeps its packed bytes until it is dug again, so an autosave
        /// only re-packs what changed; the result is raw and goes through Pack (thread-safe) before it hits the disk.
        public byte[] Save()
        {
            int count = 0, size = 8;
            foreach (var ch in chunks.Values)
            {
                if (!ch.Edited) continue;
                ch.Packed ??= Rle(ch);
                count++; size += ch.Packed.Length;
            }
            var raw = new byte[size];
            System.BitConverter.TryWriteBytes(new Span<byte>(raw, 0, 4), 1); // version
            System.BitConverter.TryWriteBytes(new Span<byte>(raw, 4, 4), count);
            int at = 8;
            foreach (var ch in chunks.Values)
            {
                if (!ch.Edited) continue;
                Buffer.BlockCopy(ch.Packed, 0, raw, at, ch.Packed.Length);
                at += ch.Packed.Length;
            }
            return raw;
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

        /// Deflates Save's raw bytes. Safe off the main thread.
        public static byte[] Pack(byte[] raw)
        {
            using var ms = new MemoryStream();
            using (var z = new System.IO.Compression.DeflateStream(ms, System.IO.Compression.CompressionLevel.Fastest, true))
                z.Write(raw, 0, raw.Length);
            return ms.ToArray();
        }

        public void Load(byte[] data)
        {
            Reset(false);
            if (data == null || data.Length == 0) return;
            using var ms = new MemoryStream(data);
            using var z = new System.IO.Compression.DeflateStream(ms, System.IO.Compression.CompressionMode.Decompress);
            using var r = new BinaryReader(z);
            r.ReadInt32();
            int count = r.ReadInt32();
            for (int c0 = 0; c0 < count; c0++)
            {
                var k = new int3(r.ReadInt32(), r.ReadInt32(), r.ReadInt32());
                var d = new sbyte[Vox.N * Vox.N * Vox.N];
                for (int i = 0; i < d.Length;)
                {
                    int run = r.ReadByte(); sbyte val = r.ReadSByte();
                    for (int j = 0; j < run; j++) d[i++] = val;
                }
                var ch = new Chunk(k) { D = d, Edited = true };
                ch.Packed = Rle(ch);
                chunks[k] = ch;
                haveAll = false;
                Made?.Invoke(ch);
            }
        }
    }
}
