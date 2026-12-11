using System.Collections.Generic;
using UnityEditor.Build;
using UnityEditor.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

namespace BB.EditorTools
{
    /// URP's build-time stripping decides which lighting variants a shader needs from settings it caches in the
    /// pipeline assets, and those caches go stale. Once they did, it threw away every lit variant of BB/Prop and
    /// BB/Terrain in the web build, and browsers drew the island's shadows but not the island. The game's own shaders
    /// only declare a handful of variants (after the pipeline's keyword filter, eight a pass), so they keep them all:
    /// one hook notes what comes in before anything strips, a later one puts back whatever was taken.
    static class KeepOwnVariants
    {
        static readonly Dictionary<string, List<ShaderCompilerData>> incoming = new Dictionary<string, List<ShaderCompilerData>>();
        static bool Ours(Shader s) => s.name.StartsWith("BB/") || s.name.StartsWith("Hidden/BB/");
        static string Key(Shader s, ShaderSnippetData d) => $"{s.name}|{d.pass.SubshaderIndex}|{d.pass.PassIndex}|{d.shaderType}";

        class Before : IPreprocessShaders
        {
            public int callbackOrder => int.MinValue;
            public void OnProcessShader(Shader s, ShaderSnippetData d, IList<ShaderCompilerData> data)
            {
                if (Ours(s)) incoming[Key(s, d)] = new List<ShaderCompilerData>(data);
            }
        }

        class After : IPreprocessShaders
        {
            public int callbackOrder => int.MaxValue;
            public void OnProcessShader(Shader s, ShaderSnippetData d, IList<ShaderCompilerData> data)
            {
                if (!Ours(s) || !incoming.Remove(Key(s, d), out var all) || data.Count == all.Count) return;
                int had = data.Count;
                data.Clear();
                foreach (var v in all) data.Add(v);
                Debug.Log($"BB kept {all.Count - had} stripped variants of {s.name} pass {d.passName} ({d.shaderType})");
            }
        }
    }
}
