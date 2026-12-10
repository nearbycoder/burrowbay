"""Basalt Vents set pieces (stratum 5): hexagonal basalt column clusters and a glowing lava pool.
Glowing parts use the emissive Lava / Deep_Glow_LavaHot / Deep_Glow_Ember materials so the game can pulse them."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

def column(x, y, r, h, rng, glow=False):
    tilt = (rng.uniform(-.25, .25), rng.uniform(-.25, .25)); spin = rng.uniform(0, 60)
    o = hexprism('col', r*rng.uniform(.9, 1.0), h, 'Deep_Basalt', top='Deep_BasaltTop', tilt=tilt, bv=.045)
    # a couple of horizontal joints (columns break into drums)
    P = [o]
    for zz in sorted(rng.sample([h*.3, h*.5, h*.72], rng.randint(0, 2))):
        P.append(hexprism('j', r*1.015, .035, 'Deep_BasaltTop', loc=(0, 0, zz), bv=0))
    if glow:
        a = math.radians(rng.choice(range(6))*60 + 30); d = r*.865
        g = box('g', (.05, .04, h*.55), 'Deep_Glow_Ember', loc=(d*math.cos(a), d*math.sin(a), h*.28), rot=(0, 0, math.degrees(a) + 90), bv=0)
        P.append(g)
    c = join(P, 'col'); xform(c, (x, y, 0), (0, 0, spin)); return c

def cluster(rng, cells, base_h, slope):
    P = []; s = .86
    for (i, j) in cells:
        x = (i + .5*(j % 2))*s*1.02; y = j*s*.88
        h = base_h(x, y)*rng.uniform(.85, 1.1)
        if h < .4: continue
        P.append(column(x, y, s*.52, h, rng, glow=rng.random() < .22))
    return P

def hot_cracks(P, rng, n, R):
    for k in range(n):
        a = rng.uniform(0, 6.3); r0 = rng.uniform(.3, .8)*R; pts = [(r0*math.cos(a), r0*math.sin(a), .02)]
        for s in range(5):
            a += rng.uniform(-.5, .5); r0 += .35; pts.append((r0*math.cos(a) + rng.uniform(-.1, .1), r0*math.sin(a) + rng.uniform(-.1, .1), .02))
        o = tube('crack', pts, .05, 'Deep_Glow_Ember', n=5, radii=[.07*(1 - i/6) + .02 for i in range(6)]); xform(o, scale=(1, 1, .3)); P.append(o)

if want('basalt_columns_a'):
    reset(); rng = random.Random(2)
    cells = [(i, j) for i in range(-3, 4) for j in range(-3, 4) if (i + .5*(j % 2))**2 + (j*.88)**2 < 8.5]
    P = cluster(rng, cells, lambda x, y: 5.0 - 1.25*math.hypot(x*1.1, y + .3) + rng.uniform(-.5, .5), 1)
    for k in range(3):   # toppled drums at the foot
        a = rng.uniform(0, 6.3); d = rng.uniform(2.6, 3.3); o = hexprism('drum', .4, rng.uniform(.7, 1.3), 'Deep_Basalt', top='Deep_BasaltTop', bv=.04)
        xform(o, (0, 0, 0), (90, 0, 0)); xform(o, (d*math.cos(a), d*math.sin(a), .36), (0, 0, math.degrees(a) + rng.uniform(-40, 40))); P.append(o)
    P.append(rock_blob('scree', (6.6, 6.0, .7), 'Deep_Basalt', 3, 3, 14, nz=.2, cut=-.2, loc=(0, 0, -.15)))
    hot_cracks(P, rng, 6, 2.6)
    o = join(P, 'basalt_columns_a'); to_base([o], z0=0); finish('basalt_columns_a', [o], ao=(1.0, 24), ground=0)

if want('basalt_columns_b'):
    reset(); rng = random.Random(7)
    cells = [(i, j) for i in range(-4, 5) for j in range(-1, 3)]
    P = cluster(rng, cells, lambda x, y: 1.6 + (x + 3.5)*.42 + rng.uniform(-.25, .25) - .25*abs(y - .8), 1)   # stepped causeway rising to the right
    P.append(rock_blob('scree', (8.4, 4.4, .6), 'Deep_Basalt', 5, 3, 14, nz=.2, cut=-.2, loc=(0, .7, -.15)))
    hot_cracks(P, rng, 4, 2.0)
    o = join(P, 'basalt_columns_b'); to_base([o], z0=0); finish('basalt_columns_b', [o], ao=(1.0, 24), ground=0)

if want('lava_pool'):
    reset(); rng = random.Random(4); P = []; R = 2.4; n = 40
    outline = [(R*(1 + .14*math.sin(3*a + 1) + .07*math.sin(7*a))*math.cos(a), R*(1 + .14*math.sin(3*a + 1) + .07*math.sin(7*a))*math.sin(a)*.82)
               for a in [2*math.pi*i/n for i in range(n)]]
    bm = bmesh.new(); vs = [bm.verts.new((x, y, .12)) for x, y in outline]; f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f]); me = bpy.data.meshes.new('lava'); bm.to_mesh(me); bm.free(); lava = link(me, 'Lava', 'Lava'); P.append(lava)
    # dark crust rafts with glowing hot rims
    for k in range(15):
        a = rng.uniform(0, 6.3); d = rng.uniform(0, R*.7); cx, cy = d*math.cos(a), d*math.sin(a)*.8; sz = rng.uniform(.5, 1.1)
        cr = rock_hull('crust', (sz, sz*rng.uniform(.6, 1), .16), 'Deep_LavaCrust', 20 + k, n=14, bev=.02, loc=(cx, cy, .14), rot=(0, 0, rng.uniform(0, 180)))
        P.append(cr); hot = rock_hull('hot', (sz*1.14, sz*rng.uniform(.72, 1.1), .05), 'Deep_Glow_LavaHot', 20 + k, n=14, bev=0, loc=(cx, cy, .125), rot=(0, 0, rng.uniform(0, 180)))
        P.append(hot)
    for k in range(5):   # bubbles
        a = rng.uniform(0, 6.3); d = rng.uniform(.2, R*.7); r = rng.uniform(.08, .22)
        P.append(sphere('bub', r, 'Deep_Glow_LavaHot', (d*math.cos(a), d*math.sin(a)*.8, .1), (1, 1, .6), u=12, v=8))
    # basalt rim boulders, inner faces glowing hot where they touch the lava
    for k in range(16):
        a = 2*math.pi*k/16 + rng.uniform(-.1, .1); x, y = outline[int(a/(2*math.pi)*n) % n]; s = rng.uniform(.6, 1.2)
        o = rock_blob('rim', (s*1.3, s, s*.7), 'Deep_Basalt', 30 + k, 2, 9, nz=.15, cut=-.3, loc=(x*1.08, y*1.08, 0), rot=(0, 0, math.degrees(a)))
        face_mats(o, ['Deep_Basalt', 'Deep_Glow_Ember'], lambda c, nn, a=a: 1 if (c.z < .2 and (c.x*math.cos(a) + c.y*math.sin(a)*1.2) < R*.95) else 0)
        P.append(o)
    P.append(rock_blob('bed', (R*2.9, R*2.5, .5), 'Deep_LavaCrust', 9, 3, 12, nz=.1, cut=-.2, loc=(0, 0, -.12)))
    o = join([p for p in P if p is not lava], 'lava_pool'); to_base([o, lava], z0=0); finish('lava_pool', [o, lava], ao=(.8, 24), ground=0, cam_dir=(1.4, -2.0, 1.6))
