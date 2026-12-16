using System.Collections.Generic;
using UnityEngine;

namespace BB
{
    /// Every model the game can place, by name. Filled by the editor (Burrowbay > Rebuild Library) from Assets/Art/Models,
    /// so the game can be laid out in code. Missing models come back as tidy stand-ins so nothing breaks while art lands.
    public class Lib : ScriptableObject
    {
        public List<string> names = new List<string>();
        public List<GameObject> models = new List<GameObject>();
        public List<string> clipNames = new List<string>();
        public List<AudioClip> clips = new List<AudioClip>();
        public Texture2DArray strataAlbedo, strataNormal, strataMask;

        static Lib i;
        static Dictionary<string, GameObject> map;
        static Dictionary<string, AudioClip> clipMap;
        static readonly Dictionary<string, Mesh> meshCache = new Dictionary<string, Mesh>();
        static readonly Dictionary<string, Material[]> matCache = new Dictionary<string, Material[]>();
        public static Lib I => i ? i : i = Resources.Load<Lib>("Library");

        static void Index()
        {
            if (map != null) return;
            map = new Dictionary<string, GameObject>();
            clipMap = new Dictionary<string, AudioClip>();
            if (!I) return;
            for (int k = 0; k < I.names.Count; k++) map[I.names[k]] = I.models[k];
            for (int k = 0; k < I.clipNames.Count; k++) clipMap[I.clipNames[k]] = I.clips[k];
        }

        public static bool Has(string name) { Index(); return map.ContainsKey(name) && map[name]; }
        public static GameObject Model(string name) { Index(); return map.TryGetValue(name, out var g) ? g : null; }
        public static AudioClip Clip(string name) { Index(); return clipMap.TryGetValue(name, out var c) ? c : null; }

        /// Names asked for that have no model (each is logged once).
        public static readonly HashSet<string> Missing = new HashSet<string>();
        /// A copy of the model, or a coloured box of the given size if it isn't made yet.
        public static GameObject Spawn(string name, Vector3 pos, Quaternion rot, Transform parent = null, Vector3? fallback = null, Color? tint = null)
        {
            var m = Model(name);
            GameObject g;
            if (m) g = Perf.Took("model " + name, () => Instantiate(m, pos, rot, parent));
            else
            {
                if (Missing.Add(name)) Debug.LogWarning("[bb] missing model: " + name);
                g = GameObject.CreatePrimitive(PrimitiveType.Cube);
                Destroy(g.GetComponent<Collider>());
                var s = fallback ?? Vector3.one;
                g.transform.SetPositionAndRotation(pos + rot * new Vector3(0, s.y / 2, 0), rot);
                g.transform.localScale = s;
                g.transform.SetParent(parent, true);
                var r = g.GetComponent<Renderer>();
                r.sharedMaterial = Look.Plain(tint ?? new Color(.8f, .7f, .6f));
                var root = new GameObject(name);
                root.transform.SetPositionAndRotation(pos, rot);
                root.transform.SetParent(parent, true);
                g.transform.SetParent(root.transform, true);
                g = root;
            }
            g.name = name;
            return g;
        }

        /// The first mesh in a model, merged across its parts, for drawing many copies at once (ores).
        public static Mesh MeshOf(string name, out Material[] mats)
        {
            if (meshCache.TryGetValue(name, out var mesh)) { mats = matCache[name]; return mesh; }
            mats = null;
            var m = Model(name);
            if (!m) return null;
            var filters = m.GetComponentsInChildren<MeshFilter>();
            if (filters.Length == 0) return null;
            var root = m.transform;
            var byMat = new Dictionary<Material, List<CombineInstance>>();
            foreach (var f in filters)
            {
                var r = f.GetComponent<MeshRenderer>();
                if (!r || !f.sharedMesh) continue;
                for (int s = 0; s < f.sharedMesh.subMeshCount; s++)
                {
                    var mat = r.sharedMaterials[Mathf.Min(s, r.sharedMaterials.Length - 1)];
                    if (!byMat.TryGetValue(mat, out var l)) byMat[mat] = l = new List<CombineInstance>();
                    l.Add(new CombineInstance { mesh = f.sharedMesh, subMeshIndex = s, transform = root.worldToLocalMatrix * f.transform.localToWorldMatrix });
                }
            }
            var parts = new List<CombineInstance>();
            var ms = new List<Material>();
            foreach (var kv in byMat)
            {
                var sub = new Mesh();
                sub.CombineMeshes(kv.Value.ToArray(), true, true);
                parts.Add(new CombineInstance { mesh = sub, transform = Matrix4x4.identity });
                var inst = new Material(kv.Key) { enableInstancing = true };
                ms.Add(inst);
            }
            mesh = new Mesh { name = name };
            mesh.CombineMeshes(parts.ToArray(), false, false);
            mats = ms.ToArray();
            meshCache[name] = mesh;
            matCache[name] = mats;
            return mesh;
        }
    }
}
