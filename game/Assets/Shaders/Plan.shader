Shader "LT/Plan"
{
    Properties { _Centre("Centre", Vector) = (0,0,0,0) _Size("Size", Vector) = (5.4,3.1,0,0) }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D_FLOAT(_PileHeight); TEXTURE2D_FLOAT(_PileAO); SAMPLER(sampler_PileAO); float4 _Centre, _Size, _LT_Player;
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; };
            Vy V(float3 p : POSITION) { Vy o; o.ws = TransformObjectToWorld(p); o.cs = TransformWorldToHClip(o.ws); return o; }
            float Ln(float d, float w) { float f = fwidth(d) + 1e-5; return saturate(1 - (abs(d) - w) / f); }
            static const float3 COL[5] = { float3(.30,.95,.32), float3(.20,.90,.55), float3(.15,.80,.85), float3(.30,.55,1), float3(.75,.45,1) };
            float Floor(float m) { return m <= 8 ? -20 : m <= 14 ? -16 : m <= 20 ? -12 : m <= 26 ? -8 : -4; }
            half4 F(Vy i) : SV_Target
            {
                float2 p = float2(_Centre.x - i.ws.x, i.ws.y - _Centre.y); float3 ink = float3(.35,.75,1); float3 c = float3(.012,.030,.085) * (1 + .5 * frac(sin(dot(floor(p * 90), float2(12.9, 78.2))) * 43758.5) * .4);
                float2 g = abs(frac(p / .2 + .5) - .5) * .2; c += ink * .045 * max(Ln(g.x, .002), Ln(g.y, .002));
                // top-down map on the right
                float2 m = (p - float2(1.30, -.02)) / 1.28; float2 w = m * 32.0;
                if (all(abs(m) < 1.0))
                {
                    float2 uv = float2(w.x * -1, w.y); float4 h = _PileHeight.Load(int3(clamp(int2((uv + 32) * 4), 0, 255), 0)); float e = max(abs(w.x), abs(w.y)); float dep = h.x - h.y; int l = clamp((int)floor(-h.x / 4), 0, 4);
                    c = float3(.02,.04,.10); if (h.z > 0) c = COL[l] * (.16 + .55 * saturate(dep / 9)); c += ink * .28 * (Ln(e - 26, .10) + Ln(e - 20, .10) + Ln(e - 14, .10) + Ln(e - 8, .10)); float2 q = uv - _LT_Player.xz; float d = length(q); c = lerp(c, float3(1,.25,.15) * 2, saturate(Ln(d, 1.1) + Ln(abs(d - 2.2 - sin(_Time.y * 4) * .5), .15) * .7));
                }
                c += ink * .9 * Ln(max(abs(m.x), abs(m.y)) - 1.0, .006);
                // cross-section on the left, sliced through the player
                float2 s = (p - float2(-1.34, .28)) / float2(1.20, 1.20); if (abs(s.x) < 1 && s.y > -1.02 && s.y < .62)
                {
                    float z = s.x * 32, y = s.y * 20.0; float px = clamp(_LT_Player.x, -31, 31); float4 h = _PileHeight.Load(int3(clamp(int2((float2(px, z) + 32) * 4), 0, 255), 0)); float fl = Floor(max(abs(z), abs(px)));
                    if (y < h.x && y > fl && h.z > 0) c = COL[clamp((int)floor(-y / 4), 0, 4)] * .55; else if (y > fl && y < 12) c = float3(.02,.045,.11); c += ink * .8 * Ln(y - fl, .10) + ink * .35 * Ln(y - 12, .08); float2 q = float2(z, y) - _LT_Player.zy - float2(0, 1); c = lerp(c, float3(1,.25,.15) * 2, Ln(length(q), .95));
                }
                float2 fr = abs(p) - float2(2.62, 1.48); c += ink * .5 * Ln(max(fr.x, fr.y), .008); return half4(c * 1.5, 1);
            }
            ENDHLSL
        }
        UsePass "LT/Prop/DepthOnly"
        UsePass "LT/Prop/DepthNormals"
    }
}
