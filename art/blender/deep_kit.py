"""Shared helpers for the underground set pieces (deep_*.py). Built on common.py; adds the Deep_ palette, procedural rocks,
noise-driven per-face material patches, auto-framed previews and a one-call finish (AO bake -> FBX -> preview).
Run any deep script with ONLY=name1,name2 to build a subset."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from common import *
from mathutils import noise

PREV = os.path.join(ROOT, 'art', 'previews', 'Deep')
ONLY = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None
def want(n): return ONLY is None or n in ONLY

PALETTE.update({
    # fossil reef
    'Deep_Bone': ('#EFE2C6', .0, .38, 0), 'Deep_BoneDark': ('#B99D74', .0, .30, 0), 'Deep_Limestone': ('#E2D0A8', .0, .28, 0),
    'Deep_LimestoneDark': ('#B49B74', .0, .24, 0), 'Deep_Ammonite': ('#EDB271', .0, .55, 0), 'Deep_AmmoniteDark': ('#9A6436', .0, .45, 0),
    'Deep_Nacre': ('#F3E4F0', .2, .88, 0),
    # basalt vents
    'Deep_Basalt': ('#24212A', .0, .42, 0), 'Deep_BasaltTop': ('#3A3540', .0, .30, 0), 'Deep_LavaCrust': ('#33211E', .0, .30, 0),
    'Deep_Glow_LavaHot': ('#FFC04D', .0, .50, 8),
    # glowmoss caverns
    'Deep_CaveRock': ('#2C5A62', .0, .34, 0), 'Deep_CaveRockDark': ('#183A44', .0, .30, 0), 'Deep_ShroomStem': ('#D6E6EE', .0, .45, 0),
    'Deep_ShroomGill': ('#4A5A9A', .0, .40, 0), 'Deep_Glow_Cap': ('#3FD2FF', .0, .60, 1.4), 'Deep_Glow_CapPink': ('#FF6FCF', .0, .60, 1.4),
    'Deep_Glow_Spot': ('#E6FFF6', .0, .50, 6), 'Deep_Moss': ('#2E9A62', .0, .20, 0),
    # sunken fleet
    'Deep_WreckWood': ('#5A4030', .0, .30, 0), 'Deep_WreckWoodLight': ('#7E5E42', .0, .28, 0), 'Deep_WreckWoodDark': ('#33241B', .0, .30, 0),
    'Deep_Barnacle': ('#D8D2C2', .0, .30, 0), 'Deep_Algae': ('#2F6A4E', .0, .40, 0), 'Deep_RustIron': ('#4E3A34', .7, .35, 0),
    'Deep_Rust': ('#9A5232', .3, .25, 0), 'Deep_Slate': ('#2C3340', .0, .72, 0), 'Deep_Silt': ('#363B44', .0, .30, 0),
    # crystal hollow
    'Deep_CrystalRock': ('#3A2858', .0, .40, 0), 'Deep_CrystalRockLight': ('#6A4E90', .0, .40, 0), 'Deep_Agate_A': ('#F2EAF8', .0, .80, 0),
    'Deep_Agate_B': ('#B9A0E0', .0, .80, 0), 'Deep_Agate_C': ('#6E4AB0', .0, .80, 0), 'Deep_Glow_Crystal': ('#C6B0FF', .1, .95, 3),
    # old machine
    'Deep_Verdigris': ('#4FA88E', .25, .40, 0), 'Deep_VerdigrisLight': ('#8FD2B6', .1, .30, 0), 'Deep_Bronze': ('#B07A3C', 1., .62, 0),
    'Deep_BronzeDark': ('#6A4626', 1., .50, 0), 'Deep_MachineRock': ('#2E5A50', .0, .32, 0), 'Deep_Glow_Steam': ('#FFC864', .0, .50, 4),
    # heartstone
    'Deep_HeartRock': ('#E9A9BE', .1, .80, 0), 'Deep_HeartRockDark': ('#B0587E', .1, .70, 0), 'Deep_HeartFlesh': ('#F07AA2', .0, .70, 0),
    'Deep_HeartCoral': ('#FF9AAE', .0, .62, 0), 'Deep_Glow_Heart': ('#FF5FA2', .0, .50, 5), 'Deep_Glow_Pearl': ('#FFE6F2', .2, .95, 4),
    # gates and shared (the seals' floors are light on purpose: in a lamp's light at that depth basalt and cast iron read as a hole)
    'Deep_EmberStone': ('#8A7570', .0, .30, 0), 'Deep_EmberStoneDark': ('#6B5957', .0, .30, 0),
    'Deep_VioletStone': ('#9682C2', .0, .40, 0), 'Deep_VioletStoneDark': ('#7863A8', .0, .40, 0),
    'Deep_MintStone': ('#79AC9B', .0, .34, 0), 'Deep_MintStoneDark': ('#5C8B7D', .0, .34, 0),
    'Deep_Glow_Amber': ('#FFB347', .0, .50, 5), 'Deep_Glow_Ember': ('#FF6A1F', .0, .50, 6), 'Deep_Glow_Violet': ('#B08CFF', .0, .50, 5),
    'Deep_Glow_Mint': ('#5CF2B8', .0, .50, 5), 'Deep_Rubble': ('#8C7C6C', .0, .28, 0), 'Deep_RubbleDark': ('#5C5048', .0, .26, 0),
    'Deep_Root': ('#7A5634', .0, .26, 0), 'Deep_RootLight': ('#B08A5E', .0, .24, 0), 'Deep_Stalac': ('#9A8E86', .0, .45, 0),
    'Deep_StalacTip': ('#D8CEC4', .0, .60, 0),
})

# ------------------------------------------------------------------ geometry helpers
def fbm3(p, oct=3, seed=0):
    return noise.fractal(Vector(p) + Vector((seed*13.1, seed*7.7, seed*3.3)), 1.0, 2.0, oct, noise_basis='PERLIN_ORIGINAL')

def raw(V, F, m, name='p', ang=40):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    o = link(me, name, m); return smooth(o, ang)

def rock_hull(name, size, m, seed=0, n=22, bev=.04, loc=(0, 0, 0), rot=(0, 0, 0), flat=False):
    """Chunky convex rock from a hull of random points, softly bevelled. size = full extents."""
    rng = random.Random(seed); bm = bmesh.new()
    for i in range(n):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()*rng.uniform(.75, 1.0)
        bm.verts.new((v.x*size[0]/2, v.y*size[1]/2, (max(v.z, -.35) if flat else v.z)*size[2]/2))
    bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts, edges=bm.edges)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m)
    if bev: bevel(o, bev, 2, 25)
    xform(o, loc, rot); return smooth(o, 35)

def rock_blob(name, size, m, seed=0, sub=3, planes=12, nz=.10, nf=1.6, loc=(0, 0, 0), rot=(0, 0, 0), cut=None, ang=50):
    """Faceted boulder: an icosphere clipped by random planes (crisp facets) plus low noise. cut: clip z below this (local, -1..1)."""
    rng = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    P = [(Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized(), rng.uniform(.78, .97)) for _ in range(planes)]
    for v in bm.verts:
        d = v.co.normalized(); r = 1.0
        for n, off in P:
            k = d.dot(n)
            if k > 1e-3: r = min(r, off/k)
        r *= 1 + nz*fbm3(d*nf, 3, seed)
        v.co = d*r
        if cut is not None and v.co.z < cut: v.co.z = cut
        v.co = Vector((v.co.x*size[0]/2, v.co.y*size[1]/2, v.co.z*size[2]/2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m); xform(o, loc, rot); return smooth(o, ang)

def displace(o, amt, freq=1.0, seed=0, oct=3, axis=None):
    for v in o.data.vertices:
        n = v.normal if axis is None else Vector(axis)
        v.co += n*amt*fbm3(v.co*freq, oct, seed)
    o.data.update(); return o

def face_mats(o, mats, fn, only=None):
    """Assign materials per face: fn(centre, normal) -> index into mats (None keeps it). only: restrict to faces that
    currently use one of these material names. Used for verdigris / algae / moss patches."""
    names = [s.material.name if s.material else '' for s in o.material_slots]
    for mname in mats:
        if mname not in [s.material.name for s in o.material_slots if s.material]: o.data.materials.append(mat(mname))
    idx = {s.material.name: i for i, s in enumerate(o.material_slots) if s.material}
    for p in o.data.polygons:
        if only and (p.material_index >= len(names) or names[p.material_index] not in only): continue
        k = fn(o.matrix_world @ p.center, p.normal)
        if k is not None: p.material_index = idx[mats[k]]
    return o

def hexprism(name, r, h, m, top=None, tilt=(0, 0), loc=(0, 0, 0), rot=(0, 0, 0), bv=.03, n=6):
    """Column with a tilted top cap (separate top material)."""
    bm = bmesh.new(); bot = []; tp = []
    for i in range(n):
        a = 2*math.pi*i/n; x, y = r*math.cos(a), r*math.sin(a); bot.append(bm.verts.new((x, y, 0)))
        tp.append(bm.verts.new((x, y, h + x*tilt[0] + y*tilt[1])))
    bm.faces.new(bot[::-1]); ft = bm.faces.new(tp)
    for i in range(n): j = (i+1) % n; bm.faces.new((bot[i], bot[j], tp[j], tp[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m)
    if top: o.data.materials.append(mat(top)); o.data.polygons[1].material_index = 1
    if bv: bevel(o, bv, 2, 30)
    xform(o, loc, rot); return smooth(o, 35)

def crystal(name, r, h, m, tip=.35, loc=(0, 0, 0), dirv=(0, 0, 1), spin=0, n=6, bv=.0):
    """Hexagonal crystal with a pyramidal termination, growing along dirv from loc."""
    bm = bmesh.new(); rng = []; top = []
    for i in range(n):
        a = 2*math.pi*i/n + spin; rr = r*(1 + .12*math.sin(i*2.7 + spin*3))
        rng.append(bm.verts.new((rr*math.cos(a), rr*math.sin(a), 0))); top.append(bm.verts.new((rr*.92*math.cos(a), rr*.92*math.sin(a), h*(1-tip))))
    apex = bm.verts.new((r*.08, 0, h)); bm.faces.new(rng[::-1])
    for i in range(n):
        j = (i+1) % n; bm.faces.new((rng[i], rng[j], top[j], top[i])); bm.faces.new((top[i], top[j], apex))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m)
    q = Vector((0, 0, 1)).rotation_difference(Vector(dirv).normalized())
    o.data.transform(Matrix.Translation(loc) @ q.to_matrix().to_4x4()); o.data.update()
    for p in o.data.polygons: p.use_smooth = False
    return o

def place_on(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)): return xform(o, loc, rot, scale)

def bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

def to_base(objs, z0=None):
    """Move everything so the bounding-box base centre sits at the origin (z0 overrides the base height)."""
    lo, hi = bounds(objs); off = Vector((-(lo.x+hi.x)/2, -(lo.y+hi.y)/2, -(lo.z if z0 is None else z0)))
    for o in objs:
        if o.parent: continue
        if o.type == 'MESH' and not o.children: o.data.transform(Matrix.Translation(off)); o.data.update()
        else: o.location += off
    return objs

def tri_count(objs): return sum(len(p.vertices)-2 for o in objs if o.type == 'MESH' for p in o.data.polygons)

def show(name, objs, cam_dir=(1.6, -2.2, 1.1), fill=.84, bg='#2B2633', suffix='', look_z=None, **kw):
    """Auto-framed preview: fits the 8 bbox corners inside a 50 mm / 900x700 frame with a margin."""
    lo, hi = bounds(objs); c = (lo+hi)/2
    if look_z is not None: c.z = look_z
    d = Vector(cam_dir).normalized(); right = d.cross(Vector((0, 0, 1))).normalized(); up = right.cross(d).normalized()
    tx, ty = 18/50*.86, 18/50*700/900*.86; need = 0
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                q = Vector((x, y, z)) - c; need = max(need, q.dot(d) + abs(q.dot(right))/tx, q.dot(d) + abs(q.dot(up))/ty)
    preview(os.path.join(PREV, name + suffix + '.png'), cam=tuple(c + d*need*fill), look=tuple(c), bg=bg, **kw)

def finish(name, objs, ao=(.6, 24), ground=None, prev=True, **pkw):
    meshes = [o for o in objs if o.type == 'MESH']
    bake_ao(meshes, ao[0], ao[1], ground=ground)
    export(name, objs, 'Deep')
    print(f'TRIS {name} {tri_count(meshes)}')
    if prev: show(name, objs, **pkw)
    if os.environ.get('ALT_CAM'):   # ALT_CAM="x,y,z" renders an extra <name>_alt.png from another direction (scratch checks)
        pkw = dict(pkw); pkw['cam_dir'] = tuple(float(v) for v in os.environ['ALT_CAM'].split(',')); show(name, objs, suffix='_alt', **pkw)

def empty(name, loc=(0, 0, 0), parent=None, size=.3, kind='SPHERE'):
    e = bpy.data.objects.new(name, None); e.empty_display_type = kind; e.empty_display_size = size; e.location = loc
    bpy.context.scene.collection.objects.link(e)
    if parent: e.parent = parent
    return e

def origin_to(o, p):
    """Move an object's origin to world point p without moving its geometry."""
    p = Vector(p); o.data.transform(Matrix.Translation(-p)); o.data.update(); o.location = p; return o
