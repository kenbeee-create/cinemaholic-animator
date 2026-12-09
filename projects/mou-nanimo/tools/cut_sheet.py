"""マゼンタ背景のシートを切り出して透過PNGにする。
使い方: python3 cut_sheet.py sheet.png outdir name1,name2,...（行優先の順）"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd

src, out, names = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
os.makedirs(out, exist_ok=True)
im = Image.open(src).convert('RGB')
a = np.asarray(im).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
bg = (r > 150) & (b > 150) & (g < 120)
fg = nd.binary_opening(~bg, iterations=2)
lab, n = nd.label(nd.binary_dilation(fg, iterations=6))
boxes = [o for o in nd.find_objects(lab) if (o[0].stop - o[0].start) * (o[1].stop - o[1].start) > 20000]
assert len(boxes) == len(names), (len(boxes), len(names))
# 行ごとにまとめる
boxes.sort(key=lambda o: o[0].start)
rows, cur = [], [boxes[0]]
for o in boxes[1:]:
    if abs(o[0].start - cur[0][0].start) < 60:
        cur.append(o)
    else:
        rows.append(cur); cur = [o]
rows.append(cur)
ordered = [o for row in rows for o in sorted(row, key=lambda o: o[1].start)]
# 全コマ同じ大きさで切る（各コマの左上をそろえる）
W = max(o[1].stop - o[1].start for o in ordered) + 8
H = max(o[0].stop - o[0].start for o in ordered) + 8
# 半透明のふちを作る：マゼンタっぽさで不透明度を決める
mag = np.clip(((r + b) / 2 - g - 40) / 120, 0, 1)
edge = nd.binary_dilation(bg, iterations=3)
mag = np.where(edge, mag, 0)
alpha = (1 - mag) * 255
alpha[nd.binary_dilation(fg, iterations=1) == 0] = 0
rgba = np.dstack([a, alpha]).astype(np.uint8)
# ふちのマゼンタ色を消す
rgba[..., 0] = np.where(mag > 0.05, np.minimum(rgba[..., 0], rgba[..., 1] + 40), rgba[..., 0])
rgba[..., 2] = np.where(mag > 0.05, np.minimum(rgba[..., 2], rgba[..., 1] + 40), rgba[..., 2])
full = Image.fromarray(rgba, 'RGBA')
for name, o in zip(names, ordered):
    cx = (o[1].start + o[1].stop) // 2
    y0 = o[0].stop - H + 4  # 下端（肩）でそろえる
    x0 = cx - W // 2
    full.crop((x0, y0, x0 + W, y0 + H)).save(os.path.join(out, name + '.png'))
print('ok', len(ordered), W, H)
