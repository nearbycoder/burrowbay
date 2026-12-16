Shader "BB/Glint"
{
    // Light that shows through rock: ore picked out by the lantern. Also the Thermal Lance's beam (with an ordinary depth test).
    Properties
    {
        [HDR] _Color("Color", Color) = (1,1,1,1)
        _Range("Fades out over (m)", Float) = 0
        _Rim("Edge", Float) = 1.6
        _Fill("Middle", Range(0,1)) = .22
        [Enum(UnityEngine.Rendering.CompareFunction)] _ZTest("Depth test", Float) = 5
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+20" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Blend One One ZWrite Off ZTest [_ZTest] Cull Back
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            half4 _Color; float _Range, _Rim, _ZTest; half _Fill;
            CBUFFER_END
            struct A { float4 p : POSITION; float3 n : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; half fade : TEXCOORD2; };
            Vy V(A v)
            {
                Vy o; UNITY_SETUP_INSTANCE_ID(v);
                o.ws = TransformObjectToWorld(v.p.xyz); o.n = TransformObjectToWorldNormal(v.n); o.cs = TransformWorldToHClip(o.ws);
                float d = distance(TransformObjectToWorld(float3(0, 0, 0)), _WorldSpaceCameraPos);
                o.fade = _Range > 0 ? saturate((_Range - d) * 1.5) * saturate(1.35 - d / _Range) : 1;
                return o;
            }
            half4 F(Vy i) : SV_Target
            {
                half f = 1 - saturate(abs(dot(GetWorldSpaceNormalizeViewDir(i.ws), normalize(i.n))));
                half pulse = _Range > 0 ? .8 + .2 * sin(_Time.y * 3.2 + i.ws.x * 2 + i.ws.z * 2) : 1;
                return half4(_Color.rgb * (_Fill + pow(f, _Rim)) * i.fade * pulse * _Color.a, 0);
            }
            ENDHLSL
        }
    }
}
