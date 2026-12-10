"""Fossil Reef set pieces (stratum 4): a giant whale rib cage you walk through, and a 3 m ammonite set in a limestone block."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

def weather(o, seed=0, k=.25):
    face_mats(o, ['Deep_Bone', 'Deep_BoneDark'], lambda c, n: 1 if fbm3(c*.35, 2, seed) > k else 0, only=['Deep_Bone'])

def vertebra(x, z, s=1.0, up=True):
    P = [cyl('c', .34*s, .42*s, 'Deep_Bone', loc=(x, 0, z), rot=(0, 90, 0), n=16, bv=.05*s)]
    for sx in (-1, 1): P.append(cyl('e', .30*s, .05*s, 'Deep_BoneDark', loc=(x + sx*.23*s, 0, z), rot=(0, 90, 0), n=16, bv=.015))
    sp = [(x, 0, z + .2*s), (x - .06*s, 0, z + .7*s), (x - .16*s, 0, z + 1.05*s)]
    P.append(tube('sp', sp, .1*s, 'Deep_Bone', n=8, radii=[.14*s, .09*s, .05*s], smooth_pts=3))
    for sy in (-1, 1): P.append(tube('tp', [(x, sy*.2*s, z), (x, sy*.62*s, z + .06*s), (x + .04*s, sy*.86*s, z + .02*s)], .08*s, 'Deep_Bone', n=8, radii=[.12*s, .08*s, .05*s], smooth_pts=3))
    return P

if want('fossil_whale_ribs'):
    reset(); rng = random.Random(5); P = []; H, W = 6.6, 8.4
    xs = [-4.2 + 8.4*i/8 for i in range(9)]
    # spine: vertebrae along the top, running past the cage at both ends and dipping into the ground
    for i in range(17):
        x = -6.4 + i*.8; t = (x/6.4); z = H + .1 - 2.8*max(0, abs(t) - .62)**1.5*6
        s = 1.05 - .35*max(0, abs(t) - .5)
        if z < -.2: continue
        P += vertebra(x, z, s)
    for k, x in enumerate(xs):
        f = 1 - .32*abs(x/4.2)**2                      # middle ribs biggest
        for sgn in (-1, 1):
            broken = rng.random() < .22
            th1 = rng.uniform(95, 125) if broken else 172
            A = W/2*f; zc = H - (H + .4)/1.97*f; B = (H + .4)/1.97*f*1.0
            pts = []; rad = []
            for j in range(15):
                th = math.radians(8 + (th1 - 8)*j/14)
                pts.append((x + .9*math.sin(th)**1.5, sgn*(.45 + A*math.sin(th)*(1 + .08*math.sin(th*2))), H - .05 - (H + .4)*f*(1 - math.cos(th))/1.97*1.0))
                rad.append(.24*f*(1 - .45*j/14))
            o = tube('rib', pts, .2, 'Deep_Bone', n=12, radii=rad, smooth_pts=3)
            o.data.transform(Matrix.Translation((-x, 0, 0)) ); o.data.transform(Matrix.Diagonal((1, 1, 1, 1))); o.data.update()
            # flatten ribs a little across their sweep
            for v in o.data.vertices: v.co.x = v.co.x*.7
            o.data.transform(Matrix.Translation((x, 0, 0))); o.data.update(); P.append(o)
            if broken:   # the fallen piece lies at the foot
                L = rng.uniform(1.2, 2.2); a = rng.uniform(0, 6.3); bx, by = x + rng.uniform(-.6, .6), sgn*(A*.85)
                P.append(tube('frag', [(bx - math.cos(a)*L/2, by - math.sin(a)*L/2, .12), (bx, by, .2), (bx + math.cos(a)*L/2, by + math.sin(a)*L/2, .1)], .1, 'Deep_Bone', n=10, radii=[.12*f, .15*f, .11*f], smooth_pts=4))
    # limestone mounds swallowing the rib feet
    for sgn in (-1, 1):
        for i in range(6):
            x = -4.8 + i*1.9 + rng.uniform(-.4, .4)
            P.append(rock_blob('m', (rng.uniform(1.8, 2.6), rng.uniform(1.4, 2.0), rng.uniform(.8, 1.4)), 'Deep_Limestone', 40 + i + (sgn > 0)*10, 2, 10, cut=-.2,
                               loc=(x, sgn*(W/2*.86), 0)))
    for i in range(7):
        P.append(rock_hull('ch', (rng.uniform(.4, .9), rng.uniform(.4, .8), rng.uniform(.3, .5)), 'Deep_LimestoneDark', 60 + i, loc=(rng.uniform(-5, 5), rng.choice((-1, 1))*rng.uniform(1.5, 4.6), .1)))
    o = join(P, 'fossil_whale_ribs'); weather(o, 3, .3)
    to_base([o], z0=0); finish('fossil_whale_ribs', [o], ao=(1.6, 24), ground=0, cam_dir=(1.0, -2.2, .9))

if want('ammonite_giant'):
    reset(); P = []
    turns = 3.3; b = .16; Rout = 1.42; th_end = turns*2*math.pi; a = Rout/math.exp(b*th_end)/(1 + .34)
    shrink = 1 - math.exp(-2*math.pi*b); NS, NC = 260, 18
    bm = bmesh.new(); rings = []
    for i in range(NS + 1):
        th = .6 + (th_end - .6)*i/NS; r = a*math.exp(b*th); rt = r*shrink*.70
        rib = 1 + .13*max(0, math.sin(th*4.0))**4 + .025*math.sin(th*13)
        C = Vector((r*math.cos(-th), 0, r*math.sin(-th))); R = Vector((math.cos(-th), 0, math.sin(-th))); Y = Vector((0, 1, 0))
        ring = []
        for j in range(NC):
            ph = 2*math.pi*j/NC; k = rib if math.cos(ph) > -.3 else 1
            ring.append(bm.verts.new(C + R*rt*k*math.cos(ph) + Y*rt*.72*k*math.sin(ph)))
        rings.append(ring)
    for i in range(NS):
        for j in range(NC): bm.faces.new((rings[i][j], rings[i][(j+1) % NC], rings[i+1][(j+1) % NC], rings[i+1][j]))
    bm.faces.new(rings[0][::-1]); ap = bm.faces.new(rings[-1])
    me = bpy.data.meshes.new('shell'); bm.to_mesh(me); bm.free(); sh = link(me, 'shell', 'Deep_Ammonite'); smooth(sh, 60)
    # colour: dark grooves between ribs, worn nacre patches, dark aperture
    def shell_col(c, n):
        th = math.atan2(-c.z, c.x)
        return 2 if fbm3(c*.8, 2, 4) > .3 else 0
    face_mats(sh, ['Deep_Ammonite', 'Deep_AmmoniteDark', 'Deep_Nacre'], shell_col)
    sh.data.polygons[-1].material_index = 1
    xform(sh, (0, -.15, 1.75), (0, 20, 0)); P.append(sh)
    # suture lines (raised wavy ridges) are suggested by thin dark rings every half-turn
    P.append(rock_blob('block', (4.4, 2.0, 2.4), 'Deep_Limestone', 11, 3, 14, nz=.08, cut=-.6, loc=(0, .75, 1.0)))
    P.append(rock_blob('lip', (3.2, 1.4, 1.0), 'Deep_Limestone', 12, 2, 10, cut=-.5, loc=(.2, -.35, .3)))
    rng = random.Random(3)
    for i in range(6): P.append(rock_hull('ch', (rng.uniform(.3, .7), rng.uniform(.3, .6), rng.uniform(.2, .4)), 'Deep_LimestoneDark', 80 + i, loc=(rng.uniform(-2, 2), rng.uniform(-1.4, -.6), .08)))
    o = join(P, 'ammonite_giant')
    to_base([o], z0=0); finish('ammonite_giant', [o], ao=(.8, 24), ground=0, cam_dir=(.9, -2.4, .7))
