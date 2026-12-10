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
    root.rotation_mode = 'ZYX'  # yaw first, then tilt about the camera axis, then roll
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

def glare(threshold=1.0, strength=.5, size=.5, kind='Bloom'):
    """Compositor bloom so only HDR (emissive) pixels glow."""
    sc = bpy.context.scene
    ng = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers'); g = ng.nodes.new('CompositorNodeGlare'); out = ng.nodes.new('NodeGroupOutput')
    g.inputs['Type'].default_value = kind; g.inputs['Threshold'].default_value = threshold
    g.inputs['Strength'].default_value = strength; g.inputs['Size'].default_value = size
    try: g.inputs['Quality'].default_value = 'High'
    except Exception: pass
    ng.links.new(rl.outputs['Image'], g.inputs['Image']); ng.links.new(g.outputs[0], out.inputs[0])
    sc.compositing_node_group = ng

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
    gem = principled('LogoGem', '#FF2F86', rough=.15, emit=2.5, ecol='#FF3D8E')
    g = ico('Gem', rz*.34, gem, (x + rx*.1, .06, z - rz*.2), sub=1, rot=(20, 30, 10), scale=(1, .8, 1.15)); g.parent = root
    core = principled('LogoGemCore', '#FFE0EE', rough=.2, emit=12, ecol='#FFD0E6')
    c = ico('GemCore', rz*.13, core, (x + rx*.06, .0, z - rz*.1), sub=1); c.parent = root
    pl = point('GemLight', (x + rx*.1, .02, z - rz*.25), .35, '#FF5FA8', .05); pl.parent = root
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
        if ch == 'o':  # open the slab behind the burrow
            cut = cyl('cut', 1, 1, brown, rot=(90, 0, 0), n=64, smooth=False)
            cut.rotation_euler = (0, 0, 0)
            cut.data.transform(Matrix.Rotation(rad(90), 4, 'X')); cut.data.transform(Matrix.Diagonal((orx*.6 - .012, 1, orz*.6 - .012, 1)))
            cut.data.transform(M @ Matrix.Translation((ocx, .1, ocz)))
            bo = oo.modifiers.new('b', 'BOOLEAN'); bo.object = cut; bo.solver = 'EXACT'
            bpy.context.view_layer.objects.active = oo; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cut)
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


# ================================================================ strata block helpers (icon + key art)
def wave(x, base, amp, f, ph):
    return base + amp*math.sin(f*x + ph) + amp*.35*math.sin(2.3*f*x + ph*1.7)

def band(x0, x1, top, bot, n=80):
    """Closed XZ outline between two boundary functions top(x) and bot(x)."""
    xs = [x0 + (x1 - x0)*i/n for i in range(n + 1)]
    return [(x, top(x)) for x in xs] + [(x, bot(x)) for x in reversed(xs)]

def ribbon(pts, w):
    P = [Vector(p) for p in pts]; n = len(P); L, R = [], []
    for i in range(n):
        t = (P[min(i+1, n-1)] - P[max(i-1, 0)]).normalized(); nr = Vector((-t.y, t.x))
        L.append(P[i] + nr*w/2); R.append(P[i] - nr*w/2)
    return [(p.x, p.y) for p in L + R[::-1]]

def smooth_path(pts, k=8):
    P = [Vector(p) for p in pts]; out = []
    for i in range(len(P) - 1):
        p0 = P[max(i-1, 0)]; p1 = P[i]; p2 = P[i+1]; p3 = P[min(i+2, len(P)-1)]
        for s in range(k):
            t = s/k; out.append(.5*((2*p1) + (-p0 + p2)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (-p0 + 3*p1 - 3*p2 + p3)*t**3))
    out.append(P[-1]); return [(p.x, p.y) for p in out]

def apply_all(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    o.select_set(False); return o

def carve(o, cutter_outlines, y0, y1, wall_hex):
    """Boolean-cut a recessed pocket into the front face; the pocket walls get a darker version of the layer."""
    wall = principled('Wall_' + o.name, wall_hex, rough=.85)
    for k, outl in enumerate(cutter_outlines):
        c = prism('cut', outl, y0, y1, wall, bevel=0)
        bo = o.modifiers.new('b', 'BOOLEAN'); bo.object = c; bo.solver = 'EXACT'; bo.material_mode = 'TRANSFER'
        apply_all(o); bpy.data.objects.remove(c)
    return o

def flat_mat(name, hx, rough=.75, tex=None, tex_scale=1., tex_mix=.0, emit_hex=None):
    """Toy-like flat colour; optionally a whisper of the game's strata albedo for grain."""
    m = principled(name, hx, rough=rough)
    if tex and tex_mix > 0:
        nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (tex_scale,)*3
        L.new(tc.outputs['Object'], mp.inputs['Vector'])
        im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(STRATA_TEX, tex + '_albedo.png'), check_existing=True)
        im.projection = 'BOX'; im.projection_blend = .3
        L.new(mp.outputs['Vector'], im.inputs['Vector'])
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'OVERLAY' if False else 'MIX'
        mix.inputs['Factor'].default_value = tex_mix; mix.inputs['A'].default_value = lin(hx)
        L.new(im.outputs['Color'], mix.inputs['B']); L.new(mix.outputs['Result'], b.inputs['Base Color'])
        if emit_hex:
            mk = N.new('ShaderNodeTexImage'); mk.image = bpy.data.images.load(os.path.join(STRATA_TEX, tex + '_mask.png'), check_existing=True)
            mk.image.colorspace_settings.name = 'Non-Color'; mk.projection = 'BOX'; L.new(mp.outputs['Vector'], mk.inputs['Vector'])
            sp = N.new('ShaderNodeSeparateColor'); L.new(mk.outputs['Color'], sp.inputs['Color'])
            b.inputs['Emission Color'].default_value = lin(emit_hex)
            mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 6
            L.new(sp.outputs['Blue'], mm.inputs[0]); L.new(mm.outputs['Value'], b.inputs['Emission Strength'])
    return m

def gradient_plane(name, loc, size, top_hex, bot_hex, z0, z1, strength=1., mid=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    geo = N.new('ShaderNodeNewGeometry'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sx.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1
    L.new(sx.outputs['Z'], mr.inputs['Value'])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].color = lin(bot_hex); cr.elements[1].color = lin(top_hex)
    if mid: e = cr.elements.new(mid[0]); e.color = lin(mid[1])
    L.new(mr.outputs['Result'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], em.inputs['Color'])
    L.new(em.outputs['Emission'], N['Material Output'].inputs['Surface'])
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.transform(Matrix.Rotation(rad(90), 4, 'X') @ Matrix.Diagonal((size[0], size[1], 1, 1)))
    o = link(me, name, m); o.location = loc; return o

def cloud(loc, s=1., seed=0, m=None):
    rnd = random.Random(seed); m = m or principled('Cloud', '#FFFFFF', rough=1)
    parts = []
    for k, (dx, dz, r) in enumerate(((0, 0, 1), (-1.1, -.25, .72), (1.15, -.2, .8), (.5, .45, .75), (-.5, .35, .6), (1.9, -.35, .5), (-1.8, -.4, .45))):
        parts.append(sphere('cloud', r*s, m, (loc[0] + dx*s, loc[1] + rnd.uniform(-.2, .2)*s, loc[2] + dz*s), (1, .8, .9), 20, 12))
    return parts

def ensure_glow(root, mult):
    for o in root.children_recursive:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            m = sl.material
            if m and m.node_tree:
                b = m.node_tree.nodes.get('Principled BSDF')
                if b and b.inputs['Emission Strength'].default_value > 0:
                    b.inputs['Emission Strength'].default_value *= mult

# ================================================================ ICON
STRATA_ICON = [  # (name, colour, wall colour, top boundary)
    ('Sand', '#F5CF83', '#8E6A3A', lambda x: wave(x, 1.55, .16, 1.0, .4)),
    ('Clay', '#D86C3F', '#6A3020', lambda x: wave(x, .35, .2, .9, 2.0)),
    ('Loam', '#7A4E36', '#33201A', lambda x: wave(x, -1.05, .22, 1.2, 1.0)),
    ('Deep', '#4A2B57', '#261531', lambda x: wave(x, -2.55, .25, .8, 4.0)),
]

GUN_AT = ((1.8, -3, 2.35), -34, 11.6)
def icon_scene(with_gun=True, with_world=True, gun_only=False, gun_shrink=1.0):
    reset()
    ground = []
    if not gun_only:
        # sky behind
        gradient_plane('Sky', (0, 8, 4), (40, 14), '#5DBDEB', '#CDEFFA', 1.2, 6.5)
        for c in cloud((-3.3, 7, 3.7), .55, 1) + cloud((3.7, 7, 3.0), .42, 2): pass
        # strata slabs, each a bevelled prism; the burrow (shaft + cave) is carved out of all of them
        shaft = ribbon(smooth_path([(-1.05, 3.0), (-1.0, 1.4), (-1.3, .2), (-1.15, -1.2), (-.95, -2.2)], 6), .95)
        cave = [(x*1.7 - .75, z*1.15 - 3.05) for x, z in ellipse(0, 0, 1, 1, 48)]
        X0, X1 = -9, 9
        for i, (nm, hx, wall, top) in enumerate(STRATA_ICON):
            bot = STRATA_ICON[i+1][3] if i + 1 < len(STRATA_ICON) else (lambda x: -9)
            o = prism('S_' + nm, band(X0, X1, top, bot), 0, 4, flat_mat('M_' + nm, hx, .8), bevel=.07, seg=3)
            carve(o, [shaft, cave], -1, 2.4, wall)
            ground.append(o)
        # pebbles & shells pressed into the cut face for scale and toy charm
        rnd = random.Random(11)
        peb = [principled('Peb1', '#E7B26A', rough=.6), principled('Peb2', '#F6E3C0', rough=.5), principled('Peb3', '#A0532F', rough=.6),
               principled('Peb4', '#5A3826', rough=.6), principled('Peb5', '#8A6A9E', rough=.5)]
        spots = [(2.6, 1.0, 0), (3.9, .55, 1), (1.4, .75, 1), (3.2, -.4, 2), (-3.5, -.2, 2), (-3.9, .95, 0), (2.4, -1.75, 3), (4.0, -1.6, 3),
                 (-3.4, -1.8, 3), (1.6, -3.6, 4), (3.4, -3.3, 4), (-4.0, -3.4, 4), (.3, 1.0, 0), (-2.7, 1.1, 1)]
        for k, (x, z, mi) in enumerate(spots):
            pb = ico('peb', rnd.uniform(.15, .24), peb[mi], (x, -.02, z), (1.35, .55, .9), sub=2, jitter=.06, seed=k, rot=(0, rnd.uniform(0, 180), 0))
            shade_smooth(pb, 60)
        # the prize: a heartstone glowing in the cave
        g = load('Items/item_ore_heartstone_shard', (-.72, 1.2, -3.9), (0, 0, 8), 5.6, glow=1.0)
        point('CaveGlow', (-.75, 1.6, -3.4), 90, '#FF4FA0', .5)
        point('CaveGlow2', (-.75, -.2, -3.0), 25, '#FF8CC4', .3)
        # a couple of loose crystals on the cave floor
        for x, z, r, h in ((.55, -3.95, 15, '#FF7FC0'), (-2.1, -3.85, -20, '#B9A2FF')):
            cm = principled('Crys' + h, h, rough=.15, emit=1.2)
            cyl('crys', .18, .7, cm, (x, .7, z + .25), (0, r, 0), n=6, r2=.02, smooth=False)
        # sand spray where Old Bess bites
        sand = principled('Spray', '#F7D48F', rough=.6)
        for k, (x, z, r) in enumerate(((-2.3, 2.3, .2), (-2.0, 2.9, .14), (-2.75, 2.75, .11), (-1.75, 2.45, .1), (-2.5, 3.3, .09), (-.15, 1.9, .16), (.1, 2.35, .1), (-3.1, 2.2, .12))):
            ico('spray', r, sand, (x, -2.2, z), sub=1, jitter=.2, seed=k + 40, rot=(k*30, k*50, 0))
        # a little dune of dug sand and some beach grass on the lip of the shaft
        mound = principled('Mound', '#F7D28C', rough=.8)
        load('Env/dune_grass_a', (-3.9, 1.2, wave(-3.9, 1.55, .16, 1.0, .4) - .05), (0, 0, 20), 1.4)
        load('Env/dune_grass_b', (3.6, 1.5, wave(3.6, 1.55, .16, 1.0, .4) - .05), (0, 0, -30), 1.2)
    if with_gun:
        gun = load('Items/dig_gun', GUN_AT[0], (0, GUN_AT[1], -90), GUN_AT[2], glow=1.6)
        if gun_shrink != 1.0:  # shrink about the muzzle so it still bites the same spot
            bpy.context.view_layer.update()
            mz = next(o for o in gun.children_recursive if o.name.startswith('Muzzle')).matrix_world.translation.copy()
            gun.scale = (GUN_AT[2]*gun_shrink,)*3; gun.location = mz + (gun.location - mz)*gun_shrink
    world('#DDEBF5', .45)
    sun('Sun', (40, 0, -35), 3.0, '#FFF1DA', 6)
    area('Fill', (6, -12, 2), (0, 0, 0), 700, 10, '#D3E8FF')
    area('Rim', (-3, 6, 9), (0, 0, 2), 2500, 6, '#FFE7C4')

def pass_icon():
    icon_scene(); glare(.95, .6, .55)
    camera(*ICON_CAM[:2], ortho=ICON_CAM[2])
    render(os.path.join(RAW, 'icon.png'), (1024, 1024), samples=96)

ICON_CAM = ((0, -60, 7), (.15, 0, .2), 9.4)
ADAPT = 108/72  # Android adaptive layers are 108dp, the launcher shows the middle 72dp
def pass_back():
    icon_scene(with_gun=False); glare(.95, .6, .55)
    camera(*ICON_CAM[:2], ortho=ICON_CAM[2]*ADAPT)
    render(os.path.join(RAW, 'back.png'), (1024, 1024), samples=96)

def pass_front():
    icon_scene(gun_only=True, gun_shrink=.84)
    camera(*ICON_CAM[:2], ortho=ICON_CAM[2]*ADAPT)
    render(os.path.join(RAW, 'front.png'), (1024, 1024), transparent=True, samples=96)


# ================================================================ KEY ART: the island cut-away
def surface(x):
    """Ground height along the cut: flat town plateau, sloping beach down to the seabed on the left."""
    if x > -32: return 0.0
    if x < -50: return -9.0
    t = (x + 32)/-18; t = t*t*(3 - 2*t); return -9.0*t

STRATA = [  # (key, colour, texture, emission colour, top boundary)
    ('s1', '#F4CD8A', 's1', None, lambda x: surface(x)),
    ('s2', '#D87446', 's2', None, lambda x: wave(x, -11, .9, .09, .5)),
    ('s3', '#6E4A36', 's3', None, lambda x: wave(x, -21, 1.0, .08, 2.0)),
    ('s4', '#EBDDBB', 's4', None, lambda x: wave(x, -31, .9, .1, 4.0)),
    ('s5', '#3A3442', 's5', '#FF7A26', lambda x: wave(x, -42, 1.1, .07, 1.0)),
    ('s6', '#2A6A6A', 's6', '#5CFFB0', lambda x: wave(x, -53, 1.0, .09, 3.0)),
    ('s7', '#3A5468', 's7', None, lambda x: wave(x, -64, 1.0, .08, 5.0)),
    ('s8', '#5E4890', 's8', '#9FD8FF', lambda x: wave(x, -75, 1.0, .1, 2.5)),
    ('s9', '#4E7A6E', 's9', '#FFC864', lambda x: wave(x, -86, .9, .09, .2)),
    ('s10', '#F09ABD', 's10', '#FF6FA8', lambda x: wave(x, -96, 1.0, .08, 4.4)),
]
ISLAND = [(x*1.45, z) for x, z in ((-56, 8), (-56, -14), (-53, -40), (-47, -62), (-40, -80), (-31, -96), (-18, -108), (-2, -114), (14, -110), (28, -99),
          (38, -83), (46, -63), (52, -41), (56, -16), (56, 8))]
DEPTH = 52.0
SHAFT_X = 4.0
SHAFT_W = 7.0
POCKETS = {  # name: (cx, cz, rx, rz, depth)
    'fossil':  (-40, -36.5, 16, 6.0, 18),
    'fossil2': (40, -35.5, 8, 4.2, 12),
    'lava':    (41, -47, 15, 5.6, 18),
    'vent':    (-42, -47, 8, 4.2, 12),
    'moss':    (-33, -58, 15, 5.8, 18),
    'fleet':   (35, -69.5, 18, 6.6, 20),
    'crystal': (-29, -80.5, 13, 5.8, 18),
    'machine': (29, -90.5, 12, 5.6, 18),
    'heart':   (4, -103, 19, 9.0, 22),
}

def strata_mat(key, hx, tex, emit_hex, tile=13.0, tex_mix=.7):
    m = flat_mat('K_' + key, hx, .8, tex, 1/tile, tex_mix, emit_hex)
    b = m.node_tree.nodes['Principled BSDF']
    if key == 's7': b.inputs['Roughness'].default_value = .35
    if key == 's10': b.inputs['Roughness'].default_value = .4
    return m

def build_island():
    outline = smooth_path(ISLAND, 10)
    rnd = random.Random(5)
    outline = [(x + rnd.uniform(-.25, .25), z + rnd.uniform(-.25, .25)) for x, z in outline]
    shaft = [(SHAFT_X - SHAFT_W/2, 4), (SHAFT_X + SHAFT_W/2, 4), (SHAFT_X + SHAFT_W/2, -100), (SHAFT_X - SHAFT_W/2, -100)]
    pockets = [[(cx + x*rx, cz + z*rz) for x, z in ellipse(0, 0, 1, 1, 56)] for cx, cz, rx, rz, d in POCKETS.values()]
    # little side galleries from the shaft to each pocket
    galleries = []
    for name, (cx, cz, rx, rz, d) in POCKETS.items():
        if name in ('heart', 'fossil2', 'vent'): continue
        x0 = SHAFT_X; x1 = cx - math.copysign(rx*.7, cx - SHAFT_X)
        zf = cz - rz*.55
        galleries.append(ribbon(smooth_path([(x0, zf + 1.2), ((x0 + x1)/2, zf + .6), (x1, zf)], 6), 2.6))
    isl = prism('IslandCut', outline, -.01, DEPTH + .01, None, bevel=0)
    tunnel = principled('Tunnel', '#3E2A20', rough=.9)
    nt = tunnel.node_tree; N = nt.nodes; L = nt.links
    geo = N.new('ShaderNodeNewGeometry'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sx.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.9; mr.inputs['From Max'].default_value = -.3
    L.new(sx.outputs['Y'], mr.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = lin('#1E1411'); mx.inputs['B'].default_value = lin('#5E4230')
    L.new(mr.outputs['Result'], mx.inputs['Factor']); L.new(mx.outputs['Result'], N['Principled BSDF'].inputs['Base Color'])
    objs = []
    for i, (key, hx, tex, em, top) in enumerate(STRATA):
        bot = STRATA[i+1][4] if i + 1 < len(STRATA) else (lambda x: -130)
        o = prism('K_' + key, band(-90, 90, top, bot, 240), 0, DEPTH, strata_mat(key, hx, tex, em), bevel=.0)
        bo = o.modifiers.new('i', 'BOOLEAN'); bo.object = isl; bo.operation = 'INTERSECT'; bo.solver = 'EXACT'; apply_all(o)
        wall = '#' + ''.join('%02X' % int(int(hx[j:j+2], 16)*.2) for j in (1, 3, 5))
        cuts = []
        wm = strata_mat(key + 'w', wall, tex, None, tex_mix=.12)
        for (cx, cz, rx, rz, d), pk in zip(POCKETS.values(), pockets): cuts.append((('ell', cx, cz, rx, rz, d), d, wm))
        cuts.append((shaft, 6.5, tunnel)); cuts += [(g, 4.5, tunnel) for g in galleries]
        for outl, d, wm in cuts:
            if outl[0] == 'ell':  # caves are half-ellipsoids: a domed back wall and a scooped floor
                _, cx, cz, rx, rz, d = outl
                if cz - rz > top(cx) + 1 or cz + rz < bot(cx) - 1: continue
                c = sphere('cut', 1, wm, (cx, 0, cz), (rx, d, rz), 64, 32)
            else:
                zs = [p[1] for p in outl]
                if max(zs) < bot(0) - 14 or min(zs) > top(0) + 14: continue
                c = prism('cut', outl, -1, d, wm, bevel=0)
            bo = o.modifiers.new('b', 'BOOLEAN'); bo.object = c; bo.solver = 'EXACT'; bo.material_mode = 'TRANSFER'
            apply_all(o); bpy.data.objects.remove(c)
        shade_smooth(o, 30)
        objs.append(o)
    bpy.data.objects.remove(isl)
    # top of the sand gets the beach texture, sea on the left
    water = bpy.data.materials.new('Sea'); water.use_nodes = True; b = water.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin('#2FB4C8'); b.inputs['Roughness'].default_value = .08
    b.inputs['Alpha'].default_value = .78
    try: water.surface_render_method = 'BLENDED'
    except Exception: pass
    sea_out = [(x, -1.2) for x in [-84 + i*.5 for i in range(int(56/.5) + 1)]]
    sea_poly = sea_out + [(x, surface(x) - .05) for x in reversed([-84 + i*.5 for i in range(int(56/.5) + 1)])]
    sea = prism('Sea', [(x, z) for x, z in sea_poly], -.05, DEPTH + .05, water, bevel=0)
    clipper = prism('IslandCut', smooth_path(ISLAND, 10), -.2, DEPTH + .2, None, bevel=0)
    bo = sea.modifiers.new('i', 'BOOLEAN'); bo.object = clipper; bo.operation = 'INTERSECT'; bo.solver = 'EXACT'; apply_all(sea)
    bpy.data.objects.remove(clipper)
    return objs

def place(path, x, y, rz=0, s=1.0, z=None, glow=1.0, rx=0):
    zz = surface(x) if z is None else z
    return load(path, (x, y, zz), (rx, 0, rz), s, glow)

def build_town():
    place('Town/lift_tower', SHAFT_X, 3.6, 0, 1.5)
    place('Town/lot9_shed', -8, 8, 12, 1.2)
    place('Town/lot9_sign', 14, 1.6, -8, 1.2)
    place('Town/shop_sell', 26, 10, -8, 1.15)
    place('Town/shop_gear', 42, 9, -4, 1.1)
    place('Town/shop_bounty', 60, 8, -18, 1.15)
    place('Town/shop_museum', 34, 32, 0, 1.15)
    place('Town/shop_forge', 60, 28, -20, 1.1)
    place('Town/shop_mayor', 12, 24, 12, 1.15)
    place('Town/bounty_board', 52, 2.2, -6, 1.1)
    for x, y, r, k, sc in ((-14, 20, 30, 'b', 1.3), (18, 3, -40, 'a', 1.2), (70, 38, 160, 'b', 1.3), (50, 45, 70, 'c', 1.4),
                           (-16, 38, 200, 'a', 1.3), (52, 18, -110, 'c', 1.1), (-4, 44, 120, 'b', 1.2), (74, 6, 40, 'a', 1.2), (-22, 7, 10, 'c', 1.2)):
        place('Env/palm_' + k, x, y, r, sc)
    for x, y in ((34, 1.6), (48, 1.7), (64, 1.7)): place('Env/lantern_post', x, y, 0, 1.1)
    # beach and sea
    place('Env/umbrella_a', -31, 9, 0, 1.4); place('Env/umbrella_b', -35, 20, 30, 1.4)
    place('Env/beach_chair', -30, 5, -20, 1.5); place('Env/sandcastle', -38, 5, 0, 1.2)
    place('Env/beach_towel', -33, 14, 20, 1.4)
    place('Env/lifeguard_tower', -30, 34, 60, 1.3)
    for i, x in enumerate((-45, -51, -57)): place('Env/pier_section', x, 12, 90, 1.0, z=-1.1)
    place('Env/pier_end', -63, 12, 90, 1.0, z=-1.1)
    place('Env/boat_fishing', -58, 32, 35, 1.4, z=-1.6)
    place('Env/boat_dinghy', -46, 4, -60, 1.3, z=-1.25)
    place('Env/buoy', -72, 5, 0, 1.3, z=-1.4)
    place('Env/rock_b', -70, 38, 0, 4.0, z=-3.5); place('Env/rock_a', -63, 42, 40, 3.2, z=-2.6)
    place('Env/lighthouse', -70, 38, 20, 1.3, z=-1.2)
    place('Env/rock_b', -76, 20, 70, 2.2, z=-2.2)

def build_deep():
    P = POCKETS
    def L(path, loc, rot, sc, glow=1.0): return load(path, loc, rot, sc*(1.0 if 'ribs' in path else 1.2), glow)
    def floor(name): cx, cz, rx, rz, d = P[name]; return cz - rz*.86
    cx, cz, rx, rz, d = P['fossil']
    L('Deep/fossil_whale_ribs', (cx - 1, 7.5, floor('fossil') - .6), (0, 0, 8), 1.1)
    cx, cz, rx, rz, d = P['fossil2']
    L('Deep/ammonite_giant', (cx, 4.5, floor('fossil2') - .2), (0, 0, -12), 1.3)
    point('L_fossil', (cx, 2.5, cz + 1), 2500, '#FFE2B0', 1)
    point('L_fossil1', (P['fossil'][0], 3.5, P['fossil'][1] + 1), 9000, '#FFE2B0', 2)
    cx, cz, rx, rz, d = P['vent']
    L('Deep/steam_vent', (cx, 4.5, floor('vent') - .2), (0, 0, 20), 1.4, glow=1.5)
    L('Deep/basalt_columns_b', (cx + 3, 6.5, floor('vent') - .4), (0, 0, 0), .55, glow=1.5)
    point('L_vent', (cx, 2.5, cz), 4000, '#FF9A50', 1)
    cx, cz, rx, rz, d = P['lava']
    L('Deep/lava_pool', (cx - 2, 6, floor('lava') + .2), (0, 0, 0), 1.7, glow=1.6)
    L('Deep/basalt_columns_a', (cx + 8.5, 8, floor('lava') - .4), (0, 0, 30), .95, glow=1.5)
    L('Deep/basalt_columns_b', (cx - 10, 7, floor('lava') - .4), (0, 0, 180), .7, glow=1.5)
    point('L_lava', (cx, 3.5, cz - 1), 16000, '#FF7A30', 2)
    cx, cz, rx, rz, d = P['moss']
    L('Deep/glowshroom_a', (cx - 5, 6, floor('moss') - .3), (0, 0, 10), 1.45, glow=1.4)
    L('Deep/glowshroom_b', (cx + 6, 5, floor('moss') - .3), (0, 0, -30), 1.4, glow=1.4)
    L('Deep/glowshroom_c', (cx + .5, 3, floor('moss') - .2), (0, 0, 0), 1.3, glow=1.4)
    L('Deep/moss_curtain', (cx - 1, 8, cz + rz*.85), (0, 0, 0), 1.5, glow=1.3)
    point('L_moss', (cx, 3.5, cz), 12000, '#5CFFB0', 2)
    cx, cz, rx, rz, d = P['fleet']
    L('Deep/wreck_galleon', (cx + 1, 8.5, floor('fleet') + .9), (0, 0, -8), .68)
    L('Deep/wreck_anchor', (cx + 13, 4, floor('fleet') - .2), (0, 0, 30), 1.1)
    L('Deep/wreck_cannon', (cx - 9, 3.5, floor('fleet') - .2), (0, 0, -30), 1.1)
    L('Deep/wreck_barrel_pile', (cx - 10, 4, floor('fleet') - .2), (0, 0, 20), .9)
    point('L_fleet', (cx, 3.5, cz + 2), 9000, '#8FE3FF', 2)
    cx, cz, rx, rz, d = P['crystal']
    L('Deep/crystal_cluster_a', (cx - 4, 6, floor('crystal') - .4), (0, 0, 10), 1.35, glow=1.6)
    L('Deep/crystal_cluster_a', (cx + 8.5, 7, floor('crystal') - .4), (0, 0, 70), .9, glow=1.6)
    L('Deep/crystal_cluster_b', (cx + 4, 4, floor('crystal') - .3), (0, 0, -20), 1.3, glow=1.6)
    L('Deep/crystal_cluster_c', (cx + 7, 3, floor('crystal') - .2), (0, 0, 40), 1.3, glow=1.6)
    point('L_crystal', (cx, 3.5, cz), 12000, '#A9B8FF', 2)
    cx, cz, rx, rz, d = P['machine']
    L('Deep/machine_gear_giant', (cx + 1, 7, floor('machine') - .6), (0, 0, 0), .95, glow=1.5)
    L('Deep/machine_piston', (cx + 8.5, 5, floor('machine') - .3), (0, 0, -20), .9, glow=1.5)
    L('Deep/machine_pipe', (cx - 5.5, 3.5, floor('machine') - .2), (0, 0, 10), .9, glow=1.5)
    point('L_machine', (cx, 3.5, cz), 9000, '#FFC864', 2)
    cx, cz, rx, rz, d = P['heart']
    L('Deep/heartpearl', (cx, 9, floor('heart') - .2), (0, 0, 0), 2.4, glow=2.0)
    for dx, dy, r, sc in ((-8, 6, 20, 1.3), (8.5, 7, -30, 1.4), (-12, 10, 60, 1.1), (12.5, 10, -50, 1.0)):
        L('Deep/heart_tendril', (cx + dx, dy, floor('heart') - .3), (0, 0, r), sc, glow=2.0)
    point('L_heart', (cx, 3, cz + 1), 16000, '#FF5FA8', 3)
    point('L_heart2', (cx, 9, floor('heart') + 4.5), 4000, '#FFD0E6', 1)
    # the lift cage partway down the shaft and its cable
    load('Town/lift_cage', (SHAFT_X, 3.4, -33), (0, 0, 0), 1.5)
    cab = principled('Cable', '#2A2630', rough=.5)
    top = 12.75*1.5; bot = -33 + 2.98*1.5
    cyl('cable', .12, top - bot, cab, (SHAFT_X, 3.6 - 1.08*1.5, (top + bot)/2), n=8)
    # warm work lamps down the shaft wall
    lamp = principled('ShaftLamp', '#FFD58A', rough=.4, emit=14)
    for k, z in enumerate(range(-8, -98, -9)):
        x = SHAFT_X + (SHAFT_W/2 - .5)*(1 if k % 2 else -1)
        sphere('lamp', .45, lamp, (x, 1.2, z), u=12, v=8)
        point('L_sh%d' % k, (x*.6 + SHAFT_X*.4, 1.0, z), 220, '#FFC878', .4)

def islet(cx, y, cz, w, seed):
    rnd = random.Random(seed)
    pts = smooth_path([(-w, 1), (-w*.95, -w*.25), (-w*.6, -w*.6), (-w*.1, -w*.95), (w*.35, -w*.7), (w*.8, -w*.35), (w, -w*.05), (w, 1)], 8)
    pts = [(cx + x + rnd.uniform(-.15, .15)*w*.05, cz + z) for x, z in pts]
    cutter = prism('IsletCut', pts, y, y + w*.9, None, bevel=0)
    for i, (key, top, bot) in enumerate((('s1', 0, -w*.18), ('s2', -w*.18, -w*.38), ('s3', -w*.38, -w*.6), ('s4', -w*.6, -w*2))):
        k = STRATA[i]
        o = prism('islet', band(cx - w*1.2, cx + w*1.2, (lambda x, t=top: cz + t + .4*math.sin(x*.5 + seed)), (lambda x, b=bot: cz + b + .4*math.sin(x*.4 + seed*2)), 40),
                  y, y + w*.9, strata_mat(k[0], k[1], k[2], k[3]), bevel=0)
        bo = o.modifiers.new('i', 'BOOLEAN'); bo.object = cutter; bo.operation = 'INTERSECT'; bo.solver = 'EXACT'; apply_all(o)
    bpy.data.objects.remove(cutter)
    return cz

def sun_dir(name, d, energy, col, angle=5):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = energy; l.color = lin(col)[:3]; l.angle = rad(angle)
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector(d).normalized().to_track_quat('-Z', 'Y').to_euler(); return o

def key_scene():
    reset()
    build_island(); build_town(); build_deep()
    # two little floating islets out to the left for depth
    z = islet(-150, 40, -92, 15, 3); load('Env/palm_b', (-152, 47, -92), (0, 0, 30), 1.3); load('Env/dune_grass_a', (-141, 44, -92), (0, 0, 0), 1.8)
    load('Env/umbrella_a', (-158, 44, -92), (0, 0, 0), 1.6)
    z = islet(-118, -20, -40, 8, 7); load('Env/bucket_spade', (-118, -16, -40), (0, 0, 20), 3.0); load('Env/dune_grass_b', (-114, -15, -40), (0, 0, 0), 1.4)
    for (x, y, z, s_, sd) in ((-150, 80, -10, 7, 1), (120, 90, 22, 7, 2), (-120, 60, -60, 6, 3), (115, 50, -80, 6, 4), (-170, 70, -110, 8, 5), (98, 40, -2, 4, 6),
                              (-215, -10, -138, 13, 7), (-150, -40, -150, 10, 8), (-60, -60, -150, 9, 9), (-250, 60, -40, 8, 10), (70, -20, -152, 10, 11)):
        cloud((x, y, z), s_, sd)
    world('#CFE3F0', .3)
    sun_dir('Sun', (.45, .75, -.62), 3.0, '#FFF0D6', 4)
    area('Fill', (-60, -160, 10), (0, 0, -50), 7e5, 80, '#C9E2FF')
    area('Top', (0, 20, 160), (0, 20, 0), 1.2e5, 120, '#FFF6E6')

KEY_CAM = dict(loc=(98, -362, 41), look=(3, 20, -48), lens=45)
def pass_key():
    key_scene(); glare(1.2, .55, .6)
    cam = camera(KEY_CAM['loc'], KEY_CAM['look'], lens=KEY_CAM['lens'], shift=(-.205, .0))
    render(os.path.join(RAW, 'key.png'), (1920, 1080), transparent=True, samples=128)
    # social card: same scene, a touch wider crop at 1200x630
    cam.data.shift_x = -.19; cam.data.shift_y = .0; cam.data.lens = KEY_CAM['lens']*.97
    render(os.path.join(RAW, 'card.png'), (1200, 630), transparent=True, samples=128)

# ================================================================ main
PASSES = {'logo': pass_logo, 'icon': pass_icon, 'front': pass_front, 'back': pass_back, 'key': pass_key}
if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for p in (argv or list(PASSES)): PASSES[p]()
