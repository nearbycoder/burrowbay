"""Gear shop-display models: backpack, jetpack, boots, lantern_helmet, radar_unit, coolant_tank, hull_vest, magnet_glove.
Pivot at the base centre, front -Y. Run: blender -b --factory-startup -P art/blender/item_gear.py  (ONLY=jetpack ...)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from item_kit import *

PALETTE.update({'Item_Frost': ('#EAF8FF', .0, .40, 0), 'Item_Knit': ('#F2E3C4', .0, .12, 0), 'Item_Quilt': ('#2C8C94', .0, .42, 0),
                'Item_CopperCoil': ('#D9773F', 1., .70, 0)})

def buckle(loc=(0, 0, 0), w=.034, h=.030, m='Item_Brass'):
    """Strap buckle facing +Z at the origin (aim it where it goes)."""
    return [box('bk', (w, h, .006), m, bv=.0025, seg=1), box('bkh', (w-.012, h-.012, .010), 'Item_LeatherDark', (0, 0, .001), bv=.002, seg=1),
            cyl('bp', .0025, h-.004, 'Item_Steel', (0, 0, .006), (90, 0, 0), 0, n=6)]

def strap_v(x, y0, path, w=.030, t=.006, m='Item_Leather'):
    return strap('sv', [(x, y, z) for y, z in path], w, t, m, up=(1, 0, 0))

if want('backpack'):
    reset(); P = []
    P.append(box('body', (.34, .20, .40), 'Item_Canvas', (0, 0, .21), bv=.060, seg=4))
    P.append(box('base', (.33, .19, .04), 'Item_LeatherDark', (0, 0, .025), bv=.016, seg=3))
    # top flap folding over the front
    P.append(box('flapT', (.35, .21, .03), 'Item_CanvasDark', (0, 0, .405), bv=.014, seg=3))
    fl = prism('flapF', rrect(.30, .17, .05, 6, 0, -.075)+[(.15, .0), (-.15, 0)], .022, 'Item_CanvasDark', bv=.008, seg=2); fl.data.transform(Matrix.Translation((0, 0, 0)))
    P.append(fl); xform(fl, (0, -.106, .42))
    for x in (-.085, .085):
        P.append(strap('st', [(x, .08, .421), (x, -.02, .424), (x, -.105, .415), (x, -.120, .36), (x, -.122, .29)], .032, .006, 'Item_Leather', up=(0, 0, 1)))
        P += aims(buckle((0, 0, 0)), (x, -.124, .30), (0, -1, 0))
    # badge on the flap
    P.append(cyl('bd', .030, .008, 'Item_Coral', (0, -.122, .37), (90, 0, 0), .003, 1, 24)); P.append(cyl('bd2', .022, .004, 'Item_Cream', (0, -.127, .37), (90, 0, 0), .0015, 1, 24))
    sh = prism('shovel', [(-.004, -.014), (.004, -.014), (.004, .002), (.010, .004), (.010, .016), (0, .022), (-.010, .016), (-.010, .004), (-.004, .002)], .003, 'Item_CoralDeep', bv=0); xform(sh, (0, -.130, .368)); P.append(sh)
    # front pocket
    P.append(box('pk', (.24, .07, .15), 'Item_Canvas', (0, -.11, .14), bv=.030, seg=3))
    pf = prism('pkf', rrect(.25, .07, .025, 5, 0, -.020)+[(.125, .02), (-.125, .02)], .018, 'Item_CanvasDark', bv=.006, seg=2); xform(pf, (0, -.148, .205)); P.append(pf)
    P += aims(buckle((0, 0, 0), w=.026, h=.024), (0, -.160, .175), (0, -1, 0))
    P.append(strap('ps', [(0, -.150, .215), (0, -.158, .19), (0, -.159, .165)], .022, .005, 'Item_Leather', up=(0, 0, 1)))
    # side bottle pockets
    for s in (-1, 1):
        P.append(lathe('sp', [(0, 0), (.050, 0), (.055, .02), (.055, .13), (.050, .14), (0, .14)], 'Item_CanvasDark', (s*.18, 0, .06), n=24)); xform(P[-1], scale=(.7, 1, 1)); xform(P[-1], (s*.18*.3, 0, 0))
        P.append(torus('spr', .053, .006, 'Item_Leather', (s*.18, 0, .19), n=24, k=6, scale=(.72, 1, 1)))
    # bedroll on top
    P.append(lathe('roll', [(0, -.19), (.045, -.19), (.055, -.18), (.055, .18), (.045, .19), (0, .19)], 'Item_Olive', (0, .01, .475), (0, 90, 0), 28))
    for x in (-.11, .11): P.append(torus('rs', .058, .007, 'Item_Leather', (x, .01, .475), (0, 90, 0), 28, 6))
    sw = [Vector((0, .01, .475))+Vector((0, .045*math.cos(rad(a)), .045*math.sin(rad(a)))) for a in range(0, 360, 30)]
    P.append(disc(.045, 'Item_CanvasDark', (-.192, .01, .475), (-1, 0, 0), 20)); P.append(disc(.045, 'Item_CanvasDark', (.192, .01, .475), (1, 0, 0), 20))
    for k in range(3): P.append(torus('sw', .012+.011*k, .0022, 'Item_Olive', (.193, .01, .475), (0, 90, 0), 20, 4))
    # shoulder straps on the back
    for x in (-.08, .08):
        P.append(strap('sh', [(x, .09, .39), (x, .14, .37), (x*1.1, .16, .26), (x*1.2, .14, .14), (x*1.25, .10, .08)], .045, .012, 'Item_LeatherDark', up=(0, 1, 0)))
    # tin mug clipped on the side
    P.append(lathe('mug', [(0, 0), (.028, 0), (.030, .004), (.030, .060), (.026, .060), (.026, .006), (0, .006)], 'Item_Coral', (.20, -.05, .23), n=20))
    P.append(tube('mh', [(.222, -.05, .27), (.240, -.05, .27), (.244, -.05, .25), (.240, -.05, .235), (.222, -.05, .237)], .004, 'Item_Coral', 6, smooth_pts=2))
    P.append(torus('crb', .016, .003, 'Item_Steel', (.19, -.05, .305), (0, 90, 0), 16, 5, scale=(1, 1, 1.5)))
    o = pack({'backpack': P}); fin('backpack', o, icon='gear_pack')

if want('jetpack'):
    reset(); P = []; G = []
    P.append(box('plate', (.30, .05, .42), 'Item_Cream', (0, .06, .29), bv=.035, seg=4))
    P.append(box('spine', (.07, .05, .36), 'Item_Brass', (0, .018, .30), bv=.015, seg=3))
    for s in (-1, 1):
        x = s*.092; y = -.025
        P.append(lathe('tank', [(0, .14), (.040, .14), (.062, .155), (.072, .18), (.074, .21), (.074, .43), (.070, .46), (.055, .49), (.030, .505), (0, .51)], 'Item_Coral', (x, y, 0), n=36))
        for z in (.225, .415): P.append(torus('tb', .0755, .0060, 'Item_Brass', (x, y, z), n=36, k=8))
        P.append(stripes(lathe('ts', [(.0745, .29), (.0752, .295), (.0752, .335), (.0745, .34)], 'Item_Cream', (x, y, 0), n=36), 36, lambda i: (i//3) % 2 == 0, 'Item_CoralDeep'))
        P.append(cyl('valve', .010, .03, 'Item_Brass', (x, y, .52), n=12)); P.append(torus('vw', .022, .0045, 'Item_Red', (x, y, .538), n=24, k=6))
        for a in range(0, 360, 90): P.append(cyl('vs', .0025, .044, 'Item_Red', (x, y, .538), (0, 90, a), 0, n=6))
        # nozzle
        P.append(lathe('nz', [(.034, .14), (.028, .13), (.026, .12), (.036, .095), (.048, .062), (.052, .058), (.044, .058), (.032, .080), (.020, .110), (0, .112)], 'Item_BrassDark', (x, y, 0), n=28))
        G.append(lathe('ng', [(0, .085), (.030, .080), (.042, .064), (0, .064)], 'Glow_Item_Orange', (x, y, 0), n=24))
        # rocket fins
        fn = prism('fin', [(0, 0), (.060, -.03), (.062, .03), (0, .12)], .012, 'Item_Coral', bv=.004, seg=2); xform(fn, rot=(0, 0, 0)); xform(fn, (0, 0, 0))
        xform(fn, scale=(s, 1, 1)); xform(fn, (x+s*.066, y, .13)); P.append(fn)
    # gauge and pipes between tanks
    P += dial(.028, (0, -.02, .45), (0, -1, .25), needle=50, depth=.016)
    for s in (-1, 1): P.append(tube('pp', [(s*.06, -.02, .50), (s*.03, -.02, .515), (0, -.02, .495), (0, -.02, .475)], .006, 'Item_Copper', 8, smooth_pts=3))
    P.append(box('ctl', (.06, .04, .07), 'Item_Gunmetal', (0, -.02, .20), bv=.012, seg=2)); P.append(cyl('btn', .012, .012, 'Item_Red', (0, -.042, .21), (90, 0, 0), .003, 1, 16))
    for s in (-1, 1):
        P.append(strap('sh', [(s*.08, .085, .48), (s*.08, .14, .44), (s*.09, .17, .32), (s*.10, .15, .20), (s*.11, .10, .14)], .042, .012, 'Item_LeatherDark', up=(0, 1, 0)))
    objs = pack({'jetpack': P, 'Glow': G}); recentre(objs, 'base'); fin('jetpack', objs, icon='gear_jetpack')

def boot(side=1):
    P = []
    up = blob('upper', [('ell', (0, -.02, .075), (.058, .125, .052)), ('ell', (0, -.115, .060), (.056, .060, .042)), ('cap', (0, .055, .07), (0, .050, .180), .058, .054), ('ell', (0, .03, .085), (.06, .07, .06))], 'Item_Leather', .008, sm=4)
    decim(up, 3000); P.append(up)
    P.append(lathe('cuff', [(.050, .196), (.062, .198), (.068, .215), (.064, .232), (.052, .238), (.044, .232)], 'Item_Knit', (0, .05, 0), n=28))
    P.append(cyl('hole', .046, .01, 'Item_LeatherDark', (0, .05, .228), n=24, bv=0))
    # toe cap
    tc = sphere('toe', 1, 'Item_Coral', (0, -.128, .056), (.057, .052, .036), u=24, v=14); P.append(tc)
    # sole: footprint outline extruded down
    fp = []
    for i in range(24):
        t = TAU*i/24; x = .064*math.cos(t); y = -.03+.135*math.sin(t)
        if math.sin(t) < 0: x *= 1.06
        fp.append((x, y))
    so = prism('sole', fp, .030, 'Item_Rubber', bv=.008, seg=2); xform(so, rot=(-90, 0, 0)); xform(so, (0, 0, .028)); P.append(so)
    for i in range(6): P.append(box('tread', (.11, .012, .010), 'Item_Rubber', (0, -.150+i*.028, .010), bv=.004, seg=1))
    # spring heel
    P.append(tube('spring', [(.028*math.cos(TAU*3.2*t), .07+.028*math.sin(TAU*3.2*t), .010-.0*t-.055*t) for t in [i/80 for i in range(81)]], .0055, 'Item_Steel', 6))
    P.append(cyl('pad', .040, .014, 'Item_Rubber', (0, .07, -.050), n=24, bv=.004, seg=1))
    # laces & eyelets
    for i in range(5):
        y = -.085+i*.030; z = .115+i*.018
        for s in (-1, 1): P.append(torus('ey', .0060, .0018, 'Item_Brass', (s*.026, y, z+.004), (60, 0, s*20), 10, 4))
        P.append(tube('lc', [(-.026, y, z+.006), (0, y+.012, z+.016), (.026, y+.026, z+.020)], .0032, 'Item_Cream', 6))
        P.append(tube('lc2', [(.026, y, z+.006), (0, y+.012, z+.017), (-.026, y+.026, z+.020)], .0032, 'Item_Cream', 6))
    P.append(tube('bow', [(0, .062, .21), (-.03, .05, .235), (-.04, .07, .245), (-.01, .066, .222), (0, .062, .21), (.03, .05, .235), (.04, .07, .245), (.01, .066, .222)], .0032, 'Item_Cream', 6, smooth_pts=2))
    for o in P:
        if o: xform(o, (0, 0, .055))
    return [o for o in P if o]

if want('boots'):
    reset(); P = []
    P += place(boot(), (-.075, 0, 0), (0, 0, -8)); P += place(boot(), (.085, .03, 0), (0, 0, 6))
    o = pack({'boots': P}); recentre(o, 'base'); fin('boots', o, icon='gear_boots', view=(.75, -.75, .45))

if want('lantern_helmet'):
    reset(); P = []; G = []
    dome = lathe('dome', [(.128, .020), (.130, .050), (.124, .090), (.108, .125), (.082, .150), (.048, .166), (0, .171)], 'Item_CeramicYellow', n=48); xform(dome, scale=(.92, 1.06, 1)); P.append(dome)
    P.append(strap('crest', [(0, .135, .060), (0, .118, .118), (0, .07, .160), (0, 0, .176), (0, -.07, .160), (0, -.118, .118), (0, -.135, .060)], .040, .012, 'Item_CeramicYellow', up=(1, 0, 0)))
    brim = lathe('brim', [(.120, .012), (.150, .010), (.170, .004), (.172, -.002), (.150, .004), (.118, .006)], 'Item_CeramicYellow', n=48); xform(brim, scale=(.92, 1.10, 1)); xform(brim, (0, -.012, .012)); P.append(brim)
    P.append(torus('band', .127, .006, 'Item_Brass', (0, 0, .030), n=48, k=8, scale=(.92, 1.06, 1)))
    # lamp housing on the front
    P.append(box('brk', (.050, .03, .06), 'Item_Brass', (0, -.130, .095), (-12, 0, 0), bv=.010, seg=2))
    lp = lathe('lamp', [(0, .00), (.030, .00), (.036, .010), (.040, .045), (.046, .050), (.046, .062), (.040, .064)], 'Item_Brass', n=32); xform(lp, rot=(90, 0, 0)); xform(lp, (0, -.140, .105)); P.append(lp)
    P.append(torus('bz', .042, .005, 'Item_BrassDark', (0, -.204, .105), (90, 0, 0), 32, 6))
    G.append(xform(sphere('lens', .038, 'Glow_Item_Warm', (0, 0, 0), (1, .35, 1), u=24, v=12), (0, -.203, .105)))
    for a in range(0, 360, 90): P.append(box('cg', (.004, .008, .078), 'Item_BrassDark', (0, -.212, .105), (0, a+45, 0), bv=0))
    # cable to the battery box at the back
    P.append(tube('cab', [(0, -.120, .14), (.06, -.05, .17), (.09, .05, .16), (.08, .13, .10)], .0055, 'Item_Rubber', 8, smooth_pts=4))
    P.append(box('bat', (.07, .04, .05), 'Item_Navy', (.05, .145, .075), (0, 0, -20), bv=.010, seg=2))
    for s in (-1, 1):
        P.append(strap('chin', [(s*.118, -.02, .03), (s*.116, -.02, -.03), (s*.08, -.03, -.08), (0, -.04, -.095)], .020, .005, 'Item_Leather', up=(0, 1, 0)))
        P.append(rivet(.008, (s*.118, -.02, .035), (s, 0, 0), 'Item_Brass', 10))
    objs = pack({'lantern_helmet': P, 'Glow': G}); recentre(objs, 'base'); fin('lantern_helmet', objs, icon='gear_lantern', view=(.6, -.85, .45))

if want('radar_unit'):
    reset(); P = []; G = []
    P.append(box('body', (.22, .11, .16), 'Item_Teal', (0, 0, .10), bv=.030, seg=4))
    P.append(box('bot', (.21, .10, .02), 'Item_TealDeep', (0, 0, .015), bv=.008, seg=2))
    # tilted round screen on the front
    sc = Vector((-.035, -.056, .105)); sn = Vector((0, -1, .35)).normalized()
    P.append(aim(lathe('bez', [(0, -.01), (.052, -.01), (.058, .000), (.058, .008), (.050, .012), (.046, .006), (0, .006)], 'Item_Brass', n=36), sc, sn))
    P.append(aim(lathe('scr', [(0, .005), (.046, .005), (0, .008)], 'Screen_Dark', n=32), sc, sn))
    for r in (.014, .028, .041): G.append(aim(torus('rr', r, .0014, 'Glow_Item_Green', (0, 0, .008), n=32, k=4), sc, sn))
    sw = prism('sw', [(0, 0)]+[polar(.043, a) for a in range(30, 81, 10)], .002, 'Glow_Item_Green', bv=0); xform(sw, rot=(-90, 0, 0)); xform(sw, (0, 0, .009)); G.append(aim(sw, sc, sn))
    for p in ((.012, .018), (-.020, -.010)): G.append(aim(sphere('blip', .0045, 'Glow_Item_Gold', (p[0], p[1], .010), (1, 1, .5), u=8, v=5), sc, sn))
    # knobs, toggles, speaker slots on the right
    for i, z in enumerate((.135, .085)): P.append(cyl('kn', .014, .016, 'Item_Coral', (.065, -.060, z), (90, 0, 0), .004, 1, 18)); P.append(box('kt', (.004, .004, .010), 'Item_Cream', (.065, -.069, z+.006), bv=0))
    for k in range(4): P.append(box('sl', (.030, .004, .005), 'Item_TealDeep', (.065, -.056, .040+k*.010), bv=.0015, seg=1))
    P.append(cyl('tg', .005, .022, 'Item_Steel', (.0, -.05, .175), (0, 0, 0), 0, n=8))
    # dish on a stalk
    P.append(cyl('stalk', .010, .07, 'Item_Brass', (-.05, .02, .21), n=14))
    dsh = lathe('dish', [(0, 0), (.020, .002), (.045, .012), (.065, .028), (.068, .030), (.064, .031), (.044, .016), (.020, .007), (0, .005)], 'Item_Cream', n=36); xform(dsh, rot=(55, 0, -25)); xform(dsh, (-.05, .02, .255)); P.append(dsh)
    ax = Matrix.Rotation(rad(-25), 3, 'Z') @ Matrix.Rotation(rad(55), 3, 'X') @ Vector((0, 0, 1)); c0 = Vector((-.05, .02, .255))
    for a in (0, 120, 240):
        q = Matrix.Rotation(rad(-25), 3, 'Z') @ Matrix.Rotation(rad(55), 3, 'X') @ Vector((.05*math.cos(rad(a)), .05*math.sin(rad(a)), .022))
        P.append(tube('strut', [c0+q, c0+ax*.055], .0018, 'Item_Brass', 5))
    P.append(sphere('fh', .008, 'Item_Red', c0+ax*.058, u=10, v=6))
    # carry handle
    P.append(tube('hd', [(.07, .03, .178), (.07, .03, .215), (.09, .03, .232), (.10, .03, .215), (.10, .03, .178)], .007, 'Item_Rubber', 8, smooth_pts=3))
    objs = pack({'radar_unit': P, 'Glow': G}); fin('radar_unit', objs, icon='gear_radar', view=(.55, -.9, .5))

if want('coolant_tank'):
    reset(); P = []; G = []
    P.append(lathe('tank', [(0, 0), (.070, 0), (.085, .012), (.092, .035), (.092, .330), (.085, .355), (.068, .370), (.030, .378), (0, .380)], 'Item_Cream', n=48))
    for z in (.060, .300): P.append(torus('band', .0935, .008, 'Item_Teal', (0, 0, z), n=48, k=8))
    # glass gauge strip showing the coolant
    P.append(box('wfr', (.040, .02, .20), 'Item_Brass', (0, -.088, .18), bv=.009, seg=2))
    G.append(box('cool', (.024, .02, .175), 'Glow_Item_Blue', (0, -.094, .18), bv=.006, seg=2))
    for z in (.12, .18, .24): P.append(box('tk', (.032, .006, .004), 'Item_Brass', (0, -.104, z), bv=0))
    # snowflake badge
    for a in (0, 60, 120): P.append(box('sf', (.006, .004, .050), 'Item_TealDeep', (.0, 0, 0), (0, a, 0), bv=.001, seg=1))
    for o in P[-3:]: around(o, .0925, 60, .20)
    # frost on the shoulder
    R_ = random.Random(5)
    for i in range(14):
        a = R_.uniform(0, TAU); z = R_.uniform(.33, .37); r = .092 if z < .355 else .078
        P.append(sphere('fr', R_.uniform(.010, .018), 'Item_Frost', (r*math.cos(a), r*math.sin(a), z), (1, 1, .5), u=10, v=6))
    # valve, gauge, hoses
    P.append(cyl('neck', .018, .03, 'Item_Brass', (0, 0, .39), n=16)); P.append(torus('vw', .030, .006, 'Item_Teal', (0, 0, .41), n=24, k=6))
    for a in range(0, 360, 60): P.append(cyl('vs', .003, .06, 'Item_Teal', (0, 0, .41), (0, 90, a), 0, n=6))
    P += dial(.024, (.065, -.050, .345), (.6, -.5, .6), needle=-20, depth=.012)
    P.append(hose('h1', [(-.06, .02, .36), (-.10, .03, .42), (-.14, .02, .38), (-.13, -.01, .26)], .011, 'Item_Rubber', 18, .16, 10))
    P.append(lathe('hc', [(.013, 0), (.016, .004), (.016, .016), (.013, .020)], 'Item_Brass', (-.13, -.01, .24), n=16))
    for z in (.10, .27):
        P.append(strap('bs', [(.06, .065, z), (0, .094, z), (-.06, .065, z)], .028, .007, 'Item_Leather'))
    objs = pack({'coolant_tank': P, 'Glow': G}); fin('coolant_tank', objs, icon='gear_coolant')

if want('hull_vest'):
    reset(); P = []
    prof = [(.150, .00), (.158, .06), (.168, .16), (.172, .26), (.166, .34), (.148, .40), (.115, .44), (.075, .465)]
    sx, sy = 1.0, .66
    def shell(r_off, m, name):
        o = lathe(name, [(r+r_off, z) for r, z in prof], m, n=40, angle=50); xform(o, scale=(sx, sy, 1)); return o
    v = shell(0, 'Item_Quilt', 'vest'); s_ = v.modifiers.new('s', 'SOLIDIFY'); s_.thickness = .025; s_.offset = 1; apply_mods(v)
    for s in (-1, 1):
        c = cyl('arm', .085, .2, 'Item_Quilt', (s*.19, 0, .33), (0, 90, 0), 0, n=24); xform(c, scale=(1, 1, 1.35)); boolean(v, c)
    fc = box('front', (.06, .3, .5), 'Item_Quilt', (0, -.15, .26), bv=0); boolean(v, fc)
    smooth(v, 40); P.append(v)
    # quilting ridges
    for z in (.08, .16, .24, .32):
        r = .0 + next(r0+(r1-r0)*(z-z0)/(z1-z0) for (r0, z0), (r1, z1) in zip(prof, prof[1:]) if z0 <= z <= z1)
        q = torus('q', r+.023, .006, 'Item_TealDeep', (0, 0, z), n=48, k=6, scale=(sx, sy*1.0, 1))
        cut = box('qc', (.07, .3, .1), 'Item_Cream', (0, -.15, z), bv=0); boolean(q, cut)
        if z > .20:
            for s in (-1, 1): boolean(q, xform(cyl('qa', .085, .2, 'Item_Cream', (s*.19, 0, .33), (0, 90, 0), 0, n=24), scale=(1, 1, 1.35)))
        P.append(q)
    # collar, piping on the opening, straps & buckles across the front
    P.append(torus('col', .088, .016, 'Item_Navy', (0, 0, .468), n=40, k=8, scale=(1, .70, .9)))
    for s in (-1, 1):
        P.append(tube('pipe', [(s*.034, -.105, .02), (s*.034, -.112, .16), (s*.034, -.114, .26), (s*.034, -.106, .36), (s*.040, -.085, .43)], .008, 'Item_Navy', 8, smooth_pts=3))
    for z in (.10, .21, .32):
        P.append(strap('fs', [(-.075, -.108, z), (-.02, -.122, z), (.02, -.122, z), (.075, -.108, z)], .024, .006, 'Item_Leather', up=(0, 0, 1)))
        P += aims(buckle((0, 0, 0), w=.03, h=.032), (.0, -.128, z), (0, -1, 0))
    # coral heart patch
    hp = [(0, -.036)]+[(.0028*16*math.sin(t)**3, .0028*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))) for t in [math.pi*i/12 for i in range(1, 12)]]
    hp = hp+[(-x, z) for x, z in hp[1:][::-1]]
    h = prism('heart', hp, .008, 'Item_Coral', bv=.003, seg=2); xform(h, rot=(0, 0, 0)); xform(h, (0, 0, 0)); xform(h, rot=(0, 0, 32)); xform(h, (-.085, -.112, .29)); P.append(h)
    for s in (-1, 1): P.append(sphere('pad', 1, 'Item_Quilt', (s*.10, .0, .445), (.06, .075, .030), (0, s*-18, 0), u=20, v=12))
    o = pack({'hull_vest': P}); fin('hull_vest', o, icon='gear_hull', view=(.55, -.9, .35))

if want('magnet_glove'):
    reset(); P = []; G = []
    E = [('ell', (0, 0, .045), (.055, .065, .030))]
    for i, x in enumerate((-.036, -.012, .012, .036)):
        L = (.052, .062, .060, .046)[i]
        E.append(('cap', (x, -.045, .048), (x*1.05, -.045-L*.65, .040), .0155, .0145))
        E.append(('cap', (x*1.05, -.045-L*.65, .040), (x*1.1, -.045-L, .020), .0145, .0130))
    E.append(('cap', (.050, -.005, .035), (.075, -.040, .032), .018, .016)); E.append(('cap', (.075, -.040, .032), (.080, -.065, .030), .016, .014))
    gl = blob('glove', E, 'Item_LeatherDark', .006, sm=4); decim(gl, 5000); P.append(gl)
    P.append(lathe('cuff', [(.050, .045), (.062, .050), (.070, .110), (.066, .116), (.050, .112)], 'Item_Coral', n=32)); xform(P[-1], rot=(-90, 0, 0)); xform(P[-1], scale=(1, 1, .62)); xform(P[-1], (0, -.01, .045))
    P.append(torus('cr', .067, .007, 'Item_Cream', (0, .104, .045), (90, 0, 0), 32, 6, scale=(1, .62, 1)))
    # horseshoe magnet on the back of the hand
    path = [(-.032, -.080, .080), (-.032, -.010, .080)]+[(-.032*math.cos(rad(a)), -.010+.032*math.sin(rad(a)), .080) for a in range(15, 166, 15)]+[(.032, -.010, .080), (.032, -.080, .080)]
    P.append(strap('mag', path, .022, .022, 'Item_Red', up=(0, 0, 1)))
    for s in (-1, 1):
        P.append(box('pole', (.024, .022, .024), 'Item_Steel', (s*.032, -.090, .080), bv=.004, seg=2))
        for k in range(6): P.append(torus('coil', .0155, .0028, 'Item_CopperCoil', (s*.032, -.030-.007*k, .080), (90, 0, 0), 14, 5))
    P.append(box('plate', (.090, .060, .010), 'Item_Brass', (0, .005, .070), bv=.004, seg=2))
    P += [rivet(.004, (x, y, .075), (0, 0, 1), 'Item_Steel') for x in (-.038, .038) for y in (-.018, .028)]
    G.append(sphere('led', .007, 'Glow_Item_Blue', (0, .030, .080), u=10, v=6))
    for s in (-1, 1):
        for k in range(2): G.append(xform(torus('arc', .010+.007*k, .0016, 'Glow_Item_Blue', (0, 0, 0), (0, 0, 0), 16, 4), (s*.032, -.108-.006*k, .080), (90, 0, 0)))
    objs = pack({'magnet_glove': P, 'Glow': G}); recentre(objs, 'base'); fin('magnet_glove', objs, icon='gear_magnet', view=(.6, -.8, .6))
