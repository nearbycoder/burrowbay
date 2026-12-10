"""The Heartstone finale (stratum 10): the 30 m heart chamber shell (faces inward, oculus in the roof for the way in),
the Heartpearl in its coral cradle (the pearl itself is the emissive child `Glow`), and a decorative tendril cluster."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

def tendril(P, base, height, rng, r0=.16, curl=1.0, lean=(0, 0), bulb=True, wrap=None, seg=26):
    """An S-curved, tapering coral tendril ending in a curl and a glowing bulb; studded with little pearly polyps."""
    a = rng.uniform(0, 6.3); pts = []
    for i in range(seg + 1):
        t = i/seg; z = height*t
        sway = .25*height*math.sin(t*math.pi*1.2 + a)*t
        x = base[0] + lean[0]*t*t*height + sway*math.cos(a + 1.3); y = base[1] + lean[1]*t*t*height + sway*math.sin(a + 1.3)
        if wrap is not None:   # hug a sphere: push points out of it
            c, R = wrap; p = Vector((x, y, base[2] + z)) - c
            if p.length < R*1.08: p = p.normalized()*R*1.08
            x, y, zz = (c + p); z = zz - base[2]
        pts.append(Vector((x, y, base[2] + z)))
    # tip curl
    d = (pts[-1] - pts[-3]).normalized(); side = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < .99 else Vector((1, 0, 0))
    R = .22*height*.25*curl; c0 = pts[-1] + side*R
    for k in range(1, 10):
        ang = k/9*math.pi*1.4; pts.append(c0 - side*R*math.cos(ang)*(1 - k*.05) + d*R*math.sin(ang)*(1 - k*.05) - Vector((0, 0, R*.25*k/9)))
    n = len(pts); radii = [r0*(1 - .82*(i/(n - 1))**1.1) + .012 for i in range(n)]
    P.append(tube('tendril', pts, r0, 'Deep_HeartCoral', n=8, radii=radii))
    if bulb: P.append(sphere('bulb', radii[-1]*2.6 + .02, 'Deep_Glow_Heart', tuple(pts[-1]), u=12, v=8))
    for k in range(int(height*1.5)):
        i = rng.randint(2, seg - 2); p = pts[i]; q = pts[i + 1] - pts[i]; s = q.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), .3))).normalized()
        P.append(sphere('polyp', radii[i]*rng.uniform(.35, .55), 'Deep_HeartRock', tuple(p + s*radii[i]*.95), u=10, v=6))
    return pts

if want('heartpearl'):
    reset(); rng = random.Random(7); P = []; pr = 1.5; pc = Vector((0, 0, pr + .55))
    # cradle: a soft mound and a ring of nacre petals cupping the pearl
    base = rock_blob('mound', (3.4, 3.2, 1.0), 'Deep_HeartFlesh', 3, 3, 10, nz=.12, cut=-.4, loc=(0, 0, .12)); P.append(base)
    for k in range(8):   # lotus of nacre petals
        a = 2*math.pi*k/8 + .2; d = pr*.78
        pet = sphere('petal', 1, 'Deep_HeartRock', (0, 0, 0), (.42, .09, .9), u=20, v=12)
        xform(pet, (0, 0, .55), (-42, 0, 0)); xform(pet, (0, 0, 0), (0, 0, math.degrees(a) + 90))
        xform(pet, (d*math.cos(a), d*math.sin(a), .55)); P.append(pet)
    # tendrils spiral up around the lower half of the pearl and curl outward, like a hand cupping it
    for k in range(12):
        a0 = 2*math.pi*k/12; turn = rng.uniform(.7, .95); top = rng.uniform(.05, .45); pts = []
        for i in range(22):
            t = i/21; el = -1.15 + (top + 1.15)*t; ang = a0 + turn*t
            rr = pr*(1.07 + .05*math.sin(t*9 + k)) if t > .12 else pr*1.07 + (1 - t/.12)*.5
            pts.append(pc + Vector((rr*math.cos(el)*math.cos(ang), rr*math.cos(el)*math.sin(ang), rr*math.sin(el))))
        out = (pts[-1] - pc).normalized(); fwd = (pts[-1] - pts[-2]).normalized(); Rc = .22
        for j in range(1, 9):
            g = j/8*math.pi*1.3; pts.append(pts[21] + fwd*Rc*math.sin(g) + out*Rc*(1 - math.cos(g)))
        n = len(pts); r0 = rng.uniform(.09, .13); radii = [r0*(1 - .75*(i/(n - 1))**1.2) + .012 for i in range(n)]
        P.append(tube('tendril', pts, r0, 'Deep_HeartCoral', n=10, radii=radii))
        P.append(sphere('bulb', .07, 'Deep_Glow_Heart', tuple(pts[-1]), u=12, v=8))
        for i in (5, 10, 15):
            if rng.random() < .6:
                q = (pts[i] - pc).normalized(); P.append(sphere('polyp', radii[i]*.45, 'Deep_HeartRock', tuple(pts[i] + q*radii[i]*.8), u=10, v=6))
    for k in range(14):
        a = rng.uniform(0, 6.3); d = rng.uniform(1.4, 1.8)
        P.append(sphere('seed', rng.uniform(.06, .13), 'Heart_Pearl', (d*math.cos(a), d*math.sin(a), .25 + rng.uniform(0, .2)), u=12, v=8))
    cradle = join(P, 'Cradle')
    glow = sphere('Glow', pr, 'Deep_Glow_Pearl', tuple(pc), u=48, v=32)
    for o in (cradle, glow): o.data.transform(Matrix.Translation((0, 0, 0))); o.data.update()
    origin_to(glow, pc)
    finish('heartpearl', [cradle, glow], ao=(.6, 24), ground=0, cam_dir=(1.2, -2.4, .9))

if want('heart_tendril'):
    reset(); rng = random.Random(9); P = []
    P.append(rock_blob('mound', (1.6, 1.4, .6), 'Deep_HeartFlesh', 4, 2, 10, nz=.15, cut=-.3, loc=(0, 0, .05)))
    for k, h in enumerate((3.4, 2.6, 2.1, 1.5, 1.1)):
        a = 2*math.pi*k/5 + rng.uniform(-.3, .3); d = .25 + .1*k
        tendril(P, (d*math.cos(a), d*math.sin(a), .15), h, rng, r0=.17 - .02*k, lean=(math.cos(a)*.25, math.sin(a)*.25))
    o = join(P, 'heart_tendril'); to_base([o], z0=0); finish('heart_tendril', [o], ao=(.5, 24), ground=0)

if want('heart_chamber'):
    reset(); rng = random.Random(3); R = 15.0; H = 16.5; ocul = 3.2
    prof = [(R*.995, -.3), (R, 0), (R*1.03, 2.0), (R*1.035, 4.0), (R*1.0, 6.5), (R*.94, 8.8), (R*.83, 11.0), (R*.68, 13.0), (R*.5, 14.6), (R*.33, 15.7), (ocul + .8, 16.3), (ocul, 16.5)]
    # densify the profile for smooth lumps
    dense = []
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        for k in range(3): t = k/3; dense.append((r0 + (r1 - r0)*t, z0 + (z1 - z0)*t))
    dense.append(prof[-1])
    wall = lathe('wall', dense, 'Deep_HeartRock', n=96, angle=70)
    for p in wall.data.polygons: pass
    # make the wall face inwards and lumpy
    me = wall.data
    for v in me.vertices:
        rr = math.hypot(v.co.x, v.co.y); a = math.atan2(v.co.y, v.co.x)
        bump = .55*fbm3((v.co.x*.18, v.co.y*.18, v.co.z*.22), 3, 2) + .25*math.sin(a*24)*min(1, v.co.z/2)*(1 - v.co.z/H)
        if rr > ocul + .1: v.co.x += math.cos(a)*bump; v.co.y += math.sin(a)*bump
    me.update()
    # orientation: normals should point to the axis
    p = me.polygons[len(me.polygons)//3]
    if p.normal.dot(Vector((-p.center.x, -p.center.y, 0)).normalized()) < 0: me.flip_normals(); me.update()
    face_mats(wall, ['Deep_HeartRock', 'Deep_HeartRockDark'], lambda c, n: 1 if fbm3(c*.12, 3, 5) > .22 else 0)
    # outer skin and oculus lip so the shell is closed
    outer = lathe('outer', [(R + 1.6, -.3), (R + 1.8, 6), (R*.75 + 1.4, 12.5), (ocul + 1.6, 17.6), (ocul, 17.4), (ocul, 16.5)], 'Deep_HeartRockDark', n=48, angle=60)
    pp = outer.data.polygons[0]
    if pp.normal.dot(Vector((pp.center.x, pp.center.y, 0)).normalized()) < 0: outer.data.flip_normals(); outer.data.update()
    P = [wall, outer]
    P.append(torus('oculus', ocul + .1, .35, 'Deep_HeartCoral', loc=(0, 0, 16.55), n=48, k=10))
    # ribs: 24 meridians standing proud of the wall, glowing veins between them
    ribprof = [(R*.995 - .15, 0.0), (R*1.03 - .25, 2.0), (R*1.035 - .3, 4.0), (R - .35, 6.5), (R*.94 - .35, 8.8), (R*.83 - .3, 11.0), (R*.68 - .28, 13.0), (R*.5 - .25, 14.6), (R*.33 - .2, 15.7), (ocul + .5, 16.2)]
    for k in range(24):
        a = 2*math.pi*k/24; pts = [(r*math.cos(a), r*math.sin(a), z) for r, z in ribprof]
        P.append(tube('rib', pts, .5, 'Deep_HeartRock', n=8, radii=[.62, .58, .54, .5, .46, .42, .38, .32, .26, .2], smooth_pts=4))
        b = a + math.pi/24
        vp = [((rf - .05)*math.cos(b + .018*math.sin(z*.6 + k)), (rf - .05)*math.sin(b + .018*math.sin(z*.6 + k)), z) for rf, z in ribprof[:8]]
        P.append(tube('vein', vp, .1, 'Deep_Glow_Heart', n=6, radii=[.16, .14, .13, .12, .11, .1, .08, .05], smooth_pts=4))
    # floor: a shallow pearly bowl with growth rings and a dais for the Heartpearl
    fl = lathe('floor', [(0, .85), (2.6, .85), (3.2, .7), (3.6, .3), (6, .15), (10, .05), (R*.995, -.3)][::-1], 'Deep_HeartRock', n=96, angle=40)
    pp = fl.data.polygons[0]
    if pp.normal.z < 0: fl.data.flip_normals(); fl.data.update()
    P.append(fl)
    for r in (4.8, 7.2, 9.8, 12.4): P.append(torus('ring', r, .14, 'Deep_HeartRockDark', loc=(0, 0, .2*(1 - r/R) + .02), n=96, k=6, scale=(1, 1, .5)))
    P.append(torus('daisring', 3.0, .22, 'Deep_HeartCoral', loc=(0, 0, .78), n=64, k=8))
    for k in range(10):   # tendril clusters around the base of the wall
        a = 2*math.pi*(k + .5)/10; d = R*.86
        for j in range(2):
            tendril(P, (d*math.cos(a) + rng.uniform(-.6, .6), d*math.sin(a) + rng.uniform(-.6, .6), 0), rng.uniform(1.6, 3.2), rng, r0=rng.uniform(.12, .2),
                    lean=(-math.cos(a)*.3, -math.sin(a)*.3))
    for k in range(36):
        a = rng.uniform(0, 6.3); d = rng.uniform(4, 13.5)
        P.append(sphere('seed', rng.uniform(.08, .2), 'Heart_Pearl', (d*math.cos(a), d*math.sin(a), .12), (1, 1, .7), u=10, v=6))
    o = join(P, 'heart_chamber'); to_base([o], z0=0)
    finish('heart_chamber', [o], ao=(3.0, 16), prev=False)
    # preview: a cut-away (front half removed, after export) so the inside reads
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < -1.0], context='FACES'); bm.to_mesh(o.data); bm.free()
    show('heart_chamber', [o], cam_dir=(0.0, -1.0, .35), fill=.95)
