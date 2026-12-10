"""Sunken Fleet set pieces (stratum 7): a buried galleon section, a cannon, an anchor and a pile of barrels.
wreck_galleon's origin is on the burial line: it is tilted and sunk so ~2 m of hull sits below z = 0 (inside the terrain)."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

def barnacles(P, pts, rng, scale=1.0):
    for (p, n) in pts:
        r = rng.uniform(.04, .09)*scale; o = cyl('b', r, r*1.1, 'Deep_Barnacle', n=7, r2=r*.45, bv=0)
        q = Vector((0, 0, 1)).rotation_difference(Vector(n)); o.data.transform(Matrix.Translation(Vector(p) + Vector(n)*r*.4) @ q.to_matrix().to_4x4()); o.data.update(); P.append(o)

def surf_samples(objs, rng, count, test):
    out = []
    for o in objs:
        polys = [p for p in o.data.polygons if test(o.matrix_world @ p.center, p.normal)]
        for p in rng.sample(polys, min(count, len(polys))): out.append((o.matrix_world @ p.center, p.normal.copy()))
    return out

# ------------------------------------------------------------------ galleon
if want('wreck_galleon'):
    reset(); rng = random.Random(11); P = []
    L, B, D = 18.0, 3.1, 4.3; NX, NZ = 44, 13
    def f(x):
        u = x/(L/2)
        return max(0, (1 - max(0, u)**2.4))**.55*(1 - .22*max(0, -u)**3)
    def zb(x): u = x/(L/2); return .9*max(0, u)**3 + .5*max(0, -u)**4
    def Dx(x): u = x/(L/2); return D + .55*u*u + .5*max(0, -u)**2
    def g(t): return math.sin(min(t, 1)*math.pi/2)**.62*(1 - .08*max(0, (t - .82)/.18)**2)
    def pt(x, t, s, inset=0.0): return Vector((x, s*max(0, B*f(x)*g(t) - inset), zb(x) + (Dx(x) - zb(x))*t))
    def xbreak(t, s): return -3.6 + 1.6*math.sin(t*7 + s*1.7) + 1.0*fbm3((t*3, s, 0), 2, 3) + (1.5 if t < .25 else 0)
    def hole(x, t, s): return s < 0 and -.2 < x < 4.2 and .30 + .12*math.sin(x*3) < t < .80 + .08*math.cos(x*2.3)
    xs = [-L/2 + .02 + (L - .04)*i/NX for i in range(NX + 1)]
    strakes = []
    for s in (-1, 1):
        for k in range(NZ):
            t0, t1 = k/NZ + .004, (k + 1)/NZ - .004; tm = (t0 + t1)/2; xb = xbreak(tm, s)
            run = []
            def flush():
                if len(run) < 2: run.clear(); return
                V = []; F = []
                for i, x in enumerate(run): V += [pt(x, t0, s), pt(x, t1, s)]
                for i in range(len(run) - 1): F.append((2*i, 2*i + 2, 2*i + 3, 2*i + 1) if s > 0 else (2*i, 2*i + 1, 2*i + 3, 2*i + 2))
                o = raw(V, F, 'Deep_WreckWood', 'strake', 30); sol = o.modifiers.new('so', 'SOLIDIFY'); sol.thickness = .11; sol.offset = 1; apply_mods(o)
                strakes.append(o); run.clear()
            for x in xs:
                ok = x > xb and not hole(x, tm, s) and f(x) > .02
                if ok: run.append(x)
                else: flush()
            flush()
    P += strakes
    # frames (ribs): continue past the broken stern; timberheads poke above the rail
    for i in range(17):
        x = -8.2 + i*1.0
        if f(x) < .15: continue
        for s in (-1, 1):
            top = 1.06 if x > xbreak(1, s) + .3 else rng.uniform(.35, 1.0)
            ts = [top*j/10 for j in range(11)]
            P.append(tube('frame', [pt(x, t, s, .13) for t in ts], .09, 'Deep_WreckWoodDark', n=4))
    # keel, stem and bowsprit
    P.append(tube('keel', [Vector((x, 0, zb(x) - .12)) for x in xs if x > -6.5], .16, 'Deep_WreckWoodDark', n=6))
    stem = [Vector((L/2 - .1 - .9*(1 - t)**2, 0, zb(L/2 - .1) + (Dx(L/2) + .4 - zb(L/2 - .1))*t)) for t in [j/8 for j in range(9)]]
    P.append(tube('stem', stem, .18, 'Deep_WreckWoodDark', n=6))
    P.append(tube('bowsprit', [Vector((L/2 - .4, 0, Dx(L/2) + .2)), Vector((L/2 + 3.2, 0, Dx(L/2) + 1.6))], .16, 'Deep_WreckWood', n=8, radii=[.2, .1]))
    # rails along the gunwale, broken where the hull is
    for s in (-1, 1):
        rx = [x for x in xs if x > xbreak(1, s) + .4 and f(x) > .05]
        P.append(tube('rail', [pt(x, 1.0, s, .02) + Vector((0, 0, .1)) for x in rx], .1, 'Deep_WreckWoodLight', n=6))
    # deck: fore-aft boards with gaps and missing runs, a hatch hole
    td = .82
    for j in range(-8, 9):
        y = j*.33; x0, x1 = -2.6 + rng.uniform(-.8, 1.2), 7.2
        while x1 > x0 + .1 and abs(y) > B*f(x1)*g(td) - .15: x1 -= .2
        while x1 > x0 + .1 and abs(y) > B*f(x0)*g(td) - .15: x0 += .2
        segs = [(x0, x1)]
        if rng.random() < .6:
            a = rng.uniform(x0, x1); b = a + rng.uniform(.8, 3.0); segs = [(x0, a), (b, x1)]
        if -1 <= j <= 1: segs = [(a, b) for (a, b) in [(x0, min(x1, -1.0)), (max(x0, .8), x1)] if b > a]
        for a, b in segs:
            if b - a < .3: continue
            z = zb((a + b)/2) + (Dx((a + b)/2) - zb((a + b)/2))*td
            P.append(box('deck', (b - a, .3, .07), 'Deep_WreckWoodLight', loc=((a + b)/2, y, z), bv=.015))
    for x in (-1.1, .9):
        P.append(box('coaming', (.16, 1.2, .3), 'Deep_WreckWoodDark', loc=(x, 0, zb(x) + (Dx(x) - zb(x))*td + .1), bv=.03))
    # mast stub with iron bands and a splintered top
    mz0 = zb(2.5); mtop = Dx(2.5) + 2.4
    P.append(cyl('mast', .36, mtop - mz0, 'Deep_WreckWood', loc=(2.5, 0, (mz0 + mtop)/2), n=16, r2=.31, bv=.02))
    for k in range(7):
        a = 2*math.pi*k/7; h = rng.uniform(.3, .9)
        P.append(cyl('spl', .09, h, 'Deep_WreckWoodLight', loc=(2.5 + .22*math.cos(a), .22*math.sin(a), mtop + h/2 - .05), rot=(rng.uniform(-10, 10), rng.uniform(-10, 10), 0), n=5, r2=.01, bv=0))
    for z in (Dx(2.5) + .4, Dx(2.5) + 1.3, Dx(2.5) + 2.0): P.append(torus('band', .345, .04, 'Deep_RustIron', loc=(2.5, 0, z), n=20, k=6))
    # gun ports with hanging lids on both sides
    for s in (-1, 1):
        for x in (-3.4, -1.2, 1.0, 5.0):
            if hole(x, .62, s) or x < xbreak(.62, s) + .5: continue
            p = pt(x, .62, s); n = Vector((0, s, 0))
            P.append(box('port', (.62, .06, .52), 'Hair_Black', loc=tuple(p + n*.06), bv=.0))
            P.append(box('lid', (.66, .07, .56), 'Deep_WreckWoodDark', loc=tuple(p + n*.12 + Vector((0, 0, -.45))), rot=(s*-25, 0, 0), bv=.015))
    # broken plank ends sticking out of the stern break
    for k in range(8):
        s = rng.choice((-1, 1)); t = rng.uniform(.15, .9); x = xbreak(t, s) - .1
        P.append(box('splinter', (rng.uniform(.6, 1.6), .1, .22), 'Deep_WreckWood', loc=tuple(pt(x - .5, t, s)), rot=(0, rng.uniform(-14, 14), s*rng.uniform(-18, -4)), bv=.01))
    # algae on the lower hull, barnacle crusts
    hull = join(strakes, 'hull'); P = [p for p in P if p not in strakes] + [hull]
    face_mats(hull, ['Deep_WreckWood', 'Deep_WreckWoodDark', 'Deep_Algae'], lambda c, n: 2 if (c.z < 1.6 + 1.2*fbm3(c*.4, 2, 2)) else (1 if fbm3(c*.6, 2, 5) > .25 else 0))
    barnacles(P, surf_samples([hull], rng, 140, lambda c, n: c.z < 2.6 and abs(n.y) > .4), rng, 1.6)
    o = join(P, 'wreck_galleon')
    # tilt, sink and give it a silt berm along the burial line
    xform(o, (0, 0, 0), (24, -7, 0)); xform(o, (0, 0, -1.9))
    berm = []
    for k in range(10):
        x = -9.5 + k*2.1; sd = (-1, 1)[k % 2]; berm.append(rock_blob('berm', (rng.uniform(3.6, 4.6), rng.uniform(2.6, 3.4), rng.uniform(1.0, 1.5)), 'Deep_Silt', 50 + k, 2, 12, nz=.25, cut=0,
                                              loc=(x, sd*rng.uniform(2.6, 3.2) + .2, -.55)))
    o = join([o] + berm, 'wreck_galleon')
    lo, hi = bounds([o]); o.data.transform(Matrix.Translation((-(lo.x + hi.x)/2, -(lo.y + hi.y)/2, 0))); o.data.update()
    finish('wreck_galleon', [o], ao=(1.4, 20), ground=0, cam_dir=(1.3, -2.2, 1.1))

# ------------------------------------------------------------------ cannon
def barrel_cannon(P, loc, rot):
    prof = [(0, -.12), (.07, -.12), (.09, -.06), (.06, 0), (.24, .02), (.27, .08), (.27, .26), (.24, .3), (.23, .62), (.25, .66), (.25, .72),
            (.21, .76), (.19, 1.55), (.21, 1.6), (.21, 1.66), (.17, 1.7), (.17, 1.94), (.2, 2.0), (.21, 2.06), (.12, 2.08), (.1, 1.9), (0, 1.9)]
    b = lathe('barrel', prof, 'Iron_Cast', n=24, angle=35)
    for sy in (-1, 1): b2 = cyl('trun', .07, .16, 'Iron_Cast', loc=(0, sy*.3, .7), rot=(90, 0, 0), n=12); P.append(xform(b2, (0, 0, 0)))
    
    parts = [b] + P[-2:]; del P[-2:]
    for o in parts: xform(o, (0, 0, 0), (0, 90, 0)); xform(o, loc, rot)
    P += parts

if want('wreck_cannon'):
    reset(); rng = random.Random(3); P = []
    # carriage: stepped cheeks, axles, wheels (one fallen off)
    for sy in (-1, 1):
        P.append(prism('cheek', [(-.75, 0), (.55, 0), (.55, .5), (.2, .5), (.2, .38), (-.15, .38), (-.15, .26), (-.75, .26)], .1, 'Deep_WreckWood', loc=(0, sy*.3, .16), bv=.015))
    P.append(box('transom', (.12, .5, .4), 'Deep_WreckWood', loc=(.46, 0, .36), bv=.02))
    for x in (-.55, .4): P.append(cyl('axle', .06, .9, 'Deep_WreckWoodDark', loc=(x, 0, .16), rot=(90, 0, 0), n=10))
    for x, sy, off in ((-.55, -1, 0), (-.55, 1, 0), (.4, -1, 0)):
        P.append(cyl('wheel', .2, .09, 'Deep_WreckWoodDark', loc=(x, sy*.42, .2), rot=(90, 0, 0), n=16, bv=.012))
        P.append(torus('tyre', .2, .02, 'Deep_RustIron', loc=(x, sy*.42, .2), rot=(90, 0, 0), n=20, k=5))
    P.append(cyl('wheel', .2, .09, 'Deep_WreckWoodDark', loc=(.75, .75, .05), rot=(5, 0, 0), n=16, bv=.012))
    barrel_cannon(P, (-.05, 0, .66), (0, -7, 0))
    car = [p for p in P]
    o = join(P, 'wreck_cannon'); xform(o, (0, 0, 0), (-9, 0, 0))
    
    P = [o]; barnacles(P, surf_samples([o], rng, 22, lambda c, n: n.z > .3), rng, .45)
    o = join(P, 'wreck_cannon'); to_base([o]); finish('wreck_cannon', [o], ao=(.35, 24), ground=0, cam_dir=(1.0, -2.4, 1.1))

# ------------------------------------------------------------------ anchor
if want('wreck_anchor'):
    reset(); rng = random.Random(5); P = []; H = 2.7
    P.append(cyl('shank', .1, H - .3, 'Deep_RustIron', loc=(0, 0, (H - .3)/2 + .15), n=8, r2=.075, bv=.01))
    arm = [(-1.05*math.sin(a), 0, .55 - .55*math.cos(a)*1.0 + .05) for a in [math.radians(-80 + 160*i/12) for i in range(13)]]
    arm = [(1.0*math.sin(math.radians(-75 + 150*i/12)), 0, .62 - .62*math.cos(math.radians(-75 + 150*i/12))) for i in range(13)]
    P.append(tube('arms', arm, .09, 'Deep_RustIron', n=8, radii=[.06 + .05*(1 - abs(i - 6)/6) for i in range(13)]))
    for sx in (-1, 1):
        tip = Vector(arm[0] if sx < 0 else arm[-1])
        fl = prism('fluke', [(0, -.05), (.28, .1), (.05, .55), (-.28, .1)], .08, 'Deep_RustIron', bv=.012)
        xform(fl, (0, 0, 0), (0, sx*-35, 0)); xform(fl, tuple(tip + Vector((-.02*sx, 0, -.1)))); P.append(fl)
        P.append(sphere('bill', .06, 'Deep_RustIron', tuple(tip + Vector((sx*.1, 0, .32))), u=10, v=6))
    P.append(box('stock', (.16, 2.1, .16), 'Deep_WreckWood', loc=(0, 0, H - .45), bv=.03))
    for y in (-.85, -.12, .12, .85): P.append(box('sband', (.19, .06, .19), 'Deep_RustIron', loc=(0, y, H - .45), bv=.01))
    P.append(torus('ring', .2, .04, 'Deep_RustIron', loc=(0, 0, H - .02), rot=(90, 0, 0), n=24, k=8))
    P.append(torus('rope', .2, .05, 'Rope', loc=(0, 0, H - .02), rot=(90, 0, 35), n=20, k=8, scale=(1.05, 1.05, 1.0)))
    rope = [(.12, 0, H - .2), (.3, .1, H - .5), (.25, .35, H - .9), (.0, .6, H - 1.1)]
    P.append(tube('rope', rope, .045, 'Rope', n=8, smooth_pts=4))
    o = join(P, 'wreck_anchor')
    face_mats(o, ['Deep_RustIron', 'Deep_Rust'], lambda c, n: 1 if fbm3(c*2.2, 2, 8) > .15 else None, only=['Deep_RustIron'])
    xform(o, (0, 0, 0), (0, 0, 0)); xform(o, (0, 0, 0), (0, 62, 0)); xform(o, (0, 0, 0), (0, 0, 25))   # lying on its side, one fluke dug in
    P = [o]; barnacles(P, surf_samples([o], rng, 18, lambda c, n: n.z > .2), rng, .45)
    o = join(P, 'wreck_anchor'); lo, hi = bounds([o]); o.data.transform(Matrix.Translation((-(lo.x + hi.x)/2, -(lo.y + hi.y)/2, -lo.z - .25))); o.data.update()
    finish('wreck_anchor', [o], ao=(.5, 24), ground=0)

# ------------------------------------------------------------------ barrels
def barrel(rng, broken=False):
    H, R = 1.0, .34; n = 20; prof = [(R*(.86 + .14*math.sin(math.pi*t)), H*t) for t in [i/6 for i in range(7)]]
    bm = bmesh.new(); rings = []
    for r, z in prof:
        ring = []
        for i in range(n):
            a = 2*math.pi*i/n; rr = r*(1 + (.012 if i % 2 else -.012))
            ring.append(bm.verts.new((rr*math.cos(a), rr*math.sin(a), z)))
        rings.append(ring)
    stave_gone = set(rng.sample(range(n//2), 5)) if broken else set()
    for j in range(len(rings) - 1):
        for i in range(n):
            if broken and (i//2) in stave_gone and j > 2: continue
            bm.faces.new((rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]))
    me = bpy.data.meshes.new('barrel'); bm.to_mesh(me); bm.free(); o = link(me, 'barrel', 'Deep_WreckWood')
    sol = o.modifiers.new('s', 'SOLIDIFY'); sol.thickness = .035; apply_mods(o); smooth(o, 30)
    P = [o, cyl('lid', R*.86, .04, 'Deep_WreckWoodDark', loc=(0, 0, .04), n=24, bv=0)]
    if not broken: P.append(cyl('lid', R*.86, .04, 'Deep_WreckWoodDark', loc=(0, 0, H - .04), n=24, bv=0))
    for z in (.08, .3, .7, .92):
        if broken and z > .5: continue
        r = R*(.86 + .14*math.sin(math.pi*z)) + .012; P.append(torus('hoop', r, .018, 'Deep_RustIron', loc=(0, 0, z), n=28, k=4, scale=(1, 1, 1.6)))
    tone = [rng.choice((0, 0, 1, 1, 2)) for _ in range(n//2)]; mossy = rng.random() < .5
    b = join(P, 'barrel'); face_mats(b, ['Deep_WreckWood', 'Deep_WreckWoodLight', 'Deep_WreckWoodDark', 'Deep_Algae'],
                                     lambda c, nn: 3 if (mossy and c.z < .25 and math.atan2(c.y, c.x) > 0) else tone[int((math.atan2(c.y, c.x) % (2*math.pi))/(2*math.pi)*(n//2)) % (n//2)], only=['Deep_WreckWood'])
    return b

if want('wreck_barrel_pile'):
    reset(); rng = random.Random(8); P = []
    for (loc, rot) in [((-.72, 0, .34), (90, 0, 10)), ((0, .05, .34), (90, 0, 4)), ((.72, -.02, .34), (90, 0, -6)), ((-.36, .02, .95), (90, 0, 8)), ((.36, 0, .95), (90, 0, -3))]:
        b = barrel(rng); xform(b, (0, 0, -.5), rot); xform(b, loc); P.append(b)
    b = barrel(rng); xform(b, (1.45, .5, 0), (0, 0, 20)); P.append(b)
    b = barrel(rng, broken=True); xform(b, (0, 0, -.5), (80, 0, 140)); xform(b, (-1.5, .45, .3)); P.append(b)
    for k in range(6):
        P.append(box('stave', (.9, .07, .025), 'Deep_WreckWood', loc=(-1.6 + rng.uniform(-.5, .5), -.4 + rng.uniform(-.5, .3), .02), rot=(0, 0, rng.uniform(0, 180)), bv=.008))
    o = join(P, 'wreck_barrel_pile'); P = [o]; barnacles(P, surf_samples([o], rng, 24, lambda c, n: n.z > .5), rng, .4)
    o = join(P, 'wreck_barrel_pile'); to_base([o]); finish('wreck_barrel_pile', [o], ao=(.45, 24), ground=0)
