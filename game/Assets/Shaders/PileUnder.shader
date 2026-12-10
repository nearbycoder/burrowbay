Shader "LT/PileUnder"
{
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+10" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        TEXTURE2D_FLOAT(_PileHeight); TEXTURE2D_FLOAT(_PileAO); float _LT_AllGold;
        struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float4 d : TEXCOORD1; };
        Vy Vt(float3 p)
        {
            int2 c = clamp(int2(floor((p.xz + 32.0) / .25)), 0, 255); float4 a = LOAD_TEXTURE2D_LOD(_PileHeight, c, 0), b = LOAD_TEXTURE2D_LOD(_PileHeight, max(c - int2(1,0), 0), 0), e = LOAD_TEXTURE2D_LOD(_PileHeight, max(c - int2(0,1), 0), 0), f = LOAD_TEXTURE2D_LOD(_PileHeight, max(c - 1, 0), 0);
            float mn = min(min(a.x, b.x), min(e.x, f.x)), av = (a.x + b.x + e.x + f.x) * .25; float h = (av - mn > .5) ? mn : av; float cnt = min(min(a.z, b.z), min(e.z, f.z));
            float depth = min(min(a.x - a.y, b.x - b.y), min(e.x - e.y, f.x - f.y));
            Vy o; o.ws = float3(p.x, h - .052, p.z); o.d = float4(cnt, depth, 0, 0); o.cs = TransformWorldToHClip(o.ws); return o;
        }
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "LTLighting.hlsl"
            Vy V(float3 p : POSITION) { return Vt(p); }
            half4 F(Vy i) : SV_Target { clip(i.d.y - .075); half3 n = normalize(cross(ddy(i.ws), ddx(i.ws))); n *= sign(n.y); const half3 U[5] = { half3(.018,.075,.014), half3(.020,.074,.030), half3(.012,.066,.058), half3(.016,.042,.085), half3(.050,.024,.085) };
                half3 c = lerp(U[(int)clamp(floor(-i.ws.y / 4), 0, 4)], half3(.12,.050,.005), _LT_AllGold); float4 a = _PileAO.SampleLevel(sampler_LinearClamp, (i.ws.xz + 32) / 64, 0); half sh = lerp(.30, 1, a.g) * lerp(.55, 1, a.a);
                return half4(LTFog(c * (LTAmbient(i.ws, n) + .3) * sh, i.ws), 1); }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            Vy V(float3 p : POSITION) { return Vt(p); }
            half4 F(Vy i) : SV_Target { clip(i.d.y - .075); return i.cs.z; }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            Vy V(float3 p : POSITION) { return Vt(p); }
            half4 F(Vy i) : SV_Target { clip(i.d.y - .075); half3 n = normalize(cross(ddy(i.ws), ddx(i.ws))); return half4(n * sign(n.y), 0); }
            ENDHLSL
        }
    }
}
