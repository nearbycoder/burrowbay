"""Old Machine set pieces (stratum 9): a giant bronze gear in rock, a riveted pipe with valve, a piston and a steam vent.
Bronze/verdigris/brass; steam_vent's mouth uses Deep_Glow_Steam so the game can pulse it when it erupts."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

def patina(o, k=.12, seed=1, f=.8, max_area=.06):
    """Verdigris runs: streaky (stretched vertically) patches, only on small faces so big panels stay clean bronze."""
    for nm in ('Deep_Verdigris', 'Deep_VerdigrisLight'):
        if nm not in [s.material.name for s in o.material_slots]: o.data.materials.append(mat(nm))
    idx = {s.material.name: i for i, s in enumerate(o.material_slots)}
    for p in o.data.polygons:
        if o.material_slots[p.material_index].material.name != 'Deep_Bronze' or p.area > max_area: continue
        c = p.center; v = fbm3(Vector((c.x*f*2.5, c.y*f*2.5, c.z*f*.5)), 2, seed) - .35*max(0, p.normal.z)
        if v > k: p.material_index = idx['Deep_VerdigrisLight' if v > k + .25 else 'Deep_Verdigris']
    return o

def rivets(P, pts, r, m='Deep_BronzeDark'):
    for p, n in pts:
        s = sphere('rv', r, m, (0, 0, 0), (1, 1, .55), u=8, v=5); q = Vector((0, 0, 1)).rotation_difference(Vector(n))
        s.data.transform(Matrix.Translation(Vector(p)) @ q.to_matrix().to_4x4()); s.data.update(); P.append(s)

def bolt_ring(P, R, n, r, y, rot=(90, 0, 0), m='Deep_BronzeDark', loc=(0, 0, 0)):
    for i in range(n):
        a = 2*math.pi*(i + .5)/n; b = cyl('bolt', r, r*1.2, m, loc=(R*math.cos(a), R*math.sin(a), 0), n=6, bv=0)
        xform(b, (0, 0, y)); xform(b, loc, rot); P.append(b)

if want('machine_gear_giant'):
    reset(); rng = random.Random(1); P = []; Rt, Rr, T = 3.0, 2.68, .55; nt = 26
    rim = lathe('rim', [(2.2, -T/2), (Rr, -T/2), (Rr, T/2), (2.2, T/2), (2.2, -T/2)], 'Deep_Bronze', n=nt*3, angle=30); xform(rim, rot=(90, 0, 0)); P.append(rim)
    for i in range(nt):
        a = 360*i/nt; t = prism('tooth', [(-.2, Rr - .06), (.2, Rr - .06), (.13, Rt), (-.13, Rt)], T*.96, 'Deep_Bronze', bv=.03)
        xform(t, rot=(0, a, 0)); P.append(t)
    for k in range(6):
        sp = box('spoke', (.42, T*.7, 1.5), 'Deep_Bronze', loc=(0, 0, 1.55), bv=.05); xform(sp, rot=(0, 60*k + 30, 0)); P.append(sp)
    P.append(cyl('hub', .82, T + .35, 'Deep_Bronze', rot=(90, 0, 0), n=32, bv=.04))
    P.append(cyl('boss', .42, T + .7, 'Deep_BronzeDark', rot=(90, 0, 0), n=24, bv=.03))
    P.append(cyl('axle', .26, T + 1.6, 'Iron_Cast', rot=(90, 0, 0), n=16, bv=.02))
    for y in (-(T + .35)/2, (T + .35)/2): bolt_ring(P, .62, 8, .07, y + (.04 if y > 0 else -.04), rot=(90, 0, 0))
    # rim rivets on the front face and a raised rim band
    for s in (-1, 1):
        P.append(torus('rimband', 2.45, .09, 'Deep_BronzeDark', rot=(90, 0, 0), loc=(0, s*T/2, 0), n=64, k=6, scale=(1, 1, .6)))
        P.append(torus('hubband', 1.0, .07, 'Deep_BronzeDark', rot=(90, 0, 0), loc=(0, s*T/2, 0), n=40, k=6, scale=(1, 1, .6)))
    rivets(P, [((2.45*math.cos(2*math.pi*i/40), -T/2 - .05, 2.45*math.sin(2*math.pi*i/40)), (0, -1, 0)) for i in range(40)], .05)
    gear = join(P, 'gear'); patina(gear, .2, 3, .7, .5)
    xform(gear, (0, 0, 0), (6, 0, 14)); xform(gear, (0, 0, 2.15))
    R = [gear]
    for k in range(9):   # rock it is set into: a mound swallowing the lower third
        a = math.pi*(k/8) + rng.uniform(-.1, .1); x = 3.4*math.cos(a) - 0; y = rng.uniform(-1.3, 1.3)
        R.append(rock_blob('r', (rng.uniform(2.2, 3.2), rng.uniform(1.8, 2.6), rng.uniform(1.2, 2.0)), 'Deep_MachineRock', 10 + k, 2, 12, nz=.2, cut=-.3,
                           loc=(rng.uniform(-3.2, 3.2), (-1 if k % 2 else 1)*rng.uniform(.6, 1.4), rng.uniform(-.2, .3))))
    R.append(rock_blob('bed', (7.6, 3.6, 1.6), 'Deep_MachineRock', 30, 3, 14, nz=.2, cut=-.3, loc=(0, 0, -.1)))
    o = join(R, 'machine_gear_giant')
    face_mats(o, ['Deep_MachineRock', 'Deep_VerdigrisLight'], lambda c, n: 1 if (n.z > .5 and fbm3(c*.6, 2, 7) > .25) else None, only=['Deep_MachineRock'])
    to_base([o], z0=0); finish('machine_gear_giant', [o], ao=(1.2, 20), ground=0, cam_dir=(.8, -2.4, .7))

def pipe_run(P, x0, x1, r, z, rng, flanges=True):
    L = x1 - x0; P.append(cyl('pipe', r, L, 'Deep_Bronze', loc=((x0 + x1)/2, 0, z), rot=(0, 90, 0), n=28, bv=0))
    nseg = max(1, int(L/1.3))
    for k in range(nseg + 1):
        x = x0 + L*k/nseg
        if flanges:
            P.append(cyl('fl', r*1.28, .12, 'Deep_BronzeDark', loc=(x, 0, z), rot=(0, 90, 0), n=28, bv=.02))
            bolt_ring(P, r*1.15, 10, .035, 0, rot=(0, 90, 0), loc=(x + .08, 0, z))
        if k < nseg:   # rivet seams along the top and a band halfway
            xm = x + L/nseg/2
            P.append(torus('band', r*1.01, .025, 'Deep_BronzeDark', loc=(xm, 0, z), rot=(0, 90, 0), n=28, k=5))
            rivets(P, [((xm, r*1.02*math.cos(2*math.pi*i/14), z + r*1.02*math.sin(2*math.pi*i/14)), (0, math.cos(2*math.pi*i/14), math.sin(2*math.pi*i/14))) for i in range(14)], .028)

if want('machine_pipe'):
    reset(); rng = random.Random(2); P = []; r = .42; z = .75
    pipe_run(P, -2.0, 2.0, r, z, rng)
    # valve: tee, bonnet, handwheel
    P.append(cyl('tee', r*.62, .9, 'Deep_Bronze', loc=(.65, 0, z + .5), n=24, bv=.02))
    P.append(cyl('bonnet', r*.85, .22, 'Deep_BronzeDark', loc=(.65, 0, z + .98), n=24, bv=.03))
    P.append(cyl('stem', .045, .55, 'Steel', loc=(.65, 0, z + 1.3), n=10))
    P.append(torus('wheel', .36, .045, 'Deep_Bronze', loc=(.65, 0, z + 1.5), n=32, k=8))
    for i in range(5):
        a = 2*math.pi*i/5; P.append(tube('spoke', [(.65, 0, z + 1.5), (.65 + .34*math.cos(a), .34*math.sin(a), z + 1.5)], .03, 'Deep_Bronze', n=6))
    P.append(cyl('hubv', .08, .1, 'Deep_BronzeDark', loc=(.65, 0, z + 1.5), n=12))
    # pressure gauge
    P.append(cyl('gstem', .04, .3, 'Deep_Bronze', loc=(-.9, 0, z + r + .12), n=8))
    P.append(cyl('gauge', .2, .1, 'Deep_Bronze', loc=(-.9, -.02, z + r + .42), rot=(90, 0, 0), n=24, bv=.02))
    P.append(cyl('face', .16, .02, 'Paper_Old', loc=(-.9, -.08, z + r + .42), rot=(90, 0, 0), n=24, bv=0))
    P.append(box('needle', (.02, .01, .13), 'Deep_Glow_Steam', loc=(-.88, -.1, z + r + .46), rot=(0, -35, 0), bv=0))
    # saddles
    for x in (-1.4, 1.4):
        P.append(prism('saddle', [(-.35, 0), (.35, 0), (.3, .5), (.18, .5), (0, .32), (-.18, .5), (-.3, .5)], .25, 'Iron_Cast', loc=(0, 0, 0), rot=(0, 0, 90), bv=.02))
        xform(P[-1], (x, 0, 0))
    o = join(P, 'machine_pipe'); patina(o, .05, 4, 1.2)
    to_base([o], z0=0); finish('machine_pipe', [o], ao=(.5, 24), ground=0)

if want('machine_piston'):
    reset(); rng = random.Random(3); P = []
    P.append(box('plate', (2.2, 1.6, .2), 'Iron_Cast', loc=(0, 0, .1), bv=.04))
    for x in (-.95, .95):
        for y in (-.65, .65): P.append(cyl('bolt', .06, .1, 'Deep_BronzeDark', loc=(x, y, .24), n=6, bv=0))
    P.append(cyl('cyl', .66, 1.5, 'Deep_Bronze', loc=(0, 0, .95), n=32, bv=.03))
    for z in (.25, 1.7):
        P.append(cyl('cfl', .8, .14, 'Deep_BronzeDark', loc=(0, 0, z), n=32, bv=.03)); bolt_ring(P, .73, 12, .04, z + .08, rot=(0, 0, 0))
    for z in (.7, 1.2): P.append(torus('band', .67, .03, 'Deep_BronzeDark', loc=(0, 0, z), n=32, k=5))
    P.append(cyl('gland', .25, .25, 'Deep_BronzeDark', loc=(0, 0, 1.88), n=20, bv=.02))
    P.append(cyl('rod', .1, 1.4, 'Chrome', loc=(0, 0, 2.55), n=16))
    P.append(box('cross', (.55, .45, .35), 'Deep_Bronze', loc=(0, 0, 3.2), bv=.04))
    for x in (-.55, .55):
        P.append(box('guide', (.12, .3, 2.0), 'Iron_Cast', loc=(x, 0, 2.95), bv=.02)); P.append(box('shoe', (.16, .36, .3), 'Deep_BronzeDark', loc=(x*.82, 0, 3.2), bv=.02))
    P.append(box('beam', (1.6, .5, .3), 'Iron_Cast', loc=(0, 0, 4.0), bv=.04))
    P.append(tube('conrod', [(0, -.32, 3.2), (.5, -.32, 3.75), (.9, -.32, 4.4)], .08, 'Steel', n=10))
    P.append(cyl('pin', .1, .5, 'Deep_BronzeDark', loc=(0, -.2, 3.2), rot=(90, 0, 0), n=12))
    # steam inlet pipe curling into the cylinder
    P.append(tube('inlet', [(.66, 0, 1.3), (1.0, 0, 1.3), (1.2, 0, 1.0), (1.2, 0, .3), (1.2, 0, .2)], .14, 'Deep_Bronze', n=14, smooth_pts=4))
    o = join(P, 'machine_piston'); patina(o, .08, 5, 1.0)
    to_base([o], z0=0); finish('machine_piston', [o], ao=(.6, 24), ground=0)

if want('steam_vent'):
    reset(); rng = random.Random(4); P = []
    P.append(rock_blob('rock', (2.6, 2.4, .8), 'Deep_MachineRock', 3, 2, 12, nz=.2, cut=-.25, loc=(0, 0, .05)))
    P.append(cyl('flange', .62, .14, 'Deep_BronzeDark', loc=(0, 0, .42), n=32, bv=.03)); bolt_ring(P, .54, 10, .04, .5, rot=(0, 0, 0))
    prof = [(.42, .45), (.4, .7), (.34, .95), (.36, 1.05), (.5, 1.25), (.62, 1.38), (.66, 1.45), (.56, 1.47), (.46, 1.32), (.3, 1.12), (.0, 1.1)]
    P.append(lathe('bell', prof, 'Deep_Bronze', n=32, angle=40))
    P.append(torus('lip', .64, .045, 'Deep_BronzeDark', loc=(0, 0, 1.44), n=36, k=6))
    P.append(cyl('mouth', .46, .04, 'Deep_Glow_Steam', loc=(0, 0, 1.3), n=28, bv=0))
    for i in range(6):   # grille bars across the mouth
        a = math.pi*i/6; P.append(box('bar', (.95, .04, .05), 'Iron_Cast', loc=(0, 0, 1.36), rot=(0, 0, math.degrees(a)), bv=0))
    P.append(torus('band', .39, .03, 'Deep_BronzeDark', loc=(0, 0, .8), n=28, k=5))
    rivets(P, [((.4*math.cos(2*math.pi*i/12), .4*math.sin(2*math.pi*i/12), .62), (math.cos(2*math.pi*i/12), math.sin(2*math.pi*i/12), 0)) for i in range(12)], .03)
    P.append(tube('feed', [(-1.1, .3, .25), (-.8, .3, .45), (-.42, .2, .6)], .1, 'Deep_Bronze', n=12, smooth_pts=3))
    P.append(cyl('feedfl', .15, .06, 'Deep_BronzeDark', loc=(-.44, .2, .6), rot=(0, 90, 0), n=16))
    o = join(P, 'steam_vent'); patina(o, .3, 6, 1.0)
    to_base([o], z0=0); finish('steam_vent', [o], ao=(.5, 24), ground=0)
