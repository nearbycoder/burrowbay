Shader "BB/Water"
{
    Properties { _Shallow("Shallow", Color) = (.25,.78,.8,1) _Deep("Deep", Color) = (.04,.28,.45,1) _Foam("Foam", Color) = (1,1,1,1) }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry+10" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "BBLighting.hlsl"
            CBUFFER_START(UnityPerMaterial)
            half4 _Shallow, _Deep, _Foam;
            CBUFFER_END
            struct A { float3 p : POSITION; };
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; };
            float Wave(float2 x, float t)
            {
                return sin(x.x * .21 + t * 1.1) * .16 + sin(x.y * .17 - t * .9 + x.x * .05) * .2 + sin((x.x + x.y) * .53 + t * 2.1) * .05;
            }
            Vy V(A v)
            {
                Vy o; float3 w = TransformObjectToWorld(v.p);
                w.y += Wave(w.xz, _Time.y) * saturate((-18 - w.z) / 24);   // the swell dies down in the shallows
                o.ws = w; o.cs = TransformWorldToHClip(w); return o;
            }
            half4 F(Vy i) : SV_Target
            {
                float t = _Time.y; float2 x = i.ws.xz; float e = .25;
                float3 n = normalize(float3(Wave(x - float2(e, 0), t) - Wave(x + float2(e, 0), t), 2 * e, Wave(x - float2(0, e), t) - Wave(x + float2(0, e), t)));
                // fine ripples
                n.xz += float2(sin(x.y * 2.3 + t * 3.1) + sin(x.x * 3.1 - t * 2.3), cos(x.x * 2.7 + t * 2.6) + cos(x.y * 1.9 - t * 3.4)) * .03;
                n = normalize(n);
                half3 v = GetWorldSpaceNormalizeViewDir(i.ws);
                half fres = pow(1 - saturate(dot(n, v)), 4);
                // shallower near the beach (it meets the sand at z ≈ -27)
                half shallow = saturate((i.ws.z + 70) / 45);
                half3 col = lerp(_Deep.rgb, _Shallow.rgb, shallow);
                Light l = GetMainLight();
                half3 sky = half3(.62, .78, .95);
                // little ripples break the sun's reflection into glitter; far off they'd only shimmer, so they fade there
                float near = saturate(1 - distance(i.ws, _WorldSpaceCameraPos) / 45);
                float3 g = n + float3(sin(x.x * 7.3 + x.y * 4.1 + t * 4.3) + sin(x.x * 11.9 - x.y * 6.7 - t * 5.7), 0, sin(x.y * 8.7 - x.x * 3.3 + t * 5.1) + sin(x.y * 13.1 + x.x * 5.9 - t * 4.7)) * (.055 * near);
                half spec = pow(saturate(dot(normalize(g), normalize(l.direction + v))), 300) * 6;
                half foam = smoothstep(.75, 1, shallow) * smoothstep(.2, .9, sin(i.ws.z * 1.3 + t * 1.6 + sin(i.ws.x * .3) * 2) * .5 + .5);
                half3 c = col * (.45 + .55 * saturate(dot(n, l.direction))) * l.color * .8 + sky * fres * .7 + spec * l.color;
                c = lerp(c, _Foam.rgb, foam * .6);
                return half4(BBFog(c, i.ws), 1);
            }
            ENDHLSL
        }
    }
}
