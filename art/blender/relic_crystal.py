"""Relics, set 8 — Crystal Hollow (600-720 m): cold, ringing, prismatic. Gem materials carry a little emission."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

def xtal(r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), tip=1.2, n=6):
    """Hexagonal crystal point, flat-shaded, base at origin pointing +Z."""
    return lat([(0, -r*.2), (r*.9, 0), (r, h*.1), (r, h), (0, h+r*tip)], m, loc, rot, n=n, angle=1)

def halve(o, keep_neg_y=False):
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-6, plane_co=(0, 0, 0), plane_no=(0, 1 if keep_neg_y else -1, 0), clear_outer=True)
    edges = [e for e in bm.edges if e.is_boundary]; f = bmesh.ops.holes_fill(bm, edges=edges)['faces']
    bm.to_mesh(o.data); bm.free(); o.data.update(); return o

@relic('singing_crystal', view=(26, 14))
def singing_crystal():
    """A glowing crystal cluster on a rock knuckle, faint rings of sound shimmering round the tallest point."""
    base = organic([('ell', (0, 0, .015), (.07, .06, .03)), ('ell', (.03, .02, .03), (.04, .035, .025))], 'Relic_GeodeRock', res=.004, tris=500)
    rough(base, .003, 40, 4)
    P = [base, xtal(.026, .15, 'Relic_SingCrystal', (0, 0, .02), (0, 0, 0))]
    for x, y, r, h, rx, ry in ((.04, .0, .016, .07, 0, 30), (-.035, .01, .017, .08, 0, -28), (.01, .035, .013, .06, -30, 8), (-.01, -.035, .012, .05, 30, -10), (.035, -.03, .01, .035, 25, 25)):
        P.append(xtal(r, h, 'Relic_SingCrystal' if r > .013 else 'Crystal_Violet', (x, y, .02), (rx, ry, 0)))
    for z, r, t in ((.1, .05, 10), (.14, .036, -8)):
        P.append(ring_(r, .0022, 'Relic_SingCrystal', (0, 0, z), (t, t*.5, 0), n=28, k=4))
    for i in range(3): P.append(ball(.004, 'Relic_SingCrystal', (.06*math.cos(i*2.1), .06*math.sin(i*2.1), .13+.02*i), u=6, v=4))
    return P

@relic('prism_lens', view=(24, 26))
def prism_lens():
    """A glass prism in a brass cradle splitting a beam of light into a fan of rainbow on a little wooden stage."""
    P = [lat([(0, 0), (.1, 0), (.104, .006), (.1, .014), (0, .014)], 'Wood_Walnut', n=28, scale=(1.4, 1, 1)), ring_(.1, .003, 'Relic_BrassAged', (0, 0, .012), n=28, k=4, scale=(1.4, 1, 1))]
    pr = slab([(0, -.06), (.052, .03), (-.052, .03)], .1, 'Relic_Prism', (0, 0, 0), (0, 0, 0), c=.004, ang=1, poke=0); xform(pr, (0, 0, .068), (-90, 0, 0)); xform(pr, rot=(0, 0, 0))
    paint(pr, 'Relic_PrismDeep', lambda c, n: n.x > .3)
    P += [pr, lat([(0, .01), (.03, .01), (.034, .018), (0, .02)], 'Relic_BrassAged', n=12)]
    for k in range(3):   # brass corner clips top and bottom
        a = math.radians(-90+120*k); P += [ball(.008, 'Relic_GoldTrim', (.06*math.cos(a), .06*math.sin(a), z), u=8, v=5) for z in (.02, .116)]
    # incoming white beam and outgoing rainbow fan, in the plane z = .065
    P += [slab([(-.17, .085), (-.02, .068), (-.02, .074), (-.17, .093)], .003, 'Glow_White', c=0)]
    cols = ['Relic_RbRed', 'Relic_RbOrange', 'Relic_RbYellow', 'Relic_RbGreen', 'Relic_RbBlue', 'Relic_RbViolet']
    for i, m in enumerate(cols):
        a0 = math.radians(-10 - 6*i); a1 = math.radians(-10 - 6*(i+1)); L = .15; o = (.02, 0)
        o = (.02, .068); P.append(slab([o, (o[0] + L*math.cos(a0), o[1] + L*math.sin(a0)), (o[0] + L*math.cos(a1), o[1] + L*math.sin(a1))], .003, m, c=0))
    return P

@relic('geode_egg', view=(22, 18))
def geode_egg():
    """An egg-shaped geode cracked in two: rough grey shell, a white quartz rind and a cave of violet amethyst points."""
    def half(seed):
        prof = [(0, 0)] + [(.072*math.sin(math.pi*t)*(1-.12*(2*t-1)), .19*(1-math.cos(math.pi*t))/2) for t in [i/12 for i in range(1, 12)]] + [(0, .19)]
        o = lat(prof, 'Relic_GeodeRock', n=22, angle=50); rough(o, .003, 35, seed)
        halve(o); paint(o, 'Relic_GeodeRim', lambda c, n: n.y < -.9)
        prof2 = [(.072*.8*math.sin(math.pi*t)*(1-.12*(2*t-1)), .02+.15*(1-math.cos(math.pi*t))/2) for t in [i/16 for i in range(17)]]
        inner = [(r, z) for r, z in prof2] + [(-r, z) for r, z in reversed(prof2)]
        am = slab(inner, .004, 'Relic_Amethyst', (0, -.002, 0), c=.001)
        rnd = random.Random(seed); pts = []
        for k in range(16):
            z = rnd.uniform(.04, .15); t = math.acos(1-2*(z-.02)/.15)/math.pi; w = .072*.7*math.sin(math.pi*t)
            pts.append(xtal(rnd.uniform(.007, .011), rnd.uniform(.006, .016), 'Relic_Amethyst' if k % 3 else 'Relic_AmethystLight', (rnd.uniform(-w, w), -.003, z), (90+rnd.uniform(-25, 25), rnd.uniform(-25, 25), 0), tip=1.4))
        return [o, am] + pts
    A = turn(half(3), (-.05, 0, 0), (0, 0, 36))
    B2 = turn(half(8), (.058, .02, -.01), (0, 0, -36))
    return A + B2

@relic('frost_rose', view=(26, 30))
def frost_rose():
    """A rose grown out of ice: layered frosted petals, a glassy stem with leaves and little crystal thorns."""
    P = []
    layers = [(3, .02, 8, .1, 'Relic_FrostDeep'), (5, .028, 28, .11, 'Relic_Frost'), (6, .036, 52, .102, 'Relic_Frost'), (7, .04, 72, .092, 'Relic_FrostLight')]
    for li, (n, r, tilt, z, m) in enumerate(layers):
        for i in range(n):
            a = 360*i/n + li*23; p = ball(r, m, (0, 0, r*.9), (1, .32, 1.2), u=10, v=6)
            for v in p.data.vertices: v.co.y -= (v.co.x/r)**2*r*.35   # cup the petal
            p.data.update(); xform(p, (0, -.006*li, 0), (tilt, 0, 0)); xform(p, (0, 0, z), (0, 0, a)); P.append(p)
    P += [ball(.016, 'Relic_FrostDeep', (0, 0, .118), (1, 1, 1.4), u=10, v=6)]
    P += [pipe([(0, 0, .1), (.005, .005, .05), (-.004, .0, .0), (.002, -.004, -.05)], .0055, 'Relic_FrostDeep', 7, sm=3)]
    for s, z in ((1, .04), (-1, -.01)):
        lf = slab([(0, 0), (s*.02, .012), (s*.045, .006), (s*.055, -.004), (s*.025, -.01)], .004, 'Relic_FrostDeep', c=.001); P.append(xform(lf, (0, 0, z), (0, s*-15, 0)))
        P.append(pipe([(s*.01, -.002, z+.002), (s*.045, -.002, z)], .0012, 'Relic_FrostLight', 4, sm=0))
    for z, a in ((.075, 0), (.02, 130), (-.03, 250)):
        P.append(xform(xtal(.004, .006, 'Relic_FrostLight', tip=1.5), (.006, 0, z), (0, 90, a)))
    for i in range(5):
        a = 2*math.pi*i/5; P.append(xtal(.007, .02, 'Relic_FrostLight', (.016*math.cos(a), .016*math.sin(a), -.055), (30*math.sin(a), -30*math.cos(a), 0)))
    return P

@relic('crystal_harp', view=(24, 14))
def crystal_harp():
    """A silver lyre-harp: two swan-neck arms with crystal finials, a crossbar and five softly glowing crystal strings."""
    P = [cb((.15, .06, .03), 'Relic_HarpSilver', (0, 0, .015), c=.01), gem(.014, .006, .005, 'Crystal_Violet', (0, -.032, .016), (90, 0, 0), n=8)]
    for s in (-1, 1):
        arm = [(s*.055, 0, .03), (s*.09, 0, .09), (s*.08, 0, .16), (s*.095, 0, .21), (s*.115, 0, .225)]
        P.append(pipe(arm, .009, 'Relic_HarpSilver', 8, radii=[.011, .009, .008, .007, .006], sm=3))
        P.append(xtal(.011, .035, 'Crystal_Violet', (s*.118, 0, .226), (0, s*45, 0)))
    P.append(pipe([(-.09, 0, .19), (0, 0, .2), (.09, 0, .19)], .0065, 'Relic_HarpSilver', 8, sm=2))
    for i in range(5):
        x = -.04 + .02*i; top = .2 - .0012*(x*100)**2
        P.append(cyl('st', .0022, top-.03, 'Relic_SingCrystal', (x, 0, (top+.03)/2), bv=0, n=6))
        P.append(ball(.004, 'Relic_GoldTrim', (x, 0, top), u=6, v=4))
    P.append(ring_(.016, .004, 'Relic_GoldTrim', (0, -.002, .2), (90, 0, 0), n=14, k=4))
    return P

if main_for(__file__): run('crystal')
