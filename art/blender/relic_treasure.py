"""Relics, set 12 — Treasure (rare, deep): proper glittering loot. Gold, enamel and gems with a little sparkle."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('jeweled_egg', view=(24, 14))
def jeweled_egg():
    """An enamelled jewelled egg: royal-blue shell caged in gold bands, rubies and diamonds, a crown finial, on a gold tripod."""
    prof = [(0, 0)] + [(.062*math.sin(math.pi*t)*(1-.14*(2*t-1)), .17*(1-math.cos(math.pi*t))/2) for t in [i/14 for i in range(1, 14)]] + [(0, .17)]
    egg = lat(prof, 'Relic_EggEnamel', (0, 0, .05), n=28, angle=60)
    rz = lambda z: .062*math.sin(math.pi*math.acos(1-2*z/.17)/math.pi)*(1-.14*(2*math.acos(1-2*z/.17)/math.pi-1))
    P = [egg]
    for z in (.05, .085, .12): P.append(ring_(rz(z)+.001, .0035, 'Gold', (0, 0, z+.05), n=28, k=5))
    for i in range(6):   # meridian bands
        a = 2*math.pi*i/6; pts = [(rz(z)*math.cos(a)*1.02, rz(z)*math.sin(a)*1.02, z+.05) for z in [.012+k*.0135 for k in range(12)]]
        P.append(pipe(pts, .0028, 'Gold', 5, sm=0))
    for i in range(6):
        a = 2*math.pi*(i+.5)/6
        for z, m in ((.068, 'Relic_Ruby'), (.102, 'Relic_Diamond')):
            r = rz(z); P.append(gem(.0075, .004, .003, m, (r*math.cos(a), r*math.sin(a), z+.05), (0, 90, math.degrees(a)), n=8))
    P += [lat([(0, .218), (.012, .218), (.016, .228), (.01, .236), (0, .238)], 'Gold', n=14), gem(.008, .005, .004, 'Relic_Ruby', (0, 0, .244), n=8)]
    for i in range(3):
        a = 2*math.pi*i/3; P.append(pipe([(.01*math.cos(a), .01*math.sin(a), .05), (.035*math.cos(a), .035*math.sin(a), .02), (.04*math.cos(a), .04*math.sin(a), .0)], .0045, 'Gold', 6, sm=2))
        P.append(ball(.007, 'Gold', (.04*math.cos(a), .04*math.sin(a), .0), u=8, v=5))
    P += [lat([(0, .04), (.02, .042), (.016, .05), (0, .052)], 'Gold', n=14)]
    return P

@relic('ruby_ring', view=(26, 18))
def ruby_ring():
    """A chunky gold ring with a big faceted ruby in a six-claw crown setting, little diamonds on the shoulders."""
    P = [ring_(.06, .011, 'Gold', (0, 0, 0), (90, 0, 0), n=40, k=10, scale=(1, 1, 1))]
    P[0].data.transform(Matrix.Diagonal((1, .75, 1, 1)))
    P += [lat([(0, .055), (.022, .055), (.026, .065), (.03, .075), (0, .075)], 'Gold', n=12)]
    P += [gem(.034, .022, .03, 'Relic_Ruby', (0, 0, .1), n=10)]
    for i in range(6):
        a = 2*math.pi*i/6; P.append(pipe([(.024*math.cos(a), .024*math.sin(a), .072), (.036*math.cos(a), .036*math.sin(a), .1), (.03*math.cos(a), .03*math.sin(a), .11)], .0035, 'Gold', 5, sm=2))
    for s in (-1, 1): P += [gem(.007, .004, .003, 'Relic_Diamond', (s*.035, -.006, .052), (0, s*-40, 0), n=8)]
    return P

@relic('golden_idol', view=(28, 14))
def golden_idol():
    """A solid-gold crab idol on a stepped plinth: claws raised to the heavens, emerald eyes, carved shell pattern."""
    body = organic([('ell', (0, 0, .07), (.065, .05, .035)), ('ell', (0, -.01, .09), (.045, .035, .025))], 'Gold', res=.0035, tris=700)
    P = [body]
    for k in range(3): P.append(ring_(.045-.012*k, .003, 'Relic_GoldTrim', (0, -.005, .1+.004*k), (-10, 0, 0), n=20, k=4, scale=(1, .8, 1)))
    for s in (-1, 1):
        P += [cyl('es', .005, .03, 'Gold', (s*.02, -.035, .11), bv=0, n=8), gem(.009, .005, .004, 'Relic_Emerald', (s*.02, -.04, .128), (60, 0, 0), n=8)]
        P += [pipe([(s*.055, -.02, .075), (s*.085, -.03, .1), (s*.09, -.035, .14)], .011, 'Gold', 8, sm=2)]
        cl = [ball(.026, 'Gold', (0, 0, 0), (.85, .6, 1), u=12, v=7), cyl('p1', .01, .036, 'Gold', (-.008, 0, .026), (0, -12, 0), bv=.002, n=8, r2=.003), cyl('p2', .009, .03, 'Gold', (.012, 0, .022), (0, 22, 0), bv=.002, n=8, r2=.003)]
        P += turn(cl, (s*.09, -.035, .16), (0, s*-15, 0))
        for k in range(3):
            y0 = -.01+.02*k; P.append(pipe([(s*.05, y0, .06), (s*.085, y0+.01, .07), (s*.1, y0+.015, .04)], .006, 'Gold', 6, sm=2))
    P += [cb((.2, .15, .03), 'Relic_GeodeRock', (0, 0, .015), c=.006), cb((.16, .12, .025), 'Relic_GeodeRock', (0, 0, .04), c=.006)]
    P += [pipe([(-.08, -.061, .04), (.08, -.061, .04)], .003, 'Gold', 4, sm=0), gem(.007, .004, .003, 'Relic_Ruby', (0, -.064, .04), (90, 0, 0), n=8)]
    return P

@relic('diamond_tiara', view=(18, 16))
def diamond_tiara():
    """A sparkling tiara: a silver-gilt band rising to a peak, filigree scrolls and a cascade of diamonds with a pear-shaped centre stone."""
    R = .085; P = []
    band = [(R*math.cos(math.radians(a)), R*math.sin(math.radians(a)), .0) for a in range(-200, 21, 8)]
    P.append(pipe(band, .0045, 'Relic_HarpSilver', 6, sm=0))
    def hgt(a):   # height of the crest above the band at angle a (deg), peaking at the front (-90)
        f = max(0, math.cos(math.radians(a+90)))
        return .012 + .05*f**2.5
    crest = []
    for k in range(0, 221, 4):
        a = -200 + k; ph = (k/20) % 1; h = hgt(a)*(.55 + .45*abs(math.sin(math.pi*ph)))
        crest.append((R*math.cos(math.radians(a)), R*math.sin(math.radians(a)), h))
    P.append(pipe(crest, .0032, 'Gold', 5, sm=0))
    for k in range(0, 221, 10):   # little uprights tying the crest to the band
        a = -200 + k; x, y = R*math.cos(math.radians(a)), R*math.sin(math.radians(a)); ph = (k/20) % 1
        h = hgt(a)*(.55 + .45*abs(math.sin(math.pi*ph))); P.append(pipe([(x, y, 0), (x, y, h)], .0022, 'Relic_HarpSilver', 4, sm=0))
    for k in range(10, 221, 20):
        a = -200 + k; x, y = R*math.cos(math.radians(a)), R*math.sin(math.radians(a)); h = hgt(a)
        if abs(a+90) < 8: continue
        P.append(gem(.0075, .004, .004, 'Relic_Diamond', (x*1.03, y*1.03, h+.004), (0, 0, 0), n=8))
    for k in range(0, 221, 20):
        a = -200 + k + 10*0; x, y = R*1.04*math.cos(math.radians(a)), R*1.04*math.sin(math.radians(a))
        P.append(ball(.0042, 'Relic_Diamond', (x, y, .002), u=8, v=5))
    # centre: pear stone in a gold frame on a tall point
    cx, cy = 0, -R
    P += [ring_(.015, .0028, 'Gold', (cx, cy-.004, .075), (90, 0, 0), n=18, k=4, scale=(1, 1, 1.4)), gem(.013, .006, .006, 'Relic_Diamond', (cx, cy-.006, .075), (90, 0, 0), n=10, scale=(1, 1.4, 1))]
    P += [pipe([(cx-.03, cy+.01, .0), (cx-.012, cy, .05), (cx, cy-.004, .055)], .0028, 'Gold', 5, sm=2), pipe([(cx+.03, cy+.01, .0), (cx+.012, cy, .05), (cx, cy-.004, .055)], .0028, 'Gold', 5, sm=2)]
    P += [gem(.006, .003, .003, 'Relic_Ruby', (cx, cy-.005, .035), (90, 0, 0), n=8)]
    return P

@relic('star_sapphire', view=(20, 38))
def star_sapphire():
    """A great star sapphire cabochon, its six-rayed star glowing, in a gold bezel resting on a little red velvet cushion."""
    P = [organic([('ell', (0, 0, .025), (.078, .068, .026))], 'Velvet_Red', res=.004, tris=600, sm=4)]
    for i in range(4):
        a = 2*math.pi*i/4+math.pi/4; P.append(lat([(0, 0), (.01, 0), (.008, .01), (.003, .017), (0, .015)], 'Relic_GoldTrim', (.07*math.cos(a), .06*math.sin(a), .02), n=8))
    gemo = ball(.05, 'Relic_StarSapphire', (0, 0, .055), (1, .85, .7), u=24, v=12); cap(gemo, .05)
    P += [gemo, lat([(.044, .045), (.054, .046), (.056, .056), (.052, .06), (.044, .055)], 'Relic_GoldTrim', n=28, scale=(1, .85, 1))]
    for i in range(6):
        a = 2*math.pi*i/6; P.append(xform(cyl('pr', .004, .016, 'Relic_GoldTrim', bv=0, n=6), (.05*math.cos(a), .0425*math.sin(a), .062), (0, 0, 0)))
    # the six-rayed star on top
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(gemo, bpy.context.evaluated_depsgraph_get())
    for i in range(3):
        a = math.radians(60*i); pts = []
        for k in range(13):
            d = -.043 + .086*k/12; x, y = d*math.cos(a), d*math.sin(a)*.85
            hit = tree.ray_cast(Vector((x, y, .2)), Vector((0, 0, -1)), 1)
            pts.append((x, y, (hit[0].z if hit[0] else .06) + .001))
        P.append(pipe(pts, .0026, 'Relic_StarGlow', 5, radii=[.0008 + .0022*math.sin(math.pi*k/12) for k in range(13)], sm=0))
    P += [ball(.006, 'Relic_StarGlow', (0, 0, .083), (1, 1, .4), u=8, v=5)]
    return P

if main_for(__file__): run('treasure')
