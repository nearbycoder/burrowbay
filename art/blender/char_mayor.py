"""Mayor Bartholomew Pudge: round, pompous, ribbon-cutting obsessed. A magnificent handlebar moustache, top hat, purple sash
with a giant gold medallion, a gold pocket watch on a chain, and tiny legs. blender -b --factory-startup -P char_mayor.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ID = 'mayor'; SKIN = 'Char_SkinPink'; HAIR = 'Char_HairChestnut'; H = 1.66; DROP = .22
NECK = (0, .0, 1.20); HEAD = (0, .0, 1.25)
ARMS = {s: arm_joints((s*.265, .0, 1.115), .215, .200, 30, s, .07, .05) for s in (1, -1)}
LEGS = {s: ((s*.105, 0, .56), (s*.115, -.01, .085+DROP)) for s in (1, -1)}      # built in the tall frame, then the body drops onto tiny legs

# ---------- head ----------
cran = ell((0, .010, 1.445), (.150, .150, .150))
jowl = ell((0, -.030, 1.355), (.140, .130, .095))
dbl = ell((0, -.075, 1.285), (.085, .075, .045))
cheek = lr(ell((.075, -.090, 1.395), (.060, .052, .048)))
nose = U(.010, ell((0, -.170, 1.405), (.036, .032, .032)), ell((0, -.150, 1.430), (.018, .024, .026)))
ear = lr(ell((.150, .010, 1.415), (.022, .034, .046), (0, 0, -10)))
BASE = U(.010, U(.040, cran, jowl, dbl, cheek), nose, ear)
stache = lr(U(.012, chain([(.002, -.188, 1.372), (.040, -.183, 1.362), (.085, -.160, 1.352), (.122, -.120, 1.362), (.140, -.098, 1.392), (.130, -.098, 1.418), (.114, -.106, 1.412)], [.019, .024, .021, .015, .011, .008, .006], 6, flat=((0, 1, .3), 1.3))))
MOUTH_F = U(.008, BASE, stache)
FACE = Face(BASE, SKIN, (-.21, -.25, 1.23), (.21, .20, 1.62), tris=3000,
            eye=dict(x=.056, z=1.452, R=.0300, sc=(1, .62, 1.06), iris='Char_IrisBlue', sink=.45, lid=(18, -4, -54)),
            mouth=dict(z=1.322, w=.030, open=.022, smile=.20, lip=.0052, teeth=.008),
            brow=dict(pts=[(.020, 1.508), (.050, 1.524), (.088, 1.526), (.122, 1.508)], radii=[.010, .015, .014, .007], m=HAIR, flat=1.5, tufts=[(3, .012, .010)]),
            blush=(.090, 1.385, .030))

def hair():
    P = [sc('stache', stache, (-.18, -.23, 1.30), (.18, -.06, 1.45), .0030, HAIR, 1400)]
    side = lr(U(.02, ell((.140, .040, 1.440), (.035, .080, .065)), ell((.120, .100, 1.430), (.040, .060, .060))))
    back = ell((0, .125, 1.425), (.110, .050, .060)); f = cut(U(.02, side, back), ell((0, -.08, 1.44), (.17, .10, .2)), .02)
    P.append(sc('hair', f, (-.21, -.10, 1.33), (.21, .20, 1.53), .0045, 'Hair_Grey', 900))
    return P
def tophat():
    c = (0, .010, 1.545); R = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-6), 4, 'X') @ Matrix.Rotation(math.radians(4), 4, 'Y')
    P = [put(rev('brim', [(.120, -.004), (.215, -.002), (.232, .006), (.228, .016), (.205, .012), (.140, .014), (.120, .016)], 'Char_Tailcoat', 40, lambda a, j: 1, angle=60), R)]
    for v in P[0].data.vertices:
        q = R.inverted() @ v.co; up = .030*(q.x/.22)**2; v.co = R @ Vector((q.x, q.y*.92, q.z+up))
    P.append(put(rev('crown', [(.128, .010), (.130, .060), (.124, .180), (.132, .215), (.130, .222), (.100, .226), (0, .227)], 'Char_Tailcoat', 40, angle=40), R))
    P.append(put(rev('band', [(.128, .016), (.1325, .018), (.131, .058), (.127, .060)], 'Char_Sash', 40, angle=60), R))
    P.append(put(lathe('buckle', [(0, .0), (.022, .0), (.022, .006), (0, .006)], 'Gold', n=4, angle=10), R @ Matrix.Translation((0, -.135, .037)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(math.radians(45), 4, 'Z')))
    return P

# ---------- body: one magnificent egg ----------
EGG = U(.06, ell((0, -.010, .930), (.290, .262, .345)), lr(ell((.185, .0, 1.120), (.090, .085, .060))), cap((0, .0, 1.18), (0, .0, 1.25), .085, .080))
VEST = poly2d([(-.070, 1.22), (.070, 1.22), (.17, 1.05), (.20, .80), (.13, .66), (-.13, .66), (-.20, .80), (-.17, 1.05)])
SN = A3((math.sin(math.radians(36)), 0, math.cos(math.radians(36))))      # sash plane normal (right shoulder to left hip)
def sash(P): return np.abs((P-A3((0, 0, .98))) @ SN)-.048
def torso():
    paint = [(lambda p: np.minimum(-VEST(p), -p[:, 1]), 'Char_Waistcoat')]
    T = U(.006, EGG, slab(EGG, lambda p: np.maximum(VEST(p), p[:, 1]), .006, .002))
    P = [sc('egg', T, (-.36, -.33, .55), (.36, .33, 1.30), .0058, 'Char_Tailcoat', 2600, paint)]
    S = both(grow(EGG, .014), lambda p: sash(p), .004); S = both(S, lambda p: -EGG(p)-.002+0*p[:, 0], .002)
    P.append(sc('sash', S, (-.36, -.33, .55), (.36, .33, 1.32), .0045, 'Char_Sash', 1300))
    for z in (1.10, 1.00, .90, .80, .70):
        q = (.0 if z > .75 else .0, -.5, z)
        if abs(((A3((0, -.27, z))-A3((0, 0, .98))) @ SN)) > .055: P.append(stud(T, q, .0105, 'Gold', .6, n=10))
    # giant medallion on the sash
    mc = hit(EGG, [(.10, -.6, 1.02)], (0, 1, 0), .020)[0]; g = grad(EGG, A3([tuple(mc)]))[0]; g /= np.linalg.norm(g); M = frame(tuple(mc), tuple(g))
    med = [lathe('med', [(0, -.006), (.070, -.006), (.076, .000), (.074, .010), (.062, .014), (.056, .010), (0, .012)], 'Gold', n=40, angle=40),
           prism('star', [(.040*math.cos(math.radians(90+36*i))*(1 if i % 2 == 0 else .45), .040*math.sin(math.radians(90+36*i))*(1 if i % 2 == 0 else .45)) for i in range(10)], .008, 'Gold', (0, 0, .014), (-90, 0, 0), bv=.002, seg=1)]
    P += [put(o, M) for o in med]
    P += [put(prism('rib', [(-.026, .02), (.026, .02), (.032, .085), (0, .070), (-.032, .085)], .004, 'Char_Sash', (0, 0, -.004), (-90, 0, 0), bv=.001, seg=1), M)]
    # pocket watch on its chain
    wc = hit(EGG, [(-.12, -.6, .83)], (0, 1, 0), .008)[0]; gw = grad(EGG, A3([tuple(wc)]))[0]; gw /= np.linalg.norm(gw); MW = frame(tuple(wc), tuple(gw))
    P += [put(o, MW) for o in (lathe('watch', [(0, -.004), (.030, -.004), (.033, .002), (.031, .010), (.026, .012), (0, .012)], 'Gold', n=28, angle=40), lathe('face', [(.024, .0125), (0, .0135)], 'Paper', n=24), put(cyl('hand', .0018, .022, 'Ink', (0, .006, .015), (90, 0, 0), bv=0, n=4), Matrix.Rotation(.6, 4, 'Z')))]
    P.append(put(torus('bow', .007, .0025, 'Gold', (0, .036, .004), (0, 90, 0), 12, 5), MW))
    ch = [tuple(q) for q in hit(EGG, [(-.12, -.6, .87), (-.08, -.6, .93), (-.03, -.6, .955), (0, -.6, .96)], (0, 1, 0), .010)]
    P.append(tube('chain', ch, .0028, 'Gold', 5, smooth_pts=4))
    P.append(rev('collar', [(.080, 1.205), (.090, 1.205), (.094, 1.240), (.086, 1.250)], 'Paper', 32, angle=60))
    P.append(sc('cravat', U(.006, ell((0, -.085, 1.215), (.030, .020, .028)), lr(ell((.030, -.080, 1.205), (.030, .012, .018), (0, 20, 0)))), (-.07, -.12, 1.17), (.07, -.05, 1.26), .0028, 'Paper', 400))
    return P
def tails():
    t = lr(chain([(.07, .20, .74), (.085, .215, .64), (.090, .195, .54), (.085, .165, .49)], [.075, .070, .058, .040], 4, flat=((0, 1, 0), 3.2)))
    t = both(t, half((0, -1, 0), -.10), .02)
    return [sc('tails', t, (-.25, .05, .40), (.25, .35, .85), .0045, 'Char_Tailcoat', 900), sc('pelvis', ell((0, 0, .62), (.17, .13, .08)), (-.2, -.16, .52), (.2, .16, .72), .008, 'Char_Pinstripe', 160)]

def arms():
    out = {}
    for s in (1, -1):
        S, E, W = ARMS[s]; P = std_arm(s, S, E, W, 'Char_Tailcoat', 'Char_Tailcoat', SKIN, ru=(.064, .058), rf=(.058, .052), hs=1.02, curl=(.35, .45, .55), spread=.5, cuff=dict(m='Paper', r=.056, w=.03, t=.97, puff=.005))
        out[s] = P
    return out
def legs():
    out = {}
    for s in (1, -1):
        hp, an = A3(LEGS[s][0]), A3(LEGS[s][1])-A3((0, 0, DROP)); hp[2] -= DROP
        L, F = std_leg(s, hp, an, 'Char_Pinstripe', 'Char_Visor', 'Char_Visor', r=(.074, .064), shoe_kw=dict(w=.066, L=.14, h=.070), top=hp[2]+.02)
        F.append(ringband((s*.115, -.01, .06), (s*.115, -.01, .20), .45, .066, .06, 'Paper', puff=.004)); out[s] = (L, F)
    return out

HX = scale_about((0, .0, 1.22), 1.10)
def build():
    r = Rig(ID); skeleton(r, (0, 0, .60), (0, 0, .66), NECK, HEAD, ARMS, LEGS)
    add_limbs(r, arms(), {s: ([], []) for s in (1, -1)})
    face_rig(r, FACE, MOUTH_F)
    r.piv('Hat', 'Head', (0, .01, 1.545)); r.add('Hat', tophat())
    r.add('Head', hair(), 'Head_Hair')
    r.add('Neck', capsule('neck', (0, .0, 1.18), (0, .0, 1.32), .085, .080, SKIN))
    r.add('Torso', torso()); r.add('Hips', tails())
    r.xform_group(HEADS, HX); r.xform_group([n for n in r.P if n != 'Root'], Matrix.Translation((0, 0, -DROP)))
    for s, k in ((1, 'L'), (-1, 'R')): L, F = legs()[s]; r.add('Leg'+k, L); r.add('Foot'+k, F)
    return r.build()

MOODS = {
 'neutral':   dict(head=(-6, 0, 0)),
 'happy':     dict(lid=(24, 2, -18), look=(0, 3), brow=((.012, 6), (.014, 6)), mouth=dict(open=.036, smile=.60, w=.034), head=(-8, -6, 0)),
 'angry':     dict(lid=(6, -18, -52), pupil=.8, brow=((-.012, -24), (-.010, -22)), mouth=dict(open=.016, smile=-.45, w=.028, teeth=.007, lowteeth=.006), head=(4, 0, 0)),
 'sad':       dict(lid=(10, 22, -58), look=(4, -8), pupil=1.15, brow=((.004, 20), (.002, 18)), mouth=dict(open=.0, smile=-.45, w=.026), head=(9, 6, 0)),
 'surprised': dict(lid=(55, 0, -76), look=(0, 2), pupil=.65, brow=((.022, 0), (.026, 2)), eyes=1.15, mouth=dict(open=.048, smile=-.05, w=.020, shape=.6), head=(-8, 0, 0)),
 'thinking':  dict(lid=(16, -4, -56), look=(-14, 12), brow=((.016, 6), (-.008, -10)), mouth=dict(open=.0, smile=.05, asym=-.4, w=.024), head=(-5, 8, -6), pose=lambda r: chin_hand(r, 'R', ftwist=-90, off=(0, -.07, -.10))),
}

if __name__ == '__main__':
    DX = Matrix.Translation((0, 0, -DROP)) @ HX
    run(ID, build, H, FACE, MOODS, tuple(DX @ Vector((0, 0, 1.40))), MOUTH_F, DX, d=2.45)
