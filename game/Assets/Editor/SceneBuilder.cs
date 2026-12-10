using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UIElements;

namespace BB.EditorTools
{
    /// Makes the one scene (a Game object and the UI) and the Library asset that maps model and clip names to assets.
    /// The world itself is laid out by code at runtime.
    public static partial class SceneBuilder
    {
        const string ScenePath = "Assets/Scenes/Game.unity";

        [MenuItem("Burrowbay/Build Scene and Library")]
        public static void BuildGame()
        {
            BuildLibrary();
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var game = new GameObject("Game");
            game.AddComponent<Game>();
            UiObject();
            Directory.CreateDirectory("Assets/Scenes");
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
            Debug.Log("BB scene built");
        }

        static void UiObject()
        {
            const string p = "Assets/Settings/Panel.asset";
            var ps = AssetDatabase.LoadAssetAtPath<PanelSettings>(p);
            if (!ps)
            {
                ps = ScriptableObject.CreateInstance<PanelSettings>();
                AssetDatabase.CreateAsset(ps, p);
            }
            ps.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>("Assets/Resources/UI/Theme.tss");
            ps.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            ps.referenceResolution = new Vector2Int(1920, 1080);
            ps.screenMatchMode = PanelScreenMatchMode.Expand;
            ps.textSettings = Fonts();
            ps.targetTexture = null;
            ps.clearColor = false;
            EditorUtility.SetDirty(ps);
            var g = new GameObject("UI");
            g.SetActive(false);
            var d = g.AddComponent<UIDocument>();
            d.panelSettings = ps;
            g.AddComponent<Ui>().doc = d;
            g.AddComponent<TouchPad>();
            g.SetActive(true);
        }

        /// UI Toolkit draws text from font assets, so each .ttf gets one beside it (Resources/Fonts/<name> SDF).
        static PanelTextSettings Fonts()
        {
            UnityEngine.TextCore.Text.FontAsset Make(string n)
            {
                string path = $"Assets/Resources/Fonts/{n} SDF.asset";
                var fa = AssetDatabase.LoadAssetAtPath<UnityEngine.TextCore.Text.FontAsset>(path);
                if (fa) return fa;
                var font = AssetDatabase.LoadAssetAtPath<Font>($"Assets/Resources/Fonts/{n}.ttf");
                fa = UnityEngine.TextCore.Text.FontAsset.CreateFontAsset(font, 90, 9, UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA, 1024, 1024);
                fa.name = n + " SDF";
                AssetDatabase.CreateAsset(fa, path);
                fa.atlasTextures[0].name = n + " Atlas";
                AssetDatabase.AddObjectToAsset(fa.atlasTextures[0], fa);
                fa.material.name = n + " Material";
                AssetDatabase.AddObjectToAsset(fa.material, fa);
                AssetDatabase.SaveAssets();
                return fa;
            }
            var body = Make("Nunito-Bold");
            var head = Make("LilitaOne");
            var heavy = Make("Nunito-Black");
            const string tp = "Assets/Settings/Text.asset";
            var ts = AssetDatabase.LoadAssetAtPath<PanelTextSettings>(tp);
            if (!ts)
            {
                ts = ScriptableObject.CreateInstance<PanelTextSettings>();
                AssetDatabase.CreateAsset(ts, tp);
            }
            ts.defaultFontAsset = body;
            ts.fallbackFontAssets = new System.Collections.Generic.List<UnityEngine.TextCore.Text.FontAsset> { head, heavy };
            ButtonPictures(ts);
            EditorUtility.SetDirty(ts);
            return ts;
        }

        [MenuItem("Burrowbay/Build Library")]
        public static void BuildLibrary()
        {
            const string path = "Assets/Resources/Library.asset";
            var lib = AssetDatabase.LoadAssetAtPath<Lib>(path);
            if (!lib)
            {
                lib = ScriptableObject.CreateInstance<Lib>();
                Directory.CreateDirectory("Assets/Resources");
                AssetDatabase.CreateAsset(lib, path);
            }
            lib.names.Clear(); lib.models.Clear();
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { "Assets/Art/Models" }))
            {
                var ap = AssetDatabase.GUIDToAssetPath(guid);
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(ap);
                if (!go) continue;
                var name = Path.GetFileNameWithoutExtension(ap);
                // characters are char_<id> in code
                if (ap.Contains("/Chars/") && !name.StartsWith("char_") && !name.StartsWith("player")) name = "char_" + name;
                if (lib.names.Contains(name)) continue;
                lib.names.Add(name);
                lib.models.Add(go);
            }
            lib.clipNames.Clear(); lib.clips.Clear();
            foreach (var guid in AssetDatabase.FindAssets("t:AudioClip", new[] { "Assets/Score" }))
            {
                var ap = AssetDatabase.GUIDToAssetPath(guid);
                lib.clipNames.Add(Path.GetFileNameWithoutExtension(ap));
                lib.clips.Add(AssetDatabase.LoadAssetAtPath<AudioClip>(ap));
            }
            lib.strataAlbedo = AssetDatabase.LoadAssetAtPath<Texture2DArray>("Assets/Art/Textures/StrataArray_albedo.png");
            lib.strataNormal = AssetDatabase.LoadAssetAtPath<Texture2DArray>("Assets/Art/Textures/StrataArray_normal.png");
            lib.strataMask = AssetDatabase.LoadAssetAtPath<Texture2DArray>("Assets/Art/Textures/StrataArray_mask.png");
            EditorUtility.SetDirty(lib);
            AssetDatabase.SaveAssets();
            Debug.Log($"BB library: {lib.names.Count} models, {lib.clips.Count} music clips, strata {(lib.strataAlbedo ? "yes" : "no")}");
        }
    }
}
