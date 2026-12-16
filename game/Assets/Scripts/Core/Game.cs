using System.Collections.Generic;
using System.Linq;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace BB
{
    /// Builds the world, owns the save, and runs the clock: money systems, story beats, music.
    /// The money lives in Game.Econ.cs and the story in Game.Story.cs.
    [DefaultExecutionOrder(-100)]
    public partial class Game : MonoBehaviour
    {
        public static Game I;
        public static State S;
        public bool Playing;                    // in the world (not on the title screen)
        public bool Busy => Ui.Open || (Talk.I && Talk.I.Blocking) || Riding;
        public bool God, Riding, WindUsed;
        public int GroundMask;
        public float CoolT, ClamT, SonarT;
        public Camera Cam;
        public Light Sun;
        public Player P;
        public Ground G;
        public Finds F;
        float saveT, worldT;
        public float Weight => S == null ? 0 : Mathf.Clamp01(S.pack.Count / (float)Mathf.Max(1, Stats.Pack));

        void Awake()
        {
            I = this;
            Application.targetFrameRate = Lite.On ? 60 : -1;
            QualitySettings.vSyncCount = 1;
            Time.maximumDeltaTime = .1f;   // a long hitch holds the world up for a moment instead of throwing you forward
            S = new State();
            Build();
        }

        // ---------------------------------------------------------------- building the world
        void Build()
        {
            Look.Setup();
            gameObject.AddComponent<AutoQuality>();
            GroundMask = 1 << 0;

            // sun
            var sunGo = new GameObject("Sun");
            Sun = sunGo.AddComponent<Light>();
            Sun.type = LightType.Directional;
            Sun.color = new Color(1, .95f, .86f);
            Sun.intensity = 2.05f;
            Sun.shadows = LightShadows.Soft;
            Sun.shadowStrength = .85f;
            sunGo.transform.rotation = Quaternion.Euler(48, -35, 0);
            RenderSettings.sun = Sun;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            var sky = new Material(Shader.Find("Skybox/Procedural"));
            sky.SetFloat("_SunSize", .045f); sky.SetFloat("_AtmosphereThickness", .75f); sky.SetColor("_SkyTint", new Color(.45f, .62f, .95f));
            sky.SetColor("_GroundColor", new Color(.36f, .55f, .66f)); sky.SetFloat("_Exposure", 1.25f);
            RenderSettings.skybox = sky;

            // post
            var vol = new GameObject("Post").AddComponent<Volume>();
            vol.isGlobal = true;
            var prof = ScriptableObject.CreateInstance<VolumeProfile>();
            var tm = prof.Add<Tonemapping>(); tm.mode.Override(TonemappingMode.ACES);
            var bl = prof.Add<Bloom>(); bl.intensity.Override(.55f); bl.threshold.Override(1.2f); bl.scatter.Override(.6f);
            // the room behind an open menu goes soft (High and up); camera blur is off unless asked for
            var dof = prof.Add<DepthOfField>(); dof.mode.Override(DepthOfFieldMode.Gaussian); dof.gaussianStart.Override(.2f); dof.gaussianEnd.Override(1.2f); dof.gaussianMaxRadius.Override(1.5f); dof.highQualitySampling.Override(true); dof.active = false;
            var mb = prof.Add<MotionBlur>(); mb.quality.Override(MotionBlurQuality.Medium); mb.intensity.Override(.2f); mb.active = false;
            var ca = prof.Add<ColorAdjustments>(); ca.saturation.Override(18); ca.contrast.Override(14); ca.postExposure.Override(.12f);
            var vg = prof.Add<Vignette>(); vg.intensity.Override(.22f); vg.smoothness.Override(.45f);
            vol.profile = prof;
            Vignette = vg; Grade = ca; Bloom = bl; Blur = dof; Motion = mb;

            // ground
            var gGo = new GameObject("Ground");
            G = gGo.AddComponent<Ground>();
            G.Mat = Look.Terrain;
            // phones keep fewer chunks around and mesh fewer a frame; the tunnels hide the shorter view
            if (Lite.On) { G.Up = 4; G.Down = 7; G.Budget = 12; }
            G.Hardness = Content.Hardness;
            G.Sealed = p => Gates.SealedAt(p);
            F = gGo.AddComponent<Finds>();

            // player
            var pl = new GameObject("Player");
            pl.layer = 2; // ignore raycast: digging rays pass through you
            var cc = pl.AddComponent<CharacterController>();
            cc.height = 1.75f; cc.radius = .34f; cc.center = new Vector3(0, .875f, 0); cc.stepOffset = .5f; cc.slopeLimit = 55; cc.skinWidth = .04f;
            P = pl.AddComponent<Player>();
            var head = new GameObject("Head").transform;
            head.SetParent(pl.transform, false);
            head.localPosition = new Vector3(0, 1.58f, 0);
            P.head = head;
            var camGo = new GameObject("Camera");
            camGo.transform.SetParent(head, false);
            Cam = camGo.AddComponent<Camera>();
            Cam.nearClipPlane = .04f; Cam.farClipPlane = 900; Cam.fieldOfView = 72;
            camGo.AddComponent<AudioListener>();
            var data = camGo.AddComponent<UniversalAdditionalCameraData>();
            data.renderPostProcessing = true;
            data.antialiasing = Lite.On ? AntialiasingMode.None : AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            camGo.tag = "MainCamera";
            P.cam = Cam;
            var lan = new GameObject("Lantern").AddComponent<Light>();
            lan.transform.SetParent(camGo.transform, false);
            lan.transform.localPosition = new Vector3(.15f, .1f, 0);
            lan.type = LightType.Spot; lan.spotAngle = 95; lan.innerSpotAngle = 40; lan.color = new Color(1, .9f, .75f);
            lan.shadows = Lite.On ? LightShadows.None : LightShadows.Soft; lan.shadowStrength = .8f;
            P.lantern = lan;
            var fill = new GameObject("Glow").AddComponent<Light>();   // a soft point so the walls right beside you aren't black
            fill.transform.SetParent(camGo.transform, false);
            fill.type = LightType.Point; fill.range = 5; fill.intensity = .7f; fill.color = new Color(1, .85f, .7f); fill.shadows = LightShadows.None;
            Glow = fill;
            G.Focus = camGo.transform;

            Debug.Log("[bb] boot: systems");
            Sfx.Boot(camGo.transform);
            Music.Boot();
            Talk.Boot();
            Vfx.Boot();
            Gadgets.Boot();
            Town.Build();
            Gates.Build();
            ViewModel.Make(P);
            Motes.Make(transform);
            Gfx.Boot();
            Debug.Log("[bb] boot: world built");
        }
        public bool InSight(Unity.Mathematics.float3 at)
        {
            var from = Cam.transform.position;
            var to = (Vector3)at;
            var d = to - from;
            return !Physics.Raycast(from, d.normalized, Mathf.Max(0, d.magnitude - .35f), GroundMask, QueryTriggerInteraction.Ignore);
        }
        public Vignette Vignette;
        public ColorAdjustments Grade;
        public Bloom Bloom;
        public DepthOfField Blur;
        public MotionBlur Motion;
        public Light Glow;

        void Start()
        {
            Debug.Log("[bb] start: title");
            Ui.Title();
            Music.Want = "title";
            Music.WantAmb = "amb_beach";
            // keep the camera on the beach behind the title
            P.Place(new Vector3(-6, Town.Deck, 30), 160);
            P.pitch = -6;
            G.Shape(Caverns(S.seed), Content.Gates);
            F.Begin(G, S.seed);
            Deep.Build(Caverns(S.seed));
            // test switches for builds: -bb-bot plays the game by itself, -bb-perf logs frame times
            var args = System.Array.ConvertAll(Cli.Args, a => a.ToLowerInvariant());
            Debug.Log("[bb] start: ready");
            if (System.Array.IndexOf(args, "-bb-cold") < 0) StartCoroutine(Warm.Up());
            if (System.Array.IndexOf(args, "-bb-perf") >= 0) Perf.Start(System.Array.IndexOf(args, "-bb-preset") >= 0 ? "build_" + Gfx.PresetNames[Gfx.Preset].ToLowerInvariant() : "build");
            if (System.Array.IndexOf(args, "-bb-film") >= 0) Director.Go();
            if (System.Array.IndexOf(args, "-bb-tour") >= 0) { Tour.DigOnly = System.Array.IndexOf(args, "-bb-tour-dig") >= 0; Tour.Run(); }
            else if (System.Array.IndexOf(args, "-bb-bot") >= 0) Bot.Run(System.Array.IndexOf(args, "-bb-fast") >= 0 ? 8 : 1, 14, "build");
        }

        // the title screen: a slow drift high over Lot Nine with the town behind it
        float titleT, touchT;
        void TitleCam(float dt)
        {
            titleT += dt;
            float a = 2.15f + Mathf.Sin(titleT * .045f) * .3f;
            var focus = new Vector3(-6, 2, 30);
            var pos = focus + new Vector3(Mathf.Sin(a) * 30, 8.5f + Mathf.Sin(titleT * .07f) * 1.2f, Mathf.Cos(a) * 30);
            var dir = (focus - pos).normalized;
            P.cc.enabled = false;
            P.transform.position = pos - Vector3.up * 1.6f;
            P.yaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
            P.pitch = -Mathf.Asin(dir.y) * Mathf.Rad2Deg;
            P.transform.rotation = Quaternion.Euler(0, P.yaw, 0);
            P.head.localRotation = Quaternion.Euler(P.pitch, 0, 0);
        }

        /// Starts or resumes. `fresh` wipes the save; `tide` keeps the State that Story.NewTide just made.
        public void Begin(bool fresh, bool tide = false)
        {
            List<byte[]> ground = null;
            if (tide) { Fresh = true; Saves.Wipe(); }
            else if (fresh || !Saves.Exists)
            {
                Saves.Wipe();
                S = new State { seed = (uint)UnityEngine.Random.Range(1, 1 << 20) };
                Fresh = true;
            }
            else
            {
                var (st, gr) = Saves.Read();
                S = st ?? new State { seed = (uint)UnityEngine.Random.Range(1, 1 << 20) };
                ground = st != null ? gr : null;
                Fresh = st == null;
            }
            Stats.Dirty();
            var cav = Caverns(S.seed);
            G.Seed = S.seed;
            G.Shape(cav, Content.Gates);
            F.Begin(G, S.seed);           // plan the finds before any chunk is made
            G.Load(ground);
            Vfx.ClearLava();
            Deep.Build(cav);
            Gates.Sync();
            Pins.Sync();
            Lift.Sync();
            Gadgets.Sync();
            Town.Sync();
            ViewModel.Refresh();
            P.Place(Fresh ? new Vector3(0, Town.Deck + .1f, 28) : S.pos, Fresh ? 180 : S.yaw);
            P.hp = S.hp < 0 ? Stats.Hp(0) : S.hp;
            P.heat = S.heat;
            P.fuel = Stats.Fuel;
            WindUsed = false;
            Playing = true;
            Ui.Hud(true);
            Offline();
            if (S.hot.Count == 0) RollHotPicks();
            FillBounties();
            Story.Begin(Fresh);
            In.TakeMouse(true);
            Save();
        }

        /// Back to the surface (recall shell, the pause menu's unstuck, after the ending).
        public void Recall()
        {
            Ui.Fade(() =>
            {
                bool sell = S.pack.Count > 0;   // something to sell? then face Marge, not the hole you just left
                P.Place(new Vector3(0, Town.Deck + .1f, 26), sell ? -80 : 180);
                P.heat = 0;
                WindUsed = false;
            });
        }

        /// The pause menu's "Unstuck": back to the surface, dropping half the pack like a blackout.
        public void Rescue()
        {
            int lose = S.pack.Count / 2;
            for (int i = 0; i < lose; i++) S.pack.RemoveAt(UnityEngine.Random.Range(0, S.pack.Count));
            Recall();
            Ui.Toast($"Pike's crew winched you up. {lose} finds fell back down the hole.", "hurt");
        }

        /// Saves and goes back to the title.
        public void Quit()
        {
            Save();
            Playing = false;
            Talk.Stop();
            Ui.Close();
            Ui.Fade(() =>
            {
                P.Place(new Vector3(-6, Town.Deck, 30), 160);
                P.pitch = -6;
                Ui.Title();
            });
        }

        public bool Fresh;

        /// Big hollow rooms for set pieces: the whale, the wreck, the geode, the gears, and the Heartpearl's chamber.
        public static float4[] Caverns(uint seed)
        {
            var r = new Unity.Mathematics.Random(seed * 31 + 5);
            var l = new List<float4>();
            float2 Spot(float m) => new float2(r.NextFloat(-Vox.Half + m, Vox.Half - m), r.NextFloat(-Vox.Half + m, Vox.Half - m));
            void Add(float depth, float radius, float margin) { var s = Spot(margin); l.Add(new float4(s.x, -depth, s.y, radius)); }
            Add(28, 3.2f, 6);     // a sea cave in the sand
            Add(150, 5, 8);       // smugglers' den
            Add(225, 7, 9);       // the whale ribs
            Add(320, 6, 8);       // lava hall
            Add(430, 9, 10);      // glowmoss hall
            Add(540, 9.5f, 10);   // the wreck
            Add(660, 7.5f, 9);    // the geode
            Add(790, 8, 9);       // gear hall
            l.Add(new float4(0, -985, 0, -14.5f)); // the Heartpearl's dome
            return l.ToArray();
        }

        // ---------------------------------------------------------------- the clock
        void Update()
        {
            Saves.Tick();
            Ui.Shortcuts();
            float dt = Time.deltaTime;
            float pulse = Mathf.Pow(Mathf.Max(0, Mathf.Sin(Time.time * 1.3f)), 8) * Mathf.InverseLerp(820, 900, Look.Depth);
            Look.Frame(Cam, Sun, pulse);
            if (Glow) Glow.intensity = Mathf.Lerp(0, .9f, Mathf.InverseLerp(2, 8, -Cam.transform.position.y)) * P.LampDim;
            G.PlayerPos = P.transform.position;
            if (!Playing) { TitleCam(dt); return; }
            if (Ui.Paused) { Interact.Reset(); return; }

            S.clock += dt;
            CoolT -= dt; ClamT -= dt; SonarT -= dt;
            float depth = P.Depth;
            if (depth > S.maxDepth) { S.maxDepth = depth; Story.Deeper(depth); }
            Tick(dt);
            Story.Tick(dt);
            Moods(depth);
            Ambience(dt, depth);

            if (!Busy) Interact.Check(); else Interact.Reset();   // no stale "press E" while riding or in a scene
            touchT -= dt;
            if (touchT <= 0 && F != null)
            {
                touchT = .15f;
                // the Magnet Glove reaches out for finds left hanging in tunnel and cave walls (only ones you can see)
                float reach = Mathf.Max(1.1f, Stats.Magnet);
                foreach (var n in F.Touch(P.transform.position + Vector3.up * .9f, reach, reach > 1.2f ? InSight : null).ToArray()) Collect(n);
            }

            saveT += dt;
            if (saveT > 25) { saveT = 0; Save(); }
        }

        // little sounds of the place: gulls and waves up top, drips below, hissing vents, bubbling lava
        float ambT = 3;
        void Ambience(float dt, float depth)
        {
            var p = P.transform.position;
            Sfx.Loop("lava_bubble_loop", NearLava(p) ? .45f : 0, p);
            if ((ambT -= dt) > 0) return;
            var r = UnityEngine.Random.insideUnitSphere;
            if (depth < 2)
            {
                ambT = UnityEngine.Random.Range(4f, 9f);
                bool sea = UnityEngine.Random.value < .45f;
                Sfx.Play(sea ? "wave_wash" : "gull", sea ? new Vector3(p.x + r.x * 20, 0, -30) : p + new Vector3(r.x * 18, 9 + r.y * 4, r.z * 18), sea ? .4f : .3f);
            }
            else if (depth > 6)
            {
                ambT = UnityEngine.Random.Range(5f, 12f);
                bool vents = Content.At(depth).id == "vents" && UnityEngine.Random.value < .5f;
                Sfx.Play(vents ? "gas_hiss" : "water_drip", p + r * 6, vents ? .3f : .25f, UnityEngine.Random.Range(.9f, 1.1f));
            }
            else ambT = 2;
        }

        void Moods(float depth)
        {
            var st = Content.At(depth);
            bool town = P.transform.position.z > 18 && depth < 1;
            if (Ui.ShopOpen) Music.Want = "shop";
            else if (Story.Finale) Music.Want = "finale";
            else if (depth < 3) Music.Want = S.clock > 3 * 3600 ? "town_evening" : "town_day";
            else Music.Want = st.music;
            Music.WantAmb = depth < 3 ? (town ? "amb_town" : "amb_beach") : st.amb;
            // heat and hurt tint the screen edge
            float heat = P.heat / Mathf.Max(1, Stats.HeatMax), hurt = 1 - P.hp / Mathf.Max(1, Stats.Hp(depth));
            Vignette.color.Override(Color.Lerp(Color.black, heat > hurt ? new Color(.9f, .3f, .05f) : new Color(.7f, 0, 0), Mathf.Max(heat, hurt) > .6f ? 1 : 0));
            Vignette.intensity.Override(.22f + Mathf.Max(0, Mathf.Max(heat, hurt) - .6f) * .7f + flash.a * .5f);
            flash.a = Mathf.MoveTowards(flash.a, 0, Time.deltaTime * 1.5f);
            Sfx.Loop("heat_warning", heat > .85f ? .35f : 0);
            Sfx.Loop("heartbeat_low", hurt > .7f ? .6f : 0);
        }

        Color flash;
        public void Flash(Color c) { flash = c; Ui.Flash(c); }

        // ---------------------------------------------------------------- saving
        public void Save()
        {
            if (!Playing || Saves.Off) return;
            S.pos = P.transform.position;
            S.yaw = P.yaw;
            S.hp = P.hp; S.heat = P.heat;
            Perf.Note("a save");
            bool all = Saves.WriteAll;
            Saves.WriteAll = false;
            Perf.Took("saving", () => { Saves.Write(S, G.Save(all)); return true; });
        }
        void OnApplicationPause(bool p) { if (p) SaveNow(); }
        void OnApplicationQuit() => SaveNow();
        /// The web page calls these two itself: when the tab is hidden or closed, and when the browser lets go of the mouse.
        public void SaveNow() { Save(); Saves.Settle(); }
        public void MouseLost() { if (Playing && !Ui.Open) In.MouseLost(); }

        // ---------------------------------------------------------------- the ground's rules
        public bool NearLava(Vector3 p) => Vfx.NearLava(p);

        /// Wakes you at the surface. You drop half of what you carried.
        public void Blackout(string why)
        {
            if (Riding) return;
            S.blackouts++;
            Sfx.Play("blackout", null, .8f);
            int lose = S.pack.Count / 2;
            for (int i = 0; i < lose; i++) S.pack.RemoveAt(UnityEngine.Random.Range(0, S.pack.Count));
            Ui.Fade(() =>
            {
                P.Place(new Vector3(0, .6f, 22), 180);
                P.hp = Stats.Hp(0);
                P.heat = 0;
                P.fuel = Stats.Fuel;
                WindUsed = false;
                Ui.Toast(lose > 0 ? $"You blacked out and dropped {lose} things." : "You blacked out.", "hurt");
                Talk.Bark("dex.blackout", true);
            });
        }
    }
}
