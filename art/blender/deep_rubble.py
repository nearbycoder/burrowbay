"""Small underground dressing: rubble chunks (debris), stalactites/stalagmites, a root tangle and a buried plank.
rock_chunk_* use the neutral material Deep_Rubble so the game can tint or swap it per stratum.
Stalactites are pivoted at their TOP (the ceiling attachment point); everything else at the base centre."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

def lumpy_spike(name, h, r0, m, tipm, seed=0, bend=.15, hang=False, n=18, rings=22, flutes=7):
    """Flowstone spike: a tapering, slightly bent lathe with vertical flutes, drip rings and noise."""
    rng = random.Random(seed); bx, by = rng.uniform(-1, 1)*bend*h, rng.uniform(-1, 1)*bend*h
    bm = bmesh.new(); R = []
    for j in range(rings+1):
        t = j/rings; z = t*h; r = r0*(1-t)**1.25*(1 + .10*math.sin(t*19 + seed)) + .015
        cx, cy = bx*t*t, by*t*t; ring = []
        for i in range(n):
            a = 2*math.pi*i/n; fl = 1 + .10*math.sin(a*flutes + seed)*(1-t*.5)
            nz = 1 + .12*fbm3((math.cos(a)*1.3, math.sin(a)*1.3, z*1.4), 3, seed)
            rr = r*fl*nz; ring.append(bm.verts.new((cx + rr*math.cos(a), cy + rr*math.sin(a), z)))
        R.append(ring)
    tip = bm.verts.new((bx, by, h + r0*.08))
    for j in range(rings):
        for i in range(n): k = (i+1) % n; bm.faces.new((R[j][i], R[j][k], R[j+1][k], R[j+1][i]))
    for i in range(n): bm.faces.new((R[-1][i], R[-1][(i+1) % n], tip))
    bm.faces.new(R[0][::-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m)
    face_mats(o, [m, tipm], lambda c, nn: 1 if c.z > h*.62 else 0)
    if hang: o.data.transform(Matrix.Scale(-1, 4, (0, 0, 1))); o.data.flip_normals(); o.data.update()
    return smooth(o, 60)

if want('rock_chunk_a') or want('rock_chunk_b') or want('rock_chunk_c') or want('rock_chunk_d'):
    for i, (nm, sz) in enumerate((('rock_chunk_a', (.34, .30, .26)), ('rock_chunk_b', (.52, .40, .34)), ('rock_chunk_c', (.66, .48, .40)), ('rock_chunk_d', (.82, .58, .36)))):
        if not want(nm): continue
        reset(); o = rock_hull(nm, sz, 'Deep_Rubble', seed=7+i*5, n=26 + i*2, bev=.03 + .008*i)
        to_base([o]); finish(nm, [o], ao=(.25, 24), ground=0)

if want('stalagmite_a'):
    reset(); P = [lumpy_spike('m', 3.2, .55, 'Deep_Stalac', 'Deep_StalacTip', 3, .06)]
    P.append(rock_blob('base', (1.6, 1.4, .5), 'Deep_Stalac', 4, 2, 9, cut=-.1))
    o = join(P, 'stalagmite_a'); to_base([o]); finish('stalagmite_a', [o], ao=(.5, 24), ground=0)

if want('stalagmite_b'):
    reset(); P = []
    for k, (x, y, h, r) in enumerate(((0, 0, 2.1, .38), (.45, .2, 1.3, .28), (-.35, .32, .9, .24), (.1, -.4, .6, .2))):
        P.append(place_on(lumpy_spike('m', h, r, 'Deep_Stalac', 'Deep_StalacTip', 10+k, .1), (x, y, 0)))
    P.append(rock_blob('base', (1.5, 1.4, .35), 'Deep_Stalac', 5, 2, 9, cut=-.1))
    o = join(P, 'stalagmite_b'); to_base([o]); finish('stalagmite_b', [o], ao=(.5, 24), ground=0)

if want('stalactite_a'):
    reset(); P = [lumpy_spike('t', 2.8, .5, 'Deep_Stalac', 'Deep_StalacTip', 21, .05, hang=True)]
    P.append(place_on(rock_blob('cap', (1.5, 1.3, .4), 'Deep_Stalac', 6, 2, 9), (0, 0, .05)))
    o = join(P, 'stalactite_a'); lo, hi = bounds([o]); o.data.transform(Matrix.Translation((0, 0, -hi.z + .05))); o.data.update()
    finish('stalactite_a', [o], ao=(.5, 24), cam_dir=(1.6, -2.2, -.4))

if want('stalactite_b'):
    reset(); P = []
    for k, (x, y, h, r) in enumerate(((0, 0, 1.9, .34), (.42, .18, 1.2, .24), (-.3, .3, .8, .2), (.05, -.38, 1.0, .2), (-.45, -.2, .5, .15))):
        P.append(place_on(lumpy_spike('t', h, r, 'Deep_Stalac', 'Deep_StalacTip', 30+k, .08, hang=True), (x, y, 0)))
    P.append(place_on(rock_blob('cap', (1.5, 1.3, .22), 'Deep_Stalac', 8, 2, 9), (0, 0, .1)))
    o = join(P, 'stalactite_b'); lo, hi = bounds([o]); o.data.transform(Matrix.Translation((0, 0, -hi.z + .05))); o.data.update()
    finish('stalactite_b', [o], ao=(.5, 24), cam_dir=(1.6, -2.2, -.4))

if want('root_tangle'):
    reset(); rng = random.Random(4); P = []
    def grow(p, d, L, r, depth):
        pts = [p]; rad = [r]; q = Vector(p); dv = Vector(d).normalized()
        steps = int(L/.12)
        for i in range(steps):
            dv = (dv + Vector((rng.gauss(0, .22), rng.gauss(0, .22), rng.gauss(0, .15) - .16))).normalized(); q = q + dv*.12
            pts.append(q.copy()); rad.append(r*(1 - (i+1)/steps*.85))
            if depth < 2 and i > 2 and rng.random() < .10: grow(q.copy(), dv + Vector((rng.gauss(0, 1), rng.gauss(0, 1), -.3)), L*.5, rad[-1]*.75, depth+1)
        P.append(tube('r', pts, r, 'Deep_Root', n=8 if r > .03 else 6, radii=rad))
    for k in range(9):
        a = rng.uniform(0, 6.3); grow((math.cos(a)*.2, math.sin(a)*.2, 2.0), (math.cos(a), math.sin(a), rng.uniform(-2.5, -.8)), rng.uniform(1.4, 2.4), rng.uniform(.07, .14), 0)
    P.append(rock_blob('knot', (.8, .7, .6), 'Deep_Root', 3, 2, 8, nz=.25, loc=(0, 0, 2.05)))
    P.append(rock_blob('soil', (1.3, 1.2, .5), 'Loam', 5, 2, 9, loc=(0, 0, 2.35)))
    o = join(P, 'root_tangle')
    face_mats(o, ['Deep_Root', 'Deep_RootLight'], lambda c, n: 1 if (c.z < .9 and fbm3(c*3, 2, 1) > -.1) else None)
    lo, hi = bounds([o]); o.data.transform(Matrix.Translation((0, 0, -hi.z + .1))); o.data.update()
    finish('root_tangle', [o], ao=(.4, 24), cam_dir=(1.6, -2.2, .2))

if want('buried_plank'):
    reset(); rng = random.Random(9); L, W, T = 2.4, .30, .07
    bm = bmesh.new(); nx = 24; V = []
    for i in range(nx+1):
        x = -L/2 + L*i/nx; end = i == nx
        for yv in (-W/2, -W/4, 0, W/4, W/2):
            V.append((x + (rng.uniform(-.12, .02) if end else 0), yv, 0))
    o = box('plank', (L, W, T), 'Deep_WreckWood', bv=.012)
    # broken, splintered end: chop with jagged wedges
    for k in range(5):
        y = -W/2 + W*(k+.5)/5; ln = rng.uniform(.05, .35)
        c = box('c', (ln*2, W/5 + .01, T*3), 'Deep_WreckWood', loc=(L/2, y, 0), bv=0); boolean(o, c)
    displace(o, .012, 3, 2)
    P = [o]
    for x in (-L/2 + .12, -L/2 + .55, .3):
        for y in (-.08, .08): P.append(cyl('nail', .012, .03, 'Deep_RustIron', loc=(x, y, T/2 + .005), n=8, bv=0))
    o = join(P, 'buried_plank'); face_mats(o, ['Deep_WreckWood', 'Deep_WreckWoodLight', 'Deep_WreckWoodDark'],
                                          lambda c, n: 1 if fbm3(Vector((c.x*3, c.y*14, c.z*14)), 2, 3) > .15 else 2 if fbm3(c*6, 2, 7) > .3 else 0, only=['Deep_WreckWood'])
    xform(o, rot=(0, 4, 8)); to_base([o]); finish('buried_plank', [o], ao=(.2, 20), ground=0)
