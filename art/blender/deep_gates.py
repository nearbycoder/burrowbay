"""The four stratum gates (180 / 370 / 600 / 850 m): a 32 x 32 x 1.5 m slab (origin at its base centre, top at z = 1.5) with a
12 m iris seal in the middle. Exported children:
  Slab          the bevelled slab with a 6 m-radius hole, mouldings and per-gate decoration
  Leaf_0..5     six wedge leaves of the iris. Each leaf's origin sits on the disc rim at angle 60*i deg (z = 0.95); rotating a leaf
                about its local up axis by -75 deg in Blender (clockwise seen from above; +75 about Y in Unity) swings it out
                into the slab and opens the hole. Leaf tops spiral up 0.36 m from their trailing to their leading edge (like a
                camera aperture) so neighbours pass over each other instead of through each other while they turn.
  Socket_0..2   empties on the disc top (r = 3.4 m at 90 / 210 / 330 deg) where the three sigil shards slot in; each sits on a
                socket cup modelled into Leaf_1 / Leaf_3 / Leaf_5.
  Runes         emissive rune ring around the hole (r 6.6..7.5 m) on its own object/material so it can be lit up."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from deep_kit import *

RH = 6.0; TOP = 1.5; LZ = .95; RISE = .36; LT = .30; HALF = 16.0
SOCK = [(90, 1), (210, 3), (330, 5)]

def slab(m, edge_m, m2=None):
    """Square slab with a round hole, built as a polar-to-square grid so vertex AO has verts everywhere.
    With m2 the top is paved in rings of two tones, so you can judge how far away the floor is as you drop towards it."""
    NA, NJ = 96, 12; V = []; F = []
    def sq(a): s = HALF/max(abs(math.cos(a)), abs(math.sin(a))); return Vector((s*math.cos(a), s*math.sin(a), 0))
    A = [2*math.pi*i/NA for i in range(NA)]
    rings = []
    for j in range(NJ + 1):
        t = (j/NJ)**1.6
        ring = []
        for a in A:
            c = Vector((RH*math.cos(a), RH*math.sin(a), 0)); p = c.lerp(sq(a), t)
            ring.append(len(V)); V.append((p.x, p.y, TOP))
        rings.append(ring)
    # chamfer loop and outer walls
    lo = []
    for a in A: p = sq(a); lo.append(len(V)); V.append((p.x, p.y, TOP - .3))
    bot = []
    for a in A: p = sq(a); bot.append(len(V)); V.append((p.x, p.y, 0))
    hb = []
    for a in A: hb.append(len(V)); V.append((RH*math.cos(a), RH*math.sin(a), 0))
    # shrink the last top ring onto the chamfer line
    for i, a in enumerate(A): p = sq(a)*((HALF - .3)/HALF); V[rings[-1][i]] = (p.x, p.y, TOP)
    for j in range(NJ):
        for i in range(NA): k = (i + 1) % NA; F.append((rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]))
    for i in range(NA):
        k = (i + 1) % NA
        F.append((rings[-1][i], rings[-1][k], lo[k], lo[i]))       # chamfer
        F.append((lo[i], lo[k], bot[k], bot[i]))                   # outer wall
        F.append((hb[i], hb[k], rings[0][k], rings[0][i]))         # hole wall (faces the axis)
    for i in range(NA): k = (i + 1) % NA; F.append((bot[i], bot[k], hb[k], hb[i]))   # underside annulus
    o = raw(V, F, m, 'Slab', 30)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    def tone(c, n):
        if c.z < TOP - .05: return 1 if math.hypot(c.x, c.y) > HALF*.9 else None
        if not m2 or n.z < .9: return None
        a = math.atan2(c.y, c.x); d = HALF/max(abs(math.cos(a)), abs(math.sin(a)))
        return 2 if int(NJ*max(0, (math.hypot(c.x, c.y) - RH)/(d - RH))**(1/1.6))//2 % 2 else None
    face_mats(o, [m, edge_m] + ([m2] if m2 else []), tone)
    return smooth(o, 30)

def ztop(th_deg_in_leaf): return LZ + RISE*th_deg_in_leaf/60
def leaf_pt(i, th, r, dz=0.0):
    a = math.radians(60*i + th); return Vector((r*math.cos(a), r*math.sin(a), ztop(th) + dz))

def leaf(i, m, glow_m):
    g = .3; na, nr = 14, 10; bm = bmesh.new(); T = []; B = []
    ths = [g + (60 - 2*g)*k/na for k in range(na + 1)]; rs = [.05 + (RH - .07)*(j/nr)**.8 for j in range(nr + 1)]
    for j, r in enumerate(rs):
        T.append([bm.verts.new(leaf_pt(i, th, r)) for th in ths]); B.append([bm.verts.new(leaf_pt(i, th, r, -LT)) for th in ths])
    for j in range(nr):
        for k in range(na):
            bm.faces.new((T[j][k], T[j][k + 1], T[j + 1][k + 1], T[j + 1][k])); bm.faces.new((B[j][k], B[j + 1][k], B[j + 1][k + 1], B[j][k + 1]))
    for k in range(na):
        bm.faces.new((T[nr][k], T[nr][k + 1], B[nr][k + 1], B[nr][k])); bm.faces.new((T[0][k + 1], T[0][k], B[0][k], B[0][k + 1]))
    for j in range(nr):
        bm.faces.new((T[j][0], T[j + 1][0], B[j + 1][0], B[j][0])); bm.faces.new((T[j + 1][na], T[j][na], B[j][na], B[j + 1][na]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('leaf'); bm.to_mesh(me); bm.free(); o = link(me, f'Leaf_{i}', m); smooth(o, 30)
    P = [o]
    # glowing seam along the leading (high) edge
    P.append(tube('seam', [leaf_pt(i, 60 - g - .4, r, .0) for r in (.4, 2, 4, RH - .12)], .045, glow_m, n=6))
    return P

def runes(m, rng):
    """Ring of small glyphs made from strokes (bars, chevrons, dots) between r 6.6 and 7.5."""
    P = []; n = 36
    strokes = [[((0, -.28), (0, .28))], [((-.18, -.25), (0, .25)), ((0, .25), (.18, -.25))], [((-.2, 0), (.2, 0)), ((0, -.28), (0, .28))],
               [((-.18, .25), (.18, .25)), ((0, .25), (0, -.28))], [((-.2, -.2), (.2, .2)), ((-.2, .2), (.2, -.2))], [((-.18, -.28), (-.18, .28)), ((.18, -.28), (.18, .28)), ((-.18, 0), (.18, 0))]]
    for k in range(n):
        a = 2*math.pi*(k + .5)/n; c = Vector((7.05*math.cos(a), 7.05*math.sin(a), TOP + .015)); tg = Vector((-math.sin(a), math.cos(a), 0)); rd = Vector((math.cos(a), math.sin(a), 0))
        glyph = strokes[rng.randrange(len(strokes))] if k % 6 else [((0, -.3), (0, .3)), ((-.22, 0), (.22, 0))]
        for (u0, v0), (u1, v1) in glyph:
            p0 = c + tg*u0 + rd*v0; p1 = c + tg*u1 + rd*v1; mid = (p0 + p1)/2; L = (p1 - p0).length
            b = box('st', (L + .08, .08, .05), m, bv=0); ang = math.degrees(math.atan2((p1 - p0).y, (p1 - p0).x)); xform(b, tuple(mid), (0, 0, ang)); P.append(b)
        if rng.random() < .4: P.append(cyl('dot', .06, .05, m, loc=tuple(c + rd*.42), n=8, bv=0))
    return join(P, 'Runes')

def common_slab_deco(P, acc, dark):
    P.append(torus('lip', RH + .12, .16, acc, loc=(0, 0, TOP + .02), n=96, k=8, scale=(1, 1, .7)))
    P.append(torus('groove', 7.05, .55, dark, loc=(0, 0, TOP - .02), n=96, k=8, scale=(1, 1, .08)))
    P.append(torus('outer', 8.1, .18, acc, loc=(0, 0, TOP + .02), n=96, k=8, scale=(1, 1, .7)))
    for k in range(4):
        a = math.pi/4 + k*math.pi/2; d0, d1 = 8.4, 20.2
        P.append(box('beam', (d1 - d0, .7, .22), acc, loc=((d0 + d1)/2*math.cos(a), (d0 + d1)/2*math.sin(a), TOP + .08), rot=(0, 0, math.degrees(a)), bv=.06))
    for sx in (-1, 1):   # border band
        P.append(box('band', (31.0, .5, .14), acc, loc=(0, sx*15.2, TOP + .05), bv=.04)); P.append(box('band', (.5, 31.0, .14), acc, loc=(sx*15.2, 0, TOP + .05), bv=.04))

def socket_cups(i, P, acc, dark):
    for ang, li in SOCK:
        if li != i: continue
        th = ang - 60*i; c = leaf_pt(i, th, 3.4)
        P.append(torus('cup', .46, .09, acc, loc=tuple(c + Vector((0, 0, .03))), n=32, k=8))
        P.append(cyl('well', .4, .04, dark, loc=tuple(c + Vector((0, 0, .01))), n=32, bv=0))

STYLES = {
    'gate_1_fossil':  dict(slab='Deep_Limestone', edge='Deep_LimestoneDark', acc='Deep_Bone', dark='Deep_AmmoniteDark', leaf='Deep_Ammonite', glow='Deep_Glow_Amber'),
    'gate_2_ember':   dict(slab='Deep_EmberStone', slab2='Deep_EmberStoneDark', edge='Deep_BasaltTop', acc='Iron_Cast', dark='Deep_LavaCrust', leaf='Iron_Cast', glow='Deep_Glow_Ember'),
    'gate_3_crystal': dict(slab='Deep_VioletStone', slab2='Deep_VioletStoneDark', edge='Deep_CrystalRockLight', acc='Deep_Agate_B', dark='Deep_Agate_C', leaf='Deep_Agate_C', glow='Deep_Glow_Violet'),
    'gate_4_machine': dict(slab='Deep_MintStone', slab2='Deep_MintStoneDark', edge='Deep_BronzeDark', acc='Deep_Bronze', dark='Deep_BronzeDark', leaf='Deep_Bronze', glow='Deep_Glow_Mint'),
}

def motif(name, i, P, st, rng):
    if name == 'gate_1_fossil':      # scallop: radial ribs fanning across every leaf
        for th in (10, 25, 40, 52):
            P.append(tube('rib', [leaf_pt(i, th, r, .04) for r in (.6, 2.5, 4.5, RH - .3)], .09, st['acc'], n=8, radii=[.04, .09, .12, .13]))
        P.append(tube('growth', [leaf_pt(i, th, 4.9, .03) for th in range(2, 59, 6)], .05, st['dark'], n=6))
    elif name == 'gate_2_ember':     # hex basalt plates riveted onto iron, a hot crack down the middle
        for (th, r) in ((15, 2.0), (42, 2.4), (12, 4.0), (30, 3.6), (48, 4.4), (22, 5.2), (40, 5.3)):
            c = leaf_pt(i, th, r, 0); P.append(hexprism('hex', .55*(r/5 + .4), .12, 'Deep_Basalt', top='Deep_BasaltTop', loc=tuple(c), rot=(0, 0, rng.uniform(0, 60)), bv=.03))
        P.append(tube('crack', [leaf_pt(i, 30 + 6*math.sin(r*2), r, .02) for r in (.8, 1.8, 2.8, 3.8, 4.8, 5.7)], .05, 'Deep_Glow_Ember', n=5))
    elif name == 'gate_3_crystal':   # faceted ridges and little crystals growing from the leaf
        for th in (20, 40):
            P.append(tube('ridge', [leaf_pt(i, th, r, .02) for r in (1.0, 3.0, RH - .4)], .1, st['acc'], n=4))
        for k in range(5):
            th = rng.uniform(8, 52); r = rng.uniform(2, 5.3); c = leaf_pt(i, th, r, -.02)
            a = rng.uniform(0, 6.3); P.append(crystal('cr', rng.uniform(.1, .16), rng.uniform(.35, .6), rng.choice(('Crystal_Violet', 'Crystal_Blue')), tip=.35, loc=tuple(c), dirv=(math.cos(a), math.sin(a), .3)))
    elif name == 'gate_4_machine':   # riveted plate seams
        for r in (2.2, 4.2):
            P.append(tube('seam', [leaf_pt(i, th, r, .02) for th in range(2, 59, 4)], .05, st['dark'], n=6))
            for th in range(6, 58, 8): P.append(sphere('rv', .07, st['dark'], tuple(leaf_pt(i, th, r + .18, .02)), (1, 1, .6), u=6, v=4))
        for r in (1.0, 2.0, 3.0, 4.0, 5.0, 5.6): P.append(sphere('rv', .07, st['dark'], tuple(leaf_pt(i, 4, r, .02)), (1, 1, .6), u=6, v=4))

def slab_deco(name, P, st, rng):
    if name == 'gate_1_fossil':
        for sx in (-1, 1):
            for sy in (-1, 1):   # ammonite medallions in the corners
                pts = [(sx*11.5 + .25*math.exp(.18*t)*math.cos(t), sy*11.5 + .25*math.exp(.18*t)*math.sin(t), TOP + .05) for t in [k*.25 for k in range(64)]]
                P.append(tube('spiral', pts, .2, st['acc'], n=8, radii=[.08 + .3*k/63 for k in range(64)]))
        for k in range(16): a = 2*math.pi*k/16; P.append(tube('rib', [(8.5*math.cos(a), 8.5*math.sin(a), TOP), (9.6*math.cos(a), 9.6*math.sin(a), TOP + .05)], .12, st['acc'], n=6))
    elif name == 'gate_2_ember':
        for k in range(60):   # half-buried hex column tops in a ring
            a = rng.uniform(0, 6.3); d = rng.uniform(8.6, 13.5)
            P.append(hexprism('h', rng.uniform(.5, .9), rng.uniform(.1, .4), 'Deep_Basalt', top='Deep_BasaltTop', loc=(d*math.cos(a), d*math.sin(a), TOP - .05), rot=(0, 0, rng.uniform(0, 60)), bv=.04))
        for k in range(8):
            a = 2*math.pi*(k + .5)/8; pts = []; r = 8.3
            while r < 15: pts.append((r*math.cos(a), r*math.sin(a), TOP + .01)); a += rng.uniform(-.08, .08); r += .9
            P.append(tube('lava', pts, .12, 'Deep_Glow_Ember', n=5, radii=[.16*(1 - k2/len(pts)) + .04 for k2 in range(len(pts))]))
    elif name == 'gate_3_crystal':
        for sx in (-1, 1):
            for sy in (-1, 1):
                for k in range(7):
                    a = rng.uniform(0, 6.3)
                    P.append(crystal('cc', rng.uniform(.25, .5), rng.uniform(1.0, 2.6), rng.choice(('Crystal_Violet', 'Crystal_Blue', 'Deep_Glow_Crystal')), tip=.3,
                                     loc=(sx*11.5 + rng.uniform(-.8, .8), sy*11.5 + rng.uniform(-.8, .8), TOP - .1), dirv=(math.cos(a)*.4, math.sin(a)*.4, 1)))
        for k in range(24): a = 2*math.pi*k/24; P.append(crystal('rc', .18, .5, 'Crystal_Violet', tip=.35, loc=(8.6*math.cos(a), 8.6*math.sin(a), TOP), dirv=(math.cos(a)*.6, math.sin(a)*.6, 1)))
    elif name == 'gate_4_machine':
        for k in range(40):   # gear teeth around the hole lip
            a = 360*k/40; t = box('tooth', (.5, .6, .3), st['acc'], loc=(RH + .55, 0, TOP + .1), bv=.05); xform(t, rot=(0, 0, a)); P.append(t)
        for r in (9.2, 12.5):
            for k in range(int(r*4)): a = 2*math.pi*k/int(r*4); P.append(sphere('rv', .09, st['dark'], (r*math.cos(a), r*math.sin(a), TOP), (1, 1, .6), u=6, v=4))
        for sx in (-1, 1):
            for sy in (-1, 1):
                g = cyl('cog', 1.4, .25, st['acc'], loc=(sx*12, sy*12, TOP + .1), n=24, bv=.05); P.append(g)
                for k in range(12): a = 360*k/12; t = box('t', (.3, .35, .25), st['acc'], loc=(1.5, 0, 0), bv=.04); xform(t, rot=(0, 0, a)); xform(t, (sx*12, sy*12, TOP + .1)); P.append(t)
                P.append(cyl('axle', .35, .4, st['dark'], loc=(sx*12, sy*12, TOP + .15), n=16, bv=.04))

def build(name):
    reset(); st = STYLES[name]; rng = random.Random(len(name))
    P = [slab(st['slab'], st['edge'], st.get('slab2'))]; common_slab_deco(P, st['acc'], st['dark']); slab_deco(name, P, st, rng)
    sl = join(P, 'Slab')
    leaves = []
    for i in range(6):
        L = leaf(i, st['leaf'], st['glow']); motif(name, i, L, st, rng); socket_cups(i, L, st['acc'], st['dark'])
        lo = join(L, f'Leaf_{i}'); leaves.append(lo)
    ru = runes(st['glow'], rng)
    bake_ao([sl] + leaves, 1.0, 20, others=[])
    for i, lo in enumerate(leaves): origin_to(lo, (RH*math.cos(math.radians(60*i)), RH*math.sin(math.radians(60*i)), LZ))
    socks = []
    for k, (ang, li) in enumerate(SOCK):
        c = leaf_pt(li, ang - 60*li, 3.4, .06); socks.append(empty(f'Socket_{k}', tuple(c)))
    objs = [sl] + leaves + socks + [ru]
    export(name, objs, 'Deep'); print('TRIS', name, tri_count(objs))
    show(name, objs, cam_dir=(1.0, -1.6, 1.5), fill=.72)
    for lo in leaves: lo.rotation_euler = (0, 0, math.radians(-75))
    show(name, objs, cam_dir=(1.0, -1.6, 1.5), fill=.72, suffix='_open')
    for lo in leaves: lo.rotation_euler = (0, 0, math.radians(-35))
    show(name, objs, cam_dir=(.3, -1.0, 2.2), fill=.5, suffix='_half', look_z=1.2)

for nm in STYLES:
    if want(nm): build(nm)
