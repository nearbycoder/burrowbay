#ifndef BB_LIGHTING_INCLUDED
#define BB_LIGHTING_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
// Set every frame by World.cs. Sky/Equator/Ground are the surface ambient; Deep is the ambient far underground.
half3 _BB_Sky, _BB_Equator, _BB_Ground, _BB_Deep; float4 _BB_Fog; half4 _BB_FogColor; float4 _BB_Sun; // x: y where sun starts fading, y: fade length
half _BB_Pulse;
float4 _BB_Lamp;                        // the helmet lantern: where it is, and how far it reaches (0 = off)
half4 _BB_LampDir; half3 _BB_LampTint;  // where it points, and its colour times its strength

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
// The lantern's reach. A real light falls off so steeply that a better lantern wouldn't show: past the first metres,
// which the spot light covers, this carries the beam on and fades it evenly to nothing at the lantern's range.
half3 BBLamp(float3 p, half3 n)
{
    float3 to = _BB_Lamp.xyz - p; float d = max(length(to), .01); to /= d;
    half left = saturate(1 - d / max(_BB_Lamp.w, .01));
    half beam = smoothstep(.42, .93, dot(-to, _BB_LampDir.xyz));
    half face = saturate(dot(n, to) * .7 + .3);   // tunnel walls are nearly edge-on: let them catch some of it
    return _BB_LampTint * (left * left * (3 - 2 * left) * beam * face * (d * d / (d * d + 4)));
}
#ifndef BB_SUNLIT
#define BB_SUNLIT 0   // how much of this easing a surface gets in the sun: none, unless its shader asks
#endif
// Down the hole the only light is on your own head, and the rock at arm's length would burn to a flat white.
// Ease the brightest of it down, keeping its colour. What glows by itself is added afterwards.
half3 BBTame(half3 c, half under)
{
    half peak = max(c.r, max(c.g, c.b)), over = max(0, peak - .42);
    return c * lerp(1, (min(peak, .42) + over / (1 + over * 1.5)) / max(peak, .001), under);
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
    SurfaceData s = (SurfaceData)0; s.albedo = albedo; s.metallic = metallic; s.smoothness = smooth; s.occlusion = ao; s.emission = 0; s.alpha = 1; s.normalTS = half3(0,0,1);
    half sky = BBSky(posWS);
    half4 c = UniversalFragmentPBR(i, s);
    // The sun can't reach down the hole: take its share back out below ground.
    Light ml = GetMainLight(i.shadowCoord);
    half nl = saturate(dot(i.normalWS, ml.direction));
    half3 sunPart = albedo * (1 - metallic) * ml.color * nl * ml.shadowAttenuation * ml.distanceAttenuation * (1 - sky) * .97;
    c.rgb = max(0, c.rgb - sunPart);
    if (wrap > 0) { half w = saturate((dot(i.normalWS, ml.direction) + wrap) / (1 + wrap)) - nl; c.rgb += albedo * ml.color * max(0, w) * .5 * ml.shadowAttenuation * sky; }
    c.rgb += albedo * (1 - metallic * .6) * ao * BBLamp(posWS, i.normalWS);
    c.rgb = BBTame(c.rgb, max(BB_SUNLIT, saturate((-posWS.y - .8) * .55))) + emission;
    c.rgb = BBRollOff(c.rgb, metallic);
    c.rgb = BBFog(c.rgb, posWS); return c;
}
#endif
