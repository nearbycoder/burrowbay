#ifndef BB_LIGHTING_INCLUDED
#define BB_LIGHTING_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
// Set every frame by World.cs. Sky/Equator/Ground are the surface ambient; Deep is the ambient far underground.
half3 _BB_Sky, _BB_Equator, _BB_Ground, _BB_Deep; float4 _BB_Fog; half4 _BB_FogColor; float4 _BB_Sun; // x: y where sun starts fading, y: fade length
half _BB_Pulse;

// How much open sky a point at height y sees. Zero a dozen metres down the hole.
half BBSky(float3 p) { return saturate(1 + (p.y - _BB_Sun.x) / _BB_Sun.y); }

half3 BBAmbient(float3 p, half3 n)
{
    half up = n.y * .5 + .5;
    half3 c = up > .5 ? lerp(_BB_Equator, _BB_Sky, (up - .5) * 2) : lerp(_BB_Ground, _BB_Equator, up * 2);
    return lerp(_BB_Deep * lerp(.75, 1.1, up), c, BBSky(p));
}
half3 BBFog(half3 c, float3 p)
{
    float d = distance(p, _WorldSpaceCameraPos); float f = 1 - exp(-max(0, d - _BB_Fog.x) * _BB_Fog.y);
    return lerp(c, _BB_FogColor.rgb, saturate(f) * _BB_FogColor.a);
}
half3 BBRollOff(half3 c, half amount)
{
    half peak = max(c.r, max(c.g, c.b));
    half t = saturate((peak - .55) / (peak + 1.4)) * amount;
    c = lerp(c, half3(1, .82, .55) * peak, t);
    return c * lerp(1, 1 / (1 + max(0, peak - .8) * 1.1), amount);
}
half4 BBShade(float3 posWS, float4 posCS, half3 n, half3 albedo, half metallic, half smooth, half ao, half3 emission, half3 gi, half wrap)
{
    InputData i = (InputData)0; i.positionWS = posWS; i.positionCS = posCS; i.normalWS = normalize(n); i.viewDirectionWS = GetWorldSpaceNormalizeViewDir(posWS);
    i.shadowCoord = TransformWorldToShadowCoord(posWS); i.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(posCS); i.shadowMask = half4(1,1,1,1); i.bakedGI = gi;
    SurfaceData s = (SurfaceData)0; s.albedo = albedo; s.metallic = metallic; s.smoothness = smooth; s.occlusion = ao; s.emission = emission; s.alpha = 1; s.normalTS = half3(0,0,1);
    half sky = BBSky(posWS);
    half4 c = UniversalFragmentPBR(i, s);
    // The sun can't reach down the hole: take its share back out below ground.
    Light ml = GetMainLight(i.shadowCoord);
    half nl = saturate(dot(i.normalWS, ml.direction));
    half3 sunPart = albedo * (1 - metallic) * ml.color * nl * ml.shadowAttenuation * ml.distanceAttenuation * (1 - sky) * .97;
    c.rgb = max(0, c.rgb - sunPart);
    if (wrap > 0) { half w = saturate((dot(i.normalWS, ml.direction) + wrap) / (1 + wrap)) - nl; c.rgb += albedo * ml.color * max(0, w) * .5 * ml.shadowAttenuation * sky; }
    c.rgb = BBRollOff(c.rgb, metallic);
    c.rgb = BBFog(c.rgb, posWS); return c;
}
#endif
