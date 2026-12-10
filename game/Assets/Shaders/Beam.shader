Shader "LT/Beam"
{
    Properties { [HDR] _Color("Color", Color) = (1,.8,.3,1) _Power("Edge", Float) = 2.2 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+5" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Blend One One ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            half4 _Color; float _Power;
            struct A { float3 p : POSITION; float3 n : NORMAL; }; struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float h : TEXCOORD2; float3 o : TEXCOORD3; };
            Vy V(A v) { Vy o; o.ws = TransformObjectToWorld(v.p); o.n = TransformObjectToWorldNormal(v.n); o.h = v.p.y * .5 + .5; o.o = v.p; o.cs = TransformWorldToHClip(o.ws); return o; }
            half4 F(Vy i) : SV_Target
            {
                float3 vd = GetWorldSpaceNormalizeViewDir(i.ws); vd.y = 0; float f = pow(saturate(abs(dot(normalize(vd + 1e-5), normalize(i.n)))), _Power);
                float an = atan2(i.o.x, i.o.z); float ray = .72 + .28 * sin(an * 5 + _Time.y * 1.3) * sin(an * 3 - _Time.y * .9); float v = pow(saturate(1 - i.h), 1.6) * smoothstep(0, .02, i.h);
                float nr = saturate((distance(i.ws, _WorldSpaceCameraPos) - .6) * .5); return half4(_Color.rgb * (f * v * ray * _Color.a * nr), 0);
            }
            ENDHLSL
        }
    }
}
