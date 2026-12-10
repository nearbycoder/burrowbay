"""Nana Ottilie: cheerful, adventurous, a little mysterious (seen in the photo and the ending). Dig helmet with a lamp and
goggles, sheepskin-collared flight jacket, khaki trousers in tall boots, and Old Bess in her right hand.
blender -b --factory-startup -P char_nana.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ID = 'nana'; SKIN = 'Char_SkinBrown'; HAIR = 'Hair_Grey'; H = 1.66
NECK = (0, .015, 1.215); HEAD = (0, .015, 1.27)
ARMS = {s: arm_joints((s*.205, .012, 1.180), .255, .230, 18, s, .07, .04) for s in (1, -1)}
LEGS = {s: ((s*.095, 0, .77), (s*.100, 0, .095)) for s in (1, -1)}

# ---------- head ----------
cran = ell((0, .015, 1.465), (.142, .148, .152))
jaw = ell((0, -.028, 1.375), (.106, .108, .084))
chin = ell((0, -.082, 1.327), (.042, .044, .038))
cheek = lr(ell((.068, -.088, 1.398), (.056, .050, .044)))
nose = U(.010, ell((0, -.160, 1.418), (.026, .023, .022)), ell((0, -.142, 1.440), (.014, .020, .024)))
ear = lr(ell((.140, .015, 1.420), (.020, .032, .044), (0, 0, -8)))
crows = lr(U(0, *[chain([(.100, -.110, 1.468+dz), (.118, -.095, 1.474+dz*1.6)], [.0025, .0018], 3) for dz in (-.012, .0, .012)]))
smile = lr(chain([(.030, -.152, 1.408), (.044, -.146, 1.382), (.050, -.134, 1.356)], [.0030, .0035, .0022], 4))
BASE = cut(cut(U(.008, U(.035, cran, jaw, chin, cheek), nose, ear), crows, .003), smile, .004)
FACE = Face(BASE, SKIN, (-.19, -.23, 1.27), (.19, .20, 1.64), tris=3000, lashes=1,
            eye=dict(x=.054, z=1.462, R=.0320, sc=(1, .62, 1.06), iris='Char_IrisHazel', sink=.45, lid=(30, 8, -46)),
            mouth=dict(z=1.355, w=.034, open=.026, smile=.55, lip=.0055, teeth=.009, lip_m=lip_of(SKIN)),
            brow=dict(pts=[(.022, 1.515), (.050, 1.532), (.082, 1.533), (.106, 1.520)], radii=[.007, .010, .009, .004], m='Char_HairWhite', flat=1.6), blush=(.082, 1.400, .026))

def hair():
    C = [((s*x, y, z), r) for s in (1, -1) for (x, y, z, r) in ((.138, -.02, 1.47, .026), (.146, .03, 1.44, .028), (.134, .08, 1.42, .028), (.10, .12, 1.43, .030), (.14, -.05, 1.50, .020))]
    C += [((s*x, .128-.25*x*x, 1.385), .036) for s in (1, -1) for x in (.0, .055, .10)] + [((0, .14, 1.44), .032), ((.05, .135, 1.47), .028), ((-.05, .135, 1.47), .028), ((0, .17, 1.50), .040)]
    f = U(.012, *[ell(c, (r, r, r)) for c, r in C]); f = U(.02, f, both(grow(cran, .008), half((0, 0, -1), -1.43), .01)); f = cut(f, ell((0, -.16, 1.44), (.14, .09, .09)), .01)
    return [sc('hair', f, (-.20, -.20, 1.33), (.20, .23, 1.60), .0045, HAIR, 1900)]
def helmet():
    c = (0, .012, 1.525); R = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-7), 4, 'X')
    dome = [(.158, -.004)] + [(.161*math.cos(t)**.85, .010+.168*math.sin(t)) for t in np.linspace(0, math.pi/2, 13)]
    P = [put(rev('dome', dome, 'Char_Helmet', 48, lambda a, j: 1+.04*abs(math.cos(a*4))**8*(j > 2 and j < 12), angle=60), R)]
    brim = add_mesh('brim', [[(r*math.cos(a), r*math.sin(a)*1.06, z+.025*max(0, -math.sin(a))**2*(r > .17)) for a in np.linspace(0, 2*math.pi, 49)[:-1]] for r, z in ((.156, .000), (.200, -.010), (.212, -.004), (.214, .006), (.200, .004), (.158, .014))], 'Char_Helmet', angle=50)
    P.append(put(brim, R)); P.append(put(rev('ridge', [(.0, .175), (.010, .181), (.012, .172)], 'Char_Helmet', 24), R))
    P.append(put(tube('crest', [(0, -.14+.01*0, .10), (0, -.08, .158), (0, .0, .180), (0, .08, .158), (0, .14, .10)], .010, 'Char_Helmet', 8, smooth_pts=3), R))
    L = R @ Matrix.Translation((0, -.168, .085)) @ Matrix.Rotation(math.radians(98), 4, 'X')
    P += [put(lathe('lamp', [(0, -.02), (.030, -.02), (.036, .0), (.040, .030), (.038, .040), (.032, .040)], 'Brass', n=28, angle=40), L), put(lathe('lens', [(.032, .036), (.018, .042), (0, .044)], 'Glow_Warm', n=24, angle=80), L)]
    P.append(put(rbox_mesh((.040, .030, .040), 'Brass', .008), R @ Matrix.Translation((0, -.155, .070))))
    # goggles strapped round the helmet, resting on the brim
    for s in (1, -1):
        G = R @ Matrix.Translation((s*.072, -.150, .034)) @ Matrix.Rotation(math.radians(-70), 4, 'X') @ Matrix.Rotation(math.radians(-s*22), 4, 'Y')
        P += [put(lathe('cup', [(.024, -.012), (.030, -.008), (.032, .008), (.028, .016), (.022, .016)], 'Brass', n=22, angle=40), G), put(lathe('gl', [(.023, .012), (0, .018)], 'Char_Lens', n=20, angle=80), G)]
    strap = [((.163)*math.sin(a), (.163)*math.cos(a)*-1.03, .040+.004*math.cos(a)) for a in np.linspace(0, 2*math.pi, 33)[:-1]]
    P.append(put(tube('strap', strap, .008, 'Char_LeatherDark', 6, closed=True), R))
    return P
def rbox_mesh(size, m, bv): return box('b', size, m, bv=bv)

def old_bess(M):
    """Old Bess, Nana's dig-gun: teal enamel barrel, brass bands, a pressure gauge, a copper tank and a drill-bit head.
    Built along local +Z (barrel) with the pistol grip on local -X, then placed by M."""
    P = []; F = lambda o, rot=(0, 0, 0), loc=(0, 0, 0): xform(o, loc, rot)
    P.append(lathe('barrel', [(0, -.10), (.040, -.10), (.046, -.09), (.046, .16), (.040, .18), (.030, .19)], 'Enamel_Teal', (0, 0, 0), n=20, angle=40))
    for z in (-.075, .02, .14): P.append(torus('band', .047, .006, 'Brass', (0, 0, z), (0, 0, 0), 20, 5))
    P.append(lathe('tank', [(0, -.20), (.035, -.20), (.050, -.18), (.052, -.12), (.046, -.095), (0, -.095)], 'Copper', n=20, angle=40))
    P.append(lathe('cone', [(.030, .185), (.034, .20), (.022, .27), (.008, .31), (0, .318)], 'Steel', n=24, angle=35))
    for i in range(3): P.append(tube('flute', [(.031*math.cos(a+i*2.09), .031*math.sin(a+i*2.09), .20+.11*a/6.3) for a in np.linspace(0, 6.3, 12)], .0045, 'SteelDark', 4, radii=[.0045*(1-.7*k/11) for k in range(12)]))
    P.append(F(lathe('gauge', [(0, 0), (.022, 0), (.024, .010), (.022, .014), (0, .014)], 'Brass', n=20), (0, 90, 0), (.044, 0, .05)))
    P.append(F(lathe('face', [(.018, .0145), (0, .0150)], 'Paper', n=16), (0, 90, 0), (.044, 0, .05)))
    P.append(capsule('grip', (-.035, 0, -.045), (-.120, 0, -.075), .019, .017, 'Wood_Walnut'))
    P.append(F(torus('guard', .026, .005, 'Brass', n=20, k=6), (90, 0, 0), (-.052, 0, -.005)))
    P.append(capsule('fore', (-.040, 0, .085), (-.095, 0, .095), .016, .015, 'Wood_Walnut'))
    return [put(o, M) for o in P]

# ---------- body ----------
TORSO = U(.06, ell((0, .0, 1.010), (.175, .135, .165)), ell((0, -.005, .870), (.160, .125, .100)), lr(ell((.135, .008, 1.130), (.072, .068, .050))), cap((0, .015, 1.10), (0, .015, 1.23), .056, .052))
def torso():
    T = TORSO
    P = [sc('jacket', T, (-.25, -.21, .76), (.25, .21, 1.27), .0050, 'Char_Jacket', 1900, [(lambda p: .006-np.abs(p[:, 0]+.01)+0*np.minimum(-p[:, 1], 1), 'Char_LeatherDark')])]
    collar = sc('collar', U(.02, lambda p: nrm(np.column_stack((nrm((p[:, :2]-A3((0, .015)))*A3((1, 1.1))[:2])-.098, (p[:, 2]-1.200)*1.2)))-.044, *[slab(TORSO, poly2d([(s*.030, 1.215), (s*.135, 1.185), (s*.118, 1.120), (s*.070, 1.100), (s*.092, 1.060), (s*.030, .985)], front=-1), .016, .004) for s in (1, -1)]), (-.20, -.20, 1.00), (.20, .20, 1.27), .0045, 'Char_Sheep', 1100)
    P.append(collar)
    for z in (1.02, .94): P += [stud(T, (s*.085, -.5, z), .010, 'Brass', .6, n=8) for s in (1, -1)]
    for s in (1, -1):
        pk = slab(T, lambda p, s=s: np.maximum(poly2d(rrect(.085, .055, .010, 3, s*.085, 1.06))(p), p[:, 1]), .008); P.append(sc('pocket', pk, (s*.085-.06, -.20, 1.02), (s*.085+.06, -.05, 1.10), .004, 'Char_LeatherDark', 180))
    P.append(hug('waist', T, .80, [(-.022, -.003), (-.020, .010), (.020, .010), (.022, -.003)], 'Char_Sheep', 40, angle=70))
    return P
def hips():
    P = [sc('pants', U(.03, ell((0, 0, .78), (.150, .118, .090))), (-.19, -.16, .66), (.19, .16, .90), .007, 'Char_Khaki', 350)]
    P.append(hug('belt', lambda p: ell((0, 0, .79), (.153, .120, .3))(p), .79, [(-.016, -.002), (-.014, .007), (.014, .007), (.016, -.002)], 'Char_LeatherDark', 40, angle=70))
    c = A3((.135, -.07, .74)); P.append(sc('pouch', rbox(tuple(c), (.050, .040, .065), .012), c-.06, c+.06, .004, 'LeatherTan', 220))
    return P

def arms():
    out = {}
    for s in (1, -1):
        S, E, W = ARMS[s]; kw = dict(curl=(1.05, 1.1, 1.15), thumb=.95, spread=0) if s < 0 else dict(curl=(.40, .50, .58), thumb=.30, spread=.4)
        P = std_arm(s, S, E, W, 'Char_Jacket', 'Char_Jacket', SKIN, ru=(.066, .060), rf=(.060, .052), hs=1.0, cuff=dict(m='Char_Sheep', r=.060, w=.048, t=.9, puff=.007), **kw)
        if s < 0:
            d = (W-E)/np.linalg.norm(W-E); M = hand_frame(W+d*.005, d, (s, .15, 0), s)
            P['Hand'] += old_bess(M @ Matrix.Translation((0, -.028, .070)) @ Matrix.Rotation(math.radians(-6), 4, 'Y') @ Matrix.Translation((.078, 0, .060)))
        out[s] = P
    return out
def legs():
    out = {}
    for s in (1, -1):
        L, F = std_leg(s, LEGS[s][0], LEGS[s][1], 'Char_Khaki', 'Char_BootBrown', 'Char_Sole', r=(.070, .060), shoe_kw=dict(w=.068, L=.14, h=.09), top=.80)
        F.append(capsule('shaft', (s*.100, 0, .08), (s*.100, 0, .31), .076, .072, 'Char_BootBrown')); F.append(ringband((s*.1, 0, .1), (s*.1, 0, .33), .97, .079, .024, 'Char_LeatherDark', puff=.004)); out[s] = (L, F)
    return out

HX = scale_about((0, .015, 1.24), 1.20)
def build():
    r = Rig(ID); skeleton(r, (0, 0, .80), (0, 0, .85), NECK, HEAD, ARMS, LEGS)
    add_limbs(r, arms(), legs())
    face_rig(r, FACE)
    r.piv('Hat', 'Head', (0, .012, 1.525)); r.add('Hat', helmet())
    r.add('Head', hair(), 'Head_Hair')
    r.add('Neck', capsule('neck', (0, .015, 1.17), (0, .020, 1.33), .068, .064, SKIN))
    r.add('Torso', torso()); r.add('Hips', hips())
    r.xform_group(HEADS, HX)
    return r.build()

MOODS = {
 'neutral':   dict(head=(-2, -4, 4)),
 'happy':     dict(lid=(30, 8, -14), look=(0, 3), brow=((.010, 8), (.012, 8)), mouth=dict(open=.040, smile=.75, w=.042), head=(-6, -6, 5)),
 'angry':     dict(lid=(10, -16, -52), pupil=.8, brow=((-.010, -22), (-.008, -20)), mouth=dict(open=.014, smile=-.40, w=.028, teeth=.007, lowteeth=.006), head=(4, 0, 0), pose=lambda r: cross_arms(r)),
 'sad':       dict(lid=(14, 22, -58), look=(4, -8), pupil=1.15, brow=((.004, 20), (.002, 18)), mouth=dict(open=.0, smile=-.40, w=.026), head=(9, 6, 0)),
 'surprised': dict(lid=(58, 0, -76), look=(0, 2), pupil=.7, brow=((.020, 0), (.024, 2)), eyes=1.10, mouth=dict(open=.050, smile=.0, w=.024, shape=.6), head=(-7, 0, 0)),
 'thinking':  dict(lid=(20, 0, -50), look=(-14, 12), brow=((.016, 6), (-.006, -10)), mouth=dict(open=.0, smile=.25, asym=-.4, w=.026), head=(-4, 8, -6), pose=lambda r: chin_hand(r, 'L', ftwist=90)),
}

if __name__ == '__main__':
    run(ID, build, H, FACE, MOODS, tuple(HX @ Vector((0, 0, 1.42))), hx=HX, d=2.25)
