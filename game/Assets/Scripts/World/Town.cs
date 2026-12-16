using System.Collections.Generic;
using UnityEngine;

namespace BB
{
    /// Burrowbay above ground: the beach around Lot 9, the boardwalk, the shops, the sea and the lighthouse.
    public static class Town
    {
        public const float Deck = .6f;        // boardwalk height
        public static Transform Root;
        public static readonly Dictionary<string, Npc> Folk = new Dictionary<string, Npc>();
        static readonly List<(string project, GameObject go)> projectBits = new List<(string, GameObject)>();

        // everything Build() places is fixed for good, so it is static-batched in one go at the end
        static readonly List<GameObject> statics = new List<GameObject>();
        static bool collecting;

        // What you bump into. Ropes and rails aren't here, so there's always a straight way from the hole to Marge, and neither
        // is anything small or soft.
        static readonly HashSet<string> hard = new HashSet<string>
        {
            "barrel", "bench", "crate", "flower_planter", "trash_can", "lantern_post", "lighthouse", "lifeguard_tower", "lot9_shed", "lot9_sign",
            "palm_a", "palm_b", "palm_c", "rock_a", "rock_b", "rock_c", "rock_d", "rock_e", "pier_section", "pier_end", "boat_fishing", "boat_dinghy",
            "market_stall", "museum_wing", "forge_chimney", "forge_bellows", "bounty_board", "charm_case", "charm_cabinet", "charm_vault",
        };

        static GameObject Put(string model, Vector3 p, float yaw, Vector3 size, Color c, float scale = 1)
        {
            var go = Lib.Spawn(model, p, Quaternion.Euler(0, yaw, 0), Root, size, c);
            if (collecting) statics.Add(go);
            if (scale != 1) go.transform.localScale *= scale;
            if (hard.Contains(model)) foreach (var mf in go.GetComponentsInChildren<MeshFilter>()) mf.gameObject.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh;
            // flat and thin things don't need to draw into the sun's shadow map
            if (model == "boardwalk_tile" || model == "rope_span" || model == "fence_post" || model == "boardwalk_rail" || model == "bunting" || model.StartsWith("dune_grass"))
                foreach (var r in go.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return go;
        }

        /// Boats and buoys move with the sea, so they stay out of the static batch. The water stands `paint` metres below their pivot.
        static void Afloat(string model, float x, float z, float yaw, float paint, Vector3 size, Color c)
        {
            var go = Put(model, new Vector3(x, Swell.Sea, z), yaw, size, c);
            statics.Remove(go);
            Swell.Float(go, paint);
        }

        public static void Build()
        {
            Root = new GameObject("Town").transform;
            collecting = true;
            Beach();
            Sea();

            // ---------------------------------------------------- Lot 9
            // a rope fence all the way round, with a gap at the foot of the stairs
            for (int i = 0; i <= 8; i++)
            {
                float t = -Vox.Half + i * 4;
                foreach (var p in new[] { new Vector3(t, 0, -Vox.Half - .4f), new Vector3(t, 0, Vox.Half + .4f), new Vector3(-Vox.Half - .4f, 0, t), new Vector3(Vox.Half + .4f, 0, t) })
                    if (p.x != 0 || p.z < 0) Put("fence_post", p + Vector3.up * .02f, 0, new Vector3(.15f, 1, .15f), new Color(.55f, .4f, .25f));
            }
            for (int i = 0; i < 8; i++)
            {
                float t = -Vox.Half + i * 4 + 2;
                Put("rope_span", new Vector3(t, 0, -Vox.Half - .4f), 0, new Vector3(4, .05f, .05f), new Color(.85f, .75f, .5f));
                if (Mathf.Abs(t) > 3) Put("rope_span", new Vector3(t, 0, Vox.Half + .4f), 0, new Vector3(4, .05f, .05f), new Color(.85f, .75f, .5f));
                Put("rope_span", new Vector3(-Vox.Half - .4f, 0, t), 90, new Vector3(4, .05f, .05f), new Color(.85f, .75f, .5f));
                Put("rope_span", new Vector3(Vox.Half + .4f, 0, t), 90, new Vector3(4, .05f, .05f), new Color(.85f, .75f, .5f));
            }
            Put("lot9_sign", new Vector3(5.5f, 0, Vox.Half + 1.4f), 0, new Vector3(2, 1.6f, .2f), new Color(.95f, .85f, .6f));
            Put("lot9_shed", new Vector3(-12, 0, Vox.Half + 5), 180, new Vector3(4, 3, 3), new Color(.6f, .45f, .3f));

            // ---------------------------------------------------- the boardwalk
            var deck = GameObject.CreatePrimitive(PrimitiveType.Cube);
            deck.name = "Boardwalk";
            deck.transform.SetParent(Root);
            deck.transform.position = new Vector3(0, Deck - .25f, 37);
            deck.transform.localScale = new Vector3(52, .5f, 28);
            deck.GetComponent<Renderer>().sharedMaterial = Look.Plain(new Color(.62f, .46f, .3f));
            if (Lib.Has("boardwalk_tile"))
            {
                Object.Destroy(deck.GetComponent<Renderer>());
                for (float x = -24; x <= 24; x += 4)
                for (float z = 25; z <= 49; z += 4)
                    Put("boardwalk_tile", new Vector3(x, 0, z), 0, Vector3.one, Color.white);   // built from the sand up: its planks top out at Deck
            }
            for (float x = -24; x <= 24; x += 4)
                if (Mathf.Abs(x) > 5) Put("boardwalk_rail", new Vector3(x, Deck, 23.2f), 0, new Vector3(4, 1, .1f), new Color(.9f, .9f, .85f));
            for (float z = 25; z <= 49; z += 4)
            {
                Put("boardwalk_rail", new Vector3(-26, Deck, z), 90, new Vector3(4, 1, .1f), new Color(.9f, .9f, .85f));
                Put("boardwalk_rail", new Vector3(26, Deck, z), 90, new Vector3(4, 1, .1f), new Color(.9f, .9f, .85f));
            }
            Put("boardwalk_stairs", new Vector3(0, 0, 22.2f), 0, new Vector3(8, .3f, 2.4f), new Color(.6f, .45f, .3f));
            // a ramp so the character controller walks up without fuss
            void Ramp(float x, float side, float wide)
            {
                var ramp = new GameObject("Ramp").AddComponent<BoxCollider>().transform;
                ramp.SetParent(Root);
                ramp.position = new Vector3(x, Deck * .5f - .15f, 21.9f * side);
                ramp.rotation = Quaternion.Euler(-12 * side, 0, 0);
                ramp.localScale = new Vector3(wide, .3f, 3.4f);
            }
            Ramp(0, 1, 8);

            // ---------------------------------------------------- shops and their keepers
            // Harbour Square: the shops in a horseshoe round the plaza, open to the lot. Marge and Dex, who you see every
            // trip, are right at the top of the stairs.
            Shop("marge", "shop_sell", new Vector3(-13, Deck, 28.8f), 110, 3.4f, new Color(.95f, .55f, .45f));
            Shop("dex", "shop_gear", new Vector3(13, Deck, 28.8f), 250, 3.6f, new Color(.45f, .7f, .95f));
            Shop("finch", "shop_museum", new Vector3(-16, Deck, 45), 150, 6.6f, new Color(.9f, .88f, .8f));
            Shop("juni", "shop_forge", new Vector3(17, Deck, 45), 215, 3.4f, new Color(.5f, .4f, .38f));
            Shop("mayor", "shop_mayor", new Vector3(0, Deck, 47), 180, 3.4f, new Color(.95f, .85f, .4f));
            // Leave a clear sightline and walking route from the stairs to Marge's counter.
            Shop("pike", "shop_bounty", new Vector3(-8, Deck, 35), 180, 3.1f, new Color(.55f, .75f, .6f));
            Dressing();

            // ---------------------------------------------------- landmarks
            Put("lighthouse", new Vector3(44, 0, -26), 0, new Vector3(5, 22, 5), new Color(.95f, .95f, .95f));
            Put("boardwalk_stairs", new Vector3(32, 0, -22.2f), 180, new Vector3(2.2f, .3f, 2.4f), new Color(.6f, .45f, .3f));
            Ramp(32, -1, 2);
            for (int i = 0; i < 6; i++) Put("pier_section", new Vector3(32, Deck, -26 - i * 6), 0, new Vector3(6, .3f, 4), new Color(.55f, .42f, .3f));
            Put("pier_end", new Vector3(32, Deck, -62), 180, new Vector3(6, .3f, 6), new Color(.55f, .42f, .3f));
            Afloat("boat_fishing", 39, -56, 170, .55f, new Vector3(3, 2, 8), new Color(.9f, .5f, .4f));
            Afloat("boat_dinghy", 26.5f, -44, 20, .38f, new Vector3(1.4f, .6f, 3), new Color(.6f, .8f, .9f));
            Palms();

            // one static batch for the whole town: about 300 props collapse into a few dozen draws
            collecting = false;
            StaticBatchingUtility.Combine(statics.ToArray(), Root.gameObject);
            statics.Clear();

            // the lift
            Lift.Build(Root);
            Sync();
        }

        static void Shop(string who, string model, Vector3 at, float yaw, float front, Color c)
        {
            var b = Put(model, at, yaw, new Vector3(6, 4.5f, 5), c);
            Solid(b);
            var face = Quaternion.Euler(0, yaw, 0) * Vector3.forward;
            // the shopkeeper stands in front of the counter, looking out
            var npc = Npc.Make(who, at + face * front, yaw);
            npc.transform.SetParent(Root, true);
            Folk[who] = npc;
            Interact.Add(() => npc.transform.position + Vector3.up * 1.2f, 3.6f,
                         () => who == "marge" ? "Sell ore to Marge" : "Talk to " + Talk.NameOf(who), () => Ui.Shop(who));
        }

        static void Palms()
        {
            var r = new System.Random(7);
            var spots = new List<Vector3>();
            for (int i = 0; i < 26; i++)
            {
                var p = new Vector3((float)r.NextDouble() * 120 - 60, 0, (float)r.NextDouble() * 70 - 25);
                if (Mathf.Abs(p.x) < 22 && Mathf.Abs(p.z) < 22) continue;   // not in the lot
                if (p.z > 21 && p.z < 53 && Mathf.Abs(p.x) < 28) continue;   // not on the boardwalk
                if (p.z < -24) continue;                                      // not in the sea
                spots.Add(p);
            }
            foreach (var p in spots)
            {
                string m = "palm_" + "abc"[r.Next(3)];
                Put(m, new Vector3(p.x, Beach(p.x, p.z), p.z), (float)r.NextDouble() * 360, new Vector3(.5f, 6, .5f), new Color(.5f, .4f, .3f), .9f + (float)r.NextDouble() * .4f);
            }
        }

        /// Buildings get box colliders from their bounds so you can't walk through them.
        static void Solid(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0 || go.GetComponentInChildren<Collider>()) return;
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            var bc = go.AddComponent<BoxCollider>();
            var inv = go.transform.InverseTransformVector(b.size);
            bc.center = go.transform.InverseTransformPoint(b.center);
            bc.size = new Vector3(Mathf.Abs(inv.x), Mathf.Abs(inv.y), Mathf.Abs(inv.z)) * .86f;
        }

        static void Dressing()
        {
            var r = new System.Random(11);
            float F(float a, float b) => a + (float)r.NextDouble() * (b - a);
            // the plaza
            var post = new Color(.2f, .2f, .2f);
            foreach (var x in new[] { -24.5f, -6.4f, 6.4f, 24.5f }) Put("lantern_post", new Vector3(x, Deck, 24.2f), 0, new Vector3(.2f, 3, .2f), post);
            foreach (var p in new[] { new Vector3(-7, 0, 36), new Vector3(7, 0, 36), new Vector3(-7, 0, 42), new Vector3(7, 0, 42) })
                Put("lantern_post", p + Vector3.up * Deck, 0, new Vector3(.2f, 3, .2f), post);
            Put("flower_planter", new Vector3(0, Deck, 37), 0, new Vector3(1.5f, .6f, 1.5f), new Color(.4f, .7f, .3f), 1.6f);
            for (int i = 0; i < 4; i++)
            {
                float a = i * 90 + 45;
                var d = Quaternion.Euler(0, a, 0) * Vector3.forward;
                Put("bench", new Vector3(0, Deck, 37) + d * 3.2f, a + 180, new Vector3(1.8f, .5f, .5f), new Color(.6f, .45f, .3f));
            }
            foreach (var p in new[] { new Vector3(-13, 0, 35), new Vector3(13, 0, 35), new Vector3(-6, 0, 47), new Vector3(6, 0, 47), new Vector3(-23, 0, 38), new Vector3(23, 0, 38) })
                Put("flower_planter", p + Vector3.up * Deck, F(0, 90), new Vector3(1.5f, .6f, 1.5f), new Color(.4f, .7f, .3f));
            Put("trash_can", new Vector3(-7.8f, Deck, 24.2f), 0, new Vector3(.6f, 1, .6f), new Color(.3f, .5f, .6f));
            Put("trash_can", new Vector3(7.8f, Deck, 24.2f), 0, new Vector3(.6f, 1, .6f), new Color(.3f, .5f, .6f));
            Put("chalkboard", new Vector3(-9.2f, Deck, 25.1f), 140, new Vector3(.8f, 1.2f, .1f), post);
            // somewhere to sit and look at the sea, either end of the square
            foreach (int side in new[] { -1, 1 })
            {
                Put("bench", new Vector3(side * 20.5f, Deck, 26.4f), 180, new Vector3(1.8f, .5f, .5f), new Color(.6f, .45f, .3f));
                Put("bench", new Vector3(side * 23.2f, Deck, 26.4f), 180, new Vector3(1.8f, .5f, .5f), new Color(.6f, .45f, .3f));
                Put("flower_planter", new Vector3(side * 21.8f, Deck, 28.2f), side * 8, new Vector3(1.5f, .6f, 1.5f), new Color(.4f, .7f, .3f));
                Put(side < 0 ? "umbrella_a" : "umbrella_b", new Vector3(side * 21.8f, Deck, 27.1f), side * 30, new Vector3(.1f, 2.4f, .1f), new Color(1, .5f, .4f));
            }
            // Juni's yard
            Put("crate", new Vector3(21.5f, Deck, 40), 12, Vector3.one, new Color(.6f, .45f, .3f));
            Put("crate", new Vector3(22.4f, Deck, 41.2f), 40, Vector3.one, new Color(.6f, .45f, .3f), .8f);
            Put("crate", new Vector3(21.8f, Deck + .95f, 40.3f), 70, Vector3.one, new Color(.6f, .45f, .3f), .7f);
            Put("barrel", new Vector3(20, Deck, 39), 0, new Vector3(.7f, 1, .7f), new Color(.5f, .35f, .2f));
            Put("barrel", new Vector3(23.2f, Deck, 43), 0, new Vector3(.7f, 1, .7f), new Color(.5f, .35f, .2f));
            // Marge's porch
            Put("barrel", new Vector3(-16.6f, Deck, 33), 0, new Vector3(.7f, 1, .7f), new Color(.5f, .35f, .2f));
            Put("crate", new Vector3(-17.4f, Deck, 25.6f), 30, Vector3.one, new Color(.6f, .45f, .3f), .8f);
            // bunting criss-crossing the square
            for (int i = 0; i < 5; i++) Put("bunting", new Vector3(-16 + i * 8, Deck + 4.4f, 31), 0, new Vector3(6, .2f, .05f), new Color(1, .5f, .4f));
            for (int i = 0; i < 4; i++) Put("bunting", new Vector3(-12 + i * 8, Deck + 4.8f, 42), 0, new Vector3(6, .2f, .05f), new Color(1, .5f, .4f));
            // a fringe of palms behind the square
            for (int i = 0; i < 9; i++) Put("palm_" + "abc"[i % 3], new Vector3(-24 + i * 6 + F(-1, 1), Deck, 51.5f + F(-.6f, .6f)), F(0, 360), new Vector3(.5f, 6, .5f), new Color(.5f, .4f, .3f), F(.9f, 1.25f));
            // the beach
            Put("lifeguard_tower", new Vector3(-30, 0, -14), 20, new Vector3(2.5f, 4, 2.5f), new Color(.95f, .95f, .9f));
            Put("sandcastle", new Vector3(24, 0, -8), 30, new Vector3(1.5f, .8f, 1.5f), new Color(.9f, .8f, .55f));
            Put("bucket_spade", new Vector3(25.6f, 0, -7.2f), 0, new Vector3(.3f, .3f, .3f), new Color(.9f, .3f, .3f));
            Put("beach_ball", new Vector3(-22, .2f, -18), 0, new Vector3(.4f, .4f, .4f), new Color(.9f, .9f, .3f));
            for (int i = 0; i < 7; i++)
            {
                float x = F(-55, 55), z = F(-22, -8);
                if (Mathf.Abs(x) < 22) x += Mathf.Sign(x) * 22;
                Put(r.Next(2) == 0 ? "umbrella_a" : "umbrella_b", new Vector3(x, Beach(x, z), z), F(0, 360), new Vector3(.1f, 2.4f, .1f), new Color(1, .5f, .4f));
                Put(r.Next(2) == 0 ? "beach_chair" : "beach_towel", new Vector3(x + 1.2f, Beach(x + 1.2f, z - 1), z - 1), F(150, 210), new Vector3(.7f, .4f, 1.6f), new Color(.4f, .7f, .9f));
            }
            for (int i = 0; i < 18; i++)
            {
                float x = F(-80, 80), z = F(-40, 60);
                if (Mathf.Abs(x) < 24 && Mathf.Abs(z) < 24 || z > 21 && z < 53 && Mathf.Abs(x) < 28) continue;
                string m = (i % 3) switch { 0 => "rock_" + "abcde"[r.Next(5)], 1 => "dune_grass_" + "ab"[r.Next(2)], _ => "driftwood_" + "ab"[r.Next(2)] };
                Put(m, new Vector3(x, Beach(x, z), z), F(0, 360), new Vector3(1, .6f, 1), new Color(.6f, .55f, .5f), F(.8f, 1.4f));
            }
            for (int i = 0; i < 5; i++) Afloat("buoy", -40 + i * 22, -70 - (i % 2) * 14, i * 40, 0, new Vector3(.6f, 1, .6f), new Color(1, .4f, .3f));
        }

        /// The beach outside the voxels: flat round the lot, sloping into the sea to the south.
        public static float Beach(float x, float z)
        {
            float h = 0;
            if (z < -22) h = Mathf.Lerp(0, -3.5f, Mathf.InverseLerp(-22, -56, z));
            float far = Mathf.InverseLerp(26, 40, Mathf.Max(Mathf.Abs(x), Mathf.Abs(z)));
            h += (Mathf.PerlinNoise(x * .05f + 3, z * .05f) - .5f) * 1.2f * far * (z > -22 ? 1 : .3f);
            return h;
        }

        static void Beach()
        {
            // a grid with a hole where the voxel ground is (|x|,|z| < 20)
            const float size = 180, step = 2;
            int n = (int)(size / step);
            var verts = new List<Vector3>();
            var tris = new List<int>();
            var cols = new List<Color>();
            float o = -size / 2;
            for (int z = 0; z <= n; z++)
            for (int x = 0; x <= n; x++)
            {
                float wx = o + x * step, wz = o + z * step + 10;
                verts.Add(new Vector3(wx, Beach(wx, wz), wz));
                float wet = Mathf.InverseLerp(-26, -36, wz);
                cols.Add(new Color(1, 1, wet, 1));   // green: this is the beach (see Terrain.shader)
            }
            float edge = Vox.Half + Vox.Ring * Vox.Chunk;
            for (int z = 0; z < n; z++)
            for (int x = 0; x < n; x++)
            {
                float wx = o + x * step + step / 2, wz = o + z * step + 10 + step / 2;
                if (Mathf.Abs(wx) < edge && Mathf.Abs(wz) < edge) continue;
                int i = z * (n + 1) + x;
                tris.AddRange(new[] { i, i + n + 1, i + 1, i + 1, i + n + 1, i + n + 2 });
            }
            // The voxel ground stops a hand's width short of this grid. A ramp of sand comes out from under it and meets the
            // grid, so the crack shows neither the sea nor a dark line.
            foreach (var turn in new[] { 0, 90, 180, 270 })
            {
                var q = Quaternion.Euler(0, turn, 0);
                int i = verts.Count;
                foreach (var v in new[] { new Vector3(-edge - .3f, -.05f, edge - .6f), new Vector3(-edge - .3f, 0, edge), new Vector3(edge + .3f, -.05f, edge - .6f), new Vector3(edge + .3f, 0, edge) })
                { verts.Add(q * v); cols.Add(new Color(1, 1, 0, 1)); }
                tris.AddRange(new[] { i, i + 1, i + 2, i + 2, i + 1, i + 3 });
            }
            var m = new Mesh { indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            m.SetVertices(verts); m.SetTriangles(tris, 0); m.SetColors(cols);
            m.RecalculateNormals(); m.RecalculateBounds();
            var go = new GameObject("Beach");
            go.transform.SetParent(Root);
            go.AddComponent<MeshFilter>().sharedMesh = m;
            go.AddComponent<MeshRenderer>().sharedMaterial = Look.Terrain;   // the same sand as the lot, so there's no seam
            go.AddComponent<MeshCollider>().sharedMesh = m;
        }

        public static Material WaterMat;
        static void Sea()
        {
            var go = new GameObject("Sea");
            go.transform.SetParent(Root);
            go.transform.position = new Vector3(0, Swell.Sea, 0);
            // a grid that's close-knit by the beach and the pier, where you see the swell up close and boats ride it, and ever
            // wider out to the horizon
            static List<float> Lines(float near, float far)
            {
                var l = new List<float>();
                for (float at = 0, step = 2.5f; ; at += step, step *= at > near ? 1.3f : 1) { l.Add(Mathf.Min(at, far)); if (at >= far) return l; }
            }
            var xs = Lines(60, 300);
            foreach (float x in xs.ToArray()) if (x > 0) xs.Add(-x);
            xs.Sort();
            var zs = Lines(65, 250);
            var verts = new List<Vector3>();
            var tris = new List<int>();
            foreach (float z in zs) foreach (float x in xs) verts.Add(new Vector3(x, 0, -20 - z));   // its near side is under the sand, so the beach makes the shoreline
            for (int z = 0; z + 1 < zs.Count; z++)
            for (int x = 0; x + 1 < xs.Count; x++)
            {
                int i = z * xs.Count + x, below = i + xs.Count;
                tris.AddRange(new[] { i, i + 1, below, below, i + 1, below + 1 });
            }
            var m = new Mesh { name = "Sea" };
            m.SetVertices(verts); m.SetTriangles(tris, 0);
            m.bounds = new Bounds(new Vector3(0, 0, -145), new Vector3(600, 2, 250));   // with room for the waves
            m.UploadMeshData(true);
            go.AddComponent<MeshFilter>().sharedMesh = m;
            var sh = Shader.Find("BB/Water");
            WaterMat = sh ? new Material(sh) : Look.Glowy(new Color(.15f, .5f, .65f), 0, .2f);
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = WaterMat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        /// Town projects show up as new stalls, signs and bunting.
        public static void Sync()
        {
            foreach (var (_, go) in projectBits) if (go) Object.Destroy(go);
            projectBits.Clear();
            var S = Game.S;
            if (S == null) return;
            void Bit(string project, string model, Vector3 p, float yaw, Vector3 size, Color c)
            {
                if (S.Has(project)) projectBits.Add((project, Put(model, p, yaw, size, c)));
            }
            Bit("market", "market_stall", new Vector3(8.8f, Deck, 39), 265, new Vector3(3, 2.6f, 2), new Color(.95f, .7f, .3f));
            Bit("museum_east", "museum_wing", new Vector3(-9, Deck, 50), 165, new Vector3(6, 4, 6), new Color(.85f, .83f, .78f));
            Bit("museum_west", "museum_wing", new Vector3(-22.5f, Deck, 41.5f), 120, new Vector3(6, 4, 6), new Color(.85f, .83f, .78f));
            Bit("forge_2", "forge_chimney", new Vector3(21.5f, Deck, 48.5f), 0, new Vector3(1.4f, 7, 1.4f), new Color(.4f, .3f, .28f));
            Bit("board_2", "bounty_board", new Vector3(-4, Deck, 33.5f), 180, new Vector3(2.4f, 2.2f, .3f), new Color(.6f, .45f, .3f));
            // the charm display grows in place: case, then cabinet, then vault
            string charm = S.Has("charm_3") ? "charm_3" : S.Has("charm_2") ? "charm_2" : "charm_1";
            string charmModel = charm == "charm_3" ? "charm_vault" : charm == "charm_2" ? "charm_cabinet" : "charm_case";
            Bit(charm, charmModel, new Vector3(8.4f, Deck, 32.4f), 235, new Vector3(1.2f, 1.4f, .8f), new Color(.8f, .7f, .5f));
            Bit("forge_3", "forge_bellows", new Vector3(16.4f, Deck, 39.8f), 215, new Vector3(2, 1.6f, 1.4f), new Color(.45f, .3f, .2f));
            Bit("burrow", "pebble_sign", new Vector3(3, 0, Vox.Half + 1.4f), 180, new Vector3(1, 1.2f, .1f), new Color(.6f, .5f, .4f));
            Exhibits(S);
        }

        // ---------------------------------------------------------------- the museum forecourt
        // four plinths flank the museum steps; the latest donations turn slowly on top of them
        static readonly List<GameObject> exhibits = new List<GameObject>();
        static readonly Vector3 MuseumAt = new Vector3(-16, Deck, 45);
        const float MuseumYaw = 150;

        static void Exhibits(State S)
        {
            foreach (var go in exhibits) if (go) Object.Destroy(go);
            exhibits.Clear();
            var rot = Quaternion.Euler(0, MuseumYaw, 0);
            var spots = new[] { new Vector3(-3.6f, 0, 7.6f), new Vector3(3.6f, 0, 7.6f), new Vector3(-5.4f, 0, 7.2f), new Vector3(5.4f, 0, 7.2f) };
            for (int i = 0; i < spots.Length; i++)
            {
                var at = MuseumAt + rot * spots[i];
                var plinth = Put("museum_plinth", at, MuseumYaw, new Vector3(.8f, 1, .8f), new Color(.9f, .88f, .8f), 1.25f);
                Solid(plinth);
                exhibits.Add(plinth);
                int k = S.donated.Count - 1 - i;
                if (k < 0) continue;
                var relic = Lib.Spawn("relic_" + S.donated[k], at + Vector3.up * 1.27f, Quaternion.Euler(0, MuseumYaw + 180, 0), Root, Vector3.one * .3f, new Color(1, .85f, .4f));
                relic.transform.localScale *= 2.6f;
                // seat it just above the velvet (plinth top is 1.015 m before scaling), whatever its size
                var rs = relic.GetComponentsInChildren<Renderer>();
                if (rs.Length > 0)
                {
                    var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds);
                    relic.transform.position += Vector3.up * (at.y + 1.015f * 1.25f + .08f - b.min.y);
                }
                foreach (var c in relic.GetComponentsInChildren<Collider>()) Object.Destroy(c);
                relic.AddComponent<Spin>();
                exhibits.Add(relic);
            }
        }
    }
}
