Shader "LT/Prop"
{
    Properties
    {
        [MainColor] _Color("Color", Color) = (1,1,1,1)
        _Metallic("Metallic", Range(0,1)) = 0
        _Smooth("Smoothness", Range(0,1)) = .5
        [HDR] _Emission("Emission", Color) = (0,0,0,0)
        [NoScaleOffset] _Bump("Detail Normal", 2D) = "bump" {}
        _BumpAmt("Normal Strength", Float) = .5
        _Tile("Detail Tiling (1/m)", Float) = 1
        _Grunge("Grunge", Range(0,1)) = .35
        _Wear("Edge Wear", Range(0,1)) = .4
        _WearColor("Wear Color", Color) = (1,1,1,1)
        _Vary("Per-part Variation", Range(0,1)) = .1
        _Room("Room lighting", Range(0,1)) = 1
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
        half4 _Color, _Emission, _WearColor; float _Metallic, _Smooth, _BumpAmt, _Tile, _Grunge, _Wear, _Vary, _Room, _Local, _Flash, _Cull, _VM;
        CBUFFER_END
        struct A { float4 pos : POSITION; float3 n : NORMAL; float4 c : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
        float4 Squash(float4 cs) { if (_VM > .5) cs.z = cs.z * .12 + UNITY_NEAR_CLIP_VALUE * cs.w * .88; return cs; }   // keeps held items in front of the money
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
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_ATLAS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "LTLighting.hlsl"
            TEXTURE2D(_Bump); SAMPLER(sampler_Bump); TEXTURE2D(_LT_Grunge); SAMPLER(sampler_LT_Grunge); TEXTURE2D_FLOAT(_PileAO); SAMPLER(sampler_PileAO);
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float4 c : COLOR; float3 lp : TEXCOORD2; float3 ln : TEXCOORD3; UNITY_VERTEX_INPUT_INSTANCE_ID };
            Vy V(A v)
            {
                Vy o; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o); o.ws = TransformObjectToWorld(v.pos.xyz); o.n = TransformObjectToWorldNormal(v.n); o.c = v.c;
                float3 s = float3(length(UNITY_MATRIX_M._m00_m10_m20), length(UNITY_MATRIX_M._m01_m11_m21), length(UNITY_MATRIX_M._m02_m12_m22)); o.lp = v.pos.xyz * s; o.ln = v.n; o.cs = Squash(TransformWorldToHClip(o.ws)); return o;
            }
            half4 F(Vy i, bool ff : SV_IsFrontFace) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 n = normalize(i.n) * (ff ? 1 : -1); bool loc = _Local > .5; float3 p = (loc ? i.lp : i.ws) * _Tile; half3 tn = loc ? normalize(i.ln) : n;
                half3 w = pow(abs(tn), 5); w /= (w.x + w.y + w.z);
                half4 g = SAMPLE_TEXTURE2D(_LT_Grunge, sampler_LT_Grunge, p.zy * .31) * w.x + SAMPLE_TEXTURE2D(_LT_Grunge, sampler_LT_Grunge, p.xz * .31) * w.y + SAMPLE_TEXTURE2D(_LT_Grunge, sampler_LT_Grunge, p.xy * .31) * w.z;
                if (_BumpAmt > 0)
                {
                    float2 ux = p.zy + i.c.b * 3.7, uy = p.xz + i.c.b * 1.3, uz = p.xy + i.c.b * 2.1;
                    half3 bx = UnpackNormalScale(SAMPLE_TEXTURE2D(_Bump, sampler_Bump, ux), _BumpAmt), by = UnpackNormalScale(SAMPLE_TEXTURE2D(_Bump, sampler_Bump, uy), _BumpAmt), bz = UnpackNormalScale(SAMPLE_TEXTURE2D(_Bump, sampler_Bump, uz), _BumpAmt);
                    half3 d = half3(0, bx.y, bx.x) * w.x + half3(by.x, 0, by.y) * w.y + half3(bz.x, bz.y, 0) * w.z; if (loc) d = TransformObjectToWorldDir(d, false); n = normalize(n + d);
                }
                half vao = i.c.r, wear = saturate(i.c.g * 1.4 - .08) * _Wear;
                half3 c = _Color.rgb * (1 + (i.c.b - .5) * _Vary * 2) * lerp(1, lerp(.62, 1.22, g.r) * lerp(.92, 1.06, g.g), _Grunge) * lerp(1, g.a, _Grunge * .7);
                half wm = saturate(wear * smoothstep(.25, .75, g.r * .6 + g.g * .5 + wear * .25)); c = lerp(c, _WearColor.rgb, wm * .75);
                half sm = saturate(_Smooth * lerp(1, lerp(.72, 1.12, g.g) * (1 - g.b * .35), _Grunge)); half big = 1; half3 gi = LTAmbient(i.ws, n);
                if (_Room > .5)
                {   // money bounces green light onto anything near it, and buries contact edges in shadow
                    float2 huv = (i.ws.xz + n.xz * .35 + 32.0) / 64.0; float inside = all(abs(huv - .5) < .498) ? 1 : 0; half4 a = SAMPLE_TEXTURE2D_LOD(_PileAO, sampler_PileAO, saturate(huv), 0);
                    float above = i.ws.y - a.r; half near = exp(-max(0, above) * .42) * a.b * (inside > 0 ? 1 : saturate(1 + (i.ws.z + 32.0) * .25)); gi += half3(.10, .33, .045) * near * (1 - n.y * .55);
                    big = lerp(1, smoothstep(-.12, .75, above), .62 * a.b * inside * saturate(1 - abs(n.y)));
                }
                half ao = vao * big; gi *= lerp(.55 + .45 * ao, 1, 0);
                half4 o = LTShade(i.ws, i.cs, n, c, saturate(_Metallic), sm, ao, _Emission.rgb, gi, 0);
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
