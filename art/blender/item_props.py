"""Consumables (item_*), the 1 m rope-ladder segment and the Conch-Phone. World props, pivot at the base centre, front -Y.
Run: blender -b --factory-startup -P art/blender/item_props.py   (ONLY=item_lamp,conch_phone ...)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from item_kit import *

PALETTE.update({'Item_ShellStripe': ('#E8826E', .0, .70, 0), 'Item_DynRed': ('#D9332B', .0, .45, 0), 'Item_DynCap': ('#3B2A26', .0, .30, 0),
                'Item_Clover': ('#2FD27A', .1, .95, .5), 'Item_ScreenDark': ('#0C2A2E', .0, .92, 0)})

CONCH = [(.010, -.125), (.016, -.105), (.026, -.080), (.040, -.050), (.056, -.018), (.068, .010), (.074, .026), (.072, .036), (.062, .044),
         (.052, .050), (.049, .058), (.040, .066), (.036, .074), (.027, .084), (.023, .092), (.015, .102), (.011, .110), (.004, .120), (0, .124)]
def conch_r(z):
    for (r0, z0), (r1, z1) in zip(CONCH, CONCH[1:]):
        if z0 <= z <= z1: return r0+(r1-r0)*(z-z0)/max(1e-6, z1-z0)
    return 0
def conch(m='Item_Shell', m2='Item_ShellStripe', glow=None):
    """Stylised spindle conch, spire up (+Z), aperture facing -Y. Returns parts (glow parts separate)."""
    P = []; G = []; n = 40
    body = lathe('conch', [(0, -.127)]+CONCH, m, n=n, angle=50); body.data.materials.append(mat(m2))
    for k, f in enumerate(body.data.polygons):
        ring_, sec = divmod(k, n)
        if ring_ in (4, 6) and (sec//2) % 2 == 0: f.material_index = 1
    P.append(body)
    # spiral suture round the spire
    H = [Vector(((conch_r(z)+.001)*math.cos(t), (conch_r(z)+.001)*math.sin(t), z)) for t, z in [(TAU*3.2*i/120, .040+.078*i/120) for i in range(121)]]
    P.append(tube('sut', H, .004, m2, 6, radii=[.0048*(1-.6*i/120) for i in range(121)]))
    # shoulder knobs
    for i in range(9):
        a = rad(40*i+10); P.append(aim(lathe('kn', [(.011, 0), (.007, .010), (0, .020)], m, n=8), (.068*math.cos(a), .068*math.sin(a), .028), (math.cos(a), math.sin(a), .55)))
    # aperture: pink glossy opening, flared lip on the +X edge
    op = sphere('ap', 1, 'Item_ShellIn', (0, 0, 0), (.030, .020, .068), u=20, v=14); xform(op, (.006, -.050, -.030), (0, -6, 0)); P.append(op)
    def lip(u, v):
        z = -.105+.140*u; r = conch_r(z); w = .034*math.sin(math.pi*u)**.8; a = rad(-62+18*v)
        return ((r+w*v)*math.cos(a), (r+w*v)*math.sin(a)-.004*v, z+.010*v*math.sin(math.pi*u))
    P.append(grid('lip', lip, 18, 3, 'Item_ShellIn', .006, 0, ang=50))
    if glow: G.append(xform(sphere('slit', 1, glow, (0, 0, 0), (.011, .010, .052), u=14, v=10), (.010, -.066, -.030), (0, -6, 0)))
    return P, G

if want('item_lamp'):
    reset(); P = []; G = []
    P.append(lathe('pad', [(0, 0), (.070, 0), (.078, .004), (.076, .010), (.062, .014)], 'Item_Rubber', n=40))
    P.append(lathe('base', [(.064, .012), (.072, .016), (.074, .030), (.070, .044), (.060, .050), (0, .050)], 'Item_Coral', n=40))
    P.append(torus('br', .0605, .0055, 'Item_Brass', (0, 0, .050), n=40, k=8))
    G.append(lathe('dome', [(0, .049), (.056, .049), (.055, .070), (.048, .092), (.034, .108), (.016, .116), (0, .118)], 'Glow_Item_Warm', n=36, angle=60))
    for a in (0, 60, 120): P.append(tube('cage', [(.058*math.cos(rad(a)), .058*math.sin(rad(a)), .052), (.050*math.cos(rad(a)), .050*math.sin(rad(a)), .092), (0, 0, .123), (-.050*math.cos(rad(a)), -.050*math.sin(rad(a)), .092), (-.058*math.cos(rad(a)), -.058*math.sin(rad(a)), .052)], .0032, 'Item_Brass', 6, smooth_pts=4))
    P.append(lathe('cap', [(0, .118), (.013, .118), (.014, .125), (.009, .131), (0, .133)], 'Item_Brass', n=16))
    P.append(torus('ring', .013, .0028, 'Item_Brass', (0, 0, .140), (90, 0, 0), 16, 6))
    P += [rivet(.0040, (.074*math.cos(rad(a)), .074*math.sin(rad(a)), .030), (math.cos(rad(a)), math.sin(rad(a)), 0), 'Item_Cream', 8) for a in range(0, 360, 45)]
    objs = pack({'Lamp': P, 'Glow': G}); fin('item_lamp', objs, icon='item_lamp')

def ladder_rail(x, z0, z1, r=.016):
    return rope('rail', [(x, 0, z0), (x, 0, z1)], r, 'Item_Rope', 7, 5.0, 12)
def rung(z, w=.40):
    P = [lathe('rg', [(0, -w/2), (.016, -w/2), (.019, -w/2+.01), (.021, 0), (.019, w/2-.01), (.016, w/2), (0, w/2)], 'Item_Wood', (0, 0, z), (0, 90, 0), 10, angle=30)]
    for s in (-1, 1): P.append(torus('lash', .021, .0065, 'Item_Rope', (s*(w/2-.03), 0, z), (0, 90, 0), 10, 5))
    return P

if want('ladder_segment'):
    reset(); P = []
    for s in (-1, 1): P.append(ladder_rail(s*.17, 0, 1.0))
    for z in (.125, .375, .625, .875): P += rung(z)
    objs = pack({'ladder_segment': P}); fin('ladder_segment', objs, view=(.5, -1, .25))

if want('item_ladder'):
    reset(); P = []
    a_max = TAU*3.1; k = .0068; r0 = .028
    def sp(a): r = r0+k*a; return Vector((0, -r*math.sin(a), .16+r*math.cos(a)))
    path = [sp(a_max*i/150) for i in range(151)]
    for s in (-1, 1): P.append(tube('rr', [p+Vector((s*.17, 0, 0)) for p in path], .015, 'Item_Rope', 8))
    L = 0; marks = []; acc = 0
    for p, q in zip(path, path[1:]):
        acc += (q-p).length
        if acc > .085: marks.append(q); acc = 0
    for p in marks:
        P += place(rung(0, .42), (0, p.y, p.z))
    e = sp(a_max)
    for s in (-1, 1):
        P.append(tube('tl', [(s*.17, e.y, e.z), (s*.17, e.y-.03, e.z-.04), (s*.17, e.y-.05, e.z-.10), (s*.17, e.y-.04, .015)], .015, 'Item_Rope', 8, smooth_pts=4))
    P += place(rung(0, .42), (0, e.y-.045, .06))
    for x in (-.115, .115): P.append(torus('tie', r0+k*a_max+.018, .010, 'Item_Leather', (x, 0, .16), (0, 90, 0), 32, 6))
    P.append(box('buck', (.03, .02, .028), 'Item_Brass', (.115, 0, .16+r0+k*a_max+.022), bv=.006, seg=2))
    o = pack({'item_ladder': P}); recentre(o, 'base'); fin('item_ladder', o, icon='item_ladder', view=(.8, -.6, .45))

if want('item_dynamite'):
    reset(); P = []
    def stick(x, y, h=.20):
        Q = [lathe('st', [(0, 0), (.020, 0), (.0225, .003), (.0225, h-.003), (.020, h), (0, h)], 'Item_DynRed', (x, y, 0), n=20, angle=40)]
        Q += [lathe('cp', [(.0228, -.0005), (.0232, .006), (.0228, .012)], 'Item_DynCap', (x, y, z), n=20) for z in (0, h-.012)]
        Q.append(stripes(lathe('lb', [(.0228, .070), (.0232, .072), (.0232, .128), (.0228, .130)], 'Item_Paper', (x, y, 0), n=20), 20, lambda i: i % 10 in (0, 1), 'Item_DynRed'))
        return Q
    for a in (270, 30, 150): P += stick(.025*math.cos(rad(a)), .025*math.sin(rad(a)))
    for z in (.045, .155): P.append(rope('tw', [(.052*math.cos(rad(a)), .052*math.sin(rad(a)), z) for a in range(0, 360, 20)], .0045, 'Item_Rope', 5, 3.0, 2, closed=True))
    P.append(tube('fuse', [(0, 0, .19), (0, 0, .215), (.012, -.01, .24), (.03, -.012, .255), (.045, 0, .262)], .0035, 'Item_Fuse', 6, smooth_pts=4))
    G = [sphere('spark', .010, 'Glow_Item_Orange', (.046, .001, .263), u=10, v=6)]
    for a in range(0, 360, 45): G.append(aim(lathe('sp', [(.0028, 0), (0, .016)], 'Glow_Item_Warm', n=5), (.046, .001, .263), (math.cos(rad(a)), math.sin(rad(a)), .3)))
    txt = text('BANG', .013, .002, 'Item_DynRed', (0, 0, .10)); xform(txt, rot=(0, 0, 0)); around(txt, .0233, 0); xform(txt, (0, -.025, 0)); P.append(txt)
    objs = pack({'item_dynamite': P, 'Glow': G}); fin('item_dynamite', objs, icon='item_dynamite')

if want('item_coolant'):
    reset(); P = []; G = []
    prof = [(0, 0), (.036, 0), (.040, .004), (.042, .012), (.043, .040), (.040, .060), (.041, .095), (.043, .120), (.042, .140), (.036, .165), (.024, .190), (.0155, .210), (.0145, .232), (.0160, .236), (.0150, .240)]
    P.append(lathe('bottle', prof+[(0, .240)], 'Item_BottleBlue', n=36, angle=50))
    P.append(lathe('lbl', [(.0436, .062), (.0442, .066), (.0442, .116), (.0436, .120)], 'Item_Label', n=36))
    for z in (.066, .116): P.append(torus('lr', .0442, .0022, 'Item_Coral', (0, 0, z), n=36, k=5))
    t1 = text('COOLANT', .0105, .0025, 'Item_TealDeep', (0, 0, .097)); around(t1, .0442, 35); P.append(t1)
    t2 = text('POP!', .0130, .0025, 'Item_Coral', (0, 0, .079)); around(t2, .0442, 35); P.append(t2)
    # snowflake badge on the back
    for a in (0, 60, 120): P.append(box('sf', (.003, .002, .024), 'Item_TealDeep', (0, .0445, .091), (0, a, 0), bv=0))
    cap = lathe('cap', [(.0165, .236), (.0175, .238), (.0175, .248), (.0150, .252), (0, .253)], 'Item_Brass', n=21); P.append(stripes(cap, 21, lambda i: i % 3 == 0, 'Item_BrassDark'))
    R_ = random.Random(3)
    for i in range(22):
        zz = R_.uniform(.012, .200); rad_ = .043 if zz < .14 else .043-(zz-.14)*.35; a = R_.uniform(0, TAU)
        if .058 < zz < .124: continue
        G.append(sphere('b', R_.uniform(.0022, .0045), 'Item_Fizz', (rad_*math.cos(a), rad_*math.sin(a), zz), u=8, v=5))
    objs = pack({'item_coolant': P, 'Glow': G}); fin('item_coolant', objs, icon='item_coolant')

if want('item_medkit'):
    reset(); P = []
    P.append(box('body', (.24, .10, .13), 'Item_Ceramic', (0, 0, .065), bv=.022, seg=4))
    P.append(box('lidb', (.246, .106, .022), 'Item_Coral', (0, 0, .118), bv=.010, seg=3))
    P.append(box('foot', (.236, .096, .012), 'Item_Coral', (0, 0, .006), bv=.005, seg=2))
    for face in (-1, 1):
        P.append(box('cx', (.050, .006, .016), 'Item_Red', (0, face*.051, .064), bv=.003, seg=2)); P.append(box('cy', (.016, .006, .050), 'Item_Red', (0, face*.051, .064), bv=.003, seg=2))
    P.append(disc(.032, 'Item_Cream', (0, -.0505, .064), (0, -1, 0), 24))
    for s in (-1, 1):
        P.append(box('latch', (.018, .010, .030), 'Item_Brass', (s*.08, -.054, .105), bv=.004, seg=2)); P.append(cyl('lk', .005, .006, 'Item_BrassDark', (s*.08, -.060, .112), (90, 0, 0), .0015, 1, 10))
        P.append(cyl('hb', .010, .016, 'Item_Brass', (s*.055, 0, .134), bv=.003, seg=1, n=14))
    P.append(tube('hd', [(-.055, 0, .140), (-.050, 0, .165), (-.025, 0, .176), (.025, 0, .176), (.050, 0, .165), (.055, 0, .140)], .0085, 'Item_Rubber', 10, smooth_pts=4))
    P += [rivet(.0035, (x, -.0535, .118), (0, -1, 0), 'Item_Brass') for x in (-.11, -.03, .03, .11)]
    objs = pack({'item_medkit': P}); fin('item_medkit', objs, icon='item_medkit')

if want('item_flare'):
    reset(); P = []; G = []
    P.append(lathe('tube', [(0, 0), (.016, 0), (.019, .004), (.019, .170), (.017, .176), (0, .176)], 'Item_Coral', n=24))
    P.append(lathe('band', [(.0193, .030), (.0196, .034), (.0196, .066), (.0193, .070)], 'Item_Cream', n=24))
    P.append(lathe('cap', [(0, -.002), (.020, -.002), (.0215, .006), (.0215, .024), (.0200, .028)], 'Item_Gunmetal', n=24))
    P.append(lathe('col', [(.0195, .168), (.022, .172), (.022, .182), (.018, .186)], 'Item_Brass', n=24))
    G.append(lathe('tip', [(0, .182), (.0165, .182), (.0170, .192), (.0140, .204), (.0080, .212), (0, .214)], 'Glow_Item_Orange', n=20, angle=60))
    t = text('FLARE', .013, .002, 'Item_Red', (0, 0, .050)); around(t, .0196, 35); P.append(t)
    objs = pack({'item_flare': P, 'Glow': G}); fin('item_flare', objs, icon='item_flare', view=(.55, -.9, .35))

if want('item_recall'):
    reset(); P, G = conch(glow='Glow_Item_Teal')
    for o in P+G: xform(o, rot=(0, 72, 0)); xform(o, rot=(0, 0, -25))
    objs = pack({'item_recall': P, 'Glow': G}); recentre(objs, 'base'); fin('item_recall', objs, icon='item_recall', view=(.35, -.9, .55))

if want('item_magnet'):
    reset(); P = []; G = []
    prof = [(-.022, -.018), (.022, -.018), (.022, .018), (-.022, .018)]
    path = [(-.06, 0, .20), (-.06, 0, .10)]+[(-.06*math.cos(rad(a)), 0, .10-.06*math.sin(rad(a))) for a in range(10, 171, 10)]+[(.06, 0, .10), (.06, 0, .20)]
    hs = strap('hs', path, .044, .036, 'Item_Red', up=(0, 1, 0)); P.append(hs)
    for s in (-1, 1): P.append(box('pole', (.046, .038, .040), 'Item_Steel', (s*.06, 0, .214), bv=.006, seg=2))
    P.append(sphere('bomb', .050, 'Item_Navy', (0, 0, .058), u=24, v=16))
    P.append(torus('bb', .0505, .006, 'Item_Brass', (0, 0, .058), (90, 0, 0), 32, 6))
    P.append(lathe('nk', [(.014, .100), (.016, .104), (.016, .114), (.013, .118), (0, .118)], 'Item_Brass', n=16))
    G.append(sphere('blink', .009, 'Glow_Item_Red', (0, -.049, .066), u=10, v=6))
    for s in (-1, 1):
        for z in (.185, .235): P.append(box('arc', (.010, .002, .006), 'Item_Cream', (s*.06, -.02, z), bv=0))
    objs = pack({'item_magnet': P, 'Glow': G}); recentre(objs, 'base'); fin('item_magnet', objs, icon='item_magnet', view=(.45, -.9, .4))

if want('item_sonar'):
    reset(); P = []; G = []
    P.append(lathe('puck', [(0, .006), (.080, .006), (.090, .012), (.094, .024), (.094, .044), (.088, .054), (.076, .058)], 'Item_Teal', n=48))
    P.append(lathe('foot', [(0, 0), (.070, 0), (.080, .008), (0, .008)], 'Item_Rubber', n=40))
    P.append(torus('rim', .077, .006, 'Item_Brass', (0, 0, .058), n=48, k=8))
    P.append(lathe('scr', [(0, .056), (.071, .056), (.071, .059), (0, .059)], 'Item_ScreenDark', n=40))
    for r in (.022, .042, .062): G.append(torus('sr', r, .0016, 'Glow_Item_Green', (0, 0, .060), n=40, k=4))
    sw = prism('sweep', [(0, 0)]+[polar(.066, a) for a in range(20, 71, 10)], .002, 'Glow_Item_Green', bv=0); xform(sw, rot=(-90, 0, 0)); xform(sw, (0, 0, .0605)); G.append(sw)
    G.append(sphere('blip', .006, 'Glow_Item_Gold', (-.03, -.025, .061), (1, 1, .4), u=10, v=6))
    P.append(cyl('mast', .007, .02, 'Item_Brass', (.055, .045, .064), n=12))
    P.append(tube('ant', [(.055, .045, .07), (.056, .046, .15), (.060, .048, .20)], .0030, 'Item_Steel', 6))
    P.append(sphere('tip', .010, 'Item_Red', (.060, .048, .205), u=12, v=8))
    P += [screw(.004, (.089*math.cos(rad(a)), .089*math.sin(rad(a)), .034), (math.cos(rad(a)), math.sin(rad(a)), 0), roll=a) for a in range(0, 360, 60)]
    P.append(cyl('knob', .010, .012, 'Item_Coral', (-.090*math.cos(rad(30)), -.090*math.sin(rad(30)), .034), (90, 0, 60), .003, 1, 14))
    objs = pack({'item_sonar': P, 'Glow': G}); fin('item_sonar', objs, icon='item_sonar')

def scallop(R=.10, ribs=11, open_deg=0, m='Item_Gold', top=True, nu=44, nv=7):
    """Fan-shaped ribbed shell half, hinge at origin, opening toward -Y. Returns object."""
    def f(u, v):
        a = rad(-78+156*u); r = R*(.06+.94*v); rib = .0065*v*(.5+.5*math.cos(u*TAU*ribs))
        z = (.042*math.sin(math.pi*v)**.65*(1-(2*u-1)**4*.5)+rib*(1-v**8))
        return (r*math.sin(a), -r*math.cos(a), z if top else -z)
    o = grid('sc', f, nu, nv, m, .005, -.5 if top else .5, ang=50, flip=not top)
    if open_deg: xform(o, rot=(-open_deg, 0, 0))
    return o

if want('item_clam'):
    reset(); P = []; G = []
    P.append(scallop(.10, 9, 0, 'Item_Gold', False)); P.append(scallop(.10, 9, 16, 'Item_Gold', True))
    # ears at the hinge
    for s in (-1, 1): P.append(prism('ear', [(0, 0), (s*.038, -.004), (s*.034, .022), (0, .018)], .010, 'Item_Gold', (0, .008, 0), (90, 0, 0), bv=.003, seg=1))
    G.append(sphere('pearl', .020, 'Glow_Item_Gold', (0, -.060, .012), u=14, v=10))
    # a little four-leaf clover gem on the lid
    for a in (45, 135, 225, 315): lf = sphere('lf', .011, 'Item_Clover', (.010*math.cos(rad(a)), .010*math.sin(rad(a)), 0), (1, 1, .45), u=10, v=6); xform(lf, (0, -.042, .046)); xform(lf, rot=(-16, 0, 0)); P.append(lf)
    for o in P+G: xform(o, rot=(14, 0, 0))
    objs = pack({'item_clam': P, 'Glow': G}); recentre(objs, 'base'); fin('item_clam', objs, icon='item_clam')

if want('conch_phone'):
    reset(); P, _ = conch('Item_Shell', 'Item_Coral')
    # brass earpiece grille in the aperture, mouthpiece cup at the canal
    for k, z in enumerate((-.055, -.030, -.005)): P.append(xform(torus('eg', .016-.003*k, .0024, 'Item_Brass', (0, 0, 0), (90, 0, 0), 20, 4, scale=(1, 1, 1.6)), (.008, -.071, z)))
    P.append(lathe('mc', [(.012, -.140), (.020, -.150), (.022, -.156), (.010, -.152), (0, -.150)], 'Item_Brass', n=24))
    # rotary dial on the +X flank of the body whorl
    dc = Vector((.060, .010, -.020)); dn = Vector((1, -.15, .15)).normalized()
    P.append(aim(lathe('dial', [(0, -.010), (.036, -.010), (.040, -.004), (.040, .004), (.036, .008), (0, .008)], 'Item_Brass', n=36), dc, dn))
    P.append(aim(lathe('dface', [(0, .0085), (.020, .0085), (.020, .011), (0, .011)], 'Item_Cream', n=28), dc, dn))
    for i in range(10):
        a = 70+i*25; P.append(aim(cyl('hole', .0052, .006, 'Item_Gunmetal', (.028*math.cos(rad(a)), .028*math.sin(rad(a)), .008), n=12, bv=0), dc, dn))
    P.append(aim(box('stop', (.005, .013, .006), 'Item_Steel', (.036*math.cos(rad(35)), .036*math.sin(rad(35)), .010), (0, 0, 35), bv=.0015, seg=1), dc, dn))
    # antenna from the spire with a glowing bobble
    P.append(cyl('abase', .009, .014, 'Item_Brass', (-.030, .022, .070), (0, -20, 0), .003, 1, 14))
    P.append(tube('ant', [(-.032, .022, .074), (-.050, .024, .15), (-.058, .026, .22)], .0030, 'Item_Steel', 6, smooth_pts=3))
    G = [sphere('bob', .011, 'Glow_Item_Red', (-.059, .026, .226), u=12, v=8)]
    for o in P+G: xform(o, rot=(0, 0, -40))
    objs = pack({'conch_phone': P, 'Glow': G}); recentre(objs, 'base'); fin('conch_phone', objs, icon='conch_phone', view=(.45, -.9, .4))
