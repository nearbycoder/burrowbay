"""Captain Hollis "Barnacle" Pike: tall, barrel-chested harbour master. White beard, captain's cap, navy peacoat with brass
buttons, a barnacle-crusted pipe and one bushy eyebrow forever cocked. blender -b --factory-startup -P char_pike.py
(VIEW=prev renders only the full-body preview; NOPORT=1 skips portraits)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ID = 'pike'; SKIN = 'Char_SkinRuddy'; HAIR = 'Char_HairWhite'; H = 1.93
HC = A3((0, .0, 1.625))
SH = {1: A3((.275, .015, 1.335)), -1: A3((-.275, .015, 1.335))}
def arm_pts(s):
    S = SH[s]; E = S+A3((s*.30*math.sin(math.radians(17)), .01, -.30*math.cos(math.radians(17)))); W = E+A3((s*.05, -.075, -.255)); return S, E, W

# ---------- head ----------
cran = ell((0, .015, 1.650), (.158, .165, .172))
jaw = ell((0, -.025, 1.545), (.138, .135, .105))
cheek = lr(ell((.074, -.098, 1.585), (.066, .058, .050)))
nose = U(.016, ell((0, -.190, 1.592), (.041, .036, .037)), ell((0, -.160, 1.618), (.022, .030, .032)))
ear = lr(U(.01, ell((.158, .020, 1.615), (.028, .040, .056), (0, 0, -12)), ell((.150, .030, 1.585), (.020, .024, .022))))
BASE = U(.012, U(.035, cran, jaw, cheek), nose, ear)
beard = U(.030, ell((0, -.055, 1.505), (.150, .135, .110)), ell((0, -.105, 1.445), (.115, .090, .085)), ell((0, -.080, 1.400), (.080, .070, .060)),
          lr(ell((.118, -.015, 1.555), (.050, .085, .090))), lr(ell((.142, .025, 1.600), (.032, .055, .060))))
beard = cut(beard, ell((0, -.17, 1.60), (.13, .10, .055)), .02)      # clear the cheeks and nose
for i, (x, z) in enumerate(((-.07, 1.36), (0, 1.335), (.07, 1.36), (-.11, 1.41), (.11, 1.41))):
    beard = U(.022, beard, ell((x, -.165+abs(x)*.35, z+.02), (.042, .040, .045)))
grooves = U(0, *[chain([(x*.6, -.20, 1.53), (x*.85, -.19, 1.46), (x, -.15, 1.37)], [.0035, .004, .003], 4) for x in (-.11, -.055, 0, .055, .11)])
beard = cut(beard, grooves, .004)
stache = lr(chain([(.004, -.205, 1.548), (.040, -.198, 1.540), (.078, -.175, 1.528), (.112, -.140, 1.540), (.128, -.115, 1.565)], [.017, .021, .018, .012, .006], 6, flat=((0, 1, .2), 1.25)))
MOUTH_F = U(.01, BASE, beard)
FACE = Face(BASE, SKIN, (-.21, -.26, 1.44), (.21, .21, 1.83), tris=3000,
            eye=dict(x=.061, z=1.640, R=.0335, sc=(1, .62, 1.12), iris='Char_IrisBlue', sink=.45, lid=(30, 7, -58)),
            mouth=dict(z=1.502, w=.030, open=.026, smile=.25, lip=.0050, teeth=.009),
            brow=dict(pts={'L': [(.020, 1.690), (.052, 1.712), (.092, 1.714), (.128, 1.694)], 'R': [(.020, 1.680), (.052, 1.684), (.092, 1.680), (.128, 1.662)]},
                      radii=[.012, .021, .020, .009], m=HAIR, flat=1.5, tufts=[(1, .010, .010), (2, .016, .004), (3, .012, -.004)], tris=380),
            blush=(.088, 1.588, .024))

def hair():
    P = []
    f = U(.03, lr(ell((.135, .055, 1.665), (.045, .075, .060))), ell((0, .085, 1.625), (.158, .110, .120)), lr(ell((.150, .005, 1.640), (.028, .030, .040))))
    f = cut(f, ell((0, -.06, 1.62), (.17, .12, .2)), .02)
    for x, y, z in ((.15, .04, 1.62), (.14, .10, 1.585), (.09, .15, 1.575), (0, .17, 1.57), (.05, .17, 1.52), (.12, .12, 1.54)):
        f = U(.015, f, lr(ell((x, y, z), (.040, .036, .042))))
    f = both(f, half((0, 0, 1), 1.74), .01); P.append(sc('hair', f, (-.22, -.12, 1.52), (.22, .25, 1.76), .0045, HAIR, 850))
    P.append(sc('beard', U(.012, beard, stache), (-.22, -.27, 1.28), (.22, .12, 1.69), .0048, HAIR, 1650))
    return P

def cap_hat():
    """Captain's cap: puffy white crown, navy band, glossy visor, gold braid and anchor badge. Tilted back."""
    P = []; c = (0, .010, 1.722); R = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-9), 4, 'X')
    band = [(.150, -.004), (.156, .000), (.157, .046), (.153, .050)]
    crown = [(.150, .046), (.168, .056), (.188, .074), (.196, .092), (.190, .108), (.160, .120), (.100, .126), (0, .128)]
    P.append(put(rev('band', band, 'Char_Peacoat', 36, angle=60), R))
    P.append(put(rev('crown', crown, 'Char_CapWhite', 36, lambda a, j: 1+.035*max(0, -math.sin(a))*(j > 1), angle=180), R))
    P.append(put(rev('piping', [(.192, .088), (.198, .092), (.192, .097)], 'Char_CapWhite', 36, lambda a, j: 1+.035*max(0, -math.sin(a)), angle=80), R))
    # visor: a curved glossy crescent at the front
    rows = []
    for j, v in enumerate(np.linspace(0, 1, 6)):
        row = []
        for i in range(21):
            a = math.radians(-70+140*i/20); e = math.cos(a*.5/math.radians(70)*math.pi)**.6; r = .152+(.075*e)*v; row.append((r*math.sin(a), -r*math.cos(a), .002-.030*v*v*e))
        rows.append(row)
    R0 = np.array(rows); vis = add_mesh('visor', [[tuple(p) for p in R0[j]+(0, 0, h)] for j, h in ((0, .004), (3, .005), (5, .003))]+[[tuple(p) for p in R0[5]+(0, 0, -.004)], [tuple(p) for p in R0[3]+(0, 0, -.004)], [tuple(p) for p in R0[0]+(0, 0, -.004)]], 'Char_Visor', closed=False, angle=50)
    P.append(put(vis, R))
    P.append(put(tube('braid', [(.157*math.sin(a), -.157*math.cos(a)-.003, .030+.004*math.cos(a*3)) for a in np.linspace(-1.1, 1.1, 17)], .0055, 'Gold', 8), R))
    for sx in (-1, 1): P.append(put(lathe('b', [(.010, 0), (.010, .004), (.006, .008), (0, .009)], 'Gold', n=12), R @ frame((sx*.158*math.sin(1.1), -.158*math.cos(1.1), .030), (sx*math.sin(1.1), -math.cos(1.1), 0))))
    # anchor badge on the crown front
    B = Matrix.Translation((0, -.178, .084)) @ Matrix.Rotation(math.radians(-14), 4, 'X')
    anc = [prism('a', rrect(.008, .055, .003, 2), .008, 'Gold', bv=.002, seg=1), torus('ar', .010, .0028, 'Gold', (0, 0, .032), (90, 0, 0), 16, 6),
           prism('ax', rrect(.034, .007, .003, 2), .008, 'Gold', (0, 0, .018), bv=.002, seg=1), tube('af', [(-.024, 0, -.008), (-.018, 0, -.024), (0, 0, -.030), (.018, 0, -.024), (.024, 0, -.008)], .0035, 'Gold', 6, smooth_pts=3)]
    wreath = [tube('lf', [(s*.030*math.sin(a), 0, .028*math.cos(a)-.002) for a in np.linspace(.4, 2.7, 9)], .0045, 'Gold', 6, radii=[.002, .0045, .005, .005, .0045, .004, .0035, .003, .001]) for s in (-1, 1)]
    P += [put(put(o, B), R) for o in anc+wreath]
    return P

def head_extras():
    """Barnacle-crusted pipe clamped in the right corner of the mouth."""
    P = []; stem = [(-.026, -.207, 1.497), (-.060, -.232, 1.488), (-.092, -.258, 1.470), (-.104, -.272, 1.455)]
    P.append(tube('stem', stem, .0055, 'Char_PipeWood', 10, smooth_pts=3)); P.append(tube('bit', stem[:2], .0062, 'Char_Visor', 10))
    bowl = lathe('bowl', [(.016, -.024), (.024, -.018), (.026, .010), (.025, .030), (.019, .031), (.017, .012), (0, .010)], 'Char_PipeWood', (-.112, -.282, 1.470), n=24, angle=50)
    P.append(bowl); P.append(lathe('ash', [(.018, .024), (0, .022)], 'Char_Lash', (-.112, -.282, 1.470), n=16))
    rng = np.random.default_rng(7)
    for i in range(7):      # barnacles: little volcano cones crusted round the bowl
        a = rng.uniform(0, 6.28); z = rng.uniform(-.014, .022); r = rng.uniform(.0045, .0075); n = Vector((math.cos(a), math.sin(a), .25)).normalized(); p = Vector((-.112, -.282, 1.470+z))+Vector((math.cos(a), math.sin(a), 0))*.025
        P.append(put(lathe('bn', [(r, -.002), (r*.95, r*.6), (r*.55, r*1.0), (r*.42, r*.8), (0, r*.55)], 'Char_Barnacle', n=8, angle=40), frame(tuple(p), tuple(n))))
    return P

# ---------- body ----------
TORSO = U(.08, ell((0, .0, 1.175), (.265, .215, .235)), ell((0, -.025, 1.030), (.235, .205, .130)), lr(ell((.175, .015, 1.285), (.105, .100, .065))), cap((0, .02, 1.30), (0, .025, 1.40), .100, .085))
LAPEL = lr(poly2d([(.035, 1.395), (.080, 1.355), (.205, 1.330), (.150, 1.245), (.070, 1.170), (.035, 1.190)]))
VNECK = poly2d([(-.075, 1.40), (.075, 1.40), (.028, 1.205), (-.028, 1.205)])
def torso():
    T = U(.02, TORSO, slab(TORSO, lambda p: np.maximum(LAPEL(p), p[:, 1]), .011))
    T = cut(T, both(lambda p: VNECK(p), half((0, 1, 0), -.03), .002), .012)      # opening down to the sweater
    under = U(.03, ell((0, -.03, 1.30), (.15, .17, .12)), cap((0, .02, 1.30), (0, .02, 1.43), .085, .080))      # cream knit underneath
    collar = rev('collar', [(.082, 1.375), (.102, 1.380), (.112, 1.410), (.105, 1.445), (.088, 1.452)], 'Char_Peacoat', 40, lambda a, j: 1+.12*max(0, math.sin(a))*(j > 1), (0, .04, 0), angle=80)
    for v in collar.data.vertices:
        if v.co.y < -.02: v.co.z -= .04*min(1, (-v.co.y-.02)/.06)
    P = [sc('torso', T, (-.32, -.29, .88), (.32, .26, 1.47), .0060, 'Char_Peacoat', 2300), sc('knit', under, (-.2, -.24, 1.15), (.2, .22, 1.46), .006, 'Knit_Cream', 300), collar]
    P.append(rev('neckroll', [(.080, 1.395), (.094, 1.405), (.098, 1.425), (.090, 1.445), (.075, 1.448)], 'Knit_Cream', 36, None, (0, .025, 0), angle=80))
    for z in (1.205, 1.105, 1.010):
        for x in (-.075, .075):
            P.append(stud(T, (x, -.5, z), .0135, 'Brass', .55))
    # pocket flaps
    for sx in (-1, 1):
        fl = slab(TORSO, lambda p, sx=sx: np.maximum(poly2d(rrect(.10, .028, .008, 3, sx*.165, 1.0))(p), p[:, 1]), .006)
        P.append(sc('flap', fl, (sx*.165-.08, -.26, .96), (sx*.165+.08, -.05, 1.04), .005, 'Char_PeacoatDark', 150))
    return [p for p in P if p]
def coat_skirt():
    f = U(.05, cap((0, .005, 1.03), (0, .010, .745), .232, .268)); f = lambda p, g=f: g(p*A3((1, 1.12, 1)))
    f = cut(f, rbox((0, -.30, .80), (.012, .2, .20), .004), .006)
    f = both(both(f, lambda p, g=f: -(g(p)+.013), .002), both(half((0, 0, 1), 1.05), half((0, 0, -1), -.735), .002), .004)
    P = [sc('skirt', f, (-.32, -.3, .70), (.32, .3, 1.08), .0065, 'Char_Peacoat', 1000)]
    P.append(sc('pants', U(.04, ell((0, 0, .92), (.20, .16, .10))), (-.24, -.2, .78), (.24, .2, 1.03), .007, 'Char_Trousers', 200))
    return P

def arm(s):
    S, E, W = arm_pts(s); P = {}
    P['Arm'] = [capsule('upper', tuple(S), tuple(E), .072, .064, 'Char_Peacoat', .0055, 480)]
    fa = capsule('fore', tuple(E), tuple(W+(W-E)*.04), .066, .060, 'Char_Peacoat', .0055, 460)
    cuff = ringband(E, W, .90, .066, .040, 'Char_PeacoatDark', puff=.004)
    P['Forearm'] = [fa, cuff]
    d = (W-E)/np.linalg.norm(W-E); M = hand_frame(W+d*.005, d, (s, .15, 0), s)
    h, _ = hand('hand', M, SKIN, s=1.12, curl=(.42, .52, .60), thumb=.30, spread=.4); P['Hand'] = [h]
    return P

def leg(s):
    hip = A3((s*.115, 0, .905)); ank = A3((s*.125, .0, .125))
    L = [capsule('leg', tuple(hip), tuple(ank+A3((0, 0, .02))), .092, .074, 'Char_Trousers', .006, 420)]
    b, so = shoe('boot', tuple(ank), (s*.12, -1), 'Char_Boot', 'Char_Sole', w=.074, L=.16, h=.095)
    return L, [b, so]

HX = scale_about((0, .02, 1.42), 1.16)
def build():
    r = Rig(ID)
    r.piv('Root', None, (0, 0, 0)); r.piv('Hips', 'Root', (0, 0, .96)); r.piv('Torso', 'Hips', (0, 0, 1.0)); r.piv('Neck', 'Torso', (0, .02, 1.38)); r.piv('Head', 'Neck', (0, .02, 1.44))
    for s, k in ((1, 'L'), (-1, 'R')):
        S, E, W = arm_pts(s); r.piv('Arm'+k, 'Torso', S); r.piv('Forearm'+k, 'Arm'+k, E); r.piv('Hand'+k, 'Forearm'+k, W)
        r.piv('Leg'+k, 'Hips', (s*.115, 0, .905)); r.piv('Foot'+k, 'Leg'+k, (s*.125, 0, .125))
        for kk, v in arm(s).items(): r.add(kk+k, v)
        lg, ft = leg(s); r.add('Leg'+k, lg); r.add('Foot'+k, ft)
    face_rig(r, FACE, MOUTH_F)
    r.piv('Hat', 'Head', (0, .01, 1.722))
    r.add('Head', hair()+head_extras(), 'Head_Hair'); r.add('Hat', cap_hat())
    r.add('Neck', capsule('neck', (0, .02, 1.36), (0, .02, 1.50), .080, .075, SKIN, .007, 240))
    r.add('Torso', torso()); r.add('Hips', coat_skirt())
    r.xform_group(HEADS, HX)
    return r.build()

# moods: lid (up, tilt, low), look (x, z deg), pupil, brow (dz, roll) per side, mouth overrides, head (x, y, z deg), eyes scale
MOODS = {
 'neutral':   dict(),
 'happy':     dict(lid=(26, 4, -18), look=(0, 3), brow=((.010, 4), (.012, 6)), mouth=dict(open=.036, smile=.60, w=.036), head=(-4, -6, 0)),
 'angry':     dict(lid=(6, -18, -50), look=(0, -2), pupil=.8, brow=((-.014, -24), (-.012, -22)), mouth=dict(open=.016, smile=-.45, w=.030, teeth=.008, lowteeth=.006), head=(5, 0, 0)),
 'sad':       dict(lid=(12, 22, -58), look=(4, -8), pupil=1.15, brow=((.004, 20), (.002, 18)), mouth=dict(open=.0, smile=-.45, w=.026), head=(9, 6, 0)),
 'surprised': dict(lid=(58, 0, -78), look=(0, 2), pupil=.7, brow=((.022, 0), (.026, 2)), eyes=1.10, mouth=dict(open=.052, smile=-.05, w=.022, shape=.6), head=(-6, 0, 0)),
 'thinking':  dict(lid=(16, -4, -56), look=(-14, 12), brow=((.016, 6), (-.008, -10)), mouth=dict(open=.0, smile=.05, asym=-.4, w=.024), head=(-3, 8, -6)),
}

if __name__ == '__main__':
    run(ID, build, H, FACE, MOODS, tuple(HX @ Vector((0, 0, 1.56))), MOUTH_F, HX, d=2.4)
