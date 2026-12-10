// Works out where every visible bundle lies, and how the pile shades itself.
// Both passes run only when the pile changes. They are ordinary pixel shaders, so they work in a browser too.
Shader "Hidden/LT/PilePose"
{
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
        #include "Assets/Shaders/LTPile.hlsl"
        TEXTURE2D_FLOAT(_Height);   // x surface, y floor, z bundles, w generation
        float4 Cell(float2 c) { return LOAD_TEXTURE2D_LOD(_Height, int2(clamp(c, 0, 255) + .25), 0); }   // float on purpose: some browsers mangle signed whole numbers here
        float4 V(float4 p : POSITION) : SV_POSITION { return float4(p.xy, .5, 1); }
        ENDHLSL

        Pass // 0: one texel per bundle, six sheets of 256 x 256
        {
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            float4 _Gold[32]; int _GoldCount; float _AllGold;
            static const float CELL = .25, HALF_W = 32.0, TH = .058;
            static const float K = 6;

            float Near(float2 c, float self, float4 me)
            {
                float4 t = Cell(c); float r = t.x;
                if (t.z <= 0) r = (t.x > self + .3) ? self : max(t.x, min(self, me.y));
                return r;
            }
            struct Pose { float4 pos : SV_Target0; float4 rot : SV_Target1; };

            Pose F(float4 sp : SV_POSITION)
            {
                float2 px = floor(sp.xy), sheet = floor(px / 256), id = px - sheet * 256; float i = sheet.x + sheet.y * 3;
                Pose o; o.pos = float4(0, 0, 0, -1); o.rot = float4(0, 0, 0, 1);
                float4 me = Cell(id); if (me.z <= 0) return o;

                uint s = CHash((uint)id.x + (uint)id.y * 256u + (uint)i * 65536u + 77u);
                float phase = H01(s), depth = me.x - me.y, need = i * TH * .42;
                if (i > 0 && depth < need * (.4 + phase)) return o;

                // Which layer of the pile is this site showing?
                float2 cp = (id + .5) * CELL - HALF_W;
                float2 base = float2(frac(.5 + i * .7548777), frac(.5 + i * .5698403));
                float jx = H01(s), jz = H01(s);
                float2 off = (base - .5) * CELL * 1.15 + (float2(jx, jz) - .5) * .1, xz = cp + off, g = off / CELL;
                float2 d = float2(g.x >= 0 ? 1.0 : -1.0, g.y >= 0 ? 1.0 : -1.0); g = abs(g);
                float h0 = me.x, hx = Near(id + float2(d.x, 0), h0, me), hy = Near(id + float2(0, d.y), h0, me), hxy = Near(id + d, h0, me);
                float h = lerp(lerp(h0, hx, g.x), lerp(hy, hxy, g.x), g.y);
                float layer = floor((h - phase * TH) / TH), y = (layer + phase) * TH;
                uint gen = (uint)floor((me.w + K - i + .25) / K);
                uint ls = CHash(s ^ ((uint)(layer + 4096.0) * 2654435761u) ^ (gen * 40503u));

                float yaw = H01(ls) * 6.2831853, t1 = H01(ls), t2 = H01(ls), ox = H01(ls), oz = H01(ls);
                xz += (float2(ox, oz) - .5) * .09;
                float3 n = normalize(float3((h0 - hx) * d.x, CELL, (h0 - hy) * d.y));
                float lie = saturate(depth / .16);     // a lone bundle lies flat on the floor
                float tilt = t1 * t1 * .62 * lie, ta = t2 * 6.2831853;
                float4 q = QMul(QUp(normalize(lerp(float3(0, 1, 0), n, lie))), QMul(QAxis(float3(cos(ta), 0, sin(ta)), tilt), QAxis(float3(0, 1, 0), yaw)));
                float3 pos = float3(xz.x, max(y, me.y + .012) + .012, xz.y);

                float gj = H01(ls) * .5; bool gold = _AllGold > .5;
                for (int j = 0; j < 32; j++)
                {
                    if (j >= _GoldCount) break;
                    float3 gd = pos - _Gold[j].xyz; gd.y *= 1.6;
                    if (dot(gd, gd) < _Gold[j].w * _Gold[j].w * (.62 + gj)) gold = true;
                }
                uint note = (uint)clamp(floor(-(pos.y - .05 + (H01(ls) - .5) * .25) / 4.0), 0, 4);
                uint size = (uint)(saturate(.44 + .16 * H01(ls) + (1 - n.y) * 1.1 * lie) * 63);   // bigger on steep faces, to close the gaps
                o.pos = float4(pos, (float)(note | (gold ? 8u : 0u) | (size << 4) | ((ls & 0xfffu) << 10)));
                o.rot = q; return o;
            }
            ENDHLSL
        }

        Pass // 1: r surface height, g shade from surrounding dunes and walls, b has money, a sunlight
        {
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            float3 _SunDir;
            float Smooth(float2 c)
            {
                c = clamp(c, 0, 254.9); float2 i = floor(c), f = c - i;
                return lerp(lerp(Cell(i).x, Cell(i + float2(1, 0)).x, f.x), lerp(Cell(i + float2(0, 1)).x, Cell(i + float2(1, 1)).x, f.x), f.y);
            }
            float4 F(float4 sp : SV_POSITION) : SV_Target
            {
                float2 id = floor(sp.xy); float4 me = Cell(id); float h = me.x, occ = 0;
                for (int d = 0; d < 12; d++)
                {
                    float s, c, m = 0; sincos(d * .5235988, s, c);
                    for (int k = 1; k <= 5; k++)
                    {
                        float r = k * k * .9 + 1;
                        m = max(m, (Cell(id + round(float2(c, s) * r)).x - h) / (r * .25));
                    }
                    occ += m / sqrt(1 + m * m);
                }
                occ /= 12;
                // Smoothed dune normal, then a soft shadow marched toward the main light.
                float2 c0 = id; const float e = 2.5;
                float3 n = normalize(float3(Smooth(c0 - float2(e, 0)) - Smooth(c0 + float2(e, 0)), e * .5, Smooth(c0 - float2(0, e)) - Smooth(c0 + float2(0, e))));
                float nl = saturate(dot(n, _SunDir)) / max(.2, _SunDir.y), sh = 1; float2 dir = _SunDir.xz / .25;
                for (int j = 1; j < 40; j++)
                {
                    float t = .22 * j * (1 + j * .035); float2 q = c0 + dir * t;
                    if (any(q < 0) || any(q > 255)) break;
                    sh = min(sh, saturate(.5 + (h + .12 + _SunDir.y * t - Smooth(q)) * 2.2 / t));
                }
                return float4(h, saturate(1 - occ * .95), me.z > 0 ? 1 : 0, nl * lerp(.22, 1, sh * sh * (3 - 2 * sh)));
            }
            ENDHLSL
        }
    }
}
