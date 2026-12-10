Shader "BB/Prop"
{
    Properties
    {
        [MainColor] _Color("Color", Color) = (1,1,1,1)
        _Metallic("Metallic", Range(0,1)) = 0
        _Smooth("Smoothness", Range(0,1)) = .5
        [HDR] _Emission("Emission", Color) = (0,0,0,0)
                _Tile("Detail Tiling (1/m)", Float) = 1
        _Grunge("Grunge", Range(0,1)) = .25
        _Wear("Edge Wear", Range(0,1)) = .4
        _WearColor("Wear Color", Color) = (1,1,1,1)
        _Vary("Per-part Variation", Range(0,1)) = .1
        _Local("Object-space detail", Range(0,1)) = 0
        _Flash("Flash", Range(0,1)) = 0
        _VM("Viewmodel", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _Color, _Emission, _WearColor; float _Metallic, _Smooth, _Tile, _Grunge, _Wear, _Vary, _Local, _Flash, _Cull, _VM;
        CBUFFER_END
        struct A { float4 pos : POSITION; float3 n : NORMAL; float4 c : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
        float4 Squash(float4 cs) { if (_VM > .5) cs.z = cs.z * .12 + UNITY_NEAR_CLIP_VALUE * cs.w * .88; return cs; }   // keeps the held tool in front of the walls
        ENDHLSL
        Pass
        {
            Name "ForwardLit" Tags { "LightMode"="UniversalForward" }
            Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "BBLighting.hlsl"
            UNITY_INSTANCING_BUFFER_START(Props)
                UNITY_DEFINE_INSTANCED_PROP(half4, _Tint)
            UNITY_INSTANCING_BUFFER_END(Props)
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float4 c : COLOR; float3 lp : TEXCOORD2; UNITY_VERTEX_INPUT_INSTANCE_ID };
            float H(float3 p) { return frac(sin(dot(p, float3(12.9898, 78.233, 37.719))) * 43758.5453); }
            float N3(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(lerp(H(i), H(i + float3(1,0,0)), f.x), lerp(H(i + float3(0,1,0)), H(i + float3(1,1,0)), f.x), f.y),
                            lerp(lerp(H(i + float3(0,0,1)), H(i + float3(1,0,1)), f.x), lerp(H(i + float3(0,1,1)), H(i + float3(1,1,1)), f.x), f.y), f.z); }
            Vy V(A v)
            {
                Vy o; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o); o.ws = TransformObjectToWorld(v.pos.xyz); o.n = TransformObjectToWorldNormal(v.n); o.c = v.c;
                o.lp = v.pos.xyz; o.cs = Squash(TransformWorldToHClip(o.ws)); return o;
            }
            half4 F(Vy i, bool ff : SV_IsFrontFace) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half4 tint = UNITY_ACCESS_INSTANCED_PROP(Props, _Tint);
                half3 n = normalize(i.n) * (ff ? 1 : -1);
                float3 p = (_Local > .5 ? i.lp : i.ws) * _Tile;
                half g = N3(p * 3.1) * .6 + N3(p * 9.7) * .4;
                half vao = i.c.r, wear = saturate(i.c.g * 1.4 - .08) * _Wear;
                half3 c = _Color.rgb * (1 + (i.c.b - .5) * _Vary * 2) * lerp(1, lerp(.84, 1.1, g), _Grunge);
                c = lerp(c, _WearColor.rgb, saturate(wear * smoothstep(.3, .7, g + wear * .3)) * .6);
                if (tint.a > 0) c = lerp(c, tint.rgb, tint.a);
                half sm = saturate(_Smooth * lerp(1, lerp(.8, 1.08, g), _Grunge));
                half3 gi = BBAmbient(i.ws, n) * (.55 + .45 * vao);
                half4 o = BBShade(i.ws, i.cs, n, c, saturate(_Metallic), sm, vao, _Emission.rgb * (1 + _BB_Pulse * step(.01, _Emission.a)), gi, .25);
                o.rgb = lerp(o.rgb, half3(1, 1, 1), _Flash); return o;
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" } ZWrite On ZTest LEqual ColorMask 0 Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection, _LightPosition;
            float4 V(A v) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(v); float3 p = TransformObjectToWorld(v.pos.xyz), n = TransformObjectToWorldNormal(v.n);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                float3 l = normalize(_LightPosition - p);
                #else
                float3 l = _LightDirection;
                #endif
                return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(p, n, l)));
            }
            half4 F() : SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            float4 V(A v) : SV_POSITION { UNITY_SETUP_INSTANCE_ID(v); return Squash(TransformObjectToHClip(v.pos.xyz)); }
            half4 F(float4 c : SV_POSITION) : SV_Target { return c.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" } Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            struct Vy { float4 cs : SV_POSITION; float3 n : TEXCOORD0; };
            Vy V(A v) { Vy o; UNITY_SETUP_INSTANCE_ID(v); o.n = TransformObjectToWorldNormal(v.n); o.cs = Squash(TransformObjectToHClip(v.pos.xyz)); return o; }
            half4 F(Vy i) : SV_Target { return half4(NormalizeNormalPerPixel(i.n), 0); }
            ENDHLSL
        }
        Pass
        {
            Name "MotionVectors" Tags { "LightMode"="MotionVectors" } ColorMask RG Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            struct M { float3 pos : POSITION; float3 old : TEXCOORD4; }; struct Vy { float4 cs : SV_POSITION; float4 now : TEXCOORD0; float4 was : TEXCOORD1; };
            Vy V(M v)
            {
                Vy o; o.cs = TransformObjectToHClip(v.pos); if (_VM > .5) o.cs.z = o.cs.z * .12 + UNITY_NEAR_CLIP_VALUE * o.cs.w * .88; o.now = mul(_NonJitteredViewProjMatrix, mul(UNITY_MATRIX_M, float4(v.pos, 1)));
                o.was = mul(_PrevViewProjMatrix, mul(UNITY_PREV_MATRIX_M, float4(unity_MotionVectorsParams.x == 1 ? v.old : v.pos, 1))); return o;
            }
            half4 F(Vy i) : SV_Target
            {
                if (unity_MotionVectorsParams.y == 0) return 0; float2 d = i.now.xy / i.now.w - i.was.xy / i.was.w;
                #if UNITY_UV_STARTS_AT_TOP
                d.y = -d.y;
                #endif
                return half4(d * .5, 0, 0);
            }
            ENDHLSL
        }
    }
}
