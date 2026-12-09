"""Make a transparent, tightly cropped PNG of a food photo.
Usage: python3 cutout.py in_image out.png [tolerance]
Keeps existing transparency; otherwise removes a flat background by flood fill from the corners."""
import sys, cv2, numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
tol = int(sys.argv[3]) if len(sys.argv) > 3 else 8
im = Image.open(src).convert('RGBA'); a = np.asarray(im).copy()
al = a[..., 3]
if (al < 10).mean() < 0.05:  # no real transparency -> flood fill background
    rgb = np.ascontiguousarray(a[..., :3]); H, W = al.shape
    mask = np.zeros((H + 2, W + 2), np.uint8)
    img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    for p in [(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)]:
        cv2.floodFill(img.copy(), mask, p, 0, (tol,) * 3, (tol,) * 3, cv2.FLOODFILL_MASK_ONLY | (255 << 8) | 8)
    fg = (mask[1:-1, 1:-1] == 0).astype(np.uint8)
else:
    fg = (al > 128).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
keep = [k for k in range(1, n) if st[k, 4] > 0.02 * st[1:, 4].max()]
fg = np.isin(lab, keep).astype(np.uint8)
fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
soft = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 1.0)
a[..., 3] = (np.minimum(al / 255.0, soft) * 255).astype(np.uint8)
ys, xs = np.where(a[..., 3] > 128)
a = a[max(0, ys.min() - 3):ys.max() + 4, max(0, xs.min() - 3):xs.max() + 4]
Image.fromarray(a).save(dst)
p = Image.new('RGBA', (a.shape[1], a.shape[0]), (30, 90, 40, 255)); p.alpha_composite(Image.fromarray(a))
p.convert('RGB').save(dst.rsplit('.', 1)[0] + '_check.png')
print(dst, a.shape)
