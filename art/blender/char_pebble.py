"""Pebble: an ancient, kind talking mole who keeps a shop at 480 m. Velvety dark-grey, pink star nose with stubby tentacles,
tiny round spectacles, a knitted scarf, a lantern and huge digging claws. blender -b --factory-startup -P char_pebble.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ID = 'pebble'; FUR = 'Char_Mole'; LIGHT = 'Char_MoleLight'; PINK = 'Char_MoleNose'; H = .90
NECK = (0, .0, .56); HEAD = (0, .0, .60)
ARMS = {s: (A3((s*.165, -.03, .50)), A3((s*.235, -.07, .395)), A3((s*.255, -.12, .300))) for s in (1, -1)}
LEGS = {s: ((s*.095, .0, .21), (s*.105, -.02, .055)) for s in (1, -1)}

# ---------- head: round skull flowing into a long snout ----------
skull = ell((0, .0, .690), (.150, .150, .145))
snout = cap((0, -.090, .668), (0, -.235, .640), .085, .040)
cheek = lr(ell((.070, -.080, .640), (.070, .070, .060)))
BASE = U(.045, skull, snout, cheek)
NOSE_C = A3((0, -.278, .640))
FACE = Face(BASE, FUR, (-.20, -.31, .50), (.20, .19, .86), tris=3000, lash=True, res=.0032,
            eye=dict(x=.060, z=.718, R=.0260, sc=(1, .72, 1.06), iris='Iris_Amber', pupil=22, irisA=40, sink=.36, lid=(30, 6, -62), lidt=.0065, lashr=.0024),
            mouth=dict(z=.586, w=.032, open=.018, smile=.35, lip=.0042, lip_m=PINK, teeth=.006),
            brow=dict(pts=[(.040, .752), (.062, .764), (.086, .762), (.104, .750)], radii=[.007, .010, .009, .004], m='Char_HairGreyBlue', flat=1.6, tufts=[(0, -.008, .008), (3, .010, .006)]),
            paint=[(lambda P: -U(.03, ell((0, -.17, .60), (.07, .09, .05)), ell((0, -.12, .58), (.10, .09, .05)))(P), LIGHT)])

def star_nose():
    """The pink star: a fleshy disc with twenty-two stubby tentacles."""
    c = NOSE_C; f = ell(tuple(c+A3((0, .012, 0))), (.032, .022, .030))
    T = []
    for i in range(22):
        a = 2*math.pi*(i+.5)/22; d = A3((math.cos(a), -.25, math.sin(a))); d /= np.linalg.norm(d); p0 = c+A3((math.cos(a)*.020, -.004, math.sin(a)*.018))
        L = .022 if abs(math.sin(a)) < .9 else .018; T.append(cap(tuple(p0), tuple(p0+d*L), .0070, .0055))
    f = U(.004, f, *T); f = U(.003, f, lr(ell(tuple(c+A3((.006, -.012, .004))), (.004, .004, .005))))
    nos = lr(ell(tuple(c+A3((.0065, -.016, .002))), (.0032, .004, .005)))
    return [sc('star', cut(f, nos, .002), c-.07, c+.07, .0020, PINK, 2200)]
def ears_and_fur():
    P = []; f = lr(ell((.135, .03, .720), (.020, .020, .016)))
    tuft = U(.006, chain([(0, -.02, .82), (.005, -.03, .855), (.015, -.02, .875)], [.010, .006, .002], 4), chain([(-.012, .0, .82), (-.022, -.005, .850), (-.030, .005, .862)], [.009, .005, .002], 4))
    P.append(sc('ears', U(.004, f, tuft), (-.18, -.08, .66), (.18, .08, .90), .0035, FUR, 500))
    return P
def spectacles():
    P = []
    for s in (1, -1):
        c = A3(FACE.E['L' if s > 0 else 'R'])+A3((0, -.034, 0)); P.append(torus('rim', .030, .0022, 'Brass', tuple(c), (90, 0, s*14), 26, 6))
        P.append(tube('temple', [tuple(c+A3((s*.029, .006, .002))), (s*.115, -.03, .728), (s*.138, .03, .715)], .0018, 'Brass', 5, smooth_pts=3))
    cl, cr = A3(FACE.E['L'])+A3((0, -.034, 0)), A3(FACE.E['R'])+A3((0, -.034, 0))
    P.append(tube('bridge', [tuple(cr+A3((.029, -.004, .004))), (0, -.135, cl[2]-.004), tuple(cl+A3((-.029, -.004, .004)))], .0022, 'Brass', 5, smooth_pts=3))
    return P

# ---------- body ----------
BODY = U(.08, ell((0, .010, .390), (.205, .185, .215)), ell((0, .0, .260), (.190, .170, .120)), cap((0, .0, .50), (0, .0, .60), .130, .120))
def torso():
    belly = lambda P: -ell((0, -.12, .37), (.14, .10, .17))(P)
    P = [sc('body', BODY, (-.28, -.26, .20), (.28, .26, .66), .0058, FUR, 2400, [(belly, LIGHT)])]
    # knitted scarf: a fat wrapped roll with stripes and one end hanging down the front
    roll = lambda p: nrm(np.column_stack((nrm(p[:, :2]*A3((1, 1.08, 1))[:2])-.140, (p[:, 2]-.522)*1.4)))-.040
    stripe = lambda p: np.sin(np.arctan2(p[:, 1], p[:, 0])*9)
    P.append(sc('scarf', roll, (-.22, -.22, .50), (.22, .22, .63), .0040, 'Char_ScarfA', 1600, [(stripe, 'Char_ScarfB')]))
    end = chain([(.06, -.15, .52), (.085, -.180, .46), (.09, -.188, .39), (.088, -.183, .34)], [.034, .033, .032, .030], 4, flat=((0, 1, 0), 2.4))
    P.append(sc('scarfend', end, (-.02, -.25, .30), (.16, -.10, .60), .0038, 'Char_ScarfA', 700, [(lambda p: np.sin(p[:, 2]*120), 'Char_ScarfB')]))
    for x in (.065, .085, .105): P.append(tube('fringe', [(x, -.185, .33), (x+.002, -.187, .305)], .0045, 'Char_ScarfA', 5))
    return P
def hips():
    tail = chain([(0, .15, .22), (0, .20, .20), (0, .225, .17)], [.030, .022, .010], 4)
    return [sc('tail', tail, (-.05, .10, .12), (.05, .26, .27), .004, PINK, 260), sc('seat', ell((0, 0, .24), (.15, .13, .07)), (-.2, -.16, .15), (.2, .16, .33), .008, FUR, 160)]

def claw_hand(name, M, curl=.35, lantern=False):
    """Spade paw: broad pink palm, velvet back, four huge pale claws."""
    palm = U(.02, ell((0, 0, .055), (.072, .032, .062)), cap((0, 0, -.02), (0, 0, .03), .042, .048))
    C = []
    for i in range(4):
        x = .045-.030*i; p = A3((x, 0, .085)); a = 0; pts = [p]
        for L, b in ((.032, 30), (.030, 45), (.024, 45)): a += math.radians(b*(curl+.5)); p = p+L*A3((x*.25, -math.sin(a), math.cos(a))); pts.append(p)
        C.append(chain([tuple(q) for q in pts], [.022, .019, .012, .003], 4, flat=((1, 0, 0), 1.35)))
    t0 = A3((.055, -.010, .030)); tp = [t0, t0+A3((.030, -.020, .022)), t0+A3((.045, -.040, .030))]
    C.append(chain([tuple(q) for q in tp], [.014, .010, .002], 4))
    lo, hi = box_of((-.12, -.14, -.06), (.16, .10, .26), M); back = lambda P: ell((0, .03, .04), (.07, .03, .08))(P)
    o = [sc(name, place(palm, M), lo, hi, .0032, PINK, 700, [(lambda P, g=place(back, M): -g(P), FUR)]), sc(name+'_claws', place(U(.006, *C), M), lo, hi, .0026, 'Char_Claw', 900)]
    return o
def lantern(c):
    """Brass storm lantern hanging from a bail at point c."""
    P = []; z0 = c[2]-.165; L = lambda *a: tuple(A3(c)+A3(a))
    P.append(lathe('base', [(0, 0), (.048, 0), (.052, .010), (.050, .024), (.040, .028)], 'Brass', (c[0], c[1], z0), n=24, angle=40))
    P.append(lathe('glass', [(.032, .026), (.040, .060), (.038, .095), (.028, .112)], 'Glow_Warm', (c[0], c[1], z0), n=20, angle=60))
    P.append(lathe('top', [(.030, .108), (.046, .112), (.044, .124), (.024, .138), (.012, .150), (0, .152)], 'Brass', (c[0], c[1], z0), n=24, angle=40))
    for a in np.linspace(0, 2*math.pi, 5)[:-1]: P.append(tube('cage', [(c[0]+.046*math.cos(a), c[1]+.046*math.sin(a), z0+.024), (c[0]+.050*math.cos(a), c[1]+.050*math.sin(a), z0+.062), (c[0]+.044*math.cos(a), c[1]+.044*math.sin(a), z0+.110)], .0035, 'BrassDark', 5, smooth_pts=2))
    P.append(tube('bail', [(c[0]+.036, c[1], z0+.130), (c[0]+.030, c[1], z0+.165), (c[0], c[1], c[2]+.008), (c[0]-.030, c[1], z0+.165), (c[0]-.036, c[1], z0+.130)], .0030, 'Iron', 6, smooth_pts=3))
    return P
def arms():
    out = {}
    for s in (1, -1):
        S, E, W = ARMS[s]; P = {'Arm': [capsule('upper', tuple(S), tuple(E), .062, .056, FUR)], 'Forearm': [capsule('fore', tuple(E), tuple(W), .056, .050, FUR)]}
        d = (W-E)/np.linalg.norm(W-E); M = hand_frame(W+d*.005, d, (s, .25, .2), s); P['Hand'] = claw_hand('hand', M, .30 if s > 0 else .55)
        if s < 0: P['Hand'] += lantern(tuple(W+d*.10+A3((0, -.012, 0))))
        out[s] = P
    return out
def legs():
    out = {}
    for s in (1, -1):
        hp, an = A3(LEGS[s][0]), A3(LEGS[s][1]); L = [capsule('thigh', tuple(hp), tuple(an+A3((0, 0, .03))), .070, .050, FUR)]
        foot = U(.02, ell((0, -.04, .030), (.058, .085, .030)), ell((0, .0, .045), (.048, .050, .040)))
        C = [chain([(x, -.110, .030), (x*1.1, -.140, .022), (x*1.15, -.155, .010)], [.011, .008, .002], 3) for x in (-.028, -.009, .009, .028)]
        M = basis(an*A3((1, 1, 0)), (1, 0, 0), (0, 1, 0), (0, 0, 1)) @ Matrix.Rotation(math.radians(-s*10), 4, 'Z')
        F = [sc('foot', place(foot, M), (an[0]-.12, -.18, -.01), (an[0]+.12, .10, .12), .0040, PINK, 700, [(lambda P, g=place(ell((0, .02, .06), (.06, .07, .04)), M): -g(P), FUR)]),
             sc('toes', place(U(.004, *C), M), (an[0]-.12, -.22, -.01), (an[0]+.12, .0, .07), .0028, 'Char_Claw', 500)]
        out[s] = (L, F)
    return out

def build():
    r = Rig(ID); skeleton(r, (0, 0, .26), (0, 0, .30), NECK, HEAD, ARMS, LEGS)
    add_limbs(r, arms(), legs())
    face_rig(r, FACE)
    r.add('Head', star_nose()+ears_and_fur()+spectacles(), 'Head_Hair')
    r.add('Torso', torso()); r.add('Hips', hips())
    return r.build()

MOODS = {
 'neutral':   dict(head=(0, 0, 4)),
 'happy':     dict(lid=(34, 6, -22), look=(0, 3), brow=((.008, 8), (.008, 8)), mouth=dict(open=.026, smile=.70, w=.034), head=(-5, -8, 4)),
 'angry':     dict(lid=(12, -16, -56), pupil=.8, brow=((-.008, -24), (-.008, -24)), mouth=dict(open=.010, smile=-.45, w=.026, teeth=.005), head=(4, 0, 0)),
 'sad':       dict(lid=(16, 22, -60), look=(4, -8), pupil=1.1, brow=((.003, 22), (.003, 22)), mouth=dict(open=.0, smile=-.45, w=.024), head=(10, 6, 0)),
 'surprised': dict(lid=(60, 0, -78), look=(0, 2), pupil=.75, brow=((.014, 0), (.016, 2)), eyes=1.15, mouth=dict(open=.036, smile=-.05, w=.018, shape=.6), head=(-8, 0, 0)),
 'thinking':  dict(lid=(22, -2, -58), look=(-14, 12), brow=((.010, 6), (-.006, -12)), mouth=dict(open=.0, smile=.10, asym=-.5, w=.022), head=(-4, 8, -8), pose=lambda r: chin_hand(r, 'L', off=(0, -.06, -.07), pole=(1, -.5, -1))),
}

if __name__ == '__main__':
    run(ID, build, H, FACE, MOODS, (0, -.05, .60), d=1.55, el=2)
