using System.Collections.Generic;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// The set pieces waiting in the big caverns: the whale, the lava hall, the glowmoss hall, the wreck, the geode,
    /// the old machine and the Heartpearl's chamber. Shown only when you're near.
    public class Deep : MonoBehaviour
    {
        public static Deep I;
        class Piece { public GameObject go; public float depth; }
        readonly List<Piece> pieces = new List<Piece>();
        Transform pearl;
        Light pearlLight;
        Material pearlMat;
        Color pearlGlow;
        float awake = .12f;
        static readonly int Emission = Shader.PropertyToID("_Emission");
        static readonly float4[] none = new float4[0];

        public static void Build(float4[] caverns)
        {
            if (I) Destroy(I.gameObject);
            I = new GameObject("Deep").AddComponent<Deep>();
            I.Make(caverns);
        }

        GameObject Put(string model, Vector3 p, float yaw, float scale = 1, bool solid = false, Vector3? size = null, Color? c = null)
        {
            var go = Lib.Spawn(model, p, Quaternion.Euler(0, yaw, 0), transform, size ?? Vector3.one, c ?? new Color(.6f, .55f, .5f));
            go.transform.localScale *= scale;
            if (solid)
                foreach (var mf in go.GetComponentsInChildren<MeshFilter>())
                    mf.gameObject.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh;
            pieces.Add(new Piece { go = go, depth = -p.y });
            return go;
        }

        static Vector3 Floor(float4 c) => new Vector3(c.x, c.y - c.w * Vox.CavernFloor, c.z);

        void Make(float4[] cv)
        {
            var rnd = new System.Random((int)(Game.S?.seed ?? 9));
            float F(float a, float b) => a + (float)rnd.NextDouble() * (b - a);
            uint seed = Game.S?.seed ?? 9;
            // true when nothing already placed stands within r (in plan) of p
            bool Free(Vector3 p, float r)
            {
                foreach (var pc in pieces)
                {
                    if (!pc.go) continue;
                    foreach (var rd in pc.go.GetComponentsInChildren<Renderer>())
                    {
                        var b = rd.bounds; b.Expand(new Vector3(r * 2, 0, r * 2));
                        if (p.x > b.min.x && p.x < b.max.x && p.z > b.min.z && p.z < b.max.z && p.y > b.min.y - 2 && p.y < b.max.y) return false;
                    }
                }
                return true;
            }
            // hangers sit with their pivot just inside the real cave roof, wherever the roof turns out to be
            Vector3 Roof(Vector3 p)
            {
                if (!Ground.I) return p;
                if (Ground.I.Base(p, seed) > 0)
                {
                    for (float dn = 0; dn < 12; dn += .1f) if (Ground.I.Base(p + Vector3.down * dn, seed) <= 0) return p + Vector3.down * (dn - .2f);
                    return p;
                }
                for (float up = 0; up < 14; up += .1f) if (Ground.I.Base(p + Vector3.up * up, seed) > 0) return p + Vector3.up * (up + .2f);
                return p;
            }
            Vector3 Around(float4 c, float frac) { float a = F(0, Mathf.PI * 2), r = c.w * Vox.CavernFloor * 2 * frac; return Floor(c) + new Vector3(Mathf.Sin(a) * r, 0, Mathf.Cos(a) * r); }

            // 0: a sea cave in the sand
            var f0 = Floor(cv[0]);
            Put("driftwood_a", f0 + new Vector3(1, 0, .5f), F(0, 360));
            Put("buried_plank", f0 + new Vector3(-1, 0, -.6f), F(0, 360));
            // 1: the smugglers' den
            var f1 = Floor(cv[1]);
            Put("wreck_barrel_pile", f1 + new Vector3(1.5f, 0, 1), F(0, 360), .8f);
            Put("buried_plank", f1 + new Vector3(-2, 0, .5f), F(0, 360));
            Put("crate", f1 + new Vector3(-1, 0, -1.5f), F(0, 360));
            Put("root_tangle", Roof(new Vector3(cv[1].x, cv[1].y + cv[1].w * .55f, cv[1].z)), F(0, 360));
            Lamp(f1 + new Vector3(-.5f, 2.2f, 0), new Color(1, .68f, .35f), 11, 16);   // the smugglers left a lantern burning
            // 2: the whale
            var f2 = Floor(cv[2]);
            Put("fossil_whale_ribs", f2, F(0, 360), .85f);
            Lamp(f2 + Vector3.up * 4.5f, new Color(.75f, .82f, 1), 15, 12);
            Put("ammonite_giant", Around(cv[2], .9f), F(0, 360), .8f);
            // 3: the lava hall
            var f3 = Floor(cv[3]);
            var lava = Put("lava_pool", f3 + Vector3.up * .05f, F(0, 360), .9f);
            Vfx.AddLava(f3 + Vector3.up * .5f, 3.6f);
            Put("basalt_columns_a", Around(cv[3], .9f), F(0, 360), .9f);
            Put("basalt_columns_b", Around(cv[3], .95f), F(0, 360), .9f);
            Put("steam_vent", Around(cv[3], .6f), F(0, 360));
            Lamp(f3 + Vector3.up * 1.2f, new Color(1, .45f, .15f), 14, 14);
            // 4: the glowmoss hall
            var c4 = cv[4];
            for (int i = 0; i < 9; i++) Put("glowshroom_" + "abc"[i % 3], Around(c4, F(.2f, .95f)), F(0, 360), F(.7f, 1.4f));
            for (int i = 0; i < 3; i++) Put("moss_curtain", Roof(new Vector3(c4.x + F(-4, 4), c4.y + c4.w * .5f, c4.z + F(-4, 4))), F(0, 360));
            Lamp(Floor(c4) + Vector3.up * 2, new Color(.35f, 1, .7f), 16, 9);
            // 5: the wreck of the Marigold
            var f5 = Floor(cv[5]);
            Put("wreck_galleon", f5, F(0, 360), .72f, true);
            Put("wreck_cannon", Around(cv[5], .85f), F(0, 360));
            Put("wreck_anchor", Around(cv[5], .9f), F(0, 360));
            Put("wreck_barrel_pile", Around(cv[5], .8f), F(0, 360));
            // the galleon's deck stands about 5 m proud of the floor, so its lights hang above it, not inside the hull
            Lamp(f5 + Vector3.up * 7, new Color(.45f, .75f, 1), 22, 26);
            Lamp(f5 + new Vector3(0, 5.5f, 5), new Color(1, .72f, .4f), 9, 12);
            // 6: the geode
            var f6 = Floor(cv[6]);
            Put("geode_shell", f6, F(0, 360), 1.1f, true);
            for (int i = 0; i < 5; i++) Put("crystal_cluster_" + "abc"[i % 3], Around(cv[6], F(.6f, .95f)), F(0, 360), F(.8f, 1.3f));
            Lamp(f6 + Vector3.up * 1.5f, new Color(.6f, .8f, 1), 12, 9);
            // 7: the old machine
            var f7 = Floor(cv[7]);
            Put("machine_gear_giant", f7, F(0, 360), .9f, true);
            Put("machine_piston", Around(cv[7], .8f), F(0, 360));
            Put("machine_pipe", Around(cv[7], .9f), F(0, 360));
            Put("machine_pipe", Around(cv[7], .9f), F(0, 360));
            Lamp(f7 + Vector3.up * 3, new Color(.5f, 1, .85f), 16, 16);
            // 8: the Heartpearl
            var c8 = cv[8];
            var floor = new Vector3(c8.x, c8.y - 1, c8.z);
            Put("heart_chamber", floor, 0, .8f, true);
            var hp = Put("heartpearl", floor + Vector3.up * .68f, 0, .8f, true);
            foreach (var t in hp.GetComponentsInChildren<Transform>()) if (t.name.StartsWith("Glow")) pearl = t;
            if (pearl && pearl.TryGetComponent<Renderer>(out var pr) && pr.sharedMaterial.HasProperty(Emission)) { pearlMat = pr.material; pearlGlow = pearlMat.GetColor(Emission); }
            pearlLight = Lamp(floor + Vector3.up * 2.4f, new Color(1, .55f, .75f), 30, 4);
            Interact.Add(floor + Vector3.up * 2f, 4.5f, "Touch the Heartpearl", () => Ui.Ending(), () => Story.Finale);   // only with the Quake Bore, like the finale itself

            // dripstone: stalactites hung from each cave's real roof, stalagmites on its floor
            foreach (int k in new[] { 0, 1, 2, 4, 5, 7 })
            {
                var c = cv[k];
                int n = c.w < 5 ? 2 : c.w < 8 ? 4 : 5;
                for (int i = 0; i < n; i++)
                {
                    float a = F(0, Mathf.PI * 2), r = c.w * F(.25f, .6f);
                    var top = Roof(new Vector3(c.x + Mathf.Sin(a) * r, c.y + c.w * .3f, c.z + Mathf.Cos(a) * r));
                    Put(i % 2 == 0 ? "stalactite_a" : "stalactite_b", top, F(0, 360), F(.6f, 1.1f) * Mathf.Min(1, c.w / 7));
                }
                if (k == 0 || k == 4) continue;   // the sea cave is too small; the glowmoss hall has its mushrooms
                for (int i = 0; i < n - 1; i++)
                    for (int tries = 0; tries < 8; tries++)
                    {
                        var at = Around(c, F(.75f, .95f)) + Vector3.down * .15f;
                        if (!Free(at, 1.2f)) continue;
                        Put(i % 2 == 0 ? "stalagmite_b" : "stalagmite_a", at, F(0, 360), F(.6f, 1f) * Mathf.Min(1, c.w / 7));
                        break;
                    }
            }

            // the Heartpearl's roots reach up through the chamber floor
            for (int i = 0; i < 7; i++)
            {
                float a = i * Mathf.PI * 2 / 7 + F(-.2f, .2f), r = F(7.5f, 10);
                Put("heart_tendril", floor + new Vector3(Mathf.Sin(a) * r, -.1f, Mathf.Cos(a) * r), F(0, 360), F(.9f, 1.5f));
            }

            // dressing in the plain tunnels: stalactites and rubble
            for (int i = 0; i < 70; i++)
            {
                float d = F(60, 960);
                var st = Content.At(d);
                var p = new Vector3(F(-14, 14), -d, F(-14, 14));
                string m = st.n == 8 ? "crystal_cluster_" + "abc"[rnd.Next(3)] : st.n == 6 ? "glowshroom_" + "abc"[rnd.Next(3)] : "rock_chunk_" + "abcd"[rnd.Next(4)];
                var go = Put(m, p, F(0, 360), F(.6f, 1.2f), false, null, st.a);
                go.SetActive(false);   // placed when the ground around it is open (see Update)
                pieces[^1].depth = -9999;   // marks it as "needs a spot"
                scatter.Add((pieces[^1], p));
            }
        }
        readonly List<(Piece piece, Vector3 p)> scatter = new List<(Piece, Vector3)>();
        float scatterT;

        /// Ultimate lighting: the cavern lamps cast soft shadows (the set pieces throw shapes on the walls).
        public static void Shadows(bool on)
        {
            if (!I) return;
            foreach (var p in I.pieces)
                if (p.go && p.go.TryGetComponent<Light>(out var l)) l.shadows = on ? LightShadows.Soft : LightShadows.None;
        }

        /// URP point lights fall off with the square of distance, so a lamp meant to light a whole cavern needs an
        /// intensity in the tens, not the 1–3 that looks right on a prop next to it.
        Light Lamp(Vector3 p, Color c, float range, float intensity)
        {
            var l = new GameObject("lamp").AddComponent<Light>();
            l.transform.SetParent(transform);
            l.transform.position = p;
            l.type = LightType.Point; l.color = c; l.range = range; l.intensity = intensity; l.shadows = Gfx.Get(Gfx.O.Lights) >= 2 ? LightShadows.Soft : LightShadows.None; l.shadowStrength = .7f;   // rock still catches a little bounce
            pieces.Add(new Piece { go = l.gameObject, depth = -p.y });
            return l;
        }

        void Update()
        {
            var g = Game.I;
            if (g == null || !g.Playing) return;
            float depth = Look.Depth;
            foreach (var p in pieces)
                if (p.depth > -1000 && p.go) p.go.SetActive(Mathf.Abs(p.depth - depth) < 45);
            if (pearl)
            {
                // she's only half awake while the pins are in
                float k = Mathf.Pow(Mathf.Max(0, Mathf.Sin(Time.time * 1.3f)), 8);
                awake = Mathf.MoveTowards(awake, Pins.Out ? 1 : .12f, Time.deltaTime * .4f);
                pearl.localScale = Vector3.one * (1 + k * .04f * awake);
                if (pearlLight) pearlLight.intensity = (3 + k * 3) * awake;
                if (pearlMat && depth > 940) pearlMat.SetColor(Emission, pearlGlow * Mathf.Lerp(.06f, 1, awake));
            }
            // scatter: sit on the floor of whatever cave is near it, once you get close
            scatterT -= Time.deltaTime;
            if (scatterT > 0) return;
            scatterT = .5f;
            for (int i = scatter.Count - 1; i >= 0; i--)
            {
                var (piece, p) = scatter[i];
                if (Mathf.Abs(-p.y - depth) > 20) continue;
                if (Physics.Raycast(p + Vector3.up * 6, Vector3.down, out var hit, 12, g.GroundMask) && !Ground.I.Solid(hit.point + Vector3.up * .6f))
                {
                    piece.go.transform.position = hit.point - Vector3.up * .05f;
                    piece.depth = -hit.point.y;
                    scatter.RemoveAt(i);
                }
            }
        }
    }
}
