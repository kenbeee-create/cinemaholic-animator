"""同じコマの別フレームから、口や目の部分だけを基準フレームに貼る。
使い方: patch.py base.png src.png out.png cx cy rx ry"""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np
base=Image.open(sys.argv[1]).convert('RGB');src=Image.open(sys.argv[2]).convert('RGB')
cx,cy,rx,ry=[int(v) for v in sys.argv[4:8]]
A=np.asarray(base.convert('L')).astype(int);B=np.asarray(src.convert('L')).astype(int)
# 顔まわり（大きめの枠）で位置合わせ
x0,x1,y0,y1=max(cx-int(rx*1.6),0),min(cx+int(rx*1.6),A.shape[1]),max(cy-ry*3,0),min(cy+ry*3,A.shape[0])
best=None
for dx in range(-30,31,2):
  for dy in range(-30,31,2):
    Bs=np.roll(np.roll(B,dy,0),dx,1)
    # 貼る部分そのものは変わるので、その外側のリングで合わせる
    m=np.ones_like(A[y0:y1,x0:x1],bool)
    yy,xx=np.mgrid[y0:y1,x0:x1];m&=((xx-cx)/rx)**2+((yy-cy)/ry)**2>1.3
    d=np.abs(A[y0:y1,x0:x1]-Bs[y0:y1,x0:x1])[m].mean()
    if best is None or d<best[0]: best=(d,dx,dy)
d,dx,dy=best
src=ImageChops.offset(src,dx,dy)
mask=Image.new('L',base.size,0);ImageDraw.Draw(mask).ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(max(rx,ry)//5))
Image.composite(src,base,mask).save(sys.argv[3]);print('shift',dx,dy,'diff',round(d,1))
