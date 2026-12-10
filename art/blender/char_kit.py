"""Burrowbay character kit: smooth signed-distance sculpting (adapted from the raccoon toolkit of the team's earlier game),
a rigid-part pivot rig for procedural animation, stylised faces (eyes, lidded sockets, brows, parametric mouths), chunky
four-digit hands, studio renders, dialogue portraits and an FBX round-trip check. Used by every char_*.py script."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import common, json
from mathutils import Quaternion
import numpy as np
from collections import defaultdict
QUALITY = 1.0
TRI_HAND = 850
PREV = os.path.join(ROOT, 'art', 'previews', 'Chars'); UI = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Portraits')
os.makedirs(PREV, exist_ok=True); os.makedirs(UI, exist_ok=True)

# ---------- sculpting toolkit: every field maps (N,3) points to signed distance ----------
def nrm(v): return np.sqrt((v*v).sum(-1))
def A3(v): return np.array(v, float)
def rotm(r): return np.array(Euler([math.radians(a) for a in r]).to_matrix())
def ell(c, r, rot=None):
    c, r = A3(c)+1e-6, A3(r); R = rotm(rot) if rot else None
    def f(P):
        q = P-c
        if R is not None: q = q @ R
        a = nrm(q/r); return a*(a-1)/np.maximum(nrm(q/(r*r)), 1e-9)
    return f
def cap(a, b, r0, r1, flat=None):
    """Round cone; flat=(direction, factor) squashes it into a leaf."""
    a, b = A3(a), A3(b); ab = b-a; L = max(ab @ ab, 1e-12); fd = None
    if flat: fd = A3(flat[0])/np.linalg.norm(flat[0]); fk = flat[1]
    def f(P):
        t = np.clip((P-a) @ ab/L, 0, 1); v = P-a-t[:, None]*ab
        if fd is not None: v = v+(v @ fd)[:, None]*fd*(fk-1); return (nrm(v)-(r0+(r1-r0)*t))/(fk*.5+.5)
        return nrm(v)-(r0+(r1-r0)*t)
    return f
def spline(pts, n=5):
    P = [A3(p) for p in pts]; Q = []
    for i in range(len(P)-1):
        p0, p1, p2, p3 = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, len(P)-1)]
        for s in range(n): t = s/n; Q.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    return Q+[P[-1]]
def chain(pts, radii, n=5, flat=None):
    """Tapering bent tube: fur tufts, fingers, grooves. flat=(direction, factor) squashes it. Far points get a cheap bound."""
    S = np.eye(3); fk = 1.0
    if flat: d = A3(flat[0])/np.linalg.norm(flat[0]); fk = flat[1]; S = S+(fk-1)*np.outer(d, d)
    Q = [S @ q for q in spline(pts, n)]; R = np.interp(np.linspace(0, len(radii)-1, len(Q)), range(len(radii)), radii); C = [cap(a, b, r, s) for a, b, r, s in zip(Q, Q[1:], R, R[1:])]; c = np.mean(Q, 0); br = max(np.linalg.norm(q-c) for q in Q)+max(radii)
    def f(P):
        P = P @ S; d = nrm(P-c)-br; near = d < .10*fk
        if near.any(): d[near] = np.minimum.reduce([g(P[near]) for g in C])
        return d/(.5+.5*fk)
    return f
def rbox(c, s, r=.01, rot=None):
    c, h = A3(c), A3(s)/2-r; R = rotm(rot) if rot else None
    def f(P):
        q = P-c
        if R is not None: q = q @ R
        q = np.abs(q)-h; return nrm(np.maximum(q, 0))+np.minimum(q.max(-1), 0)-r
    return f
def half(n, d): n = A3(n)/np.linalg.norm(n); return lambda P: P @ n-d
def smin(a, b, k): h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k*.25
def U(k, *fs):
    def f(P):
        d = fs[0](P)
        for g in fs[1:]: d = smin(d, g(P), k) if k else np.minimum(d, g(P))
        return d
    return f
def cut(a, b, k=.004): return lambda P: -smin(-a(P), b(P), k)
def both(a, b, k=.004): return lambda P: -smin(-a(P), -b(P), k)
def grow(a, r): return lambda P: a(P)-r
def lr(f): return lambda P: f(np.column_stack((np.abs(P[:, 0]), P[:, 1:])))     # mirrored left/right
TET = A3([(1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)])
def grad(f, P, e=.0012): return sum(t*f(P+t*e)[:, None] for t in TET)/(4*e)
def snap(f, P, k=3, lim=.02):
    for _ in range(k):
        g = grad(f, P); d = f(P); s = d/np.maximum((g*g).sum(-1), .05); P = P-g*np.clip(s, -lim, lim)[:, None]
    return P
def onto(f, pts, off=0):
    """Lift guide points on to a sculpted surface, so straps and stitches hug it."""
    P = snap(f, np.array([tuple(p) for p in pts], float), 12); g = grad(f, P); return [Vector(p) for p in P+g/nrm(g)[:, None]*off]
def hit(f, pts, d, off=0):
    """Shoot guide points along d until they land on the surface."""
    P = np.array([tuple(p) for p in pts], float); d = A3(d)/np.linalg.norm(d)
    for _ in range(70): P = P+d*np.clip(f(P)*.8, -.02, .05)[:, None]
    g = grad(f, P); return [Vector(p) for p in P+g/nrm(g)[:, None]*off]
def decal(o, f, M, off=.0):
    """Wrap a flat object (drawn in local XY, thickness Z) on to a surface."""
    v = o.data.vertices; L = np.array([p.co[:] for p in v]); R = A3(M.to_3x3()); c = A3(M.translation); Q = np.array([tuple(q) for q in hit(f, c+L[:, :1]*R[:, 0]+L[:, 1:2]*R[:, 1]+R[:, 2]*.10, -R[:, 2])]); g = grad(f, Q); g /= nrm(g)[:, None]
    for p, q, n, z in zip(v, Q, g, L[:, 2]): p.co = q+n*(z+off)
    o.data.update(); return o
def nets(f, lo, hi, res):
    """Sparse surface nets."""
    B = 8; lo = A3(lo); n = [int(math.ceil((h-l)/res/B))*B+1 for l, h in zip(lo, hi)]; V = np.empty(n, np.float32); nb = [(k-1)//B for k in n]
    bc = np.stack(np.meshgrid(*[np.arange(b) for b in nb], indexing='ij'), -1).reshape(-1, 3); cd = f(lo+(bc*B+B/2)*res); near = np.abs(cd) < B*res*1.35; o = np.arange(B+1); off = np.stack(np.meshgrid(o, o, o, indexing='ij'), -1).reshape(-1, 3)
    for c, d in zip(bc[~near], cd[~near]): V[c[0]*B:c[0]*B+B+1, c[1]*B:c[1]*B+B+1, c[2]*B:c[2]*B+B+1] = d
    hot = bc[near]
    for s in range(0, len(hot), 300):
        h = hot[s:s+300]; I = (h[:, None]*B+off).reshape(-1, 3); V[I[:, 0], I[:, 1], I[:, 2]] = f(lo+I*res)
    S = V < 0; c8 = [S[i:S.shape[0]-1+i, j:S.shape[1]-1+j, k:S.shape[2]-1+k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]; cnt = sum(c.astype(np.int8) for c in c8); C = np.argwhere((cnt > 0) & (cnt < 8)); ID = np.full(cnt.shape, -1, np.int32); ID[C[:, 0], C[:, 1], C[:, 2]] = np.arange(len(C)); acc = np.zeros((len(C), 3)); m = np.zeros(len(C))
    for ax in range(3):
        for j in (0, 1):
            for k in (0, 1):
                a = C.copy(); a[:, (ax+1) % 3] += j; a[:, (ax+2) % 3] += k; b = a.copy(); b[:, ax] += 1; va, vb = V[tuple(a.T)], V[tuple(b.T)]; x = (va < 0) != (vb < 0); t = np.where(x, va/np.where(x, va-vb, 1), 0); acc[x] += (a+(b-a)*t[:, None])[x]; m += x
    P = lo+acc/m[:, None]*res; F = []
    for ax in range(3):
        u, v = (ax+1) % 3, (ax+2) % 3; sl = [slice(None)]*3; s2 = list(sl); sl[ax] = slice(0, -1); s2[ax] = slice(1, None); E = np.argwhere(S[tuple(sl)] != S[tuple(s2)]); E = E[(E[:, u] > 0) & (E[:, v] > 0) & (E[:, u] < S.shape[u]-1) & (E[:, v] < S.shape[v]-1)]; q = []
        for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)): c = E.copy(); c[:, u] -= du; c[:, v] -= dv; q.append(ID[tuple(c.T)])
        q = np.stack(q, 1); fl = ~S[tuple(E.T)]; q[fl] = q[fl][:, ::-1]; F.append(q)
    return P, np.concatenate(F)
def recolour(o, f, paint):
    """Split triangles exactly along each field's zero contour and give the positive side that material."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
    for g, mn in paint:
        if mn not in [m.name for m in me.materials]: me.materials.append(mat(mn))
        mi = [m.name for m in me.materials].index(mn); 
        for _ in range(3):      # narrow markings can slip between vertices: add one where they do
            val = {v: x for v, x in zip(bm.verts, g(np.array([v.co[:] for v in bm.verts])))}; E = [e for e in bm.edges if val[e.verts[0]]*val[e.verts[1]] > 0 and min(abs(val[e.verts[0]]), abs(val[e.verts[1]])) < e.calc_length()]
            if not E: break
            T = (.2, .35, .5, .65, .8); X = g(np.array([e.verts[0].co.lerp(e.verts[1].co, t)[:] for e in E for t in T])).reshape(-1, 5)*np.sign([val[e.verts[0]] for e in E])[:, None]; F2 = [(e, T[int(i)]) for e, i, x in zip(E, X.argmin(1), X.min(1)) if x < -.0004]
            if not F2: break
            for e, t in F2: bmesh.utils.edge_split(e, e.verts[0], t)
            bmesh.ops.triangulate(bm, faces=[fc for fc in bm.faces if len(fc.verts) > 3])
        bm.verts.ensure_lookup_table(); bm.verts.index_update(); val = list(g(np.array([v.co[:] for v in bm.verts]))); moved = set()
        for e in list(bm.edges):       # slide nearby vertices on to the contour instead of making slivers
            a, b = e.verts; va, vb = val[a.index], val[b.index]
            if va*vb >= 0: continue
            t = va/(va-vb)
            for v, w, s in ((a, b, t), (b, a, 1-t)):
                if s < .22 and v.index not in moved and all((q.co-v.co).dot(w.co-v.co) > 0 for q in (e2.other_vert(v) for e2 in v.link_edges) if val[q.index]*val[v.index] < 0): v.co = v.co.lerp(w.co, s); val[v.index] = 0; moved.add(v.index); break
        zero = {v for v in bm.verts if val[v.index] == 0}; sg = {v: val[v.index] for v in bm.verts}
        X = [e for e in bm.edges if sg[e.verts[0]]*sg[e.verts[1]] < 0]; A = np.array([e.verts[0].co[:] for e in X]).reshape(-1, 3); D = np.array([e.verts[1].co[:] for e in X]).reshape(-1, 3)-A; sa = np.sign([sg[e.verts[0]] for e in X]); lo, hi = np.zeros(len(X)), np.ones(len(X))
        for _ in range(12 if X else 0): m = (lo+hi)/2; same = g(A+D*m[:, None])*sa > 0; lo = np.where(same, m, lo); hi = np.where(same, hi, m)
        for e, t in zip(X, np.clip((lo+hi)/2, .02, .98)):
            a, b = e.verts; _, nv = bmesh.utils.edge_split(e, a, t); sg[nv] = 0; zero.add(nv)
        for fc in list(bm.faces):
            z = [v for v in fc.verts if v in zero]
            if len(fc.verts) > 3 and len(z) >= 2:
                for i in range(len(z)):
                    for j in range(i+1, len(z)):
                        if not any({z[i], z[j]} == set(e.verts) for e in fc.edges) and fc.is_valid and len(fc.verts) > 3: bmesh.utils.face_split(fc, z[i], z[j]); break
                    else: continue
                    break
        for fc in bm.faces:
            s = max((sg[v] for v in fc.verts), key=abs)
            if s > 0 or (s == 0 and g(np.array([fc.calc_center_median()[:]]))[0] > 0): fc.material_index = mi
        bmesh.ops.triangulate(bm, faces=[fc for fc in bm.faces if len(fc.verts) > 3]); zl = [v for v in bm.verts if v in zero]
        if zl:      # land boundary vertices on the true curve, not its chord
            Q = np.array([v.co[:] for v in zl]); n = np.array([v.normal[:] for v in zl]); Q0 = Q.copy()
            for _ in range(3): h = grad(g, Q); h -= (h*n).sum(-1)[:, None]*n; Q = Q-h*np.clip(g(Q)/np.maximum((h*h).sum(-1), .05), -.003, .003)[:, None]
            for v, q, q0 in zip(zl, Q, Q0):
                if np.linalg.norm(q-q0) < .006: v.co = q
    bm.to_mesh(me); bm.free()
def sculpt(name, f, lo, hi, res, m, tris=None, paint=(), relax=2, keep=None):
    P, F = nets(f, lo, hi, res); P = snap(f, P); E = np.unique(np.sort(np.concatenate([F[:, [i, (i+1) % 4]] for i in range(4)]), 1), axis=0); deg = np.bincount(E.ravel(), minlength=len(P))
    for _ in range(relax):
        s = np.zeros_like(P); np.add.at(s, E[:, 0], P[E[:, 1]]); np.add.at(s, E[:, 1], P[E[:, 0]]); P = snap(f, P*.4+s/np.maximum(deg, 1)[:, None]*.6, 2)
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], F.tolist()); me.update(); o = link(me, name, m); n = 2*len(F); tris = tris and tris*QUALITY
    if tris and tris < n: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris/n; d.use_collapse_triangulate = True
    if tris and tris < n and keep:      # keep(P) 0..1 protects detail there
        g = o.vertex_groups.new(name='k'); w = keep(P)
        for v in range(len(P)): g.add([v], 1-.85*float(w[v]), 'REPLACE')
        d.vertex_group = 'k'; d.vertex_group_factor = 1
    if tris and tris < n: apply_mods(o)
    if paint: recolour(o, f, paint)
    me = o.data; me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); P = np.array([v.co[:] for v in me.vertices]); g = grad(f, P, res*.35); g /= np.maximum(nrm(g), 1e-6)[:, None]; me.normals_split_custom_set_from_vertices(g.tolist()); return o
def zig(a, n): x = (a*n) % 1; return 1-np.abs(x*2-1)      # triangle wave 0..1, for jagged fur edges

def add_mesh(name, rows, m, closed=True, caps=(), angle=60):
    """Grid of rings (or strips) to mesh; caps fills the first/last ring."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in r] for r in rows]; n = len(rows[0])
    for a, b in zip(R, R[1:]):
        for i in range(n if closed else n-1): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    for c in caps: bm.faces.new(R[c])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return smooth(link(me, name, m), angle)
def rev(name, prof, m, n=32, fn=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), angle=60):
    """Lathe whose radius is shaped by fn(angle, ring index) -> multiplier: ribs, panels, gathers."""
    o = add_mesh(name, [[(r*k*math.cos(a), r*k*math.sin(a), z) for a in [2*math.pi*i/n for i in range(n)] for k in [fn(a, j) if fn else 1]] for j, (r, z) in enumerate(prof)], m, angle=angle); xform(o, loc, rot, scale); return o
def ribs(k, d=.035, hi=3): return lambda a, j: 1+(d*(1 if math.cos(a*k) > 0 else -1) if 1 < j <= hi else 0)
def frame(p, z, x=(1, 0, 0)):
    """Matrix placing local Z along z, local X near x."""
    z = Vector(z).normalized(); y = z.cross(Vector(x)).normalized(); x = y.cross(z); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(p); return M
def put(o, M): o.data.transform(M); o.data.update(); return o
def ticks(f, items, m, name='tick'):
    """Little lifted fur locks lying on a surface. items: (start, direction, length, width)"""
    out = []; n = 5
    for p, d, L, w in items:
        T = np.linspace(0, 1, n); C = snap(f, A3(p)+np.outer(T, A3(d)/np.linalg.norm(d)*L), 8); g = grad(f, C); g /= nrm(g)[:, None]; t = np.gradient(C, axis=0); t /= nrm(t)[:, None]; sd = np.cross(t, g); rows = []
        for i, u in enumerate(T):
            ww = w*.5*[.55, 1, .95, .62, .02][i]; h = w*[.0, .30, .38, .34, .22][i]; lift = L*.16*u*u; c = C[i]+g[i]*(lift-.001); rows.append([tuple(c-sd[i]*ww), tuple(c+g[i]*h), tuple(c+sd[i]*ww), tuple(c-g[i]*min(.004, lift*.5+.001))])
        out.append(add_mesh(name, rows, m, caps=(0,), angle=75))
    return out
def text(s, h, depth, m, bv=.001, font='LilitaOne.ttf'):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(os.path.join(ROOT, 'game/Assets/Resources/Fonts', font), check_existing=True); cu.size = h/.70; cu.extrude = depth/2; cu.bevel_depth = bv; cu.bevel_resolution = 0; cu.offset = -bv*.8; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); active(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; o.data.transform(Matrix.Rotation(math.radians(90), 4, 'X')); o.data.materials.clear(); o.data.materials.append(mat(m)); return smooth(o, 35)

def radii(f, z, n, cy=0., hi=.45):
    """Distance from the spine to the surface all the way round at height z (for belts, hems, collars)."""
    a = np.linspace(0, 2*np.pi, n, endpoint=False); lo, up = np.zeros(n), np.full(n, hi)
    for _ in range(18): m = (lo+up)/2; d = f(np.column_stack((m*np.cos(a), m*np.sin(a)+cy, np.full(n, z)))); lo = np.where(d < 0, m, lo); up = np.where(d < 0, up, m)
    return a, lo
def hug(name, f, z0, prof, m, n=48, rib=0, cy=0., angle=60):
    """Band that follows a sculpted body: prof = [(height offset, distance off the surface)]."""
    a, R = radii(f, z0, n, cy); k = np.where(np.cos(a*rib) > 0, rib > 0, 0)*.005; return add_mesh(name, [[((R[i]+o+(k[i] if o > .0095 else 0))*math.cos(a[i]), (R[i]+o+(k[i] if o > .0095 else 0))*math.sin(a[i])+cy, z0+h) for i in range(n)] for h, o in prof], m, angle=angle)
def band(z0, w): return lambda p: .02*np.cos(np.pi*(p[:, 2]-z0)/w)
def pillow(f, t, w, d=.0035): return lambda P: f(P)-d*np.abs(np.sin(np.pi*t(P)/w))**.6
def along(pts, n=8):
    Q = spline(pts, n); L = np.cumsum([0]+[np.linalg.norm(b-a) for a, b in zip(Q, Q[1:])])
    def f(P):
        best = np.full(len(P), 9.); out = np.zeros(len(P))
        for a, b, l0, l1 in zip(Q, Q[1:], L, L[1:]): ab = b-a; t = np.clip((P-a) @ ab/(ab @ ab), 0, 1); d = nrm(P-a-t[:, None]*ab); k = d < best; best[k] = d[k]; out[k] = (l0+(l1-l0)*t)[k]
        return out
    return f

# ---------- character materials (Char_ prefix; shared so the lineup can rebuild them by name) ----------
PALETTE.update({
    'Char_SkinRuddy': ('#EBA88A', .0, .42, 0), 'Char_SkinWarm': ('#D8986C', .0, .42, 0), 'Char_SkinDeep': ('#7E4C33', .0, .45, 0),
    'Char_SkinPale': ('#F2D2BA', .0, .42, 0), 'Char_SkinPink': ('#F4BBA0', .0, .45, 0), 'Char_SkinBrown': ('#A9704C', .0, .42, 0), 'Char_SkinMid': ('#C98E64', .0, .42, 0),
    'Char_Blush': ('#EE8A7E', .0, .40, 0), 'Char_Lip': ('#B95A52', .0, .55, 0), 'Char_LipDeep': ('#5E2E24', .0, .55, 0), 'Char_MouthDark': ('#4E1522', .0, .40, 0),
    'Char_Lash': ('#2A1B22', .0, .50, 0), 'Char_IrisRing': ('#1E1A2A', .0, .85, 0), 'Char_IrisBlue': ('#3A8EDB', .0, .88, 0), 'Char_IrisBrown': ('#8A5528', .0, .88, 0),
    'Char_IrisHazel': ('#7C8A2E', .0, .88, 0), 'Char_IrisGrey': ('#6F92A8', .0, .88, 0), 'Char_IrisViolet': ('#7D5AC8', .0, .88, 0),
    'Char_HairWhite': ('#F3EFE8', .0, .30, 0), 'Char_HairSilver': ('#A8AFC2', .0, .45, 0), 'Char_HairCopper': ('#D0602C', .0, .38, 0), 'Char_HairRedGrey': ('#C27A5E', .0, .32, 0),
    'Char_HairChestnut': ('#7A3F24', .0, .38, 0), 'Char_HairInk': ('#221C26', .0, .42, 0), 'Char_HairGreyBlue': ('#B9BCC8', .0, .32, 0),
    'Char_Peacoat': ('#22305A', .0, .16, 0), 'Char_PeacoatDark': ('#151D38', .0, .16, 0), 'Char_CapWhite': ('#F4F1EA', .0, .30, 0), 'Char_Visor': ('#17151C', .0, .78, 0),
    'Char_Trousers': ('#3A3E52', .0, .14, 0), 'Char_Boot': ('#2B2228', .0, .55, 0), 'Char_BootBrown': ('#5A3522', .0, .50, 0), 'Char_Sole': ('#E9DCC2', .0, .30, 0),
    'Char_Dress': ('#D9476E', .0, .16, 0), 'Char_Apron': ('#F4E7CB', .0, .14, 0), 'Char_ApronTrim': ('#3FA99C', .0, .16, 0), 'Char_Bandana': ('#2E8FD0', .0, .20, 0),
    'Char_Overall': ('#F3B52A', .0, .18, 0), 'Char_OverallDark': ('#C98A12', .0, .18, 0), 'Char_Grease': ('#7A5E48', .0, .30, 0), 'Char_Tee': ('#E0453C', .0, .14, 0),
    'Char_Bandage': ('#F4EEDD', .0, .14, 0), 'Char_Lens': ('#59D3A8', .1, .95, 0), 'Char_Tweed': ('#2F8580', .0, .10, 0), 'Char_TweedDark': ('#1D4F52', .0, .10, 0),
    'Char_Blouse': ('#F5EEDF', .0, .22, 0), 'Char_Ribbon': ('#B2324A', .0, .40, 0), 'Char_Pencil': ('#F3B52A', .0, .55, 0), 'Char_LeatherApron': ('#9A5A32', .0, .38, 0),
    'Char_LeatherDark': ('#5C3420', .0, .38, 0), 'Char_Shirt': ('#4C5466', .0, .14, 0), 'Char_Soot': ('#3C3337', .0, .20, 0), 'Char_GloveHeavy': ('#9C5F34', .0, .28, 0),
    'Char_Sash': ('#7B3FB0', .0, .45, 0), 'Char_Tailcoat': ('#2D2840', .0, .22, 0), 'Char_Waistcoat': ('#F2CF6A', .0, .30, 0), 'Char_Pinstripe': ('#5D5F74', .0, .14, 0),
    'Char_Mole': ('#46424F', .0, .08, 0), 'Char_MoleLight': ('#6E6879', .0, .08, 0), 'Char_MoleNose': ('#F49AB2', .0, .55, 0), 'Char_Claw': ('#F0E2C8', .0, .62, 0),
    'Char_ScarfA': ('#E8B03A', .0, .08, 0), 'Char_ScarfB': ('#C9473C', .0, .08, 0), 'Char_Jacket': ('#5C3424', .0, .40, 0), 'Char_Sheep': ('#F0E3C8', .0, .05, 0),
    'Char_Helmet': ('#D9B46A', .0, .45, 0), 'Char_Khaki': ('#7E7548', .0, .14, 0), 'Char_SkyShirt': ('#6CB8E8', .0, .16, 0), 'Char_SkyShirtDark': ('#4C93C4', .0, .20, 0), 'Char_WorkGlove': ('#C99A5E', .0, .22, 0),
    'Char_WorkGloveDark': ('#8C6438', .0, .26, 0), 'Char_Barnacle': ('#D9D2C2', .0, .30, 0), 'Char_PipeWood': ('#6A3A22', .0, .55, 0), 'Char_Freckle': ('#B0663E', .0, .40, 0),
    'Char_Rock': ('#C9718E', .0, .35, 0), 'Char_RockDark': ('#6E2E48', .0, .35, 0), 'Char_HumIris': ('#FFD9EC', .2, .97, 1.6), 'Char_HumGlow': ('#FF8FC8', .0, .5, 4),
})
def lip_of(skin):
    """A deeper, redder lip/mouth-rim colour derived from a skin colour."""
    k = 'Char_Lip_'+skin.split('_')[-1]
    if k not in PALETTE:
        h = PALETTE[skin][0].lstrip('#'); c = [int(h[i:i+2], 16) for i in (0, 2, 4)]; c = (min(255, int(c[0]*.80+20)), int(c[1]*.55), int(c[2]*.55)); PALETTE[k] = ('#%02X%02X%02X' % c, .0, .55, 0)
    return k
def blush_of(skin, k=.26):
    n = 'Char_Blush_'+skin.split('_')[-1]
    if n not in PALETTE:
        h = PALETTE[skin][0].lstrip('#'); c = [int(h[i:i+2], 16) for i in (0, 2, 4)]; r = (238, 110, 110); c = tuple(int(a*(1-k)+b*k) for a, b in zip(c, r)); PALETTE[n] = ('#%02X%02X%02X' % c, .0, .42, 0)
    return n
def skin_dark(skin):
    k = 'Char_Shade_'+skin.split('_')[-1]
    if k not in PALETTE:
        h = PALETTE[skin][0].lstrip('#'); c = [int(h[i:i+2], 16) for i in (0, 2, 4)]; c = (int(c[0]*.86), int(c[1]*.72), int(c[2]*.70)); PALETTE[k] = ('#%02X%02X%02X' % c, .0, .42, 0)
    return k

def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)
def V3(p): return Vector(tuple(float(x) for x in p))
def rotY(deg):
    a = math.radians(deg); return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
def basis(p, x, y, z):
    """Matrix with the given (not necessarily right-handed) column axes: a left hand is a mirrored right hand."""
    M = Matrix((Vector(x).normalized(), Vector(y).normalized(), Vector(z).normalized())).transposed().to_4x4(); M.translation = Vector(p); return M
def place(f, M):
    R = A3(M.to_3x3()); t = A3(M.translation); return lambda P: f((P-t) @ R)
def box_of(lo, hi, M):
    C = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); W = C @ A3(M.to_3x3()).T+A3(M.translation); return W.min(0), W.max(0)
def sc(name, f, lo, hi, res, m, tris=None, paint=(), relax=2, pad=.01, keep=None):
    """sculpt with padded bounds."""
    lo = A3(lo)-pad; hi = A3(hi)+pad; return sculpt(name, f, tuple(lo), tuple(hi), res, m, tris, paint, relax, keep)
def bounds_pts(pts, r): P = A3(pts); return P.min(0)-r, P.max(0)+r

# ---------- face ----------
class Face:
    """A stylised head: base skin field + lidded eye sockets + eyes, brows and a parametric mouth projected on the face.
    eye = dict(x, z, R, sc=(sx, sy, sz), iris, sink, lid=(up, tilt, low)); mouth = dict(z, w, ...); brow = dict(pts, radii, m)."""
    def __init__(s, base, skin, lo, hi, eye, mouth, brow, res=.0034, tris=5200, paint=(), lash=True, lash_m='Char_Lash', blush=None, lashes=0, extra=None):
        s.base, s.skin, s.lo, s.hi, s.eye, s.mo, s.br, s.res, s.tris, s.paint, s.lash, s.lash_m, s.blush, s.lashes, s.extra = base, skin, lo, hi, eye, mouth, brow, res, tris, list(paint), lash, lash_m, blush, lashes, extra
        e = eye; s.R = e['R']; s.scl = A3(e.get('sc', (1, .62, 1.08))); s.E = {}
        for side, k in ((1, 'L'), (-1, 'R')):
            p = hit(base, [(side*e['x'], -1.2+e.get('y0', 0)*0, e['z'])], (0, 1, 0))[0]; s.E[k] = A3(p)+A3((0, s.R*s.scl[1]*e.get('sink', .45), 0))
    def field(s, lid=None):
        e = s.eye; lid = lid or {}; f = s.base; rr = s.scl*s.R; t = e.get('lidt', .0085); self = s
        for side, k in ((1, 'L'), (-1, 'R')):
            up, tilt, low = lid.get(k, e.get('lid', (36, 0, -64))); E = s.E[k]
            n = rotY(side*tilt) @ A3((0, math.sin(math.radians(up)), math.cos(math.radians(up)))); m = A3((0, math.sin(math.radians(low)), math.cos(math.radians(low))))
            shell = ell(E, rr+t); upper = both(shell, (lambda n, E: lambda P: -((P-E) @ n))(n, E), .002); lower = both(ell(E, rr+t*.8), (lambda m, E: lambda P: (P-E) @ m)(m, E), .002)
            f = U(.007, f, upper, lower); f = cut(f, ell(E, rr+.0010), .0025)
        return f
    def lashpaint(s, lid=None):
        e = s.eye; lid = lid or {}; rr = s.scl*s.R; t = e.get('lidt', .0055); G = []
        for side, k in ((1, 'L'), (-1, 'R')):
            up, tilt, low = lid.get(k, e.get('lid', (36, 0, -64))); E = s.E[k]; n = rotY(side*tilt) @ A3((0, math.sin(math.radians(up)), math.cos(math.radians(up)))); w = e.get('lashw', .0042)
            G.append((lambda n, E: lambda P: np.minimum(np.minimum(w-(P-E) @ n, (P-E) @ n+.004), np.min(rr)+t+.006-nrm((P-E)/(rr/np.min(rr)))))(n, E))
        return lambda P: np.maximum(G[0](P), G[1](P))
    def skin_mesh(s, lid=None, name='skin'):
        f = s.field(lid); paint = []
        if s.blush:
            bx, bz, br = s.blush; bl = U(0, ell((bx, s.E['L'][1]-.03, bz), (br, br*2.5, br*.8)), ell((-bx, s.E['L'][1]-.03, bz), (br, br*2.5, br*.8))); paint.append((lambda P: -bl(P), blush_of(s.skin)))
        paint += [(g, m) for g, m in s.paint]
        keep = lambda P: np.clip(1.5-np.minimum(nrm(P-s.E['L']), nrm(P-s.E['R']))/(s.R*1.7), 0, 1)
        o = sculpt(name, f, s.lo, s.hi, s.res, s.skin, s.tris, paint, keep=keep); out = [o]
        if s.lash: out += [s.lash_tube(k, (lid or {}).get(k, s.eye.get('lid', (36, 0, -64)))) for k in 'LR']
        return out
    def lash_tube(s, k, lid):
        """Dark lash line riding the edge of the upper lid (part of the head, so it stays put when the eye blinks)."""
        side = 1 if k == 'L' else -1; up, tilt, low = lid; E = s.E[k]; t = s.eye.get('lidt', .0085); rr = s.scl*s.R+t*.55
        n = rotY(side*tilt) @ A3((0, math.sin(math.radians(up)), math.cos(math.radians(up)))); a = A3((1, 0, 0))-n*n[0]; a /= np.linalg.norm(a); b = np.cross(n, a)
        if b[1] > 0: b = -b
        ph = np.radians(np.linspace(-92, 92, 17)); pts = []; R = []
        for p_ in ph:
            d = a*math.sin(p_)+b*math.cos(p_); d = d/np.linalg.norm(d/rr); pts.append(tuple(E+d)); outer = side*math.sin(p_) > 0
            R.append(s.eye.get('lashr', .0028)*(.35+.65*math.cos(p_*.95)**.5)*(1.35 if outer and abs(p_) > .6 else 1))
        o = [tube('lash', pts, .003, s.lash_m, 6, radii=R)]
        for i in range(s.lashes):      # flicks at the outer corner
            p0 = A3(pts[-1-i*2] if side*math.sin(ph[-1]) > 0 else pts[i*2]); d = A3((side*.9, -.25, .55+.25*i)); d /= np.linalg.norm(d); L = .016-.004*i
            o.append(tube('flick', [tuple(p0-d*.002), tuple(p0+d*L*.5+A3((0, 0, .002))), tuple(p0+d*L)], .003, s.lash_m, 6, radii=[.0028, .0022, .0006]))
        return join(o, 'lash')
    def eye_mesh(s, k, look=(0, 0), pupil=1.0, name=None):
        side = 1 if k == 'L' else -1; e = s.eye; R = s.R; a = [0, e.get('pupil', 17)*pupil, e.get('irisA', 39), e.get('irisA', 39)+3.5, 125]; ms = ['Eye_Pupil', e['iris'], 'Char_IrisRing', 'Eye_White']; P = []
        for i, m in enumerate(ms):
            kk = (2, 3, 1, 5)[i]; pr = [(R*math.sin(math.radians(x)), R*math.cos(math.radians(x))) for x in np.linspace(a[i], a[i+1], kk+1)]; P.append(lathe('e', pr, m, (0, 0, 0), (0, 0, 0), 24, angle=180))
        hl = []
        for ax, az, r in ((-24, 22, 10.0), (16, -16, 4.6)):
            o = lathe('g', [(0, R*1.010), (R*1.006*math.sin(math.radians(r)), R*1.006*math.cos(math.radians(r)))], 'Eye_White', n=16); o.data.transform(Euler((math.radians(-az), math.radians(ax), 0)).to_matrix().to_4x4()); hl.append(o)
        o = join(P, 'eye'); o.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))      # +Z axis -> -Y (front)
        o.data.transform(Euler((math.radians(-look[1]), 0, math.radians(look[0])), 'XYZ').to_matrix().to_4x4())
        h = join(hl, 'hl'); h.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
        o = join([o, h], name or 'Eye'+k); o.data.transform(Matrix.Diagonal((*s.scl, 1))); o.data.transform(Matrix.Translation(V3(s.E[k]))); return o
    def brows(s):
        b = s.br; out = {}
        for side, k in ((1, 'L'), (-1, 'R')):
            pts = b['pts'][k] if isinstance(b['pts'], dict) else b['pts']
            q = hit(s.base, [(side*x, -1.0, z) for x, z in pts], (0, 1, 0), b.get('off', .006)); rad = b['radii'][k] if isinstance(b['radii'], dict) else b['radii']
            f = chain([tuple(p) for p in q], rad, 6, flat=((0, 1, .12), b.get('flat', 1.8)))
            if b.get('tufts'):
                T = [chain([tuple(q[i]), tuple(q[i]+Vector((side*dx, -.004, dz)))], [rad[i]*.8, .003], 3, flat=((0, 1, .1), 1.5)) for i, dx, dz in b['tufts']]; f = U(.006, f, *T)
            lo, hi = bounds_pts([tuple(p) for p in q], max(rad)+.03); out['Brow'+k] = sc('brow', f, lo, hi, b.get('res', .0026), b['m'], b.get('tris', 360))
        return out
    def mouth_mesh(s, name='Mouth', **kw):
        o = dict(s.mo); o.update(kw); return mouth(s.base, o, name)
    def mouth_pivot(s):
        o = s.mo; up0 = o.get('bulge', 0); lo0 = up0-o.get('open', .03); p = hit(s.base, [(o.get('x', 0), -1.0, o['z']+(up0+lo0)/2)], (0, 1, 0))[0]; return A3(p)

def mouth(f, o, name='Mouth'):
    """Parametric mouth projected on to a face: dark inside, teeth, tongue and a lip rim. All sizes in metres.
    o: z (centre of the closed line), w (half width), open, smile (corner lift as a fraction of w), asym, bulge, teeth, tongue, lip, lip_m."""
    n = 22; T = np.linspace(-1, 1, n); w = o['w']; op = max(o.get('open', .03), 0); sm = o.get('smile', .2)*w; asy = o.get('asym', 0)*w; bul = o.get('bulge', 0); cx = o.get('x', 0); cz = o['z']
    corner = lambda t: np.where(t > 0, sm+asy, sm-asy)
    shp = o.get('shape', 1.0)
    up = lambda t: bul*(1-t*t)+corner(t)*np.abs(t)**(1.6*shp)
    lo = lambda t: up(t)-op*(1-t*t)**.75-o.get('drop', 0)*(1-t*t)**2
    def proj(X, Z, off):
        P = [(cx+x, -1.0, cz+z) for x, z in zip(np.ravel(X), np.ravel(Z))]; return [tuple(q) for q in hit(f, P, (0, 1, 0), off)]
    P = []; lip = o.get('lip', .0055); lm = o.get('lip_m', 'Char_Lip')
    if op > .004:
        rows = []
        for v in (0, .2, .45, .7, .9, 1):
            Z = lo(T)+(up(T)-lo(T))*v; rows.append(proj(w*T, Z, .0010))
        P.append(add_mesh('inner', rows, o.get('inner', 'Char_MouthDark'), closed=False, angle=80))
        if o.get('teeth', .011) > 0 and not o.get('buck'):
            T2 = np.linspace(-.78, .78, 18); top = up(T2)+.002; bot = np.maximum(top-o.get('teeth', .011)-.002, lo(T2)+.003); bot = top-(top-bot)*np.clip(1.15-np.abs(T2)**3*.4, 0, 1)
            P.append(add_mesh('teeth', [proj(w*T2, top+(bot-top)*v, .0016+.0012*math.sin(v*math.pi)) for v in (0, .35, .7, 1)], 'Tooth', closed=False, angle=80))
        if o.get('lowteeth'):
            T2 = np.linspace(-.7, .7, 16); bot = lo(T2)-.002; top = np.minimum(bot+o['lowteeth'], up(T2)-.004)
            P.append(add_mesh('lteeth', [proj(w*T2, bot+(top-bot)*v, .0016+.001*math.sin(v*math.pi)) for v in (0, .4, .75, 1)], 'Tooth', closed=False, angle=80))
        if o.get('tongue', True):
            T3 = np.linspace(-.62, .62, 16); b = lo(T3)+.0008; hgt = np.minimum(op*.42, (up(T3)-lo(T3))*.6)*np.sqrt(np.clip(1-(T3/.62)**2, 0, 1))
            P.append(add_mesh('tongue', [proj(w*T3, b+hgt*v, .0014+.0016*math.sin(v*math.pi*.5)) for v in (0, .5, .85, 1)], 'Tongue', closed=False, angle=80))
        NL = 19; loop_t = list(np.linspace(-1, 1, NL))+list(np.linspace(1, -1, NL))[1:-1]; Z = [float(up(np.array(t))) if i < NL else float(lo(np.array(t))) for i, t in enumerate(loop_t)]
        R = [lip*(.55+.45*(1-t*t)) if i < NL else lip*(.62+.70*(1-t*t)) for i, t in enumerate(loop_t)]
        pts = proj(w*np.array(loop_t)*1.0, np.array(Z), 0); g = grad(f, A3(pts)); g /= nrm(g)[:, None]; pts = [tuple(A3(p)+gg*r*.35) for p, gg, r in zip(pts, g, R)]
        P.append(tube('lip', pts, lip, lm, 8, closed=True, radii=R))
    else:      # closed: a lip line
        TT = np.linspace(-1.08, 1.08, 25); Z = up(np.clip(TT, -1, 1))+(np.abs(TT) > 1)*(np.abs(TT)-1)*np.sign(sm+1e-6)*.06
        R = [lip*(.35+.75*max(0, 1-t*t)**.7) for t in TT]; pts = proj(w*TT, Z, 0); g = grad(f, A3(pts)); g /= nrm(g)[:, None]; pts = [tuple(A3(p)+gg*r*.25) for p, gg, r in zip(pts, g, R)]
        P.append(tube('lip', pts, lip, lm, 8, radii=R))
    if o.get('buck'):
        for sx in (-1, 1):
            c = A3(proj([sx*.0085], [up(np.array(0.))+.001], .002)[0]); g = grad(f, c[None])[0]; g /= np.linalg.norm(g)
            t = U(.002, rbox((0, 0, 0), (.0145, .0075, o['buck']), .0035)); M = frame(tuple(c), (0, 0, 1)); M = basis(c+g*.002+A3((0, 0, -o['buck']*.42)), (1, 0, 0), (0, 1, 0), (0, 0, 1))
            P.append(sc('buck', place(t, M), c-.03, c+.03, .0011, 'Tooth', 160))
    return join(P, name)

# ---------- hands and limbs ----------
def hand_field(s=1.0, curl=(.35, .4, .45), thumb=.35, spread=.4, fat=1.0, digits=None, thumb_pts=None, palm=(1, 1, 1)):
    """Right hand in local space: wrist at origin, fingers +Z, thumb +X, palm faces -Y. Three chunky fingers and a thumb."""
    F = []; J = []
    for i, c in enumerate(curl):
        x = (.031-.031*i)*s; p = A3((x, 0, .088*s)); a = 0; pts = [p]; tilt = spread*(1-i)*.22
        for L, b in ((.040, 48), (.031, 62), (.022, 40)): a += math.radians(b*c); p = p+L*s*A3((tilt*math.cos(a)*.6, -math.sin(a), math.cos(a))); pts.append(p)
        if digits and digits[i] is not None: pts = [A3(q)*s for q in digits[i]]
        F.append(chain(pts, [.0215*s*fat, .0205*s*fat, .0192*s*fat, .0165*s*fat], 3)); J.append(pts)
    t0 = A3((.030, -.010, .024))*s; t1 = t0+A3((.032, -.015*thumb*2, .026))*s; t2 = t1+A3((.020*(1-thumb), -.032*thumb, .026))*s; tp = [t0, t1, t2] if thumb_pts is None else [A3(q)*s for q in thumb_pts]
    F.append(chain(tp, [.0245*s*fat, .0215*s*fat, .0180*s*fat], 3)); J.append(tp)
    pm = U(.020, ell((0, 0, .052*s), (.056*s*palm[0], .030*s*palm[1], .050*s*palm[2])), cap((0, 0, -.025*s), (0, 0, .030*s), .033*s, .038*s))
    return U(.012*s, pm, *F), J
def hand(name, M, m, bandage=None, cuff=None, **kw):
    f, J = hand_field(**kw); lo, hi = box_of((-.10, -.12, -.06), (.13, .10, .22), M); o = sc(name, place(f, M), lo, hi, .0034, m, TRI_HAND); out = [o]
    if bandage is not None:      # a wrapped plaster round one finger
        s_ = kw.get('s', 1.0); q = J[bandage]; a = A3(q[1])*.7+A3(q[0])*.3; b = A3(q[1])*.4+A3(q[2])*.6; g = cap(tuple(a), tuple(b), .0245*s_, .0235*s_)
        g = U(.004, g, cap(tuple(A3(q[1])*.8+A3(q[2])*.2), tuple(A3(q[1])*.4+A3(q[2])*.6+A3((.0, -.012*s_, -.002))), .006*s_, .004*s_))
        bl, bh = box_of((-.10, -.12, -.06), (.13, .10, .22), M); out.append(sc('bandage', place(g, M), bl, bh, .0024, 'Char_Bandage', 260))
    if cuff:      # glove gauntlet
        out.append(put(rev('cuff', [(.044*kw.get('s', 1), -.035), (.056*cuff.get('k', 1), -.030), (.062*cuff.get('k', 1), .000), (.060*cuff.get('k', 1), .040*cuff.get('len', 1)), (.054*cuff.get('k', 1), .050*cuff.get('len', 1)), (.040, .045*cuff.get('len', 1))], cuff['m'], 24, angle=60), M @ Matrix.Rotation(math.pi, 4, 'X')))
    return (join(out, name) if len(out) > 1 else o), J
def hand_frame(W, fingers, back, side):
    """side +1 = left hand (+X), -1 = right. Thumb follows from the back of the hand and the finger direction."""
    z = Vector(fingers).normalized(); y = Vector(back); y = (y-z*y.dot(z)).normalized(); x = y.cross(z)
    if side > 0: x = -x
    return basis(W, x, y, z)
def capsule(name, a, b, r0, r1, m, res=None, tris=None, n=14, bulge=0.):
    """Clean tapered capsule mesh from a to b (limbs, necks). bulge swells the middle (calves, forearms)."""
    a, b = Vector(a), Vector(b); L = (b-a).length; pr = [(r0*math.sin(math.radians(t)), -r0*math.cos(math.radians(t))) for t in (0, 25, 50, 70, 85)]
    pr += [((r0+(r1-r0)*u)*(1+bulge*math.sin(u*math.pi)), L*u) for u in np.linspace(0, 1, 6)]
    pr += [(r1*math.sin(math.radians(t)), L+r1*math.cos(math.radians(t))) for t in (85, 70, 50, 25, 0)]
    pr[0] = (0, pr[0][1]); pr[-1] = (0, pr[-1][1]); o = lathe(name, pr, m, n=n, angle=180); return put(o, frame(a, b-a))
def ringband(a, b, t, r, w, m, n=28, puff=.004):
    """A soft band (cuff, roll) around the segment a->b at parameter t, outer radius r, width w."""
    a, b = Vector(a), Vector(b); d = (b-a).normalized(); c = a.lerp(b, t); return put(rev('band', [(r-.004, -w/2), (r, -w/2+.002), (r+puff, 0), (r, w/2-.002), (r-.004, w/2)], m, n, angle=80), frame(c, d))

# ---------- the rig ----------
class Rig:
    def __init__(s, cid):
        s.id = cid; s.P = {}; s.parts = defaultdict(lambda: defaultdict(list)); s.E = {}; s.M = {}; s.MP = {}
    def piv(s, name, parent, pos): s.P[name] = (parent, V3(pos))
    def xform_group(s, names, M):
        """Transform pivots and their parts together (e.g. scale the whole head about the neck)."""
        for n in names:
            if n in s.P: s.P[n] = (s.P[n][0], M @ s.P[n][1])
            for ob in s.parts.get(n, {}).values():
                for o in ob: o.data.transform(M)
    def add(s, pivot, objs, mesh=None):
        if not isinstance(objs, (list, tuple)): objs = [objs]
        s.parts[pivot][mesh or pivot+'_Mesh'] += [o for o in objs if o]
    def build(s, ao=True):
        meshes = {}
        for pv, d in s.parts.items():
            for mn, ob in d.items():
                if ob: meshes[mn] = (pv, join(ob, mn))
        allo = [o for _, o in meshes.values()]
        if ao:
            big = [o for o in allo if tris(o) > 2500]; small = [o for o in allo if o not in big]
            bake_ao(big, .28, 26, ground=0, others=small); bake_ao(small, .12, 22, ground=0, others=big)
        for name, (par, pos) in s.P.items():
            e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.empty_display_size = .04; e.empty_display_type = 'SPHERE'
            if par: e.parent = s.E[par]; e.location = pos-s.P[par][1]
            else: e.location = pos
            s.E[name] = e
        for mn, (pv, o) in meshes.items():
            o.data.transform(Matrix.Translation(-s.P[pv][1])); o.parent = s.E[pv]; o.location = (0, 0, 0); s.M[mn] = o; s.MP[mn] = pv
        s.rest = {n: e.location.copy() for n, e in s.E.items()}; bpy.context.view_layer.update()
        n = {k: tris(o) for k, o in s.M.items()}; print('TRIS', s.id, sum(n.values()), n)
        return s
    def total(s): return sum(tris(o) for o in s.M.values())
    def swap(s, mn, obj, ao=.10):
        """Replace a mesh (built at rest, world space) - used by portraits to change face shapes."""
        s.rest_pose(); bpy.context.view_layer.update()
        if ao: bake_ao([obj], ao, 20, ground=0, others=[o for k, o in s.M.items() if k != mn])
        old = s.M[mn]; obj.data.transform(Matrix.Translation(-s.P[s.MP[mn]][1])); od = old.data; old.data = obj.data; bpy.data.objects.remove(obj); bpy.data.meshes.remove(od)
    def attach(s, pivot, obj, name, ao=.10):
        s.rest_pose(); bpy.context.view_layer.update()
        if ao: bake_ao([obj], ao, 20, ground=0, others=list(s.M.values()))
        obj.data.transform(Matrix.Translation(-s.P[pivot][1])); obj.parent = s.E[pivot]; obj.location = (0, 0, 0); obj.name = name; s.M[name] = obj; s.MP[name] = pivot; return obj
    def rest_pose(s):
        for n, e in s.E.items(): e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = (1, 0, 0, 0); e.scale = (1, 1, 1); e.location = s.rest[n]
    def rot(s, name, deg):
        e = s.E[name]; e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = Euler([math.radians(a) for a in deg]).to_quaternion() @ e.rotation_quaternion
    def aim(s, name, child, d, twist=0):
        """Point the bone name->child along world direction d."""
        bpy.context.view_layer.update(); e = s.E[name]; v0 = (s.P[child][1]-s.P[name][1]).normalized(); q = v0.rotation_difference(Vector(d).normalized())
        if twist: q = Quaternion(Vector(d).normalized(), math.radians(twist)) @ q
        pw = e.parent.matrix_world.to_quaternion() if e.parent else Quaternion(); e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = pw.inverted() @ q; bpy.context.view_layer.update()
    def export(s):
        """FBX with a clean hierarchy for Unity. bake_space_transform mangles nested empties, so instead the whole rig is
        expressed in Y-up space under a Root that carries the +90 deg X turn; the exporter's -90 deg root conversion then
        cancels it, and in Unity every pivot has identity rotation, +Y up, +Z forward (character's front), -X = character's left."""
        s.rest_pose(); bpy.context.view_layer.update(); C = Matrix.Rotation(math.radians(-90), 4, 'X'); root = s.E['Root']
        for n, e in s.E.items():
            if n != 'Root': e.location = C @ e.location
        for o in s.M.values(): o.data.transform(C)
        root.rotation_mode = 'XYZ'; root.rotation_euler = (math.radians(90), 0, 0); bpy.context.view_layer.update()
        d = os.path.join(MODELS, 'Chars'); os.makedirs(d, exist_ok=True); objs = list(s.E.values())+list(s.M.values())
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(d, s.id+'.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_ALL', object_types={'MESH', 'EMPTY'},
            axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='OFF', colors_type='SRGB', add_leaf_bones=False, bake_anim=False, use_tspace=False)
        common.write_palette(s.id, list(s.M.values()), 'Chars'); print(f'EXPORTED {s.id} tris={s.total()}')
        # back to the Z-up working rig
        root.rotation_euler = (0, 0, 0); Ci = C.inverted()
        for n, e in s.E.items():
            if n != 'Root': e.location = Ci @ e.location
        for o in s.M.values(): o.data.transform(Ci)
        s.rest = {n: e.location.copy() for n, e in s.E.items()}; bpy.context.view_layer.update()
        s.expected = {n: tuple(round(v, 5) for v in s.P[n][1]) for n in s.P}
        with open(os.path.join(PREV, s.id+'_pivots.json'), 'w') as fh: json.dump(dict(pivots=s.expected, parents={n: p for n, (p, _) in s.P.items()}, tris=s.total()), fh, indent=1)

def roundtrip(cid):
    """Re-import the exported FBX into an empty scene and compare every pivot's world position with what was built."""
    ex = json.load(open(os.path.join(PREV, cid+'_pivots.json')))['pivots']; reset(); bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, 'Chars', cid+'.fbx')); bpy.context.view_layer.update(); worst = 0; lines = []
    for n, p in ex.items():
        o = bpy.data.objects.get(n)
        if not o: lines.append(f'  {n:10s} MISSING'); worst = 9; continue
        w = o.matrix_world.translation; e = (w-Vector(p)).length; worst = max(worst, e); lines.append(f'  {n:10s} parent={o.parent.name if o.parent else "-":9s} world=({w.x:+.3f},{w.y:+.3f},{w.z:+.3f}) err={e*1000:.2f}mm')
    print(f'ROUNDTRIP {cid}: {len(ex)} pivots, worst error {worst*1000:.3f} mm'); print('\n'.join(lines)); return worst

# ---------- rendering ----------
def tweak_materials(sss=True):
    """Render-only niceties: a touch of subsurface on skin, sheen on velvet and knit."""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        b = m.node_tree.nodes.get('Principled BSDF')
        if not b: continue
        n = m.name.split('.')[0]
        if sss and n.startswith('Char_Skin') or n.startswith('Char_Lip') or n == 'Char_Blush':
            b.inputs['Subsurface Weight'].default_value = .18; b.inputs['Subsurface Radius'].default_value = (.9, .35, .2); b.inputs['Subsurface Scale'].default_value = .02
        if n.startswith(('Char_Mole', 'Char_Scarf', 'Char_Sheep', 'Char_Tweed', 'Char_Peacoat', 'Velvet')):
            b.inputs['Sheen Weight'].default_value = .6; b.inputs['Sheen Roughness'].default_value = .4
        if n in ('Glass', 'Char_Lens'):
            b.inputs['Alpha'].default_value = .18 if n == 'Glass' else .55; m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
def studio(path, cam, look, lens, size=(1024, 1024), spp=96, key=1.0, transparent=True, floor=None, bg=('#4A3560', '#FFF1DC')):
    sc_ = bpy.context.scene; sc_.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
    try: pr.compute_device_type = 'METAL'; pr.get_devices(); [setattr(d, 'use', d.type != 'CPU') for d in pr.devices]; sc_.cycles.device = 'GPU'
    except Exception: pass
    sc_.cycles.samples = spp; sc_.cycles.use_denoising = True; w = bpy.data.worlds.new('w'); sc_.world = w; w.use_nodes = True; nt = w.node_tree; bgn = nt.nodes['Background']; gr = nt.nodes.new('ShaderNodeTexGradient'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, math.radians(90), 0); rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = srgb(bg[0]); rp.color_ramp.elements[1].color = srgb(bg[1]); rp.color_ramp.elements[0].position = .3; rp.color_ramp.elements[1].position = .75; nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], gr.inputs[0]); nt.links.new(gr.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], bgn.inputs[0]); bgn.inputs[1].default_value = .55
    D = (Vector(cam)-Vector(look)).length; ls = []; tmp = []
    for loc, e, s, c in (((-.75, -.9, .75), 26, .7, (1, .95, .87)), ((.9, -.7, .15), 8, .9, (.85, .88, 1)), ((.85, .75, .70), 34, .35, (1, .72, .45)), ((-.9, .7, .55), 30, .35, (.55, .75, 1))):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e*D*D*key; l.size = s*D; l.color = c; o = bpy.data.objects.new('l', l); sc_.collection.objects.link(o); o.location = Vector(look)+Vector(loc)*D; o.rotation_euler = (Vector(look)-o.location).to_track_quat('-Z', 'Y').to_euler(); ls.append(o)
    if floor:
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=floor); me = bpy.data.meshes.new('floor'); bm.to_mesh(me); bm.free(); fo = link(me, 'floor', 'Sand'); tmp.append(fo)
    c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_start = .01; co = bpy.data.objects.new('c', c); sc_.collection.objects.link(co); co.location = cam; co.rotation_euler = (Vector(look)-Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc_.camera = co
    sc_.render.resolution_x, sc_.render.resolution_y = size; sc_.render.resolution_percentage = 100; sc_.render.film_transparent = transparent; sc_.view_settings.view_transform = 'Khronos PBR Neutral'; sc_.view_settings.look = 'None'; sc_.render.image_settings.file_format = 'PNG'; sc_.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'; sc_.render.filepath = path; bpy.ops.render.render(write_still=True)
    for o in ls+[co]+tmp: bpy.data.objects.remove(o)
def orbit(look, d, az, el):
    a, e = math.radians(az), math.radians(el); return tuple(Vector(look)+Vector((-math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))*d)
def fullbody(rig, H, path=None, spp=48, views=((-28, 6), (0, 4), (-90, 2), (160, 6))):
    """Preview sheet: several views side by side on a sand floor (catches floating or clipping parts)."""
    path = path or os.path.join(PREV, rig.id+'.png'); look = (0, 0, H*.5); d = H*2.55+1.0; tiles = []
    for i, (az, el) in enumerate(views):
        p = os.path.join(PREV, f'_{rig.id}_{i}.png'); studio(p, orbit(look, d, az, el), look, 70, (560, 880), spp, transparent=False, floor=60); tiles.append(p)
    combine(tiles, path, cols=len(tiles))
    for p in tiles: os.remove(p)
def combine(files, out, cols=2):
    ims = [bpy.data.images.load(f) for f in files]; w, h = ims[0].size; rows = (len(ims)+cols-1)//cols; A = np.zeros((rows*h, cols*w, 4), np.float32)
    for i, im in enumerate(ims):
        px = np.array(im.pixels[:], np.float32).reshape(h, w, 4); r, c = i//cols, i % cols; A[(rows-1-r)*h:(rows-r)*h, c*w:(c+1)*w] = px
    o = bpy.data.images.new('sheet', cols*w, rows*h, alpha=True); o.pixels = A.ravel().tolist(); o.filepath_raw = out; o.file_format = 'PNG'; o.save()
    for im in ims: bpy.data.images.remove(im)
    bpy.data.images.remove(o)

MOOD_NAMES = ('neutral', 'happy', 'angry', 'sad', 'surprised', 'thinking')
def portrait(rig, mood, look, cam_az=-24, cam_el=4, d=2.05, lens=85, spp=96, size=1024):
    tweak_materials(); cam = orbit(look, d, cam_az, cam_el); studio(os.path.join(UI, f'{rig.id}_{mood}.png'), cam, look, lens, (size, size), spp)

# ---------- shared clothing / prop helpers ----------
def poly2d(pts, axis=1, front=None):
    """Signed distance to a polygon drawn in the XZ plane (extruded along Y). front=-1 keeps only y<0."""
    Q = A3(pts)
    def f(P):
        x, z = P[:, 0], P[:, 2]; d = np.full(len(P), 1e9); inside = np.zeros(len(P), bool)
        for (ax, az), (bx, bz) in zip(Q, np.roll(Q, -1, 0)):
            ex, ez = bx-ax, bz-az; t = np.clip(((x-ax)*ex+(z-az)*ez)/(ex*ex+ez*ez+1e-12), 0, 1); d = np.minimum(d, np.hypot(x-ax-t*ex, z-az-t*ez))
            c = ((az > z) != (bz > z)) & (x < (bx-ax)*(z-az)/(bz-az+1e-12)+ax); inside ^= c
        d = np.where(inside, -d, d)
        if front: d = np.maximum(d, P[:, 1]*(-front) if front > 0 else P[:, 1])
        return d
    return f
def slab(T, region, t=.010, k=.003):
    """A raised panel lying on surface T inside region (lapels, pockets, straps)."""
    return both(grow(T, t), region, k)
def stud(f, p, r, m, h=.5, n=10, off=0., dirn=(0, 1, 0), prof=None, name='stud'):
    """A dome (button/rivet) sitting on surface f, found by shooting p along dirn."""
    q = hit(f, [p], dirn)[0]; g = grad(f, A3([tuple(q)]))[0]; g /= np.linalg.norm(g); q = A3(q)+g*off
    prof = prof or [(r, -r*.3), (r, r*.15), (r*.92, r*h*.8), (r*.55, r*h), (0, r*h*1.05)]
    return put(lathe(name, prof, m, n=n, angle=50), frame(tuple(q), tuple(g)))
def shoe(name, A, toe, m, sole_m, s=1.0, w=.075, L=.13, h=.075, toe_r=None):
    """Chunky rounded boot: ankle A (world), toe direction toe (XY). Returns (shoe, sole) sculpted in world space."""
    d = Vector((toe[0], toe[1], 0)).normalized(); M = basis(A, d.cross(Vector((0, 0, 1))), -d, (0, 0, 1)); M = basis(A, Vector((0, 0, 1)).cross(-d).normalized(), -d, (0, 0, 1))
    tr = toe_r or w*.95
    f = U(.04, ell((0, -.0, -A[2]+h*.95), (w*.95, w*.95, h*.85)), ell((0, -L*.55, -A[2]+h*.55), (tr, L*.55, h*.55)), cap((0, 0, -A[2]+h), (0, 0, .03), w*.85, w*.8))
    f = both(f, half((0, 0, -1), A[2]-.018), .006)
    so = both(U(.04, ell((0, .0, -A[2]+.02), (w*1.04, w*1.0, .05)), ell((0, -L*.58, -A[2]+.02), (tr*1.07, L*.6, .05))), both(half((0, 0, 1), -A[2]+.030), half((0, 0, -1), A[2]), .006), .008)
    lo, hi = box_of((-.2, -.3, -A[2]-.02), (.2, .15, .12), M)
    return sc(name, place(f, M), lo, hi, .0050, m, 520), sc(name+'_sole', place(so, M), lo, hi, .0050, sole_m, 180)
def knit(o, k=0.):
    return o

def centroid(o): v = o.data.vertices; return tuple(sum((p.co for p in v), Vector())/len(v))
def mouth_pivot(f, o):
    up0 = o.get('bulge', 0); lo0 = up0-o.get('open', .03); return tuple(hit(f, [(o.get('x', 0), -1.0, o['z']+(up0+lo0)/2)], (0, 1, 0))[0])
HEADS = ('Head', 'EyeL', 'EyeR', 'BrowL', 'BrowR', 'Mouth', 'Hat')
def scale_about(c, k): return Matrix.Translation(c) @ Matrix.Diagonal((k, k, k, 1)) @ Matrix.Translation(-Vector(c))
def face_rig(r, face, mouth_f=None, parent='Head', hx=None):
    """Eyes, brows and mouth pivots + meshes for a Face."""
    for k in 'LR': r.piv('Eye'+k, parent, face.E[k]); r.add('Eye'+k, face.eye_mesh(k))
    for k, o in face.brows().items(): r.piv(k, parent, centroid(o)); r.add(k, o)
    mf = mouth_f or face.base; r.piv('Mouth', parent, mouth_pivot(mf, face.mo)); r.add('Mouth', mouth(mf, face.mo))
    r.add(parent, face.skin_mesh(), 'Head_Skin')
def apply_mood(r, face, m, mouth_f=None, hx=None):
    """Pose a built rig for a portrait: re-sculpt lids, re-aim eyes, swap the mouth, then pose brows, head and arms."""
    X = lambda o: (o.data.transform(hx) if hx else None) or o
    r.rest_pose(); lid = m.get('lid', face.eye.get('lid', (36, 0, -64))); L = {'L': m.get('lidL', lid), 'R': m.get('lidR', lid)}
    r.swap('Head_Skin', X(join(face.skin_mesh(L), 'sk')))
    for k in 'LR': r.swap('Eye'+k+'_Mesh', X(face.eye_mesh(k, m.get('look', (0, 0)), m.get('pupil', 1.0))), ao=.04)
    mo = dict(face.mo); mo.update(m.get('mouth', {})); r.swap('Mouth_Mesh', X(mouth(mouth_f or face.base, mo, 'mm')))
    if m.get('extra'): m['extra'](r)
    r.rest_pose()
    for (dz, roll), k, s in zip(m.get('brow', ((0, 0), (0, 0))), 'LR', (1, -1)):
        r.E['Brow'+k].location.z += dz; r.rot('Brow'+k, (0, s*roll, 0))
    if m.get('eyes'): [setattr(r.E['Eye'+k], 'scale', (m['eyes'],)*3) for k in 'LR']
    for n, a in m.get('rot', {}).items(): r.rot(n, a)
    r.rot('Head', m.get('head', (0, 0, 0))); bpy.context.view_layer.update()
    if m.get('pose'): m['pose'](r)
    bpy.context.view_layer.update()
def run(cid, build, H, face, moods, look, mouth_f=None, hx=None, d=2.2, az=-24, el=4):
    V = os.environ.get('VIEW', ''); reset(); r = build()
    if not V: r.export()
    if V in ('', 'prev'): r.rest_pose(); fullbody(r, H)
    if V == 'prev' or os.environ.get('NOPORT'): return r
    only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else MOOD_NAMES
    global QUALITY; QUALITY = 1.6      # portraits re-sculpt the face denser than the game mesh
    for k in only:
        apply_mood(r, face, moods[k], mouth_f, hx); portrait(r, k, look, d=d, cam_az=az, cam_el=el, spp=96 if not V else 32, size=1024 if not V else 512)
    if not V: roundtrip(cid)
    return r

# ---------- standard humanoid ----------
def arm_joints(S, up_len, fore_len, ang=17, s=1, fwd=.075, out=.05):
    S = A3(S); E = S+A3((s*up_len*math.sin(math.radians(ang)), .01, -up_len*math.cos(math.radians(ang)))); W = E+A3((s*out, -fwd, -math.sqrt(max(fore_len**2-out**2-fwd**2, .01)))); return S, E, W
def skeleton(r, hips, torso, neck, head, arms, legs):
    """arms = {side: (S, E, W)}, legs = {side: (hip, ankle)}; side +1 = L (+X)."""
    r.piv('Root', None, (0, 0, 0)); r.piv('Hips', 'Root', hips); r.piv('Torso', 'Hips', torso); r.piv('Neck', 'Torso', neck); r.piv('Head', 'Neck', head)
    for s, k in ((1, 'L'), (-1, 'R')):
        S, E, W = arms[s]; r.piv('Arm'+k, 'Torso', S); r.piv('Forearm'+k, 'Arm'+k, E); r.piv('Hand'+k, 'Forearm'+k, W)
        hp, an = legs[s]; r.piv('Leg'+k, 'Hips', hp); r.piv('Foot'+k, 'Leg'+k, an)
def std_arm(s, S, E, W, upper_m, fore_m, hand_m, ru=(.064, .057), rf=(.057, .050), hs=1.0, curl=(.42, .52, .60), thumb=.30, spread=.4, tris=(480, 460), cuff=None, hand_kw=None, bulge=0.):
    P = {'Arm': [capsule('upper', tuple(S), tuple(E), ru[0], ru[1], upper_m)], 'Forearm': [capsule('fore', tuple(E), tuple(A3(W)+(A3(W)-A3(E))*.04), rf[0], rf[1], fore_m, bulge=bulge)]}
    if cuff: P['Forearm'].append(ringband(E, W, cuff.get('t', .9), cuff.get('r', rf[1]+.008), cuff.get('w', .035), cuff['m'], puff=cuff.get('puff', .004)))
    W = A3(W); E = A3(E); d = (W-E)/np.linalg.norm(W-E); M = hand_frame(W+d*.005, d, (s, .15, 0), s)
    h, _ = hand('hand', M, hand_m, s=hs, curl=curl, thumb=thumb, spread=spread, **(hand_kw or {})); P['Hand'] = [h]; return P
def std_leg(s, hip, ank, leg_m, shoe_m, sole_m, r=(.085, .068), shoe_kw=None, tris=420, top=None):
    hip, ank = A3(hip), A3(ank); a = hip if top is None else A3((hip[0], hip[1], top))
    L = [capsule('leg', tuple(a), tuple(ank+A3((0, 0, .02))), r[0], r[1], leg_m, .009, tris)]
    kw = dict(w=.070, L=.14, h=.085); kw.update(shoe_kw or {}); b, so = shoe('shoe', tuple(ank), (s*.12, -1), shoe_m, sole_m, **kw); return L, [b, so]
def add_limbs(r, arms, legs):
    for s, k in ((1, 'L'), (-1, 'R')):
        for kk, v in arms[s].items(): r.add(kk+k, v)
        r.add('Leg'+k, legs[s][0]); r.add('Foot'+k, legs[s][1])
def cross_arms(r, top='L', lift=0.):
    """Portrait pose: folded arms (forearms across the chest)."""
    for s, k in ((1, 'L'), (-1, 'R')):
        S = r.P['Arm'+k][1]; up = 1 if k == top else 0
        r.aim('Arm'+k, 'Forearm'+k, (s*.10, -.62-.12*up, -1), twist=-s*30); r.aim('Forearm'+k, 'Hand'+k, (-s*1, -.28-.10*up, .18+lift), twist=s*60)
def hands_on_hips(r):
    for s, k in ((1, 'L'), (-1, 'R')):
        r.aim('Arm'+k, 'Forearm'+k, (s*.9, .25, -.75)); r.aim('Forearm'+k, 'Hand'+k, (-s*.85, -.15, -.55), twist=s*40)
def chin_hand(r, k='R', reach=(0, -.10, 0)):
    s = 1 if k == 'L' else -1; r.aim('Arm'+k, 'Forearm'+k, (s*.25, -.55, -1)); r.aim('Forearm'+k, 'Hand'+k, (-s*.35, -.45, 1), twist=-s*80)
def dots(spacing, rad, off=(0, 0, 0)):
    """Polka-dot paint: a 3D lattice of spheres cut by the surface."""
    o = A3(off); return lambda P: rad-nrm(((P-o)/spacing-np.round((P-o)/spacing))*spacing)

def bake_ao(objs, dist=.35, rays=40, strength=1.0, ground=None, others=None, blur=3):
    """common.bake_ao plus a few rounds of neighbour smoothing, so sparse long triangles don't streak."""
    common.bake_ao(objs, dist, rays, strength, ground, others)
    for o in objs:
        me = o.data; att = me.color_attributes.get('Col')
        if not att or not blur: continue
        nv = len(me.vertices); val = np.zeros(nv); cnt = np.zeros(nv); L = np.array([lp.vertex_index for lp in me.loops], int); C = np.array([c.color_srgb[:] for c in att.data])
        np.add.at(val, L, C[:, 0]); np.add.at(cnt, L, 1); v = val/np.maximum(cnt, 1); E = np.array([e.vertices[:] for e in me.edges], int).reshape(-1, 2)
        for _ in range(blur):
            s = np.zeros(nv); d = np.zeros(nv); np.add.at(s, E[:, 0], v[E[:, 1]]); np.add.at(s, E[:, 1], v[E[:, 0]]); np.add.at(d, E[:, 0], 1); np.add.at(d, E[:, 1], 1); v = v*.5+.5*s/np.maximum(d, 1)
        C[:, 0] = v[L]; att.data.foreach_set('color_srgb', C.ravel().tolist()) if hasattr(att.data, 'foreach_set') else None
def reach(r, k, target, pole=(1, -.3, -1), twist=0, ftwist=0):
    """Two-bone IK in world space: put wrist k at target, elbow bending towards pole."""
    bpy.context.view_layer.update(); r.E['Arm'+k].rotation_quaternion = (1, 0, 0, 0); r.E['Forearm'+k].rotation_quaternion = (1, 0, 0, 0); bpy.context.view_layer.update()
    S = r.E['Arm'+k].matrix_world.translation.copy(); a = (r.P['Forearm'+k][1]-r.P['Arm'+k][1]).length; b = (r.P['Hand'+k][1]-r.P['Forearm'+k][1]).length
    T = Vector(target); d = T-S; L = min(d.length, a+b-1e-4); d.normalize(); ca = (a*a+L*L-b*b)/(2*a*L); ang = math.acos(max(-1, min(1, ca)))
    p = Vector(pole); p = (p-d*p.dot(d)).normalized(); Ej = S+(d*math.cos(ang)+p*math.sin(ang))*a
    r.aim('Arm'+k, 'Forearm'+k, Ej-S, twist); r.aim('Forearm'+k, 'Hand'+k, T-Ej, ftwist)
def chin_hand(r, k='R', chin=None, off=(0, -.05, -.125), pole=None, ftwist=0):
    s = 1 if k == 'L' else -1; bpy.context.view_layer.update(); M = r.E['Mouth'].matrix_world.translation.copy() if chin is None else Vector(chin)
    reach(r, k, M+Vector((s*off[0], off[1], off[2])), pole or (s*1, -.6, -1.2), ftwist=ftwist)
