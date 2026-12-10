using System.IO;
using UnityEditor;
using UnityEngine;

namespace LT.EditorTools
{
    /// Turns art/blender palette entries into LT/Prop materials and remaps every imported FBX onto them.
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
        public static Set Load() => JsonUtility.FromJson<Set>(File.ReadAllText("Assets/Art/palette.json"));

        static Texture2D T(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/" + n + ".png");
        public static void Cli()
        {
            Build();
            Debug.Log("LT palette " + Load().items.Length);
        }
        [MenuItem("Legal Tenderizer/Rebuild Palette")]
        public static void Build()
        {
            foreach (var n in new[] { "StoneN", "MetalN", "LeatherN", "KnitN" })
            {
                var ti = (TextureImporter)AssetImporter.GetAtPath("Assets/Art/Textures/" + n + ".png");
                if (ti.textureType != TextureImporterType.NormalMap)
                {
                    ti.textureType = TextureImporterType.NormalMap;
                    ti.anisoLevel = 4;
                    ti.SaveAndReimport();
                }
            }
            var gi = (TextureImporter)AssetImporter.GetAtPath("Assets/Art/Textures/Grunge.png");
            if (gi.sRGBTexture)
            {
                gi.sRGBTexture = false;
                gi.alphaIsTransparency = false;
                gi.textureCompression = TextureImporterCompression.CompressedHQ;
                gi.SaveAndReimport();
            }
            Directory.CreateDirectory(Dir);
            foreach (var it in Load().items)
            {
                var m = AssetDatabase.LoadAssetAtPath<Material>(Dir + it.name + ".mat");
                bool isNew = !m;
                if (isNew) m = new Material(Shader.Find("LT/Prop"));
                m.shader = Shader.Find(it.name == "Glass" ? "LT/Glass" : "LT/Prop") ?? Shader.Find("LT/Prop");
                m.enableInstancing = true;
                ColorUtility.TryParseHtmlString(it.hex, out var c);
                m.SetColor("_Color", c);
                m.SetFloat("_Metallic", it.metal);
                m.SetFloat("_Smooth", it.smooth);
                m.SetColor("_Emission", it.emit > 0 ? c.linear * it.emit : Color.black);
                m.SetFloat("_Local", 1);
                m.SetFloat("_Vary", .04f);
                m.SetTexture("_Bump", null);
                m.SetFloat("_BumpAmt", 0);
                m.SetFloat("_Tile", 1f);
                m.SetFloat("_Grunge", .12f);
                m.SetFloat("_Wear", .25f);
                m.SetColor("_WearColor", Color.Lerp(c, Color.white, .35f));
                void D(string t, float amt, float tile, float gr, float wear, float vary, bool local = true)
                {
                    m.SetTexture("_Bump", T(t));
                    m.SetFloat("_BumpAmt", amt);
                    m.SetFloat("_Tile", tile);
                    m.SetFloat("_Grunge", gr);
                    m.SetFloat("_Wear", wear);
                    m.SetFloat("_Vary", vary);
                    m.SetFloat("_Local", local ? 1 : 0);
                }
                if (it.name.StartsWith("Stone") || it.name == "Plaster" || it.name == "Lobby_Floor")
                    D("StoneN", it.name.Contains("Floor") ? .035f : .10f, .42f, .55f, .55f, .12f, false);
                else if (it.name.StartsWith("Knit") || it.name.StartsWith("Velvet") || it.name.StartsWith("Fabric") ||
                         it.name == "Tweed")
                    D("KnitN", .55f, 3.2f, .18f, 0, .03f);
                else if (it.name.StartsWith("Leather") || it.name == "Glove" || it.name == "Rubber" || it.name == "Cork" ||
                         it.name == "Soil")
                    D("LeatherN", .22f, 3.5f, .30f, .28f, .03f);
                else if (it.metal > .5f)
                {
                    D("MetalN", .05f, 1.6f, .38f, .7f, .07f);
                    m.SetColor("_WearColor", Color.Lerp(c, Color.white, .45f));
                }
                else if (it.name.StartsWith("Enamel") || it.name.StartsWith("Plastic") || it.name.StartsWith("Marble"))
                {
                    m.SetFloat("_Grunge", it.name.StartsWith("Marble") ? .12f : .22f);
                    m.SetFloat("_Wear", it.name.StartsWith("Marble") ? .15f : .5f);
                }
                else if (it.name.StartsWith("Wood"))
                    D("MetalN", .22f, .9f, .5f, .4f, .06f);
                else if (it.name.StartsWith("Canvas") || it.name == "Rope" || it.name == "Cardboard")
                    D("KnitN", .25f, 5f, .4f, .2f, .04f);
                else if (it.name.StartsWith("Fur") || it.name.StartsWith("Feather"))
                    D("KnitN", .0f, 2f, .25f, 0, .02f);
                if (isNew)
                    AssetDatabase.CreateAsset(m, Dir + it.name + ".mat");
                else
                    EditorUtility.SetDirty(m);
            }
            AssetDatabase.SaveAssets();
            foreach (var g in AssetDatabase.FindAssets("t:Model", new[] { "Assets/Art/Models" }))
                AssetDatabase.ImportAsset(AssetDatabase.GUIDToAssetPath(g), ImportAssetOptions.ForceUpdate);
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
            mi.importBlendShapes = true;
            mi.meshCompression = ModelImporterMeshCompression.Off;
            if (!assetPath.Contains("Rig_"))
                mi.animationType = ModelImporterAnimationType.None;
            else
                mi.animationType = ModelImporterAnimationType.Generic;
            foreach (var it in Load().items)
            {
                var m = AssetDatabase.LoadAssetAtPath<Material>(Dir + it.name + ".mat");
                if (m) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), it.name), m);
            }
        }
    }
}
