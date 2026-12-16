using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// Turns a chunk's densities into a smooth mesh with naive surface nets: one vertex per cell the surface crosses,
    /// placed at the average of its edge crossings, and one quad per crossed edge. Looks carved, never blocky.
    [BurstCompile]
    public struct MeshJob : IJob
    {
        public const int M = Vox.N + 2;                // samples per edge: points -1 … N
        const int C = Vox.N + 1;                       // cells per edge: cells -1 … N-1
        [ReadOnly] public NativeArray<sbyte> S;        // M³, x fastest, offset by one
        public NativeArray<int> Cell;                  // C³ scratch
        public NativeList<float3> V, Nrm;
        public NativeList<Color32> Col;
        public NativeList<int> T;

        static int Si(int x, int y, int z) => (x + 1) + (y + 1) * M + (z + 1) * M * M;
        static int Ci(int x, int y, int z) => (x + 1) + (y + 1) * C + (z + 1) * C * C;
        float D(int x, int y, int z) => S[Si(x, y, z)] / 96f;

        public void Execute()
        {
            V.Clear(); Nrm.Clear(); Col.Clear(); T.Clear();
            for (int z = -1; z < Vox.N; z++)
            for (int y = -1; y < Vox.N; y++)
            for (int x = -1; x < Vox.N; x++)
            {
                int ci = Ci(x, y, z);
                Cell[ci] = -1;
                // corners
                float c0 = D(x, y, z), c1 = D(x + 1, y, z), c2 = D(x, y + 1, z), c3 = D(x + 1, y + 1, z),
                      c4 = D(x, y, z + 1), c5 = D(x + 1, y, z + 1), c6 = D(x, y + 1, z + 1), c7 = D(x + 1, y + 1, z + 1);
                int mask = (c0 > 0 ? 1 : 0) | (c1 > 0 ? 2 : 0) | (c2 > 0 ? 4 : 0) | (c3 > 0 ? 8 : 0) |
                           (c4 > 0 ? 16 : 0) | (c5 > 0 ? 32 : 0) | (c6 > 0 ? 64 : 0) | (c7 > 0 ? 128 : 0);
                if (mask == 0 || mask == 255) continue;
                float3 sum = 0; int n = 0;
                Edge(c0, c1, new float3(0, 0, 0), new float3(1, 0, 0), ref sum, ref n);
                Edge(c2, c3, new float3(0, 1, 0), new float3(1, 1, 0), ref sum, ref n);
                Edge(c4, c5, new float3(0, 0, 1), new float3(1, 0, 1), ref sum, ref n);
                Edge(c6, c7, new float3(0, 1, 1), new float3(1, 1, 1), ref sum, ref n);
                Edge(c0, c2, new float3(0, 0, 0), new float3(0, 1, 0), ref sum, ref n);
                Edge(c1, c3, new float3(1, 0, 0), new float3(1, 1, 0), ref sum, ref n);
                Edge(c4, c6, new float3(0, 0, 1), new float3(0, 1, 1), ref sum, ref n);
                Edge(c5, c7, new float3(1, 0, 1), new float3(1, 1, 1), ref sum, ref n);
                Edge(c0, c4, new float3(0, 0, 0), new float3(0, 0, 1), ref sum, ref n);
                Edge(c1, c5, new float3(1, 0, 0), new float3(1, 0, 1), ref sum, ref n);
                Edge(c2, c6, new float3(0, 1, 0), new float3(0, 1, 1), ref sum, ref n);
                Edge(c3, c7, new float3(1, 1, 0), new float3(1, 1, 1), ref sum, ref n);
                float3 f = sum / n;
                float3 g = new float3((c1 - c0) + (c3 - c2) + (c5 - c4) + (c7 - c6),
                                      (c2 - c0) + (c3 - c1) + (c6 - c4) + (c7 - c5),
                                      (c4 - c0) + (c5 - c1) + (c6 - c2) + (c7 - c3));
                float3 nrm = -math.normalizesafe(g, new float3(0, 1, 0));
                // cheap cavity: how much solid sits around the vertex
                float occ = 0;
                int px = x + (f.x > .5f ? 1 : 0), py = y + (f.y > .5f ? 1 : 0), pz = z + (f.z > .5f ? 1 : 0);
                for (int dz = -1; dz <= 1; dz++)
                for (int dy = -1; dy <= 1; dy++)
                for (int dx = -1; dx <= 1; dx++)
                {
                    int sx = math.clamp(px + dx, -1, Vox.N), sy = math.clamp(py + dy, -1, Vox.N), sz = math.clamp(pz + dz, -1, Vox.N);
                    occ += math.saturate(D(sx, sy, sz) * 2 + .5f);
                }
                float ao = math.saturate(1.45f - occ / 27f * 1.5f);
                Cell[ci] = V.Length;
                V.Add((new float3(x, y, z) + f) * Vox.Size);
                Nrm.Add(nrm);
                Col.Add(new Color32((byte)(ao * 255), 0, 0, 255));
            }
            // quads across every crossed edge whose base point this chunk owns
            for (int z = 0; z < Vox.N; z++)
            for (int y = 0; y < Vox.N; y++)
            for (int x = 0; x < Vox.N; x++)
            {
                bool s0 = D(x, y, z) > 0;
                if (s0 != D(x + 1, y, z) > 0) Quad(Ci(x, y, z), Ci(x, y - 1, z), Ci(x, y - 1, z - 1), Ci(x, y, z - 1), s0);
                if (s0 != D(x, y + 1, z) > 0) Quad(Ci(x, y, z), Ci(x, y, z - 1), Ci(x - 1, y, z - 1), Ci(x - 1, y, z), s0);
                if (s0 != D(x, y, z + 1) > 0) Quad(Ci(x, y, z), Ci(x - 1, y, z), Ci(x - 1, y - 1, z), Ci(x, y - 1, z), s0);
            }
        }

        static void Edge(float a, float b, float3 pa, float3 pb, ref float3 sum, ref int n)
        {
            if ((a > 0) == (b > 0)) return;
            float t = a / (a - b);
            sum += math.lerp(pa, pb, t); n++;
        }

        void Quad(int a, int b, int c, int d, bool flip)
        {
            int va = Cell[a], vb = Cell[b], vc = Cell[c], vd = Cell[d];
            if (va < 0 || vb < 0 || vc < 0 || vd < 0) return;
            if (flip) { Triangle(va, vb, vc); Triangle(va, vc, vd); }
            else { Triangle(va, vc, vb); Triangle(va, vd, vc); }
        }

        void Triangle(int a, int b, int c)
        {
            // A cut tangent to a chunk can collapse every crossing onto one grid point.
            // Leave that chunk empty. PhysX rejects a mesh made solely of zero-area faces.
            var origin = V[a];
            if (math.lengthsq(math.cross(V[b] - origin, V[c] - origin)) == 0) return;
            T.Add(a); T.Add(b); T.Add(c);
        }
    }

    /// Cooks collision meshes on worker threads (Physics.BakeMesh is thread-safe; the collider later reuses it).
    public struct BakeAll : IJobParallelFor
    {
        [ReadOnly] public NativeArray<int> Ids;
        public MeshColliderCookingOptions Opt;
        public void Execute(int i) => Physics.BakeMesh(Ids[i], false, Opt);
    }
}
