"""Overview composite of the boardwalk plaza: imports the exported FBX files and renders art/previews/Town/_overview.png.
Run after the model scripts: blender -b --factory-startup -P art/blender/town_overview.py"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from town_kit import *

def imp(sub, name, loc=(0, 0, 0), rz=0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, sub, name+'.fbx'))
    new = [o for o in bpy.data.objects if o not in before]
    root = [o for o in new if o.parent is None]
    for o in root:
        o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ o.matrix_world
    for o in new:
        if o.type == 'MESH':
            for sl in o.material_slots:
                if sl.material:
                    n = sl.material.name.split('.')[0]
                    if n in PALETTE: sl.material = mat(n)
    return new

reset()
B = .6   # boardwalk deck height
objs = []
# boardwalk deck over the plaza
for i in range(-4, 4):
    for j in range(-1, 6):
        objs += imp('Env', 'boardwalk_tile', (i*4+2, j*4+2, 0))
for i in range(-4, 4):
    if i in (-1, 0): continue
    objs += imp('Env', 'boardwalk_rail', (i*4+2, -4.0+.1, B))
objs += imp('Env', 'boardwalk_stairs', (-2, -4, 0)) + imp('Env', 'boardwalk_stairs', (2, -4, 0))
# buildings round the plaza (fronts face the middle)
objs += imp('Town', 'shop_museum', (0, 19.5, B))
objs += imp('Town', 'shop_sell', (-10, 17, B)) + imp('Town', 'chalkboard', (-8.2, 13.4, B), -20)
objs += imp('Town', 'shop_gear', (10, 17, B))
objs += imp('Town', 'shop_forge', (13, 6.5, B), -90)
objs += imp('Town', 'shop_mayor', (12.5, -.8, B), -45)
objs += imp('Town', 'shop_bounty', (-13, 6.5, B), 90) + imp('Town', 'bounty_board', (-11.5, .6, B), 65)
# plaza dressing
for x, y in ((-5, 9), (5, 9), (-5, 3), (5, 3)): objs += imp('Env', 'lantern_post', (x, y, B), 90)
objs += imp('Env', 'bunting', (-5, 6, B+2.72), 90) + imp('Env', 'bunting', (5, 6, B+2.72), 90)
for x in (-2.6, 2.6): objs += imp('Env', 'bench', (x, 12.5, B), 180)
objs += imp('Env', 'flower_planter', (0, 7.5, B)) + imp('Env', 'flower_planter', (0, 4.5, B)) + imp('Env', 'trash_can', (6.2, 1.5, B)) + imp('Env', 'barrel', (-6.2, 1.5, B)) + imp('Env', 'crate', (-7.2, 1.8, B), 12)
for x, y, n in ((-18.5, 15, 'palm_a'), (18.5, 15, 'palm_b'), (-18.5, 2, 'palm_c'), (19, -2, 'palm_a'), (-6, 26.5, 'palm_b'), (7, 27, 'palm_c')): objs += imp('Env', n, (x, y, 0), x*7)
# the claim below the steps: Lift, shed, sign, fence
objs += imp('Town', 'lift_tower', (0, -14, 0), 180)
objs += imp('Town', 'lot9_shed', (-11, -11, 0), 120) + imp('Town', 'lot9_sign', (6.5, -9.0, 0), -10)
for i in range(9): objs += imp('Town', 'fence_post', (-16+4*i, -7.5, 0))
for i in range(8): objs += imp('Town', 'rope_span', (-14+4*i, -7.5, 0))
for x, y, n in ((-18, -9, 'dune_grass_a'), (15, -11, 'dune_grass_b'), (19, -13, 'rock_b'), (-21, -3, 'rock_e'), (11, -15, 'umbrella_a'), (13.5, -14, 'beach_chair'), (12, -16.5, 'beach_towel'), (-16, -14, 'driftwood_a'), (9, -12.5, 'sandcastle')): objs += imp('Env', n, (x, y, 0))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
g = cyl('ground', 120, .02, 'Sand', (0, 0, -.011), n=64, bv=0); a = g.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
for d in a.data: d.color = (1, 1, 1, 1)
sea = cyl('sea', 200, .02, 'Water_Sea', (0, -150, -.05), n=64, bv=0)
os.makedirs(os.path.join(PREV, 'Town'), exist_ok=True)
preview(os.path.join(PREV, 'Town', '_overview.png'), (30, -40, 30), (0, 4, 2), 32, (1600, 1000), '#A6DDF2')
preview(os.path.join(PREV, 'Town', '_overview_street.png'), (3, -2.5, 2.3), (-2, 16, 3.5), 24, (1600, 1000), '#A6DDF2')
