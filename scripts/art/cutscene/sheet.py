# 把幾張算好的圖排成一張對照表：py -3 scripts/art/cutscene/sheet.py <out.jpg> <每列幾張> <每張多寬> <圖...>
import sys

from PIL import Image

out, cols, width = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = sys.argv[4:]
ims = []
for f in files:
    im = Image.open(f).convert('RGB')
    ims.append(im.resize((width, round(im.height * width / im.width)), Image.LANCZOS))
h = max(im.height for im in ims)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * width, rows * h), (16, 18, 24))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * width, (i // cols) * h))
sheet.save(out, quality=88)
print('sheet', len(ims), sheet.size)
