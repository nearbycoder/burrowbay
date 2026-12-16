"""The anchor pins (Heartstone, stratum 10): four great iron nails that hold Grandmother Burrow down. Hammered octagonal shaft,
riveted collars, the Old Machine's mint runes burning on its faces, a mushroomed head with a ring and a few links of broken chain.
Pivot: the middle of the shaft. It reaches from z -4.7 (the point) to about 5.9 (top of the ring)."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

N = 8   # sides of the shaft
def shaft_r(z):
    pts = [(-4.7, .02), (-4.2, .2), (-3.3, .36), (-1.5, .45), (1.0, .52), (3.6, .6)]
    for (z0, r0), (z1, r1) in zip(pts, pts[1:]):
        if z <= z1: return r0 + (r1 - r0)*(z - z0)/(z1 - z0)
    return pts[-1][1]

def fine(o, cuts):
    """More, smaller faces (the facets keep their shape), so rust can spread in patches instead of whole plates."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def link_(P, R, r, loc, rot, sx=1.0):
    P.append(torus('link', R, r, 'Iron_Cast', loc=loc, rot=rot, n=20, k=8, scale=(1, 1.45*sx, 1)))

if want('anchor_pin'):
    reset(); rng = random.Random(5); P = []
    zs = [-4.7, -4.45, -4.2, -3.75, -3.3, -2.7, -2.1, -1.5, -.9, -.25, .4, 1.0, 1.7, 2.4, 3.0, 3.6]
    s = lathe('shaft', [(shaft_r(z), z) for z in zs], 'Deep_RustIron', n=N, angle=25)
    fine(s, 3); displace(s, .035, 1.3, 3); P.append(s)
    for z in (-2.35, -.1, 2.35):   # riveted collars
        r = shaft_r(z) + .07
        P.append(cyl('collar', r/math.cos(math.pi/N), .34, 'Iron_Cast', loc=(0, 0, z), rot=(0, 0, 0), n=N, bv=.035))
        for i in range(N):
            a = 2*math.pi*(i + .5)/N
            P.append(sphere('rivet', .07, 'Deep_BronzeDark', (r*1.005*math.cos(a), r*1.005*math.sin(a), z), (1, 1, 1), u=10, v=6))
    # runes: a few strokes to a glyph, two glyphs up each face between the collars
    for band, (z0, z1) in enumerate(((-2.05, -.4), (.2, 2.05))):
        for i in range(N):
            a = 2*math.pi*(i + .5)/N
            for k in range(2):
                zc = z0 + (z1 - z0)*(k + .5)/2; r = shaft_r(zc)*math.cos(math.pi/N) + .012
                for j in range(rng.choice((2, 3, 3))):
                    kind = rng.randrange(3); w, h = ((.045, .34), (.2, .045), (.045, .24))[kind]
                    g = box('rune', (.05, w, h), 'Deep_Glow_Mint', bv=0)
                    xform(g, (0, rng.uniform(-.07, .07), rng.uniform(-.16, .16)), (rng.choice((0, 0, 32, -32)) if kind == 2 else 0, 0, 0))
                    xform(g, (r, 0, zc), (0, 0, 0)); xform(g, (0, 0, 0), (0, 0, math.degrees(a))); P.append(g)
    # the head: struck flat and split at the rim by three hundred years of being a nail
    h = lathe('head', [(.5, 3.3), (.68, 3.48), (1.04, 3.7), (1.24, 3.98), (1.28, 4.3), (1.15, 4.62), (.86, 4.8), (.44, 4.87), (0, 4.88)], 'Deep_RustIron', n=12, angle=32)
    fine(h, 2); displace(h, .12, 1.5, 9); P.append(h)
    P.append(torus('lip', 1.08, .09, 'Iron_Cast', loc=(0, 0, 3.74), n=24, k=6))
    # ring bolt and the last links of the chain
    P.append(cyl('boss', .32, .24, 'Iron_Cast', loc=(0, 0, 4.93), n=8, bv=.03))
    P.append(torus('ring', .42, .115, 'Iron_Cast', loc=(0, 0, 5.34), rot=(90, 0, 18), n=28, k=8))
    link_(P, .21, .08, (.36, .1, 5.12), (64, 10, 78)); link_(P, .21, .08, (.78, .2, 4.93), (8, 14, 80)); link_(P, .21, .08, (1.2, .28, 4.66), (84, 40, 84))
    link_(P, .21, .08, (1.42, .32, 4.2), (84, 88, 10)); link_(P, .21, .08, (1.42, .34, 3.7), (4, 90, 14), .9)
    o = join(P, 'anchor_pin')
    face_mats(o, ['Deep_Rust'], lambda c, n: 0 if fbm3((c.x*1.5, c.y*1.5, c.z*.42), 3, 4) > .16 + .1*math.sin(c.z*2.6) else None, only=['Deep_RustIron'])
    finish('anchor_pin', [o], ao=(.8, 24), cam_dir=(1.7, -2.3, .5))
