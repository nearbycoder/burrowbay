using UnityEditor;
using UnityEngine;

namespace BB.EditorTools
{
    public class ImportRules : AssetPostprocessor
    {
        /// Raise this when a rule changes, or Unity keeps what it already imported.
        public override uint GetVersion() => 13;
        void OnPreprocessTexture()
        {
            var t = (TextureImporter)assetImporter;
            if (assetPath.Contains("Resources/Icons") || assetPath.Contains("Resources/UI") ||
                assetPath.Contains("Resources/Portraits") || assetPath.Contains("Resources/Pics"))
            {
                t.textureType = TextureImporterType.GUI;
                t.alphaIsTransparency = true;
                t.mipmapEnabled = true;
                t.wrapMode = TextureWrapMode.Clamp;
                // drawn at 170px at most (portraits) and 220px (icons on a card), so 4K screens still get 2x
                bool ui = assetPath.Contains("Resources/UI");
                t.textureCompression = ui ? TextureImporterCompression.Uncompressed : TextureImporterCompression.CompressedHQ;
                t.maxTextureSize = assetPath.Contains("Portraits") ? 512 : assetPath.Contains("Icons") ? 256 : 2048;
                t.npotScale = TextureImporterNPOTScale.None;
            }

            // The browser version is downloaded every time, so its pictures are packed tighter.
            string f = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            bool soft = f is "rays" or "rosette" or "glow", packed = assetPath.Contains("Portraits") ||
                                                                           assetPath.Contains("Resources/Pics") ||
                                                                           assetPath.Contains("Resources/Icons") ||
                                                                           assetPath.EndsWith("UI/Buttons.png") ||
                                                                           assetPath.Contains("Art/Textures");
            if (!soft && !packed) return;
            var w = t.GetPlatformTextureSettings("WebGL");
            w.overridden = true;
            if (packed && context.selectedBuildTarget == BuildTarget.WebGL) t.npotScale = TextureImporterNPOTScale.ToLarger;
            w.maxTextureSize = soft ? 512 : assetPath.Contains("Portraits") ? 512 : 2048;
            if (packed)
            {
                bool alpha = t.DoesSourceTextureHaveAlpha() || t.textureType == TextureImporterType.NormalMap;
                w.format = alpha ? TextureImporterFormat.DXT5Crunched : TextureImporterFormat.DXT1Crunched;
                w.compressionQuality = 85;
                // texture arrays can't be crunched (Unity falls back to raw RGBA: 64 MB a sheet), so they get plain
                // DXT and smaller slices
                if (t.textureShape == TextureImporterShape.Texture2DArray)
                {
                    w.format = alpha || f.EndsWith("_normal") ? TextureImporterFormat.DXT5 : TextureImporterFormat.DXT1;
                    w.maxTextureSize = f.EndsWith("_albedo") ? 1024 : 512;   // per slice
                }
            }
            t.SetPlatformTextureSettings(w);
        }
        void OnPreprocessAudio()
        {
            var a = (AudioImporter)assetImporter;
            // ambience beds are minute-long loops, so they stream like the score
            bool music = assetPath.Contains("/Score/") || assetPath.Contains("/music") || System.IO.Path.GetFileName(assetPath).StartsWith("amb_"),
                 voice = assetPath.Contains("/Voice/");
            var s = a.defaultSampleSettings;
            s.loadType = music   ? AudioClipLoadType.Streaming
                         : voice ? AudioClipLoadType.CompressedInMemory
                                 : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = music || voice ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM;
            s.quality = music ? .6f : .7f;
            if (voice) a.forceToMono = true;   // one speaker, one channel
            // the browser version is a download every time, and browsers cannot stream
            if (context.selectedBuildTarget == BuildTarget.WebGL)
            {
                s.loadType = music || voice ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
                s.compressionFormat = AudioCompressionFormat.AAC;
                s.preloadAudioData = !music && !voice;
                s.quality = music ? .25f : .1f;
                if (voice) { s.sampleRateSetting = AudioSampleRateSetting.OverrideSampleRate; s.sampleRateOverride = 22050; }
            }
            a.defaultSampleSettings = s;
        }
    }
}
