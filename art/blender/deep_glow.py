"""Glowmoss Caverns set pieces (stratum 6): giant bioluminescent mushrooms and a hanging curtain of glowing moss.
Caps use Deep_Glow_Cap / Deep_Glow_CapPink, spots Deep_Glow_Spot, strands Moss_Glow (all emissive)."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

def shroom(H, R, lean, rng, capm='Deep_Glow_Cap', seed=0, spots=True):
    """Stem rises H with a gentle S-curve; cap radius R. Returns parts."""
    a = rng.uniform(0, 6.3); lx, ly = math.cos(a)*lean*H, math.sin(a)*lean*H
    pts = [(lx*t*t + .04*H*math.sin(t*3 + seed), ly*t*t, H*t) for t in [i/8 for i in range(9)]]
    rs = R*.16; radii = [rs*(1.7 - .9*t + .35*max(0, 1 - t*6)) for t in [i/8 for i in range(9)]]
    P = [tube('stem', pts, rs, 'Deep_ShroomStem', n=14, radii=radii, smooth_pts=3)]
    top = Vector(pts[-1]); h = R*.62; tilt = (math.degrees(math.atan2(ly, H))*.6, -math.degrees(math.atan2(lx, H))*.6, 0)
    tilt = (-math.degrees(math.atan2(ly, H))*.7, math.degrees(math.atan2(lx, H))*.7, 0)
    prof = [(0, h), (.3*R, .96*h), (.6*R, .80*h), (.82*R, .56*h), (.96*R, .30*h), (1.03*R, .10*h), (1.0*R, -.02*h)]
    cap = lathe('cap', prof, capm, n=40, angle=60)
    gp = [(1.0*R, -.02*h), (.9*R, .02*h), (.6*R, .10*h), (.3*R, .16*h), (rs*.9, .18*h)]
    gill = lathe('gill', gp, 'Deep_ShroomGill', n=40, angle=30)
    for v in gill.data.vertices:   # corrugate the underside into gills
        ang = math.atan2(v.co.y, v.co.x); rr = math.hypot(v.co.x, v.co.y)
        if rr > rs*1.2: v.co.z += .035*R*(.5 + .5*math.cos(ang*20))*min(1, (R - rr)/(R*.15) + .3)
    parts = [cap, gill]
    if spots:
        for k in range(int(6 + R*4)):
            th = rng.uniform(0, 6.3); u = rng.uniform(.15, .85); r = u*R*.98; z = h*(1 - u**2*.85) + .01
            s = rng.uniform(.06, .13)*R
            sp = sphere('spot', s, 'Deep_Glow_Spot', (r*math.cos(th), r*math.sin(th), z), (1, 1, .35), u=10, v=6)
            nrm = Vector((r*math.cos(th)/R, r*math.sin(th)/R, 1.2)).normalized(); q = Vector((0, 0, 1)).rotation_difference(nrm)
            sp.data.transform(Matrix.Translation(sp.data.vertices[0].co*0 + Vector((r*math.cos(th), r*math.sin(th), z))) @ q.to_matrix().to_4x4() @ Matrix.Translation(-Vector((r*math.cos(th), r*math.sin(th), z))))
            parts.append(sp)
    for p in parts: xform(p, (0, 0, 0), tilt); xform(p, tuple(top - Vector((0, 0, h*.1))))
    return P + parts

def mound(P, rng, R, seed):
    o = rock_blob('mound', (R*2, R*1.8, R*.7), 'Deep_CaveRock', seed, 2, 10, nz=.2, cut=-.2, loc=(0, 0, -.1))
    face_mats(o, ['Deep_CaveRock', 'Deep_Moss'], lambda c, n: 1 if n.z > .45 and fbm3(c*1.5, 2, seed) > -.15 else 0); P.append(o)
    for k in range(int(10*R)):
        a = rng.uniform(0, 6.3); d = rng.uniform(.3, 1.0)*R
        P.append(sphere('nub', rng.uniform(.03, .07), 'Deep_Glow_Spot', (d*math.cos(a), d*math.sin(a)*.9, .12 + R*.18*(1 - d/R)), u=8, v=6))

if want('glowshroom_a'):
    reset(); rng = random.Random(1); P = shroom(3.4, 1.6, .12, rng, seed=1); mound(P, rng, 1.3, 3)
    o = join(P, 'glowshroom_a'); to_base([o], z0=0); finish('glowshroom_a', [o], ao=(.8, 24), ground=0)

if want('glowshroom_b'):
    reset(); rng = random.Random(2); P = []
    for (x, y, H, R, l) in ((0, 0, 2.3, 1.05, .1), (1.0, .5, 1.6, .75, .25), (-.8, .6, 1.05, .55, .3)):
        for p in shroom(H, R, l, rng, seed=int(H*10)): xform(p, (x, y, 0)); P.append(p)
    mound(P, rng, 1.5, 4)
    o = join(P, 'glowshroom_b'); to_base([o], z0=0); finish('glowshroom_b', [o], ao=(.6, 24), ground=0)

if want('glowshroom_c'):
    reset(); rng = random.Random(3); P = []
    for (x, y, H, R, l) in ((0, 0, .95, .42, .15), (.45, .2, .7, .32, .3), (-.35, .3, .55, .28, .35), (.15, -.4, .45, .24, .4), (-.4, -.25, .3, .18, .45)):
        for p in shroom(H, R, l, rng, 'Deep_Glow_CapPink', seed=int(H*20)): xform(p, (x, y, 0)); P.append(p)
    mound(P, rng, .8, 5)
    o = join(P, 'glowshroom_c'); to_base([o], z0=0); finish('glowshroom_c', [o], ao=(.4, 24), ground=0)

if want('moss_curtain'):
    reset(); rng = random.Random(6); P = []; Wd = 3.6
    ledge = rock_blob('ledge', (Wd + .6, 1.3, .7), 'Deep_CaveRock', 7, 3, 14, nz=.15, loc=(0, 0, .2))
    face_mats(ledge, ['Deep_CaveRock', 'Deep_Moss', 'Deep_CaveRockDark'], lambda c, n: 1 if n.z > .3 else (2 if n.z < -.4 else 0)); P.append(ledge)
    for k in range(46):
        x = rng.uniform(-Wd/2, Wd/2); y = rng.uniform(-.45, .35); L = rng.uniform(.8, 3.0)*(1 - .4*abs(x)/Wd*2)
        sway = rng.uniform(-.15, .15); pts = [(x + sway*math.sin(t*2.5)*t, y - .08*t*t, -.05 - L*t) for t in [i/10 for i in range(11)]]
        r0 = rng.uniform(.018, .035)
        P.append(tube('strand', pts, r0, 'Moss_Glow', n=5, radii=[r0*(1 - .6*i/10) for i in range(11)]))
        for b in range(rng.randint(0, 2)):
            t = rng.uniform(.3, .95); p = pts[int(t*10)]
            P.append(sphere('bead', r0*rng.uniform(1.5, 2.1), 'Moss_Glow', p, u=8, v=6))
        P.append(sphere('tip', r0*1.7, 'Deep_Glow_Spot' if rng.random() < .4 else 'Moss_Glow', pts[-1], (1, 1, 1.4), u=8, v=6))
    o = join(P, 'moss_curtain'); lo, hi = bounds([o]); o.data.transform(Matrix.Translation((0, 0, -hi.z))); o.data.update()
    finish('moss_curtain', [o], ao=(.4, 20), cam_dir=(.8, -2.4, .2))
