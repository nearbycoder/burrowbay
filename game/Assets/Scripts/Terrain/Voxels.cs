using System.Collections.Generic;
using Unity.Burst;
using Unity.Collections;
using Unity.Collections.LowLevel.Unsafe;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// The ground under Lot 9: a density field in 0.25 m steps, kept in 4 m chunks. Positive is solid.
    /// Chunks are made from the seed when first needed, and only chunks someone dug into are saved.
    public static class Vox
    {
        public const float CavernFloor = .38f;   // a cavern's floor sits this many radii under its centre
        public const float Size = .25f;      // metres per voxel
        public const int N = 16;             // voxels per chunk edge
        public const float Chunk = Size * N; // 4 m
        public const int Half = 16;          // the lot spans -16..16 m
        public const int Ring = 1;           // chunks of bedrock drawn around it
        public const int MinCx = -Half / 4 - Ring, MaxCx = Half / 4 - 1 + Ring;
        public const float Bottom = 1000;    // the deepest anyone can dig
        public const int MinCy = -(int)(Bottom / Chunk) - 2, MaxCy = 1;

        public static int3 ChunkOf(float3 p) => (int3)math.floor(p / Chunk);
        public static int3 PointOf(float3 p) => (int3)math.round(p / Size);
        public static bool InLot(float3 p) => math.abs(p.x) < Half - .01f && math.abs(p.z) < Half - .01f;
        public static bool Valid(int3 c) => c.x >= MinCx && c.x <= MaxCx && c.z >= MinCx && c.z <= MaxCx && c.y >= MinCy && c.y <= MaxCy;
    }

    /// One 4 m cube of ground.
    public class Chunk
    {
        public readonly int3 Key;
        public sbyte[] D;          // N³ densities, x fastest
        public bool Edited;        // dug into: saved, never evicted
        public bool Unsaved;       // dug into since the last save
        public byte[] Packed;      // its key and D as run-length bytes; cleared when dug again
        public bool Dirty = true;  // needs a new mesh
        public sbyte All;          // 1: nothing but rock, -1: nothing but air, 0: both, or dug into (so it needs a proper look)
        public List<Node> Nodes;   // ores and finds inside it
        public Chunk(int3 k) => Key = k;

        public void Dig(int i, sbyte to)
        {
            D[i] = to;
            Edited = Unsaved = true;
            Packed = null; All = 0;
        }
    }

    /// Is a fresh chunk nothing but rock, or nothing but air? (Most are, and then there's nothing to draw.)
    [BurstCompile]
    public struct AllJob : IJob
    {
        [ReadOnly] public NativeArray<sbyte> D;
        [WriteOnly, NativeDisableContainerSafetyRestriction] public NativeArray<sbyte> All;
        public int At;
        public void Execute()
        {
            int rock = 0;
            for (int i = 0; i < D.Length; i++) rock += D[i] > 0 ? 1 : 0;
            All[At] = (sbyte)(rock == D.Length ? 1 : rock == 0 ? -1 : 0);
        }
    }

    /// The shape of the world before anyone digs. Burst-compiled so a few hundred chunks take a few milliseconds (browsers
    /// don't get Burst, so it also does as little work as it can).
    [BurstCompile]
    public struct GenJob : IJob
    {
        public int3 Key;
        public uint Seed;
        [ReadOnly] public NativeArray<float4> Caverns;   // xyz centre, w radius (made by World from the seed)
        [ReadOnly] public NativeArray<float> Gates;      // depths of the seals
        [WriteOnly] public NativeArray<sbyte> Out;

        public void Execute()
        {
            float3 from = (float3)Key * Vox.Chunk;
            var caves = new NativeList<float4>(Caverns.Length + 1, Allocator.Temp);   // only the ones that come near
            for (int i = 0; i < Caverns.Length; i++) if (Reaches(Caverns[i], from, from + Vox.Chunk)) caves.Add(Caverns[i]);
            var near = caves.AsArray();
            // the lie of the sand, once for each column that has any
            var sand = new NativeArray<float>(Vox.N * Vox.N, Allocator.Temp);
            if (from.y + Vox.Chunk >= -2)
                for (int i = 0; i < sand.Length; i++) sand[i] = Surface(from.xz + new float2(i % Vox.N, i / Vox.N) * Vox.Size, Seed);
            // Most of the deep is solid rock. It's looked at in blocks of 1 m and then of half a metre, and only the ones a
            // tunnel or a cavern could reach are worked out voxel by voxel.
            for (int z = 0; z < Vox.N; z += 4)
            for (int y = 0; y < Vox.N; y += 4)
            for (int x = 0; x < Vox.N; x += 4)
            {
                var b = new int3(x, y, z);
                int what = Reach(b, 4, All, near);
                if (what == 0) { Fill(b, 4); continue; }
                for (int i = 0; i < 8; i++)
                {
                    var h = b + new int3(i & 1, i >> 1 & 1, i >> 2) * 2;
                    int some = Reach(h, 2, what, near);
                    if (some == 0) { Fill(h, 2); continue; }
                    for (int j = 0; j < 8; j++)
                    {
                        var v = h + new int3(j & 1, j >> 1 & 1, j >> 2);
                        float3 p = (float3)(Key * Vox.N + v) * Vox.Size;
                        Out[v.x + v.y * Vox.N + v.z * Vox.N * Vox.N] = Pack(Density(p, sand[v.x + v.z * Vox.N], Seed, near, Gates, some));
                    }
                }
            }
        }

        void Fill(int3 b, int size)
        {
            for (int z = b.z; z < b.z + size; z++)
            for (int y = b.y; y < b.y + size; y++)
            for (int x = b.x; x < b.x + size; x++)
                Out[x + y * Vox.N + z * Vox.N * Vox.N] = 127;
        }

        const int Tunnel = 1, Moss = 2, Cave = 4, Sand = 8, All = 15;
        /// What could make a block of voxels anything less than solid rock, out of the things in `look`. The noise never changes
        /// by more than about 6 for each unit it moves along, so one look at the middle of a block says what it can't be
        /// anywhere else in it.
        int Reach(int3 b, int size, int look, NativeArray<float4> caves)
        {
            float half = (size - 1) * .5f * Vox.Size;
            float3 c = (float3)(Key * Vox.N + b) * Vox.Size + half;
            float top = -c.y - half, low = -c.y + half;
            if (top <= 2 || low > Vox.Bottom + 4) return All;
            if (math.abs(c.x) - half >= Vox.Half || math.abs(c.z) - half >= Vox.Half) return 0;   // outside the lot
            int what = 0;
            if ((look & Cave) != 0)
                for (int i = 0; i < caves.Length; i++) if (Reaches(caves[i], c - half, c + half)) { what = Cave; break; }
            bool still = low <= 100 || top >= 856;
            for (int g = 0; g < Gates.Length; g++) still |= top >= Gates[g] - 8 && low <= Gates[g] + 8;
            if (still) return what;
            if ((look & Tunnel) != 0)
            {
                float3 q = c * new float3(.045f, .06f, .045f) + Seed * .0007f;
                float slack = half * (6.1f * .0875f) + .01f;
                if (math.abs(noise.snoise(q)) < .2016f + slack && math.abs(noise.snoise(q * 1.3f + 31.7f)) < .2016f + slack * 1.3f) what |= Tunnel;
            }
            if ((look & Moss) != 0 && low > 370 && top < 480)
                if (noise.snoise(c * .028f + 11.3f) * .7f + noise.snoise(c * .07f) * .3f > .1915f - half * (6.1f * .0704f) - .01f) what |= Moss;
            return what;
        }

        /// Could this cavern change anything between two corners?
        public static bool Reaches(float4 cave, float3 a, float3 b)
        {
            float r = math.abs(cave.w) + 3;
            return math.all(b > cave.xyz - r) && math.all(a < cave.xyz + r);
        }

        public static sbyte Pack(float d) => (sbyte)math.clamp(math.round(d * 96f), -127, 127);

        public static float Surface(float2 xz, uint seed)
        {
            float edge = math.saturate((math.max(math.abs(xz.x), math.abs(xz.y)) - Vox.Half) / 4f);
            float h = noise.snoise(xz * .09f + seed * .013f) * .22f + noise.snoise(xz * .31f) * .06f;
            return math.lerp(h, 0, edge);
        }

        /// Signed distance-ish density in metres: >0 solid. Anything past 1.3 m is as solid as it gets once it's stored, so
        /// noise (the slow part) is only worked out where it can bring the answer under that.
        public static float Density(float3 p, uint seed, NativeArray<float4> caverns, NativeArray<float> gates)
            => Density(p, -p.y > 2 ? 0 : Surface(p.xz, seed), seed, caverns, gates, All);
        /// `sand` is how high the surface is above this point (it only matters in the top 2 m), `what` is everything that could
        /// make a difference here.
        static float Density(float3 p, float sand, uint seed, NativeArray<float4> caverns, NativeArray<float> gates, int what)
        {
            float depth = -p.y;
            if (depth > Vox.Bottom + 4) return 1;
            float d = depth > 2 ? depth : sand + depth;   // ground below the surface
            bool inLot = math.abs(p.x) < Vox.Half && math.abs(p.z) < Vox.Half;
            if (!inLot) return math.max(d, depth > .6f ? 1 : d); // bedrock walls below the beach

            // keep the seals and a skin around them solid
            float nearGate = 999;
            for (int g = 0; g < gates.Length; g++) nearGate = math.min(nearGate, math.abs(depth - gates[g]));

            // 8 m of solid rock around every seal, and none below the last one: the Heartstone is dug, not found
            if (depth > 100 && depth < 856 && nearGate > 8)
            {
                if ((what & Tunnel) != 0)
                {   // winding tunnels: where two ridged noises are both near zero
                    float3 q = p * new float3(.045f, .06f, .045f) + seed * .0007f;
                    float a = math.abs(noise.snoise(q));
                    if (a < .21f) d = math.min(d, (math.max(a, math.abs(noise.snoise(q * 1.3f + 31.7f))) - .055f) * 9f);   // <0 inside a tunnel
                }
                if ((what & Moss) != 0 && depth > 370 && depth < 480)
                {   // Glowmoss: big open caverns
                    float big = noise.snoise(p * .028f + 11.3f) * .7f;
                    if (big > -.2f) d = math.min(d, (.38f - (big + noise.snoise(p * .07f) * .3f)) * 7f);
                }
            }
            if ((what & Cave) != 0)
            for (int c = 0; c < caverns.Length; c++)
            {
                float4 cv = caverns[c];
                float3 q = p - cv.xyz;
                float r;
                if (cv.w < 0)
                {   // the Heartpearl's dome: a flat floor 1 m under the centre and a round roof
                    float R = -cv.w;
                    r = q.y > 0 ? math.length(q) - R : math.max(math.length(q.xz) - R, -(q.y + 1));
                    if (r > 2) continue;
                    r += noise.snoise(p * .3f) * .4f;
                }
                else
                {   // squashed (wider than tall) with a flat floor so set pieces have somewhere to sit
                    float3 o = q / new float3(1, .62f, 1);
                    r = math.length(o) - cv.w;
                    if (r > 2) continue;
                    r += noise.snoise(p * .35f) * .6f;
                    r = math.max(r, -(q.y + cv.w * Vox.CavernFloor));
                }
                d = math.min(d, r);
            }
            // a solid floor under the lot
            d = math.max(d, depth - Vox.Bottom);
            return d;
        }
    }
}
