"""Relic construction kit for Burrowbay, on top of common.py.

Each set script (relic_<set>.py) registers builders with @relic('<id>'); a builder returns a list of mesh objects
sized in metres (front faces -Y, Z up). run() then, per relic: joins the parts, moves the pivot to the bounding-box
centre, bakes vertex AO, exports game/Assets/Art/Models/Relics/relic_<id>.fbx, renders a transparent 512x512 icon plus
a navy silhouette into game/Assets/Resources/Icons/, and finally a per-set contact sheet into art/previews/Relics/.

  blender -b --factory-startup -P art/blender/relic_beachcomber.py            # whole set
  ONLY=duck_admiral,sand_pail blender -b --factory-startup -P art/blender/relic_beachcomber.py
  NOICON=1 ...   # export only
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import common
from mathutils import noise
import numpy as np

ICONS = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Icons')
PREVIEWS = os.path.join(ROOT, 'art', 'previews', 'Relics')
FONT = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Fonts', 'LilitaOne.ttf')
SIL = '#24365E'

common.PALETTE.update({
    # beachcomber
    'Relic_BottleGlass': ('#2FAE7E', .0, .92, 0), 'Relic_PaperInGlass': ('#D9E7A6', .0, .6, 0), 'Relic_GlassHi': ('#B9F2D6', .0, .95, 0), 'Relic_DuckYellow': ('#FFCE2E', .0, .74, 0), 'Relic_FlipflopPink': ('#FF6FA0', .0, .45, 0),
    'Relic_FlipflopSole': ('#2FC2C8', .0, .40, 0), 'Relic_PailBlue': ('#2F8FE8', .0, .70, 0), 'Relic_ShadesFrame': ('#FF4FA8', .0, .80, 0), 'Relic_Lens': ('#1E2A4A', .3, .95, 0), 'Relic_LensGlint': ('#8FD0FF', .0, .9, 0),
    # clayfolk
    'Relic_ClayPale': ('#E0A070', .0, .22, 0), 'Relic_ClayRed': ('#B4492E', .0, .24, 0), 'Relic_GlazeTeal': ('#2BB3A3', .0, .62, 0), 'Relic_GlazeCream': ('#F3E2BE', .0, .55, 0), 'Relic_GlazeBlue': ('#2C6FC9', .0, .62, 0),
    # smugglers
    'Relic_BrassAged': ('#C9953E', .9, .55, 0), 'Relic_Verdigris': ('#5DB39A', .35, .40, 0), 'Relic_Stoneware': ('#D8C6A2', .0, .45, 0), 'Relic_StonewareDark': ('#7A4A2E', .0, .50, 0),
    'Relic_LedgerRed': ('#8E2A2A', .0, .30, 0), 'Relic_PaperAged': ('#E2C995', .0, .18, 0), 'Relic_WaxRed': ('#C2272D', .0, .70, 0),
    # fossils
    'Relic_Limestone': ('#CDB287', .0, .24, 0), 'Relic_FossilShell': ('#C8874E', .0, .36, 0), 'Relic_FossilDark': ('#7C4F2E', .0, .34, 0), 'Relic_ToothEnamel': ('#46566E', .1, .80, 0), 'Relic_ToothHi': ('#6E87A6', .1, .85, 0), 'Relic_TriloLight': ('#8E7662', .0, .42, 0),
    'Relic_ToothRoot': ('#C9A57A', .0, .30, 0), 'Relic_Trilobite': ('#6F5B4C', .0, .42, 0), 'Relic_Bone': ('#EEDDB8', .0, .30, 0), 'Relic_FernImprint': ('#8C6E4A', .0, .30, 0),
    # embers
    'Relic_FireOpal': ('#FF6A1F', .0, .92, 1.2), 'Relic_FireOpalCore': ('#FFC23A', .0, .9, 3), 'Relic_Obsidian': ('#1C1626', .3, .96, 0), 'Relic_ObsidianSheen': ('#5B3F8E', .3, .96, 0),
    'Relic_BellScorch': ('#8E5A2C', .9, .45, 0), 'Relic_Salamander': ('#FF5A2A', .0, .75, 0), 'Relic_SalamanderGlow': ('#FFB13C', .0, .6, 2.5), 'Relic_Soot': ('#3A3038', .6, .40, 0), 'Relic_SalamanderDark': ('#8E2230', .0, .6, 0), 'Relic_SalamanderMid': ('#E8452E', .0, .78, 0),
    # glowmoss
    'Relic_Glowcap': ('#5CFFB0', .0, .6, 2.2), 'Relic_GlowcapStem': ('#BFF5DA', .0, .5, .25), 'Relic_SporeStem': ('#D9C8F2', .0, .45, 0), 'Relic_FishBlue': ('#2C5C9A', .1, .72, 0), 'Relic_FishBelly': ('#BFE6FF', .0, .6, 0),
    'Relic_SporeGlow': ('#C6FF5A', .0, .6, 2.6), 'Relic_Mycelium': ('#7A5FA8', .0, .40, 0), 'Relic_CavePearl': ('#B4DCE8', .2, .96, .35), 'Relic_HelmetYellow': ('#F2B21C', .3, .62, 0), 'Relic_CaveStone': ('#3E6E78', .0, .35, 0), 'Relic_CaveStoneLight': ('#7FB3B0', .0, .4, 0), 'Relic_CaveWater': ('#1E4F6A', .0, .95, 0),
    # fleet
    'Relic_HatNavy': ('#1F2A4E', .0, .20, 0), 'Relic_Tricorne': ('#64182C', .0, .18, 0), 'Relic_GildBlade': ('#F7C548', .55, .82, 0), 'Relic_FigureCheek': ('#F29A9A', .0, .4, 0), 'Relic_GoldTrim': ('#F5BE3A', 1., .78, 0), 'Relic_Driftwood': ('#9C7B5A', .0, .26, 0), 'Relic_FigurePaint': ('#2F9FB8', .0, .50, 0),
    'Relic_FigureSkin': ('#E8C9A8', .0, .45, 0), 'Relic_FigureHair': ('#C2502C', .0, .40, 0), 'Relic_Seaweed': ('#3E8A4E', .0, .35, 0),
    # crystal
    'Relic_SingCrystal': ('#7FE3FF', .1, .95, 1.6), 'Relic_Amethyst': ('#A060FF', .1, .95, .8), 'Relic_GeodeRock': ('#A39187', .0, .28, 0), 'Relic_GeodeRim': ('#EDE4F6', .0, .6, 0),
    'Relic_Frost': ('#BFEFFF', .1, .95, .5), 'Relic_FrostLight': ('#EAFBFF', .1, .95, .5), 'Relic_AmethystLight': ('#D3B0FF', .1, .95, .6),
    'Relic_RbRed': ('#FF4A4A', .0, .6, .6), 'Relic_RbOrange': ('#FF9A2E', .0, .6, .6), 'Relic_RbYellow': ('#FFE14A', .0, .6, .6), 'Relic_RbGreen': ('#4AE06A', .0, .6, .6), 'Relic_RbBlue': ('#3A8FFF', .0, .6, .6), 'Relic_RbViolet': ('#9A5CFF', .0, .6, .6), 'Relic_FrostDeep': ('#58B9F0', .1, .95, .5), 'Relic_Prism': ('#C4ECFF', .2, .98, .4), 'Relic_PrismDeep': ('#7FCBF0', .2, .98, .4), 'Relic_HarpSilver': ('#D3DDEE', 1., .85, 0),
    # machine
    'Relic_CogGlow': ('#FF9A2E', .0, .5, 3.5), 'Relic_GaugeFace': ('#F6EDD6', .0, .7, 0), 'Relic_Patina': ('#4E9C88', .6, .45, 0), 'Relic_CopperAged': ('#C26A3E', 1., .55, 0),
    # heart
    'Relic_TideGlow': ('#22F0D2', .0, .6, 3), 'Relic_LullabyStone': ('#6E4FA0', .0, .55, 0), 'Relic_LullabyStoneTop': ('#9474C4', .0, .55, 0), 'Relic_HeartStone': ('#F2B7C8', .0, .55, 0), 'Relic_HeartStoneDeep': ('#C9738F', .0, .55, 0), 'Relic_Barnacle': ('#E8E0D0', .0, .35, 0),
    'Relic_LullabyGlow': ('#FF8AD0', .0, .6, 2.4), 'Relic_Nacre': ('#F3D5F0', .4, .92, .25), 'Relic_ScaleTeal': ('#3FD0C0', .5, .88, 0), 'Relic_ScalePink': ('#FF9AC0', .5, .88, 0),
    # oddities
    'Relic_TinRed': ('#E2402E', .6, .62, 0), 'Relic_DiggerYellow': ('#FFC21F', .0, .72, 0), 'Relic_TinBlue': ('#3A8FE0', .6, .62, 0), 'Relic_TinSilver': ('#C8CED8', 1., .72, 0), 'Relic_GlobeWater': ('#BFEFFF', .0, .95, 0),
    'Relic_Snow': ('#FFFFFF', .0, .30, 0), 'Relic_YoyoGreen': ('#3FCF6A', .0, .78, 0), 'Relic_EyeGlow': ('#FFE25A', .0, .6, 2.5),
    # treasure
    'Relic_Emerald': ('#25D27A', .1, .95, .35), 'Relic_EggEnamel': ('#2E6FE0', .2, .85, 0), 'Relic_StarSapphire': ('#2A4FE8', .2, .9, .5), 'Relic_StarGlow': ('#FFF0A8', .0, .6, 3),
    'Relic_Diamond': ('#E8FBFF', .2, .98, .7), 'Relic_Ruby': ('#FF2A4E', .1, .96, .5),
    # pickup / journal
    'Relic_Wrap': ('#5E8FB0', .0, .14, 0), 'Relic_WrapDark': ('#46708F', .0, .14, 0), 'Relic_Halo': ('#FFC84A', .0, .5, 2.2), 'Relic_Stain': ('#D9BF8C', .0, .2, 0), 'Relic_InkFaint': ('#7FA6C9', .0, .3, 0), 'Relic_PaperFold': ('#D2B783', .0, .18, 0),
})

R = random.uniform

# ---------------------------------------------------------------- geometry helpers
def raw(V, F, m, ang=50, name='p'):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.validate(); me.update(); return smooth(link(me, name, m), ang)

def place(o, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1)): return xform(o, loc, rot, scale)
def turn(P, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1)):
    for o in P: xform(o, loc, rot, scale)
    return P

def cb(size, m, loc=(0,0,0), rot=(0,0,0), c=.01, seg=2, ang=40):
    """Chamfered/rounded box, all edges bevelled."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if c: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(c, min(size)*.48), segments=seg, affect='EDGES', profile=.5)
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); return xform(smooth(link(me, 'b', m), ang), loc, rot)

def _offset(P, d):
    """Inset a CCW polygon by d (mitred, clamped)."""
    n = len(P); Q = []
    for i in range(n):
        a, b = (P[i]-P[i-1]), (P[(i+1) % n]-P[i])
        if a.length < 1e-9 or b.length < 1e-9: Q.append(P[i]); continue
        a.normalize(); b.normalize(); na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x)); t = na+nb; k = t.length
        Q.append(P[i] + (t/k*min(d*2.5, d/max(.35, k/2)) if k > 1e-4 else na*d))
    return Q

def slab(outline, d, m, loc=(0,0,0), rot=(0,0,0), c=.004, ang=40, back=True, poke=2):
    """Closed extrusion of an XZ outline, centred on y=0, depth d, chamfered both faces."""
    P = [Vector((x, z)) for x, z in outline]; n = len(P); A = sum(P[i].x*P[(i+1) % n].y-P[(i+1) % n].x*P[i].y for i in range(n))
    if A < 0: P.reverse()
    c = min(c, d*.45); I = _offset(P, c) if c else P
    bm = bmesh.new(); h = d/2
    L = [[bm.verts.new((p.x, -h, p.y)) for p in I], [bm.verts.new((p.x, -h+c, p.y)) for p in P], [bm.verts.new((p.x, h-c, p.y)) for p in P], [bm.verts.new((p.x, h, p.y)) for p in I]]
    if not c: L = [L[0], L[3]]
    for a, b in zip(L, L[1:]):
        for i in range(n): j = (i+1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    f = bm.faces.new(L[0][::-1]); fs = [f]
    if back: fs.append(bm.faces.new(L[-1]))
    tri = bmesh.ops.triangulate(bm, faces=fs)['faces']
    if poke:   # interior vertices so baked AO doesn't smear from the rim across big flat faces
        span = max((p-q).length for p in P for q in P[:1]) or 1
        for _ in range(poke):
            big = [f for f in tri if f.calc_area() > (span*.12)**2]
            if not big: break
            r = bmesh.ops.poke(bm, faces=big); tri = [f for f in tri if f.is_valid] + r['faces']
        tri = [f for f in tri if f.is_valid]; ts = set(tri)
        es = list({e for f in tri for e in f.edges if len(e.link_faces) == 2 and all(x in ts for x in e.link_faces)})
        bmesh.ops.beautify_fill(bm, faces=tri, edges=es)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('sl'); bm.to_mesh(me); bm.free(); return xform(smooth(link(me, 'sl', m), ang), loc, rot)

def circ(r, n=24, cx=0, cz=0, a0=0, sx=1, sz=1): return [(cx+sx*r*math.cos(a0+2*math.pi*i/n), cz+sz*r*math.sin(a0+2*math.pi*i/n)) for i in range(n)]
def star(r0, r1, k=5, cx=0, cz=0, a0=90): return [(cx+(r1 if i % 2 == 0 else r0)*math.cos(math.radians(a0+180*i/k)), cz+(r1 if i % 2 == 0 else r0)*math.sin(math.radians(a0+180*i/k))) for i in range(2*k)]
def rrect2(w, h, r, n=4, cx=0, cz=0): return rrect(w, h, r, n, cx, cz)

def disc(r, d, m, loc=(0,0,0), rot=(0,0,0), n=24, c=.003): return slab(circ(r, n), d, m, loc, rot, c)

def ball(r, m, loc=(0,0,0), scale=(1,1,1), rot=(0,0,0), u=12, v=7): return sphere('s', r, m, loc, scale, rot, u, v)
def ring_(R_, r, m, loc=(0,0,0), rot=(0,0,0), n=24, k=8, scale=(1,1,1)): return torus('t', R_, r, m, loc, rot, n, k, scale=scale)
def lat(profile, m, loc=(0,0,0), rot=(0,0,0), n=24, scale=(1,1,1), angle=40): return lathe('l', profile, m, loc, rot, n, scale, angle)
def pipe(pts, r, m, n=8, radii=None, sm=2, closed=False): return tube('t', pts, r, m, n, closed, radii, sm)

def gem(r, h_top, h_bot, m, loc=(0,0,0), rot=(0,0,0), n=8, table=.55, scale=(1,1,1)):
    """Brilliant-ish faceted gem: flat table, crown, girdle, pointed pavilion. Flat shaded."""
    prof = [(0, -h_bot), (r, 0), (r, h_top*.25), (r*table, h_top), (0, h_top)]
    o = lathe('g', prof, m, (0, 0, 0), (0, 0, 0), n, scale, angle=1); return xform(o, loc, rot)

def cap(o, lo):
    """Remove geometry below z=lo (for flattening bases)."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-6, plane_co=(0, 0, lo), plane_no=(0, 0, -1), clear_outer=True)
    edges = [e for e in bm.edges if e.is_boundary]
    if edges: bmesh.ops.holes_fill(bm, edges=edges)
    bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def deform(o, fn):
    """fn(Vector) -> Vector, applied to every vertex (object-space == world, our objects are identity)."""
    for v in o.data.vertices: v.co = fn(v.co.copy())
    o.data.update(); return o

def rough(o, amp, freq=30, seed=0, along_normal=True):
    """Weathered, lumpy surface: noise displacement along the vertex normal."""
    off = Vector((seed*13.1, seed*7.7, seed*3.3))
    for v in o.data.vertices:
        d = noise.noise(v.co*freq+off)
        v.co += (v.normal if along_normal else Vector((0, 0, 1)))*d*amp
    o.data.update(); return o

def paint(o, m, pred):
    """Assign material m to faces whose centre satisfies pred(center Vector, normal Vector)."""
    me = o.data; mm = mat(m)
    if mm.name not in [s.name for s in me.materials if s]: me.materials.append(mm)
    idx = [s.name if s else '' for s in me.materials].index(mm.name)
    for p in me.polygons:
        if pred(p.center, p.normal): p.material_index = idx
    return o

def organic(elems, m, res=.004, tris=1500, sm=4):
    """common.blob, then decimated to a triangle budget."""
    o = blob('og', elems, m, res, sm=sm); n = sum(len(p.vertices)-2 for p in o.data.polygons)
    if n > tris:
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris/n; apply_mods(o)
    return smooth(o, 180)

def text(s, h, depth, m, loc=(0,0,0), rot=(0,0,0), bv=.0006, sp=1.05, res=1, font=FONT):
    """Extruded letters facing -Y, centred, cap height ~h, front at y=-depth, back at y=0."""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(font, check_existing=True); cu.size = h/.70
    cu.extrude = max(depth/2-bv, 1e-5); cu.bevel_depth = bv; cu.bevel_resolution = 0; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = res; cu.space_character = sp
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); active(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.object
    me = o.data; me.transform(Matrix.Translation((0, 0, -depth/2))); me.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    me.materials.clear(); me.materials.append(mat(m))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=h*.003); bm.to_mesh(me); bm.free()
    o.data.transform(Matrix.Translation((0, 0, 0))); return xform(smooth(o, 35), loc, rot)

def wrap_z(o, radius, centre=(0, 0)):
    """Bend something built on the y=0 plane (facing -Y) round a vertical cylinder. radius may be a function of z."""
    cx, cy = centre
    for v in o.data.vertices:
        x, y, z = v.co; Rz = radius(z) if callable(radius) else radius; t = x/Rz; r = Rz - y
        v.co = Vector((cx + r*math.sin(t), cy - r*math.cos(t), z))
    o.data.update(); return o

def loft(sections, m, n=16, p=1.0, ang=60, axis='z'):
    """Rings of elliptical cross-section: sections = [(z, w, t[, x, y])], x half-width, y half-thickness.
    p > 1 sharpens the side edges (blades, teeth); p < 1 makes them boxy. Ends collapse to a point when w or t is ~0."""
    bm = bmesh.new(); rings = []
    for s in sections:
        z, w, t = s[:3]; ox = s[3] if len(s) > 3 else 0; oy = s[4] if len(s) > 4 else 0
        if w < 1e-5 or t < 1e-5: rings.append([bm.verts.new((ox, oy, z))]); continue
        ring = []
        for i in range(n):
            a = 2*math.pi*i/n; ca, sa = math.cos(a), math.sin(a)
            ring.append(bm.verts.new((ox + w*math.copysign(abs(ca)**(1/p if p < 1 else 1), ca), oy + t*math.copysign(abs(sa)**p, sa), z)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for i in range(n):
            j = (i+1) % n
            if len(A) == 1 and len(B) == 1: continue
            if len(A) == 1: bm.faces.new((A[0], B[i], B[j]))
            elif len(B) == 1: bm.faces.new((A[i], B[0], A[j]))
            else: bm.faces.new((A[i], B[i], B[j], A[j]))
    for E in (rings[0], rings[-1]):
        if len(E) > 1: bm.faces.new(E)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('lf'); bm.to_mesh(me); bm.free(); o = smooth(link(me, 'lf', m), ang)
    if axis == 'y': xform(o, rot=(-90, 0, 0))
    elif axis == 'x': xform(o, rot=(0, 90, 0))
    return o

def capsule(x0, z0, x1, z1, r, n=6):
    """2D outline of a stadium between two points."""
    a = math.atan2(z1-z0, x1-x0); pts = []
    for i in range(n+1): t = a - math.pi/2 + math.pi*i/n; pts.append((x1 + r*math.cos(t), z1 + r*math.sin(t)))
    for i in range(n+1): t = a + math.pi/2 + math.pi*i/n; pts.append((x0 + r*math.cos(t), z0 + r*math.sin(t)))
    return pts

def speckle(o, m, frac=.2, freq=40, seed=1):
    """Patchy recolour (verdigris, chips, stains) on faces where 3D noise exceeds a threshold."""
    off = Vector((seed*5.3, seed*2.1, seed*9.7)); th = 1 - 2*frac
    return paint(o, m, lambda c, n: noise.noise(c*freq+off) > th*.5)

def onto(pts, target, offset=0.0, axis=(0, 0)):
    """Project points onto target's surface by casting outward from a vertical axis (x, y), keeping each point's z.
    Returns the hit points pushed out by offset along the surface normal."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(target, bpy.context.evaluated_depsgraph_get()); out = []
    for p in pts:
        p = Vector(p); o = Vector((axis[0], axis[1], p.z)); d = (p-o); d.z = 0
        if d.length < 1e-6: out.append(p); continue
        d.normalize(); hit = tree.ray_cast(o + d*2, -d, 4)
        out.append(hit[0] + hit[1]*offset if hit[0] is not None else p)
    return out

def crust(o, m, count, r, seed=1, flat=.35, where=None, rr=(.6, 1.3), u=6, v=3):
    """Scatter little flattened lumps (verdigris, barnacles, dirt, sand) over o's surface. where(c, n) filters faces."""
    rnd = random.Random(seed); me = o.data; me.calc_loop_triangles()
    tris_ = [t for t in me.loop_triangles if (where is None or where(t.center, t.normal))]
    if not tris_: return []
    w = [t.area for t in tris_]; tot = sum(w); out = []
    for _ in range(count):
        x = rnd.random()*tot; acc = 0
        for t in tris_:
            acc += t.area
            if acc >= x: break
        a, b = rnd.random(), rnd.random()
        if a+b > 1: a, b = 1-a, 1-b
        V = [me.vertices[i].co for i in t.vertices]; p = V[0] + (V[1]-V[0])*a + (V[2]-V[0])*b; n = t.normal
        s = r*rnd.uniform(*rr); q = n.to_track_quat('Z', 'Y').to_euler()
        out.append(ball(s, m, p, (1, 1, flat), (math.degrees(q.x), math.degrees(q.y), math.degrees(q.z)), u, v))
    return out

def gear_outline(r_out, r_root, teeth, flat=.35):
    pts = []
    for i in range(teeth):
        a = 2*math.pi*i/teeth; s = 2*math.pi/teeth
        for f, r in ((0, r_root), (.5-flat/2-.08, r_root), (.5-flat/2, r_out), (.5+flat/2, r_out), (.5+flat/2+.08, r_root)):
            pts.append((r*math.cos(a+s*f), r*math.sin(a+s*f)))
    return pts

def gear(r_out, teeth, d, m, loc=(0,0,0), rot=(0,0,0), hub='Relic_BrassAged', hole=True, spokes=0):
    """Toothed gear facing -Y with a hub (and a dark 'hole') standing proud."""
    P = [slab(gear_outline(r_out, r_out*.82, teeth), d, m, c=min(.002, d*.3), poke=0)]
    P.append(slab(circ(r_out*.3, 16), d*1.5, hub, c=d*.3))
    if hole: P.append(slab(circ(r_out*.12, 10), d*1.6, 'Iron', c=0))
    for k in range(spokes):
        a = 2*math.pi*k/spokes; P.append(slab(circ(r_out*.16, 10, r_out*.52*math.cos(a), r_out*.52*math.sin(a)), d*1.08, 'Iron', c=0))
    return turn(P, loc, rot)

def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)

# ---------------------------------------------------------------- registry & pipeline
REG = {}
ORDER = []
def relic(rid, pose=(0, 0, 0), name=None, view=(32, 24), ao=None, export_name=None, icon_name=None, sil=True, glass=('#9FEFC4', .42)):
    """pose: extra rotation (deg) applied for the icon only. view: (azimuth right of front, elevation) in degrees."""
    def deco(fn):
        REG[rid] = dict(fn=fn, pose=pose, view=view, glass=glass, ao=ao, export=export_name or 'relic_'+rid, icon=icon_name if icon_name is not None else 'relic_'+rid, sil=sil)
        ORDER.append(rid); return fn
    return deco

def fix_normals(o):
    """Closed parts: make sure normals point out (signed volume > 0). Open parts are left alone."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    if all(len(e.link_faces) == 2 for e in bm.edges):
        vol = sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i+1].co)) for f in bm.faces for i in range(1, len(f.verts)-1))
        if vol < 0:
            for f in bm.faces: f.normal_flip()
            bm.to_mesh(o.data); o.data.update()
    bm.free(); return o

def finalize(rid, P):
    info = REG[rid]
    P = [o for o in P if o and o.type == 'MESH']
    if os.environ.get('DEBUG'): print('PARTS', rid, sorted([(tris(o), o.data.materials[0].name if o.data.materials else '') for o in P], reverse=True)[:8])
    for p in P: fix_normals(p)
    o = join(P, info['export'])
    lo = Vector([min(v.co[i] for v in o.data.vertices) for i in range(3)]); hi = Vector([max(v.co[i] for v in o.data.vertices) for i in range(3)])
    c = (lo+hi)/2; o.data.transform(Matrix.Translation(-c)); o.data.update()
    big = max(hi-lo)
    if big < .2:   # relics are 0.2-0.6 m: small trinkets are shown a little oversized, like everything else on the island
        k_ = .21/big; o.data.transform(Matrix.Diagonal((k_, k_, k_, 1))); o.data.update(); lo, hi = lo*k_, hi*k_
    size = (hi-lo).length
    dist = info['ao'] or max(.03, size*.22)
    bake_ao([o], dist=dist, rays=32, strength=1.0)
    return o, hi-lo

def render_icon(o, path, pose=(0, 0, 0), view=(32, 24), res=512, fill=.80, glass_alpha=.42, glass_tint='#9FEFC4'):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 48
    except Exception: pass
    g = bpy.data.materials.get('Glass')
    if g:   # icon-only: glass a touch denser so it reads against any UI colour
        b = g.node_tree.nodes.get('Principled BSDF'); b.inputs['Alpha'].default_value = glass_alpha; b.inputs['Base Color'].default_value = srgb(glass_tint)
        try: g.surface_render_method = 'BLENDED'
        except Exception: pass
    for m in bpy.data.materials:   # icon-only: keep glowing colours saturated instead of clipping to white
        b = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
        if b and b.inputs['Emission Strength'].default_value > 0:
            b.inputs['Emission Strength'].default_value = min(.6, b.inputs['Emission Strength'].default_value*.25)
    saved = o.matrix_world.copy(); o.matrix_world = Euler([math.radians(a) for a in pose]).to_matrix().to_4x4()
    bpy.context.view_layer.update()
    W = [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector([min(v[i] for v in W) for i in range(3)]); hi = Vector([max(v[i] for v in W) for i in range(3)]); tgt = (lo+hi)/2
    az, el = math.radians(view[0]), math.radians(view[1])
    fwd = -Vector((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el)))   # camera looks along fwd
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs[1].default_value = .6
    # sky-ish gradient so metals reflect a bright top and a darker floor
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = .42; ramp.color_ramp.elements[0].color = srgb('#5E6478'); ramp.color_ramp.elements[1].position = .62; ramp.color_ramp.elements[1].color = srgb('#FFF4E2')
    nt.links.new(ramp.outputs['Color'], bg.inputs[0])
    cam = bpy.data.cameras.new('c'); cam.lens = 85; cam.sensor_width = 36; cam.sensor_fit = 'HORIZONTAL'; cam.clip_start = .002; cam.clip_end = 100
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    quat = fwd.to_track_quat('-Z', 'Y'); co.rotation_euler = quat.to_euler()
    tanh = 18/85; d = (hi-lo).length*2.5
    for it in range(6):
        co.location = tgt - fwd*d; bpy.context.view_layer.update(); Mi = co.matrix_world.inverted()
        U = []; Vv = []
        for p in W:
            q = Mi @ p; U.append(q.x/-q.z); Vv.append(q.y/-q.z)
        su, sv = max(U)-min(U), max(Vv)-min(Vv); span = max(su, sv)
        d *= span/(fill*2*tanh)
    cam.shift_x = (max(U)+min(U))/2/(2*tanh); cam.shift_y = (max(Vv)+min(Vv))/2/(2*tanh)
    right = quat @ Vector((1, 0, 0)); up = quat @ Vector((0, 1, 0)); back = -fwd
    def area(dirv, e, s, col):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e*d*d; l.size = s*d; l.color = col; lo_ = bpy.data.objects.new('l', l); sc.collection.objects.link(lo_)
        lo_.location = tgt + dirv.normalized()*d; lo_.rotation_euler = (tgt-lo_.location).to_track_quat('-Z', 'Y').to_euler(); return lo_
    L = [area(back*1.0 - right*.75 + up*.95, 30, .9, (1, .95, .86)),   # key: soft, upper left, camera side
         area(back*.9 + right*1.0 - up*.15, 9, 1.0, (.82, .9, 1)),     # fill: right, a little low
         area(-back*1.0 + right*.55 + up*.85, 42, .5, (1, .97, .92)),  # rim: behind, upper right
         area(-back*1.0 - right*.8 + up*.2, 18, .5, (.85, .92, 1))]    # second rim, left
    sc.render.resolution_x = sc.render.resolution_y = res; sc.render.resolution_percentage = 100; sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for x in L + [co]: bpy.data.objects.remove(x)
    o.matrix_world = saved

def load_px(path):
    img = bpy.data.images.load(path, check_existing=False); w, h = img.size; a = np.empty(w*h*4, np.float32); img.pixels.foreach_get(a)
    bpy.data.images.remove(img); return a.reshape(h, w, 4)
def save_px(path, arr, alpha=True):
    h, w = arr.shape[:2]; img = bpy.data.images.new('o', w, h, alpha=alpha); img.pixels.foreach_set(np.ascontiguousarray(arr, np.float32).ravel())
    img.filepath_raw = path; img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)

def silhouette(src, dst):
    a = load_px(src); c = [int(SIL[i:i+2], 16)/255 for i in (1, 3, 5)]
    out = np.zeros_like(a); out[..., 0], out[..., 1], out[..., 2] = c; out[..., 3] = np.clip(a[..., 3]*3, 0, 1)*.85; save_px(dst, out)

def _hex(h): return np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)], np.float32)
def _over(bg, px):
    a = px[..., 3:4]; return bg*(1-a) + px[..., :3]*a
def _down(px, k):
    h, w = px.shape[:2]; p = px.reshape(h//k, k, w//k, k, 4); a = p[..., 3:4]
    rgb = (p[..., :3]*a).sum((1, 3)) / np.maximum(a.sum((1, 3)), 1e-6); return np.concatenate([rgb, a.mean((1, 3))], -1)

def contact_sheet(set_name, ids):
    """Row 1: icons on sand at 512. Row 2: icon on navy at 256 + silhouette on sand at 256 + 128 px icon (reads small?)."""
    T = 512; n = len(ids); H = T + 256; sheet = np.zeros((H, T*n, 3), np.float32)
    sand, navy, dark = _hex('#EEDFC2'), _hex('#33405E'), _hex('#D7C6A5')
    for i, rid in enumerate(ids):
        info = REG.get(rid, {}); base = os.path.join(ICONS, (info.get('icon') or 'relic_'+rid))
        x0 = i*T; tile = np.ones((T, T, 3), np.float32)*(sand if i % 2 == 0 else _hex('#F5E9D2'))
        lower = np.ones((256, T, 3), np.float32)*dark
        if os.path.exists(base+'.png'):
            px = load_px(base+'.png'); tile = _over(tile, px)
            small = _down(px, 2); lower[:, :256] = _over(np.ones((256, 256, 3), np.float32)*navy, small)
            tiny = _down(px, 4); lower[64:192, 256:384] = _over(np.ones((128, 128, 3), np.float32)*sand, tiny)
        if os.path.exists(base+'_sil.png'):
            sp = _down(load_px(base+'_sil.png'), 4); lower[64:192, 384:512] = _over(np.ones((128, 128, 3), np.float32)*_hex('#F5E9D2'), sp)
        # pixel rows are bottom-up in Blender images
        sheet[256:, x0:x0+T] = tile; sheet[:256, x0:x0+T] = lower
    out = np.concatenate([sheet, np.ones((H, T*n, 1), np.float32)], -1)
    os.makedirs(PREVIEWS, exist_ok=True); save_px(os.path.join(PREVIEWS, f'_{set_name}.png'), out, alpha=False)
    print('SHEET', set_name)

def run(set_name):
    only = os.environ.get('ONLY'); only = set(only.split(',')) if only else None
    noicon = bool(os.environ.get('NOICON'))
    os.makedirs(ICONS, exist_ok=True); report = []
    for rid in ORDER:
        if only and rid not in only: continue
        info = REG[rid]; reset(); random.seed(hash(rid) & 0xffff)
        try:
            P = info['fn']()
            o, dims = finalize(rid, P)
            common.export(info['export'], [o], sub='Relics')
            report.append((rid, tris(o), tuple(round(x, 3) for x in dims)))
            if not noicon and info['icon']:
                ip = os.path.join(ICONS, info['icon']+'.png'); render_icon(o, ip, info['pose'], info['view'], glass_tint=info['glass'][0], glass_alpha=info['glass'][1])
                if info['sil']: silhouette(ip, os.path.join(ICONS, info['icon']+'_sil.png'))
        except Exception as e:
            import traceback; traceback.print_exc(); report.append((rid, 'FAILED', str(e)))
    for r in report: print('RELIC', set_name, *r, 'OVER-BUDGET' if isinstance(r[1], int) and r[1] > 3200 else '')
    if not noicon: contact_sheet(set_name, [r for r in ORDER if REG[r]['icon']])

def main_for(file):
    return '-P' in sys.argv and os.path.basename(sys.argv[sys.argv.index('-P')+1]) == os.path.basename(file)
