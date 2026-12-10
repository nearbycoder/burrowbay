using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace BB.EditorTools
{
    /// Turns the palette fragments Blender writes (Assets/Art/Palette/*.json) into BB/Prop materials, and remaps every
    /// imported FBX onto them by material name.
    public class Palette : AssetPostprocessor
    {
        [System.Serializable]
        public class Item
        {
            public string name, hex;
            public float metal, smooth, emit;
        }
        [System.Serializable]
        public class Set
        {
            public Item[] items;
        }
        const string Dir = "Assets/Art/Materials/";

        /// Every fragment merged; the first definition of a name wins.
        public static List<Item> Load()
        {
            var all = new Dictionary<string, Item>();
            if (!Directory.Exists("Assets/Art/Palette")) return new List<Item>();
            foreach (var f in Directory.GetFiles("Assets/Art/Palette", "*.json"))
            {
                Set s;
                try { s = JsonUtility.FromJson<Set>(File.ReadAllText(f)); }
                catch { continue; }
                if (s?.items == null) continue;
                foreach (var it in s.items)
                    if (!string.IsNullOrEmpty(it.name) && !all.ContainsKey(it.name)) all[it.name] = it;
            }
            return new List<Item>(all.Values);
        }

        public static void Cli()
        {
            Build();
            Debug.Log("BB palette " + Load().Count);
        }

        [MenuItem("Burrowbay/Rebuild Palette")]
        public static void Build()
        {
            Directory.CreateDirectory(Dir);
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (var it in Load()) Make(it);
            }
            finally { AssetDatabase.StopAssetEditing(); }
            AssetDatabase.SaveAssets();
            foreach (var g in AssetDatabase.FindAssets("t:Model", new[] { "Assets/Art/Models" }))
                AssetDatabase.ImportAsset(AssetDatabase.GUIDToAssetPath(g), ImportAssetOptions.ForceUpdate);
        }

        static void Make(Item it)
        {
            string path = Dir + Safe(it.name) + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            bool isNew = !m;
            bool glass = it.name == "Glass" || it.name.EndsWith("_Glass") || it.name.Contains("Glass_");
            var sh = Shader.Find(glass ? "BB/Glass" : "BB/Prop") ?? Shader.Find("BB/Prop");
            if (isNew) m = new Material(sh);
            m.shader = sh;
            m.enableInstancing = true;
            ColorUtility.TryParseHtmlString(it.hex, out var c);
            m.SetColor("_Color", c);
            m.SetFloat("_Metallic", it.metal);
            m.SetFloat("_Smooth", it.smooth);
            // emission's alpha marks parts that pulse with the island's heartbeat
            bool heart = it.name.Contains("Heart");
            m.SetColor("_Emission", it.emit > 0 ? new Color(c.linear.r * it.emit, c.linear.g * it.emit, c.linear.b * it.emit, heart ? 1 : 0) : Color.clear);
            m.SetFloat("_Local", 1);
            m.SetFloat("_Vary", .04f);
            m.SetFloat("_Tile", 1f);
            m.SetFloat("_Grunge", it.emit > 0 ? 0 : .16f);
            m.SetFloat("_Wear", it.metal > .5f ? .45f : .2f);
            m.SetColor("_WearColor", Color.Lerp(c, Color.white, it.metal > .5f ? .45f : .3f));
            string n = it.name.ToLowerInvariant();
            if (n.Contains("wood") || n.Contains("plank") || n.Contains("hull")) { m.SetFloat("_Grunge", .45f); m.SetFloat("_Tile", .9f); m.SetFloat("_Vary", .08f); }
            else if (n.Contains("rock") || n.Contains("stone") || n.Contains("basalt") || n.Contains("rubble") || n.Contains("sand")) { m.SetFloat("_Grunge", .55f); m.SetFloat("_Tile", .5f); m.SetFloat("_Local", 0); m.SetFloat("_Vary", .1f); }
            else if (n.Contains("cloth") || n.Contains("fabric") || n.Contains("canvas") || n.Contains("rope") || n.Contains("sail")) { m.SetFloat("_Grunge", .3f); m.SetFloat("_Tile", 4f); }
            else if (n.Contains("skin") || n.Contains("eye") || n.Contains("hair")) { m.SetFloat("_Grunge", 0); m.SetFloat("_Wear", 0); m.SetFloat("_Vary", 0); }
            if (glass && m.HasProperty("_Alpha")) m.SetFloat("_Alpha", .22f);
            if (isNew) AssetDatabase.CreateAsset(m, path);
            else EditorUtility.SetDirty(m);
        }

        static string Safe(string s)
        {
            foreach (var ch in Path.GetInvalidFileNameChars()) s = s.Replace(ch, '_');
            return s;
        }

        void OnPreprocessModel()
        {
            var mi = (ModelImporter)assetImporter;
            if (!assetPath.StartsWith("Assets/Art/Models")) return;
            mi.importCameras = mi.importLights = false;
            mi.isReadable = true;
            mi.importNormals = ModelImporterNormals.Import;
            mi.importTangents = ModelImporterTangents.None;
            mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            mi.importBlendShapes = false;
            mi.meshCompression = ModelImporterMeshCompression.Off;
            mi.animationType = ModelImporterAnimationType.None;
            mi.addCollider = false;
            // remap only the materials this model's own palette fragment names (Folder_model.json),
            // so each .meta carries a handful of entries instead of the whole palette
            foreach (var kv in mi.GetExternalObjectMap()) mi.RemoveRemap(kv.Key);
            var own = Path.Combine("Assets/Art/Palette", Path.GetFileName(Path.GetDirectoryName(assetPath)) + "_" + Path.GetFileNameWithoutExtension(assetPath) + ".json");
            var names = new HashSet<string>();
            if (File.Exists(own))
                try { foreach (var it in JsonUtility.FromJson<Set>(File.ReadAllText(own)).items) names.Add(it.name); } catch { }
            foreach (var it in Load())
            {
                if (names.Count > 0 && !names.Contains(it.name)) continue;
                var m = AssetDatabase.LoadAssetAtPath<Material>(Dir + Safe(it.name) + ".mat");
                if (m) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), it.name), m);
            }
        }

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Art/Textures/StrataArray_")) return;
            var t = (TextureImporter)assetImporter;
            t.textureShape = TextureImporterShape.Texture2DArray;
            var ss = new TextureImporterSettings();
            t.ReadTextureSettings(ss);
            ss.flipbookColumns = 4;
            ss.flipbookRows = 3;
            ss.textureShape = TextureImporterShape.Texture2DArray;
            t.SetTextureSettings(ss);
            t.textureType = assetPath.Contains("_normal") ? TextureImporterType.NormalMap : TextureImporterType.Default;
            t.sRGBTexture = assetPath.Contains("_albedo");
            t.mipmapEnabled = true;
            t.wrapMode = TextureWrapMode.Repeat;
            t.anisoLevel = 4;
            t.maxTextureSize = 4096;
            t.textureCompression = TextureImporterCompression.CompressedHQ;
        }
    }
}
