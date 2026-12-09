import sys
from PIL import Image
D='/tmp/claude-tool-results/850e9093-9551-5678-89dc-3270bca7040f/'
# 使い方: stitch2.py out W H x1,x2,.. y1,y2,.. files...（行優先）
out=sys.argv[1];W,H=int(sys.argv[2]),int(sys.argv[3]);xs=[int(v) for v in sys.argv[4].split(',')];ys=[int(v) for v in sys.argv[5].split(',')]
fs=sys.argv[6:];im=Image.new('RGB',(W,H));k=0
for y in ys:
  for x in xs: im.paste(Image.open(D+fs[k]).convert('RGB'),(x,y));k+=1
im.save(out)
