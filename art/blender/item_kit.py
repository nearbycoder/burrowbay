"""Shared helpers for the Burrowbay item scripts (item_*.py): mesh builders, fasteners, gems, coins, lettering,
finishing (AO, weighted normals, export), studio previews and transparent icon renders.
Env: ONLY=a,b (build just these), DRAFT=1 (skip export), NOICON=1, NOPREV=1."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import common
import numpy as np
from mathutils import Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Fonts', 'LilitaOne.ttf')
PREV = os.path.join(ROOT, 'art', 'previews', 'Items')
ICONS = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Icons')
ONLY = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None
DRAFT = bool(os.environ.get('DRAFT')); NOICON = bool(os.environ.get('NOICON')); NOPREV = bool(os.environ.get('NOPREV'))
def want(n): return ONLY is None or n in ONLY
TAU = 2*math.pi
def rad(a): return math.radians(a)
def polar(r, a, cx=0, cy=0): return (cx+r*math.cos(rad(a)), cy+r*math.sin(rad(a)))

# ---------- item palette (all prefixed Item_) ----------
PALETTE.update({
    'Item_Coral':      ('#EE4B3B', .0, .80, 0), 'Item_CoralDeep': ('#A8283A', .0, .70, 0), 'Item_Cream': ('#F7E7C6', .0, .74, 0),
    'Item_Brass':      ('#EDB04A', 1., .80, 0), 'Item_BrassDark': ('#94622A', 1., .62, 0), 'Item_Rubber': ('#24212B', .0, .30, 0),
    'Item_Steel':      ('#C3C8D2', 1., .78, 0), 'Item_SteelDark': ('#4D505E', 1., .62, 0), 'Item_Gunmetal': ('#383B48', 1., .66, 0),
    'Item_Teal':       ('#1FA0A6', .0, .78, 0), 'Item_TealDeep': ('#0F5662', .0, .70, 0), 'Item_Mint': ('#9FF0CF', .0, .70, 0),
    'Item_Ceramic':    ('#F4F1EA', .0, .86, 0), 'Item_CeramicYellow': ('#FFCB3D', .0, .86, 0), 'Item_Navy': ('#26385F', .0, .70, 0),
    'Item_Red':        ('#E23A35', .0, .76, 0), 'Item_RedDark': ('#9C1F28', .0, .62, 0), 'Item_Fuse': ('#3A3030', .0, .2, 0),
    'Item_Paper':      ('#F2E6C9', .0, .25, 0), 'Item_Canvas': ('#C7A26A', .0, .16, 0), 'Item_CanvasDark': ('#8C6A40', .0, .14, 0),
    'Item_Olive':      ('#6F7F3E', .0, .18, 0), 'Item_Leather': ('#9A5A30', .0, .44, 0), 'Item_LeatherDark': ('#5A3220', .0, .44, 0),
    'Item_Rope':       ('#D7B077', .0, .18, 0), 'Item_Wood': ('#BC7E44', .0, .38, 0), 'Item_WoodDark': ('#6A3F25', .0, .40, 0),
    'Item_Drift':      ('#C9B79C', .0, .26, 0), 'Item_DriftDark': ('#8D7B66', .0, .26, 0), 'Item_Iron': ('#3E3B47', .85, .48, 0),
    'Item_Gold':       ('#FFC531', 1., .90, 0), 'Item_GoldDeep': ('#D98E17', 1., .82, 0), 'Item_Bronze': ('#B5793A', 1., .64, 0),
    'Item_Verdigris':  ('#4FB79A', .3, .50, 0), 'Item_VerdigrisDark': ('#2B6E62', .3, .45, 0),
    'Item_BottleBlue': ('#43B6F2', .0, .95, 0), 'Item_Label': ('#FFF3D2', .0, .40, 0), 'Item_Fizz': ('#BFF3FF', .0, .9, 1.2),
    'Item_Shell':      ('#F7D3C2', .0, .72, 0), 'Item_ShellDeep': ('#E58F86', .0, .66, 0), 'Item_ShellIn': ('#FFB0A8', .0, .88, 0),
    'Item_Glass':      ('#D8F5FF', .0, .96, .4), 'Item_Lens': ('#FFF0B8', .0, .9, 4),
    'Glow_Item_Warm':  ('#FFD27A', .0, .5, 4), 'Glow_Item_Orange': ('#FF7A00', .0, .5, 2.4), 'Glow_Item_Teal': ('#22E8D6', .0, .5, 3),
    'Glow_Item_Red':   ('#FF3B3B', .0, .5, 3.5), 'Glow_Item_Pink': ('#FF6FB8', .0, .5, 3), 'Glow_Item_Blue': ('#5FC8FF', .0, .5, 3),
    'Glow_Item_Green': ('#5CFF9A', .0, .5, 3), 'Glow_Item_Violet': ('#B98CFF', .0, .5, 3), 'Glow_Item_Gold': ('#FFD45C', .0, .5, 3),
    # ores
    'Item_SeaGlass':   ('#7FE3C6', .0, .92, .25), 'Item_SeaGlassB': ('#6CC6F0', .0, .92, .25), 'Item_SandDollar': ('#F2DDB6', .0, .32, 0),
    'Item_SandDollarDk': ('#C9A57C', .0, .30, 0), 'Item_Coal': ('#2A2730', .0, .55, 0), 'Item_CoalShine': ('#4A4658', .2, .80, 0),
    'Item_OreRock':    ('#8B7F76', .0, .26, 0), 'Item_OreRockDk': ('#5A5058', .0, .28, 0), 'Item_OreRockWarm': ('#A57B5E', .0, .26, 0),
    'Item_Copper':     ('#E3773D', 1., .72, 0), 'Item_Patina': ('#45C9A0', .2, .40, 0), 'Item_Tin': ('#C9CDD6', 1., .62, 0), 'Item_TinDk': ('#8E93A0', 1., .55, 0),
    'Item_Amber':      ('#FF9410', .0, .94, .35), 'Item_AmberDeep': ('#D2520A', .0, .92, .3), 'Item_IronOre': ('#7A3B2C', .4, .40, 0), 'Item_IronMetal': ('#5C5F6E', 1., .60, 0),
    'Item_Silver':     ('#E4E9F2', 1., .88, 0), 'Item_Pearl': ('#FFF4F4', .25, .96, .25), 'Item_Coralite': ('#FF5F7A', .0, .70, .35), 'Item_CoraliteLt': ('#FFB3BF', .0, .70, 0),
    'Item_Obsidian':   ('#1C1726', .2, .97, 0), 'Item_ObsidianEdge': ('#5B3E86', .2, .97, .3),
    'Item_Ruby':       ('#FF2448', .1, .96, .6), 'Item_Emerald': ('#1FF28A', .1, .96, .9), 'Item_Glowcap': ('#7CFFD9', .0, .6, 3),
    'Item_Moonstone':  ('#DDE6FF', .2, .97, .9), 'Item_MoonGlow': ('#9FC2FF', .0, .5, 2.5), 'Item_Platinum': ('#EEF1F5', 1., .94, 0),
    'Item_Sapphire':   ('#2C7DFF', .1, .96, .6), 'Item_Amethyst': ('#A85CFF', .1, .96, .6), 'Item_Mythril': ('#5FF5E0', .8, .92, .45),
    'Item_Starmetal':  ('#2C2D44', .8, .55, 0), 'Item_StarSpeck': ('#FFF2B0', .0, .5, 9), 'Item_StarBlue': ('#8FD2FF', .0, .5, 6),
    'Item_Heartstone': ('#FF3E9E', .1, .95, 1.0), 'Item_HeartCore': ('#FFB0DA', .0, .5, 3),
    'Item_PrismR': ('#FF5C7A', .1, .95, 1.6), 'Item_PrismO': ('#FFB040', .1, .95, 1.6), 'Item_PrismY': ('#FFF25C', .1, .95, 1.6),
    'Item_PrismG': ('#5CFF8F', .1, .95, 1.6), 'Item_PrismB': ('#5CB8FF', .1, .95, 1.6), 'Item_PrismV': ('#B77CFF', .1, .95, 1.6),
    'Item_Basalt':     ('#2D2A33', .0, .42, 0), 'Item_Bone': ('#F1E4C6', .0, .40, 0), 'Item_BoneDk': ('#C7AE85', .0, .36, 0),
    'Item_Crystal':    ('#9CE3FF', .1, .96, .5), 'Item_Slate': ('#4A5160', .0, .40, 0),
})

# ---------- mesh basics ----------
def mesh(name, verts, faces, m, ang=40, recalc=True):
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return smooth(link(me, name, m), ang)
def lathe(name, profile, m, loc=(0, 0, 0), rot=(0, 0, 0), n=48, scale=(1, 1, 1), angle=40, seg_max=.028):
    """Revolve (radius, z) about Z. List points bottom -> top. Long segments get extra rings so baked AO stays clean."""
    if seg_max:
        Q = [profile[0]]
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            k = max(1, int(math.hypot(r1-r0, z1-z0)/seg_max+.999)) if r0 > 1e-5 and r1 > 1e-5 else 1
            Q += [(r0+(r1-r0)*i/k, z0+(z1-z0)*i/k) for i in range(1, k+1)]
        profile = Q
    V_, F_, R_ = [], [], []
    for r, z in profile:
        R_.append([len(V_)] if r < 1e-5 else list(range(len(V_), len(V_)+n))); V_ += [(0, 0, z)] if r < 1e-5 else [(r*math.cos(TAU*i/n), r*math.sin(TAU*i/n), z) for i in range(n)]
    for a, b in zip(R_, R_[1:]):
        for i in range(n):
            j = (i+1) % n
            if len(a) == 1 and len(b) == 1: continue
            F_.append((a[0], b[j], b[i]) if len(a) == 1 else (a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i]))
    solid = len(R_[0]) == 1 and len(R_[-1]) == 1; return xform(mesh(name, V_, F_, m, angle, solid), loc, rot, scale)
def grid(name, fn, nu, nv, m, thick=0, offset=0, ang=50, closed_u=False, flip=False):
    V_, F_ = [], []; w = nu if closed_u else nu+1
    for j in range(nv+1):
        for i in range(w): V_.append(fn(i/nu, j/nv))
    for j in range(nv):
        for i in range(nu): a, b = j*w+i, j*w+(i+1) % w; F_.append((a, b, b+w, a+w)[::-1 if flip else 1])
    o = mesh(name, V_, F_, m, ang, False)
    if thick:
        s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick; s.offset = offset; apply_mods(o); smooth(o, ang)
    return o
def deform(o, fn):
    for v in o.data.vertices: v.co = fn(v.co.copy())
    o.data.update(); return o
def flat(o):
    for p in o.data.polygons: p.use_smooth = False
    return o
def flatten(p):
    for q in p:
        if isinstance(q, (list, tuple)): yield from flatten(q)
        elif q is not None: yield q
def place(objs, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    for o in [objs] if hasattr(objs, 'data') else list(flatten(objs)): xform(o, loc, rot, scale)
    return objs
def aim(o, loc, d, roll=0):
    """Point local +Z along d and move to loc."""
    q = Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4(); o.data.transform(Matrix.Translation(Vector(loc)) @ q @ Matrix.Rotation(rad(roll), 4, 'Z')); o.data.update(); return o
def aims(objs, loc, d, roll=0):
    for o in objs: aim(o, loc, d, roll)
    return objs
def disc(r, m, loc=(0, 0, 0), d=(0, 0, 1), n=24):
    V_ = [(0, 0, 0)]+[(r*k*math.cos(TAU*i/n), r*k*math.sin(TAU*i/n), 0) for k in (.6, 1) for i in range(n)]; F_ = [(0, 1+i, 1+(i+1) % n) for i in range(n)]+[(1+i, 1+n+i, 1+n+(i+1) % n, 1+(i+1) % n) for i in range(n)]
    return aim(mesh('disc', V_, F_, m, 40, False), loc, d)
def stripes(o, n, pick, m):
    o.data.materials.append(mat(m))
    for i, p in enumerate(o.data.polygons): p.material_index = 1 if pick(i % n) else 0
    return o
def ring(fn, n, axis='Z', start=0, centre=(0, 0, 0)):
    P = []; c = Vector(centre)
    for i in range(n):
        q = fn(i); q = q if isinstance(q, (list, tuple)) else [q]; M = Matrix.Translation(c) @ Matrix.Rotation(rad(start)+TAU*i/n, 4, axis) @ Matrix.Translation(-c)
        for o in q: o.data.transform(M); P.append(o)
    return P
def tris(objs): return sum(len(p.vertices)-2 for o in objs if o.type == 'MESH' for p in o.data.polygons)

# ---------- sweeps ----------
def sweep(name, path, prof, m, closed=False, up=(0, 0, 1), scale=None, ang=40, caps=True):
    P = [Vector(p) for p in path]; N = len(P); U = Vector(up); V_ = []; F_ = []; k = len(prof)
    for i, p in enumerate(P):
        a = P[(i-1) % N] if closed or i else None; b = P[(i+1) % N] if closed or i < N-1 else None
        d0 = (p-a).normalized() if a is not None else None; d1 = (b-p).normalized() if b is not None else None
        t = (d0 or d1) if d0 is None or d1 is None else ((d0+d1).normalized() if (d0+d1).length > 1e-6 else d1)
        mit = 1.0 if d0 is None or d1 is None else 1/max(.35, t.dot(d1)); s = t.cross(U)
        s = s.normalized() if s.length > 1e-5 else Vector((1, 0, 0)); u = s.cross(t).normalized(); sc = scale(i/(N-1 if not closed else N)) if scale else 1
        bend = (d1-d0) if d0 is not None and d1 is not None else Vector(); bs = abs(bend.normalized().dot(s)) if bend.length > 1e-6 else 0
        ms, mu = 1+(mit-1)*bs, 1+(mit-1)*(1-bs)
        V_ += [p+s*(x*sc*ms)+u*(y*sc*mu) for x, y in prof]
    for i in range(N if closed else N-1):
        for j in range(k): a, b = i*k+j, i*k+(j+1) % k; c = (i+1) % N*k; F_.append((a, b, c+(j+1) % k, c+j))
    if caps and not closed: F_ += [tuple(range(k))[::-1], tuple((N-1)*k+j for j in range(k))]
    return mesh(name, V_, F_, m, ang)
def strap(name, path, w, t, m, closed=False, up=(0, 0, 1), **kw):
    e = t*.45; h = w/2; return sweep(name, path, [(-h, t/2-e), (-h+e, t/2), (h-e, t/2), (h, t/2-e), (h, -t/2+e), (h-e, -t/2), (-h+e, -t/2), (-h, -t/2+e)], m, closed, up, **kw)
def curve(pts, k=6, closed=False):
    P = [Vector(p) for p in pts]; N = len(P); Q = []
    for i in range(N if closed else N-1):
        p0 = P[(i-1) % N] if closed or i else P[0]; p1 = P[i]; p2 = P[(i+1) % N]; p3 = P[(i+2) % N] if closed or i+2 < N else P[-1]
        for s in range(k): t = s/k; Q.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    if not closed: Q.append(P[-1])
    return Q
def along(path, n, closed=False, ends=False):
    P = [Vector(p) for p in path]+([Vector(path[0])] if closed else []); L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1]+(b-a).length)
    R_ = []
    for i in range(n):
        d = L[-1]*(i/(n if closed else n-1) if closed or ends else (i+.5)/n); k = min(len(P)-2, max(0, next((j for j in range(len(P)-1) if L[j+1] >= d-1e-9), len(P)-2)))
        R_.append((P[k].lerp(P[k+1], (d-L[k])/max(1e-9, L[k+1]-L[k])), (P[k+1]-P[k]).normalized()))
    return R_
def hose(name, pts, r, m, ribs=30, depth=.14, n=12, k=8):
    Q = along(curve(pts, k), ribs*3+1, ends=True); rr = [r*(1-depth if i % 3 == 0 else 1) for i in range(len(Q))]
    return tube(name, [q[0] for q in Q], r, m, n, radii=rr)
def rope(name, pts, r, m, n=8, twist=5.0, k=6, closed=False):
    """Twisted rope: three strands wound round a path."""
    Q = curve(pts, k, closed); L = 0; P = []
    for a, b in zip(Q, Q[1:]): L += (b-a).length
    S = []
    for s in range(3):
        pts2 = []; acc = 0
        for i, p in enumerate(Q):
            if i: acc += (Q[i]-Q[i-1]).length
            t = (Q[min(i+1, len(Q)-1)]-Q[max(i-1, 0)]).normalized(); ref = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0)); x = t.cross(ref).normalized(); y = t.cross(x)
            a = acc/r/twist*1.0+s*TAU/3; pts2.append(p+(x*math.cos(a)+y*math.sin(a))*r*.45)
        S.append(tube(name, pts2, r*.62, m, n, closed=closed))
    return join(S, name)

# ---------- fasteners & details ----------
def rivet(r, loc, d=(0, -1, 0), m='Item_Brass', n=8, h=.55): return aim(lathe('rv', [(r, -r*.3), (r, r*.12), (r*.72, r*h*.8), (0, r*h)], m, n=n, angle=60), loc, d)
def screw(r, loc, d=(0, -1, 0), m='Item_Steel', slot='Item_Gunmetal', roll=25, n=12):
    P = [lathe('sc', [(r, -r*.4), (r, r*.16), (r*.84, r*.36), (0, r*.40)], m, n=n, angle=35), box('sl', (r*1.45, r*.26, r*.10), slot, (0, 0, r*.375), (0, 0, 0), 0)]
    return aims(P, loc, d, roll)
def text(s, h, depth, m, loc=(0, 0, 0), rot=(0, 0, 0), sp=1.04, res=2, align='CENTER'):
    """Front-facing (-Y) letters, centred, cap height roughly h."""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.size = h/.70; cu.extrude = depth/2; cu.align_x = align; cu.align_y = 'CENTER'; cu.resolution_u = res; cu.space_character = sp
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); active(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free()
    me.transform(Matrix.Rotation(rad(90), 4, 'X')); me.materials.clear(); me.materials.append(mat(m)); xform(o, loc, rot); return smooth(o, 30)
def around(o, r, a0=0, z0=0):
    """Wrap a front-facing (-Y) part round the Z axis at radius r. a0 = degrees from the front."""
    def g(v): R = r; a = rad(a0)+v.x/R; R -= v.y; return Vector((R*math.sin(a), -R*math.cos(a), v.z+z0))
    return deform(o, g)
def star(r, r2=None, n=5, a0=90): r2 = r2 or r*.45; return [polar(r if i % 2 == 0 else r2, a0+180*i/n) for i in range(n*2)]
def coin(r, t, m='Item_Gold', mark=None, loc=(0, 0, 0), rot=(0, 0, 0), n=20):
    h = t/2; P = [lathe('cn', [(0, -h*.45), (r*.80, -h*.45), (r*.86, -h), (r*.96, -h), (r, -h*.55), (r, h*.55), (r*.96, h), (r*.86, h), (r*.80, h*.45), (0, h*.45)], m, n=n, angle=50)]
    if mark:
        g = text(mark, r*.95, h*1.0, m, res=1); xform(g, (0, 0, h*.45), (-90, 0, 0)); P.append(g)
    return place(P, loc, rot)
def gem(r, m, n=8, h=1.15, loc=(0, 0, 0), rot=(0, 0, 0), table=.56):
    """Round brilliant, flat shaded, culet down."""
    V_, F_ = [], []; d_ = lambda rr, z, off, k: [(rr*r*math.cos(TAU*(i+off)/k), rr*r*math.sin(TAU*(i+off)/k), z*r) for i in range(k)]
    T = d_(table, .34, 0, n); S = d_(.80, .22, .5, n); G = d_(1, .03, 0, n*2); G2 = d_(1, -.03, 0, n*2); L = d_(.52, -.46*h, 0, n); V_ = T+S+G+G2+L+[(0, 0, -.90*h*r)]
    t, s, g, g2, l, c = 0, n, 2*n, 4*n, 6*n, 7*n; F_.append(tuple(range(n)))
    for i in range(n):
        j = (i+1) % n; a, b, d = g+2*i, g+2*i+1, g+(2*i+2) % (2*n)
        F_ += [(t+i, s+i, t+j), (t+i, a, s+i), (s+i, a, b), (s+i, b, d), (t+j, s+i, d)]
        a2, b2, d2 = a+2*n, b+2*n, d+2*n; F_ += [(a, a2, b2, b), (b, b2, d2, d), (a2, l+i, b2), (b2, l+i, l+j), (b2, l+j, d2), (l+i, c, l+j)]
    return xform(flat(mesh('gem', V_, F_, m, 0)), loc, rot)
def crystal(r, h, m, loc=(0, 0, 0), d=(0, 0, 1), n=6, tip=.35, roll=0, taper=.92):
    """Hexagonal crystal point, flat shaded, base at loc growing along d."""
    V_ = [(r*math.cos(TAU*i/n), r*math.sin(TAU*i/n), -r*.3) for i in range(n)]+[(r*taper*math.cos(TAU*i/n), r*taper*math.sin(TAU*i/n), h*(1-tip)) for i in range(n)]+[(0, 0, h)]
    F_ = [tuple(range(n))[::-1]]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[(n+i, n+(i+1) % n, 2*n) for i in range(n)]
    return aim(flat(mesh('cr', V_, F_, m, 0)), loc, d, roll)
def dial(r, loc, d=(0, -1, 0), roll=0, bez='Item_Brass', face='Item_Cream', needle=40, ticks=9, n=28, depth=None):
    h = depth or r*.5; P = [lathe('gz', [(r*.9, -h), (r*1.0, -h*.9), (r*1.02, -r*.06), (r*1.10, 0), (r*1.10, r*.10), (r*1.0, r*.19), (r*.90, r*.16), (r*.86, r*.04)], bez, n=n, angle=45), disc(r*.89, face, (0, 0, r*.055), n=n)]
    Q = [prism('ga', [polar(r*.60, -35+60*i/5) for i in range(6)]+[polar(r*.76, 25-60*i/5) for i in range(6)], r*.03, 'Item_Coral', bv=0)]
    for i in range(ticks): a = -35+250*i/(ticks-1); o = prism('gt', rrect(r*.05, r*(.20 if i % 2 == 0 else .12), r*.01, 1), r*.04, 'Item_Gunmetal', bv=0); xform(o, (0, 0, r*.68)); xform(o, rot=(0, 90-a, 0)); Q.append(o)
    nd = prism('gn', [(-r*.055, -r*.20), (r*.055, -r*.20), (r*.02, r*.66), (-r*.02, r*.66)], r*.05, 'Item_CoralDeep', bv=0); xform(nd, (0, -r*.05, 0), (0, needle, 0)); Q.append(nd)
    for o in Q: xform(o, rot=(-90, 0, 0)); xform(o, (0, 0, r*.07))
    P += Q+[cyl('gh', r*.12, r*.10, bez, (0, 0, r*.13), n=12, bv=r*.02, seg=1)]
    return aims(P, loc, d, roll)
def bulbous(name, prof, m, n=32, **kw): return lathe(name, prof, m, n=n, **kw)

def rock(name, r, m, seed=1, sub=2, jitter=.28, scale=(1, 1, 1), loc=(0, 0, 0), flatshade=True, ico=1):
    """Faceted low-poly rock: ico sphere with jittered verts."""
    R_ = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=ico, radius=r)
    for v in bm.verts:
        k = 1+R_.uniform(-jitter, jitter); v.co = Vector((v.co.x*k*scale[0], v.co.y*k*scale[1], v.co.z*k*scale[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m); xform(o, loc)
    if flatshade: flat(o)
    else: smooth(o, 180)
    return o
def nugget(name, r, m, seed=1, lumps=6, spread=.55, scale=(1, 1, 1), res=None, target=500, sm=8):
    """Knobbly metal nugget via blob, decimated to ~target tris."""
    R_ = random.Random(seed); E = [('ell', (0, 0, 0), (r*scale[0], r*scale[1], r*scale[2]))]
    for i in range(lumps):
        d = Vector((R_.uniform(-1, 1), R_.uniform(-1, 1), R_.uniform(-.7, .7))).normalized(); k = R_.uniform(.45, .7)
        E.append(('ell', tuple(d*r*spread*Vector(scale)), (r*k*scale[0], r*k*scale[1], r*k*scale[2])))
    o = blob(name, E, m, res or r/9, sm=sm); return decim(o, target)
def decim(o, target):
    t = tris([o])
    if t > target:
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = target/t; apply_mods(o)
    return smooth(o, 180)

# ---------- finishing ----------
def weighted(o):
    w = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 50; w.thresh = .01; return apply_mods(o)
def pack(groups, pivots=None, wn=True):
    """{name: [parts]} -> joined meshes, optionally re-pivoted (object location = pivot)."""
    objs = []
    for n, p in groups.items():
        o = join([q for q in flatten(p)], n)
        if pivots and n in pivots: v = Vector(pivots[n]); o.data.transform(Matrix.Translation(-v)); o.location = v
        if wn: weighted(o)
        objs.append(o)
    bpy.context.view_layer.update(); return objs
def empty(name, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'; e.empty_display_size = .05; bpy.context.scene.collection.objects.link(e); e.location = loc; e.rotation_euler = [rad(a) for a in rot]; return e
def recentre(objs, mode='centroid'):
    """Move all geometry so that the bbox centre (centroid) or base centre (base) sits at the origin."""
    lo, hi = bbox(objs); c = (lo+hi)/2
    if mode == 'base': c.z = lo.z
    for o in objs:
        if o.type == 'MESH': o.data.transform(Matrix.Translation(-c))
def bbox(objs):
    P = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P))); hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P))); return lo, hi

REPORT = []
def fin(name, objs, icon=None, ao=.12, rays=40, sub='Items', view=None, ground=None, extra=()):
    """Bake AO, export FBX, studio preview and transparent icon."""
    meshes = [o for o in objs if o.type == 'MESH']
    bake_ao(meshes, ao, rays, ground=ground)
    lo, hi = bbox(meshes); size = hi-lo; t = tris(meshes)
    REPORT.append((name, size, t, [o.name for o in objs]))
    if not DRAFT: export(name, objs, sub)
    print(f'MODEL {name} size=({size.x:.3f},{size.y:.3f},{size.z:.3f}) tris={t} children={[o.name for o in objs]}')
    if not NOPREV:
        preview_item(os.path.join(PREV, name+'.png'), meshes, view)
        for i, v in enumerate(extra): preview_item(os.path.join(PREV, f'{name}_v{i+1}.png'), meshes, v)
    if icon and not NOICON: render_icon(os.path.join(ICONS, icon+'.png'), meshes, view)
    for o in objs:
        if o.type == 'MESH': o.hide_render = False

def studio():
    sc = bpy.context.scene; w = bpy.data.worlds.get('studio')
    if w: sc.world = w; return
    w = bpy.data.worlds.new('studio'); sc.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    r = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; L.new(sep.outputs['Z'], mr.inputs['Value']); L.new(mr.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = .30; e[0].color = (.20, .19, .22, 1); e[1].position = 1; e[1].color = (.8, .8, .85, 1)
    for p, c in ((.47, (.30, .27, .28, 1)), (.53, (.50, .42, .40, 1)), (.66, (.34, .30, .36, 1)), (.74, (1.6, 1.4, 1.15, 1)), (.86, (1.6, 1.45, 1.2, 1)), (.90, (.40, .40, .48, 1))): q = e.new(p); q.color = c
    L.new(r.outputs[0], bg.inputs[0]); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = srgb('#3E5468'); b2.inputs[1].default_value = .6; bg.inputs[1].default_value = .9; L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(b2.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], nt.nodes['World Output'].inputs[0])

VIEW = Vector((.62, -.86, .52)).normalized()
def frame_cam(meshes, view=None, lens=70, fill=.80, aspect=1.0):
    """Camera looking at the meshes from direction view so the projected silhouette fills `fill` of the frame."""
    sc = bpy.context.scene; d = Vector(view or VIEW).normalized(); lo, hi = bbox(meshes); c = (lo+hi)/2; R = max((hi-lo).length/2, 1e-3)
    cam = bpy.data.cameras.new('c'); cam.lens = lens; cam.clip_start = .002; cam.sensor_fit = 'AUTO'; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    P = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    if len(P) > 6000: P = P[::len(P)//6000+1]
    dist = R*4
    from bpy_extras.object_utils import world_to_camera_view
    for it in range(4):
        co.location = c+d*dist; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.shift_x = cam.shift_y = 0; bpy.context.view_layer.update()
        Mi = co.matrix_world.inverted(); xs, ys = [], []
        for p in P:
            q = Mi @ p; z = -q.z
            if z <= 1e-4: continue
            f = lens/36.0; xs.append(q.x/z*f); ys.append(q.y/z*f)   # in sensor-width units (1 = full frame width for square)
        w = max(max(xs)-min(xs), (max(ys)-min(ys))*aspect)
        if aspect < 1: w = max(max(xs)-min(xs), (max(ys)-min(ys)))
        dist *= w/fill
    co.location = c+d*dist; bpy.context.view_layer.update(); Mi = co.matrix_world.inverted(); xs, ys = [], []
    for p in P:
        q = Mi @ p; z = -q.z; f = lens/36.0; xs.append(q.x/z*f); ys.append(q.y/z*f)
    cam.shift_x = (max(xs)+min(xs))/2; cam.shift_y = (max(ys)+min(ys))/2
    if aspect != 1.0 and sc.render.resolution_x < sc.render.resolution_y: cam.shift_y *= 1
    return co
def lights(co, key=1.0, look=None):
    sc = bpy.context.scene; T = []; f = (co.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized(); d = (co.location-(look or Vector())).length
    yaw = math.atan2(f.x, f.y)
    for p, en, s, c in (((-.8, -.5, 1.0), 22, .7, (1, .95, .86)), ((1.0, -.3, .35), 7, .8, (.78, .88, 1)), ((.5, 1.0, .9), 26, .35, (1, .86, .78)), ((-.6, .9, .2), 10, .4, (.75, .9, 1))):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = en*d*d*key; l.size = s*d; l.color = c; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o)
        o.location = (look or Vector())+Matrix.Rotation(-yaw, 3, 'Z') @ Vector(p)*d; o.rotation_euler = ((look or Vector())-o.location).to_track_quat('-Z', 'Y').to_euler(); T.append(o)
    return T
def _render(path, size, transparent):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; studio()
    for m in bpy.data.materials: m.use_backface_culling = False
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100; sc.render.film_transparent = transparent
    sc.view_settings.view_transform = os.environ.get('VT', 'Khronos PBR Neutral'); sc.view_settings.look = os.environ.get('LOOK', 'None')
    try: sc.eevee.taa_render_samples = 48
    except Exception: pass
    sc.render.filepath = path; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    os.makedirs(os.path.dirname(path), exist_ok=True); bpy.ops.render.render(write_still=True)
def preview_item(path, meshes, view=None, size=(900, 720)):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = size
    co = frame_cam(meshes, view, 60, .78, size[0]/size[1]); lo, hi = bbox(meshes); T = lights(co, 1.0, (lo+hi)/2)
    _render(path, size, False)
    for o in T+[co]: bpy.data.objects.remove(o)
def render_icon(path, meshes, view=None):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 512, 512
    co = frame_cam(meshes, view, 70, .80); lo, hi = bbox(meshes); T = lights(co, 1.0, (lo+hi)/2)
    _render(path, (512, 512), True)
    for o in T+[co]: bpy.data.objects.remove(o)
