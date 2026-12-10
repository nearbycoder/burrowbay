"""Burrowbay logo, app icons and key art (Blender 5, Eevee).

  blender -b --factory-startup -P art/logo/make_logo.py                 # everything
  blender -b --factory-startup -P art/logo/make_logo.py -- logo icon    # just some passes
  python3 art/logo/post.py                                              # compose + copy to game/site (needs Pillow)

Passes (raw renders go to art/logo/raw/, post.py turns them into the shipped files):
  logo   the extruded "Burrowbay" wordmark, transparent                 -> raw/logo.png
  icon   Old Bess over a strata cross-section with a glowing gem, full  -> raw/icon.png
  front  Android adaptive foreground (gun + gem, transparent)           -> raw/front.png
  back   Android adaptive background (sky + strata + burrow)            -> raw/back.png
  key    island cut-away diorama for the poster / social card          -> raw/key.png (+ raw/card.png)

Models are the exported FBX files in game/Assets/Art/Models; their materials are rebuilt from the palette JSON
fragments in game/Assets/Art/Palette (matched by material name), with the baked AO vertex colour multiplied in.
"""
import bpy, bmesh, math, os, sys, json, glob, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ART = os.path.join(ROOT, 'game', 'Assets', 'Art')
MODELS = os.path.join(ART, 'Models')
STRATA_TEX = os.path.join(ART, 'Textures', 'Strata')
FONT = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Fonts', 'LilitaOne.ttf')
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
FAST = bool(os.environ.get('FAST'))
TAU = math.pi*2
def rad(a): return math.radians(a)

# ================================================================ colours and materials
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c) + (1.0,)

PAL = {}
for f in sorted(glob.glob(os.path.join(ART, 'Palette', '*.json'))):
    for it in json.load(open(f))['items']: PAL.setdefault(it['name'], it)

def principled(name, hx, metal=0., rough=.5, emit=0., ecol=None, alpha=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; c = lin(hx)
    b.inputs['Base Color'].default_value = c; b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = lin(ecol) if ecol else c; b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

_pal_cache = {}
def pal_mat(name, glow=1.0):
    base = name.split('.')[0]
    key = (base, glow)
    if key in _pal_cache: return _pal_cache[key]
    it = PAL.get(base)
    if not it:
        m = bpy.data.materials.get(name); _pal_cache[key] = m; return m
    m = bpy.data.materials.new('P_' + base); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; c = lin(it['hex'])
    b.inputs['Metallic'].default_value = it['metal']; b.inputs['Roughness'].default_value = 1 - it['smooth']
    if it['emit']:
        b.inputs['Base Color'].default_value = c
        b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = it['emit']*glow
    else:
        # baked AO lives in vertex colour R
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vc.outputs['Color'], sep.inputs['Color'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .35
        nt.links.new(sep.outputs['Red'], mr.inputs['Value'])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1; mix.inputs['A'].default_value = c
        nt.links.new(mr.outputs['Result'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    if base == 'Glass' or 'Glass' in base and it['smooth'] > .9:
        b.inputs['Alpha'].default_value = .35
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    _pal_cache[key] = m
    return m

def load(path, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, glow=1.0, skip=()):
    """Import an FBX from Art/Models, palette its materials and put it under one empty."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, path + '.fbx'))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(os.path.basename(path), None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if any(o.name.startswith(s) for s in skip):
            bpy.data.objects.remove(o); continue
        if o.type == 'MESH':
            for s in o.material_slots:
                if s.material: s.material = pal_mat(s.material.name, glow)
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = [rad(a) for a in rot]; root.scale = (scale,)*3
    return root

# ================================================================ scene helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _pal_cache.clear()

def link(me, name, m=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m: o.data.materials.append(m)
    return o

def shade_smooth(o, angle=40):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=rad(angle)); return o

def sphere(name, r, m, loc=(0, 0, 0), scale=(1, 1, 1), u=32, v=18, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(me, name, m); o.location = loc; o.scale = scale; o.rotation_euler = [rad(a) for a in rot]; return o

def ico(name, r, m, loc=(0, 0, 0), scale=(1, 1, 1), sub=1, rot=(0, 0, 0), jitter=0., seed=0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    rnd = random.Random(seed)
    for v in bm.verts: v.co *= 1 + rnd.uniform(-jitter, jitter)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(me, name, m); o.location = loc; o.scale = scale; o.rotation_euler = [rad(a) for a in rot]; return o

def cyl(name, r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), n=32, r2=None, smooth=True):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name, m)
    o.location = loc; o.rotation_euler = [rad(a) for a in rot]
    if smooth: shade_smooth(o, 50)
    return o

def prism(name, outline, y0, y1, m, bevel=0., seg=3, holes=()):
    """Extrude a closed XZ outline from y0 to y1 (camera looks along +Y, so y0 is the front face)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = (y1 - y0)/2
    if bevel: cu.bevel_depth = bevel; cu.bevel_resolution = seg; cu.extrude = max(1e-4, (y1 - y0)/2 - bevel)
    for path in (outline, *holes):
        sp = cu.splines.new('POLY'); sp.points.add(len(path) - 1); sp.use_cyclic_u = True
        for q, p in zip(sp.points, path): q.co = (p[0], p[1], 0, 1)
    tmp = bpy.data.objects.new('tmp', cu); bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); bpy.data.objects.remove(tmp)
    me.transform(Matrix.Translation((0, (y0 + y1)/2, 0)) @ Matrix.Rotation(rad(90), 4, 'X'))
    o = link(me, name, m); return shade_smooth(o, 35)

def world(hx='#BFD8E6', strength=.6):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin(hx); bg.inputs[1].default_value = strength

def area(name, loc, look, energy, size, col='#FFFFFF', shape='DISK'):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = lin(col)[:3]; l.shape = shape
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def sun(name, rot, energy, col='#FFFFFF', angle=8):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = energy; l.color = lin(col)[:3]; l.angle = rad(angle)
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = [rad(a) for a in rot]; return o

def point(name, loc, energy, col, radius=.5):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = energy; l.color = lin(col)[:3]; l.shadow_soft_size = radius
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; return o

def camera(loc, look, lens=50, ortho=None, shift=(0, 0)):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.clip_start = .05; c.clip_end = 2000
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    c.shift_x, c.shift_y = shift
    o = bpy.data.objects.new('cam', c); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o; return o

def render(path, size, transparent=False, samples=64):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    try:
        sc.eevee.taa_render_samples = 16 if FAST else samples
        sc.eevee.use_shadows = True; sc.eevee.use_raytracing = True
        sc.eevee.ray_tracing_options.resolution_scale = '1'
        sc.eevee.fast_gi_method = 'GLOBAL_ILLUMINATION'
        sc.eevee.use_fast_gi = True
    except Exception as e: print('eevee opt', e)
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 50 if FAST else 100
    sc.render.film_transparent = transparent
    sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); print('WROTE', path)

def loose_parts(me):
    """Split a mesh into connected pieces -> list of meshes."""
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    par = list(range(len(bm.verts)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for e in bm.edges: par[find(e.verts[0].index)] = find(e.verts[1].index)
    groups = {}
    for f in bm.faces: groups.setdefault(find(f.verts[0].index), []).append(f)
    out = []
    for fs in groups.values():
        b2 = bmesh.new(); vm = {}
        for f in fs:
            vs = []
            for v in f.verts:
                if v.index not in vm: vm[v.index] = b2.verts.new(v.co)
                vs.append(vm[v.index])
            try: b2.faces.new(vs)
            except ValueError: pass
        m2 = bpy.data.meshes.new('part'); b2.to_mesh(m2); b2.free(); out.append(m2)
    bm.free(); return out

def text_mesh(s, size=1., extrude=.1, bevel=.02, bres=4, offset=0.):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size; cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = bres; cu.offset = offset
    cu.align_x = 'LEFT'; cu.resolution_u = 24
    tmp = bpy.data.objects.new('tmp', cu); bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); bpy.data.objects.remove(tmp)
    me.transform(Matrix.Rotation(rad(90), 4, 'X'))  # text lies in XY -> stand it up in XZ, facing -Y
    return me

def bbox(me):
    xs = [v.co.x for v in me.vertices]; zs = [v.co.z for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

# ================================================================ shared materials
def gold_face_mat(zlo, zhi, top='#FFE9A6', mid='#FFC54A', bot='#F0912C', side='#C2601F'):
    """Sand-gold letter face: vertical gradient on the front, a burnt-orange bevel/side, picked by the normal."""
    m = bpy.data.materials.new('LogoGold'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .38
    try: b.inputs['Coat Weight'].default_value = .25; b.inputs['Coat Roughness'].default_value = .2
    except Exception: pass
    geo = N.new('ShaderNodeNewGeometry'); sxyz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sxyz.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = zlo; mr.inputs['From Max'].default_value = zhi
    L.new(sxyz.outputs['Z'], mr.inputs['Value'])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0; cr.elements[0].color = lin(bot); cr.elements[1].position = 1; cr.elements[1].color = lin(top)
    e = cr.elements.new(.55); e.color = lin(mid)
    L.new(mr.outputs['Result'], ramp.inputs['Fac'])
    # normal facing camera (-Y) -> face colour, else side colour
    nxyz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nxyz.inputs[0])
    nf = N.new('ShaderNodeMapRange'); nf.inputs['From Min'].default_value = -.93; nf.inputs['From Max'].default_value = -.6
    L.new(nxyz.outputs['Y'], nf.inputs['Value'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['B'].default_value = lin(side)
    L.new(nf.outputs['Result'], mix.inputs['Factor']); L.new(ramp.outputs['Color'], mix.inputs['A'])
    # warm the top-facing bevel a touch (sunlit sand)
    tf = N.new('ShaderNodeMapRange'); tf.inputs['From Min'].default_value = .3; tf.inputs['From Max'].default_value = .9
    tf.inputs['To Max'].default_value = .55
    L.new(nxyz.outputs['Z'], tf.inputs['Value'])
    mix2 = N.new('ShaderNodeMix'); mix2.data_type = 'RGBA'; mix2.inputs['B'].default_value = lin('#FFE7A8')
    L.new(tf.outputs['Result'], mix2.inputs['Factor']); L.new(mix.outputs['Result'], mix2.inputs['A'])
    L.new(mix2.outputs['Result'], b.inputs['Base Color'])
    return m

# ================================================================ LOGO

OUTLINE = .085
def ellipse(cx, cz, rx, rz, n=64):
    return [(cx + rx*math.cos(TAU*i/n), cz + rz*math.sin(TAU*i/n)) for i in range(n)]

def curve_mesh(paths, extrude=.1, bevel=.02, bres=4):
    """Same treatment as text_mesh but for hand-made outlines in the XZ plane."""
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = bres
    for path in paths:
        sp = cu.splines.new('POLY'); sp.points.add(len(path) - 1); sp.use_cyclic_u = True
        for q, p in zip(sp.points, path): q.co = (p[0], p[1], 0, 1)
    tmp = bpy.data.objects.new('tmp', cu); bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); bpy.data.objects.remove(tmp)
    me.transform(Matrix.Rotation(rad(90), 4, 'X')); return me

def dilate(me, r, n=20):
    """Rounded outline: the union of copies of a flat glyph pushed out in a ring (no spikes, unlike font offset)."""
    bm = bmesh.new()
    for k in range(n + 1):
        off = Vector((0, 0, 0)) if k == n else Vector((math.cos(TAU*k/n)*r, 0, math.sin(TAU*k/n)*r))
        tmp = me.copy(); tmp.transform(Matrix.Translation(off)); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    out = bpy.data.meshes.new('outline'); bm.to_mesh(out); bm.free(); return out

def burrow(root, x, z, rx, rz, rot):
    """Dark tunnel in the 'o', a heartstone gem glowing at its far end and sand crumbs on the lip."""
    hole = bpy.data.materials.new('BurrowWall'); hole.use_nodes = True; nt = hole.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .85
    geo = N.new('ShaderNodeNewGeometry'); sxyz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sxyz.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.08; mr.inputs['From Max'].default_value = .3
    L.new(sxyz.outputs['Y'], mr.inputs['Value'])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].color = lin('#7A3E1C'); cr.elements[1].position = .7; cr.elements[1].color = lin('#1E0C06')
    L.new(mr.outputs['Result'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    # tunnel: an open tube from the face back into the outline slab, narrowing a little
    bm = bmesh.new(); n = 48; rings = []
    for j, (y, s) in enumerate(((-.2, 1.04), (-.05, .98), (.1, .86), (.25, .7))):
        rings.append([bm.verts.new((x + rx*s*math.cos(TAU*i/n), y, z + rz*s*math.sin(TAU*i/n))) for i in range(n)])
    for a_, b_ in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a_[i], a_[(i+1) % n], b_[(i+1) % n], b_[i]))
    bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Burrow'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(me, 'Burrow', hole); o.parent = root
    gem = principled('LogoGem', '#FF4F9E', rough=.15, emit=4, ecol='#FF6FB0')
    g = ico('Gem', rz*.34, gem, (x + rx*.1, .06, z - rz*.2), sub=1, rot=(20, 30, 10), scale=(1, .8, 1.15)); g.parent = root
    core = principled('LogoGemCore', '#FFE0EE', rough=.2, emit=12, ecol='#FFD0E6')
    c = ico('GemCore', rz*.13, core, (x + rx*.06, .0, z - rz*.1), sub=1); c.parent = root
    pl = point('GemLight', (x, -.02, z - rz*.1), .8, '#FF6FB0', .05); pl.parent = root
    pl.data.use_soft_falloff = False
    sand = principled('Crumb', '#F6C766', rough=.55)
    rnd = random.Random(3)
    for k in range(6):
        a = rad(-100 + k*14 + rnd.uniform(-5, 5))
        r = rz*rnd.uniform(.16, .26)
        cc = ico('Crumb', r, sand, (x + math.cos(a)*rx*1.02, -.2 - rnd.uniform(0, .04), z + math.sin(a)*rz*1.02),
                 sub=1, jitter=.2, seed=k, rot=(rnd.uniform(0, 90), rnd.uniform(0, 90), 0))
        cc.parent = root
WORD = 'Burrowbay'

def build_wordmark(origin=(0, 0, 0), scale=1.0, arc=.10, glints=True):
    """Builds the extruded wordmark. Returns the root empty and its width (in units before scale)."""
    root = bpy.data.objects.new('Wordmark', None); bpy.context.scene.collection.objects.link(root)
    full = text_mesh(WORD, extrude=.1, bevel=0)
    parts = sorted(loose_parts(full), key=lambda m: (bbox(m)[0] + bbox(m)[1])/2)
    # Lilita glyphs are each one piece; some fonts split counters - merge anything that sits inside a previous bbox
    bbs = [bbox(p)[:2] for p in parts]
    glyph_x = sorted(set(b for b in bbs if not any(o != b and o[0] <= b[0] + 1e-4 and o[1] >= b[1] - 1e-4 and (o[1]-o[0]) > (b[1]-b[0]) for o in bbs)))
    assert len(glyph_x) == len(WORD), (len(glyph_x), glyph_x)
    W = glyph_x[-1][1] - glyph_x[0][0]; cx = (glyph_x[-1][1] + glyph_x[0][0])/2
    zlo, zhi = -.24, .78
    face = gold_face_mat(zlo, zhi)
    brown = principled('LogoBrown', '#5A2D17', rough=.5)
    brown_side = principled('LogoBrownSide', '#3E1D0E', rough=.6)
    hole = principled('LogoHole', '#2A140B', rough=.9)
    rnd = random.Random(7)
    letters = []
    for i, ch in enumerate(WORD):
        gx0, gx1, _, _, gz0, gz1 = bbox(text_mesh(ch, extrude=.1, bevel=0))
        dx = glyph_x[i][0] - gx0 - cx
        lc = (glyph_x[i][0] + glyph_x[i][1])/2 - cx
        if ch == 'o':
            # the 'o' is a dug burrow: a chunky ring with a much bigger hole than the font's counter
            ocx, ocz, orx, orz = (gx0 + gx1)/2, (gz0 + gz1)/2, (gx1 - gx0)/2 + .01, (gz1 - gz0)/2 + .01
            outer = ellipse(ocx, ocz, orx, orz); inner = ellipse(ocx, ocz, orx*.56, orz*.56)[::-1]
            g = curve_mesh([outer, inner], extrude=.075, bevel=.035, bres=5)
            flat = curve_mesh([outer], extrude=.16, bevel=.015, bres=3)
        else:
            g = text_mesh(ch, extrude=.08, bevel=.026, bres=5)
            flat = text_mesh(ch, extrude=.16, bevel=.015, bres=3)
        o_ = dilate(flat, OUTLINE)
        t = lc/(W/2)
        # gentle smile arc + a hand-set bounce so it feels stacked by a kid on the beach
        bounce = [0, .02, -.008, .016, -.01, .02, -.004, .016, -.008][i]
        tilt = [3, -1.5, 2, -1.2, 1.5, -2.2, 1.6, -2, 2.4][i]
        dz = -arc*(t*t) + bounce
        rot = -t*4 + tilt
        piv = Matrix.Translation((lc, 0, .3))
        M = Matrix.Translation((0, 0, dz)) @ piv @ Matrix.Rotation(rad(rot), 4, 'Y') @ piv.inverted() @ Matrix.Translation((dx, 0, 0))
        g.transform(Matrix.Translation((0, -.11, 0))); g.transform(M)
        o_.transform(Matrix.Translation((0, .1, 0))); o_.transform(M)
        go = link(g, 'L_' + ch, face)
        if ch == 'r':  # Lilita's r has a tight notch that the bevel turns into a spike: melt it away
            rm = go.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0032
            sm = go.modifiers.new('s', 'SMOOTH'); sm.iterations = 3; sm.factor = .5
            bpy.context.view_layer.objects.active = go; go.select_set(True)
            for md in list(go.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
            go.select_set(False)
        shade_smooth(go, 30)
        oo = link(o_, 'O_' + ch, brown); oo.data.materials.append(brown_side)
        rm = oo.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0045
        sm = oo.modifiers.new('s', 'SMOOTH'); sm.iterations = 4; sm.factor = .5
        bpy.context.view_layer.objects.active = oo; oo.select_set(True)
        for md in list(oo.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
        oo.select_set(False)
        for p in oo.data.polygons:
            if abs(p.normal.y) < .6: p.material_index = 1
        shade_smooth(oo, 30)
        go.parent = root; oo.parent = root
        if ch == 'o':
            c = M @ Vector((ocx, 0, ocz))
            burrow(root, c.x, c.z, orx*.6 - .03, orz*.6 - .03, rot)
        letters.append((ch, go, oo, M, lc))
    root.location = origin; root.scale = (scale,)*3
    return root, W

def pass_logo():
    reset(); sc = bpy.context.scene
    root, W = build_wordmark()
    world('#C8DCEB', .55)
    look = Vector((0, 0, .25))
    camera((0, -40, -7.5), look, lens=290)
    area('key', (-6, -12, 9), look, 2600, 8, '#FFF1DC')
    area('fill', (8, -10, -1), look, 900, 10, '#CFE6FF')
    area('rim', (2, 8, 10), look, 2200, 6, '#FFE2B0')
    area('bounce', (0, -6, -8), look, 400, 10, '#FFD7A0')
    render(os.path.join(RAW, 'logo.png'), (2600, 900), transparent=True, samples=96)

# ================================================================ main
PASSES = {'logo': pass_logo}
if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for p in (argv or list(PASSES)): PASSES[p]()
