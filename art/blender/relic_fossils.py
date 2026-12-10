"""Relics, set 4 — Fossils (Fossil Reef, 180-270 m): creatures of the old reef turned to warm stone."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relic_kit import *

@relic('ammonite', view=(18, 14))
def ammonite():
    """A coiled ammonite, ribbed in two tones, its last chamber opening at the bottom right."""
    b = math.log(2)/(2*math.pi); th1 = 5*math.pi; a = .1/math.exp(b*th1); N = 84
    pts, radii = [], []
    for i in range(N+1):
        th = .6 + (th1-.6)*i/N; r = a*math.exp(b*th); rib = 1 + .1*(math.cos(th*7) > .55)
        pts.append((r*math.cos(-th), 0, r*math.sin(-th))); radii.append(.34*r*rib)
    o = tube('am', pts, 1, 'Relic_FossilShell', 12, False, radii, 0)
    o.data.transform(Matrix.Diagonal((1, .78, 1, 1)))
    o.data.materials.append(mat('Relic_FossilDark')); o.data.materials.append(mat('Relic_Bone'))
    for i, p in enumerate(o.data.polygons):
        ring = i // 12
        if ring < N and math.cos((.6+(th1-.6)*ring/N)*7) > .55: p.material_index = 1
    o.data.polygons[-1].material_index = 2; o.data.polygons[-2].material_index = 2
    P = [o]
    # suture lines on the outer whorl, little pearly lip at the aperture
    P += [ball(.016, 'Relic_FossilDark', (0, 0, 0), (1, .55, 1), u=10, v=6)]
    return P

@relic('shark_tooth', view=(42, 14))
def shark_tooth():
    """A big fossil shark tooth: slate-blue enamel crown with serrated edges, dark bourlette band, tan root."""
    S = []
    for i in range(30):
        z = .18*i/29; t = z/.18
        if z < .04: w = .07 + .016*math.sin(z/.04*math.pi/2); th = .018 + .008*z/.04
        else: f = (z-.04)/.14; w = .086*(1-f**1.05); th = .026*(1-f**1.1)
        if z > .045 and i < 29: w += .0022*(1 if i % 2 else -1)
        S.append((z, max(w, 0), max(th, 0), .014*t*t, 0))
    S[-1] = (S[-1][0]+.004, 0, 0, S[-1][3], 0)
    o = loft(S, 'Relic_ToothEnamel', 16, p=1.7, ang=60)
    paint(o, 'Relic_ToothHi', lambda c, n: c.z > .06 and abs(c.x - .014*(c.z/.18)**2) < .028*(1-(c.z-.06)/.13))
    paint(o, 'Relic_ToothRoot', lambda c, n: c.z < .036)
    paint(o, 'Relic_FossilDark', lambda c, n: .036 <= c.z < .05)
    # bottom of the root is a shallow V
    for v in o.data.vertices:
        if v.co.z < .02: v.co.z += .02*max(0, 1-abs(v.co.x)/.03)*(1-v.co.z/.02)
    o.data.update()
    P = [o]
    return P

@relic('trilobite', view=(28, 42))
def trilobite():
    """A trilobite: crescent head shield with bulging eyes and genal spines, ribbed thorax, round tail shield."""
    P = []
    head = organic([('ell', (0, -.058, .0), (.066, .036, .017)), ('ell', (0, -.062, .012), (.019, .026, .015)),
                    ('cap', (.056, -.05, 0), (.074, .03, -.004), .008, .002), ('cap', (-.056, -.05, 0), (-.074, .03, -.004), .008, .002)], 'Relic_Trilobite', res=.003, tris=650)
    cap(head, -.004); P.append(head)
    for s in (-1, 1): P += [ball(.01, 'Relic_FossilShell', (s*.033, -.055, .013), (.8, 1.3, .8), u=10, v=6)]
    for i in range(9):
        y = -.026 + i*.0122; w = .062 - i*.0036; m = 'Relic_Trilobite' if i % 2 else 'Relic_TriloLight'
        P.append(pipe([(-w, y+.004, -.003), (-w*.6, y+.001, .007), (-.016, y, .01), (.016, y, .01), (w*.6, y+.001, .007), (w, y+.004, -.003)], .0068, m, 6, radii=[.003, .0065, .0072, .0072, .0065, .003], sm=2))
        P.append(ball(.0125-.0005*i, m, (0, y, .014), (1, .7, .75), u=10, v=6))
    tail = ball(.042, 'Relic_Trilobite', (0, .1, .0), (1, .62, .3), u=16, v=8); cap(tail, -.004); P.append(tail)
    for k in range(3): P.append(pipe([(-.03+.004*k, .092+.009*k, .007), (0, .09+.009*k, .012), (.03-.004*k, .092+.009*k, .007)], .003, 'Relic_FossilShell', 5))
    return P

@relic('fossil_fern', pose=(-10, 0, 0), view=(18, 16))
def fossil_fern():
    """A split limestone slab with a fern frond pressed into it, fiddlehead curl at the tip."""
    rnd = random.Random(4); out = []
    for i in range(18):
        t = 2*math.pi*i/18; r = 1 + rnd.uniform(-.06, .06)
        out.append((.12*r*math.cos(t), .15*r*math.sin(t)))
    P = [slab(out, .036, 'Relic_Limestone', c=.008)]
    P += crust(P[0], 'Relic_FossilShell', 14, .005, 3, flat=.4)
    # the frond: a gently curving stem with paired leaflets shrinking toward the tip
    stem = [(.02*math.sin(t*2.2) - .01, -.018, -.12 + .21*t) for t in [i/12 for i in range(13)]]
    P.append(pipe(stem, .0035, 'Relic_FernImprint', 5, radii=[.0042*(1-.6*i/12) for i in range(13)], sm=2))
    for i in range(1, 12):
        t = i/12; x, y, z = stem[i]; L = .052*(1-t)**.8 + .01
        for s in (-1, 1):
            lf = slab([(0, -.004), (s*L*.5, -.0055), (s*L, 0), (s*L*.5, .0055), (0, .004)], .003, 'Relic_FernImprint' if (i+(s > 0)) % 2 else 'Relic_FossilDark', c=.0008)
            P.append(xform(lf, (x, -.0185, z), (0, s*-(38+12*t), 0)))
    # fiddlehead curl at the top
    x0, _, z0 = stem[-1]; curl = [(x0 + .012*math.cos(a)*(1-a/9) - .012, -.018, z0 + .012*math.sin(a)*(1-a/9)) for a in [k*.5 for k in range(16)]]
    P.append(pipe(curl, .003, 'Relic_FernImprint', 5, sm=2))
    # a crack across one corner
    P.append(pipe([(.06, -.0185, -.12), (.075, -.0185, -.09), (.07, -.0185, -.06), (.1, -.0185, -.04)], .0012, 'Relic_FossilDark', 4, sm=0))
    return P

@relic('seacow_skull', view=(48, 16))
def seacow_skull():
    """A sea-cow skull: domed braincase, big round eye sockets, a down-turned snout with two stubby tusks."""
    sk = organic([('ell', (0, .03, .055), (.05, .065, .045)), ('cap', (0, -.01, .055), (0, -.085, .005), .034, .026),
                  ('cap', (.045, .02, .035), (.04, -.04, .03), .012, .011), ('cap', (-.045, .02, .035), (-.04, -.04, .03), .012, .011),
                  ('ell', (0, .085, .035), (.04, .02, .03))], 'Relic_Bone', res=.0035, tris=1400)
    P = [sk]
    for s in (-1, 1):
        P += [ball(.022, 'Soil', (s*.046, -.026, .047), (.7, 1, 1), u=12, v=7), ball(.007, 'Relic_FossilDark', (s*.05, .03, .02), u=8, v=5)]
        P += [cyl('tk', .0065, .03, 'Tooth', (s*.012, -.098, -.012), (14, 0, 0), bv=.001, n=8, r2=.003)]
    P += [ball(.016, 'Soil', (0, -.045, .072), (1, 1.4, .5), u=12, v=6)]
    # lower jaw
    jaw = organic([('cap', (.035, .045, .0), (.012, -.07, -.03), .009, .011), ('cap', (-.035, .045, .0), (-.012, -.07, -.03), .009, .011), ('ell', (0, -.075, -.03), (.02, .018, .012))], 'Relic_Bone', res=.003, tris=600)
    P.append(jaw)
    for s in (-1, 1):
        for k in range(3): P.append(ball(.0055, 'Relic_FossilShell', (s*.025, .0-.018*k, -.008-.006*k), u=6, v=4))
    return turn(P, rot=(0, 0, 0))

if main_for(__file__): run('fossils')
