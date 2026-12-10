"""Marge Tolliver of Shell & Sell: stout, brisk and secretly soft. Curly red-grey hair under a polka-dot bandana, berry dress,
cream apron with scallop-shell pockets, half-moon reading glasses on a chain. blender -b --factory-startup -P char_marge.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ID = 'marge'; SKIN = 'Char_SkinWarm'; HAIR = 'Char_HairRedGrey'; H = 1.68
NECK = (0, .02, 1.20); HEAD = (0, .02, 1.26)
ARMS = {s: arm_joints((s*.252, .015, 1.170), .255, .235, 24, s, .07, .045) for s in (1, -1)}
LEGS = {s: ((s*.115, 0, .76), (s*.122, -.01, .095)) for s in (1, -1)}

# ---------- head ----------
cran = ell((0, .020, 1.470), (.150, .152, .158))
cheek = lr(ell((.070, -.072, 1.385), (.084, .082, .072)))
chin = ell((0, -.070, 1.330), (.078, .070, .052))
nose = U(.012, ell((0, -.168, 1.418), (.027, .025, .025)), ell((0, -.150, 1.440), (.016, .022, .024)))
ear = lr(ell((.150, .020, 1.420), (.024, .034, .044)))
BASE = U(.010, U(.040, cran, cheek, chin), nose, ear)
FACE = Face(BASE, SKIN, (-.20, -.24, 1.25), (.20, .20, 1.64), tris=3000,
            eye=dict(x=.058, z=1.456, R=.0335, sc=(1, .62, 1.10), iris='Iris_Green', sink=.45, lid=(24, -6, -60), lashr=.0032),
            mouth=dict(z=1.352, w=.033, open=.024, smile=.12, lip=.0058, lip_m='Char_Dress', teeth=.009),
            brow=dict(pts={'L': [(.024, 1.506), (.052, 1.526), (.086, 1.528), (.112, 1.512)], 'R': [(.024, 1.502), (.052, 1.512), (.086, 1.512), (.112, 1.500)]},
                      radii=[.0070, .0110, .0100, .0050], m='Char_HairChestnut', flat=1.6), blush=(.080, 1.395, .026), lashes=2)

def hair_and_bandana():
    P = []
    cover = both(grow(U(.02, cran, ell((0, .07, 1.43), (.13, .11, .12))), .024), lambda p: 1.565-.60*np.maximum(p[:, 1]+.04, 0)-p[:, 2], .01)
    knot = U(.012, ell((0, -.050, 1.625), (.030, .026, .026)), ell((.040, -.045, 1.648), (.032, .018, .022), (0, -35, 0)), ell((-.040, -.045, 1.648), (.032, .018, .022), (0, 35, 0)))
    band = U(.012, cover, knot)
    P.append(sc('bandana', band, (-.19, -.20, 1.33), (.19, .20, 1.69), .0042, 'Char_Bandana', 1500, paint=[(dots(.034, .0072, (.003, .0, .002)), 'Paint_White')]))
    # hair: a full curly mass under the scarf - fringe on the brow, bunches over the ears, a bun at the nape
    mass = both(grow(U(.03, cran, ell((0, .06, 1.40), (.135, .12, .10))), .020), lambda p: p[:, 2]-1.56, .01)
    mass = both(mass, ell((0, .035, 1.44), (.185, .195, .175)), .03)
    mass = both(mass, lambda p: 1.335-p[:, 2]+.05*np.maximum(-p[:, 1], 0), .01)
    mass = cut(mass, ell((0, -.20, 1.40), (.150, .150, .155)), .015)
    C = []
    rj = np.random.default_rng(11)
    for i, z in enumerate(np.linspace(1.34, 1.50, 5)):
        for a in np.radians(np.linspace(-112, 112, 12)+i*9+rj.uniform(-6, 6, 12)):
            C.append((math.sin(a)*.3, math.cos(a)*.3, z+rj.uniform(-.012, .012)))
    for a in np.linspace(-.9, .9, 7): C.append((.4*math.sin(a), -.4*math.cos(a), 1.552+.008*abs(a)))
    pts = []
    for c in C:
        p0 = A3((0, .02, c[2])); d = A3(c)-p0; d[2] = 0; d /= np.linalg.norm(d); q = hit(mass, [tuple(p0+d*.4)], tuple(-d))[0]; pts.append(A3(q))
    rng = np.random.default_rng(4)
    f = U(.008, mass, *[ell(tuple(q), (r, r, r*1.15)) for q, r in zip(pts, rng.uniform(.022, .031, len(pts)))])
    f = U(.01, f, ell((0, .135, 1.40), (.07, .06, .06)))
    f = cut(f, ell((0, -.20, 1.42), (.120, .10, .085)), .01)
    f = both(f, lambda p: p[:, 2]-(1.569-.60*np.maximum(p[:, 1]+.04, 0)), .006)      # tucked under the scarf
    P.append(sc('curls', f, (-.24, -.20, 1.28), (.24, .24, 1.62), .0045, HAIR, 2000))
    return P

def glasses():
    """Half-moon readers low on the nose, with a bead chain looping behind the neck."""
    P = []; zc = 1.432; yc = -.172
    for s in (1, -1):
        cx = s*.044; pts = [(cx+.029*math.cos(a), yc+.004*abs(math.cos(a)), zc-.023*math.sin(a)) for a in np.linspace(0, math.pi, 11)]
        pts = pts+[(cx-.029, yc, zc), (cx+.029, yc, zc)]
        P.append(tube('rim', pts, .0026, 'Gold', 6, closed=True))
        P.append(tube('temple', [(s*.073, yc+.002, zc), (s*.120, -.10, zc+.022), (s*.150, -.01, 1.448), (s*.156, .04, 1.432)], .0022, 'Gold', 5, smooth_pts=3))
    P.append(tube('bridge', [(-.016, yc+.001, zc+.001), (0, yc-.004, zc+.010), (.016, yc+.001, zc+.001)], .0024, 'Gold', 5, smooth_pts=3))
    ch = [(.152, .03, 1.434), (.150, .045, 1.36), (.12, .07, 1.25), (0, .10, 1.205), (-.12, .07, 1.25), (-.150, .045, 1.36), (-.152, .03, 1.434)]
    P.append(tube('chain', ch, .0022, 'Gold', 5, smooth_pts=4))
    return P

# ---------- body ----------
TORSO = U(.07, ell((0, -.005, 1.045), (.232, .180, .165)), lr(ell((.080, -.092, 1.055), (.098, .085, .076))), ell((0, -.020, .925), (.245, .195, .120)),
          lr(ell((.155, .010, 1.140), (.090, .085, .058))), cap((0, .02, 1.12), (0, .02, 1.22), .072, .066))
BIB = poly2d([(-.115, 1.115), (.115, 1.115), (.135, .86), (-.135, .86)])
def torso():
    paint = [(lambda p: np.minimum(-BIB(p)+.009, -p[:, 1]), 'Char_ApronTrim'), (lambda p: np.minimum(-BIB(p), -p[:, 1]), 'Char_Apron'),
             (lambda p: np.minimum(.015-np.abs(np.abs(p[:, 0])-.095), p[:, 2]-1.11), 'Char_Apron')]
    T = U(.01, TORSO, slab(TORSO, lambda p: np.maximum(BIB(p), p[:, 1]), .006, .002))
    P = [sc('torso', T, (-.32, -.28, .78), (.32, .26, 1.28), .0050, 'Char_Dress', 2200, paint)]
    collar = rev('collar', [(.070, 1.180), (.092, 1.170), (.112, 1.160), (.116, 1.168), (.100, 1.186), (.074, 1.196)], 'Char_Apron', 40, lambda a, j: 1+.10*abs(math.sin(a*6))**2*(j in (2, 3)), (0, .018, 0), angle=70)
    P.append(collar)
    P.append(shell_shape((0, -.168, 1.115), .022, 'Shell_Pink', tilt=0, tris=160))      # brooch
    return P
def shell_shape(c, r, m, tilt=0, n=7, normal=(0, -1, 0), tris=400):
    """Little scallop shell: a ribbed fan with a hinge."""
    f = lambda P: np.maximum(np.maximum(nrm(P[:, [0, 2]]-A3((0, -r*.55)))-r, -(P[:, 2]+r*.55-r*.15) + np.abs(P[:, 0])*.0), np.abs(P[:, 1])-r*.22*(.6+.4*np.abs(np.cos(np.arctan2(P[:, 0], P[:, 2]+r*.55)*n))))
    fan = U(.003, lambda P: f(P), rbox((0, 0, -r*.62), (r*.55, r*.18, r*.28), r*.06))
    M = basis(c, (1, 0, 0), (0, 1, 0), (0, 0, 1)) @ Matrix.Rotation(math.radians(tilt), 4, 'Y')
    lo, hi = box_of((-r*1.3, -r*.5, -r*1.5), (r*1.3, r*.5, r*1.3), M); return sc('shell', place(fan, M), lo, hi, r/14, m, tris)
def skirt():
    sk = lambda p: cap((0, .0, .93), (0, .005, .50), .240, .300)(p*A3((1, 1.10, 1)))
    shell = both(both(sk, lambda p: -(sk(p)+.012), .002), both(half((0, 0, 1), .95), half((0, 0, -1), -.47), .002), .004)
    APR = poly2d([(-.18, .90), (.18, .90), (.21, .57), (-.21, .57)])
    P = [sc('skirt', shell, (-.36, -.34, .44), (.36, .34, .97), .0060, 'Char_Dress', 1500)]
    apron = both(both(grow(sk, .009), lambda p: -sk(p)-.002, .002), lambda p: np.maximum(APR(p), p[:, 1]), .003)
    P.append(sc('apron', apron, (-.30, -.36, .52), (.30, 0, .93), .0040, 'Char_Apron', 900))
    out = [(-.18, .895), (-.21, .57), (.21, .57), (.18, .895)]; Q = []
    for (x0, z0), (x1, z1) in zip(out, out[1:]): Q += [(x0+(x1-x0)*u, -.6, z0+(z1-z0)*u) for u in np.linspace(0, 1, 12)[:-1]]
    Q.append((out[-1][0], -.6, out[-1][1])); P.append(tube('trim', [tuple(q) for q in hit(sk, Q, (0, 1, 0), .010)], .0055, 'Char_ApronTrim', 6))
    P.append(hug('tie', sk, .905, [(-.016, .000), (-.012, .007), (.012, .007), (.016, .0)], 'Char_Apron', 40, angle=70))
    for s in (1, -1):
        q = hit(sk, [(s*.10, -.5, .69)], (0, 1, 0), .016)[0]; P.append(shell_shape(tuple(q), .068, 'Shell_Pink', s*8, tris=320))
        P.append(tube('bow', [(s*.02, .17, .91), (s*.07, .20, .88), (s*.09, .21, .84)], .010, 'Char_Apron', 8, smooth_pts=2))
    P.append(sc('pelvis', ell((0, 0, .80), (.17, .13, .10)), (-.2, -.16, .68), (.2, .16, .92), .008, 'Char_Dress', 160))
    return P

def arms():
    out = {}
    for s in (1, -1):
        S, E, W = ARMS[s]; P = std_arm(s, S, E, W, SKIN, SKIN, SKIN, ru=(.060, .052), rf=(.054, .046), hs=1.0, curl=(.38, .48, .56))
        puff = sc('puff', U(.03, ell(tuple(S+A3((s*.012, 0, -.025))), (.078, .076, .085)), cap(tuple(S), tuple(S+(E-S)*.45), .068, .066)), S-.15, S+.15, .006, 'Char_Dress', 320)
        P['Arm'].append(puff); P['Arm'].append(ringband(S, E, .45, .067, .018, 'Char_Apron', puff=.003)); out[s] = P
    return out
def legs():
    return {s: std_leg(s, LEGS[s][0], LEGS[s][1], SKIN, 'Char_BootBrown', 'Char_Sole', r=(.082, .064), shoe_kw=dict(w=.072, L=.13, h=.072), top=.62) for s in (1, -1)}

HX = scale_about((0, .02, 1.22), 1.22); GX = Matrix.Diagonal((.96, .96, .96, 1))
def build():
    r = Rig(ID); skeleton(r, (0, 0, .82), (0, 0, .87), NECK, HEAD, ARMS, LEGS)
    L = legs()
    for s in (1, -1): L[s][1].append(ringband((s*.112, -.01, .07), (s*.112, -.01, .20), .45, .060, .03, 'Char_Apron', puff=.003))
    add_limbs(r, arms(), L)
    face_rig(r, FACE)
    r.add('Head', hair_and_bandana()+glasses(), 'Head_Hair')
    r.add('Neck', capsule('neck', (0, .02, 1.18), (0, .02, 1.32), .066, .064, SKIN, .007, 220))
    r.add('Torso', torso()); r.add('Hips', skirt())
    r.xform_group(HEADS, HX); r.xform_group(list(r.P), GX)
    return r.build()

MOODS = {
 'neutral':   dict(pose=lambda r: cross_arms(r), head=(0, 0, 4)),
 'happy':     dict(lid=(30, 4, -20), look=(0, 3), brow=((.010, 6), (.012, 6)), mouth=dict(open=.040, smile=.65, w=.040), head=(-4, -6, 0)),
 'angry':     dict(lid=(10, -16, -54), pupil=.8, brow=((-.010, -22), (-.008, -20)), mouth=dict(open=.012, smile=-.35, w=.028, teeth=.007, lowteeth=.006), head=(4, 0, -6), pose=lambda r: cross_arms(r)),
 'sad':       dict(lid=(14, 20, -58), look=(4, -8), pupil=1.15, brow=((.004, 18), (.002, 16)), mouth=dict(open=.0, smile=-.40, w=.026), head=(8, 6, 0)),
 'surprised': dict(lid=(55, 0, -76), look=(0, 2), pupil=.7, brow=((.018, 0), (.022, 2)), eyes=1.1, mouth=dict(open=.050, smile=-.05, w=.022, shape=.6), head=(-6, 0, 0)),
 'thinking':  dict(lid=(18, -2, -56), look=(-14, 12), brow=((.014, 6), (-.008, -10)), mouth=dict(open=.0, smile=.05, asym=-.45, w=.026), head=(-3, 8, -6), pose=lambda r: cross_arms(r)),
}

if __name__ == '__main__':
    run(ID, build, H, FACE, MOODS, tuple(GX @ HX @ Vector((0, 0, 1.37))), mouth_f=None, hx=GX @ HX, d=2.2)
