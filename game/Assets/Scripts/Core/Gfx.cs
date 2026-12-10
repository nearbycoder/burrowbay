using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace BB
{
    /// Graphics and display options: five presets from Low to Ultimate, every option on its own, the window and the
    /// frame rate. Everything is stored in PlayerPrefs and applied live. The shared URP asset is changed in place, so
    /// in the editor its original values are put back when play stops.
    public static class Gfx
    {
        public static readonly string[] PresetNames = { "Low", "Medium", "High", "Ultra", "Ultimate", "Custom" };
        public const int Custom = 5;

        // ------------------------------------------------------------ the options
        public enum O { Shadows, AA, AO, Bloom, View, Effects, Lights, Motion, MenuBlur }
        public static readonly Dictionary<O, string[]> Levels = new Dictionary<O, string[]>
        {
            { O.Shadows, new[] { "Off", "Low", "Medium", "High", "Ultra" } },
            { O.AA, new[] { "Off", "FXAA", "SMAA", "MSAA 4× + SMAA", "MSAA 8× + SMAA", "TAA" } },
            { O.AO, new[] { "Off", "Low", "High", "Ultra" } },
            { O.Bloom, new[] { "Off", "On", "High quality" } },
            { O.View, new[] { "Near", "Medium", "Far", "Max" } },
            { O.Effects, new[] { "Low", "Medium", "High", "Ultra" } },
            { O.Lights, new[] { "Simple", "Rich", "Ultimate" } },
            { O.Motion, new[] { "Off", "Low", "High" } },
            { O.MenuBlur, new[] { "Off", "On" } },
        };
        //                                                       Low Med High Ultra Ultimate
        static readonly Dictionary<O, int[]> Table = new Dictionary<O, int[]>
        {
            { O.Shadows,  new[] { 0, 2, 3, 4, 4 } },
            { O.AA,       new[] { 1, 2, 2, 3, 4 } },
            { O.AO,       new[] { 0, 0, 1, 2, 3 } },
            { O.Bloom,    new[] { 0, 1, 1, 2, 2 } },
            { O.View,     new[] { 0, 1, 2, 2, 3 } },
            { O.Effects,  new[] { 0, 1, 2, 2, 3 } },
            { O.Lights,   new[] { 0, 0, 1, 1, 2 } },
            { O.Motion,   new[] { 0, 0, 0, 0, 0 } },
            { O.MenuBlur, new[] { 0, 0, 1, 1, 1 } },
        };
        static readonly float[] PresetScale = { .75f, .9f, 1, 1, 1 };

        static string K(O o) => "g_" + o.ToString().ToLowerInvariant();
        public static int DefaultPreset => Lite.On ? 0 : Application.platform == RuntimePlatform.WebGLPlayer ? 1 : 2;
        public static int Preset
        {
            get => PlayerPrefs.GetInt("g_preset", DefaultPreset);
            private set => PlayerPrefs.SetInt("g_preset", value);
        }
        public static int Get(O o)
        {
            int p = Preset;
            return PlayerPrefs.GetInt(K(o), Table[o][p == Custom ? DefaultPreset : p]);
        }
        public static void Set(O o, int v)
        {
            v = Mathf.Clamp(v, 0, Levels[o].Length - 1);
            if (v == Get(o)) return;
            PlayerPrefs.SetInt(K(o), v);
            Preset = Matching();
            Apply();
        }
        public static void SetPreset(int p)
        {
            p = Mathf.Clamp(p, 0, PresetNames.Length - 2);
            foreach (var o in Table.Keys) PlayerPrefs.SetInt(K(o), Table[o][p]);
            PlayerPrefs.DeleteKey("g_scale");
            Preset = p;
            Apply();
        }
        /// The preset whose every option matches, or Custom.
        static int Matching()
        {
            for (int p = 0; p < 5; p++)
                if (Table.All(kv => Get(kv.Key) == kv.Value[p]) && Mathf.Approximately(Scale, PresetScale[p])) return p;
            return Custom;
        }

        /// Share of the screen's pixels drawn in each direction (0.5–2). Ultimate supersamples on screens up to 1440p.
        public static float Scale
        {
            get
            {
                if (PlayerPrefs.HasKey("g_scale")) return PlayerPrefs.GetFloat("g_scale");
                int p = Preset == Custom ? DefaultPreset : Preset;
                if (p == 4) return Screen.height <= 1100 ? 1.5f : Screen.height <= 1500 ? 1.25f : 1;
                return PresetScale[p];
            }
            set { PlayerPrefs.SetFloat("g_scale", Mathf.Clamp(Mathf.Round(value * 20) / 20, .5f, 2)); Preset = Matching(); Apply(); }
        }
        public static bool Dynamic
        {
            get => PlayerPrefs.GetInt("g_dynamic", 1) == 1;
            set { PlayerPrefs.SetInt("g_dynamic", value ? 1 : 0); AutoQuality.Forget(); Apply(); }
        }
        /// -0.5 … +0.5 on top of the grade's exposure, for dark rooms and bright screens.
        public static float Brightness
        {
            get => PlayerPrefs.GetFloat("g_bright", 0);
            set { PlayerPrefs.SetFloat("g_bright", Mathf.Clamp(Mathf.Round(value * 20) / 20, -.5f, .5f)); Apply(); }
        }
        public static bool ShowFps
        {
            get => PlayerPrefs.GetInt("g_fps", 0) == 1;
            set => PlayerPrefs.SetInt("g_fps", value ? 1 : 0);
        }

        // ------------------------------------------------------------ display (desktop only)
        public static bool HasDisplay => !Lite.On && Application.platform != RuntimePlatform.WebGLPlayer;
        public static readonly string[] ModeNames = { "Fullscreen", "Borderless window", "Windowed" };
        public static int Mode
        {
            get => PlayerPrefs.GetInt("d_mode", Screen.fullScreenMode == FullScreenMode.Windowed ? 2 : Screen.fullScreenMode == FullScreenMode.ExclusiveFullScreen ? 0 : 1);
            set { PlayerPrefs.SetInt("d_mode", Mathf.Clamp(value, 0, 2)); ApplyWindow(); }
        }
        static FullScreenMode UnityMode(int m) => m switch
        {
            0 => Application.platform == RuntimePlatform.WindowsPlayer ? FullScreenMode.ExclusiveFullScreen : FullScreenMode.FullScreenWindow,
            1 => FullScreenMode.FullScreenWindow,
            _ => FullScreenMode.Windowed,
        };
        /// Every distinct size the monitor offers, biggest first.
        public static List<Vector2Int> Resolutions
        {
            get
            {
                var l = Screen.resolutions.Select(r => new Vector2Int(r.width, r.height)).Where(r => r.x >= 960 && r.y >= 540).Distinct().OrderByDescending(r => r.x * r.y).ToList();
                if (l.Count == 0) l.Add(new Vector2Int(Screen.width, Screen.height));
                return l;
            }
        }
        public static Vector2Int Resolution
        {
            get
            {
                if (PlayerPrefs.HasKey("d_w")) return new Vector2Int(PlayerPrefs.GetInt("d_w"), PlayerPrefs.GetInt("d_h"));
                var c = Screen.fullScreenMode == FullScreenMode.Windowed ? new Vector2Int(Screen.width, Screen.height) : new Vector2Int(Screen.currentResolution.width, Screen.currentResolution.height);
                return c;
            }
            set { PlayerPrefs.SetInt("d_w", value.x); PlayerPrefs.SetInt("d_h", value.y); ApplyWindow(); }
        }
        public static bool VSync
        {
            get => PlayerPrefs.GetInt("d_vsync", 1) == 1;
            set { PlayerPrefs.SetInt("d_vsync", value ? 1 : 0); ApplyFrame(); }
        }
        public static readonly int[] Caps = { 30, 60, 90, 120, 144, 165, 240, 0 };
        public static int Cap
        {
            get => PlayerPrefs.GetInt("d_cap", Lite.On ? 60 : 0);
            set { PlayerPrefs.SetInt("d_cap", value); ApplyFrame(); }
        }
        public static string CapName(int c) => c <= 0 ? "Unlimited" : c + " fps";

        // ------------------------------------------------------------ applying
        static UniversalRenderPipelineAsset Rp => GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
        static readonly BindingFlags Any = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
        static ScriptableRendererFeature ssao;
        static object ssaoSettings;
        static string saved;

        public static void Boot()
        {
            Snapshot();
            // test switch: -bb-preset 0..4 picks Low..Ultimate (for timing each preset in a build)
            int at = Array.FindIndex(Cli.Args, a => string.Equals(a, "-bb-preset", StringComparison.OrdinalIgnoreCase));
            if (at >= 0 && at + 1 < Cli.Args.Length && int.TryParse(Cli.Args[at + 1], out int pick)) SetPreset(Mathf.Clamp(pick, 0, 4));
            ApplyWindow();
            ApplyFrame();
            Apply();
        }

        /// The ground's view radius (chunks above and below the camera).
        public static (int up, int down) View => Get(O.View) switch
        {
            0 => (4, 6),
            1 => (4, 8),
            2 => (5, 9),
            _ => (6, 12),
        };
        /// How many bits fly off when you dig, as a share of the designed amount.
        public static float EffectsMul => Get(O.Effects) switch { 0 => .45f, 1 => .75f, 2 => 1, _ => 1.4f };

        public static void Apply()
        {
            var rp = Rp;
            int sh = Get(O.Shadows), aa = Get(O.AA), ao = Get(O.AO), bloom = Get(O.Bloom), lights = Get(O.Lights), motion = Get(O.Motion);
            if (rp)
            {
                rp.shadowDistance = sh switch { 0 => 0, 1 => 30, 2 => 50, 3 => 80, _ => 120 };
                rp.shadowCascadeCount = sh switch { <= 1 => 1, 2 => 2, _ => 4 };
                rp.mainLightShadowmapResolution = sh switch { <= 1 => 1024, 2 => 2048, _ => 4096 };
                rp.additionalLightsShadowmapResolution = lights >= 2 ? 4096 : 2048;
                rp.msaaSampleCount = aa == 3 ? 4 : aa == 4 ? 8 : 1;
                rp.colorGradingLutSize = bloom >= 2 ? 64 : 32;
                typeof(UniversalRenderPipelineAsset).GetField("m_SoftShadowQuality", Any)?.SetValue(rp, Enum.ToObject(typeof(SoftShadowQuality), sh >= 4 ? 3 : sh >= 2 ? 2 : 1));
            }
            Ssao(ao);
            AutoQuality.Apply();

            var g = Game.I;
            if (g && g.Cam)
            {
                var data = g.Cam.GetUniversalAdditionalCameraData();
                data.antialiasing = aa switch { 0 => AntialiasingMode.None, 1 => AntialiasingMode.FastApproximateAntialiasing, 5 => AntialiasingMode.TemporalAntiAliasing, _ => AntialiasingMode.SubpixelMorphologicalAntiAliasing };
                data.antialiasingQuality = aa >= 3 ? AntialiasingQuality.High : AntialiasingQuality.Medium;
                data.renderShadows = sh > 0;
                if (g.Sun) g.Sun.shadows = sh == 0 ? LightShadows.None : sh == 1 ? LightShadows.Hard : LightShadows.Soft;
                if (g.P && g.P.lantern) g.P.lantern.shadows = lights == 0 ? LightShadows.None : LightShadows.Soft;
                if (g.Bloom) { g.Bloom.active = bloom > 0; g.Bloom.highQualityFiltering.Override(bloom >= 2); g.Bloom.scatter.Override(bloom >= 2 ? .68f : .6f); }
                if (g.Blur) g.Blur.active = Get(O.MenuBlur) > 0;
                if (g.Motion) { g.Motion.active = motion > 0; g.Motion.intensity.Override(motion == 1 ? .15f : .35f); }
                if (g.Grade) g.Grade.postExposure.Override(.12f + Brightness);
                var (up, down) = View;
                if (g.G) { g.G.Up = up; g.G.Down = down; }
                Deep.Shadows(lights >= 2);
            }
        }

        static void Ssao(int level)
        {
            if (ssao == null && Rp)
            {
                var list = typeof(UniversalRenderPipelineAsset).GetField("m_RendererDataList", Any)?.GetValue(Rp) as ScriptableRendererData[];
                ssao = list?.FirstOrDefault()?.rendererFeatures.FirstOrDefault(f => f && f.GetType().Name == "ScreenSpaceAmbientOcclusion");
                ssaoSettings = ssao?.GetType().GetField("m_Settings", Any)?.GetValue(ssao);
            }
            if (ssao == null) return;
            ssao.SetActive(level > 0);
            if (ssaoSettings == null || level == 0) return;
            var t = ssaoSettings.GetType();
            void F(string name, object v) { var f = t.GetField(name, Any); if (f != null) f.SetValue(ssaoSettings, f.FieldType.IsEnum ? Enum.ToObject(f.FieldType, v) : v); }
            F("Downsample", level == 1);
            F("Samples", level switch { 1 => 2, 2 => 1, _ => 0 });       // Low, Medium, High
            F("BlurQuality", level switch { 1 => 2, 2 => 1, _ => 0 });   // Low, Medium, High
            F("Intensity", level >= 3 ? 1.55f : 1.35f);
            F("Radius", level >= 3 ? .42f : .35f);
        }

        public static void ApplyWindow()
        {
            if (!HasDisplay || Application.isEditor) return;
            var r = Resolution;
            Screen.SetResolution(r.x, r.y, UnityMode(Mode));
        }

        public static void ApplyFrame()
        {
            if (Lite.On || Application.platform == RuntimePlatform.WebGLPlayer)
            {
                QualitySettings.vSyncCount = 0;
                Application.targetFrameRate = Cap <= 0 ? 120 : Cap;
                return;
            }
            QualitySettings.vSyncCount = VSync ? 1 : 0;
            Application.targetFrameRate = VSync || Cap <= 0 ? -1 : Cap;
        }

        // ------------------------------------------------------------ editor hygiene
        static void Snapshot()
        {
            if (!Application.isEditor || saved != null || !Rp) return;
            var rp = Rp;
            saved = string.Join("|", rp.renderScale, rp.shadowDistance, rp.shadowCascadeCount, rp.mainLightShadowmapResolution, rp.additionalLightsShadowmapResolution, rp.msaaSampleCount, rp.colorGradingLutSize,
                typeof(UniversalRenderPipelineAsset).GetField("m_SoftShadowQuality", Any)?.GetValue(rp));
            Application.quitting += Restore;
        }
        static void Restore()
        {
            if (saved == null || !Rp) return;
            var v = saved.Split('|');
            var rp = Rp;
            rp.renderScale = float.Parse(v[0]); rp.shadowDistance = float.Parse(v[1]); rp.shadowCascadeCount = int.Parse(v[2]);
            rp.mainLightShadowmapResolution = int.Parse(v[3]); rp.additionalLightsShadowmapResolution = int.Parse(v[4]);
            rp.msaaSampleCount = int.Parse(v[5]); rp.colorGradingLutSize = int.Parse(v[6]);
            typeof(UniversalRenderPipelineAsset).GetField("m_SoftShadowQuality", Any)?.SetValue(rp, Enum.Parse(typeof(SoftShadowQuality), v[7]));
            if (ssao != null && ssaoSettings != null)
            {
                var t = ssaoSettings.GetType();
                void F(string name, object val) { var f = t.GetField(name, Any); if (f != null) f.SetValue(ssaoSettings, f.FieldType.IsEnum ? Enum.ToObject(f.FieldType, val) : val); }
                F("Downsample", false); F("Samples", 0); F("BlurQuality", 0); F("Intensity", 1.35f); F("Radius", .35f);
                ssao.SetActive(true);
            }
            saved = null;
        }
    }
}
