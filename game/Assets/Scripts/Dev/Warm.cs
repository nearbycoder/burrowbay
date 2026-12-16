using System.Collections;
using System.Diagnostics;
using System.Reflection;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace BB
{
    /// Gets the slow first times over with behind the title, so they don't happen in the middle of a dig.
    public static class Warm
    {
        public static IEnumerator Up()
        {
            yield return Shaders();
            yield return Code();
        }

        /// A shader needs a new version for every way the place can be lit, and making one stops the game for up to a second
        /// in a browser: when the lantern first comes on, say, or when the sun goes out at 40 m. So each way gets drawn once,
        /// from the foot of the stairs and far too small to see.
        static IEnumerator Shaders()
        {
            if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null) yield break;
            // on the web this still counts as loading; elsewhere there's time for the ground to be there too
            for (int i = Application.platform == RuntimePlatform.WebGLPlayer ? 1 : 30; i > 0; i--) yield return null;
            var g = Game.I;
            var w = Stopwatch.StartNew();
            var go = new GameObject("Warm");
            var cam = go.AddComponent<Camera>();
            cam.CopyFrom(g.Cam);
            cam.enabled = false;
            // in the format the game itself gets drawn in: for any other, most of this would have to be done again
            var rp = UniversalRenderPipeline.asset;
            var kind = rp && rp.hdrColorBufferPrecision == HDRColorBufferPrecision._64Bits ? GraphicsFormat.R16G16B16A16_SFloat : GraphicsFormat.B10G11R11_UFloatPack32;
            var size = new RenderTextureDescriptor(96, 54, RenderTextureFormat.Default, 24);
            if (rp && rp.supportsHDR && SystemInfo.IsFormatSupported(kind, GraphicsFormatUsage.Render)) { size.graphicsFormat = kind; size.msaaSamples = rp.msaaSampleCount; }
            var small = RenderTexture.GetTemporary(size);
            cam.targetTexture = small;
            go.transform.SetPositionAndRotation(new Vector3(0, 1.6f, 13), Quaternion.Euler(12, 0, 0));
            var lamp = Object.Instantiate(g.P.lantern, go.transform);
            lamp.range = 14; lamp.intensity = 2;
            var glint = new Material(Shader.Find("BB/Glint")) { enableInstancing = true };
            var mote = Resources.Load<Material>("Fx/Mote");
            foreach (var (sun, lantern) in new[] { (true, true), (false, true), (false, false) })
            {
                // things that aren't in sight from here: loose ore, what glows through rock, the lance's beam and dust
                var at = Matrix4x4.TRS(new Vector3(0, 1.2f, 15), Quaternion.identity, Vector3.one * .3f);
                RenderParams For(Material m) => new RenderParams(m) { camera = cam };
                Graphics.RenderMeshInstanced(For(Look.Plain(Color.white)), Look.Rock, 0, new[] { at });
                Graphics.RenderMeshInstanced(For(glint), Look.Rock, 0, new[] { at });
                Graphics.RenderMesh(For(glint), Look.Rock, 0, at);
                if (mote) Graphics.RenderMesh(For(mote), Look.Rock, 0, at);
                bool shining = g.Sun.enabled;
                g.Sun.enabled = sun; lamp.enabled = lantern;
                cam.Render();
                g.Sun.enabled = shining;
                if (Application.platform != RuntimePlatform.WebGLPlayer) yield return null;
            }
            cam.targetTexture = null;
            RenderTexture.ReleaseTemporary(small);
            Object.Destroy(go); Object.Destroy(glint);
            UnityEngine.Debug.Log($"[bb] drew every light once in {w.Elapsed.TotalMilliseconds:0} ms");
        }

        /// The desktop builds compile each method the first time it runs, so the first chest, the first relic and the first menu
        /// would each stutter. This compiles the game's own code ahead of time instead, a little every frame.
        static IEnumerator Code()
        {
#if ENABLE_IL2CPP || UNITY_EDITOR
            yield break;
#else
            var w = new Stopwatch();
            double total = 0; int n = 0;
            const BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance | BindingFlags.DeclaredOnly;
            foreach (var t in typeof(Game).Assembly.GetTypes())
            {
                if (t.ContainsGenericParameters) continue;
                foreach (var m in t.GetMethods(all))
                {
                    if (m.IsAbstract || m.ContainsGenericParameters || (m.GetMethodImplementationFlags() & (MethodImplAttributes.InternalCall | MethodImplAttributes.Runtime)) != 0 || (m.Attributes & MethodAttributes.PinvokeImpl) != 0) continue;
                    w.Start();
                    try { m.MethodHandle.GetFunctionPointer(); n++; } catch { /* it'll compile when it's needed */ }
                    w.Stop();
                    if (w.Elapsed.TotalMilliseconds > 3) { total += w.Elapsed.TotalMilliseconds; w.Reset(); yield return null; }
                }
            }
            UnityEngine.Debug.Log($"[bb] compiled {n} methods ahead of time in {total + w.Elapsed.TotalMilliseconds:0} ms");
#endif
        }
    }
}
