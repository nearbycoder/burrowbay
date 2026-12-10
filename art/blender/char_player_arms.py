"""First-person arms for the player: two forearms with rolled-up sky-blue sleeves, sturdy work gloves, a watch on the
left wrist. The right hand is closed round a vertical handle (the dig-gun grip); the left hand is relaxed, back up.
Root sits at the camera (eye point); arms are posed in camera space, forward = -Y in Blender (= +Z in Unity).
Pivots: Root -> ArmL/ArmR (elbow ends) -> HandL/HandR (wrists).
blender -b --factory-startup -P char_player_arms.py      (VIEW=prev: previews only)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *
import char_kit
char_kit.TRI_HAND = 1700          # seen right up close
ID = 'player_arms'; SKIN = 'Char_SkinMid'
ELB = {1: A3((.215, -.085, -.330)), -1: A3((-.215, -.095, -.320))}
WRI = {1: A3((.165, -.345, -.190)), -1: A3((-.150, -.365, -.170))}
BACK = {1: (.35, .05, 1.0), -1: (-1.0, .0, .30)}         # left: back of hand up (watch faces camera); right: thumb up round the handle
HANDLE_R = .019

def frame_of(s):
    d = (WRI[s]-ELB[s])/np.linalg.norm(WRI[s]-ELB[s]); return d, hand_frame(WRI[s]+d*.004, d, BACK[s], s)
def grip_point():
    d, M = frame_of(-1); return M @ Vector((0, -.030, .074))

def arm(s):
    E, W = ELB[s], WRI[s]; d = (W-E)/np.linalg.norm(W-E); _, M = frame_of(s)
    up = Vector(BACK[s]).normalized()
    A = [capsule('fore', tuple(E-d*.02), tuple(W+d*.01), .047, .037, SKIN, n=24, bulge=.10)]
    # rolled sleeve: a short stub running back past the elbow end plus two fat rolls
    A.append(capsule('sleeve', tuple(E-d*.16), tuple(E+d*.03), .060, .058, 'Char_SkyShirt', n=24))
    for t, r, w in ((.0, .066, .050), (.045, .062, .042)):
        c = E+d*t; A.append(put(rev('roll', [(r-.012, -w/2), (r-.002, -w/2+.006), (r+.006, -w/4), (r+.008, 0), (r+.005, w/3), (r-.004, w/2-.004), (r-.014, w/2)], 'Char_SkyShirt', 32, angle=70), frame(Vector(c), Vector(d))))
    A.append(put(rev('fold', [(.067, -.001), (.071, .0), (.067, .001)], 'Char_SkyShirtDark', 32, angle=70), frame(Vector(E+d*.024), Vector(d))))
    H = [hand('glove', M, 'Char_WorkGlove', cuff=dict(m='Char_WorkGloveDark', k=1.04, len=1.0), s=1.05,
              **(dict(curl=(1.12, 1.18, 1.24), thumb=1.0, spread=0) if s < 0 else dict(curl=(.34, .44, .52), thumb=.25, spread=.35)))[0]]
    if s > 0:     # the watch, on the back of the left wrist just above the glove gauntlet
        c = W-d*.080; f = frame(Vector(c), Vector(d)); A.append(put(rev('strap', [(.040, -.009), (.044, -.008), (.045, .0), (.044, .008), (.040, .009)], 'Char_LeatherDark', 32, angle=70), f))
        v = (-Vector(c)).normalized()+Vector(BACK[s]).normalized()*.6; n = Vector(v - Vector(d)*v.dot(Vector(d))).normalized(); o = Vector(c)+n*.042
        Wm = Matrix.Translation(o) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        A += [put(lathe('case', [(0, 0), (.019, 0), (.021, .004), (.020, .009), (.017, .010), (0, .010)], 'Brass', n=28, angle=40), Wm),
              put(lathe('dial', [(.016, .0102), (0, .0104)], 'Paper', n=24), Wm), put(lathe('glass', [(.0168, .0100), (.010, .0128), (0, .0132)], 'Char_Lens', n=24, angle=80), Wm),
              put(box('hand1', (.0016, .011, .0010), 'Char_Lash', bv=0), Wm @ Matrix.Translation((0, .0045, .0110))),
              put(box('hand2', (.008, .0016, .0010), 'Char_Lash', bv=0), Wm @ Matrix.Translation((.0035, 0, .0112))),
              put(lathe('crown', [(0, 0), (.0035, 0), (.0035, .005), (0, .005)], 'Brass', n=10), Wm @ Matrix.Translation((0, .0205, .004)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))]
    return A, H

def build():
    r = Rig(ID); r.piv('Root', None, (0, 0, 0))
    for s, k in ((1, 'L'), (-1, 'R')):
        r.piv('Arm'+k, 'Root', ELB[s]); r.piv('Hand'+k, 'Arm'+k, WRI[s]); A, H = arm(s); r.add('Arm'+k, A); r.add('Hand'+k, H)
    return r.build()

def previews(r):
    g = grip_point(); h = put(lathe('handle', [(0, -.065), (HANDLE_R, -.065), (HANDLE_R, .065), (0, .065)], 'SteelDark', n=20), Matrix.Translation(g))
    tweak_materials(); out = []
    for i, (cam, look, lens) in enumerate((((0, 0, 0), (0, -1, -.08), 30), ((.85, -1.05, .25), (0, -.24, -.24), 38), ((-.9, -.75, -.05), (0, -.24, -.24), 38))):
        p = os.path.join(PREV, f'_{ID}_{i}.png'); studio(p, cam, look, lens, size=(720, 720), spp=64, transparent=False); out.append(p)
    bpy.data.objects.remove(h); combine(out, os.path.join(PREV, ID+'.png'), cols=3)
    for p in out: os.remove(p)

if __name__ == '__main__':
    V = os.environ.get('VIEW', ''); reset(); r = build()
    g = grip_point(); W = WRI[-1]
    print('GRIP world', tuple(round(v, 4) for v in g), 'rel HandR (Blender Z-up)', tuple(round(v, 4) for v in (g-Vector(W))))
    if not V: r.export()
    previews(r)
    if not V: roundtrip(ID)
