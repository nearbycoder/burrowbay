"""Professor Odile Finch of the Curio Museum: elegant, precise, dramatic about history and bolt upright. Silver bun with a
pencil through it, round spectacles, teal tweed waistcoat and long coat, a magnifying glass on a ribbon.
blender -b --factory-startup -P char_finch.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ID = 'finch'; SKIN = 'Char_SkinPale'; HAIR = 'Char_HairSilver'; H = 1.80
NECK = (0, .015, 1.39); HEAD = (0, .015, 1.45)
ARMS = {s: arm_joints((s*.195, .015, 1.345), .285, .255, 13, s, .055, .035) for s in (1, -1)}
LEGS = {s: ((s*.090, 0, .90), (s*.095, 0, .100)) for s in (1, -1)}

# ---------- head ----------
cran = ell((0, .020, 1.630), (.134, .146, .156))
jaw = ell((0, -.028, 1.535), (.098, .106, .086))
chin = ell((0, -.086, 1.482), (.040, .044, .040))
cheek = lr(ell((.068, -.088, 1.574), (.044, .040, .034)))
nose = U(.008, chain([(0, -.132, 1.624), (0, -.168, 1.590), (0, -.193, 1.566)], [.013, .016, .016], 4), ell((0, -.190, 1.563), (.018, .018, .017)))
ear = lr(ell((.130, .018, 1.585), (.016, .028, .040), (0, 0, -6)))
BASE = U(.008, U(.035, cran, jaw, chin, cheek), nose, ear)
EYE = dict(x=.053, z=1.618, R=.0315, sc=(1, .62, 1.10), iris='Char_IrisViolet', sink=.45, lid=(24, -4, -62), lashr=.0032)
FACE = Face(BASE, SKIN, (-.19, -.24, 1.42), (.19, .20, 1.80), tris=3000, eye=EYE, lashes=2,
            mouth=dict(z=1.508, w=.029, open=.020, smile=.22, lip=.0050, teeth=.008, lip_m='Char_Ribbon'),
            brow=dict(pts=[(.020, 1.672), (.048, 1.690), (.080, 1.692), (.106, 1.678)], radii=[.006, .0085, .0075, .0035], m='Fabric_Grey', flat=1.7), blush=(.080, 1.565, .020))

def hair():
    P = []
    cap_ = both(grow(U(.03, cran, ell((0, .07, 1.56), (.12, .11, .09))), .011), lambda p: 1.612-p[:, 2]+.40*np.maximum(-p[:, 1]-.07, 0)-.95*np.maximum(p[:, 1]+.02, 0), .012)
    cap_ = cut(cap_, ell((0, -.18, 1.60), (.13, .07, .06)), .01)
    grooves = U(0, *[chain([(x, -.16, 1.70+abs(x)*.2), (x*1.12, -.02, 1.795-abs(x)*.6), (x*.7, .12, 1.76)], [.0045, .0055, .004], 4) for x in (-.10, -.05, 0, .05, .10)])
    cap_ = U(.02, cap_, lr(ell((.118, -.03, 1.655), (.040, .075, .048), (20, 0, 0))))
    cap_ = cut(cap_, grooves, .006)
    bun = U(.01, ell((0, .125, 1.745), (.070, .058, .066)), ell((0, .09, 1.71), (.05, .05, .05)))
    spiral = chain([(.055*math.cos(a)*(1-a/14), .135+.05*math.sin(a)*(1-a/14)*0+.0, 1.745+.055*math.sin(a)*(1-a/14)) for a in np.linspace(0, 12, 16)], [.004]*16, 3)
    bun = cut(bun, lambda p, g=spiral: g(p*A3((1, 1, 1)))+0*p[:, 0], .003)
    P.append(sc('hair', U(.012, cap_, bun), (-.18, -.20, 1.40), (.18, .24, 1.84), .0042, HAIR, 2600))
    a, b = A3((-.10, .16, 1.80)), A3((.10, .10, 1.70)); d = (b-a)/np.linalg.norm(b-a)
    P += [tube('pencil', [tuple(a), tuple(b)], .0055, 'Char_Pencil', 6), tube('pen2', [tuple(b), tuple(b+d*.018)], .0055, 'Wood_Oak', 6, radii=[.0055, .0015]), tube('pen3', [tuple(a-d*.014), tuple(a)], .0058, 'Pink', 6), tube('pen4', [tuple(a), tuple(a+d*.006)], .006, 'Steel', 6)]
    return P

def spectacles():
    P = []
    for s in (1, -1):
        c = A3(FACE.E['L' if s > 0 else 'R'])+A3((0, -.038, 0)); P.append(torus('rim', .034, .0024, 'Gold', tuple(c), (90, 0, 0), 30, 6))
        P.append(tube('temple', [tuple(c+A3((s*.034, 0, .004))), (s*.128, -.090, 1.634), (s*.140, -.01, 1.622), (s*.138, .03, 1.598)], .0022, 'Gold', 5, smooth_pts=3))
    cl, cr = A3(FACE.E['L'])+A3((0, -.038, 0)), A3(FACE.E['R'])+A3((0, -.038, 0))
    P.append(tube('bridge', [tuple(cr+A3((.033, 0, .008))), (0, cl[1]-.010, cl[2]+.016), tuple(cl+A3((-.033, 0, .008)))], .0024, 'Gold', 5, smooth_pts=3))
    return P

# ---------- body ----------
TORSO = U(.06, ell((0, .0, 1.205), (.165, .125, .165)), ell((0, -.005, 1.050), (.140, .110, .100)), lr(ell((.130, .010, 1.320), (.072, .068, .048))), cap((0, .015, 1.30), (0, .015, 1.43), .055, .052))
OPEN = poly2d([(-.050, 1.40), (.050, 1.40), (.075, 1.15), (.060, .98), (-.060, .98), (-.075, 1.15)])
VEE = poly2d([(-.045, 1.40), (.045, 1.40), (0, 1.27)])
LAP = lr(poly2d([(.045, 1.395), (.115, 1.33), (.105, 1.27), (.080, 1.16), (.072, 1.15), (.060, 1.32)]))
def torso():
    paint = [(lambda p: np.minimum(-OPEN(p), -p[:, 1]), 'Char_Tweed'), (lambda p: np.minimum(-VEE(p), -p[:, 1]), 'Char_Blouse')]
    T = U(.01, TORSO, slab(TORSO, lambda p: np.maximum(LAP(p), p[:, 1]), .010, .002))
    P = [sc('torso', T, (-.25, -.20, .93), (.25, .20, 1.47), .0046, 'Char_TweedDark', 2600, paint)]
    collar = rev('collar', [(.052, 1.400), (.062, 1.405), (.064, 1.440), (.058, 1.450)], 'Char_Blouse', 28, None, (0, .015, 0), angle=60); P.append(collar)
    P.append(sc('bow', U(.004, lr(ell((.020, -.06, 1.395), (.022, .010, .013), (0, 20, 0))), ell((0, -.064, 1.395), (.009, .010, .010)), lr(chain([(.004, -.062, 1.39), (.012, -.066, 1.36), (.018, -.064, 1.335)], [.006, .005, .003], 3))), (-.05, -.09, 1.32), (.05, -.04, 1.42), .0022, 'Char_Ribbon', 500))
    for z in (1.24, 1.18, 1.12, 1.06): P.append(stud(T, (0, -.5, z), .0075, 'Brass', .6, n=8))
    # magnifying glass hanging on a ribbon
    rb = [(-.055, -.02, 1.41), (-.07, -.10, 1.34), (-.045, -.135, 1.22), (-.035, -.135, 1.155)]; P.append(tube('ribbon', rb, .0035, 'Char_Ribbon', 5, smooth_pts=3))
    rb2 = [(.055, -.02, 1.41), (.07, -.10, 1.34), (.02, -.135, 1.22), (-.025, -.135, 1.155)]; P.append(tube('ribbon2', rb2, .0035, 'Char_Ribbon', 5, smooth_pts=3))
    g = Matrix.Translation((-.03, -.145, 1.095)) @ Matrix.Rotation(math.radians(80), 4, 'X') @ Matrix.Rotation(math.radians(-12), 4, 'Y')
    P += [put(torus('mg', .036, .0055, 'Brass', n=28, k=8), g), put(lathe('lens', [(.034, -.002), (.020, .003), (0, .004)], 'Glass', n=24, angle=80), g), put(lathe('lens2', [(.034, .002), (.020, -.003), (0, -.004)], 'Glass', n=24, angle=80), g)]
    P.append(tube('handle', [(-.03, -.144, 1.132), (-.031, -.142, 1.158)], .006, 'Brass', 8)); P.append(torus('loop', .007, .002, 'Brass', (-.031, -.142, 1.163), (0, 90, 0), 12, 5))
    return P
def coat():
    sk = lambda p: cap((0, .005, 1.03), (0, .015, .50), .150, .215)(p*A3((1, 1.18, 1)))
    sh = both(both(sk, lambda p: -(sk(p)+.010), .002), both(half((0, 0, 1), 1.04), half((0, 0, -1), -.48), .002), .004)
    sh = cut(sh, lambda p: np.maximum(np.abs(p[:, 0])-.035-.10*np.clip((1.0-p[:, 2])/.5, 0, 1), p[:, 1]+.05), .01)      # the coat falls open below the waist
    P = [sc('coat', sh, (-.30, -.30, .45), (.30, .30, 1.06), .0050, 'Char_TweedDark', 1600)]
    P.append(sc('pelvis', ell((0, 0, .96), (.14, .11, .09)), (-.17, -.14, .84), (.17, .14, 1.07), .008, 'Char_Trousers', 160))
    P.append(hug('tie', lambda p: ell((0, .005, 1.0), (.150, .127, .3))(p), 1.0, [(-.012, -.002), (-.010, .006), (.010, .006), (.012, -.002)], 'Char_TweedDark', 36, angle=70))
    return P

def arms():
    out = {}
    for s in (1, -1):
        S, E, W = ARMS[s]; P = std_arm(s, S, E, W, 'Char_TweedDark', 'Char_TweedDark', SKIN, ru=(.052, .046), rf=(.047, .042), hs=.95, curl=(.30, .42, .52), spread=.3, cuff=dict(m='Char_TweedDark', r=.052, w=.05, t=.86))
        P['Forearm'].append(ringband(E, W, 1.0, .046, .022, 'Char_Blouse', puff=.008)); out[s] = P
    return out
def legs():
    return {s: std_leg(s, LEGS[s][0], LEGS[s][1], 'Char_Trousers', 'Char_Boot', 'Char_Boot', r=(.066, .052), shoe_kw=dict(w=.058, L=.15, h=.085, toe_r=.040), top=.92) for s in (1, -1)}

HX = scale_about((0, .015, 1.43), 1.22)
def build():
    r = Rig(ID); skeleton(r, (0, 0, .96), (0, 0, 1.02), NECK, HEAD, ARMS, LEGS)
    add_limbs(r, arms(), legs())
    face_rig(r, FACE)
    r.add('Head', hair()+spectacles(), 'Head_Hair')
    r.add('Neck', capsule('neck', (0, .015, 1.37), (0, .015, 1.51), .048, .046, SKIN))
    r.add('Torso', torso()); r.add('Hips', coat())
    r.xform_group(HEADS, HX)
    return r.build()

MOODS = {
 'neutral':   dict(head=(-4, 0, 0)),
 'happy':     dict(lid=(30, 2, -24), look=(0, 3), brow=((.010, 6), (.012, 6)), mouth=dict(open=.034, smile=.60, w=.036), head=(-7, -6, 0)),
 'angry':     dict(lid=(10, -16, -56), pupil=.8, brow=((-.010, -22), (-.008, -20)), mouth=dict(open=.012, smile=-.40, w=.026, teeth=.007), head=(2, 0, -5)),
 'sad':       dict(lid=(14, 20, -60), look=(4, -8), pupil=1.15, brow=((.004, 20), (.002, 18)), mouth=dict(open=.0, smile=-.40, w=.024), head=(9, 6, 0)),
 'surprised': dict(lid=(60, 0, -78), look=(0, 2), pupil=.65, brow=((.020, 0), (.024, 2)), eyes=1.12, mouth=dict(open=.050, smile=-.05, w=.020, shape=.6), head=(-10, 0, 0)),
 'thinking':  dict(lid=(20, -2, -58), look=(-14, 12), brow=((.016, 6), (-.006, -10)), mouth=dict(open=.0, smile=.05, asym=-.4, w=.022), head=(-6, 8, -6), pose=lambda r: chin_hand(r, 'R', ftwist=-90)),
}

if __name__ == '__main__':
    run(ID, build, H, FACE, MOODS, tuple(HX @ Vector((0, 0, 1.56))), hx=HX, d=2.25)
