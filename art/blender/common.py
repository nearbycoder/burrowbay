"""Shared Blender toolkit for Burrowbay: hard-surface helpers, organic SDF-ish blobs,
vertex AO/wear baking, preview renders and Unity FBX export. Units are metres, Z up, -Y is front."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MODELS = os.path.join(ROOT, 'game', 'Assets', 'Art', 'Models')

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c) + (1.0,)

# name: (hex, metallic, smoothness, emission)
PALETTE = {
    'Enamel_Coral':  ('#E4483A', .0, .72, 0), 'Enamel_CoralDark': ('#8E2230', .0, .62, 0),
    'Enamel_Cream':  ('#F4E4C1', .0, .66, 0), 'Enamel_Teal': ('#14707A', .0, .70, 0), 'Enamel_TealDark': ('#0C3C4A', .0, .62, 0),
    'Enamel_Plum':   ('#3A2148', .0, .62, 0), 'Enamel_Mustard': ('#F2AE22', .0, .68, 0),
    'Brass':         ('#E8A83A', 1., .74, 0), 'BrassDark': ('#8A5A22', 1., .58, 0), 'Gold': ('#FFC23D', 1., .86, 0),
    'Steel':         ('#B9BDC6', 1., .70, 0), 'SteelDark': ('#4A4C58', 1., .55, 0), 'Iron': ('#26242E', .8, .45, 0),
    'Rubber':        ('#17151C', .0, .34, 0), 'Leather': ('#231F2A', .0, .46, 0), 'LeatherTan': ('#B5703A', .0, .42, 0),
    'Glove':         ('#2A2633', .0, .50, 0), 'Knit_Dark': ('#20264A', .0, .12, 0), 'Knit_Cream': ('#F2E3C4', .0, .12, 0),
    'Wood':          ('#B8783E', .0, .40, 0), 'WoodDark': ('#5E3520', .0, .42, 0), 'Canvas': ('#C9A36A', .0, .14, 0),
    'Glass':         ('#BFEBDD', .0, .95, 0), 'Glow_Warm': ('#FFD58A', .0, .5, 6), 'Glow_Mint': ('#5CF2A4', .0, .5, 5), 'Glow_Coral': ('#FF5A4E', .0, .5, 5), 'Glow_Blue': ('#7FD8FF', .0, .5, 5),
    'Fur_Grey':      ('#8C8894', .0, .18, 0), 'Fur_Light': ('#E6DFD8', .0, .18, 0), 'Fur_Dark': ('#2B2630', .0, .20, 0), 'Skin_Nose': ('#1B171D', .0, .72, 0),
    'Eye_White':     ('#FFFFFF', .0, .88, 0), 'Eye_Pupil': ('#120E16', .0, .92, 0), 'Pink': ('#F08FA0', .0, .6, 0),
    'Stone_Wall':    ('#A58593', .0, .30, 0), 'Stone_Dark': ('#715A6B', .0, .30, 0), 'Stone_Floor': ('#B79C8A', .0, .42, 0), 'Lobby_Floor': ('#B08E80', .0, .52, 0), 'Lobby_Trim': ('#80606F', .0, .58, 0),
    'Paper':         ('#F6EFDD', .0, .25, 0), 'Velvet': ('#4B1E52', .0, .10, 0), 'Money': ('#4FB548', .0, .3, 0),
    # second-pass materials
    'Marble_Cream':  ('#EADFCB', .0, .74, 0), 'Marble_Green': ('#1F5A4A', .0, .84, 0), 'Marble_Black': ('#1E1826', .0, .90, 0), 'Plaster': ('#D9BFA6', .0, .22, 0), 'Stone_Warm': ('#C79C7E', .0, .30, 0),
    'Wood_Walnut':   ('#6E3F24', .0, .52, 0), 'Wood_Oak': ('#C98F4C', .0, .46, 0), 'Wood_Gloss': ('#7A2E1E', .0, .80, 0), 'Cork': ('#B98652', .0, .14, 0), 'Cardboard': ('#C79A63', .0, .18, 0), 'Tape': ('#E9D9A8', .0, .55, 0),
    'Copper':        ('#D97A4A', 1., .72, 0), 'Chrome': ('#E6EAF2', 1., .92, 0), 'Gunmetal': ('#3B3E4C', 1., .66, 0), 'Bronze': ('#A8743A', 1., .62, 0), 'Iron_Cast': ('#34313D', .9, .40, 0),
    'Plastic_Black': ('#1E1C26', .0, .66, 0), 'Plastic_Red': ('#D8352F', .0, .74, 0), 'Plastic_White': ('#F3F0EA', .0, .70, 0), 'Plastic_Blue': ('#2F7BD8', .0, .72, 0), 'Plastic_Yellow': ('#F2A01C', .0, .70, 0), 'Hazard_Black': ('#211D28', .0, .56, 0),
    'Feather_Black': ('#1D2233', .0, .58, 0), 'Feather_Blue': ('#1F6FB8', .25, .74, 0), 'Feather_Teal': ('#16A08E', .25, .74, 0), 'Feather_White': ('#F4F1EA', .0, .34, 0), 'Beak': ('#F2A33A', .0, .62, 0),
    'Fur_Cream':     ('#F3E6D2', .0, .16, 0), 'Fur_Mid': ('#6F6A78', .0, .18, 0), 'Skin_Pink': ('#E98F95', .0, .40, 0), 'Tongue': ('#E5566B', .0, .62, 0), 'Tooth': ('#FFFBEF', .0, .80, 0), 'Iris_Amber': ('#E39A24', .0, .85, 0), 'Iris_Green': ('#3FB86A', .0, .85, 0),
    'Velvet_Red':    ('#8E1F35', .0, .12, 0), 'Velvet_Green': ('#1F5C48', .0, .12, 0), 'Fabric_Grey': ('#6D6A78', .0, .12, 0), 'Rope': ('#D3AE74', .0, .18, 0), 'Tweed': ('#8C6A4A', .0, .10, 0),
    'Leaf':          ('#3E9A4B', .0, .42, 0), 'Leaf_Dark': ('#236A3F', .0, .42, 0), 'Terracotta': ('#C4633F', .0, .26, 0), 'Soil': ('#3A2A22', .0, .10, 0),
    'Gem_Red':       ('#F0304A', .1, .95, .35), 'Gem_Blue': ('#3AA7FF', .1, .95, .35), 'Gem_Green': ('#2FE08A', .1, .95, .35), 'Gem_Clear': ('#CFF3FF', .1, .97, .45), 'Screen_Dark': ('#101826', .0, .90, 0),
    'Glow_Amber':    ('#FFB13C', .0, .5, 6), 'Glow_Violet': ('#B58BFF', .0, .5, 5), 'Glow_White': ('#FFF4DC', .0, .5, 6), 'Paper_Old': ('#E6D3A8', .0, .16, 0), 'Ink': ('#2B2140', .0, .30, 0),
    # Burrowbay: beach, boardwalk and the deep
    'Sand':          ('#E9C98A', .0, .18, 0), 'Sand_Wet': ('#B9925A', .0, .40, 0), 'Boardwalk': ('#C9A57A', .0, .30, 0), 'Boardwalk_Grey': ('#9C9186', .0, .26, 0),
    'Paint_Seafoam': ('#7FD6C2', .0, .55, 0), 'Paint_Sky': ('#58B7E8', .0, .55, 0), 'Paint_Sunset': ('#FF8A4C', .0, .55, 0), 'Paint_Berry': ('#D8457A', .0, .55, 0),
    'Paint_Lemon':   ('#FFD84A', .0, .55, 0), 'Paint_White': ('#F7F3EA', .0, .50, 0), 'Paint_Navy': ('#24365E', .0, .55, 0), 'Paint_Mint': ('#B7F0D2', .0, .55, 0),
    'Awning_Red':    ('#E5484D', .0, .20, 0), 'Awning_Blue': ('#3E8EDE', .0, .20, 0), 'Shingle': ('#6E7F8F', .0, .30, 0), 'Thatch': ('#C9A15A', .0, .12, 0),
    'Palm_Bark':     ('#8A6A4A', .0, .20, 0), 'Palm_Leaf': ('#4FB35B', .0, .45, 0), 'Rock_Beach': ('#B8AFA4', .0, .28, 0), 'Rock_Dark': ('#5E5A60', .0, .30, 0),
    'Water_Sea':     ('#2FB4C8', .0, .95, 0), 'Shell_Pink': ('#F6C3B5', .0, .70, 0), 'Coral_Orange': ('#FF7F50', .0, .40, 0),
    'Clay':          ('#B5653F', .0, .25, 0), 'Loam': ('#6A4A35', .0, .20, 0), 'Basalt': ('#2E2B33', .0, .40, 0), 'Lava': ('#FF5A1F', .0, .50, 6),
    'Moss_Glow':     ('#5CFFB0', .0, .50, 3), 'Crystal_Blue': ('#6FD3FF', .1, .95, .6), 'Crystal_Violet': ('#B07CFF', .1, .95, .6), 'Ancient_Metal': ('#6F8A86', .9, .55, 0),
    'Heart_Pearl':   ('#FFE9F4', .2, .97, 1.2), 'Hull_Wood': ('#4A3526', .0, .30, 0), 'Sail': ('#E8DEC6', .0, .10, 0),
    'Skin_Light':    ('#F2C9A8', .0, .40, 0), 'Skin_Mid': ('#C98E64', .0, .40, 0), 'Skin_Deep': ('#7A4E35', .0, .40, 0), 'Skin_Olive': ('#D9A878', .0, .40, 0),
    'Hair_Brown':    ('#5A3A28', .0, .35, 0), 'Hair_Grey': ('#BDB8B3', .0, .35, 0), 'Hair_Red': ('#C2502C', .0, .35, 0), 'Hair_Black': ('#1E1A1C', .0, .40, 0), 'Hair_Blonde': ('#E2B866', .0, .35, 0),
    'Cloth_Denim':   ('#3C5A88', .0, .14, 0), 'Cloth_Khaki': ('#B9A06E', .0, .12, 0), 'Cloth_Yellow': ('#F5C33B', .0, .14, 0), 'Cloth_Red': ('#D9443C', .0, .14, 0),
    'Cloth_Green':   ('#4E9A5A', .0, .14, 0), 'Cloth_Navy': ('#26314F', .0, .14, 0), 'Cloth_White': ('#F1EDE4', .0, .14, 0), 'Cloth_Purple': ('#7A4FA0', .0, .14, 0),
}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    hx, metal, smooth, em = PALETTE[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    c = srgb(hx); b.inputs['Base Color'].default_value = c; m.diffuse_color = c
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = 1 - smooth
    if em: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = em
    if name == 'Glass': b.inputs['Alpha'].default_value = .25
    # preview AO multiply from vertex colour
    if name not in ('Glass',) and not em:
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vc.outputs['Color'], sep.inputs['Color'])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = .85; mix.inputs['A'].default_value = c
        nt.links.new(sep.outputs['Red'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    return m

def link(me, name, m=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m: o.data.materials.append(mat(m))
    return o
def active(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o

def apply_mods(o):
    active(o)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    return o
def bevel(o, w, seg=3, angle=35):
    b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle); b.harden_normals = False; b.miter_outer = 'MITER_ARC' if False else 'MITER_SHARP'
    return apply_mods(o)
def subsurf(o, lv=2):
    s = o.modifiers.new('s', 'SUBSURF'); s.levels = lv; s.render_levels = lv; return apply_mods(o)
def smooth(o, angle=40):
    active(o); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle)); return o

def xform(o, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1)):
    M = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    o.data.transform(M); o.data.update(); return o

def box(name, size, m, loc=(0,0,0), rot=(0,0,0), bv=.01, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m)
    if bv: bevel(o, min(bv, min(size)*.49), seg)
    xform(o, loc, rot); return smooth(o)

def cyl(name, r, h, m, loc=(0,0,0), rot=(0,0,0), bv=.005, seg=2, n=32, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m)
    if bv: bevel(o, bv, seg, 50)
    xform(o, loc, rot); return smooth(o)

def sphere(name, r, m, loc=(0,0,0), scale=(1,1,1), rot=(0,0,0), u=32, v=20):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m); xform(o, loc, rot, scale); return smooth(o, 180)

def torus(name, R, r, m, loc=(0,0,0), rot=(0,0,0), n=48, k=12, arc=1.0, scale=(1,1,1)):
    return lathe_ring(name, R, r, m, loc, rot, n, k, scale)
def lathe_ring(name, R, r, m, loc, rot, n, k, scale):
    bm = bmesh.new(); vs = []
    for i in range(n):
        a = 2*math.pi*i/n; ring = []
        for j in range(k):
            b = 2*math.pi*j/k; rr = R + r*math.cos(b); ring.append(bm.verts.new((rr*math.cos(a), rr*math.sin(a), r*math.sin(b))))
        vs.append(ring)
    for i in range(n):
        for j in range(k):
            bm.faces.new((vs[i][j], vs[(i+1)%n][j], vs[(i+1)%n][(j+1)%k], vs[i][(j+1)%k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m); xform(o, loc, rot, scale); return smooth(o, 180)

def lathe(name, profile, m, loc=(0,0,0), rot=(0,0,0), n=48, scale=(1,1,1), angle=40):
    """profile: [(radius, z), ...] revolved about Z."""
    bm = bmesh.new(); rings = []
    for r, z in profile:
        if r < 1e-5: rings.append([bm.verts.new((0, 0, z))])
        else: rings.append([bm.verts.new((r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i+1) % n
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
            else: bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m); xform(o, loc, rot, scale); return smooth(o, angle)

def tube(name, pts, r, m, n=12, closed=False, radii=None, smooth_pts=0):
    """Sweep a circle along a polyline (Catmull-Rom smoothed)."""
    P = [Vector(p) for p in pts]
    if smooth_pts:
        Q, R2 = [], []
        N = len(P)
        for i in range(N if closed else N-1):
            p0 = P[(i-1) % N] if closed or i > 0 else P[0]; p1 = P[i]; p2 = P[(i+1) % N]; p3 = P[(i+2) % N] if closed or i+2 < N else P[-1]
            for s in range(smooth_pts):
                t = s/smooth_pts
                Q.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
                if radii: R2.append(radii[i]*(1-t)+radii[(i+1) % N]*t)
        if not closed: Q.append(P[-1]); R2.append(radii[-1] if radii else 0)
        P = Q; radii = R2 if radii else None
    bm = bmesh.new(); rings = []; up = Vector((0, 0, 1)); prev = None
    for i, p in enumerate(P):
        a = P[(i-1) % len(P)] if closed or i > 0 else p; b = P[(i+1) % len(P)] if closed or i < len(P)-1 else p
        t = (b-a).normalized()
        if prev is None:
            ref = up if abs(t.z) < .95 else Vector((1, 0, 0)); x = t.cross(ref).normalized()
        else: x = (prev - t*prev.dot(t)).normalized()
        prev = x; y = t.cross(x); rr = radii[i] if radii else r
        rings.append([bm.verts.new(p + (x*math.cos(2*math.pi*k/n) + y*math.sin(2*math.pi*k/n))*rr) for k in range(n)])
    L = len(rings)
    for i in range(L if closed else L-1):
        for k in range(n): bm.faces.new((rings[i][k], rings[i][(k+1) % n], rings[(i+1) % L][(k+1) % n], rings[(i+1) % L][k]))
    if not closed: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return smooth(link(me, name, m), 50)

def prism(name, outline, depth, m, loc=(0,0,0), rot=(0,0,0), bv=.01, seg=3, holes=()):
    """Extrude a 2D outline (XZ plane) along Y. Holes supported through curve fill."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = depth/2
    for path in (outline, *holes):
        sp = cu.splines.new('POLY'); sp.points.add(len(path)-1); sp.use_cyclic_u = True
        for q, p in zip(sp.points, path): q.co = (p[0], p[1], 0, 1)
    tmp = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); bpy.data.objects.remove(tmp)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges); bm.to_mesh(me); bm.free()
    o = link(me, name, m); o.data.materials.clear(); o.data.materials.append(mat(m))
    me.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    if bv: bevel(o, bv, seg, 40)
    xform(o, loc, rot); return smooth(o)

def rrect(w, h, r, n=8, cx=0, cy=0):
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n+1):
            a = math.radians(a0 + 90*i/n); pts.append((cx+sx*(w/2-r)+r*math.cos(a), cy+sy*(h/2-r)+r*math.sin(a)))
    return pts

def boolean(o, cutter, op='DIFFERENCE', keep=False):
    md = o.modifiers.new('bo', 'BOOLEAN'); md.object = cutter; md.operation = op; md.solver = 'EXACT'; apply_mods(o)
    if not keep: bpy.data.objects.remove(cutter)
    return o

def blob(name, elems, m, res=.006, sub=0, sm=6, decimate=None):
    """Organic union. elems: ('cap', p0, p1, r0, r1) or ('ell', centre, (rx,ry,rz), rotDeg). Voxel-remeshed then relaxed."""
    parts = []
    for e in elems:
        if e[0] == 'cap':
            p0, p1, r0, r1 = Vector(e[1]), Vector(e[2]), e[3], e[4]; n = 10
            pts = [p0.lerp(p1, i/n) for i in range(n+1)]
            parts.append(tube('c', pts, r0, m, n=20, radii=[r0*(1-i/n)+r1*i/n for i in range(n+1)]))
            parts.append(sphere('s', r0, m, p0, u=20, v=12)); parts.append(sphere('s', r1, m, p1, u=20, v=12))
        else:
            parts.append(sphere('e', 1, m, e[1], e[2], e[3] if len(e) > 3 else (0, 0, 0), 32, 20))
    o = join(parts, name)
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = res; r.use_smooth_shade = True
    if sm:
        s = o.modifiers.new('sm', 'SMOOTH'); s.factor = .5; s.iterations = sm
    if decimate:
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = decimate
    apply_mods(o); return smooth(o, 180)

def join(objs, name):
    objs = [o for o in objs if o]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name
    # merge duplicate material slots
    active(o); bpy.ops.object.material_slot_remove_unused()
    return o

def mirror_copy(o, axis=0, name=None):
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
    s = [1, 1, 1]; s[axis] = -1; c.data.transform(Matrix.Diagonal((*s, 1))); c.data.flip_normals(); c.name = name or o.name+'_M'; return c
def dup(o, loc=(0,0,0), rot=(0,0,0), name=None, scale=(1,1,1)):
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); xform(c, loc, rot, scale); c.name = name or o.name; return c

def bake_ao(objs, dist=.35, rays=40, strength=1.0, ground=None, others=None):
    """Vertex colour: R = ambient occlusion, G = convex edge wear, B = per-part random."""
    random.seed(3); allv, allf = [], []
    for o in list(objs) + list(others or []):
        base = len(allv); M = o.matrix_world
        allv += [M @ v.co for v in o.data.vertices]; allf += [tuple(base+i for i in p.vertices) for p in o.data.polygons]
    if ground is not None:
        b = len(allv); allv += [Vector((-9, -9, ground)), Vector((9, -9, ground)), Vector((9, 9, ground)), Vector((-9, 9, ground))]; allf.append((b, b+1, b+2, b+3))
    tree = BVHTree.FromPolygons(allv, allf, epsilon=0)
    dirs = []
    for i in range(rays):
        z = (i+.5)/rays; a = i*2.399963; rr = math.sqrt(1-z*z); dirs.append(Vector((rr*math.cos(a), rr*math.sin(a), z)))
    for o in objs:
        me = o.data; M = o.matrix_world; N = M.to_3x3()
        while me.color_attributes: me.color_attributes.remove(me.color_attributes[0])
        att = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        conv = [0.0]*len(me.vertices); cnt = [0]*len(me.vertices)
        for e in me.edges:
            a, b = me.vertices[e.vertices[0]], me.vertices[e.vertices[1]]; d = (b.co-a.co)
            if d.length < 1e-7: continue
            d.normalize(); conv[a.index] -= a.normal.dot(d); conv[b.index] += b.normal.dot(d); cnt[a.index] += 1; cnt[b.index] += 1
        vals = []
        for v in me.vertices:
            n = (N @ v.normal).normalized(); p = M @ v.co + n*.0015; q = n.to_track_quat('Z', 'Y'); h = 0.0
            for d in dirs:
                hit = tree.ray_cast(p, q @ d, dist)
                if hit[0] is not None: h += 1 - hit[3]/dist*.8
            vals.append(max(0, 1-strength*h/rays))
        par = list(range(len(me.vertices)))
        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for e in me.edges: par[find(e.vertices[0])] = find(e.vertices[1])
        irnd = {}
        for lp in me.loops:
            i = lp.vertex_index; rnd = irnd.setdefault(find(i), random.random()); w = max(0, min(1, conv[i]/max(1, cnt[i])*1.6))
            att.data[lp.index].color_srgb = (vals[i], w, rnd, 1)

def uv_box(o, scale=1.0):
    """Cube-projected UVs in metres so tiling detail is consistent."""
    me = o.data
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    uv = me.uv_layers[0].data
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax] if ax != 2 else (c.x, c.y)
            uv[li].uv *= scale

def export(name, objs=None, sub='', anim=False):
    d = os.path.join(MODELS, sub); os.makedirs(d, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in (objs or bpy.context.scene.objects):
        if o.type in ('MESH', 'ARMATURE', 'EMPTY'): o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, name+'.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_ALL', object_types={'MESH', 'ARMATURE', 'EMPTY'},
        axis_forward='-Z', axis_up='Y', bake_space_transform=not anim, use_mesh_modifiers=True, mesh_smooth_type='OFF', colors_type='SRGB', add_leaf_bones=False, bake_anim=anim, use_tspace=False)
    write_palette(name, objs, sub)
    tris = sum(len(p.vertices)-2 for o in (objs or bpy.context.scene.objects) if o.type == 'MESH' for p in o.data.polygons)
    print(f'EXPORTED {name} tris={tris}')

def preview(path, cam=(1.6, -2.2, 1.4), look=(0, 0, .5), lens=50, size=(900, 700), bg='#5C4658', engine='BLENDER_EEVEE', transparent=False, key=1.0):
    sc = bpy.context.scene; sc.render.engine = engine
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = srgb(bg); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    dist = (Vector(cam)-Vector(look)).length
    def area(loc, e, s, c):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e*dist*dist*key; l.size = s*dist; l.color = c; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o)
        o.location = Vector(look)+Vector(loc)*dist; o.rotation_euler = (Vector(look)-o.location).to_track_quat('-Z', 'Y').to_euler(); return o
    ls = [area((-.7, -.6, 1.0), 26, .6, (1, .93, .82)), area((1.0, -.2, .5), 12, .6, (.75, .85, 1)), area((.2, 1.0, .9), 24, .4, (1, .8, .75))]
    c = bpy.data.cameras.new('c'); c.lens = lens; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); co.location = cam
    co.rotation_euler = (Vector(look)-Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
    c.clip_start = .005
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100; sc.render.film_transparent = transparent
    sc.view_settings.view_transform = 'AgX' if not transparent else 'Standard'; sc.view_settings.look = 'AgX - Medium High Contrast' if not transparent else 'None'
    sc.render.filepath = path; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)
    for o in ls+[co]: bpy.data.objects.remove(o)


PALETTE_DIR = os.path.join(ROOT, 'game', 'Assets', 'Art', 'Palette')
def write_palette(name, objs=None, sub=''):
    """Each exported model writes the materials it uses to Art/Palette/<sub>_<name>.json. Unity merges every fragment
    into one BB/Prop material per name, so scripts can add their own entries to PALETTE without touching this file."""
    import json
    used = sorted({s.material.name.split('.')[0] for o in (objs or bpy.context.scene.objects) if o.type == 'MESH'
                   for s in o.material_slots if s.material})
    items = [dict(name=n, hex=PALETTE[n][0], metal=PALETTE[n][1], smooth=PALETTE[n][2], emit=PALETTE[n][3]) for n in used if n in PALETTE]
    os.makedirs(PALETTE_DIR, exist_ok=True)
    with open(os.path.join(PALETTE_DIR, (sub.replace('/', '_') + '_' if sub else '') + name + '.json'), 'w') as f:
        json.dump(dict(items=items), f, indent=1)
