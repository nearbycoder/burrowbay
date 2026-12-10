"""Contact sheets: python3 art/blender/item_sheet.py <out.png> <cols> <file1> <file2> ...  (labels from file names)."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
T = 300; pad = 26
font = ImageFont.truetype(os.path.join(os.path.dirname(__file__), '../../game/Assets/Resources/Fonts/Nunito-Bold.ttf'), 17)
rows = (len(files)+cols-1)//cols
sheet = Image.new('RGB', (cols*T, rows*(T+pad)), (46, 58, 74))
d = ImageDraw.Draw(sheet)
for k, f in enumerate(files):
    im = Image.open(f).convert('RGBA'); im.thumbnail((T, T))
    x, y = (k % cols)*T, (k//cols)*(T+pad)
    bg = Image.new('RGBA', im.size, (70, 86, 104, 255)) if 'Icons' in f else None
    if bg: im = Image.alpha_composite(bg, im)
    sheet.paste(im.convert('RGB'), (x+(T-im.width)//2, y+(T-im.height)//2))
    d.text((x+8, y+T+3), os.path.splitext(os.path.basename(f))[0], fill=(240, 230, 210), font=font)
sheet.save(out)
