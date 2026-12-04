"""3Dで撮った画像を、今のイラストと並べた比較画像にする。使い方：python3 tools/studio3d/compare.py 出力.jpg"""
import glob
import sys

from PIL import Image, ImageDraw, ImageFont

names = [('three_q', '斜め'), ('front', '正面'), ('side', '真横'), ('back', '後ろ姿'), ('high', '俯瞰'), ('face', '顔アップ')]
ims = [Image.open(f'output/3d/gonbe_{n}.png').convert('RGB').resize((300, 400)) for n, _ in names]
ref = Image.open('assets/characters/gonbe/sit_source.png').convert('RGBA')
bg = Image.new('RGB', ref.size, (42, 29, 20)); bg.paste(ref, (0, 0), ref); ref = bg.resize((260, 400))
sheet = Image.new('RGB', (260 + 300 * 3, 800), (20, 14, 10)); sheet.paste(ref, (0, 0))
f = glob.glob('/usr/share/fonts/**/*CJK*', recursive=True)
font = ImageFont.truetype(f[0], 22) if f else ImageFont.load_default()
d = ImageDraw.Draw(sheet)
for i, im in enumerate(ims):
    x, y = 260 + 300 * (i % 3), 400 * (i // 3)
    sheet.paste(im, (x, y)); d.text((x + 10, y + 8), '3D：' + names[i][1], fill=(240, 228, 204), font=font)
d.text((10, 8), '今のイラスト', fill=(240, 228, 204), font=font)
sheet.save(sys.argv[1], quality=90)
