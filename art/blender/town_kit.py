"""Burrowbay boardwalk-town / beach construction kit on top of common.py.
Conventions: metres, Z up, -Y is the front, pivot at base centre. Outlines for plate() are (x, z) pairs seen from the front.
Every model script calls make(name, sub, build) where build() returns {child_name: [objects]}; make() joins each list into one
named child, bakes vertex AO, gives box UVs, exports the FBX and renders a preview to art/previews/<sub>/<name>.png."""
import sys, os, zlib; sys.path.insert(0, os.path.dirname(__file__))
from common import *
import common

FONT = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Fonts', 'LilitaOne.ttf')
PREV = os.path.join(ROOT, 'art', 'previews')
R = random.uniform

PALETTE.update({
    # timber
    'Town_Plank':      ('#D6AE7E', .0, .28, 0), 'Town_PlankWarm': ('#C7965F', .0, .30, 0), 'Town_PlankGrey': ('#B3A796', .0, .24, 0),
    'Town_Timber':     ('#94603A', .0, .32, 0), 'Town_TimberDark': ('#5C3B26', .0, .34, 0), 'Town_Driftwood': ('#D3BC98', .0, .20, 0),
    'Town_DriftDark':  ('#8F806E', .0, .22, 0),
    # paint
    'Town_Seafoam':    ('#86DCC6', .0, .55, 0), 'Town_SeafoamDeep': ('#2FA992', .0, .55, 0), 'Town_Sky': ('#69C2EE', .0, .55, 0),
    'Town_SkyDeep':    ('#2C7FCB', .0, .55, 0), 'Town_Sunset': ('#FF8F4E', .0, .55, 0), 'Town_SunsetDeep': ('#E8602C', .0, .55, 0),
    'Town_Berry':      ('#DE4C83', .0, .55, 0), 'Town_BerryDeep': ('#A8305E', .0, .55, 0), 'Town_Lemon': ('#FFD84A', .0, .55, 0),
    'Town_LemonPale':  ('#FFEFA6', .0, .55, 0), 'Town_White': ('#FAF6EC', .0, .50, 0), 'Town_Cream': ('#F6E7C6', .0, .45, 0),
    'Town_Navy':       ('#27406E', .0, .55, 0), 'Town_Lilac': ('#B7A2E8', .0, .55, 0), 'Town_Red': ('#E2433F', .0, .55, 0),
    'Town_Green':      ('#58B85E', .0, .55, 0), 'Town_Teal': ('#1F8A92', .0, .55, 0),
    # roofs and metal
    'Town_RoofRed':    ('#D94B45', .0, .35, 0), 'Town_RoofTeal': ('#2E9C9A', .0, .35, 0), 'Town_RoofBlue': ('#3D78C4', .0, .35, 0),
    'Town_RoofPlum':   ('#7A4A8C', .0, .35, 0), 'Town_Corrugated': ('#A9C0CC', .7, .52, 0), 'Town_Rust': ('#B5643A', .4, .35, 0),
    'Town_Iron':       ('#3A3C48', .8, .45, 0), 'Town_Zinc': ('#C9D2D8', .8, .60, 0),
    # misc
    'Town_Chalk':      ('#2C3D36', .0, .12, 0), 'Town_ChalkLine': ('#EDEFE4', .0, .10, 0), 'Town_Cork': ('#C28F58', .0, .10, 0),
    'Town_Stone':      ('#B4A99C', .0, .25, 0), 'Town_StoneDark': ('#7C726B', .0, .25, 0), 'Town_Brick': ('#B8573F', .0, .25, 0),
    'Town_Soot':       ('#2A2427', .0, .15, 0), 'Town_Glass': ('#9EE0E6', .0, .95, 0), 'Town_GlassDark': ('#3D6E7E', .0, .92, 0),
    'Town_Interior':   ('#4A3A3A', .0, .20, 0), 'Town_Canvas': ('#F2E6CC', .0, .15, 0), 'Town_Rope': ('#D9B47A', .0, .15, 0),
    'Town_Ember':      ('#FF7A26', .0, .50, 6), 'Town_EmberHot': ('#FFC35A', .0, .50, 8), 'Town_Lamp': ('#FFF0B8', .0, .50, 8),
    'Town_Bulb':       ('#FFD98A', .0, .50, 5), 'Town_Smoke': ('#E9E4E0', .0, .10, 0),
    'Town_Frond':      ('#3DAA48', .0, .45, 0), 'Town_FrondDeep': ('#1F7F45', .0, .45, 0), 'Town_FrondLight': ('#78C93E', .0, .45, 0),
    'Town_Trunk':      ('#A07A52', .0, .22, 0), 'Town_TrunkDark': ('#6E5238', .0, .22, 0), 'Town_Grass': ('#9CC25A', .0, .30, 0),
    'Town_GrassDry':   ('#D2C277', .0, .25, 0), 'Town_Coconut': ('#5A3A24', .0, .30, 0),
    'Town_HullRed':    ('#D8423C', .0, .60, 0), 'Town_HullWhite': ('#F5F1E6', .0, .60, 0), 'Town_HullBlue': ('#2F6FB8', .0, .60, 0),
    'Town_RopeDark':   ('#B08A55', .0, .15, 0),
    'Town_Sandstone':  ('#F4D8A8', .0, .35, 0),
    'Town_Rock':       ('#A39381', .0, .28, 0), 'Town_RockDark': ('#6E6672', .0, .30, 0),
    'Town_DriftLog':   ('#B39876', .0, .22, 0),
    'Town_Towel':      ('#F5A3C0', .0, .10, 0),
    # town-project charms (town_projects.py): small glowing gems
    'Town_CharmRuby':  ('#FF4D6D', .1, .92, 3), 'Town_CharmSapphire': ('#4FC3FF', .1, .92, 3), 'Town_CharmJade': ('#52F5A8', .1, .92, 3),
})

# ---------------------------------------------------------------- primitives
def raw(V, F, m, ang=50, name='p'):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update(); return smooth(link(me, name, m), ang)
def place(o, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1)): return xform(o, loc, rot, scale)
def turn(P, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1)):
    for o in P: xform(o, loc, rot, scale)
    return P
def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)

def _dirs(t): return [Vector([(1 if h[0] == '+' else -1) if 'xyz'.index(h[1]) == i else 0 for i in range(3)]) for h in t.split()]
CELL = [1.4]
def cb(size, m, loc=(0,0,0), rot=(0,0,0), c=.025, hide='', seg=1, ang=50, cell=None):
    """Chamfered box, subdivided every `cell` metres so baked AO stays local. hide: faces left out ('+x -z' ...)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); cell = CELL[0] if cell is None else cell
    for ax in range(3):
        n = int(size[ax]/cell) if cell else 0
        if n > 0:
            es = [e for e in bm.edges if abs((e.verts[0].co-e.verts[1].co)[ax]) > 1e-6]
            bmesh.ops.subdivide_edges(bm, edges=es, cuts=n, use_grid_fill=True)
    bm.normal_update(); dirs = _dirs(hide); gone = lambda f: any(f.normal.dot(d) > .99 for d in dirs)
    if c:
        es = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < .5 and not any(gone(f) for f in e.link_faces)]
        bmesh.ops.bevel(bm, geom=es, offset=min(c, min(size)*.45), segments=seg, affect='EDGES', profile=.5); bm.normal_update()
    kill = [f for f in bm.faces if gone(f)]
    if kill: bmesh.ops.delete(bm, geom=kill, context='FACES')
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); return xform(smooth(link(me, 'b', m), ang), loc, rot)

def plate(outline, d, m, loc=(0,0,0), rot=(0,0,0), c=.015, side=True, back=False, ang=50):
    """Flat shape in XZ standing d proud of y=0 towards -Y, chamfered front edge."""
    P = [Vector((x, z)) for x, z in outline]; n = len(P); A = sum(P[i].x*P[(i+1) % n].y-P[(i+1) % n].x*P[i].y for i in range(n))
    if A < 0: P.reverse()
    c = min(c, d*.9) if side else c; Q = []
    for i in range(n):
        a, b = (P[i]-P[i-1]).normalized(), (P[(i+1) % n]-P[i]).normalized(); na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x)); t = na+nb; k = t.length
        Q.append(P[i]+(t/k*min(c*2.5, c/max(.35, k/2)) if k > 1e-4 else na*c))
    bm = bmesh.new(); front = [bm.verts.new((p.x, -d, p.y)) for p in Q]; ring = [bm.verts.new((p.x, -d+c, p.y)) for p in P]; f = bm.faces.new(front)
    for i in range(n): j = (i+1) % n; bm.faces.new((ring[i], ring[j], front[j], front[i]))
    if side and d-c > 1e-4:
        bk = [bm.verts.new((p.x, 0, p.y)) for p in P]
        for i in range(n): j = (i+1) % n; bm.faces.new((bk[i], bk[j], ring[j], ring[i]))
        if back: bm.faces.new(list(reversed(bk)))
    bmesh.ops.triangulate(bm, faces=[g for g in bm.faces if len(g.verts) > 4])
    bm.normal_update(); me = bpy.data.meshes.new('pl'); bm.to_mesh(me); bm.free(); return xform(smooth(link(me, 'pl', m), ang), loc, rot)
def slab(outline, d, m, loc=(0,0,0), rot=(0,0,0), c=.015):
    """Closed plate centred on y=0 (thickness d), both faces chamfered: free-standing cut-outs."""
    a = plate(outline, d/2, m, c=c, side=True); b = plate(outline, d/2, m, c=c, side=True); xform(b, rot=(0, 0, 180)); xform(b, scale=(-1, 1, 1)); b.data.flip_normals()
    return xform(join([a, b], 'sl'), loc, rot)
def rect(w, h, cx=0, cz=0): return [(cx-w/2, cz-h/2), (cx+w/2, cz-h/2), (cx+w/2, cz+h/2), (cx-w/2, cz+h/2)]
def rr(w, h, r, cx=0, cz=0, n=5): return rrect(w, h, r, n, cx, cz)
def disc(r, d, m, loc=(0,0,0), rot=(0,0,0), n=20, c=.012, side=True): return plate([(r*math.cos(2*math.pi*(i+.5)/n), r*math.sin(2*math.pi*(i+.5)/n)) for i in range(n)], d, m, loc, rot, c, side)
def stud(r, m, loc=(0,0,0), rot=(0,0,0), n=8, h=.6, rings=1):
    V = []; F = []
    for k in range(rings+1):
        t = k/(rings+1)*math.pi/2; V += [(r*math.cos(t)*math.cos(2*math.pi*i/n), -r*h*math.sin(t), r*math.cos(t)*math.sin(2*math.pi*i/n)) for i in range(n)]
    V.append((0, -r*h, 0)); L = len(V)-1
    for k in range(rings): F += [(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for i in range(n)]
    F += [(rings*n+i, rings*n+(i+1) % n, L) for i in range(n)]; return place(raw(V, F, m, 180), loc, rot)
def ball(r, m, loc=(0,0,0), scale=(1,1,1), u=12, v=8, rot=(0,0,0)): return sphere('s', r, m, loc, scale, rot, u, v)
def pole(p0, p1, r, m, n=10, r1=None):
    p0, p1 = Vector(p0), Vector(p1); d = p1-p0; o = cyl('c', r, d.length, m, (0, 0, 0), (0, 0, 0), .0, 1, n, r1)
    o.data.transform(Matrix.Translation((0, 0, d.length/2))); o.data.transform(d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()); o.data.transform(Matrix.Translation(p0)); return o
def beam(p0, p1, w, h, m, c=.02, up=(0, 0, 1)):
    """Rectangular timber from p0 to p1 (w across, h in the `up` direction)."""
    p0, p1 = Vector(p0), Vector(p1); d = p1-p0; L = d.length; o = cb((L, w, h), m, c=c)
    x = d.normalized(); u = Vector(up); y = u.cross(x)
    if y.length < 1e-4: y = Vector((0, 1, 0)).cross(x)
    y.normalize(); z = x.cross(y); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = (p0+p1)/2; o.data.transform(M); o.data.update(); return o
def rope(pts, r=.025, m='Town_Rope', n=8, sm=3): return tube('rp', pts, r, m, n, smooth_pts=sm)
def sag(p0, p1, drop, k=10):
    p0, p1 = Vector(p0), Vector(p1); return [p0.lerp(p1, i/k)-Vector((0, 0, drop*math.sin(math.pi*i/k))) for i in range(k+1)]

def text(s, h, depth, m, loc=(0,0,0), rot=(0,0,0), bv=.008, sp=1.04, res=1, align='CENTER', bres=0):
    """Front-facing (-Y) extruded letters, cap height ~h, standing from y=0 to y=-depth, centred on loc."""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.size = h/.70
    cu.extrude = max(.0005, depth/2-bv); cu.bevel_depth = bv; cu.bevel_resolution = bres; cu.align_x = align; cu.align_y = 'CENTER'; cu.resolution_u = res; cu.space_character = sp
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); active(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active
    me = o.data; me.transform(Matrix.Rotation(math.radians(90), 4, 'X')); me.materials.clear(); me.materials.append(mat(m))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=h*.003)
    ys = [v.co.y for v in bm.verts]; y1 = max(ys)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.y > y1-1e-4 for v in f.verts)], context='FACES')
    for v in bm.verts: v.co.y -= y1
    bm.to_mesh(me); bm.free(); o.name = 't'; return xform(smooth(o, 35), loc, rot)
def width(o): return max(v.co.x for v in o.data.vertices)-min(v.co.x for v in o.data.vertices)

# ---------------------------------------------------------------- architecture
PLANKS = ('Town_Plank', 'Town_PlankWarm', 'Town_Plank', 'Town_PlankGrey')
def deck(w, d, z, mats=PLANKS, board=.24, t=.06, along='x', gap=.012, jitter=.008, loc=(0,0,0)):
    """Plank floor: top at z. Planks run along `along`."""
    P = []; L, W = (w, d) if along == 'x' else (d, w); n = max(1, round(W/board)); bw = W/n
    for i in range(n):
        c = -W/2+bw*(i+.5); m = random.choice(mats); dz = R(-jitter, jitter*.3); s = (L+R(-.02, .02), bw-gap, t)
        o = cb(s if along == 'x' else (s[1], s[0], t), m, (0, c, z-t/2+dz) if along == 'x' else (c, 0, z-t/2+dz), (0, 0, 0), c=.012, hide='-z')
        P.append(o)
    return turn(P, loc)

def clap(w, h, m, holes=(), board=.26, t=.05, tilt=5, loc=(0,0,0), rot=(0,0,0), alt=None):
    """Clapboard skin on a wall face: horizontal overlapping boards facing -Y from y=0, bottom at z=0, split around holes
    given as (cx, cz, hw, hh) rectangles (cz = bottom of hole)."""
    P = []; n = max(1, round(h/board)); bh = h/n
    for i in range(n):
        z0, z1 = i*bh, (i+1)*bh; segs = [(-w/2, w/2)]
        for cx, cz, hw, hh in holes:
            if z1 > cz+.01 and z0 < cz+hh-.01:
                ns = []
                for a, b in segs:
                    if b <= cx-hw/2 or a >= cx+hw/2: ns.append((a, b)); continue
                    if a < cx-hw/2: ns.append((a, cx-hw/2))
                    if b > cx+hw/2: ns.append((cx+hw/2, b))
                segs = ns
        for a, b in segs:
            if b-a < .03: continue
            mm = alt if (alt and i % 2) else m
            P.append(cb((b-a, t, bh+.03), mm, ((a+b)/2, -t/2, z0+bh/2), (-tilt, 0, 0), c=.012, hide='+y'))
    return turn(P, loc, rot)

def wall(w, h, d, m, holes=(), loc=(0,0,0), rot=(0,0,0), c=.02):
    """Solid wall slab (thickness d along Y, front face at y=-d/2) with rectangular openings (cx, cz, hw, hh)."""
    hs = [rect(hw, hh, cx, cz+hh/2) for cx, cz, hw, hh in holes]
    o = prism('w', [(-w/2, 0), (w/2, 0), (w/2, h), (-w/2, h)], d, m, (0, 0, 0), (0, 0, 0), c, 1, holes=hs)
    densify(o, 1.2); return xform(o, loc, rot)

def densify(o, cell=1.2):
    """Grid-cut long faces of a flat-sided mesh so per-vertex AO stays local."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    mn = Vector([min(v.co[i] for v in bm.verts) for i in range(3)]); mx = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    for ax in range(3):
        n = int((mx[ax]-mn[ax])/cell)
        for k in range(1, n+1):
            co = [0, 0, 0]; co[ax] = mn[ax]+(mx[ax]-mn[ax])*k/(n+1); no = [0, 0, 0]; no[ax] = 1
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-5, plane_co=co, plane_no=no)
    bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def frame(w, h, t, d, m, loc=(0,0,0), rot=(0,0,0), sill=0, c=.012):
    """Rectangular trim frame around an opening of w x h (bottom centre at loc), profile t wide, d proud of the wall."""
    P = [cb((w+2*t, d, t), m, (0, -d/2, h+t/2), c=c), cb((t, d, h), m, (-w/2-t/2, -d/2, h/2), c=c), cb((t, d, h), m, (w/2+t/2, -d/2, h/2), c=c)]
    P.append(cb((w+2*t+2*sill, d+sill, t*(1.3 if sill else 1)), m, (0, -(d+sill)/2, -t*(1.3 if sill else 1)/2), c=c))
    return turn(P, loc, rot)
def window(w, h, m, loc=(0,0,0), rot=(0,0,0), panes=(2, 2), glass='Town_GlassDark', t=.09, shutters=None, box=None):
    P = frame(w, h, t, .08, m, sill=.04) + [cb((w, .03, h), glass, (0, .0, h/2), c=0, hide='+y')]
    for i in range(1, panes[0]): P.append(cb((.04, .05, h), m, (-w/2+w*i/panes[0], -.03, h/2), c=.008))
    for j in range(1, panes[1]): P.append(cb((w, .05, .04), m, (0, -.03, h*j/panes[1]), c=.008))
    if shutters:
        for s in (-1, 1):
            P.append(cb((w*.5, .05, h+.06), shutters, (s*(w*.75+t+.05), -.04, h/2), c=.015))
            for k in range(5): P.append(cb((w*.42, .03, .045), shutters, (s*(w*.75+t+.05), -.075, h*(k+.8)/6), (-25, 0, 0), .008))
    if box:   # flower box
        P += [cb((w+.1, .26, .2), box, (0, -.2, -.2), c=.02), cb((w, .2, .04), 'Soil', (0, -.2, -.1), c=0)]
        for k in range(int(w/.14)):
            x = -w/2+.07+k*.14; P += [ball(.07, random.choice(('Town_Frond', 'Town_FrondDeep')), (x, -.2+R(-.04, .04), -.04), (1, 1, .8), 8, 6)]
            if k % 2 == 0: P.append(ball(.045, random.choice(('Town_Berry', 'Town_Lemon', 'Town_White', 'Town_Sunset')), (x+R(-.02, .02), -.24, .02), u=8, v=6))
    return turn(P, loc, rot)

def roof(w, d, rise, m, over=.35, t=.14, rows=6, alt=None, ridge='Town_White', loc=(0,0,0), axis='y', ridge_r=.11):
    """Gable roof with shingle rows; eaves sit on z=0 at x=+-w/2. axis='y': ridge runs front-to-back (triangle gable faces -Y);
    'x': ridge runs left-right."""
    if axis == 'x': w, d = d, w
    ang = math.atan2(rise, w/2); L = (w/2+over)/math.cos(ang); D = d+2*over; S = [cb((L, D, t), m, (L/2, 0, -t/2), c=.03)]
    for k in range(rows):
        mm = alt if (alt and k % 2) else m
        S.append(cb((L/rows+.07, D+.06, .06), mm, (L*(k+.5)/rows, 0, .028), (0, -2.5, 0), c=.02, hide='-z'))
    lift = t/math.cos(ang)*0+.0
    for o in S: xform(o, (0, 0, 0), (0, math.degrees(ang), 0)); xform(o, (0, 0, rise+lift))
    P = S+[mirror_copy(o, 0) for o in S]
    P.append(cyl('rd', ridge_r, D+.12, ridge, (0, 0, rise+.05), (90, 0, 0), .0, 1, 12))
    if axis == 'x': turn(P, rot=(0, 0, 90))
    return turn(P, loc)

def gable_end(w, rise, m, loc=(0,0,0), rot=(0,0,0), d=.1):
    """The triangle under a gable roof, facing -Y. A roof needs one at each end, or you look straight through under it."""
    return place(plate([(-w/2, 0), (w/2, 0), (0, rise)], d, m, c=.02), loc, rot)

def awning(w, proj, drop, mats, loc=(0,0,0), rot=(0,0,0), n=None, scallop=True, arms='Town_White', t=.04):
    """Striped canvas awning off a wall at y=0 (top edge at loc z), sloping down to y=-proj. Scalloped valance."""
    P = []; n = n or max(3, round(w/.42)); sw = w/n; L = math.hypot(proj, drop); a = math.degrees(math.atan2(drop, proj))
    for i in range(n):
        x = -w/2+sw*(i+.5); m = mats[i % len(mats)]
        o = cb((sw+.002, L, t), m, (0, 0, 0), c=.012, cell=0); xform(o, (0, -L/2, 0), (a, 0, 0)); xform(o, (x, 0, 0)); P.append(o)
        if scallop:
            pts = [(-sw/2, 0), (sw/2, 0)] + [(sw/2*math.cos(math.pi*k/6), -.08-.14*math.sin(math.pi*k/6)) for k in range(7)]
            P.append(place(slab(pts, .03, m, c=.008), (x, -proj-.002, -drop)))
    # valance band
    P += [cb((w+.04, .04, .1), mats[0], (0, -proj-.002, -drop-.03), c=.012)]
    if arms:
        for s in (-1, 1): P += [pole((s*(w/2-.05), 0, -drop-.45), (s*(w/2-.05), -proj+.02, -drop-.04), .03, arms, 8)]
    return turn(P, loc, rot)

def bunting(p0, p1, drop, mats, n=None, flag=.26, loc=(0,0,0)):
    pts = sag(p0, p1, drop, 16); P = [tube('bl', pts, .008, 'Town_White', 5)]; L = (Vector(p1)-Vector(p0)).length; n = n or int(L/.36)
    d = (Vector(p1)-Vector(p0)).normalized(); rz = math.degrees(math.atan2(d.y, d.x))
    for i in range(n):
        t = (i+.5)/n; p = Vector(p0).lerp(Vector(p1), t)-Vector((0, 0, drop*math.sin(math.pi*t)))
        o = slab([(-flag*.45, 0), (flag*.45, 0), (0, -flag)], .012, mats[i % len(mats)], c=.003); xform(o, p+Vector((0, 0, -.005)), (R(-6, 6), 0, rz)); P.append(o)
    return turn(P, loc)

def bulbs(p0, p1, drop, n, r=.05, wire='Town_Iron', glow='Town_Bulb'):
    pts = sag(p0, p1, drop, 16); P = [tube('w', pts, .006, wire, 5)]
    for i in range(n):
        t = (i+.5)/n; p = Vector(p0).lerp(Vector(p1), t)-Vector((0, 0, drop*math.sin(math.pi*t)))
        P += [cyl('bs', .018, .04, 'Town_Iron', p-Vector((0, 0, .02)), n=8, bv=0), ball(r, glow, p-Vector((0, 0, .02+r)), (1, 1, 1.2), 10, 7)]
    return P

def sign_board(w, h, face, trim, loc=(0,0,0), rot=(0,0,0), d=.08, r=.12):
    return turn([plate(rr(w, h, r), d, trim, c=.025, back=True), plate(rr(w-.14, h-.14, max(.02, r-.06)), .03, face, (0, -d+.004, 0), c=.012, side=False)], loc, rot)

def lantern(m='Town_Iron', glow='Town_Lamp', loc=(0,0,0), k=1.0):
    P = [cyl('lb', .09, .04, m, (0, 0, .02), n=10, bv=0), cyl('lg', .07, .22, glow, (0, 0, .15), n=8, bv=0), cyl('lt', .11, .05, m, (0, 0, .285), n=10, bv=0, r2=.04), ball(.03, m, (0, 0, .33), u=8, v=6)]
    for i in range(4): a = math.pi/4+i*math.pi/2; P.append(cyl('lp', .008, .24, m, (.08*math.cos(a), .08*math.sin(a), .16), n=5, bv=0))
    return turn(P, loc, scale=(k, k, k))

# ---------------------------------------------------------------- finishing, export, preview
def finish(objs):
    for o in objs:
        active(o); md = o.modifiers.new('w', 'WEIGHTED_NORMAL'); md.keep_sharp = True; md.weight = 60; bpy.ops.object.modifier_apply(modifier=md.name)
def bake(objs, dist=.5, rays=24, strength=1.0, ground=None, others=None, floor=.38):
    finish(objs); bake_ao(objs, dist, rays, strength, ground, others)
    for o in objs:
        me = o.data
        if 'Col' not in me.color_attributes: continue
        att = me.color_attributes['Col'].data
        for p in me.polygons:
            L = [me.vertices[v].co for v in p.vertices]; mx = max((L[i]-L[i-1]).length for i in range(len(L))); thin = p.area/max(mx, 1e-6)*(2 if len(L) == 3 else 1); k = max(.0, min(1, (.07-thin)/.045))
            for li in p.loop_indices: c = att[li].color_srgb; att[li].color_srgb = (max(floor, c[0]), c[1]*k, c[2], 1)

def names():
    return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def want(n):
    a = names(); return not a or n in a

def bounds(objs):
    vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)])

def show(path, objs, view=(1.0, -1.45, .72), look=None, lens=40, dist=None, ground=True, bg='#A6DDF2', size=(1000, 760), gz=0.0, gmat='Sand', lookf=.42):
    mn, mx = bounds(objs); c = (mn+mx)/2; rad = (mx-mn).length/2
    look = Vector(look) if look else Vector((c.x, c.y, mn.z+(mx.z-mn.z)*lookf))
    dist = dist or rad*(2.9 if rad > 2 else 3.5)*(lens/40)
    cam = look+Vector(view).normalized()*dist; extra = []
    if ground:
        g = cyl('ground', max(30, rad*6), .02, gmat, (c.x, c.y, gz-.011), n=48, bv=0); extra.append(g)
        a = g.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        for d in a.data: d.color = (1, 1, 1, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc = bpy.context.scene
    try: sc.eevee.use_shadows = True
    except Exception: pass
    preview(path, tuple(cam), tuple(look), lens, size, bg)
    for o in extra: bpy.data.objects.remove(o)

def make(name, sub, build, view=(1.0, -1.45, .72), lens=40, dist=None, look=None, ao=.6, rays=24, ground=0.0, extra_views=(), gz=0.0, gmat='Sand', lookf=.42):
    if not want(name): return
    reset(); random.seed(zlib.crc32(name.encode()))
    parts = build(); objs = []
    for n, P in parts.items():
        P = [p for p in P if p is not None]
        if not P: continue
        objs.append(join(P, n))
    for o in objs:
        pm = {}
        for p in o.data.polygons: k = o.material_slots[p.material_index].material.name; pm[k] = pm.get(k, 0)+len(p.vertices)-2
        print('  part', o.name, tris(o), sorted(pm.items(), key=lambda x: -x[1])[:6])
    bake(objs, ao, rays, ground=ground)
    for o in objs: uv_box(o, .5)
    export(name, objs, sub)
    mn, mx = bounds(objs); print(f'SIZE {name} w={mx.x-mn.x:.2f} d={mx.y-mn.y:.2f} h={mx.z-mn.z:.2f} min=({mn.x:.2f},{mn.y:.2f},{mn.z:.2f}) children={[o.name for o in objs]}')
    show(os.path.join(PREV, sub, name+'.png'), objs, view, look, lens, dist, gz=gz, gmat=gmat, lookf=lookf)
    for i, v in enumerate(extra_views): show(os.path.join(PREV, sub, f'{name}_v{i+2}.png'), objs, v.get('view', view), v.get('look'), v.get('lens', lens), v.get('dist'), gz=gz)
    return objs

# ---------------------------------------------------------------- buildings
SIDES = {'front': (0, -1, 0), 'right': (1, 0, 90), 'back': (0, 1, 180), 'left': (-1, 0, -90)}
def shack(w, d, h, paint, trim='Town_White', inner='Town_Cream', holes=None, z0=0., wt=.16, alt=None, corner=.2, board=.26, clap_sides=('front', 'right', 'back', 'left')):
    """Clapboard box: structural walls (inner colour) with openings, painted clapboard skin outside, trim corner posts.
    holes: {side: [(cx, cz, hw, hh), ...]} in metres, cz from the floor (z0). Returns a list of objects."""
    holes = holes or {}; P = []
    for k, (sx, sy, rz) in SIDES.items():
        L = w if sx == 0 else d; off = (d if sx == 0 else w)/2; hs = holes.get(k, ())
        o = wall(L-2*wt+.02, h, wt, inner, hs, (0, wt/2, 0)); xform(o, (0, -off, z0)); xform(o, rot=(0, 0, rz)); P.append(o)
        if k in clap_sides:
            hz = [(cx, cz, hw+.02, hh) for cx, cz, hw, hh in hs]
            S = clap(L-.02, h, paint, hz, board=board, alt=alt)
            for o in S: xform(o, (0, -off+.005, z0)); xform(o, rot=(0, 0, rz))
            P += S
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(cb((corner, corner, h+.04), trim, (sx*(w/2+.02-corner/2+.03), sy*(d/2+.02-corner/2+.03), z0+h/2), c=.02))
    for sx, sy, rz in SIDES.values():   # top and bottom trim bands
        L = w if sx == 0 else d; off = (d if sx == 0 else w)/2
        for z, hh in ((z0+h-.09, .18), (z0+.08, .16)):
            o = cb((L+.06, .08, hh), trim, (0, -off-.03, z), c=.015, hide='+y'); xform(o, rot=(0, 0, rz)); P.append(o)
    return P

def door(w, h, m, loc=(0,0,0), rot=(0,0,0), trim='Town_White', knob='Brass', port=True, glass='Town_GlassDark'):
    P = frame(w, h, .12, .1, trim) + [cb((w, .07, h), m, (0, -.02, h/2), c=.02, hide='+y')]
    for zz in ((.18, h*.42),) + (((h*.48, h*.92),) if not port else ()):
        P.append(cb((w*.7, .03, zz[1]-zz[0]), m, (0, -.07, (zz[0]+zz[1])/2), c=.02))
    if port:
        P += [lathe_ring('pr', .2, .045, knob, (0, -.07, h*.72), (90, 0, 0), 20, 6, (1, 1, 1)), disc(.19, .03, glass, (0, -.05, h*.72), (0, 0, 0), 16, .005)]
    P += [ball(.045, knob, (w*.36, -.1, h*.47), u=10, v=6), cb((.04, .03, .14), knob, (w*.36, -.07, h*.47), c=.01)]
    return turn(P, loc, rot)

def set_origin(o, p):
    p = Vector(p); o.data.transform(Matrix.Translation(-p)); o.location = p; return o

def plane_uv(o, axis='y'):
    """0..1 UVs across the object's front (-Y) face: for boards the game draws on."""
    me = o.data
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    xs = [v.co.x for v in me.vertices]; zs = [v.co.z for v in me.vertices]; x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs); uv = me.uv_layers[0].data
    for lp in me.loops: c = me.vertices[lp.vertex_index].co; uv[lp.index].uv = ((c.x-x0)/(x1-x0), (c.z-z0)/(z1-z0))

SHELLS = ('Shell_Pink', 'Town_Cream', 'Town_Sunset', 'Town_Lilac', 'Town_White', 'Coral_Orange')
def shell(r, m, loc=(0,0,0), rot=(0,0,0), kind=0):
    """Tiny shell: 0 = scallop fan, 1 = conch cone."""
    if kind == 0:
        o = lathe('sc', [(0, 0), (r, r*.1), (r*.55, r*.34), (0, r*.38)], m, n=7, angle=60)
        for v in o.data.vertices: a = math.atan2(v.co.y, v.co.x); v.co.z += r*.06*math.cos(a*8)*(math.hypot(v.co.x, v.co.y)/r)
        o.data.transform(Matrix.Diagonal((1, .85, 1, 1)))
    else:
        o = lathe('cn', [(0, 0), (r*.75, r*.6), (r*.4, r*1.4), (0, r*2.2)], m, n=6, angle=60); o.data.transform(Matrix.Rotation(math.radians(80), 4, 'Y'))
    return place(o, loc, rot)
def shell_pile(w, d, h, loc=(0,0,0), n=None, base='Sand', mats=SHELLS):
    """Mound of shells w x d, peak h (base at z=0)."""
    P = [place(lathe('mp', [(0, h*.92), (.5, h*.75), (1, .0)], base, n=12, angle=180), scale=(w/2, d/2, 1))]
    n = n or int(w*d*60)
    for i in range(n):
        u, v = R(-1, 1), R(-1, 1)
        if u*u+v*v > 1: continue
        rr_ = u*u+v*v; z = h*.92*(1-rr_**.9)+.005; P.append(shell(R(.035, .06), random.choice(mats), (u*w/2*.95, v*d/2*.95, z), (R(-25, 25), R(-25, 25), R(0, 360)), 0 if random.random() < .75 else 1))
    return turn(P, loc)

def crate(w, d, h, m='Town_PlankWarm', loc=(0,0,0), rz=0, slat='Town_Timber', open_top=True):
    P = [cb((w, d, h), m, (0, 0, h/2), c=.02, hide='+z' if open_top else '')]
    for sx, sy, rz2, L in ((0, -1, 0, w), (0, 1, 180, w), (1, 0, 90, d), (-1, 0, -90, d)):
        off = (d if sx == 0 else w)/2
        for z in (.06, h-.06): o = cb((L+.02, .03, .07), slat, (0, -off-.012, z), c=.01, hide='+y'); xform(o, rot=(0, 0, rz2)); P.append(o)
    if open_top: P.append(cb((w-.04, d-.04, .02), 'Town_TimberDark', (0, 0, h-.08), c=0))
    return turn(P, loc, (0, 0, rz))

def barrel(r=.32, h=.9, m='Town_Timber', band='Town_Iron', loc=(0,0,0), lid=True):
    P = [lathe('br', [(0, 0), (r*.86, 0), (r, h*.5), (r*.86, h), (0, h)] if lid else [(r*.86, 0), (r, h*.5), (r*.86, h)], m, n=16, angle=30)]
    for z in (.1, .32, .68, .9): t = z; rz = r*(.86+.14*math.sin(math.pi*t)); P.append(lathe_ring('bb', rz+.008, .012, band, (0, 0, h*t), (0, 0, 0), 18, 4, (1, 1, 1)))
    return turn(P, loc)

def corrugated(w, L, m, amp=.025, period=.14, loc=(0,0,0), rot=(0,0,0), t=.012):
    """Wavy metal sheet in the XY plane (waves across X), double sided."""
    nx = int(w/period*4); V = []; F = []; ny = max(1, int(L/2.0))
    for j in range(ny+1):
        for i in range(nx+1):
            x = -w/2+w*i/nx; V.append((x, -L/2+L*j/ny, amp*math.sin(2*math.pi*x/period)))
    for j in range(ny):
        for i in range(nx): a = j*(nx+1)+i; F.append((a, a+1, a+nx+2, a+nx+1))
    top = raw(V, F, m, 60); bot = raw([(x, y, z-t) for x, y, z in V], [tuple(reversed(f)) for f in F], m, 60)
    edge = [cb((w, .03, .03), m, (0, s*L/2, -t/2), c=.008, cell=0) for s in (-1, 1)]
    return turn([top, bot]+edge, loc, rot)

def gear_outline(r, teeth, depth=None, hole=0, k=4):
    depth = depth or r*.2; pts = []
    for i in range(teeth):
        a = 2*math.pi*i/teeth; da = 2*math.pi/teeth
        for t, rr_ in ((0, r-depth), (.18, r-depth), (.3, r), (.7, r), (.82, r-depth)):
            pts.append(((rr_)*math.cos(a+da*t), (rr_)*math.sin(a+da*t)))
    return pts

def stones(w, h, loc=(0,0,0), rot=(0,0,0), mats=('Town_Stone', 'Town_Stone', 'Town_StoneDark'), row=.32, d=.12, holes=()):
    """Rough stone block facing (front -Y from y=0), bottom at z=0, split around holes (cx, cz, hw, hh)."""
    P = []; n = max(1, round(h/row)); rh = h/n
    for j in range(n):
        x = -w/2 - (R(.1, .3) if j % 2 else 0); z0 = j*rh
        while x < w/2-.02:
            bw = R(.35, .62); a, b = max(-w/2, x), min(w/2, x+bw); x += bw
            if b-a < .08: continue
            cxm = (a+b)/2
            if any(abs(cxm-cx) < hw/2+.05 and z0+rh > cz and z0 < cz+hh for cx, cz, hw, hh in holes): continue
            P.append(cb((b-a-.03, d+R(-.02, .02), rh-.03), random.choice(mats), (cxm, -d/2, z0+rh/2), (0, R(-2, 2), 0), c=.035, seg=1, hide='+y', cell=0))
    return turn(P, loc, rot)

def smoke(loc, n=5, k=1.0):
    P = []
    for i in range(n):
        t = i/(n-1); P.append(ball((.22+.2*t)*k, 'Town_Smoke', (loc[0]+.25*math.sin(t*3)*k+.4*t*k, loc[1]+.1*t, loc[2]+(.1+1.2*t*(1+t*.4))*k), (1, 1, .85), 12, 8))
    return P

def paint_by(o, m2, test):
    """Give faces whose centre passes test(centre) a second material."""
    o.data.materials.append(mat(m2)); k = len(o.data.materials)-1
    for p in o.data.polygons:
        if test(p.center): p.material_index = k
    return o

def life_ring(r=.34, loc=(0,0,0), rot=(90, 0, 0), a='Town_Red', b='Town_White'):
    o = lathe_ring('lr', r, r*.28, a, (0, 0, 0), (0, 0, 0), 32, 10, (1, 1, 1))
    paint_by(o, b, lambda c: (math.degrees(math.atan2(c.y, c.x))+360+22.5) % 90 < 45)
    P = [o, tube('lrr', [(r*1.3*math.cos(i*math.pi/12), r*1.3*math.sin(i*math.pi/12), 0) for i in range(24)], .012, 'Town_Rope', 5, closed=True)]
    return turn(P, loc, rot)

def rock(r, m='Rock_Beach', seed=0, sq=.7, sub=2, rough=.18, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1), flat=.25):
    """Rounded boulder: noisy icosphere, flattened bottom."""
    random.seed(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    ph = [R(0, 6.28) for _ in range(6)]
    for v in bm.verts:
        d = v.co.normalized(); n = 1+rough*(.5*math.sin(d.x*3+ph[0])*math.sin(d.y*3+ph[1])+.3*math.sin(d.z*5+ph[2])+.2*math.sin((d.x+d.y)*7+ph[3]))
        v.co = d*r*n; v.co.z *= sq
        if v.co.z < -r*sq*flat: v.co.z = -r*sq*flat + (v.co.z+r*sq*flat)*.15
    for v in bm.verts: v.co.z += r*sq*flat
    me = bpy.data.meshes.new('rk'); bm.to_mesh(me); bm.free(); o = link(me, 'rk', m); smooth(o, 180)
    return xform(o, loc, rot, scale)
