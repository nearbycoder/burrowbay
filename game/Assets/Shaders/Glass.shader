Shader "LT/Glass"
{
    Properties { _Color("Color", Color) = (.6,.9,1,1) _Metallic("m", Float) = 0 _Smooth("s", Float) = 1 [HDR] _Emission("e", Color) = (0,0,0,0) _Alpha("Alpha", Range(0,1)) = .14 _VM("Viewmodel", Float) = 0 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Blend One OneMinusSrcAlpha ZWrite Off Cull Back
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            CBUFFER_START(UnityPerMaterial)
            half4 _Color, _Emission; float _Metallic, _Smooth, _Alpha, _VM;
            CBUFFER_END
            struct A { float3 p : POSITION; float3 n : NORMAL; }; struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; };
            Vy V(A v) { Vy o; o.ws = TransformObjectToWorld(v.p); o.n = TransformObjectToWorldNormal(v.n); o.cs = TransformWorldToHClip(o.ws); if (_VM > .5) o.cs.z = o.cs.z * .12 + UNITY_NEAR_CLIP_VALUE * o.cs.w * .88; return o; }
            half4 F(Vy i) : SV_Target
            {
                half3 n = normalize(i.n), v = GetWorldSpaceNormalizeViewDir(i.ws); half f = pow(1 - saturate(dot(n, v)), 4); half3 r = GlossyEnvironmentReflection(reflect(-v, n), .05, 1); Light l = GetMainLight();
                half s = pow(saturate(dot(n, normalize(l.direction + v))), 220) * 4; half a = saturate(_Alpha + f * .55); return half4(_Color.rgb * a * .45 + r * (.10 + f) + s * l.color, a);
            }
            ENDHLSL
        }
    }
}
