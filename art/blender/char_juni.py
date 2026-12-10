"""Juniper "Juni" Vale of Ember & Anvil: teen smith with dry wit and big plans. Short choppy copper hair, freckles and a soot
smudge, leather apron over a rolled-sleeve shirt, heavy gauntlets and a hammer at the hip. blender -b --factory-startup -P char_juni.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ID = 'juni'; SKIN = 'Char_SkinWarm'; HAIR = 'Char_HairCopper'; H = 1.56
NECK = (0, .015, 1.150); HEAD = (0, .015, 1.205)
ARMS = {s: arm_joints((s*.178, .012, 1.118), .240, .215, 16, s, .06, .035) for s in (1, -1)}
LEGS = {s: ((s*.085, 0, .74), (s*.090, 0, .090)) for s in (1, -1)}

# ---------- head ----------
cran = ell((0, .015, 1.395), (.138, .145, .150))
jaw = ell((0, -.028, 1.305), (.100, .104, .080))
chin = ell((0, -.082, 1.258), (.040, .042, .036))
cheek = lr(ell((.064, -.085, 1.330), (.050, .045, .040)))
nose = U(.008, ell((0, -.157, 1.352), (.021, .019, .018)), ell((0, -.140, 1.372), (.012, .018, .022)))
ear = lr(ell((.137, .015, 1.355), (.018, .030, .040), (0, 0, -8)))
BASE = U(.008, U(.035, cran, jaw, chin, cheek), nose, ear)
FRECK = [(s*x, z) for s in (1, -1) for x, z in ((.032, 1.352), (.046, 1.340), (.040, 1.326), (.058, 1.334), (.024, 1.338), (.064, 1.350))]
def freckles(P):
    d = np.full(len(P), -1.0)
    for x, z in FRECK: d = np.maximum(d, .0042-nrm((P-A3((x, -.15+abs(x)*.6, z)))*A3((1, .35, 1))))
    return d
soot = chain([(-.090, -.125, 1.318), (-.070, -.140, 1.300), (-.045, -.150, 1.296)], [.010, .013, .006], 4)
FACE = Face(BASE, SKIN, (-.19, -.22, 1.20), (.19, .20, 1.56), tris=3000, lashes=1,
            eye=dict(x=.053, z=1.392, R=.0335, sc=(1, .62, 1.08), iris='Char_IrisHazel', sink=.45, lid=(20, -3, -60)),
            mouth=dict(z=1.290, w=.027, open=.016, smile=.30, asym=.45, lip=.0050, teeth=.007),
            brow=dict(pts={'L': [(.022, 1.446), (.050, 1.462), (.080, 1.466), (.104, 1.456)], 'R': [(.022, 1.440), (.050, 1.450), (.080, 1.450), (.104, 1.440)]},
                      radii=[.0070, .0095, .0085, .0040], m='Char_HairChestnut', flat=1.7),
            paint=[(freckles, 'Char_Freckle'), (lambda P: -soot(P), 'Char_Soot')])

def hair():
    """Short choppy crop: flattened locks that follow the skull from the crown down, with a fringe swept to her left."""
    rng = np.random.default_rng(5); C = A3((0, .020, 1.398)); RR = A3((.152, .158, .160))
    def on(az, el, off):
        d = A3((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el))); return C+d*(RR+off)
    base = both(grow(U(.03, cran, ell((0, .06, 1.33), (.12, .11, .09))), .012), lambda p: 1.405-p[:, 2]+.30*np.maximum(-p[:, 1]-.07, 0)-.9*np.maximum(p[:, 1]+.02, 0), .01)
    base = cut(base, ell((0, -.18, 1.38), (.14, .09, .07)), .01)
    T = []
    for i in range(30):
        az = math.radians(-180+360*i/30+rng.uniform(-5, 5)); front = math.cos(az) > .55
        if front: continue
        e0, e1 = math.radians(75), math.radians(rng.uniform(-26, -10) if abs(math.cos(az)) < .9 or math.cos(az) < 0 else rng.uniform(-5, 10))
        if math.cos(az) < -.3: e1 = math.radians(rng.uniform(-40, -26))
        pts = [tuple(on(az+rng.uniform(-.05, .05)*k, e0+(e1-e0)*t, .012+.020*t*t)) for k, t in enumerate((0, .35, .7, 1))]
        tan = A3((math.cos(az), math.sin(az), 0)); T.append(chain(pts, [.032, .030, .022, .005], 4, flat=(tuple(on(az, (e0+e1)/2, 0)-C), 2.4)))
    for az0, az1, e1 in ((-.75, .25, 35), (-.45, .55, 30), (-.15, .80, 33), (.15, 1.0, 40), (-1.0, -.55, 25)):      # fringe
        pts = [tuple(on(math.radians(az0*40), math.radians(70), .012)), tuple(on(math.radians((az0*.4+az1*.6)*40), math.radians(52), .022)), tuple(on(math.radians(az1*40), math.radians(e1), .024))]
        T.append(chain(pts, [.032, .024, .005], 4, flat=((0, 1, .4), 2.4)))
    f = U(.010, base, *T); f = cut(f, ell((0, -.21, 1.37), (.12, .07, .06)), .008); f = both(f, half((0, 0, -1), -1.255), .01)
    return [sc('hair', f, (-.27, -.27, 1.22), (.27, .27, 1.64), .0045, HAIR, 3000)]

# ---------- body ----------
TORSO = U(.06, ell((0, .0, .965), (.158, .118, .150)), ell((0, -.005, .835), (.140, .108, .095)), lr(ell((.120, .008, 1.085), (.068, .064, .046))), cap((0, .015, 1.06), (0, .015, 1.18), .052, .049))
BIB = poly2d([(-.090, 1.06), (.090, 1.06), (.125, .78), (-.125, .78)])
def torso():
    paint = [(lambda p: np.minimum(-BIB(p), -p[:, 1]), 'Char_LeatherApron')]
    T = U(.01, TORSO, slab(TORSO, lambda p: np.maximum(BIB(p), p[:, 1]), .008, .002))
    P = [sc('torso', T, (-.24, -.20, .74), (.24, .20, 1.22), .0046, 'Char_Shirt', 2300, paint)]
    for s in (1, -1):
        P.append(tube('strap', [(s*.082, -.108, 1.052), (s*.075, -.07, 1.11), (s*.05, .02, 1.145), (0, .07, 1.13)], .0085, 'Char_LeatherDark', 6, smooth_pts=3))
        P.append(stud(T, (s*.082, -.5, 1.045), .009, 'Copper', .6, n=8))
    pocket = slab(TORSO, lambda p: np.maximum(poly2d(rrect(.085, .06, .012, 3, .03, .92))(p), p[:, 1]), .016)
    P.append(sc('pocket', pocket, (-.04, -.18, .87), (.10, -.03, .97), .0035, 'Char_LeatherDark', 240))
    P.append(tube('tongs', [(.055, -.150, .93), (.06, -.168, 1.00)], .0045, 'Iron', 6)); P.append(tube('tongs2', [(.068, -.150, .93), (.072, -.166, 1.00)], .0045, 'Iron', 6))
    collar = rev('collar', [(.050, 1.115), (.062, 1.12), (.072, 1.145), (.064, 1.15)], 'Char_Shirt', 28, lambda a, j: 1+.25*max(0, -math.sin(a))*(j > 1), (0, .015, 0), angle=60); P.append(collar)
    return P
def hips():
    sk = lambda p: cap((0, .0, .83), (0, .0, .45), .150, .175)(p*A3((1, 1.12, 1)))
    APR = poly2d([(-.13, .80), (.13, .80), (.15, .45), (-.15, .45)])
    apron = both(both(grow(sk, .010), lambda p: -sk(p)-.002, .002), lambda p: np.maximum(APR(p), p[:, 1]), .003)
    P = [sc('apron', apron, (-.22, -.26, .40), (.22, 0, .85), .0042, 'Char_LeatherApron', 900)]
    P.append(sc('pants', ell((0, 0, .79), (.14, .105, .085)), (-.17, -.14, .68), (.17, .14, .90), .008, 'Cloth_Denim', 200))
    belt = lambda p: ell((0, 0, .80), (.143, .108, .3))(p)
    P.append(hug('belt', belt, .80, [(-.018, -.002), (-.016, .008), (.016, .008), (.018, -.002)], 'Char_LeatherDark', 40, angle=70))
    # hammer hanging at her right hip
    c = A3((-.150, -.02, .74)); M = Matrix.Translation(tuple(c)) @ Matrix.Rotation(math.radians(-8), 4, 'Y')
    P += [put(capsule('handle', (0, 0, -.14), (0, 0, .07), .011, .013, 'Wood'), M), put(sc('hammer', rbox((0, 0, -.17), (.11, .040, .045), .010), (-.07, -.04, -.21), (.07, .04, -.13), .004, 'Iron', 300), M),
          put(capsule('grip', (0, 0, -.02), (0, 0, .07), .0145, .0145, 'Leather'), M)]
    P.append(sc('loop', rbox(tuple(c+A3((0, 0, .02))), (.030, .036, .022), .007), c-.05, c+.06, .004, 'Char_LeatherDark', 120))
    return P

def arms():
    out = {}
    for s in (1, -1):
        S, E, W = ARMS[s]; P = std_arm(s, S, E, W, 'Char_Shirt', SKIN, 'Char_GloveHeavy', ru=(.048, .043), rf=(.041, .037), hs=1.10, curl=(.40, .50, .58), thumb=.32, hand_kw=dict(cuff=dict(m='Char_GloveHeavy', k=1.05, len=1.4), fat=1.08))
        P['Arm'].append(ringband(S, E, .84, .050, .045, 'Char_Shirt', puff=.008)); P['Arm'].append(capsule('elbow', tuple(E+(S-E)*.10), tuple(E), .040, .040, SKIN)); out[s] = P
    return out
def legs():
    return {s: std_leg(s, LEGS[s][0], LEGS[s][1], 'Cloth_Denim', 'Char_Boot', 'Iron_Cast', r=(.066, .056), shoe_kw=dict(w=.068, L=.14, h=.11), top=.76) for s in (1, -1)}

HX = scale_about((0, .015, 1.18), 1.22)
def build():
    r = Rig(ID); skeleton(r, (0, 0, .78), (0, 0, .83), NECK, HEAD, ARMS, LEGS)
    add_limbs(r, arms(), legs())
    face_rig(r, FACE)
    r.add('Head', hair(), 'Head_Hair')
    r.add('Neck', capsule('neck', (0, .015, 1.13), (0, .015, 1.27), .046, .044, SKIN))
    r.add('Torso', torso()); r.add('Hips', hips())
    r.xform_group(HEADS, HX)
    return r.build()

MOODS = {
 'neutral':   dict(head=(0, -4, 3)),
 'happy':     dict(lid=(26, 0, -26), look=(0, 3), brow=((.008, 6), (.010, 4)), mouth=dict(open=.030, smile=.60, asym=.15, w=.032), head=(-4, -6, 3)),
 'angry':     dict(lid=(8, -16, -54), pupil=.8, brow=((-.010, -22), (-.008, -20)), mouth=dict(open=.012, smile=-.35, asym=0, w=.026, teeth=.007, lowteeth=.006), head=(4, 0, -4), pose=lambda r: cross_arms(r)),
 'sad':       dict(lid=(12, 20, -60), look=(4, -8), pupil=1.15, brow=((.004, 20), (.002, 18)), mouth=dict(open=.0, smile=-.35, asym=0, w=.022), head=(9, 6, 0)),
 'surprised': dict(lid=(55, 0, -76), look=(0, 2), pupil=.7, brow=((.018, 0), (.022, 2)), eyes=1.10, mouth=dict(open=.044, smile=-.05, asym=0, w=.020, shape=.6), head=(-6, 0, 0)),
 'thinking':  dict(lid=(16, -2, -58), look=(-14, 12), brow=((.014, 6), (-.006, -10)), mouth=dict(open=.0, smile=.10, asym=-.5, w=.022), head=(-3, 8, -6), pose=lambda r: chin_hand(r, 'R', ftwist=-90)),
}

if __name__ == '__main__':
    run(ID, build, H, FACE, MOODS, tuple(HX @ Vector((0, 0, 1.31))), hx=HX, d=2.05)
