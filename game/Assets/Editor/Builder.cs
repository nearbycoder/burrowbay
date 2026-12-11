using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace BB.EditorTools
{
    /// Builds the game for every platform. From the command line:
    /// Unity -batchmode -quit -projectPath game -executeMethod BB.EditorTools.Builder.Mac   (or Windows, Linux, Web)
    public static class Builder
    {
        const string Scene = "Assets/Scenes/Game.unity";

        /// Rebuilds the scene from code first, then the Mac app.
        public static void Cli()
        {
            SceneBuilder.BuildGame();
            Mac();
        }

        [MenuItem("Burrowbay/Build/Mac")]
        public static void Mac() => Player(BuildTarget.StandaloneOSX, "Burrowbay.app");
        /// A development build with the profiler, for timing a run (-profiler-enable -profiler-log-file x.raw).
        public static void MacProfiled() { dev = true; try { Player(BuildTarget.StandaloneOSX, "Profiled/Burrowbay.app"); } finally { dev = false; } }
        static bool dev;
        [MenuItem("Burrowbay/Build/Windows")]
        public static void Windows() => Player(BuildTarget.StandaloneWindows64, "Windows/Burrowbay.exe");
        [MenuItem("Burrowbay/Build/Linux")]
        public static void Linux() => Player(BuildTarget.StandaloneLinux64, "Linux/Burrowbay.x86_64");

        /// A development build of the web version: shader and GL errors reach the browser console.
        public static void WebDev() { dev = true; try { Web(); } finally { dev = false; } }

        [MenuItem("Burrowbay/Build/Web")]
        public static void Web()
        {
            PlayerSettings.WebGL.template = "PROJECT:Burrowbay";
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
            PlayerSettings.WebGL.decompressionFallback = true; // plain file hosts such as GitHub Pages send no headers for it
            PlayerSettings.WebGL.threadsSupport = false;
            PlayerSettings.WebGL.dataCaching = true;
            PlayerSettings.WebGL.initialMemorySize = 256;
            PlayerSettings.WebGL.powerPreference = WebGLPowerPreference.HighPerformance;
            // Voices are a third of the download, and Unity's browser audio ignores the quality setting. So the web
            // build leaves them out and ships each line as a small mp3 beside it, fetched when needed (Talk.Fetch).
            const string voice = "Assets/Resources/Voice", hold = "Assets/VoiceHeldForWeb";
            string ffmpeg = new[] { "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg" }.FirstOrDefault(File.Exists);
            // the encoded lines are kept in game/WebVoice (committed), so a machine without ffmpeg can still build
            var missing = Directory.GetFiles(Path.Combine(Application.dataPath, "Resources/Voice"), "*.ogg")
                                   .Where(o => !File.Exists(Path.Combine(VoiceCache, Path.GetFileNameWithoutExtension(o) + ".mp3"))).ToList();
            if (ffmpeg == null && missing.Count > 0)
            {
                Debug.LogWarning($"no ffmpeg and {missing.Count} voices not encoded: the web build keeps its voices inside");
                Player(BuildTarget.WebGL, "Web");
                return;
            }
            string err = AssetDatabase.MoveAsset(voice, hold);
            if (!string.IsNullOrEmpty(err)) throw new Exception("couldn't set the voices aside: " + err);
            try { Player(BuildTarget.WebGL, "Web"); }
            finally { AssetDatabase.MoveAsset(hold, voice); }
            WebVoices(ffmpeg, Path.Combine(Out, "Web/StreamingAssets/voice"));
        }

        static string VoiceCache => Path.GetFullPath(Path.Combine(Application.dataPath, "../WebVoice"));

        /// Encodes any new or changed line (when ffmpeg is here) and copies them all beside the web build.
        static void WebVoices(string ffmpeg, string dest)
        {
            Directory.CreateDirectory(VoiceCache);
            Directory.CreateDirectory(dest);
            int made = 0;
            foreach (var src in Directory.GetFiles(Path.Combine(Application.dataPath, "Resources/Voice"), "*.ogg"))
            {
                string mp3 = Path.Combine(VoiceCache, Path.GetFileNameWithoutExtension(src) + ".mp3");
                if (ffmpeg != null && (!File.Exists(mp3) || File.GetLastWriteTimeUtc(mp3) < File.GetLastWriteTimeUtc(src)))
                {
                    var p = System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(ffmpeg,
                        $"-y -loglevel error -i \"{src}\" -ac 1 -ar 22050 -b:a 40k \"{mp3}\"") { UseShellExecute = false, CreateNoWindow = true });
                    p.WaitForExit();
                    made++;
                }
                File.Copy(mp3, Path.Combine(dest, Path.GetFileName(mp3)), true);
            }
            Debug.Log($"BB web voices: {made} encoded, copied to {dest}");
        }

        static string Out => Environment.GetEnvironmentVariable("BB_OUT") ?? Path.GetFullPath(Path.Combine(Application.dataPath, "../../Builds"));

        /// Makes the Xcode project. Set BB_SIM=1 for the simulator, and BB_TEAM to your Apple team to sign it.
        [MenuItem("Burrowbay/Build/iPhone and iPad")]
        public static void Ios()
        {
            bool sim = Environment.GetEnvironmentVariable("BB_SIM") == "1";
            var ios = NamedBuildTarget.iOS;
            PlayerSettings.SetApplicationIdentifier(ios, "com.lotnine.burrowbay");
            PlayerSettings.SetScriptingBackend(ios, ScriptingImplementation.IL2CPP);
            PlayerSettings.iOS.sdkVersion = sim ? iOSSdkVersion.SimulatorSDK : iOSSdkVersion.DeviceSDK;
            PlayerSettings.iOS.simulatorSdkArchitecture = AppleMobileArchitectureSimulator.ARM64;
            PlayerSettings.iOS.targetDevice = iOSTargetDevice.iPhoneAndiPad;
            PlayerSettings.iOS.appleDeveloperTeamID = Environment.GetEnvironmentVariable("BB_TEAM") ?? "";
            PlayerSettings.iOS.appleEnableAutomaticSigning = true;
            PlayerSettings.iOS.buildNumber = Environment.GetEnvironmentVariable("BB_BUILD") ?? "1";
            // Apple's icons are square and solid. They round the corners themselves.
            var square = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIconSquare.png");
            foreach (var kind in PlayerSettings.GetSupportedIconKinds(ios))
            {
                var icons = PlayerSettings.GetPlatformIcons(ios, kind);
                foreach (var icon in icons) icon.SetTextures(square);
                PlayerSettings.SetPlatformIcons(ios, kind, icons);
            }
            // Lets the game fill both screens of a folding iPhone, and any window on an iPad.
            PlayerSettings.iOS.requiresFullScreen = false;
            // A thumb near the edge shouldn't leave the game.
            PlayerSettings.iOS.deferSystemGesturesMode = UnityEngine.iOS.SystemGestureDeferMode.All;
            PlayerSettings.iOS.hideHomeButton = true;
            Sideways();
            // Unity would drop to 30 frames a second when the phone gets warm. The game draws a smaller picture instead.
            var ps = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            ps.FindProperty("adjustIOSFPSUsingThermalState").boolValue = false;
            ps.ApplyModifiedPropertiesWithoutUndo();
            Player(BuildTarget.iOS, sim ? "iOS-Simulator" : "iOS");
        }

        /// Makes an APK for Android phones, tablets and handhelds. BB_BUILD sets the version code. To sign it with your
        /// own key, set BB_KEYSTORE, BB_KEY_ALIAS and BB_KEYSTORE_PASS; otherwise Unity uses this computer's debug key.
        [MenuItem("Burrowbay/Build/Android")]
        public static void Android()
        {
            var android = NamedBuildTarget.Android;
            PlayerSettings.SetApplicationIdentifier(android, "com.lotnine.burrowbay");
            PlayerSettings.SetScriptingBackend(android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.bundleVersionCode = int.Parse(Environment.GetEnvironmentVariable("BB_BUILD") ?? "1");
            PlayerSettings.Android.splitApplicationBinary = false;
            EditorUserBuildSettings.buildAppBundle = false; // one file people can install themselves
            string keystore = Environment.GetEnvironmentVariable("BB_KEYSTORE");
            PlayerSettings.Android.useCustomKeystore = !string.IsNullOrEmpty(keystore);
            if (PlayerSettings.Android.useCustomKeystore)
            {
                PlayerSettings.Android.keystoreName = keystore;
                PlayerSettings.Android.keyaliasName = Environment.GetEnvironmentVariable("BB_KEY_ALIAS");
                PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasPass =
                    Environment.GetEnvironmentVariable("BB_KEYSTORE_PASS");
            }
            // Launchers cut the icon to their own shape, so the emblem sits on a layer of its own over a plain background.
            var back = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIconAndroidBack.png");
            var front = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIconAndroidFront.png");
            var square = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIconSquare.png");
            foreach (var kind in PlayerSettings.GetSupportedIconKinds(android))
            {
                var icons = PlayerSettings.GetPlatformIcons(android, kind);
                foreach (var icon in icons)
                    if (icon.maxLayerCount == 2)
                        icon.SetTextures(back, front); // adaptive: background, then the emblem
                    else
                        icon.SetTextures(square);
                PlayerSettings.SetPlatformIcons(android, kind, icons);
            }
            Sideways();
            // With predictive back on, Android 16 keeps the Back gesture to itself. Off, it arrives as Escape and opens
            // or closes the pause menu like everywhere else.
            var ps = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            ps.FindProperty("androidPredictiveBackSupport").boolValue = false;
            ps.ApplyModifiedPropertiesWithoutUndo();
            Player(BuildTarget.Android, "Android/Burrowbay.apk");
        }

        static void Sideways()
        {
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown =
                false; // Lite turns these on for tablets and folding phones
            PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;
        }

#if UNITY_IOS
        [UnityEditor.Callbacks.PostProcessBuild]
        public static void IosInfo(BuildTarget target, string path)
        {
            if (target != BuildTarget.iOS) return;
            string file = Path.Combine(path, "Info.plist");
            var info = new UnityEditor.iOS.Xcode.PlistDocument();
            info.ReadFromFile(file);
            var r = info.root;
            r.SetBoolean("ITSAppUsesNonExemptEncryption", false);
            r.SetBoolean("GCSupportsControllerUserInteraction", true);
            r.CreateArray("GCSupportedGameControllers").AddDict().SetString("ProfileName", "ExtendedGamepad");
            r.SetString("LSApplicationCategoryType", "public.app-category.games");
            // A regular iPhone is always held sideways. An iPad window can be any shape.
            var phone = r.CreateArray("UISupportedInterfaceOrientations");
            var pad = r.CreateArray("UISupportedInterfaceOrientations~ipad");
            foreach (string o in new[] { "LandscapeLeft", "LandscapeRight", "Portrait", "PortraitUpsideDown" })
            {
                if (o[0] == 'L') phone.AddString("UIInterfaceOrientation" + o);
                pad.AddString("UIInterfaceOrientation" + o);
            }
            info.WriteToFile(file);
        }
#endif

        static void Player(BuildTarget target, string name)
        {
            ProjectSetup.Identity();
            AlwaysInclude("BB/Beam", "BB/Particle", "Hidden/BB/Over", "BB/Prop", "BB/Glass", "BB/Terrain", "BB/Water", "Skybox/Procedural",
                          "Hidden/Universal Render Pipeline/BokehDepthOfField",
                          "Hidden/Universal Render Pipeline/GaussianDepthOfField");
            var group = BuildPipeline.GetBuildTargetGroup(target);
            if (group == BuildTargetGroup.Standalone)
                PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
            // Joining the scenery into big meshes saves little on a modern card and makes the download far larger.
            typeof(PlayerSettings)
                .GetMethod("SetBatchingForPlatform", BindingFlags.Static | BindingFlags.NonPublic)
                ?.Invoke(null, new object[] { target, 0, 0 });
            AssetDatabase.SaveAssets();

            string path = Path.Combine(Out, name);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { Scene }, locationPathName = path,
                                                                       target = target, targetGroup = group,
                                                                       options = (dev ? BuildOptions.Development : BuildOptions.None)
                                                                                 // a cached build skips the shader hooks (KeepOwnVariants) and can carry stale stripping
                                                                                 | BuildOptions.CleanBuildCache });
            Debug.Log(
                $"BB BUILD {target} {r.summary.result} {r.summary.totalSize / 1000000}MB errors {r.summary.totalErrors} time {r.summary.totalTime}");
            // thrown rather than Exit, so callers' finally blocks still run (batch mode then exits non-zero)
            if (r.summary.result != BuildResult.Succeeded && Application.isBatchMode) throw new Exception("build failed: " + target);
        }

        /// These are only ever found by name while the game runs, so Unity can't tell they are needed.
        static void AlwaysInclude(params string[] names)
        {
            var so = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]);
            var list = so.FindProperty("m_AlwaysIncludedShaders");
            foreach (var sh in names.Select(Shader.Find).Where(s => s))
            {
                if (Enumerable.Range(0, list.arraySize).Any(i => list.GetArrayElementAtIndex(i).objectReferenceValue == sh))
                    continue;
                list.InsertArrayElementAtIndex(list.arraySize);
                list.GetArrayElementAtIndex(list.arraySize - 1).objectReferenceValue = sh;
            }
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
