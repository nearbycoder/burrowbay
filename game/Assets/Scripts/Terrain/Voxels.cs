using System.Collections.Generic;
using Unity.Burst;
using Unity.Collections;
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
        public byte[] Packed;      // run-length bytes as last saved; cleared when dug again
        public bool Dirty = true;  // needs a new mesh
        public List<Node> Nodes;   // ores and finds inside it
        public Chunk(int3 k) => Key = k;
    }

    /// The shape of the world before anyone digs. Burst-compiled so a few hundred chunks take a few milliseconds.
    [BurstCompile]
    public struct GenJob : IJobParallelFor
    {
        public int3 Key;
        public uint Seed;
        [ReadOnly] public NativeArray<float4> Caverns;   // xyz centre, w radius (made by World from the seed)
        [ReadOnly] public NativeArray<float> Gates;      // depths of the seals
        [WriteOnly] public NativeArray<sbyte> Out;

        public void Execute(int i)
        {
            int x = i % Vox.N, y = i / Vox.N % Vox.N, z = i / (Vox.N * Vox.N);
            float3 p = (float3)(Key * Vox.N + new int3(x, y, z)) * Vox.Size;
            Out[i] = Pack(Density(p, Seed, Caverns, Gates));
        }

        public static sbyte Pack(float d) => (sbyte)math.clamp(math.round(d * 96f), -127, 127);

        public static float Surface(float2 xz, uint seed)
        {
            float edge = math.saturate((math.max(math.abs(xz.x), math.abs(xz.y)) - Vox.Half) / 4f);
            float h = noise.snoise(xz * .09f + seed * .013f) * .22f + noise.snoise(xz * .31f) * .06f;
            return math.lerp(h, 0, edge);
        }

        /// Signed distance-ish density in metres: >0 solid.
        public static float Density(float3 p, uint seed, NativeArray<float4> caverns, NativeArray<float> gates)
        {
            float s = Surface(p.xz, seed);
            float d = s - p.y;                                     // ground below the surface
            float depth = -p.y;
            if (depth > Vox.Bottom + 4) return 1;
            bool inLot = math.abs(p.x) < Vox.Half && math.abs(p.z) < Vox.Half;
            if (!inLot) return math.max(d, depth > .6f ? 1 : d); // bedrock walls below the beach

            // keep the seals and a skin around them solid
            float nearGate = 999;
            for (int g = 0; g < gates.Length; g++) nearGate = math.min(nearGate, math.abs(depth - gates[g]));

            // 8 m of solid rock around every seal, and none below the last one: the Heartstone is dug, not found
            if (depth > 100 && depth < 856 && nearGate > 8)
            {   // winding tunnels: where two ridged noises are both near zero
                float3 q = p * new float3(.045f, .06f, .045f) + seed * .0007f;
                float a = math.abs(noise.snoise(q)), b = math.abs(noise.snoise(q * 1.3f + 31.7f));
                float worm = math.max(a, b) - .055f;               // <0 inside a tunnel
                d = math.min(d, worm * 9f);
                if (depth > 370 && depth < 480)
                {   // Glowmoss: big open caverns
                    float big = noise.snoise(p * .028f + 11.3f) * .7f + noise.snoise(p * .07f) * .3f;
                    d = math.min(d, (.38f - big) * 7f);
                }
            }
            for (int c = 0; c < caverns.Length; c++)
            {
                float4 cv = caverns[c];
                float3 q = p - cv.xyz;
                float r;
                if (cv.w < 0)
                {   // the Heartpearl's dome: a flat floor 1 m under the centre and a round roof
                    float R = -cv.w;
                    r = q.y > 0 ? math.length(q) - R : math.max(math.length(q.xz) - R, -(q.y + 1));
                    r += noise.snoise(p * .3f) * .4f;
                }
                else
                {   // squashed (wider than tall) with a flat floor so set pieces have somewhere to sit
                    float3 o = q / new float3(1, .62f, 1);
                    r = math.length(o) - cv.w + noise.snoise(p * .35f) * .6f;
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
