using System;
using System.Collections.Generic;
using UnityEngine;

namespace BB
{
    /// Little bits of juice: flying dirt, ore that zips into your pack, coins, loose ore on the floor, thrown flares and dynamite.
    public class Vfx : MonoBehaviour
    {
        public static Vfx I;
        struct Bit { public Vector3 p, v; public float t, life, size; public Color c; public Quaternion r; public Vector3 spin; }
        readonly List<Bit> bits = new List<Bit>();
        readonly List<Matrix4x4> mats = new List<Matrix4x4>();
        readonly List<Vector4> tints = new List<Vector4>();
        Material bitMat;
        MaterialPropertyBlock mpb;
        Mesh cube;

        class Flyer { public GameObject go; public Vector3 from; public float t; public string key; }
        readonly List<Flyer> flyers = new List<Flyer>();
        class LooseOre { public string key; public GameObject go; public Vector3 v; public float t; }
        readonly List<LooseOre> loose = new List<LooseOre>();
        class Thrown { public GameObject go; public Vector3 v; public float t, fuse; public Action<Vector3> boom; public Light light; public bool stuck; }
        readonly List<Thrown> thrown = new List<Thrown>();
        static readonly List<(Vector3 p, float r)> lava = new List<(Vector3, float)>();

        public static void Boot()
        {
            I = new GameObject("Vfx").AddComponent<Vfx>();
            I.bitMat = new Material(Look.Plain(Color.white)) { enableInstancing = true };
            I.mpb = new MaterialPropertyBlock();
            I.cube = Pebble();
        }

        /// A faceted lump: an icosahedron with every corner nudged, flat-shaded.
        static Mesh Pebble()
        {
            float t = (1 + Mathf.Sqrt(5)) / 2;
            var v = new[] { new Vector3(-1, t, 0), new Vector3(1, t, 0), new Vector3(-1, -t, 0), new Vector3(1, -t, 0), new Vector3(0, -1, t), new Vector3(0, 1, t),
                            new Vector3(0, -1, -t), new Vector3(0, 1, -t), new Vector3(t, 0, -1), new Vector3(t, 0, 1), new Vector3(-t, 0, -1), new Vector3(-t, 0, 1) };
            int[] f = { 0,11,5, 0,5,1, 0,1,7, 0,7,10, 0,10,11, 1,5,9, 5,11,4, 11,10,2, 10,7,6, 7,1,8, 3,9,4, 3,4,2, 3,2,6, 3,6,8, 3,8,9, 4,9,5, 2,4,11, 6,2,10, 8,6,7, 9,8,1 };
            var rnd = new System.Random(7);
            for (int i = 0; i < v.Length; i++) v[i] = v[i].normalized * (.42f + (float)rnd.NextDouble() * .16f);
            var pos = new Vector3[f.Length]; var tri = new int[f.Length];
            for (int i = 0; i < f.Length; i++) { pos[i] = v[f[i]]; tri[i] = i; }
            var m = new Mesh { name = "pebble", vertices = pos, triangles = tri };
            m.RecalculateNormals(); m.RecalculateBounds();
            return m;
        }

        // ---------------------------------------------------------------- dirt
        public static void Debris(Vector3 at, Color c, int n, float r)
        {
            if (!I) return;
            var cam = Game.I.Cam.transform;
            // spray sideways and up out of the bite, never into your face
            var side = Vector3.ProjectOnPlane(at - cam.position, cam.forward);
            n = Mathf.Max(1, Mathf.RoundToInt(n * Gfx.EffectsMul));
            for (int i = 0; i < n && I.bits.Count < 600; i++)
            {
                var dir = (side.normalized * .6f + UnityEngine.Random.insideUnitSphere - cam.forward * .25f).normalized;
                I.bits.Add(new Bit
                {
                    p = at + UnityEngine.Random.insideUnitSphere * r * .5f, v = dir * UnityEngine.Random.Range(1.2f, 3.6f) + Vector3.up * 1.8f,
                    life = UnityEngine.Random.Range(.45f, .9f), size = UnityEngine.Random.Range(.025f, .07f),
                    c = c * UnityEngine.Random.Range(.6f, .95f), r = UnityEngine.Random.rotation, spin = UnityEngine.Random.insideUnitSphere * 600,
                });
            }
        }

        /// Bright specks off rock this head can't cut.
        public static void Sparks(Vector3 at, int n)
        {
            if (!I) return;
            var back = -Game.I.Cam.transform.forward;
            for (int i = 0; i < n && I.bits.Count < 700; i++)
                I.bits.Add(new Bit
                {
                    p = at + back * .05f, v = (back + UnityEngine.Random.insideUnitSphere).normalized * UnityEngine.Random.Range(2f, 5.5f) + Vector3.up, life = UnityEngine.Random.Range(.18f, .4f),
                    size = UnityEngine.Random.Range(.015f, .03f), c = new Color(1, .72f, .3f) * 4, r = UnityEngine.Random.rotation, spin = UnityEngine.Random.insideUnitSphere * 900,
                });
        }

        public static void Coins(Vector3 at, int n)
        {
            if (!I) return;
            for (int i = 0; i < n && I.bits.Count < 700; i++)
                I.bits.Add(new Bit
                {
                    p = at + Vector3.up * .3f, v = UnityEngine.Random.insideUnitSphere * 3 + Vector3.up * 4.5f, life = UnityEngine.Random.Range(.8f, 1.4f),
                    size = .09f, c = new Color(1, .78f, .2f), r = UnityEngine.Random.rotation, spin = UnityEngine.Random.insideUnitSphere * 900,
                });
        }

        public static void Explode(Vector3 at)
        {
            if (!I) return;
            var st = Content.At(-at.y);
            Debris(at, st.a, 60, 2.5f);
            for (int i = 0; i < 40; i++)
                I.bits.Add(new Bit { p = at, v = UnityEngine.Random.insideUnitSphere * 9, life = .4f, size = .2f, c = new Color(1, .6f, .2f) * 3, r = UnityEngine.Random.rotation });
            var l = new GameObject("boom").AddComponent<Light>();
            l.transform.position = at;
            l.type = LightType.Point; l.range = 14; l.intensity = 9; l.color = new Color(1, .6f, .3f);
            Destroy(l.gameObject, .25f);
        }

        // ---------------------------------------------------------------- ore into the pack
        public static void Fly(Vector3 from, string key)
        {
            if (!I) return;
            var go = Spawn(key, from);
            I.flyers.Add(new Flyer { go = go, from = from, key = key });
        }

        static GameObject Spawn(string key, Vector3 at)
        {
            string model = key.StartsWith("ore_") ? "item_ore_" + key.Substring(4) : key;
            var o = key.StartsWith("ore_") ? Content.OreOf(key.Substring(4)) : null;
            var go = Lib.Spawn(model, at, UnityEngine.Random.rotation, I.transform, Vector3.one * .16f, o?.tint ?? Color.white);
            foreach (var c in go.GetComponentsInChildren<Collider>()) Destroy(c);
            foreach (var r in go.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return go;
        }

        // ---------------------------------------------------------------- loose ore (when your pack is full)
        public static void Loose(string key, Vector3 at)
        {
            if (!I) return;
            var go = Spawn(key, at);
            I.loose.Add(new LooseOre { key = key, go = go, v = UnityEngine.Random.insideUnitSphere * 1.5f + Vector3.up * 2 });
            while (I.loose.Count > 120) { Destroy(I.loose[0].go); I.loose.RemoveAt(0); }
        }

        /// Thrown out of a full pack: it drops in front of you and isn't picked up again by itself.
        public static void Toss(string key, Vector3 at)
        {
            if (!I) return;
            var fwd = Game.I.Cam.transform.forward;
            var go = Spawn(key, at);
            I.tossed.Add(new LooseOre { key = key, go = go, v = new Vector3(fwd.x, .6f, fwd.z) * 2.4f + UnityEngine.Random.insideUnitSphere * .6f });
            while (I.tossed.Count > 24) { Destroy(I.tossed[0].go); I.tossed.RemoveAt(0); }
        }
        readonly List<LooseOre> tossed = new List<LooseOre>();

        public static void Magnet(Vector3 at, float range)
        {
            if (!I) return;
            foreach (var l in I.loose) if (Vector3.Distance(l.go.transform.position, at) < range) l.t = -10;   // pulled no matter what
        }

        // ---------------------------------------------------------------- thrown things
        public static void Throw(string model, Vector3 at, Vector3 v, float fuse, Action<Vector3> boom, Color glow, float light)
        {
            if (!I) return;
            var go = Lib.Spawn(model, at, UnityEngine.Random.rotation, I.transform, Vector3.one * .18f, glow);
            foreach (var c in go.GetComponentsInChildren<Collider>()) Destroy(c);
            var l = go.AddComponent<Light>();
            l.type = LightType.Point; l.range = light; l.intensity = 3; l.color = glow; l.shadows = LightShadows.None;
            I.thrown.Add(new Thrown { go = go, v = v, fuse = fuse, boom = boom, light = l });
        }

        // ---------------------------------------------------------------- lava (heats you up)
        public static void AddLava(Vector3 p, float r) => lava.Add((p, r));
        public static void ClearLava() => lava.Clear();
        public static bool NearLava(Vector3 p)
        {
            foreach (var (c, r) in lava) if ((p - c).sqrMagnitude < r * r) return true;
            return false;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            var g = Game.I;
            if (g == null) return;
            var cam = g.Cam.transform;

            // dirt and coins
            mats.Clear(); tints.Clear();
            for (int i = bits.Count - 1; i >= 0; i--)
            {
                var b = bits[i];
                b.t += dt;
                if (b.t > b.life) { bits.RemoveAt(i); continue; }
                b.v.y -= 14 * dt;
                b.p += b.v * dt;
                b.r = Quaternion.Normalize(b.r * Quaternion.Euler(b.spin * dt));
                bits[i] = b;
                // one that flies right up to the lens would fill the view, so they shrink away as they get there
                float s = b.size * (1 - Mathf.Pow(b.t / b.life, 3)) * Mathf.Clamp01((Vector3.Distance(b.p, cam.position) - .3f) * 2.5f);
                mats.Add(Matrix4x4.TRS(b.p, b.r, Vector3.one * s));
                tints.Add(new Vector4(b.c.r, b.c.g, b.c.b, 1));
            }
            if (mats.Count > 0)
            {
                mpb.Clear();
                mpb.SetVectorArray("_Tint", tints);
                var rp = new RenderParams(bitMat) { matProps = mpb, shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off };
                Graphics.RenderMeshInstanced(rp, cube, 0, mats);
            }

            // ore flying to you
            var target = cam.position + cam.forward * .4f - cam.up * .35f;
            for (int i = flyers.Count - 1; i >= 0; i--)
            {
                var f = flyers[i];
                f.t += dt * 2.6f;
                if (f.t >= 1 || !f.go) { if (f.go) Destroy(f.go); flyers.RemoveAt(i); continue; }
                float k = f.t * f.t;
                var mid = (f.from + target) / 2 + Vector3.up * .6f;
                var p = Vector3.Lerp(Vector3.Lerp(f.from, mid, k), Vector3.Lerp(mid, target, k), k);
                f.go.transform.position = p;
                f.go.transform.localScale = Vector3.one * Mathf.Lerp(1, .3f, k);
                f.go.transform.Rotate(300 * dt, 500 * dt, 0);
            }

            // loose ore: falls, rests, gets pulled in by the magnet glove
            var me = g.P.transform.position + Vector3.up * .8f;
            float pull = Stats.Magnet;
            for (int i = loose.Count - 1; i >= 0; i--)
            {
                var l = loose[i];
                if (!l.go) { loose.RemoveAt(i); continue; }
                l.t += dt;
                var pos = l.go.transform.position;
                float d = Vector3.Distance(pos, me);
                bool room = g.PackFree > 0;
                if (room && (d < pull || l.t < -1))
                {
                    pos = Vector3.MoveTowards(pos, me, dt * (4 + (pull - d) * 3));
                    if (d < .7f && g.Pocket(l.key, pos)) { Destroy(l.go); loose.RemoveAt(i); Sfx.Play("ore_pop", pos, .5f); continue; }
                }
                else if (room && d < 1.2f && g.Pocket(l.key, pos)) { Destroy(l.go); loose.RemoveAt(i); continue; }
                else
                {
                    l.v.y -= 14 * dt;
                    var next = pos + l.v * dt;
                    if (Physics.Linecast(pos, next, out var hit, g.GroundMask | 1 << Gates.Layer, QueryTriggerInteraction.Ignore)) { next = hit.point + hit.normal * .08f; l.v = Vector3.zero; }
                    pos = next;
                }
                l.go.transform.position = pos;
            }

            // ore a better find pushed out: tumbles away and shrinks to nothing
            for (int i = tossed.Count - 1; i >= 0; i--)
            {
                var l = tossed[i];
                l.t += dt;
                if (l.t > 1.2f || !l.go) { if (l.go) Destroy(l.go); tossed.RemoveAt(i); continue; }
                l.v.y -= 14 * dt;
                l.go.transform.position += l.v * dt;
                l.go.transform.Rotate(260 * dt, 340 * dt, 0);
                l.go.transform.localScale = Vector3.one * Mathf.Clamp01((1.2f - l.t) * 3);
            }

            // thrown things
            for (int i = thrown.Count - 1; i >= 0; i--)
            {
                var t = thrown[i];
                t.t += dt;
                var pos = t.go.transform.position;
                if (!t.stuck)
                {
                    t.v.y -= 16 * dt;
                    var next = pos + t.v * dt;
                    if (Physics.Linecast(pos, next, out var hit, g.GroundMask | 1 << Gates.Layer, QueryTriggerInteraction.Ignore))
                    {
                        next = hit.point + hit.normal * .1f;
                        t.v = Vector3.Reflect(t.v, hit.normal) * .3f;
                        if (t.v.magnitude < 1.2f) t.stuck = true;
                    }
                    t.go.transform.position = next;
                    t.go.transform.Rotate(400 * dt, 0, 200 * dt);
                }
                t.light.intensity = 2.5f + Mathf.PerlinNoise(Time.time * 12, i) * 1.5f;
                if (t.t >= t.fuse)
                {
                    t.boom?.Invoke(t.go.transform.position);
                    Destroy(t.go);
                    thrown.RemoveAt(i);
                }
            }
        }
    }
}
