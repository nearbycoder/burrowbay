"""Relics, set 5 — Embers (Basalt Vents, 270-370 m): things made, lost or half-melted near the island's warm heart."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('fire_opal_idol', view=(26, 12))
def fire_opal_idol():
    """A round little idol carved from fire opal, hands on its glowing belly gem, sitting on a basalt block."""
    body = organic([('ell', (0, 0, .07), (.048, .04, .05)), ('ell', (0, -.002, .14), (.044, .038, .04)),
                    ('cap', (.04, -.01, .09), (.016, -.036, .07), .012, .011), ('cap', (-.04, -.01, .09), (-.016, -.036, .07), .012, .011),
                    ('ell', (.024, -.016, .026), (.018, .024, .012)), ('ell', (-.024, -.016, .026), (.018, .024, .012)),
                    ('ell', (.036, -.0, .17), (.012, .01, .016)), ('ell', (-.036, -.0, .17), (.012, .01, .016))], 'Relic_FireOpal', res=.0035, tris=1500)
    P = [body]
    # gold inlaid eyes and smile, a glowing belly gem
    for s in (-1, 1): P.append(slab(circ(.0075, 10, sx=1.2), .004, 'Relic_GoldTrim', (s*.016, -.036, .148), c=.001))
    P.append(pipe([(-.012, -.0375, .126), (-.006, -.04, .121), (.006, -.04, .121), (.012, -.0375, .126)], .0022, 'Relic_GoldTrim', 5))
    P.append(gem(.016, .008, .006, 'Relic_FireOpalCore', (0, -.044, .065), (90, 0, 0), n=8))
    P.append(ring_(.017, .003, 'Relic_GoldTrim', (0, -.039, .065), (90, 0, 0), n=16, k=5))
    # flame crest on the head
    for i, (x, h) in enumerate(((-.016, .03), (0, .042), (.016, .03))):
        P.append(cyl('fl', .009, h, 'Relic_FireOpalCore', (x, 0, .175+h/2), bv=.002, n=8, r2=.001))
    # basalt block with gold band
    P += [cb((.12, .1, .022), 'Basalt', (0, 0, .0), c=.006), cb((.124, .104, .006), 'Relic_GoldTrim', (0, 0, .004), c=.002)]
    return P

@relic('obsidian_blade', view=(30, 20))
def obsidian_blade():
    """A knapped obsidian dagger: faceted glassy blade with a purple sheen, bone grip bound in red leather."""
    rnd = random.Random(7); S = []
    for i in range(15):
        z = .2*i/14; f = z/.2
        w = .036*(1-f**1.6)*(1 + rnd.uniform(-.08, .08)) if i < 14 else 0
        th = .008*(1-f) if i < 14 else 0
        S.append((z, w, th))
    blade = loft(S, 'Relic_Obsidian', 6, p=1.0, ang=1)
    for v in blade.data.vertices: v.co.x += rnd.uniform(-.0015, .0015)*(abs(v.co.x) > .005)
    blade.data.update()
    paint(blade, 'Relic_ObsidianSheen', lambda c, n: n.x > .25 and int(c.z*60) % 3 == 0)
    P = [xform(blade, (0, 0, .07))]
    # guard: a wrap of leather; grip: bone with lashing; pommel: obsidian nub
    P += [cyl('gd', .02, .014, 'Relic_LedgerRed', (0, 0, .066), bv=.003, n=10, r2=.024)]
    P += [cyl('gr', .012, .08, 'Relic_Bone', (0, 0, .025), bv=.003, n=10)]
    for i in range(6): P.append(ring_(.0128, .0028, 'Relic_LedgerRed', (0, 0, .0+.009*i), (4*(1 if i % 2 else -1), 0, 0), n=10, k=4))
    P += [ball(.016, 'Relic_Obsidian', (0, 0, -.022), (1, .8, 1), u=8, v=5)]
    P += [pipe([(.01, 0, .0), (.03, -.01, -.02), (.035, -.005, -.05)], .0025, 'Relic_LedgerRed', 5)]
    return turn(P, rot=(0, 52, 0))

@relic('melted_bell', view=(30, 14))
def melted_bell():
    """A bronze bell that met a lava pocket: one side slumped and drooping, scorched, still with its crown loop."""
    prof = [(0, .14), (.03, .14), (.045, .13), (.05, .1), (.055, .06), (.07, .03), (.085, .01), (.088, .002), (.082, 0), (.07, .006), (.052, .03), (.045, .06), (.04, .1), (.026, .128), (0, .13)]
    b = lat(prof, 'Relic_BellScorch', n=28, angle=60)
    for v in b.data.vertices:
        x, y, z = v.co; a = math.atan2(y, x); side = max(0, math.cos(a-.4))
        sag = side**2*(1-z/.14)*.045 + .006*math.sin(a*5)*(1-z/.14)
        v.co.z -= sag; v.co.x += side**2*(1-z/.14)*.012*math.cos(a); v.co.y += side**2*(1-z/.14)*.012*math.sin(a)
    b.data.update()
    paint(b, 'Relic_BrassAged', lambda c, n: math.cos(math.atan2(c.y, c.x)+2.4) > .4 and c.z > .04)
    P = [b]
    # drips hanging from the slumped side
    for k, (a, l) in enumerate(((.2, .03), (.55, .045), (.9, .025))):
        x, y = .095*math.cos(a), .095*math.sin(a); P.append(pipe([(x*.95, y*.95, -.035), (x, y, -.035-l*.6), (x*.98, y*.98, -.035-l)], .008, 'Relic_BellScorch', 7, radii=[.008, .006, .007], sm=2))
        P.append(ball(.0075, 'Relic_BellScorch', (x*.98, y*.98, -.035-l), u=8, v=5))
    # crown loop + molten glow where it's still warm
    P += [ring_(.022, .007, 'Relic_BellScorch', (0, 0, .158), (90, 0, 20), n=16, k=6)]
    P += crust(b, 'Relic_Soot', 16, .01, 5, flat=.3)
    P += [ball(.007, 'Lava', (.08*math.cos(.55), .08*math.sin(.55), -.02), (1, 1, .6), u=8, v=5)]
    return P

@relic('salamander_scale', view=(24, 18))
def salamander_scale():
    """A palm-sized patch of fire-salamander hide: shingled glossy red scales, each with a glowing ember edge."""
    def one(w, m):
        r = w/2; out = [(r*math.cos(math.pi+math.pi*i/10), r*1.15*math.sin(math.pi+math.pi*i/10)) for i in range(11)] + [(r, .045), (-r, .045)]
        o = slab(out, .014, m, c=.005, poke=2)
        edge = pipe([(r*.92*math.cos(math.pi+math.pi*i/10), -.0075, r*1.05*math.sin(math.pi+math.pi*i/10)) for i in range(1, 10)], .0035, 'Relic_SalamanderGlow', 5, sm=0)
        return [o, edge]
    P = []
    rows = [(.065, .0, [-.036, .036]), (.01, -.009, [-.072, 0, .072]), (-.045, -.018, [-.036, .036])]
    for ri, (z, y, xs) in enumerate(rows):
        for xi, x in enumerate(xs):
            P += turn(one(.074, 'Relic_Salamander' if (ri+xi) % 2 == 0 else 'Relic_SalamanderMid'), (x, y, z), (-10, 0, 0))
    for o in P: wrap_z(o, .14); xform(o, (0, .14, 0))
    P += [ball(.1, 'Relic_SalamanderDark', (0, .03, .045), (1.12, .2, .95), u=16, v=8)]
    return P

@relic('ember_lantern', view=(30, 16))
def ember_lantern():
    """An iron storm lantern with a glowing ember-stone inside, cage bars, copper hood and a ring handle."""
    P = [lat([(0, 0), (.06, 0), (.064, .006), (.064, .022), (.056, .028), (0, .028)], 'Iron_Cast', n=8, angle=30, rot=(0, 0, 22.5)),
         lat([(0, .17), (.064, .17), (.066, .176), (.05, .2), (.024, .222), (.024, .232), (0, .232)], 'Relic_CopperAged', n=8, angle=30, rot=(0, 0, 22.5))]
    for i in range(8):
        a = 2*math.pi*(i+.5)/8; P.append(cyl('b', .0045, .145, 'Iron_Cast', (.058*math.cos(a), .058*math.sin(a), .099), bv=.001, n=6))
    for z in (.06, .135): P.append(ring_(.059, .004, 'Iron_Cast', (0, 0, z), n=8, k=4, rot=(0, 0, 22.5)))
    # the ember stone and its glow
    P += [organic([('ell', (0, 0, .07), (.03, .026, .028)), ('ell', (.012, .006, .095), (.018, .016, .02))], 'Lava', res=.003, tris=350, sm=2)]
    P += [lat([(0, .028), (.036, .028), (.04, .034), (.038, .04), (0, .04)], 'Basalt', n=12)]
    P += crust(P[-2], 'Relic_FireOpalCore', 8, .006, 2, flat=.5)
    # handle
    P += [ring_(.026, .005, 'Iron_Cast', (0, 0, .255), (90, 0, 0), n=18, k=6), cyl('kn', .009, .012, 'Relic_CopperAged', (0, 0, .236), bv=.002, n=10)]
    return P

if main_for(__file__): run('embers')
