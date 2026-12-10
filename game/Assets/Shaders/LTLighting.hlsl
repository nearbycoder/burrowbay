#ifndef LT_LIGHTING_INCLUDED
#define LT_LIGHTING_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
half3 _LT_Sky, _LT_Equator, _LT_Ground; float4 _LT_Fog; half4 _LT_FogColor;

half3 LTAmbient(float3 p, half3 n)
{
    half up = n.y * .5 + .5;
    half3 c = up > .5 ? lerp(_LT_Equator, _LT_Sky, (up - .5) * 2) : lerp(_LT_Ground, _LT_Equator, up * 2);
    return c * lerp(1.0, .72, saturate(-p.y / 22.0));   // deeper levels read a touch dimmer
}
half3 LTFog(half3 c, float3 p)
{
    float d = distance(p, _WorldSpaceCameraPos); float f = 1 - exp(-max(0, d - _LT_Fog.x) * _LT_Fog.y);
    return lerp(c, _LT_FogColor.rgb, f * _LT_FogColor.a);
}
// Bright metal fades toward white the way film does. Without this, gold clips to lemon yellow.
half3 LTRollOff(half3 c, half amount)
{
    half peak = max(c.r, max(c.g, c.b));
    half t = saturate((peak - .55) / (peak + 1.4)) * amount;
    c = lerp(c, half3(1, .74, .40) * peak, t);
    return c * lerp(1, 1 / (1 + max(0, peak - .8) * 1.1), amount);
}
half4 LTShade(float3 posWS, float4 posCS, half3 n, half3 albedo, half metallic, half smooth, half ao, half3 emission, half3 gi, half wrap, half sun = 1)
{
    InputData i = (InputData)0; i.positionWS = posWS; i.positionCS = posCS; i.normalWS = normalize(n); i.viewDirectionWS = GetWorldSpaceNormalizeViewDir(posWS);
    i.shadowCoord = TransformWorldToShadowCoord(posWS); i.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(posCS); i.shadowMask = half4(1,1,1,1); i.bakedGI = gi;
    SurfaceData s = (SurfaceData)0; s.albedo = albedo; s.metallic = metallic; s.smoothness = smooth; s.occlusion = ao; s.emission = emission; s.alpha = 1; s.normalTS = half3(0,0,1);
    half4 c = UniversalFragmentPBR(i, s);
    if (sun != 1) { Light ml = GetMainLight(i.shadowCoord); c.rgb += albedo * (1 - metallic) * ml.color * saturate(dot(i.normalWS, ml.direction)) * ml.shadowAttenuation * (sun - 1) * .96; }
    if (wrap > 0) { Light l = GetMainLight(i.shadowCoord); half w = saturate((dot(i.normalWS, l.direction) + wrap) / (1 + wrap)) - saturate(dot(i.normalWS, l.direction)); c.rgb += albedo * l.color * max(0, w) * .5 * l.shadowAttenuation; }
    c.rgb = LTRollOff(c.rgb, metallic);
    c.rgb = LTFog(c.rgb, posWS); return c;
}
#endif
