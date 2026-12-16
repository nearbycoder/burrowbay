using System.Collections.Generic;
using System.Linq;
using Unity.Mathematics;
using UnityEngine;
using Random = Unity.Mathematics.Random;

namespace BB
{
    public enum Kind : byte { Ore, Relic, Journal, Shard, Chest, Bank, Pin }

    /// Something buried: an ore lump, or one of the placed finds.
    public class Node
    {
        public long id;
        public Kind kind;
        public float3 p;
        public quaternion r;
        public float scale = 1;
        public string key;      // ore id, relic id, journal_3, g2_1, chest_pirate …
        public int ore = -1;    // index into Content.Ores
        public GameObject shown;
    }

    /// Puts ore in every chunk as it's made (the same seed always gives the same ore) and places the hand-picked finds:
    /// 60 relics, 12 journal pages, 12 sigil shards, chests and gull banks. Draws ore with instancing.
    public class Finds : MonoBehaviour
    {
        public static Finds I;
        readonly Dictionary<int3, List<Node>> planned = new Dictionary<int3, List<Node>>();
        readonly List<Node> specials = new List<Node>();
        public IReadOnlyList<Node> Specials => specials;
        public Node FirstGlass { get; private set; }
        Ground g;

        public static readonly float[] JournalDepths = { 9, 31, 72, 138, 222, 305, 418, 545, 655, 790, 880, 965 };

        void Awake() => I = this;

        public void Begin(Ground ground, uint seed)
        {
            if (g != null) g.Made -= Populate;
            g = ground;
            g.Made += Populate;
            Plan(seed);
        }

        public static uint Fnv(string s)
        {
            uint h = 2166136261;
            foreach (char ch in s) { h ^= ch; h *= 16777619; }
            return h;
        }

        static long Id(int3 k, int i) => ((long)(k.x + 512) << 50) ^ ((long)(k.y + 4096) << 30) ^ ((long)(k.z + 512) << 18) ^ i;

        // ------------------------------------------------------------ hand-placed finds
        void Plan(uint seed)
        {
            planned.Clear(); specials.Clear();
            var rnd = new Random(seed * 7919u + 17);
            float3 Spot(float min, float max)
            {
                float d = rnd.NextFloat(min, max);
                return new float3(rnd.NextFloat(-Vox.Half + 2.5f, Vox.Half - 2.5f), -d, rnd.NextFloat(-Vox.Half + 2.5f, Vox.Half - 2.5f));
            }
            int n = 0;
            Node Add(Kind k, string key, float3 p, float scale = 1)
            {
                var node = new Node { id = (1L << 62) | Fnv(key), kind = k, key = key, p = p, r = quaternion.Euler(rnd.NextFloat3() * 6.28f), scale = scale };
                specials.Add(node);
                var ck = Vox.ChunkOf(p);
                if (!planned.TryGetValue(ck, out var l)) planned[ck] = l = new List<Node>();
                l.Add(node);
                n++;
                return node;
            }
            foreach (var r in Content.Relics)
            {
                float min = r.min, max = r.max;
                // keep sets out of sealed bands
                Add(Kind.Relic, r.id, Spot(min + 3, max - 3));
            }
            for (int i = 0; i < JournalDepths.Length; i++)
                Add(Kind.Journal, "journal_" + (i + 1), Spot(JournalDepths[i] - 4, JournalDepths[i] + 4));
            for (int gi = 0; gi < Content.Gates.Length; gi++)
            {
                float gd = Content.Gates[gi], top = Gates.Top(gi + 1);
                for (int s = 0; s < 3; s++)
                {
                    float a = math.lerp(top, gd - 8, s / 3f), b = math.lerp(top, gd - 8, (s + 1) / 3f);
                    Add(Kind.Shard, $"g{gi + 1}_{s}", Spot(a, b));
                }
            }
            foreach (var st in Content.Strata)
            {
                string chest = st.n <= 3 ? "chest_crate" : st.n <= 6 ? "chest_strongbox" : st.n <= 8 ? "chest_pirate" : "chest_vault";
                int chests = st.n == 1 ? 5 : 6;
                for (int i = 0; i < chests; i++) Add(Kind.Chest, $"{chest}#{st.n}_{i}", Spot(st.top + 2, st.bottom - 2));
                for (int i = 0; i < 3; i++) Add(Kind.Bank, $"gull_bank#{st.n}_{i}", Spot(st.top + 2, st.bottom - 2));
            }
            // the anchor pins aren't picked up like finds: Pins stands them in the rock, and this is how the radar hears them
            for (int i = 0; i < Pins.Count; i++) specials.Add(new Node { id = Pins.Id(i), kind = Kind.Pin, key = "pin_" + i, p = Pins.At(i) });
            // A shallow first scoop straight ahead of the steps. Plan it last so existing seeds keep
            // their other finds in place. It uses the same exposure, pickup and save rules as any ore.
            float y = GenJob.Surface(new float2(0, 12), seed);
            FirstGlass = Add(Kind.Ore, "sea_glass", new float3(0, y - .42f, 12));
            FirstGlass.ore = System.Array.FindIndex(Content.Ores, o => o.id == FirstGlass.key);
            FirstGlass.scale = Content.Ores[FirstGlass.ore].size;
        }

        /// Which found-only charm (if any) a chest holds. Spread through the strata so the deep has the best ones.
        public static string ChestCharm(string key)
        {
            var found = Content.Charms.Where(c => c.price <= 0).Select(c => c.id).ToArray();
            // stratum from key "chest_x#S_i"
            int hash = key.IndexOf('#');
            int st = int.Parse(key.Substring(hash + 1, key.IndexOf('_', hash) - hash - 1));
            int idx = key[key.Length - 1] - '0';
            if (idx != 2 && idx != 4) return null;   // two charm chests per stratum
            int slot = (st - 1) * 2 + (idx == 2 ? 0 : 1);
            return slot < found.Length ? found[slot] : null;
        }

        // ------------------------------------------------------------ ore in every chunk
        void Populate(Chunk ch)
        {
            Version++;
            ch.Nodes = new List<Node>();
            float3 o = (float3)ch.Key * Vox.Chunk;
            float depth = -(o.y + Vox.Chunk * .5f);
            if (depth < 0 || ch.Key.x < -Vox.Half / 4 || ch.Key.x >= Vox.Half / 4 || ch.Key.z < -Vox.Half / 4 || ch.Key.z >= Vox.Half / 4)
            {
                Attach(ch);
                return;
            }
            var rnd = new Random((uint)(math.hash(ch.Key) ^ (Game.S?.seed ?? 9) * 2654435761u) | 1);
            // rich sand near the top for a quick first loop, then sparser (but pricier) ore the deeper you go: bites get
            // wider faster than packs get bigger, so this is what keeps a trip about a minute long all the way down
            float want = Finds.Richness(depth);
            int tries = (int)want + (rnd.NextFloat() < want - (int)want ? 1 : 0);
            float prism = Stats.PrismChanceSafe;
            for (int i = 0; i < tries; i++)
            {
                float3 lp = rnd.NextFloat3(.4f, Vox.Chunk - .4f);
                float3 p = o + lp;
                if (math.abs(p.x) > Vox.Half - 1.2f || math.abs(p.z) > Vox.Half - 1.2f) continue;   // the lot's edge can't be dug
                float d = -p.y;
                int3 vi = (int3)math.round(lp / Vox.Size);
                vi = math.clamp(vi, 0, Vox.N - 1);
                // In a cave? What you've dug since doesn't count: coming back to a save has to find the same ores in the walls.
                if ((ch.Edited ? GenJob.Pack(g.Base((float3)(ch.Key * Vox.N + vi) * Vox.Size, g.Seed)) : ch.D[vi.x + vi.y * Vox.N + vi.z * Vox.N * Vox.N]) <= 0) continue;
                // pick an ore that lives at this depth
                float total = 0;
                for (int k = 0; k < Content.Ores.Length; k++) total += Weight(Content.Ores[k], d, prism);
                if (total <= 0) continue;
                float pick = rnd.NextFloat(total);
                int ore = 0;
                for (int k = 0; k < Content.Ores.Length; k++)
                {
                    pick -= Weight(Content.Ores[k], d, prism);
                    if (pick <= 0) { ore = k; break; }
                }
                var od = Content.Ores[ore];
                long id = Id(ch.Key, i);
                var node = new Node { id = id, kind = Kind.Ore, ore = ore, key = od.id, p = p, r = rnd.NextQuaternionRotation(), scale = rnd.NextFloat(.85f, 1.25f) * od.size * math.lerp(1, 1.7f, d / 1000) };
                if (Game.S == null || !Game.S.Taken(id)) ch.Nodes.Add(node);   // checked last, so taking one never changes the next
            }
            Attach(ch);
        }

        void Attach(Chunk ch)
        {
            if (!planned.TryGetValue(ch.Key, out var l)) return;
            foreach (var n in l) if (Game.S == null || !Game.S.Taken(n.id)) ch.Nodes.Add(n);
        }

        /// Ore lumps per 4 m block of ground. They get rarer with depth, but bigger and worth far more.
        public static float Richness(float depth) => depth < 40 ? 3.4f : depth < 100 ? 3 : depth < 270 ? 2.5f : depth < 480 ? 2.2f : depth < 720 ? 1.85f : depth < 850 ? 1.6f : 1.45f;

        /// What an average lump of ore at this depth is worth.
        public static float Typical(float depth)
        {
            float worth = 0, all = 0;
            foreach (var o in Content.Ores) { float w = Weight(o, depth, 1); worth += w * o.value; all += w; }
            return all > 0 ? worth / all : 3;
        }

        static float Weight(OreDef o, float d, float prism)
        {
            if (d < o.min || d > o.max) return 0;
            float t = (d - o.min) / (o.max - o.min);
            float shape = math.saturate(t * 4) * math.saturate((1 - t) * 3);   // fade in and out of its range
            float w = o.weight * math.max(.15f, shape);
            if (o.id == "prismite") w *= prism;
            return w;
        }

        // ------------------------------------------------------------ digging them out
        readonly List<Node> hits = new List<Node>();
        /// Everything a bite set free: a sphere, or a capsule along `sweep`. A Magnet Glove with Rip also takes ore still
        /// stuck in the rock up to `rip` metres further out.
        public List<Node> Hit(float3 c, float r, float3 sweep = default, float rip = 0)
        {
            hits.Clear();
            float3 end = c + sweep;
            float along = math.lengthsq(sweep);
            int3 lo = Vox.ChunkOf(math.min(c, end) - r - rip - 1), hi = Vox.ChunkOf(math.max(c, end) + r + rip + 1);
            for (int z = lo.z; z <= hi.z; z++)
            for (int y = lo.y; y <= hi.y; y++)
            for (int x = lo.x; x <= hi.x; x++)
            {
                if (!g.Has(new int3(x, y, z))) continue;
                var ch = g.Get(new int3(x, y, z));
                if (ch.Nodes == null) continue;
                for (int i = ch.Nodes.Count - 1; i >= 0; i--)
                {
                    var n = ch.Nodes[i];
                    float reach = n.kind == Kind.Ore ? .18f * n.scale : .3f;
                    float3 near = along > 0 ? c + sweep * math.saturate(math.dot(n.p - c, sweep) / along) : c;
                    float d = math.distance(n.p, near) - reach;
                    bool free = d < r && Exposed(n.p, near, reach);
                    if (!free && !(n.kind == Kind.Ore && d < r + rip && rip > 0)) continue;
                    hits.Add(n);
                    Version++;
                    ch.Nodes.RemoveAt(i);
                    Game.S.Take(n.id);
                    if (n.shown) Destroy(n.shown);
                }
            }
            return hits;
        }

        /// A find is free once its middle, or its edge nearest the bite, is no longer inside rock.
        bool Exposed(float3 at, float3 c, float reach) => !g.Solid(at) || !g.Solid(at + math.normalizesafe(c - at) * (reach + .15f));

        /// Finds sitting in open air (a cave left them hanging) are picked up by walking into them, or pulled by the magnet.
        public List<Node> Touch(float3 p, float r, System.Func<float3, bool> ok = null)
        {
            hits.Clear();
            int3 lo = Vox.ChunkOf(p - r - 1), hi = Vox.ChunkOf(p + r + 1);
            for (int z = lo.z; z <= hi.z; z++)
            for (int y = lo.y; y <= hi.y; y++)
            for (int x = lo.x; x <= hi.x; x++)
            {
                if (!g.Has(new int3(x, y, z))) continue;
                var ch = g.Get(new int3(x, y, z));
                if (ch.Nodes == null) continue;
                for (int i = ch.Nodes.Count - 1; i >= 0; i--)
                {
                    var n = ch.Nodes[i];
                    if (math.distance(n.p, p) > r || g.Solid(n.p) || ok != null && !ok(n.p)) continue;
                    hits.Add(n);
                    Version++;
                    ch.Nodes.RemoveAt(i);
                    Game.S.Take(n.id);
                    if (n.shown) Destroy(n.shown);
                }
            }
            return hits;
        }

        // ------------------------------------------------------------ the radar
        readonly List<(float s, Node n)> close = new List<(float, Node)>(), dear = new List<(float, Node)>();
        readonly float[] price = new float[Content.Ores.Length];
        /// Lowest score first, never more than `max` of them.
        static void Keep(List<(float s, Node n)> l, int max, float score, Node n)
        {
            if (max <= 0 || l.Count == max && score >= l[max - 1].s) return;
            int i = l.Count;
            while (i > 0 && l[i - 1].s > score) i--;
            l.Insert(i, (score, n));
            if (l.Count > max) l.RemoveAt(max);
        }

        /// What the radar hears within `range`: the `max` nearest ores (and placed finds, if asked), closest first, and the `tags` richest ores.
        public void Scan(float3 p, float range, bool placed, int max, List<Node> near, int tags = 0, List<Node> rich = null)
        {
            near.Clear(); rich?.Clear();
            close.Clear(); dear.Clear();
            if (g == null || range <= 0) return;
            if (tags > 0) for (int i = 0; i < price.Length; i++) price[i] = Stats.Sell("ore_" + Content.Ores[i].id);
            int3 lo = Vox.ChunkOf(p - range), hi = Vox.ChunkOf(p + range);
            lo.x = math.max(lo.x, Vox.MinCx); lo.z = math.max(lo.z, Vox.MinCx);   // there's nothing to hear past the edge of the lot
            hi.x = math.min(hi.x, Vox.MaxCx); hi.z = math.min(hi.z, Vox.MaxCx);
            float r2 = range * range;
            for (int y = lo.y; y <= hi.y; y++)
            for (int z = lo.z; z <= hi.z; z++)
            for (int x = lo.x; x <= hi.x; x++)
            {
                var k = new int3(x, y, z);
                if (!g.Has(k)) continue;
                var nodes = g.Get(k).Nodes;
                if (nodes == null) continue;
                foreach (var n in nodes)
                {
                    if (n.kind != Kind.Ore && !placed) continue;
                    float d = math.distancesq(n.p, p);
                    if (d >= r2) continue;
                    Keep(close, max, d, n);
                    if (tags > 0 && n.kind == Kind.Ore) Keep(dear, tags, -price[n.ore] * 1e4f + d, n);
                }
            }
            foreach (var c in close) near.Add(c.n);
            if (rich != null) foreach (var c in dear) rich.Add(c.n);
        }
        readonly List<Node> around = new List<Node>();
        public List<Node> Around(float3 p, float range, bool placed, int max)
        {
            Scan(p, range, placed, max, around);
            return around;
        }

        /// How far off a seal's shard can be heard before you've stood on the seal: far enough that a shaft anywhere near the
        /// middle of the lot passes all three.
        public const float ShardRange = 22;
        /// The placed finds the radar hears. There's so much ore that they'd never be among the nearest things, so they have a
        /// list of their own: the missing shards of the seal in your way, then the `max` nearest others. Once you've stood on
        /// the seal, its shards are heard from anywhere, and so are the anchor pins all through the Heartstone.
        public void Placed(float3 p, float range, bool relics, bool chests, int max, List<Node> into)
        {
            close.Clear();
            int gate = Gates.Next;
            float hum = Gates.Stood(gate) ? 1e9f : math.max(range, ShardRange);
            bool pins = gate == 0 && -p.y > Content.Gates[^1] && !Pins.Out;
            foreach (var n in specials)
            {
                if (n.kind == Kind.Ore || Game.S.Taken(n.id)) continue;
                float d = math.distance(n.p, p);
                if (n.kind == Kind.Pin) { if (pins) into.Add(n); }
                else if (n.kind == Kind.Shard) { if (d < hum && n.key[1] - '0' == gate) into.Add(n); }
                else if (d < range && (n.kind is Kind.Chest or Kind.Bank ? chests : relics)) Keep(close, max, d, n);
            }
            foreach (var c in close) into.Add(c.n);
        }

        // ------------------------------------------------------------ drawing
        readonly Dictionary<int, List<Matrix4x4>> batches = new Dictionary<int, List<Matrix4x4>>(), glints = new Dictionary<int, List<Matrix4x4>>();
        Mesh[] oreMesh;
        Material[][] oreMats;
        MaterialPropertyBlock mpb;
        public float DrawRange = 26;

        void LateUpdate()
        {
            if (g == null || !g.Focus) return;
            if (oreMesh == null) LoadOreMeshes();
            float3 cam = g.Focus.position;
            // the lists only change when ore is dug or made, or the camera moves a little
            if (Version != drawnVersion || math.distancesq(cam, drawnAt) > .5f || Time.frameCount % 30 == 0) Gather(cam);
            Draw();
        }

        public static int Version;
        int drawnVersion = -1;
        float3 drawnAt = new float3(1e9f);
        void Gather(float3 cam)
        {
            drawnVersion = Version;
            drawnAt = cam;
            foreach (var l in batches.Values) l.Clear();
            foreach (var l in glints.Values) l.Clear();
            float glint = Game.S != null && Game.I.Playing ? Stats.Xray : 0;
            int3 c0 = Vox.ChunkOf(cam);
            int rc = (int)math.ceil(DrawRange / Vox.Chunk);
            for (int y = -rc; y <= rc; y++)
            for (int z = Vox.MinCx; z <= Vox.MaxCx; z++)
            for (int x = Vox.MinCx; x <= Vox.MaxCx; x++)
            {
                var k = new int3(x, c0.y + y, z);
                if (!g.Has(k)) continue;
                var ch = g.Get(k);
                if (ch.Nodes == null) continue;
                foreach (var n in ch.Nodes)
                {
                    float d = math.distance(n.p, cam);
                    if (n.kind == Kind.Ore)
                    {
                        if (d > DrawRange) continue;
                        if (!batches.TryGetValue(n.ore, out var l)) batches[n.ore] = l = new List<Matrix4x4>();
                        l.Add(Matrix4x4.TRS(n.p, n.r, Vector3.one * n.scale));
                        if (d > glint + 1) continue;
                        if (!glints.TryGetValue(n.ore, out var q)) glints[n.ore] = q = new List<Matrix4x4>();
                        q.Add(l[^1]);
                    }
                    else Show(n, d < 30);
                }
            }
        }

        /// Ore the lantern's Glint (or Grandmother's Whisper) picks out, drawn only where rock is in the way.
        Material glintMat;
        void DrawGlints()
        {
            float range = Stats.Xray;
            if (range <= 0) return;
            if (!glintMat) glintMat = new Material(Shader.Find("BB/Glint")) { enableInstancing = true };
            mpb ??= new MaterialPropertyBlock();
            foreach (var kv in glints)
            {
                if (kv.Value.Count == 0) continue;
                var c = Color.Lerp(Content.Ores[kv.Key].tint, Color.white, .15f);
                mpb.SetColor("_Color", c.linear * 1.1f);
                mpb.SetFloat("_Range", range);
                var rp = new RenderParams(glintMat) { matProps = mpb, shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off };
                for (int s = 0; s < oreMesh[kv.Key].subMeshCount; s++) Graphics.RenderMeshInstanced(rp, oreMesh[kv.Key], s, kv.Value, Mathf.Min(1023, kv.Value.Count));
            }
        }

        void Draw()
        {
            if (Game.S != null) DrawGlints();
            foreach (var kv in batches)
            {
                if (kv.Value.Count == 0) continue;
                var mesh = oreMesh[kv.Key];
                var mats = oreMats[kv.Key];
                var rp = new RenderParams(mats[0]) { shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off, receiveShadows = true };
                for (int s = 0; s < mesh.subMeshCount; s++)
                {
                    rp.material = mats[Mathf.Min(s, mats.Length - 1)];
                    for (int i = 0; i < kv.Value.Count; i += 1023)
                        Graphics.RenderMeshInstanced(rp, mesh, s, kv.Value, Mathf.Min(1023, kv.Value.Count - i), i);
                }
            }
        }

        void LoadOreMeshes()
        {
            oreMesh = new Mesh[Content.Ores.Length];
            oreMats = new Material[Content.Ores.Length][];
            for (int i = 0; i < Content.Ores.Length; i++)
            {
                var o = Content.Ores[i];
                var m = Lib.MeshOf("item_ore_" + o.id, out var mats);
                if (!m)
                {
                    m = Look.Rock;
                    var mat = Look.Glowy(o.tint, o.gem ? .6f : 0, o.metal ? .9f : .1f);
                    mats = new[] { mat };
                }
                oreMesh[i] = m;
                oreMats[i] = mats;
            }
        }

        void Show(Node n, bool near)
        {
            if (near && !n.shown)
            {
                string model = n.kind switch
                {
                    Kind.Relic => "relic_buried",
                    Kind.Journal => "journal_page",
                    Kind.Shard => "sigil_shard_" + n.key[1],
                    Kind.Chest => n.key.Substring(0, n.key.IndexOf('#')),
                    Kind.Bank => "gull_bank",
                    _ => "relic_buried"
                };
                var col = n.kind switch { Kind.Relic => new Color(1, .85f, .4f), Kind.Journal => new Color(.95f, .9f, .75f), Kind.Shard => new Color(.4f, 1, .9f), Kind.Chest => new Color(.55f, .35f, .2f), _ => Color.white };
                n.shown = Lib.Spawn(model, n.p, n.kind == Kind.Chest || n.kind == Kind.Bank ? quaternion.Euler(0, ((Quaternion)n.r).eulerAngles.y * Mathf.Deg2Rad, 0) : n.r, transform,
                                    n.kind == Kind.Chest ? new Vector3(.9f, .6f, .6f) : Vector3.one * .4f, col);
                if (n.kind == Kind.Relic || n.kind == Kind.Journal || n.kind == Kind.Shard)
                {
                    var l = new GameObject("glow").AddComponent<Light>();
                    l.transform.SetParent(n.shown.transform, false);
                    l.type = LightType.Point; l.range = 2.2f; l.intensity = 1.6f; l.color = col; l.shadows = LightShadows.None;
                }
            }
            else if (!near && n.shown) { Destroy(n.shown); n.shown = null; }
        }
    }
}
