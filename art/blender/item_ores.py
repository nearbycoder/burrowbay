"""The 24 ores: item_ore_<id>.fbx, one mesh each, pivot at the centroid, under 1.5k tris (they are instanced a lot).
Run: blender -b --factory-startup -P art/blender/item_ores.py   (ONLY=copper,gold ...)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from item_kit import *

_lathe = lathe
def lathe(*a, **k):
    k.setdefault('seg_max', 0); return _lathe(*a, **k)    # ores stay lean: no extra AO rings
PALETTE.update({'Item_SeaGlassW': ('#E6FFF4', .0, .92, .2), 'Item_Mossy': ('#3F7D5C', .0, .30, 0), 'Item_GeodeIn': ('#EDE4F4', .0, .50, 0),
                'Item_PlatinumDk': ('#B7BDC9', 1., .85, 0)})
IDS = ['sea_glass', 'sand_dollar', 'coal', 'copper', 'tin', 'amber', 'iron', 'silver', 'pearl', 'gold', 'coralite', 'obsidian', 'ruby',
       'glowcap_emerald', 'moonstone', 'doubloon', 'platinum', 'sapphire', 'amethyst', 'mythril', 'aurum_gear', 'starmetal', 'heartstone_shard', 'prismite']

def up_dirs(n, seed, zmin=.35, spread=1.0):
    R_ = random.Random(seed); D = []
    for i in range(n):
        a = TAU*i/n+R_.uniform(-.4, .4); z = R_.uniform(zmin, 1); rr = math.sqrt(max(0, 1-z*z))*spread
        D.append(Vector((rr*math.cos(a), rr*math.sin(a), z)).normalized())
    return D
def on_surface(base, d, r_guess):
    """Point on a mesh along direction d from the origin (ray from outside)."""
    bpy.context.view_layer.update(); o = Vector(d)*r_guess*3; hit, loc, nor, _ = base.ray_cast(o, -Vector(d))
    return (loc, nor) if hit else (Vector(d)*r_guess, Vector(d))
def stud(base, d, r, m, flat_=.45, sink=.35, u=10, v=6, r_guess=.2):
    loc, nor = on_surface(base, d, r_guess); s = sphere('st', r, m, (0, 0, 0), (1, 1, flat_), u=u, v=v)
    return aim(s, loc-nor*r*flat_*sink, nor)
def facemat(o, m, pick):
    o.data.materials.append(mat(m)); k = len(o.data.materials)-1
    for i, p in enumerate(o.data.polygons):
        if pick(i, p): p.material_index = k
    return o
def wobble(o, amt, seed, freq=18):
    R_ = random.Random(seed); ph = [R_.uniform(0, 9) for _ in range(3)]
    return deform(o, lambda v: v*(1+amt*math.sin(v.x*freq+ph[0])*math.sin(v.y*freq+ph[1])*math.sin(v.z*freq+ph[2])))
def base_rock(r, m, seed, sc=(1, 1, .62), z=0, ico=2, jit=.20):
    ico = max(ico, 2)
    o = rock('rk', r, m, seed, jitter=jit, scale=sc, ico=ico); xform(o, (0, 0, z)); return o

def finish(id_, parts, view=None, target=1500):
    o = join(list(flatten(parts)), 'item_ore_'+id_)
    recentre([o]); weighted(o)
    t = tris([o])
    if t > target: print(f'WARN {id_} tris {t} > {target}')
    fin('item_ore_'+id_, [o], icon='ore_'+id_, view=view, ao=.06, rays=32)

def build(id_):
    reset(); P = []; R_ = random.Random(hash(id_) % 1000)
    if id_ == 'sea_glass':
        for i, (m, p, s, rt) in enumerate([('Item_SeaGlass', (0, 0, 0), (.11, .08, .055), (8, -6, 20)), ('Item_SeaGlassB', (.09, .05, .02), (.075, .06, .045), (-12, 18, -40)),
                                           ('Item_SeaGlassW', (-.085, .05, .01), (.065, .05, .04), (20, 8, 70)), ('Item_SeaGlass', (-.02, -.07, .03), (.06, .045, .036), (-5, -22, 5))]):
            o = sphere('g', 1, m, (0, 0, 0), s, u=14, v=10); wobble(o, .10, i, 30); xform(o, p, rt); P.append(o)
    elif id_ == 'sand_dollar':
        def dollar(r, loc, rot):
            prof = [(0, -.010), (r*.92, -.010), (r, -.004), (r*1.0, .004), (r*.92, .010), (r*.6, .018), (r*.25, .022), (0, .023)]
            def zf(q):
                for (r0, z0), (r1, z1) in zip(prof[3:], prof[4:]):
                    if r1 <= q <= r0: return z0+(z1-z0)*(r0-q)/(r0-r1)
                return prof[-1][1]
            Q = [lathe('sd', prof, 'Item_SandDollar', n=26, angle=60)]
            for i in range(5):
                a = 90+72*i; out = [(r*(.16+.62*t), r*.115*math.sin(math.pi*t)**.8) for t in [k/8 for k in range(9)]]
                for side in (1, -1):
                    pts = out if side > 0 else [(x, -y) for x, y in out[::-1]]
                    pt = prism('pt', [(x, y+side*r*.02) for x, y in pts] + [(x, side*r*.02+side*.0) for x, _ in pts[::-1]][1:-1], .004, 'Item_SandDollarDk', bv=0)
                    xform(pt, rot=(-90, 0, 0)); deform(pt, lambda v: Vector((v.x, v.y, zf(math.hypot(v.x, v.y))+.0015+v.z*.3))); xform(pt, rot=(0, 0, a)); Q.append(pt)
            Q.append(cyl('c', r*.07, .006, 'Item_SandDollarDk', (0, 0, prof[-1][1]), n=10, bv=.0015, seg=1))
            return place(Q, loc, rot)
        P += dollar(.125, (0, 0, 0), (-10, 4, 0)); P += dollar(.085, (.075, .085, .045), (38, -14, 25))
    elif id_ == 'coal':
        for i, (p, r, sc) in enumerate([((0, 0, 0), .10, (1.1, .9, .85)), ((.10, .05, -.02), .07, (1, .9, .9)), ((-.09, .06, -.025), .065, (1, 1, .8)), ((.01, -.09, -.03), .055, (1, 1, .9))]):
            o = rock('c', r, 'Item_Coal', 10+i, jitter=.24, scale=sc, ico=2); xform(o, p); facemat(o, 'Item_CoalShine', lambda k, f: R_.random() < .35); P.append(o)
    elif id_ == 'copper':
        b = nugget('cu', .105, 'Item_Copper', seed=4, lumps=7, spread=.62, scale=(1.15, .95, .8), target=760); P.append(b)
        for d in up_dirs(13, 3, -.5): P.append(stud(b, d, R_.uniform(.009, .017), 'Item_Patina', .30, .55, 7, 4))
    elif id_ == 'tin':
        P.append(base_rock(.12, 'Item_OreRockDk', 5, (1.1, .95, .5), -.02))
        for i, d in enumerate(up_dirs(6, 7, .45)):
            h = R_.uniform(.10, .16); r = R_.uniform(.032, .045); p = d*.06; p.z = max(p.z, .01)
            c = crystal(r, h, 'Item_Tin', p, (d+Vector((0, 0, 1.2))).normalized(), n=4, tip=.42, roll=R_.uniform(0, 90), taper=1.05)
            facemat(c, 'Item_TinDk', lambda k, f: k % 2 == 1); P.append(c)
    elif id_ == 'amber':
        def drop(s, loc, rot, m):
            o = lathe('dr', [(0, -.5), (.32, -.45), (.48, -.25), (.50, -.05), (.42, .18), (.26, .40), (.10, .58), (0, .66)], m, n=16, angle=70); xform(o, (0, 0, 0), (0, 0, 0), (s, s*.9, s)); wobble(o, .06, int(s*100), 40); return xform(o, loc, rot)
        P += [drop(.17, (0, 0, 0), (0, 22, 0), 'Item_Amber'), drop(.11, (.08, .05, -.03), (10, -30, 30), 'Item_AmberDeep'), drop(.09, (-.075, .045, -.04), (-20, 40, -20), 'Item_Amber')]
    elif id_ == 'iron':
        b = rock('fe', .12, 'Item_IronOre', 8, jitter=.18, scale=(1.15, 1, .70), ico=2); smooth(b, 180); P.append(b)
        for d in up_dirs(14, 9, .1): P.append(stud(b, d, R_.uniform(.022, .036), 'Item_IronMetal', .75, .35, 9, 6, .15))
    elif id_ == 'silver':
        P.append(base_rock(.12, 'Item_OreRockDk', 61, (1.15, 1, .5), -.03))
        P.append(nugget('ag', .075, 'Item_Silver', seed=12, lumps=6, spread=.65, scale=(1.3, 1.0, .75), target=650)); xform(P[-1], (0, 0, .035))
        for i, (p_, r_) in enumerate((((.085, -.04, .0), .035), ((-.08, .03, .005), .03), ((.02, .085, .0), .028))):
            P.append(nugget('ag2', r_, 'Item_Silver', seed=70+i, lumps=3, spread=.5, scale=(1.2, 1, .8), target=120)); xform(P[-1], p_)
    elif id_ == 'pearl':
        def half(top):
            def f(u, v):
                a = rad(-80+160*u); r = .13*v; rib = .006*abs(math.sin(u*TAU*4.5))*v
                return (r*math.sin(a), -r*math.cos(a)*.95+.05, (.040*math.sin(math.pi*v)**.65+rib*(1-v**8))*(-1 if not top else 1))
            o = grid('sh', f, 18, 5, 'Item_Shell', .007, -.5 if top else .5, ang=60)
            if top: xform(o, (0, -.05, 0)); xform(o, rot=(-58, 0, 0)); xform(o, (0, .05, .005))
            return o
        P += [half(False), half(True)]
        P.append(sphere('pearl', .052, 'Item_Pearl', (0, -.025, .045), u=18, v=12))
        P.append(cyl('hinge', .014, .05, 'Item_ShellDeep', (0, .052, .005), (0, 90, 0), .004, 1, 10))
    elif id_ == 'gold':
        P.append(nugget('au', .105, 'Item_Gold', seed=22, lumps=11, spread=.78, scale=(1.2, 1.0, .85), target=1300))
    elif id_ == 'coralite':
        P.append(base_rock(.10, 'Item_OreRockWarm', 3, (1.2, 1, .45), -.03))
        def branch(p0, d, L, r, depth):
            pts = [p0+d*L*k/4+Vector((math.sin(k*1.3+depth)*.012, math.cos(k*1.7)*.012, 0)) for k in range(5)]
            out = [tube('br', pts, r, 'Item_Coralite', 6, radii=[r, r*.9, r*.85, r*.8, r*.75]), sphere('tp', r*.95, 'Item_CoraliteLt', pts[-1], u=8, v=5)]
            if depth < 2:
                for s in (-1, 1):
                    nd = (d+Vector((s*.7, s*.2, .1))).normalized(); out += branch(pts[2], nd, L*.6, r*.78, depth+1)
            return out
        P += branch(Vector((0, 0, 0)), Vector((0, 0, 1)), .16, .020, 0)
        P += branch(Vector((.06, .02, -.01)), Vector((.6, .2, 1)).normalized(), .10, .014, 1)
    elif id_ == 'obsidian':
        P.append(base_rock(.10, 'Item_Basalt', 6, (1.1, 1, .5), -.03, ico=1))
        for i, d in enumerate(up_dirs(5, 11, .4)):
            c = crystal(R_.uniform(.03, .05), R_.uniform(.11, .20), 'Item_Obsidian', d*.04, (d+Vector((0, 0, .8))).normalized(), n=R_.choice((3, 4)), tip=R_.uniform(.35, .6), roll=R_.uniform(0, 120), taper=.75)
            xform(c, scale=(1, 1, 1)); facemat(c, 'Item_ObsidianEdge', lambda k, f: k % 3 == 1); P.append(c)
    elif id_ in ('ruby', 'sapphire'):
        P.append(base_rock(.11, 'Item_OreRock' if id_ == 'ruby' else 'Item_Slate', 13, (1.15, 1, .5), -.03))
        m = 'Item_Ruby' if id_ == 'ruby' else 'Item_Sapphire'
        for i, d in enumerate(up_dirs(6 if id_ == 'ruby' else 5, 14 if id_ == 'ruby' else 15, .45)):
            if id_ == 'ruby': c = crystal(R_.uniform(.032, .048), R_.uniform(.08, .14), m, d*.05, (d+Vector((0, 0, 1))).normalized(), n=6, tip=.14, roll=R_.uniform(0, 60), taper=.88)
            else: c = crystal(R_.uniform(.026, .036), R_.uniform(.14, .22), m, d*.05, (d+Vector((0, 0, 1.4))).normalized(), n=6, tip=.36, roll=R_.uniform(0, 60), taper=.78)
            P.append(c)
        if id_ == 'ruby': P.append(crystal(.058, .16, m, (0, 0, .02), (0, .05, 1), n=6, tip=.16, taper=.9))
        else: P.append(crystal(.042, .27, m, (0, 0, .02), (.05, 0, 1), n=6, tip=.32, taper=.80))
    elif id_ == 'glowcap_emerald':
        b = base_rock(.11, 'Item_Mossy', 17, (1.15, 1, .5), -.03); P.append(b)
        for i, d in enumerate(up_dirs(4, 18, .5)): P.append(crystal(R_.uniform(.03, .04), R_.uniform(.11, .17), 'Item_Emerald', d*.05, (d+Vector((0, 0, 1))).normalized(), n=6, tip=.08, taper=.95))
        P.append(crystal(.045, .21, 'Item_Emerald', (0, 0, .01), (0, 0, 1), n=6, tip=.08, taper=.95))
        for i, (a, h, rr) in enumerate([(200, .06, .040), (238, .045, .032), (165, .038, .026), (25, .045, .030), (-30, .03, .022)]):
            d = Vector((math.cos(rad(a)), math.sin(rad(a)), .25)).normalized(); loc, nor = on_surface(b, d, .12)
            st = cyl('mst', rr*.28, h, 'Item_Cream', (0, 0, h/2), n=8, bv=0); cp = lathe('mcp', [(0, 0), (rr, .002), (rr*.9, rr*.45), (rr*.5, rr*.8), (0, rr*.9)], 'Item_Glowcap', (0, 0, h), n=12)
            P += aims([st, cp], loc-nor*.005, (nor+Vector((0, 0, 1.5))).normalized())
    elif id_ == 'moonstone':
        pts = [Vector((.11*math.cos(rad(a)), 0, .11*math.sin(rad(a)))) for a in range(-125, 126, 12)]
        k = len(pts); rr = [.008+.048*math.sin(math.pi*i/(k-1))**1.2 for i in range(k)]
        c = tube('moon', pts, .03, 'Item_Moonstone', 12, radii=rr); xform(c, scale=(1, .55, 1)); xform(c, rot=(0, 0, 0)); P.append(c)
        P.append(sphere('m2', .034, 'Item_MoonGlow', (.035, .03, -.07), (1, .8, .7), u=12, v=8))
        P.append(sphere('m3', .026, 'Item_Moonstone', (-.04, .045, -.08), (1, .9, .7), u=10, v=7))
        P.append(base_rock(.075, 'Item_Slate', 21, (1.3, 1, .4), -.105, ico=1))
    elif id_ == 'doubloon':
        def dcoin(loc, rot, mark=False):
            r, h = .046, .006; q = [lathe('cn', [(0, -h*.4), (r*.86, -h*.4), (r*.94, -h), (r, -h*.4), (r, h*.4), (r*.94, h), (r*.86, h*.4), (0, h*.4)], 'Item_Gold', n=14, angle=50)]
            if mark: q += [box('x', (.050, .009, .004), 'Item_GoldDeep', (0, 0, h*.5), bv=0), box('x', (.009, .050, .004), 'Item_GoldDeep', (0, 0, h*.5), bv=0)]
            return place(q, loc, rot)
        for i in range(4): P += dcoin((R_.uniform(-.003, .003), R_.uniform(-.003, .003), -.03+i*.0125), (0, 0, R_.uniform(0, 30)), i == 4)
        for loc, rot in (((.08, -.03, -.03), (8, -14, 0)), ((-.075, -.035, -.02), (20, 25, 0)), ((-.01, -.09, -.028), (6, 4, 0))): P += dcoin(loc, rot, True)
    elif id_ == 'platinum':
        for i, (s, p, r) in enumerate([((.10, .10, .10), (0, 0, 0), (12, 8, 20)), ((.075, .075, .075), (.07, .03, -.02), (35, 20, 50)), ((.06, .06, .06), (-.06, .05, -.01), (-20, 30, 10)), ((.05, .05, .05), (.0, -.06, .05), (45, 35, 0))]):
            P.append(box('pt', s, 'Item_Platinum' if i % 2 == 0 else 'Item_PlatinumDk', p, r, bv=.010, seg=2))
    elif id_ == 'amethyst':
        prof = [(0, -.06), (.10, -.055), (.135, -.02), (.145, .02), (.140, .045), (.128, .052), (.120, .040), (.110, .010), (.080, -.020), (0, -.030)]
        g = lathe('geo', prof, 'Item_OreRockDk', n=18, angle=30); wobble(g, .08, 3, 14); facemat(g, 'Item_GeodeIn', lambda k, f: f.normal.z > .3 and f.center.z > .03); P.append(g)
        for i in range(22):
            a = i*2.4; rr = .105*math.sqrt((i+.5)/22); p = Vector((rr*math.cos(a), rr*math.sin(a), -.032+.07*(rr/.11)**2))
            d = (Vector((0, 0, 1))-p*4.5).normalized()
            P.append(crystal(R_.uniform(.013, .019), R_.uniform(.05, .085), 'Item_Amethyst', p, d, n=5, tip=.45, roll=R_.uniform(0, 90), taper=.85))
        xform(join(P, 'geo'), rot=(26, 0, -20)); P = [bpy.context.scene.objects['geo']]
    elif id_ == 'mythril':
        P.append(base_rock(.11, 'Item_Slate', 23, (1.15, 1, .55), -.02))
        for i, d in enumerate(up_dirs(5, 24, .35)):
            c = crystal(R_.uniform(.032, .044), R_.uniform(.13, .21), 'Item_Mythril', (0, 0, 0), (0, 0, 1), n=4, tip=.5); xform(c, scale=(1, .35, 1)); xform(c, rot=(0, 0, R_.uniform(0, 180)))
            c.data.transform(Matrix.Translation(d*.05) @ (d+Vector((0, 0, .9))).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4())
            P.append(c)
        for d in up_dirs(6, 25, -.2): P.append(stud(P[0], d, .016, 'Item_Mythril', .4, .3, 8, 5, .14))
    elif id_ == 'aurum_gear':
        T_ = 14; R0, R1 = .14, .118; pts = []
        a0, a1 = -30, 210
        for i in range(T_+1):
            ac = 360*i/T_
            if ac < a0 or ac > a1: continue
            for da, rr in ((-9, R1), (-5.5, R0), (5.5, R0), (9, R1)):
                if a0 <= ac+da <= a1: pts.append(polar(rr, ac+da))
        # jagged break back across the centre
        pts += [polar(.10, a1), polar(.07, a1-8), polar(.06, a1+10), polar(.035, 250), polar(.03, 300), polar(.06, -40), polar(.09, a0-6), polar(.11, a0)]
        g = prism('gear', pts, .045, 'Item_Gold', (0, 0, 0), (0, 0, 0), bv=.006, seg=1); P.append(g)
        P.append(cyl('hub', .040, .062, 'Item_GoldDeep', (0, 0, 0), (90, 0, 0), .006, 1, 20)); P.append(cyl('hh', .016, .066, 'Item_BrassDark', (0, 0, 0), (90, 0, 0), .003, 1, 12))
        for a in (40, 100, 160):
            P.append(rivet(.008, (.085*math.cos(rad(a)), -.0235, .085*math.sin(rad(a))), (0, -1, 0), 'Item_GoldDeep', 8))
        xform(join(P, 'gear'), rot=(-62, 0, 18)); P = [bpy.context.scene.objects['gear']]
    elif id_ == 'starmetal':
        b = nugget('sm', .115, 'Item_Starmetal', seed=31, lumps=7, spread=.55, scale=(1.15, 1, .85), target=850); P.append(b)
        for i, d in enumerate(up_dirs(9, 33, -.6)):
            loc, nor = on_surface(b, d, .15); s = prism('star', star(.017, .007), .006, 'Item_StarSpeck' if i % 3 else 'Item_StarBlue', bv=0)
            xform(s, rot=(-90, 0, 0)); P.append(aim(s, loc+nor*.001, nor, R_.uniform(0, 72)))
    elif id_ == 'heartstone_shard':
        heart = [(0, -.11)]+[(.0105*16*math.sin(t)**3*.62, .0105*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))*.62) for t in [math.pi*i/14 for i in range(1, 14)]]
        heart = heart+[(-x, z) for x, z in heart[1:][::-1]]
        h = prism('heart', heart, .05, 'Item_Heartstone', (0, 0, 0), (0, 0, 0), bv=.018, seg=1); flat(h); xform(h, rot=(0, -14, 10)); xform(h, (0, 0, .03)); P.append(h)
        for i, d in enumerate(up_dirs(4, 41, .2)): P.append(crystal(.020, R_.uniform(.06, .09), 'Item_HeartCore' if i == 0 else 'Item_Heartstone', d*.05+Vector((0, 0, -.08)), (d+Vector((0, 0, .5))).normalized(), n=5, tip=.45))
        P.append(base_rock(.075, 'Item_ShellIn', 42, (1.3, 1, .45), -.10, ico=1))
    elif id_ == 'prismite':
        cols = ['Item_PrismR', 'Item_PrismO', 'Item_PrismY', 'Item_PrismG', 'Item_PrismB', 'Item_PrismV']
        def rainbow(c, off=0):
            for m in cols: c.data.materials.append(mat(m))
            for k, f in enumerate(c.data.polygons):
                a = math.atan2(f.center.y, f.center.x); f.material_index = 1+int(((a/TAU*6)+off) % 6)
            return c
        main = crystal(.055, .26, 'Item_PrismR', (0, 0, -.11), (0, 0, 1), n=6, tip=.30, taper=.92); rainbow(main); xform(main, rot=(0, 12, 0)); P.append(main)
        for i, d in enumerate(up_dirs(4, 51, .3)):
            c = crystal(R_.uniform(.025, .035), R_.uniform(.09, .14), 'Item_PrismR', Vector((0, 0, 0)), (0, 0, 1), n=3, tip=.4, roll=R_.uniform(0, 120)); rainbow(c, i)
            aim(c, Vector((0, 0, 0)), Vector((0, 0, 1))); c.data.transform(Matrix.Translation(d*.045+Vector((0, 0, -.10))) @ (d+Vector((0, 0, .4))).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()); P.append(c)
        P.append(base_rock(.08, 'Item_Basalt', 52, (1.2, 1, .45), -.11, ico=1))
    finish(id_, P)

for i_ in IDS:
    if want(i_): build(i_)
