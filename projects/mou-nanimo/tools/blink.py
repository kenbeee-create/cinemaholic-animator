"""黒目を見つけて、まぶたを閉じた絵を作る。
使い方: blink.py in.png out.png x0 y0 x1 y1（目のあたりの範囲）"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

im = Image.open(sys.argv[1]).convert('RGB')
x0, y0, x1, y1 = [int(v) for v in sys.argv[3:7]]
A = np.asarray(im).astype(int)
a = A[y0:y1, x0:x1]
dark = a.max(axis=2) < 70
lab, n = nd.label(dark)
sizes = nd.sum(dark, lab, range(1, n + 1))
out = im.copy()
d = ImageDraw.Draw(out)
for k in np.argsort(sizes)[::-1][:2]:
    sl = nd.find_objects((lab == k + 1).astype(int))[0]
    ty, by, lx, rx = sl[0].start + y0, sl[0].stop + y0, sl[1].start + x0, sl[1].stop + x0
    cx, cy = (lx + rx) // 2, (ty + by) // 2
    w, h = int((rx - lx) * 0.62 + 3), int((by - ty) * 0.55 + 3)
    # まぶたの色：目の横の毛の色
    side = np.concatenate([A[cy - 6:cy + 6, cx + w + 3:cx + w + 12].reshape(-1, 3),
                           A[cy - 6:cy + 6, cx - w - 12:cx - w - 3].reshape(-1, 3)])
    fur = tuple(int(v) for v in np.median(side, axis=0))
    d.ellipse((cx - w, cy - h, cx + w, cy + h), fill=fur)
    d.arc((cx - w, cy - h // 2, cx + w, cy + h // 2), start=15, end=165, fill=(45, 30, 25), width=4)
    print('eye', cx, cy, w, h, fur)
out.save(sys.argv[2])
