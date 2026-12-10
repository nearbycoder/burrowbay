Shader "LT/Bundle"
{
    Properties { _Atlas("Atlas", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "LTPile.hlsl"
        TEXTURE2D_FLOAT(_PosePos); TEXTURE2D_FLOAT(_PoseRot); TEXTURE2D_FLOAT(_Patches);
        float4 _Band;   // where this draw's patches start, bundles per cell (0 = loose bundles in the air), extra size
        TEXTURE2D(_Atlas); SAMPLER(sampler_Atlas);
        float _Solo;   // 1 = regular renderer (held bundles), instance data comes from material
        float4 _SoloStyle; // denom, gold
        struct A { float3 pos : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; uint iid : SV_InstanceID; };
        float4 VMz(float4 cs)
        {
            #if defined(_SOLO_ON)
            if (_SoloStyle.z > .5) cs.z = cs.z * .12 + UNITY_NEAR_CLIP_VALUE * cs.w * .88;
            #endif
            return cs;
        }
        int2 Texel(uint id)
        {
            uint k = (uint)_Band.y; if (k == 0u) return int2(id & 63u, id >> 6);
            uint cell = id / k, site = id - cell * k, at = (uint)_Band.x + (cell >> 6); cell &= 63u;
            uint tile = (uint)LOAD_TEXTURE2D_LOD(_Patches, int2(at & 63u, at >> 6), 0).r;
            return int2((tile & 31u) * 8u + (cell & 7u) + (site % 3u) * 256u, (tile >> 5) * 8u + (cell >> 3) + (site / 3u) * 256u);
        }
        void Place(A v, out float3 p, out float3 n, out uint seed)
        {
            #if defined(_SOLO_ON)
            p = TransformObjectToWorld(v.pos); n = TransformObjectToWorldNormal(v.n); seed = (uint)_SoloStyle.x | (_SoloStyle.y > .5 ? 8u : 0u) | (123u << 10);
            #else
            int2 t = Texel(v.iid); float4 a = LOAD_TEXTURE2D_LOD(_PosePos, t, 0); seed = 0u; p = 0; n = float3(0, 1, 0);
            if (a.w >= 0)
            {
                float4 q = LOAD_TEXTURE2D_LOD(_PoseRot, t, 0); seed = (uint)a.w; float size = (.5 + ((seed >> 4) & 63u) / 63.0) * _Band.z;
                p = a.xyz + QRot(q, v.pos * size); n = QRot(q, v.n);
            }
            #endif
        }
        ENDHLSL
        Pass
        {
            Name "ForwardLit" Tags { "LightMode"="UniversalForward" }
            Cull Back
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_local _ _SOLO_ON
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "LTLighting.hlsl"
            TEXTURE2D_FLOAT(_PileAO); SAMPLER(sampler_PileAO); float _Pulse;
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; nointerpolation uint seed : TEXCOORD3; };
            Vy V(A v) { Vy o; float3 p, n; Place(v, p, n, o.seed); o.ws = p; o.n = n; o.uv = v.uv; o.cs = VMz(TransformWorldToHClip(p)); return o; }
            static const half3 INK[5]   = { half3(.010,.105,.018), half3(.006,.115,.040), half3(.004,.095,.070), half3(.010,.070,.100), half3(.050,.030,.120) };
            static const half3 PAPER[5] = { half3(.170,.470,.070), half3(.105,.450,.105), half3(.080,.400,.200), half3(.095,.340,.330), half3(.300,.235,.500) };
            static const half3 BAND[5]  = { half3(.86,.76,.52), half3(.95,.60,.09), half3(.10,.42,.75), half3(.88,.10,.075), half3(.97,.66,.12) };
            half4 F(Vy i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_Atlas, sampler_Atlas, i.uv); uint dn = i.seed & 7u; bool gold = (i.seed & 8u) != 0; uint rs = i.seed >> 10; half rnd = frac(rs * .0137), rnd2 = frac(rs * .0071);
                half r = t.r; half3 ink = INK[dn], paper = PAPER[dn]; half metal = 0, sm = .34;
                if (gold) { ink = half3(.20,.055,.004); paper = half3(.92,.50,.06); metal = .45; sm = .62; }
                half3 c = lerp(ink, paper, smoothstep(.05, .95, r)); c *= lerp(.80, 1.16, rnd); c = lerp(c, c.grb * half3(1.0,1.0,.8), (rnd2 - .5) * .10);
                half3 bc = gold ? half3(.85,.10,.07) : BAND[dn]; c = lerp(c, bc * lerp(.28, 1.08, r), t.g); sm = lerp(sm, .48, t.g); metal *= 1 - t.g;
                half3 n = normalize(i.n); half ao = 1, sun = 1;
                #if !defined(_SOLO_ON)
                float2 huv = (i.ws.xz + 32.0) / 64.0;
                if (all(abs(huv - .5) < .5)) { half4 a = SAMPLE_TEXTURE2D_LOD(_PileAO, sampler_PileAO, huv, 0); half buried = saturate((a.r - i.ws.y) / .085); ao = lerp(.34, 1, a.g) * lerp(1, .30, buried * buried); sun = lerp(1, a.a, .80); ao *= lerp(.84, 1, saturate(a.a)); }
                #endif
                half3 gi = LTAmbient(i.ws, n) * lerp(half3(.55,.85,.5), 1, ao);
                half4 o = LTShade(i.ws, i.cs, n, c, metal, sm, ao, 0, gi, .35, sun);
                return o;
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_local _ _SOLO_ON
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            float4 V(A v) : SV_POSITION { float3 p, n; uint s; Place(v, p, n, s); float4 c = TransformWorldToHClip(ApplyShadowBias(p, n, _LightDirection)); return ApplyShadowClamping(c); }
            half4 F() : SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_local _ _SOLO_ON
            float4 V(A v) : SV_POSITION { float3 p, n; uint s; Place(v, p, n, s); return VMz(TransformWorldToHClip(p)); }
            half4 F(float4 c : SV_POSITION) : SV_Target { return c.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" }
            ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_local _ _SOLO_ON
            struct Vy { float4 cs : SV_POSITION; float3 n : TEXCOORD0; };
            Vy V(A v) { Vy o; float3 p; uint s; Place(v, p, o.n, s); o.cs = VMz(TransformWorldToHClip(p)); return o; }
            half4 F(Vy i) : SV_Target { return half4(NormalizeNormalPerPixel(i.n), 0); }
            ENDHLSL
        }
        Pass
        {
            Name "MotionVectors" Tags { "LightMode"="MotionVectors" } ColorMask RG
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_local _ _SOLO_ON
            struct M { float3 pos : POSITION; float3 old : TEXCOORD4; }; struct Vy { float4 cs : SV_POSITION; float4 now : TEXCOORD0; float4 was : TEXCOORD1; };
            Vy V(M v)
            {
                Vy o; o.cs = TransformObjectToHClip(v.pos); o.cs = VMz(o.cs); o.now = mul(_NonJitteredViewProjMatrix, mul(UNITY_MATRIX_M, float4(v.pos, 1)));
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
