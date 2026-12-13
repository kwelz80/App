"""Draw the 'What's on the school lunch menu on <Day>?' card: white text on a black box, 720x1280 transparent PNG.
Usage: python3 intro_card.py <Day> out.png  -> prints the y where the emoji should go"""
import sys
from PIL import Image, ImageDraw, ImageFont
day, out = sys.argv[1], sys.argv[2]
W, H = 720, 1280
font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 52)
lines = ["What's on the", "school lunch menu", f"on {day}?"]
d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
boxes = [d.textbbox((0, 0), l, font=font) for l in lines]
lw = [b[2] - b[0] for b in boxes]; lh = 52; gap = 12
pad_x, pad_y = 30, 24
bw = max(lw) + 2 * pad_x; bh = len(lines) * lh + (len(lines) - 1) * gap + 2 * pad_y
x0 = (W - bw) // 2; y0 = 350
im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
dr.rectangle([x0, y0, x0 + bw, y0 + bh], fill=(0, 0, 0, 255))
y = y0 + pad_y
for l, b, w in zip(lines, boxes, lw):
    dr.text(((W - w) // 2 - b[0], y - b[1] + (lh - (b[3] - b[1])) // 2), l, font=font, fill='white')
    y += lh + gap
im.save(out)
print(y0 + bh + 40)
