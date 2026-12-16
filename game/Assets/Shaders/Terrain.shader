Shader "BB/Terrain"
{
    // The carved ground. Every pixel works out which stratum it is in from its depth, then paints that stratum's
    // texture three ways (triplanar) so walls, floors and ceilings all look right without UVs.
    Properties
    {
        [NoScaleOffset] _Albedo("Strata albedo", 2DArray) = "" {}
        [NoScaleOffset] _Normal("Strata normal", 2DArray) = "" {}
        [NoScaleOffset] _Mask("Strata mask (AO, smooth, glow)", 2DArray) = "" {}
        _HasTex("Has textures", Float) = 0
        _Tile("Metres per tile", Float) = 2
        _BumpAmt("Normal strength", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
        float _HasTex, _Tile, _BumpAmt;
        CBUFFER_END
        struct A { float4 pos : POSITION; float3 n : NORMAL; float4 c : COLOR; };
        ENDHLSL
        Pass
        {
            Name "ForwardLit" Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #define BB_SUNLIT .65   // pale sand at noon
            #include "BBLighting.hlsl"
            TEXTURE2D_ARRAY(_Albedo); SAMPLER(sampler_Albedo); TEXTURE2D_ARRAY(_Normal); TEXTURE2D_ARRAY(_Mask);
            // per stratum: base colour, second colour, glow colour (a = glow strength), and the depth where it starts
            float4 _BB_StrataA[12], _BB_StrataB[12], _BB_StrataGlow[12]; float _BB_StrataTop[12]; float _BB_StrataCount;
            float4 _BB_Claim; // x: half width of the diggable lot
            float4 _BB_Aim, _BB_AimSweep, _BB_AimColor; // the next bite: centre and radius, how far it's stretched, its outline
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float4 c : COLOR; };
            float H(float3 p) { return frac(sin(dot(p, float3(12.9898, 78.233, 37.719))) * 43758.5453); }
            float N3(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(lerp(H(i), H(i + float3(1,0,0)), f.x), lerp(H(i + float3(0,1,0)), H(i + float3(1,1,0)), f.x), f.y),
                            lerp(lerp(H(i + float3(0,0,1)), H(i + float3(1,0,1)), f.x), lerp(H(i + float3(0,1,1)), H(i + float3(1,1,1)), f.x), f.y), f.z); }
            float Fbm(float3 p) { return N3(p) * .5 + N3(p * 2.03) * .25 + N3(p * 4.1) * .125 + N3(p * 8.3) * .0625; }
            Vy V(A v) { Vy o; o.ws = TransformObjectToWorld(v.pos.xyz); o.n = TransformObjectToWorldNormal(v.n); o.c = v.c; o.cs = TransformWorldToHClip(o.ws); return o; }

            int Stratum(float depth)
            {
                int s = 0;
                [unroll] for (int k = 1; k < 12; k++) if (k < _BB_StrataCount && depth >= _BB_StrataTop[k]) s = k;
                return s;
            }
            void Sample(int s, float3 p, half3 w, half3 n, out half3 alb, out half3 nrm, out half3 msk)
            {
                if (_HasTex > .5)
                {
                    float2 ux = p.zy / _Tile, uy = p.xz / _Tile, uz = p.xy / _Tile;
                    alb = SAMPLE_TEXTURE2D_ARRAY(_Albedo, sampler_Albedo, ux, s).rgb * w.x + SAMPLE_TEXTURE2D_ARRAY(_Albedo, sampler_Albedo, uy, s).rgb * w.y + SAMPLE_TEXTURE2D_ARRAY(_Albedo, sampler_Albedo, uz, s).rgb * w.z;
                    msk = SAMPLE_TEXTURE2D_ARRAY(_Mask, sampler_Albedo, ux, s).rgb * w.x + SAMPLE_TEXTURE2D_ARRAY(_Mask, sampler_Albedo, uy, s).rgb * w.y + SAMPLE_TEXTURE2D_ARRAY(_Mask, sampler_Albedo, uz, s).rgb * w.z;
                    half3 bx = UnpackNormalScale(SAMPLE_TEXTURE2D_ARRAY(_Normal, sampler_Albedo, ux, s), _BumpAmt), by = UnpackNormalScale(SAMPLE_TEXTURE2D_ARRAY(_Normal, sampler_Albedo, uy, s), _BumpAmt), bz = UnpackNormalScale(SAMPLE_TEXTURE2D_ARRAY(_Normal, sampler_Albedo, uz, s), _BumpAmt);
                    // whiteout blend: swizzle each tangent normal into world space
                    bx = half3(bx.xy + n.zy, abs(bx.z) * n.x); by = half3(by.xy + n.xz, abs(by.z) * n.y); bz = half3(bz.xy + n.xy, abs(bz.z) * n.z);
                    nrm = normalize(bx.zyx * w.x + by.xzy * w.y + bz.xyz * w.z);
                }
                else
                {   // painted from noise until the textures exist
                    float g = Fbm(p * 1.7), band = N3(float3(0, p.y * 3.1, 0) + p.x * .05);
                    alb = lerp(_BB_StrataA[s].rgb, _BB_StrataB[s].rgb, saturate(g * 1.3 - .15 + band * .3));
                    float grit = H(floor(p * 18)); alb *= lerp(.9, 1.08, grit);
                    msk = half3(lerp(.7, 1, g), .25 + g * .2, smoothstep(.72, .8, Fbm(p * 2.6 + 7)));
                    float e = .02; float3 d = float3(Fbm((p + float3(e,0,0)) * 3.3) - Fbm((p - float3(e,0,0)) * 3.3), Fbm((p + float3(0,e,0)) * 3.3) - Fbm((p - float3(0,e,0)) * 3.3), Fbm((p + float3(0,0,e)) * 3.3) - Fbm((p - float3(0,0,e)) * 3.3));
                    nrm = normalize(n - d * 6 * _BumpAmt);
                }
            }
            half4 F(Vy i) : SV_Target
            {
                half3 n = normalize(i.n);
                half3 w = pow(abs(n), 4); w /= (w.x + w.y + w.z);
                float3 p = i.ws;
                // wobbly boundaries between strata
                float depth = -p.y + (N3(p * .35) - .5) * 3 + (N3(p * 1.7) - .5) * .8;
                int s = Stratum(depth);
                bool bedrock = max(abs(p.x), abs(p.z)) > _BB_Claim.x + .02 && p.y < -.6 && i.c.g < .5;   // green marks the beach, which runs on into the sea
                half3 alb, nrm, msk; Sample(s, p, w, n, alb, nrm, msk);
                // blend into the next stratum over the last metre so bands read as layers, not lines
                int s2 = Stratum(depth + 1.2);
                if (s2 != s) { half3 a2, n2, m2; Sample(s2, p, w, n, a2, n2, m2); half t = saturate((depth - (_BB_StrataTop[s2] - 1.2)) / 1.2); alb = lerp(alb, a2, t * .5); }
                if (bedrock) { if (_HasTex > .5) Sample(11, p, w, n, alb, nrm, msk); else { alb = lerp(half3(.16, .18, .24), half3(.24, .26, .32), N3(p * 2)); msk = half3(.8, .3, 0); } }
                if (i.c.g > .5)
                {   // open sand: broad light and dark patches so the ripples don't repeat to the horizon, and wet by the water
                    alb *= lerp(.9, 1.08, N3(p * .13)) * lerp(1, .6, i.c.b);
                    msk.g = lerp(msk.g, .58, i.c.b);
                }
                half ao = msk.r * lerp(.55, 1, i.c.r);
                half3 glow = _BB_StrataGlow[s].rgb * _BB_StrataGlow[s].a * msk.b * (1 + _BB_Pulse * .5) * (bedrock ? 0 : 1);
                half3 gi = BBAmbient(p, nrm) * ao;
                half4 o = BBShade(p, i.cs, nrm, alb, 0, min(msk.g, .58), ao, glow, gi, .15);   // polished rock shines, but a lamp in it mustn't burn white
                if (_BB_AimColor.a > 0)
                {   // a thin line where the next bite would stop, over a faint wash of what it would take
                    float3 q = p - _BB_Aim.xyz; float l = dot(_BB_AimSweep.xyz, _BB_AimSweep.xyz);
                    if (l > 0) q -= _BB_AimSweep.xyz * saturate(dot(q, _BB_AimSweep.xyz) / l);
                    float d = length(q) - _BB_Aim.w, aa = max(fwidth(d), .004);
                    half ring = 1 - smoothstep(aa * .8, aa * 2.2 + .006, abs(d + .012));
                    ring *= smoothstep(.08, .3, 1 - abs(dot(q / max(length(q), .01), n)));   // only where the bite cuts across the rock: a bowl it has just left lies along it all over
                    half wash = saturate(-d * 40) * (.05 + .05 * saturate(1 + d / max(_BB_Aim.w * .35, .05)));
                    half lum = dot(o.rgb, half3(.2126, .7152, .0722));
                    o.rgb = lerp(o.rgb, _BB_AimColor.rgb * max(.32, lum * 1.5), saturate(ring * .62 + wash) * _BB_AimColor.a);
                }
                return o;
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" } ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection, _LightPosition;
            float4 V(A v) : SV_POSITION
            {
                float3 p = TransformObjectToWorld(v.pos.xyz), n = TransformObjectToWorldNormal(v.n);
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
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            float4 V(A v) : SV_POSITION { return TransformObjectToHClip(v.pos.xyz); }
            half4 F(float4 c : SV_POSITION) : SV_Target { return c.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            struct Vy { float4 cs : SV_POSITION; float3 n : TEXCOORD0; };
            Vy V(A v) { Vy o; o.n = TransformObjectToWorldNormal(v.n); o.cs = TransformObjectToHClip(v.pos.xyz); return o; }
            half4 F(Vy i) : SV_Target { return half4(NormalizeNormalPerPixel(i.n), 0); }
            ENDHLSL
        }
    }
}
