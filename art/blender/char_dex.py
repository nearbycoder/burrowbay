"""Dex Kettleby of the Gearworks: lanky, fast-talking young inventor. Wild dark hair, oversized welding goggles pushed up,
grease-stained yellow overalls over a red tee, a tool belt, one bandaged finger and a buck-toothed grin.
blender -b --factory-startup -P char_dex.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ID = 'dex'; SKIN = 'Char_SkinDeep'; HAIR = 'Char_HairInk'; H = 1.88
NECK = (0, .015, 1.40); HEAD = (0, .015, 1.46)
ARMS = {s: arm_joints((s*.200, .012, 1.355), .300, .275, 15, s, .06, .04) for s in (1, -1)}
LEGS = {s: ((s*.095, 0, .93), (s*.100, 0, .105)) for s in (1, -1)}

# ---------- head ----------
cran = ell((0, .012, 1.655), (.138, .150, .158))
jaw = ell((0, -.030, 1.560), (.108, .112, .085))
chin = ell((0, -.088, 1.505), (.048, .046, .040))
cheek = lr(ell((.060, -.090, 1.575), (.050, .045, .040)))
nose = U(.010, ell((0, -.163, 1.598), (.030, .023, .022)), ell((0, -.145, 1.620), (.015, .022, .024)))
earo = lr(ell((.142, .010, 1.615), (.024, .046, .062), (0, 0, -15)))
ear = cut(earo, lr(ell((.150, -.002, 1.615), (.012, .030, .044), (0, 0, -15))), .006)
BASE = U(.010, U(.035, cran, jaw, chin, cheek), nose, ear)
FACE = Face(BASE, SKIN, (-.20, -.23, 1.44), (.20, .20, 1.83), tris=3000,
            eye=dict(x=.055, z=1.650, R=.0345, sc=(1, .62, 1.10), iris='Iris_Amber', sink=.45, lid=(42, 0, -66)),
            mouth=dict(z=1.548, w=.040, open=.030, smile=.55, lip=.0055, teeth=0, buck=.019, lip_m=lip_of(SKIN)),
            brow=dict(pts=[(.024, 1.700), (.052, 1.712), (.084, 1.710), (.110, 1.696)], radii=[.011, .014, .013, .006], m=HAIR, flat=1.7))

def hair():
    rng = np.random.default_rng(21); base = both(grow(U(.03, cran, ell((0, .05, 1.60), (.13, .12, .10))), .016), lambda p: 1.60-p[:, 2]+.35*np.maximum(-p[:, 1]-.02, 0)*0+(-.30)*np.maximum(-p[:, 1]-.06, 0), .01)
    base = cut(base, ell((0, -.18, 1.62), (.15, .10, .09)), .012)
    T = []
    for i in range(30):      # tufts spray out of the crown in every direction
        a = rng.uniform(0, 2*math.pi); e = rng.uniform(.10, 1.1); d = A3((math.cos(a)*math.cos(e), math.sin(a)*math.cos(e)*.9, math.sin(e)))
        if d[1] < -.4 and d[2] < .6: d[1] *= .3; d[2] += .5
        d /= np.linalg.norm(d); p0 = A3((0, .01, 1.66))+d*A3((.12, .13, .14)); L = rng.uniform(.09, .16); bend = A3((0, 0, -.03*rng.uniform(.3, 1.5)))
        T.append(chain([tuple(p0-d*.03), tuple(p0+d*L*.45+bend*.4), tuple(p0+d*L+bend)], [rng.uniform(.034, .044), .024, .005], 4, flat=(tuple(np.cross(d, (0, 0, 1))+1e-3), 2.0)))
    for x, z in ((-.06, 1.75), (.0, 1.76), (.06, 1.755), (.11, 1.73), (-.11, 1.735)):      # fringe flicking over the goggles
        T.append(chain([(x, -.10, z+.04), (x*1.2, -.16, z+.005), (x*1.35+.01, -.18, z-.03)], [.030, .020, .004], 4, flat=((0, 1, .3), 1.6)))
    f = U(.012, base, *T); f = cut(f, ell((0, -.20, 1.60), (.13, .07, .07)), .01)
    return [sc('hair', f, (-.34, -.34, 1.46), (.34, .34, 2.02), .0050, HAIR, 3400)]

def goggles():
    """Oversized welding goggles pushed up on the forehead, strap round the head."""
    P = []; tilt = Vector((0, -.55, .83)).normalized()
    strap = [(.150*math.sin(a), .012-.152*math.cos(a)*1.02, 1.735+.035*math.cos(a)) for a in np.linspace(0, 2*math.pi, 33)[:-1]]
    P.append(tube('strap', strap, .009, 'Leather', 8, closed=True, radii=[.010]*32))
    for s in (1, -1):
        c = Vector((s*.060, -.135, 1.745)); M = frame(c, tilt)
        cup = lathe('cup', [(.034, -.022), (.044, -.016), (.048, .004), (.047, .022), (.042, .030), (.036, .030)], 'Brass', n=28, angle=40)
        rim = lathe('rim', [(.034, .022), (.049, .026), (.050, .036), (.044, .042), (.033, .040)], 'BrassDark', n=28, angle=40)
        lens = lathe('lens', [(.034, .034), (.020, .038), (0, .039)], 'Char_Lens', n=24, angle=80)
        P += [put(o, M) for o in (cup, rim, lens)]
        for a in np.linspace(0, 2*math.pi, 7)[:-1]: P.append(put(lathe('bolt', [(.0045, 0), (.004, .003), (0, .0045)], 'Steel', n=6), M @ Matrix.Translation((.0445*math.cos(a), .0445*math.sin(a), .040))))
        P.append(put(lathe('hl', [(.012, .0395), (0, .0400)], 'Eye_White', n=12), M @ Matrix.Translation((-.012, .012, 0))))
    P.append(tube('bridge', [(-.025, -.168, 1.752), (0, -.175, 1.758), (.025, -.168, 1.752)], .006, 'Leather', 8, smooth_pts=3))
    return P

# ---------- body ----------
TORSO = U(.07, ell((0, .0, 1.215), (.175, .135, .175)), ell((0, -.005, 1.075), (.160, .125, .110)), lr(ell((.135, .008, 1.335), (.075, .070, .050))), cap((0, .015, 1.32), (0, .015, 1.44), .060, .056))
BIB = poly2d([(-.115, 1.285), (.115, 1.285), (.125, 1.00), (-.125, 1.00)])
STAINS = [((.06, -.13, 1.12), .028), ((-.09, -.12, 1.22), .018), ((.03, -.13, 1.25), .012)]
def stain(c, r, k=3, seed=0):
    rng = np.random.default_rng(seed); return U(.006, ell(c, (r, r, r)), *[ell(tuple(A3(c)+rng.uniform(-r, r, 3)*1.2), (r*.55,)*3) for _ in range(k)])
def torso():
    strap = lambda p: np.minimum(.030-np.abs(np.abs(p[:, 0])-(.080+.08*np.clip((p[:, 2]-1.28)/.12, 0, 1)*(p[:, 1] < 0))), p[:, 2]-1.27)
    paint = [(lambda p: np.minimum(-BIB(p), -p[:, 1]), 'Char_Overall'), (strap, 'Char_Overall')]+[(lambda p, g=stain(c, r, 3, i): -g(p), 'Char_Grease') for i, (c, r) in enumerate(STAINS)]
    T = U(.01, TORSO, slab(TORSO, lambda p: np.maximum(BIB(p), p[:, 1]), .007, .002))
    P = [sc('torso', T, (-.26, -.22, .95), (.26, .22, 1.47), .0048, 'Char_Tee', 2400, paint)]
    pocket = slab(TORSO, lambda p: np.maximum(poly2d(rrect(.10, .075, .012, 3, -.01, 1.20))(p), p[:, 1]), .012)
    P.append(sc('pocket', pocket, (-.09, -.20, 1.14), (.07, -.05, 1.26), .0035, 'Char_OverallDark', 300))
    for s in (1, -1): P += [stud(T, (s*.090, -.5, 1.275), .014, 'Brass', .5, n=12), stud(T, (s*.090, -.5, 1.275), .006, 'BrassDark', .9, n=8, off=.007)]
    P.append(tube('pencil', [(-.03, -.155, 1.20), (-.036, -.17, 1.29)], .0055, 'Char_Pencil', 6)); P.append(tube('pencilt', [(-.036, -.17, 1.29), (-.037, -.172, 1.302)], .0055, 'Pink', 6, radii=[.0055, .002]))
    P.append(tube('screwdriver', [(.035, -.150, 1.21), (.037, -.165, 1.28)], .007, 'Plastic_Red', 8)); P.append(tube('sd2', [(.037, -.165, 1.28), (.038, -.170, 1.32)], .0025, 'Steel', 6))
    collar = rev('collar', [(.056, 1.400), (.066, 1.405), (.068, 1.420), (.058, 1.425)], 'Char_Tee', 28, None, (0, .015, 0), angle=60); P.append(collar)
    return P
def hips():
    pel = U(.04, ell((0, 0, .975), (.165, .125, .085)))
    P = [sc('pants', pel, (-.22, -.18, .85), (.22, .18, 1.10), .007, 'Char_Overall', 500)]
    belt = lambda p: ell((0, 0, .985), (.170, .130, .2))(p)
    P.append(hug('belt', belt, .985, [(-.022, -.002), (-.020, .010), (.020, .010), (.022, -.002)], 'LeatherTan', 40, angle=70))
    P.append(put(rev('buckle', [(.0, -.002), (.020, -.002), (.022, .004), (.020, .008), (0, .008)], 'Brass', 4, angle=10), frame((0, -.142, .985), (0, -1, 0)) @ Matrix.Rotation(math.radians(45), 4, 'Z')))
    for s, kind in ((1, 'wrench'), (-1, 'pouch')):
        c = A3((s*.150, -.07, .955))
        if kind == 'pouch':
            P.append(sc('pouch', rbox(tuple(c), (.055, .045, .075), .014), c-.06, c+.06, .004, 'LeatherTan', 260)); P.append(sc('flap', rbox(tuple(c+A3((0, -.006, .030))), (.058, .050, .022), .008), c-.06, c+.06, .004, 'Char_LeatherDark', 120))
        else:
            P.append(sc('loop', rbox(tuple(c), (.030, .040, .050), .008), c-.05, c+.05, .004, 'LeatherTan', 140))
            hd = sc('wr', U(.004, cap((0, 0, 0), (0, 0, -.13), .009, .009), cut(cyl_f((0, 0, -.15), .024, .010), rbox((0, 0, -.172), (.020, .03, .03), .002), .002)), (-.04, -.03, -.19), (.04, .03, .02), .003, 'Steel', 400)
            P.append(put(hd, Matrix.Translation(tuple(c+A3((s*.012, -.012, .055)))) @ Matrix.Rotation(math.radians(8), 4, 'Y')))
    return P
def cyl_f(c, r, h):
    c = A3(c); return lambda P: np.maximum(nrm((P-c)[:, [0, 2]])-r, np.abs((P-c)[:, 1])-h/2)

def arms():
    out = {}
    for s in (1, -1):
        S, E, W = ARMS[s]; P = std_arm(s, S, E, W, SKIN, SKIN, SKIN, ru=(.048, .042), rf=(.043, .038), hs=1.02, curl=(.30, .45, .55), spread=.5, hand_kw=dict(bandage=0) if s > 0 else None)
        P['Arm'].append(sc('sleeve', U(.02, ell(tuple(S+A3((s*.005, 0, -.02))), (.064, .060, .070)), cap(tuple(S), tuple(S+(E-S)*.38), .058, .056)), S-.15, S+.15, .0055, 'Char_Tee', 380))
        P['Arm'].append(ringband(S, E, .38, .058, .016, 'Char_Tee', puff=.003)); out[s] = P
    return out
def legs():
    out = {}
    for s in (1, -1):
        L, F = std_leg(s, LEGS[s][0], LEGS[s][1], 'Char_Overall', 'Char_BootBrown', 'Char_Sole', r=(.078, .066), shoe_kw=dict(w=.072, L=.15, h=.10), top=.95)
        L.append(ringband((s*.1, 0, .10), (s*.1, 0, .50), .34, .074, .045, 'Char_OverallDark', puff=.005))
        if s < 0: L.append(sc('knee', stain((s*.095, -.07, .55), .022, 3, 9), (s*.095-.06, -.12, .49), (s*.095+.06, -.02, .61), .004, 'Char_Grease', 160))
        out[s] = (L, F)
    return out

HX = scale_about((0, .015, 1.44), 1.24)
def build():
    r = Rig(ID); skeleton(r, (0, 0, .98), (0, 0, 1.03), NECK, HEAD, ARMS, LEGS)
    add_limbs(r, arms(), legs())
    face_rig(r, FACE)
    r.add('Head', hair()+goggles(), 'Head_Hair')
    r.add('Neck', capsule('neck', (0, .015, 1.38), (0, .015, 1.52), .050, .048, SKIN))
    r.add('Torso', torso()); r.add('Hips', hips())
    r.xform_group(HEADS, HX)
    return r.build()

MOODS = {
 'neutral':   dict(),
 'happy':     dict(lid=(34, 0, -24), look=(0, 3), brow=((.012, 6), (.014, 6)), mouth=dict(open=.042, smile=.75, w=.046), head=(-5, -6, 4)),
 'angry':     dict(lid=(12, -16, -54), pupil=.8, brow=((-.012, -22), (-.010, -20)), mouth=dict(open=.016, smile=-.40, w=.030, buck=.016), head=(5, 0, 0)),
 'sad':       dict(lid=(18, 20, -60), look=(4, -8), pupil=1.15, brow=((.004, 20), (.002, 18)), mouth=dict(open=.0, smile=-.40, w=.028, buck=.016), head=(9, 6, 0)),
 'surprised': dict(lid=(62, 0, -78), look=(0, 2), pupil=.7, brow=((.022, 0), (.026, 2)), eyes=1.12, mouth=dict(open=.056, smile=-.05, w=.026, shape=.6), head=(-8, 0, 0)),
 'thinking':  dict(lid=(24, -4, -60), look=(-16, 12), brow=((.016, 6), (-.008, -10)), mouth=dict(open=.0, smile=.10, asym=-.5, w=.026, buck=.016), head=(-4, 8, -8), pose=lambda r: chin_hand(r, 'R', ftwist=-90)),
}

if __name__ == '__main__':
    run(ID, build, H, FACE, MOODS, tuple(HX @ Vector((0, 0, 1.58))), hx=HX, d=2.3)
