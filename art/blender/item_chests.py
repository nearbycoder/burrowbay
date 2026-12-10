"""Buried chests (Body + Lid hinged at the back edge), the Gull Bank, Sigil shards 1-4 and the Sigil socket.
Run: blender -b --factory-startup -P art/blender/item_chests.py   (ONLY=chest_pirate,sigil_shard_2 ...)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from item_kit import *

PALETTE.update({'Item_PirateWood': ('#8A3B22', .0, .55, 0), 'Item_PirateWoodDk': ('#5A2416', .0, .50, 0), 'Item_IronBox': ('#4A4E5C', .9, .50, 0),
                'Item_IronBoxDk': ('#2E303A', .9, .45, 0), 'Item_RuneGlow': ('#3DFFD0', .0, .5, 3), 'Item_VerdigrisOld': ('#5E9C88', .4, .42, 0), 'Item_EmberGlow': ('#FF7A1A', .0, .5, 3.5),
                'Item_CrystalGlow': ('#C58CFF', .0, .5, 3), 'Item_GoldGlow': ('#FFD24D', .0, .5, 3), 'Item_GullGrey': ('#9FB3C8', .0, .80, 0),
                'Item_Stone': ('#9C948C', .0, .30, 0), 'Item_StoneDk': ('#6A635E', .0, .30, 0), 'Item_LavaRock': ('#3A3038', .0, .35, 0)})

def planks_x(w, d, z0, h, n, m1, m2, gap=.006, y=None, seed=1):
    """Horizontal planks along X stacked in Z on a wall at y (front/back)."""
    R_ = random.Random(seed); P = []; ph = (h-gap*(n-1))/n
    for i in range(n):
        P.append(box('pl', (w, d, ph), m1 if (i+seed) % 2 else m2, (R_.uniform(-.004, .004), y, z0+ph/2+i*(ph+gap)), (0, R_.uniform(-1, 1), 0), bv=.008, seg=2))
    return P

def fin_chest(name, body, lid, hinge, icon, glow=None, view=None):
    groups = {'Body': body, 'Lid': lid}
    if glow: groups['Glow'] = glow
    objs = pack(groups, pivots={'Lid': hinge}); fin(name, objs, icon=icon, view=view)
    # an extra preview with the lid open, so the hinge pivot is checked
    if not NOPREV:
        L = next(o for o in objs if o.name == 'Lid'); L.rotation_euler = (rad(-70), 0, 0); bpy.context.view_layer.update()
        meshes = [o for o in objs if o.type == 'MESH']; me = []
        for o in meshes:
            c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); c.data.transform(o.matrix_world); c.matrix_world = Matrix(); me.append(c); o.hide_render = True
        preview_item(os.path.join(PREV, name+'_open.png'), me, view)
        for c in me: bpy.data.objects.remove(c)

if want('chest_crate'):
    reset(); B = []; L = []; W, D, H = .50, .34, .30
    for y in (-D/2, D/2): B += planks_x(W-.06, .022, .0, H, 3, 'Item_Drift', 'Item_DriftDark', y=y, seed=2 if y < 0 else 3)
    for x in (-W/2, W/2):
        for k in range(3): B.append(box('sp', (.022, D-.04, (H-.012)/3), 'Item_DriftDark' if k % 2 else 'Item_Drift', (x, 0, (H-.012)/3*(k+.5)+k*.006), bv=.008, seg=2))
    for x in (-W/2+.01, W/2-.01):
        for y in (-D/2+.01, D/2-.01): B.append(box('post', (.05, .05, H), 'Item_WoodDark', (x, y, H/2), bv=.012, seg=2))
    B.append(box('floor', (W-.02, D-.02, .02), 'Item_DriftDark', (0, 0, .012), bv=.004, seg=1))
    B.append(box('dark', (W-.05, D-.05, .01), 'Item_WoodDark', (0, 0, H-.03), bv=0))
    # diagonal brace on the front
    B.append(box('brace', (.52, .02, .05), 'Item_Drift', (0, -D/2-.018, H/2), (0, -26, 0), bv=.008, seg=2))
    # rope handles through the ends
    for s in (-1, 1):
        B.append(rope('rh', [(s*(W/2+.012), -.07, .21), (s*(W/2+.05), -.06, .16), (s*(W/2+.055), 0, .13), (s*(W/2+.05), .06, .16), (s*(W/2+.012), .07, .21)], .011, 'Item_Rope', 6, 4.0, 4))
        for y in (-.07, .07): B.append(torus('kn', .016, .008, 'Item_Rope', (s*(W/2+.012), y, .21), (0, 90, 0), 12, 6))
    # stencil
    t = text('LOT 9', .045, .003, 'Item_Coral', (-.10, -D/2-.012, .245)); B.append(t)
    # lid: planks across with two battens, hinge at the back top edge
    for i in range(4): L.append(box('lp', (W+.02, (D+.02)/4-.006, .024), 'Item_Drift' if i % 2 else 'Item_DriftDark', (0, -D/2-.01+(i+.5)*(D+.02)/4, H+.014), (random.Random(i).uniform(-1, 1), 0, 0), bv=.008, seg=2))
    for x in (-.17, .17): L.append(box('bat', (.05, D, .022), 'Item_WoodDark', (x, 0, H+.036), bv=.008, seg=2))
    L += [rivet(.006, (x, y, H+.047), (0, 0, 1), 'Item_Iron', 8) for x in (-.17, .17) for y in (-.12, 0, .12)]
    for x in (-.15, .15): B.append(box('hg', (.05, .012, .03), 'Item_Iron', (x, D/2+.008, H-.01), bv=.004, seg=1))
    fin_chest('chest_crate', B, L, (0, D/2, H), 'chest_crate')

if want('chest_strongbox'):
    reset(); B = []; L = []; W, D, H = .44, .30, .24
    B.append(box('body', (W, D, H), 'Item_IronBox', (0, 0, H/2), bv=.018, seg=3))
    B.append(box('cav', (W-.05, D-.05, .006), 'Velvet_Red', (0, 0, H-.002), bv=.002, seg=1))
    for x in (-.13, .13): B.append(strap('band', [(x, -D/2-.004, .0), (x, -D/2-.004, H-.004)], .040, .010, 'Item_IronBoxDk', up=(0, -1, 0)))
    B.append(box('corner', (W+.012, D+.012, .035), 'Item_IronBoxDk', (0, 0, .018), bv=.010, seg=2))
    B += [rivet(.007, (x, -D/2-.010, z), (0, -1, 0), 'Item_Steel', 8) for x in (-.13, .13) for z in (.04, .11, .18)]
    for s in (-1, 1):
        B.append(box('hb', (.012, .07, .05), 'Item_IronBoxDk', (s*(W/2+.004), 0, .15), bv=.004, seg=1)); B.append(torus('ring', .036, .0075, 'Item_Steel', (s*(W/2+.012), 0, .115), (0, 90, 0), 24, 6))
    # padlock
    B.append(box('hasp', (.05, .012, .06), 'Item_Steel', (0, -D/2-.006, H-.03), bv=.006, seg=2))
    B.append(box('lock', (.075, .03, .065), 'Item_Brass', (0, -D/2-.032, H-.075), bv=.014, seg=3))
    B.append(tube('shk', [(-.022, -D/2-.032, H-.045), (-.022, -D/2-.032, H-.015), (-.01, -D/2-.032, H+.002), (.01, -D/2-.032, H+.002), (.022, -D/2-.032, H-.015), (.022, -D/2-.032, H-.045)], .0065, 'Item_Steel', 8, smooth_pts=3))
    kh = prism('kh', [(-.004, -.010), (.004, -.010), (.0035, .0), (.007, .006), (0, .012), (-.007, .006), (-.0035, 0)], .006, 'Item_IronBoxDk', bv=0); xform(kh, (0, -D/2-.048, H-.08)); B.append(kh)
    L.append(box('lid', (W+.01, D+.01, .07), 'Item_IronBox', (0, 0, H+.035), bv=.022, seg=3))
    for x in (-.13, .13): L.append(strap('lb', [(x, -D/2-.006, H+.0), (x, -D/2-.006, H+.062), (x, 0, H+.074), (x, D/2+.006, H+.062), (x, D/2+.006, H)], .040, .010, 'Item_IronBoxDk', up=(1, 0, 0)))
    L += [rivet(.007, (x, y, H+.079), (0, 0, 1), 'Item_Steel', 8) for x in (-.13, .13) for y in (-.09, 0, .09)]
    L.append(box('stamp', (.16, .08, .006), 'Item_Brass', (0, 0, H+.071), bv=.002, seg=1)); t = text('$$$', .040, .004, 'Item_IronBoxDk', (0, 0, 0)); xform(t, rot=(90, 0, 0)); xform(t, (0, 0, H+.075)); L.append(t)
    fin_chest('chest_strongbox', B, L, (0, D/2, H), 'chest_strongbox')

if want('chest_pirate'):
    reset(); B = []; L = []; W, D, H = .56, .36, .26
    for y in (-D/2, D/2): B += planks_x(W-.04, .022, .0, H, 3, 'Item_PirateWood', 'Item_PirateWoodDk', y=y, seed=5)
    for x in (-W/2+.012, W/2-.012): B.append(box('end', (.024, D, H), 'Item_PirateWoodDk', (x, 0, H/2), bv=.008, seg=2))
    B.append(box('in', (W-.04, D-.04, .01), 'Item_WoodDark', (0, 0, H-.02), bv=0))
    # gold trim: base band, corner guards, vertical straps
    B.append(sweep('base', [(x, y, .02) for x, y in rrect(W+.012, D+.012, .02, 3)], [(0, -.02), (.008, -.02), (.008, .02), (0, .02)], 'Item_Gold', closed=True))
    B.append(sweep('top', [(x, y, H-.012) for x, y in rrect(W+.012, D+.012, .02, 3)], [(0, -.012), (.008, -.012), (.008, .012), (0, .012)], 'Item_Gold', closed=True))
    for x in (-.17, .17): B.append(strap('vs', [(x, -D/2-.006, .0), (x, -D/2-.006, H)], .040, .008, 'Item_Gold', up=(0, -1, 0))); B.append(strap('vs', [(x, D/2+.006, .0), (x, D/2+.006, H)], .040, .008, 'Item_Gold', up=(0, 1, 0)))
    B += [rivet(.0065, (x, -D/2-.011, z), (0, -1, 0), 'Item_GoldDeep', 8) for x in (-.17, .17) for z in (.05, .13, .21)]
    # lock plate
    lp = prism('lp', [(-.05, -.04), (.05, -.04), (.05, .04), (.035, .06), (-.035, .06), (-.05, .04)], .012, 'Item_Gold', bv=.004, seg=2); xform(lp, (0, -D/2-.012, H-.05)); B.append(lp)
    kh = prism('kh', [(-.006, -.016), (.006, -.016), (.005, .0), (.011, .009), (0, .019), (-.011, .009), (-.005, 0)], .006, 'Item_IronBoxDk', bv=0); xform(kh, (0, -D/2-.019, H-.055)); B.append(kh)
    for s in (-1, 1):
        B.append(box('hp', (.010, .08, .05), 'Item_Gold', (s*(W/2+.004), 0, .17), bv=.004, seg=1)); B.append(tube('hh', [(s*(W/2+.012), -.05, .16), (s*(W/2+.04), -.04, .12), (s*(W/2+.045), 0, .11), (s*(W/2+.04), .04, .12), (s*(W/2+.012), .05, .16)], .008, 'Item_Gold', 8, smooth_pts=3))
    # barrel lid: planks around an arc, gold bands following the curve
    R = D/2; arc = lambda a, r=R: (r*math.cos(rad(a)), H+r*math.sin(rad(a))*.75)
    for i in range(6):
        a0, a1 = 180*i/6, 180*(i+1)/6; am = (a0+a1)/2; y, z = arc(am); w = R*math.radians(a1-a0)*.98
        L.append(box('lpk', (W-.03, w, .022), 'Item_PirateWood' if i % 2 else 'Item_PirateWoodDk', (0, -y, z), (90-am, 0, 0), bv=.007, seg=2))
    for x in (-W/2+.012, W/2-.012):
        e = prism('le', [(R*math.cos(rad(a)), H*0+R*math.sin(rad(a))*.75) for a in range(0, 181, 15)], .024, 'Item_PirateWoodDk', bv=.006, seg=2); xform(e, rot=(0, 0, 90)); xform(e, (x, 0, H)); L.append(e)
    for x in (-.17, .17, -W/2+.03, W/2-.03):
        L.append(sweep('lb', [(x, -arc(a, R+.012)[0], arc(a, R+.012)[1]) for a in range(0, 181, 10)], [(-.020, -.004), (.020, -.004), (.020, .004), (-.020, .004)], 'Item_Gold', up=(1, 0, 0)))
    L += [rivet(.0065, (x, -arc(a, R+.017)[0], arc(a, R+.017)[1]), (0, -math.cos(rad(a)), math.sin(rad(a))*.75), 'Item_GoldDeep', 8) for x in (-.17, .17) for a in (30, 90, 150)]
    L.append(prism('lt', [(-.03, 0), (.03, 0), (.024, .035), (-.024, .035)], .010, 'Item_Gold', (0, -D/2-.014, H+.005), bv=.003, seg=1))
    fin_chest('chest_pirate', B, L, (0, D/2, H), 'chest_pirate')

if want('chest_vault'):
    reset(); B = []; L = []; G = []; W, D, H = .58, .40, .22
    def pod(z0, depth, top, m):
        # superellipse cross-section pod, extruded along X with rounded ends
        prof = []
        for i in range(25):
            t = math.pi*i/24; c, s = math.cos(t), math.sin(t)
            prof.append((math.copysign(abs(c)**.6, c)*D/2, abs(s)**.6*depth*(1 if top else -1)))
        def f(u, v):
            y, z = prof[int(round(v*24))]; e = max(0, 1-abs(2*u-1)**3.5)**.32; return ((2*u-1)*W/2, -y*e, z0+z*e)
        return grid('pod', f, 32, 24, m, .012, 0, flip=not top, ang=60)
    lo = pod(H, H-.03, False, 'Item_VerdigrisOld'); B.append(lo)
    for x in (-.17, .17):
        for y in (-.11, .11): B.append(lathe('leg', [(0, -.04), (.030, -.04), (.034, -.03), (.026, .0), (.022, .02), (0, .02)], 'Item_Bronze', (x, y, .04), n=16))
    def E0(x): return max(0, 1-abs(x/(W/2))**3.5)**.32
    xs = [W/2*.99*math.sin(math.pi*(i/40-.5)) for i in range(41)]
    outl = [(x, -D/2*E0(x)) for x in xs]+[(x, D/2*E0(x)) for x in xs[::-1][1:-1]]
    B.append(sweep('rim', [(x, y, H) for x, y in outl], [(-.010, -.016), (.008, -.016), (.008, .0), (-.010, .0)], 'Item_Bronze', closed=True))
    G.append(sweep('seam', [(x, y, H+.001) for x, y in outl], [(.008, -.004), (.013, -.004), (.013, .004), (.008, .004)], 'Item_RuneGlow', closed=True))
    # runes on the front of the base
    glyphs = [[(-.012, -.015), (.012, -.015), (0, .018)], [(-.010, -.016), (.010, -.016), (.010, -.010), (-.004, -.010), (-.004, .016), (-.010, .016)],
              [(0, -.017), (.013, 0), (0, .017), (-.013, 0)], [(-.012, -.016), (-.006, -.016), (0, .004), (.006, -.016), (.012, -.016), (0, .018)]]
    for i, x in enumerate((-.15, -.05, .05, .15)):
        g = prism('rn', [(a*1.3, b*1.3) for a, b in glyphs[i % 4]], .006, 'Item_RuneGlow', bv=0); xform(g, (x, -D/2*.92-.010, H*.58)); G.append(g)
        B.append(cyl('rb', .034, .012, 'Item_Bronze', (x, -D/2*.92-.002, H*.58), (90, 0, 0), .004, 2, 24))
    # lid: upper half of the pod with a bronze crest and a round emblem
    L.append(pod(H, .16, True, 'Item_VerdigrisOld'))
    def E(x): return max(0, 1-abs(x/(W/2))**3.5)**.32
    def lidpt(x, t, off=0):
        c, s_ = math.cos(rad(t)), math.sin(rad(t)); e = E(x); return Vector((x, -math.copysign(abs(c)**.6, c)*(D/2*e+off), H+abs(s_)**.6*(.16*e+off)))
    L.append(sweep('crest', [lidpt(x, 90, .009) for x in [W*.42*(2*i/20-1) for i in range(21)]], [(-.03, 0), (.03, 0), (.02, .016), (-.02, .016)], 'Item_Bronze', up=(0, -1, 0)))
    for x in (-.20, .20): L.append(sweep('lb', [lidpt(x, t, .009) for t in range(4, 177, 8)], [(-.018, -.004), (.018, -.004), (.018, .006), (-.018, .006)], 'Item_Bronze', up=(1, 0, 0)))
    ep = lidpt(0, 42, .006); en = (lidpt(0, 42, .01)-ep).normalized()
    Q = [cyl('em', .055, .020, 'Item_Bronze', (0, 0, 0), (0, 0, 0), .006, 2, 32), torus('eg', .034, .004, 'Item_RuneGlow', (0, 0, .011), (0, 0, 0), 32, 5)]
    ey = prism('eye', [(0, -.018), (.012, 0), (0, .018), (-.012, 0)], .006, 'Item_RuneGlow', bv=0); xform(ey, rot=(-90, 0, 0)); xform(ey, (0, 0, .011)); Q.append(ey)
    Q += [rivet(.006, (.045*math.cos(rad(a)), .045*math.sin(rad(a)), .010), (0, 0, 1), 'Item_Bronze') for a in range(0, 360, 45)]
    L += aims(Q, ep, en)
    for i, t in enumerate((20, 160)):
        for x in (-.10, 0, .10):
            q = lidpt(x, t, .007); g = prism('lr', [(a*1.1, b*1.1) for a, b in glyphs[(i*3+int(x*10)) % 4]], .005, 'Item_RuneGlow', bv=0); xform(g, rot=(-90, 0, 0)); L.append(aim(g, q, (q-lidpt(x, t, -.01)).normalized()))
    fin_chest('chest_vault', B, L, (0, D/2, H), 'chest_vault', glow=G)

if want('gull_bank'):
    reset(); P = []
    body = blob('gull', [('ell', (0, .01, .12), (.105, .135, .105)), ('ell', (0, -.075, .215), (.075, .072, .070)), ('cap', (0, .09, .14), (0, .19, .20), .05, .012)], 'Item_Ceramic', .006, sm=6)
    decim(body, 6000); P.append(body)
    for s in (-1, 1):
        w = sphere('wing', 1, 'Item_GullGrey', (0, 0, 0), (.026, .095, .052), (18, 0, 0), u=24, v=14); xform(w, rot=(0, s*-10, s*-6)); xform(w, (s*.090, .040, .14)); P.append(w)
        tip = sphere('wt', 1, 'Item_Navy', (0, 0, 0), (.022, .034, .026), (30, 0, 0), u=16, v=10); xform(tip, rot=(0, s*-10, s*-6)); xform(tip, (s*.094, .118, .178)); P.append(tip)
        P.append(sphere('eyew', .017, 'Eye_White', (s*.040, -.128, .235), u=14, v=10)); P.append(sphere('eye', .011, 'Eye_Pupil', (s*.044, -.139, .237), u=12, v=8))
        P.append(sphere('hl', .0035, 'Eye_White', (s*.040, -.148, .243), u=8, v=5))
        P.append(sphere('cheek', 1, 'Pink', (s*.058, -.110, .200), (.010, .006, .007), u=10, v=6))
        foot = prism('ft', [(0, .03), (-.03, -.035), (-.012, -.022), (0, -.04), (.012, -.022), (.03, -.035)], .012, 'Item_CeramicYellow', bv=.004, seg=2); xform(foot, rot=(-90, 0, 0)); xform(foot, (s*.05, -.04, .006)); P.append(foot)
    beak = lathe('beak', [(0, 0), (.024, .002), (.022, .030), (.012, .058), (0, .068)], 'Item_CeramicYellow', n=20); xform(beak, scale=(1, .75, 1)); xform(beak, rot=(100, 0, 0)); xform(beak, (0, -.130, .205)); P.append(beak)
    P.append(sphere('spot', .006, 'Item_Red', (0, -.182, .196), u=8, v=5))
    # coin slot on the back and a rubber stopper underneath
    P.append(box('slot', (.010, .060, .012), 'Item_Rubber', (0, .035, .224), (-12, 0, 0), bv=.004, seg=1))
    P.append(torus('sr', .034, .0045, 'Item_Gold', (0, .035, .222), (-12, 0, 0), 24, 5, scale=(.35, 1, 1)))
    P.append(cyl('stop', .022, .010, 'Item_Rubber', (0, .02, .02), (0, 0, 0), .003, 1, 20))
    # a little sailor scarf
    P.append(torus('scarf', .070, .014, 'Item_Navy', (0, -.060, .165), (-14, 0, 0), 32, 8, scale=(1, .92, 1)))
    P.append(sphere('knot', .016, 'Item_Navy', (.02, -.128, .155), u=12, v=8))
    o = pack({'gull_bank': P}); recentre(o, 'base'); fin('gull_bank', o, icon='gull_bank', view=(.55, -.9, .35))

# ---------------- sigils
SR, ST = .19, .045    # medallion radius, thickness
def sector(r0, r1, a0, a1, depth, m, z=0, k=12, bv=.006, notch=False):
    pts = [polar(r1, a0+(a1-a0)*i/k) for i in range(k+1)]+([polar(r0, a1-(a1-a0)*i/k) for i in range(k+1)] if r0 > 1e-4 else [(0, 0)])
    o = prism('sec', pts, depth, m, bv=bv, seg=2); xform(o, rot=(-90, 0, 0)); xform(o, (0, 0, z+depth/2)); return o
def ring_glyphs(r, a0, a1, n, m, z, seed, size=.016):
    R_ = random.Random(seed); G = []
    shapes = [[(-1, -1), (1, -1), (0, 1.2)], [(0, -1.2), (1, 0), (0, 1.2), (-1, 0)], [(-1, -1), (-.4, -1), (-.4, .4), (1, .4), (1, 1), (-1, 1)],
              [(-1, -1), (1, -1), (1, -.4), (-.3, -.4), (-.3, 1), (-1, 1)], [(-.3, -1.2), (.3, -1.2), (.3, -.3), (1, -.3), (1, .3), (.3, .3), (.3, 1.2), (-.3, 1.2), (-.3, .3), (-1, .3), (-1, -.3), (-.3, -.3)]]
    for i in range(n):
        a = a0+(a1-a0)*(i+.5)/n; sh = [(x*size*.6, y*size*.6) for x, y in shapes[R_.randrange(len(shapes))]]
        g = prism('gl', sh, .004, m, bv=0); xform(g, rot=(-90, 0, 0)); xform(g, rot=(0, 0, a-90)); xform(g, (r*math.cos(rad(a)), r*math.sin(rad(a)), z)); G.append(g)
    return G
def shard(style):
    """One third of the medallion (sector -60..60 degrees, pointing +X), lying flat, origin = medallion centre."""
    P = []; G = []; a0, a1 = -58, 58
    m_body, m_rim, m_in, glow = {1: ('Item_Bone', 'Item_Coralite', 'Item_BoneDk', 'Item_RuneGlow'), 2: ('Item_LavaRock', 'Item_Basalt', 'Item_Iron', 'Item_EmberGlow'),
                                 3: ('Item_Crystal', 'Item_Amethyst', 'Item_Sapphire', 'Item_CrystalGlow'), 4: ('Item_Brass', 'Item_BrassDark', 'Item_Bronze', 'Item_GoldGlow')}[style]
    P.append(sector(.035, SR, a0, a1, ST, m_body, 0, 16))
    P.append(sector(SR-.024, SR+.006, a0+1, a1-1, ST+.012, m_rim, -.006, 16, bv=.005))
    P.append(sector(.060, .125, a0+6, a1-6, .008, m_in, ST-.003, 12, bv=.003))
    G += ring_glyphs(.093, a0+8, a1-8, 4, glow, ST+.004, style*7)
    # a key tooth on one cut edge so the three thirds interlock
    tooth = box('tooth', (.05, .016, ST*.6), m_body, (0, 0, 0), bv=.004, seg=1); xform(tooth, (.10, 0, ST/2)); xform(tooth, rot=(0, 0, a1+3)); P.append(tooth)
    if style == 1:   # ammonite spiral + coral nubs
        sp = [Vector(((.003+.0032*t)*math.cos(t)+.152, (.003+.0032*t)*math.sin(t), ST+.003)) for t in [i*.25 for i in range(34)]]
        P.append(cyl('ammb', .030, .004, 'Item_BoneDk', (.152, 0, ST), n=24, bv=.0015, seg=1)); P.append(tube('amm', sp, .0032, 'Item_Bone', 6))
        for a in (-40, -20, 20, 40): P.append(sphere('nub', .010, 'Item_Coralite', (polar(SR+.002, a)[0], polar(SR+.002, a)[1], ST+.004), u=10, v=6))
    elif style == 2:  # glowing cracks
        R_ = random.Random(2)
        for k in range(3):
            a = -40+40*k; pts = [Vector((r*math.cos(rad(a+R_.uniform(-6, 6))), r*math.sin(rad(a+R_.uniform(-6, 6))), ST+.0015)) for r in (.05, .08, .11, .14, .165)]
            G.append(tube('crack', pts, .0035, glow, 5))
        for i in range(5): P.append(xform(rock('hx', .016, 'Item_Basalt', i, .1, ico=1), (polar(.16, -45+22*i)[0], polar(.16, -45+22*i)[1], ST+.006)))
    elif style == 3:  # crystal points growing from the rim
        for i, a in enumerate((-36, -12, 14, 38)): P.append(crystal(.014, .05+.01*(i % 2), 'Item_Amethyst' if i % 2 else 'Item_Crystal', (polar(.155, a)[0], polar(.155, a)[1], ST), (math.cos(rad(a))*.5, math.sin(rad(a))*.5, 1), n=6, tip=.4))
    elif style == 4:  # gear teeth round the rim, rivets, a little cog
        for i in range(9): a = a0+4+(a1-a0-8)*i/8; t = box('gt', (.022, .022, ST+.006), m_rim, bv=.004, seg=1); xform(t, (SR+.014, 0, ST/2)); xform(t, rot=(0, 0, a)); P.append(t)
        P += [rivet(.006, (polar(.165, a)[0], polar(.165, a)[1], ST+.006), (0, 0, 1), 'Item_Steel', 8) for a in (-45, -15, 15, 45)]
        cg = cyl('cog', .022, .010, 'Item_BrassDark', (.155, 0, ST+.005), n=12, bv=.002, seg=1); P.append(cg)
    return P, G

for st_ in (1, 2, 3, 4):
    nm = f'sigil_shard_{st_}'
    if want(nm):
        reset(); P, G = shard(st_)
        objs = pack({nm: P, 'Glow': G}); fin(nm, objs, icon=f'sigil_{st_}', view=(.15, -.75, .85))

if want('sigil_socket'):
    reset(); P = []; G = []; R0, T0 = .30, .06
    P.append(lathe('plate', [(0, 0), (R0-.01, 0), (R0, .01), (R0, T0-.012), (R0-.012, T0), (.215, T0), (.205, T0-.004), (.200, T0-.03), (0, T0-.03)], 'Item_Stone', n=64, angle=35))
    P.append(torus('rim', .208, .008, 'Item_Brass', (0, 0, T0-.002), n=64, k=8))
    for a in (0, 120, 240):   # dividers showing where each third goes
        d = box('div', (.17, .010, .010), 'Item_Brass', (0, 0, 0), bv=.003, seg=1); xform(d, (.115, 0, T0-.026)); xform(d, rot=(0, 0, a+60)); P.append(d)
    P.append(cyl('hub', .030, .014, 'Item_Brass', (0, 0, T0-.024), n=24, bv=.004, seg=1))
    G += ring_glyphs(.255, 0, 360, 18, 'Item_RuneGlow', T0+.001, 5, .022)
    for a in range(0, 360, 30): P.append(xform(rock('ch', .016, 'Item_StoneDk', a, .15, ico=1), (polar(R0-.006, a)[0], polar(R0-.006, a)[1], .03)))
    objs = pack({'sigil_socket': P, 'Glow': G}); fin('sigil_socket', objs, view=(.3, -.8, .9))
