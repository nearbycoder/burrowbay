"""Old Bess (first-person dig-gun) and her six heads.
Gun: grip pivot at origin, muzzle toward -Y, player sees the +X flank. Heads: origin = mount point, pointing -Y.
Run: blender -b --factory-startup -P art/blender/item_gun.py   (ONLY=dig_gun,head_spade ...)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from item_kit import *

AZ = .105                      # barrel axis height above the grip pivot
def Lb(prof, m, n=40, ang=40, name='b'):
    """Lathe about the barrel axis: profile (radius, forward), forward = -Y."""
    return lathe(name, prof, m, (0, 0, AZ), (90, 0, 0), n, angle=ang)
def Lh(prof, m, n=36, ang=40, name='h'):
    """Lathe about the head axis through the origin (forward = -Y)."""
    return lathe(name, prof, m, (0, 0, 0), (90, 0, 0), n, angle=ang)
def S(a, f, r, z0=AZ):
    """Point on a cylinder round the barrel axis; a = 0 is +X (player's side), 90 is top."""
    return Vector((r*math.cos(rad(a)), -f, z0+r*math.sin(rad(a))))
def N(a): return Vector((math.cos(rad(a)), 0, math.sin(rad(a))))
def roll_about_axis(objs, deg, z0=AZ):
    for o in flatten(objs if isinstance(objs, (list, tuple)) else [objs]): xform(o, (0, 0, -z0)); xform(o, rot=(0, deg, 0)); xform(o, (0, 0, z0))
    return objs

MUZ = .378   # forward distance of the mount face

if want('dig_gun'):
    reset(); P = []; G = []
    # --- rear cap and bumper
    P.append(Lb([(0, -.170), (.020, -.1695), (.036, -.166), (.047, -.159), (.054, -.150), (.057, -.142), (0, -.142)], 'Item_Brass', 40))
    P.append(torus('bump', .060, .0085, 'Item_Rubber', (0, .138, AZ), (90, 0, 0), 40, 10))
    P.append(Lb([(.030, -.1705), (.012, -.1755), (0, -.176)], 'Item_BrassDark', 20))
    P += [screw(.0045, S(a, -.158, .0505)+Vector((0, .006, 0)), (math.cos(rad(a))*.6, .8, math.sin(rad(a))*.6), roll=a) for a in (45, 135, 225, 315)]
    # --- main coral shell (rear and front sections) with the cream band between
    P.append(Lb([(.058, -.140), (.0690, -.132), (.0760, -.118), (.0790, -.100), (.0790, -.084), (.0760, -.068), (.0715, -.058), (.0705, -.054)], 'Item_Coral', 48))
    P.append(Lb([(.0705, .066), (.0705, .115), (.0690, .165), (.0645, .205), (.0570, .236), (.0520, .250)], 'Item_Coral', 48))
    band = Lb([(.0705, -.054), (.0730, -.050), (.0735, -.040), (.0735, .052), (.0730, .062), (.0705, .066)], 'Item_Cream', 48)
    P.append(band)
    for f in (-.056, .068): P.append(torus('bt', .0722, .0042, 'Item_Brass', (0, -f, AZ), (90, 0, 0), 48, 8))
    P += [rivet(.0040, S(a, f, .0745), N(a), 'Item_Brass', 8) for f in (-.044, .056) for a in range(15, 360, 30) if not (-40 < a < 40)]
    # cream nose cone and brass mount collar
    P.append(Lb([(.0520, .250), (.0505, .275), (.0470, .300), (.0440, .312)], 'Item_Cream', 40))
    P.append(Lb([(.0430, .310), (.0500, .312), (.0530, .318), (.0530, .330), (.0490, .334), (.0490, .350), (.0545, .354), (.0555, .366), (.0520, .374), (.0360, .377), (.0300, .375), (.0240, .370), (.0240, .350), (0, .348)], 'Item_Brass', 40))
    P.append(Lb([(.0238, .3705), (.0225, .3720), (.0170, .3720), (0, .3700)][::-1], 'Item_Gunmetal', 24))
    for i in range(6):     # bayonet lugs the heads lock into
        a = 60*i+30; o = box('lug', (.010, .010, .008), 'Item_Steel', bv=.0025, seg=2); xform(o, (0, 0, .0265)); xform(o, rot=(0, a, 0)); xform(o, (0, -.366, AZ)); P.append(o)
    P += [rivet(.0034, S(a, .342, .0495), N(a), 'Item_Steel', 6) for a in range(0, 360, 45)]
    # --- vent fan housing on the +X flank
    FC = Vector((.0755, .000, AZ))
    hs = lathe('fh', [(.050, .040), (.050, .066), (.0485, .074), (.0525, .078), (.0545, .084), (.0525, .090), (.0455, .0915), (.0420, .0880), (.0420, .074), (.0300, .071), (0, .070)], 'Item_Brass', (0, 0, 0), (0, 90, 0), 48)
    xform(hs, (0, FC.y, AZ)); P.append(hs)
    P.append(lathe('fhw', [(.0505, .044), (.0505, .060), (.0478, .060)], 'Item_Coral', (0, FC.y, AZ), (0, 90, 0), 48))
    for r in (.0405, .029, .017): P.append(torus('gd', r, .0018, 'Item_Steel', (.0905, FC.y, AZ), (0, 90, 0), 36, 5))
    for i in range(8):
        a = 45*i+22.5; P.append(tube('gw', [Vector((.0905, FC.y+rr*math.cos(rad(a+k)), AZ+rr*math.sin(rad(a+k)))) for rr, k in ((.009, 0), (.020, 12), (.031, 22), (.041, 30))], .0018, 'Item_Steel', 5, smooth_pts=2))
    P.append(lathe('gc', [(0, .0935), (.0075, .0928), (.0095, .0905), (.0095, .0890)][::-1], 'Item_Gold', (0, FC.y, AZ), (0, 90, 0), 16))
    F = [lathe('hub', [(0, .072), (.012, .072), (.013, .080), (.009, .085), (0, .086)], 'Item_Brass', (0, FC.y, AZ), (0, 90, 0), 18)]
    def blade(u, v):
        rr = .011+.028*v; tw = rad(40-18*v); c = (u-.5)*(.016+.012*v); a = v*.25; y_, x_ = c*math.cos(tw), c*math.sin(tw)
        return (.079+x_, FC.y+rr*math.cos(a)-y_*math.sin(a), AZ+rr*math.sin(a)+y_*math.cos(a))
    for i in range(6):
        b = grid('bl', blade, 2, 3, 'Item_Cream' if i % 2 else 'Item_Coral', .0022); xform(b, (0, -FC.y, -AZ)); xform(b, rot=(60*i, 0, 0)); xform(b, (0, FC.y, AZ)); F.append(b)
    # --- heat gauge on the rear top, tilted at the player
    gd = Vector((.42, .30, .86)).normalized(); gp = S(62, -.098, .074)
    P.append(aim(lathe('gped', [(.020, -.010), (.0215, .000), (.0200, .006)], 'Item_BrassDark', n=24), gp, gd))
    P += dial(.0215, gp+gd*.010, gd, roll=0, needle=-30, depth=.010)
    # --- charge window along the top of the front section (rolled toward the player)
    W = []
    W.append(box('wf', (.034, .128, .022), 'Item_Brass', (0, -.150, AZ+.063), bv=.010, seg=3))
    W.append(box('wi', (.024, .116, .012), 'Item_Gunmetal', (0, -.150, AZ+.0705), bv=.005, seg=2))
    for y in (-.112, -.150, -.188): W.append(box('wb', (.030, .006, .006), 'Item_Brass', (0, y, AZ+.0775), bv=.0025, seg=2))
    W += [screw(.0030, (sx*.0125, y, AZ+.0745), (0, 0, 1), 'Item_Steel') for sx in (-1, 1) for y in (-.092, -.208)]
    gl = box('glow', (.019, .110, .012), 'Glow_Item_Teal', (0, -.150, AZ+.0735), bv=.0058, seg=3); G.append(gl)
    roll_about_axis(W+[gl], 28); P += W
    # tick marks on the +X side under the window
    for i in range(5): t = box('tk', (.004, .005, .010), 'Item_Cream', bv=.0015, seg=1); xform(t, S(38, .110+.022*i, .0712)); P.append(t)
    # --- "OLD BESS" plate on the +X flank, front section
    pa, pf0, pf1 = -8, .112, .222
    P.append(grid('pl', lambda u, v: tuple(S(pa-22+44*v, pf0+(pf1-pf0)*u, .0712)), 12, 6, 'Item_Brass', .0022, flip=True))
    tx = text('OLD BESS', .019, .003, 'Item_CoralDeep', res=2); xform(tx, rot=(0, 0, 90))
    xform(tx, (0, -(pf0+pf1)/2, 0)); deform(tx, lambda v: Vector(((.0745+v.x)*math.cos(rad(pa)+v.z/.0745), v.y, AZ+(.0745+v.x)*math.sin(rad(pa)+v.z/.0745))))
    P.append(tx)
    # --- underslung coolant canister + clamps + hose
    cz = AZ-.088; cy0, cy1 = -.110, -.232
    P.append(lathe('can', [(0, -.001), (.018, -.001), (.024, .004), (.026, .010), (.026, .112), (.024, .118), (.018, .123), (0, .123)], 'Item_Cream', (0, cy0, cz), (90, 0, 0), 32))
    P += [lathe('cc', [(.0225, -.004), (.0275, -.003), (.0285, .000), (.0285, .010), (.0275, .013), (.0225, .014)], 'Item_Brass', (0, y, cz), (90, 0, 0), 32) for y in (cy0+.004, cy1+.012)]
    P += [torus('cb', .0265, .0028, 'Item_Coral', (0, y, cz), (90, 0, 0), 32, 6) for y in (-.150, -.192)]
    P.append(cyl('cv', .007, .010, 'Item_Brass', (0, cy1-.003, cz), (90, 0, 0), .002, 1, 14)); P.append(cyl('cvk', .010, .006, 'Item_Coral', (0, cy1-.010, cz), (90, 0, 0), .002, 1, 14))
    for y in (-.130, -.212): P.append(box('cl', (.014, .014, .034), 'Item_BrassDark', (0, y, cz+.034), bv=.004, seg=2))
    P.append(hose('hs', [(.018, cy1-.004, cz+.004), (.040, cy1-.020, cz+.012), (.050, -.262, AZ-.020), (.040, -.272, AZ+.002)], .0068, 'Item_Rubber', 14, .16, 10))
    P.append(lathe('hc', [(.008, 0), (.0095, .002), (.0095, .010), (.008, .012)], 'Item_Brass', (.038, -.270, AZ+.004), (0, 0, 0), 14))
    # --- grip: rubber with finger grooves on a brass frame, swept back
    gt = Matrix.Rotation(rad(-16), 4, 'X')
    gp_ = lathe('grip', [(.012, -.072), (.024, -.070), (.0270, -.062), (.0272, -.040), (.0250, -.030), (.0272, -.018), (.0250, -.006), (.0272, .006), (.0250, .018), (.0272, .030), (.0276, .048), (.0270, .064), (.012, .068)], 'Item_Rubber', n=28, scale=(.80, 1.15, 1))
    gp_.data.transform(gt); P.append(gp_)
    pm = lathe('pom', [(0, -.088), (.019, -.087), (.026, -.082), (.0285, -.075), (.0262, -.068)], 'Item_Brass', n=28, scale=(.84, 1.16, 1)); pm.data.transform(gt); P.append(pm)
    for z in (-.050, .040):
        sr = torus('gs', .0272, .0028, 'Item_Brass', (0, 0, z), (0, 0, 0), 28, 6, scale=(.80, 1.15, 1)); sr.data.transform(gt); P.append(sr)
    P.append(box('gtop', (.048, .078, .024), 'Item_BrassDark', (0, .004, .052), bv=.009, seg=2))
    # trigger + guard
    P.append(tube('tg', [(0, -.016, -.006), (0, -.040, -.018), (0, -.068, -.014), (0, -.084, .010), (0, -.080, .040)], .0048, 'Item_Brass', 10, smooth_pts=3))
    P.append(tube('tr', [(0, -.050, .044), (0, -.054, .028), (0, -.050, .014), (0, -.042, .008)], .0050, 'Item_Coral', 10, smooth_pts=3, radii=[.0058, .0060, .0058, .0045]))
    # little rear sight fin
    P.append(prism('fin', [(-.004, 0), (.034, 0), (.026, .018), (.006, .018)], .006, 'Item_Brass', (0, .070, AZ+.064), (0, 0, 90), bv=.0025, seg=2))
    P.append(aim(lathe('led', [(.0062, -.004), (.0068, .002), (.0055, .0045)], 'Item_Brass', n=16), S(118, .030, .0745), N(118)))
    G.append(aim(sphere('ledg', .0044, 'Glow_Item_Red', (0, 0, 0), u=12, v=8), S(118, .030, .0782), N(118)))
    # --- muzzle empty, groups
    objs = pack({'Body': P, 'Fan': F, 'Glow': G}, pivots={'Fan': tuple(FC)})
    objs.append(empty('Muzzle', (0, -MUZ, AZ)))
    fin('dig_gun', objs, icon='dig_gun', view=(.95, -.25, .42), extra=[(.35, .80, .50), (-.7, -.6, .3)])

# ------------------------------------------------------------------ heads
def coupling(accent, fl=.016):
    """Brass bayonet plug that sits in the collar, a flange in the accent colour. Head faces -Y from y=0."""
    P = [Lh([(0, -.020), (.0185, -.020), (.0205, -.016), (.0205, -.002), (.0300, -.001), (.0420, .000), (.0450, .004), (.0450, fl-.004), (.0420, fl), (.0300, fl+.002), (0, fl+.002)], 'Item_Brass', 36)]
    P.append(Lh([(.0440, .0015), (.0470, .003), (.0470, fl-.003), (.0440, fl-.0015)], accent, 36))
    for i in range(3): o = box('lk', (.008, .009, .006), 'Item_Steel', bv=.002, seg=1); xform(o, (0, .010, .0215)); xform(o, rot=(0, 120*i, 0)); P.append(o)
    P += [rivet(.0032, (math.cos(rad(a))*.0465, -fl/2, math.sin(rad(a))*.0465), (math.cos(rad(a)), 0, math.sin(rad(a))), 'Item_Steel', 6) for a in range(0, 360, 60)]
    return P
def head_view(): return (.75, -.55, .45)

if want('head_trowel'):
    reset(); P = coupling('Item_Teal')
    P.append(Lh([(.030, .016), (.026, .030), (.016, .046), (.0120, .060), (.0110, .074), (0, .076)], 'Item_Teal', 28))
    P.append(torus('nr', .0135, .0030, 'Item_Brass', (0, -.056, 0), (90, 0, 0), 20, 5))
    B0, BL, BW = .070, .150, .046
    def half(v): return BW*(.55+.45*math.sin(min(1, v*1.6)*math.pi/2))*(1 if v < .55 else max(0, 1-((v-.55)/.45)**1.7)**.55)
    def bl(u, v): x = (2*u-1)*half(v); return (x, -(B0+BL*v), .040*(x/BW)**2*min(1, .35+v*3)-.016*v)
    b = grid('blade', bl, 16, 18, 'Item_Steel', .0050, -.5); P.append(b)
    P.append(tube('sp', [(0, -B0+.006, .000), (0, -B0-.030, -.002), (0, -B0-.070, -.008)], .0055, 'Item_Teal', 10, radii=[.0120, .0075, .0020]))
    P += [rivet(.0038, (0, -B0-y, .0008-.004*y/.03), (0, 0, 1), 'Item_Brass', 8) for y in (.006, .024)]
    o = pack({'Head': P}); fin('head_trowel', o, icon='head_trowel', view=head_view())

if want('head_spade'):
    reset(); P = coupling('Item_CeramicYellow')
    P.append(Lh([(.032, .016), (.028, .032), (.020, .050), (.0175, .072), (.019, .086), (0, .088)], 'Item_CeramicYellow', 30))
    P += [rivet(.0040, (s*.018, -.072, 0), (s, 0, 0), 'Item_Brass', 8) for s in (-1, 1)]
    B0, BL, BW = .080, .200, .068
    def half(v): return BW*(1 if v < .48 else max(0, 1-((v-.48)/.52)**1.35)**.8)
    def zz(x, v): return .020*(abs(x)/BW)**2.2-.012*math.sin(v*math.pi*.8)
    def bl(u, v): x = (2*u-1)*half(v); return (x, -(B0+BL*v), zz(x, v))
    b = grid('blade', bl, 20, 22, 'Item_Steel', .0055, -.5); P.append(b)
    # frog that runs down the blade, rolled treads on top
    fr = tube('frog', [(0, -.082, .000), (0, -.110, -.002), (0, -.150, -.008), (0, -.178, -.012)], .01, 'Item_CeramicYellow', 14, radii=[.019, .015, .009, .002]); xform(fr, scale=(1.6, 1, .45)); P.append(fr)
    P += [rivet(.0045, (s_*.012, -.098, .004), (0, 0, 1), 'Item_Brass', 8) for s_ in (-1, 1)]
    for s in (-1, 1): P.append(tube('tread', [(s*x, -B0-.002, zz(s*x, 0)+.004) for x in (.022, .045, .060, .066)], .0055, 'Item_SteelDark', 8, radii=[.004, .0058, .0058, .004]))
    o = pack({'Head': P}); fin('head_spade', o, icon='head_spade', view=head_view())

if want('head_pick'):
    reset(); P = coupling('Item_Coral')
    P.append(Lh([(.032, .016), (.026, .030), (.019, .046), (.0170, .090), (.0190, .100), (0, .102)], 'Item_Coral', 30))
    P += [torus('pr', .0180, .0030, 'Item_Brass', (0, -y, 0), (90, 0, 0), 20, 5) for y in (.050, .088)]
    # forged eye block
    P.append(box('eye', (.058, .052, .072), 'Item_Coral', (0, -.122, 0), bv=.014, seg=3))
    P.append(cyl('wedge', .012, .062, 'Item_Brass', (0, -.122, 0), (0, 90, 0), .003, 1, 16))
    P += [torus('eb', .0300, .0040, 'Item_Brass', (0, -.122, s_*.030), (0, 0, 0), 24, 6, scale=(1, .9, 1)) for s_ in (-1, 1)]
    # two curved points (vertical), faceted section, tapering
    prof = [(-.022, 0), (-.012, .022), (.012, .022), (.022, 0), (.012, -.022), (-.012, -.022)]
    for s in (-1, 1):
        path = [(0, -.122, s*.030), (0, -.124, s*.066), (0, -.136, s*.104), (0, -.160, s*.138), (0, -.196, s*.160)]
        Q = curve(path, 4); P.append(sweep('pt', Q, prof, 'Item_Steel', up=(1, 0, 0), scale=lambda t: 1.0-.92*t**1.2, ang=50))
    o = pack({'Head': P}); fin('head_pick', o, icon='head_pick', view=(.85, -.45, .30))

if want('head_auger'):
    reset(); P = coupling('Item_Navy')
    P.append(Lh([(.032, .016), (.028, .028), (.022, .040), (.022, .052), (.016, .060), (0, .060)], 'Item_Navy', 30))
    P.append(Lh([(.0150, .055), (.0135, .200), (.0080, .250), (.0, .275)], 'Item_Navy', 20))
    # helical flight
    f0, f1, turns = .062, .262, 2.7
    def ro(v): return .046*(1-v**1.5*.80)
    def fl(u, v):
        a = TAU*turns*v; r = .009+(ro(v)-.009)*u; f = f0+(f1-f0)*v
        return (r*math.cos(a), -f, r*math.sin(a))
    P.append(grid('flight', fl, 3, 160, 'Item_Brass', .007, -.5, ang=60))
    P.append(tube('edge', [Vector(fl(1, i/160)) for i in range(161)], .0036, 'Item_Steel', 6))
    P.append(Lh([(0, .264), (.0060, .262), (.0, .292)], 'Item_Steel', 12))
    o = pack({'Head': P}); fin('head_auger', o, icon='head_auger', view=head_view())

if want('head_lance'):
    reset(); P = coupling('Item_Brass'); G = []
    P.append(Lh([(.034, .016), (.032, .030), (.030, .034)], 'Item_Copper', 32))
    # ceramic insulator stack
    prof = [(.030, .034)]
    for i in range(5): f = .036+i*.022; prof += [(.031, f), (.036, f+.005), (.036, f+.010), (.031, f+.015), (.027, f+.020)]
    prof += [(.026, .148), (.022, .170), (.016, .192), (.0125, .200)]
    P.append(Lh(prof, 'Item_Ceramic', 36))
    P.append(Lh([(.0135, .196), (.0155, .198), (.0155, .214), (.0120, .220), (.0100, .222)], 'Item_Copper', 24))
    # copper feed pipes and coil
    for s in (-1, 1): P.append(tube('pipe', [(s*.040, -.020, .010), (s*.044, -.060, .014), (s*.042, -.120, .010), (s*.030, -.170, .004), (s*.016, -.196, .002)], .0045, 'Item_Copper', 8, smooth_pts=3))
    P.append(tube('coil', [((.0385)*math.cos(TAU*3.5*t), -(.040+.090*t), (.0385)*math.sin(TAU*3.5*t)) for t in [i/140 for i in range(141)]], .0026, 'Item_Brass', 6))
    G.append(Lh([(.0098, .220), (.0090, .232), (.0060, .246), (0, .252)], 'Glow_Item_Orange', 20))
    G.append(sphere('core', .0105, 'Glow_Item_Warm', (0, -.226, 0), (1, 1.4, 1), u=16, v=10))
    o = pack({'Head': P, 'Glow': G}); fin('head_lance', o, icon='head_lance', view=head_view())

if want('head_quake'):
    reset(); P = coupling('Item_Gunmetal'); G = []
    # heavy cylinder with ribs and slots showing the teal core
    P.append(Lh([(.034, .016), (.050, .020), (.056, .028), (.056, .036)], 'Item_Gunmetal', 40))
    P.append(Lh([(.050, .036), (.050, .132)], 'Item_SteelDark', 40))
    for i in range(5): f = .040+i*.020; P.append(torus('rib', .0545, .0060, 'Item_Brass', (0, -f, 0), (90, 0, 0), 40, 8))
    for a in range(0, 360, 60):
        P.append(box('bar', (.010, .100, .010), 'Item_SteelDark', (math.cos(rad(a))*.052, -.086, math.sin(rad(a))*.052), (0, -a, 0), bv=.003, seg=1))
    G.append(Lh([(.0465, .038), (.0465, .132)], 'Glow_Item_Teal', 32))
    # hazard collar and hammer face
    P.append(stripes(Lh([(.050, .132), (.058, .136), (.060, .142), (.060, .156), (.058, .162), (.050, .166)], 'Item_CeramicYellow', 24), 24, lambda i: i % 2 == 0, 'Hazard_Black'))
    P.append(Lh([(.034, .166), (.034, .176)], 'Item_Steel', 32))
    P.append(Lh([(.034, .176), (.062, .178), (.068, .186), (.068, .214), (.064, .222), (.050, .226), (.0, .227)], 'Item_Steel', 40))
    P += [screw(.0055, (math.cos(rad(a))*.044, -.2265, math.sin(rad(a))*.044), (0, -1, 0), 'Item_SteelDark', roll=a) for a in range(0, 360, 60)]
    G.append(Lh([(0, .2262), (.016, .2262), (.0175, .2282), (0, .2295)], 'Glow_Item_Teal', 20))
    o = pack({'Head': P, 'Glow': G}); fin('head_quake', o, icon='head_quake', view=head_view())
