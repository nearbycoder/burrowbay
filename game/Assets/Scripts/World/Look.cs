using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace BB
{
    /// Shared materials and the light, fog and colour of wherever the camera is: sunny beach, then darker and stranger
    /// as you go down. Also feeds the terrain shader its strata.
    public static class Look
    {
        static readonly Dictionary<Color, Material> plain = new Dictionary<Color, Material>();
        static Shader prop;
        static Mesh rock;
        public static Material Terrain;

        static Shader Prop => prop ? prop : prop = Shader.Find("BB/Prop");

        public static Material Plain(Color c)
        {
            if (plain.TryGetValue(c, out var m)) return m;
            m = new Material(Prop) { enableInstancing = true };
            m.SetColor("_Color", c);
            m.SetFloat("_Smooth", .45f);
            plain[c] = m;
            return m;
        }

        public static Material Glowy(Color c, float emit, float metal)
        {
            var m = new Material(Prop) { enableInstancing = true };
            m.SetColor("_Color", c);
            m.SetFloat("_Metallic", metal);
            m.SetFloat("_Smooth", .8f);
            m.SetColor("_Emission", c * emit);
            return m;
        }

        /// A knobbly lump, for ore that hasn't been modelled.
        public static Mesh Rock
        {
            get
            {
                if (rock) return rock;
                var src = Resources.GetBuiltinResource<Mesh>("Sphere.fbx");
                rock = Object.Instantiate(src);
                var v = rock.vertices;
                for (int i = 0; i < v.Length; i++)
                {
                    var p = v[i];
                    float n = Mathf.PerlinNoise(p.x * 3 + 5, p.y * 3 + p.z * 2) * .5f + .75f;
                    v[i] = p * .32f * n;
                }
                rock.vertices = v;
                rock.RecalculateNormals();
                rock.RecalculateBounds();
                return rock;
            }
        }

        public static void Setup()
        {
            var lib = Lib.I;
            Terrain = new Material(Shader.Find("BB/Terrain"));
            if (lib && lib.strataAlbedo)
            {
                Terrain.SetTexture("_Albedo", lib.strataAlbedo);
                Terrain.SetTexture("_Normal", lib.strataNormal);
                Terrain.SetTexture("_Mask", lib.strataMask);
                Terrain.SetFloat("_HasTex", 1);
            }
            int n = Content.Strata.Length;
            var a = new Vector4[12]; var b = new Vector4[12]; var gl = new Vector4[12]; var top = new float[12];
            for (int i = 0; i < n; i++)
            {
                var s = Content.Strata[i];
                a[i] = s.a.linear; b[i] = s.b.linear; gl[i] = new Vector4(s.glow.linear.r, s.glow.linear.g, s.glow.linear.b, s.glowAmt); top[i] = s.top;
            }
            for (int i = n; i < 12; i++) top[i] = 99999;
            Shader.SetGlobalVectorArray("_BB_StrataA", a);
            Shader.SetGlobalVectorArray("_BB_StrataB", b);
            Shader.SetGlobalVectorArray("_BB_StrataGlow", gl);
            Shader.SetGlobalFloatArray("_BB_StrataTop", top);
            Shader.SetGlobalFloat("_BB_StrataCount", n);
            Shader.SetGlobalVector("_BB_Claim", new Vector4(Vox.Half, 0, 0, 0));
        }

        // ---------------------------------------------------------------- per frame
        static Color sky = new Color(.62f, .78f, .95f), equator = new Color(.86f, .8f, .7f), ground = new Color(.55f, .45f, .32f);
        public static float Depth;   // smoothed camera depth
        static float beam;           // how strong the lantern's beam is in the rock around you

        public static void Frame(Camera cam, Light sun, float pulse)
        {
            float d = Mathf.Max(0, -cam.transform.position.y);
            Depth = Mathf.Lerp(Depth, d, 1 - Mathf.Exp(-Time.deltaTime * 3));
            var st = Content.At(Depth);
            // ambient that reaches below ground: dim, tinted by the stratum
            var deep = Color.Lerp(new Color(.07f, .065f, .06f), st.ambient * 1.4f, .7f);
            // the darkest rock (loam, the fleet, the machine) still needs enough light to read the tunnel's shape
            float lum = deep.r * .2126f + deep.g * .7152f + deep.b * .0722f;
            if (lum < .12f) deep *= Mathf.Min(2.6f, .12f / Mathf.Max(.01f, lum));
            if (st.n == 6) deep += new Color(.0f, .05f, .04f);
            if (st.n == 10) deep += new Color(.06f, .02f, .03f) * (1 + pulse * .6f);
            float k = QualitySettings.activeColorSpace == ColorSpace.Linear ? 1 : 1;
            Shader.SetGlobalColor("_BB_Sky", sky.linear * 1.1f * k);
            Shader.SetGlobalColor("_BB_Equator", equator.linear * .9f);
            Shader.SetGlobalColor("_BB_Ground", ground.linear * .7f);
            Shader.SetGlobalColor("_BB_Deep", deep.linear);
            Shader.SetGlobalVector("_BB_Sun", new Vector4(-2.5f, 12f, 0, 0));
            Shader.SetGlobalFloat("_BB_Pulse", pulse);
            // the lantern's beam, stronger in dark rock: loam and basalt swallow light that sand throws back
            var rock = Color.Lerp(st.a, st.b, .4f).linear;
            float want = Mathf.Clamp(.115f / Mathf.Max(.01f, rock.r * .2126f + rock.g * .7152f + rock.b * .0722f), .42f, 2.3f);
            beam = beam <= 0 ? want : Mathf.Lerp(beam, want, 1 - Mathf.Exp(-Time.deltaTime * 1.5f));
            float reach = Game.S == null ? 9 : Stats.Light, on = Mathf.InverseLerp(1.5f, 8, d);
            var head = cam.transform;
            var at = head.position;
            Shader.SetGlobalVector("_BB_Lamp", new Vector4(at.x, at.y, at.z, on > 0 ? reach : 0));
            Shader.SetGlobalVector("_BB_LampDir", head.forward);
            Shader.SetGlobalVector("_BB_LampTint", new Vector4(1, .85f, .64f) * (beam * on));
            // fog: soft haze on the beach, close and coloured underground. A longer beam pushes it back.
            float under = Mathf.InverseLerp(1, 14, Depth);
            var fogCol = Color.Lerp(new Color(.72f, .86f, .96f), st.fog, under);
            Shader.SetGlobalVector("_BB_Fog", new Vector4(Mathf.Lerp(60, Mathf.Max(6, reach * .55f), under), Mathf.Lerp(.004f, .05f, under), 0, 0));
            Shader.SetGlobalColor("_BB_FogColor", new Color(fogCol.linear.r, fogCol.linear.g, fogCol.linear.b, Mathf.Lerp(.4f, .92f, under)));
            if (sun) { sun.intensity = Mathf.Lerp(2.05f, 0, Mathf.InverseLerp(10, 40, Depth)); sun.enabled = sun.intensity > .01f; }   // off underground: no shadow cascades to draw
            Ends(cam, d, fogCol, reach);
            RenderSettings.ambientMode = AmbientMode.Trilight;
        }

        static Transform dark;
        /// The rock is only drawn so far each way (Ground.Up and Ground.Down), and past that a long shaft used to end in a
        /// disc of sky. Below, a black floor the fog tints like the last of the rock. Above, once the mouth of the hole is
        /// out of reach, daylight that dims as you leave it behind. It also stands in for rock that isn't built yet.
        static void Ends(Camera cam, float depth, Color fog, float reach)
        {
            if (!dark)
            {
                var go = GameObject.CreatePrimitive(PrimitiveType.Quad);
                go.name = "Dark";
                Object.Destroy(go.GetComponent<Collider>());
                var r = go.GetComponent<Renderer>();
                r.sharedMaterial = Plain(Color.black);
                r.shadowCastingMode = ShadowCastingMode.Off;
                r.receiveShadows = false;
                dark = go.transform;
                dark.rotation = Quaternion.Euler(90, 0, 0);
                dark.localScale = Vector3.one * (Vox.Half + Vox.Chunk) * 2;
            }
            int row = Mathf.FloorToInt(cam.transform.position.y / Vox.Chunk), up = Ground.I ? Ground.I.Up : 5, down = Ground.I ? Ground.I.Down : 9;
            dark.position = new Vector3(0, (row - down) * Vox.Chunk + .05f, 0);
            bool mouth = (row + up + 1) * Vox.Chunk > -.5f;
            cam.clearFlags = mouth ? CameraClearFlags.Skybox : CameraClearFlags.SolidColor;
            float haze = (1 - Mathf.Exp(-Mathf.Max(0, up * Vox.Chunk - Mathf.Max(6, reach * .55f)) * .05f)) * .92f;
            cam.backgroundColor = Color.Lerp(new Color(.06f, .2f, .62f), (fog.linear * haze).gamma, Mathf.SmoothStep(0, 1, Mathf.InverseLerp(18, 60, depth)));
        }
    }
}
