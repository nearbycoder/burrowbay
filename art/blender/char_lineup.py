"""Lineup check: re-imports every exported character FBX (exactly what Unity gets), rebuilds the materials by name from
the palette and renders them side by side to art/previews/Chars/_lineup.png.
blender -b --factory-startup -P char_lineup.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from char_kit import *

ORDER = ['pike', 'dex', 'finch', 'marge', 'mayor', 'nana', 'juni', 'pebble']
GAP = {'pebble': .75, 'mayor': 1.0, 'marge': .95}

def load(cid, x):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, 'Chars', cid+'.fbx')); new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == 'MESH':
            ca = o.data.color_attributes
            if len(ca) and 'Col' not in ca: ca[0].name = 'Col'
            for i, sl in enumerate(o.material_slots):
                if sl.material:
                    n = sl.material.name.split('.')[0]
                    if n in PALETTE: o.material_slots[i].material = mat(n)
    root = [o for o in new if o.parent is None][0]; root.location.x += x; return new

if __name__ == '__main__':
    reset(); x = 0; xs = []
    for i, c in enumerate(ORDER):
        if i: x += (GAP.get(c, .85)+GAP.get(ORDER[i-1], .85))/2
        load(c, x); xs.append(x)
    mid = (xs[0]+xs[-1])/2; tweak_materials()
    studio(os.path.join(PREV, '_lineup.png'), (mid, -9.5, 1.55), (mid, 0, .88), 42, (2400, 1000), 96, transparent=False, floor=30)
