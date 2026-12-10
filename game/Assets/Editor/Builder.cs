using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace LT.EditorTools
{
    /// Builds the game for every platform. From the command line:
    /// Unity -batchmode -quit -projectPath game -executeMethod LT.EditorTools.Builder.Mac   (or Windows, Linux, Web)
    public static class Builder
    {
        const string Scene = "Assets/Scenes/Game.unity";

        /// Rebuilds the scene from code first, then the Mac app.
        public static void Cli()
        {
            SceneBuilder.BuildGame();
            Mac();
        }

        [MenuItem("Legal Tenderizer/Build/Mac")]
        public static void Mac() => Player(BuildTarget.StandaloneOSX, "LegalTenderizer.app");
        [MenuItem("Legal Tenderizer/Build/Windows")]
        public static void Windows() => Player(BuildTarget.StandaloneWindows64, "Windows/Legal Tenderizer.exe");
        [MenuItem("Legal Tenderizer/Build/Linux")]
        public static void Linux() => Player(BuildTarget.StandaloneLinux64, "Linux/LegalTenderizer.x86_64");

        [MenuItem("Legal Tenderizer/Build/Web")]
        public static void Web()
        {
            PlayerSettings.WebGL.template = "PROJECT:LegalTenderizer";
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
            PlayerSettings.WebGL.decompressionFallback = true; // plain file hosts such as GitHub Pages send no headers for it
            PlayerSettings.WebGL.threadsSupport = false;
            PlayerSettings.WebGL.dataCaching = true;
            PlayerSettings.WebGL.initialMemorySize = 256;
            PlayerSettings.WebGL.powerPreference = WebGLPowerPreference.HighPerformance;
            Player(BuildTarget.WebGL, "Web");
        }

        /// Makes the Xcode project. Set LT_SIM=1 for the simulator, and LT_TEAM to your Apple team to sign it.
        [MenuItem("Legal Tenderizer/Build/iPhone and iPad")]
        public static void Ios()
        {
            bool sim = Environment.GetEnvironmentVariable("LT_SIM") == "1";
            var ios = NamedBuildTarget.iOS;
            PlayerSettings.SetApplicationIdentifier(ios, "com.nearbycoder.legaltenderizer");
            PlayerSettings.SetScriptingBackend(ios, ScriptingImplementation.IL2CPP);
            PlayerSettings.iOS.sdkVersion = sim ? iOSSdkVersion.SimulatorSDK : iOSSdkVersion.DeviceSDK;
            PlayerSettings.iOS.simulatorSdkArchitecture = AppleMobileArchitectureSimulator.ARM64;
            PlayerSettings.iOS.targetDevice = iOSTargetDevice.iPhoneAndiPad;
            PlayerSettings.iOS.appleDeveloperTeamID = Environment.GetEnvironmentVariable("LT_TEAM") ?? "";
            PlayerSettings.iOS.appleEnableAutomaticSigning = true;
            PlayerSettings.iOS.buildNumber = Environment.GetEnvironmentVariable("LT_BUILD") ?? "1";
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

        /// Makes an APK for Android phones, tablets and handhelds. LT_BUILD sets the version code. To sign it with your
        /// own key, set LT_KEYSTORE, LT_KEY_ALIAS and LT_KEYSTORE_PASS; otherwise Unity uses this computer's debug key.
        [MenuItem("Legal Tenderizer/Build/Android")]
        public static void Android()
        {
            var android = NamedBuildTarget.Android;
            PlayerSettings.SetApplicationIdentifier(android, "com.nearbycoder.legaltenderizer");
            PlayerSettings.SetScriptingBackend(android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.bundleVersionCode = int.Parse(Environment.GetEnvironmentVariable("LT_BUILD") ?? "1");
            PlayerSettings.Android.splitApplicationBinary = false;
            EditorUserBuildSettings.buildAppBundle = false; // one file people can install themselves
            string keystore = Environment.GetEnvironmentVariable("LT_KEYSTORE");
            PlayerSettings.Android.useCustomKeystore = !string.IsNullOrEmpty(keystore);
            if (PlayerSettings.Android.useCustomKeystore)
            {
                PlayerSettings.Android.keystoreName = keystore;
                PlayerSettings.Android.keyaliasName = Environment.GetEnvironmentVariable("LT_KEY_ALIAS");
                PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasPass =
                    Environment.GetEnvironmentVariable("LT_KEYSTORE_PASS");
            }
            // Launchers cut the icon to their own shape, so Gus sits on a layer of his own over a plain background.
            var back = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIconAndroidBack.png");
            var front = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIconAndroidFront.png");
            var square = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIconSquare.png");
            foreach (var kind in PlayerSettings.GetSupportedIconKinds(android))
            {
                var icons = PlayerSettings.GetPlatformIcons(android, kind);
                foreach (var icon in icons)
                    if (icon.maxLayerCount == 2)
                        icon.SetTextures(back, front); // adaptive: background, then Gus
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
            Player(BuildTarget.Android, "Android/LegalTenderizer.apk");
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
            AlwaysInclude("LT/Beam", "LT/Particle", "Hidden/LT/Over", "LT/Prop", "LT/Bundle", "LT/Glass",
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

            string path = Path.Combine(Environment.GetEnvironmentVariable("LT_OUT") ??
                                           Path.GetFullPath(Path.Combine(Application.dataPath, "../../Builds")),
                                       name);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { Scene }, locationPathName = path,
                                                                       target = target, targetGroup = group });
            Debug.Log(
                $"LT BUILD {target} {r.summary.result} {r.summary.totalSize / 1000000}MB errors {r.summary.totalErrors} time {r.summary.totalTime}");
            if (r.summary.result != BuildResult.Succeeded && Application.isBatchMode) EditorApplication.Exit(3);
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
