"""Packs the strata tiles into 4x3 flipbook sheets that Unity imports as Texture2DArrays.
Slice order: s1..s10, surface_sand, bedrock.  Run: python3 art/textures/pack_strata.py"""
import os
from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "game", "Assets", "Art", "Textures")
SRC = os.path.join(ROOT, "Strata")
NAMES = [f"s{i}" for i in range(1, 11)] + ["surface_sand", "bedrock"]
TILE = 1024
for kind in ("albedo", "normal", "mask"):
    sheet = Image.new("RGBA" if kind == "albedo" else "RGB", (TILE * 4, TILE * 3))
    for i, n in enumerate(NAMES):
        im = Image.open(os.path.join(SRC, f"{n}_{kind}.png")).convert(sheet.mode).resize((TILE, TILE))
        sheet.paste(im, ((i % 4) * TILE, (i // 4) * TILE))
    out = os.path.join(ROOT, f"StrataArray_{kind}.png")
    sheet.convert("RGB").save(out)
    print(out)
