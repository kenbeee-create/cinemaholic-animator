"""1コマを縦動画（1080x1920）にする試作。
口パク：セリフの間、口とじ／口開きを約0.12秒ごとに切り替え
まばたき：数秒に1回、0.12秒だけ目とじ
背景：ゆっくり寄る（ズーム）＋ほんの少し揺れる
吹き出し：セリフが1文字ずつ出る
使い方: render_panel.py out.mp4 秒数 base talk blink "セリフ" 話し始め 話し終わり"""
import sys, subprocess, math, os
from PIL import Image, ImageDraw, ImageFont

out, dur = sys.argv[1], float(sys.argv[2])
base, talk, blink = [Image.open(p).convert('RGB') for p in sys.argv[3:6]]
line, t0, t1 = sys.argv[6], float(sys.argv[7]), float(sys.argv[8])
W, H, FPS = 1080, 1920, 30
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
if not os.path.exists(FONT):
    FONT = subprocess.run(['fc-match', '-f', '%{file}', 'Noto Sans CJK JP:bold'], capture_output=True, text=True).stdout
font = ImageFont.truetype(FONT, 58)

pw = 860
ph = int(base.height * pw / base.width)
frames_dir = '/tmp/frames'
os.makedirs(frames_dir, exist_ok=True)
for f in os.listdir(frames_dir):
    os.remove(os.path.join(frames_dir, f))

n = int(dur * FPS)
for i in range(n):
    t = i / FPS
    src = base
    if t0 <= t <= t1 and int(t / 0.12) % 2 == 1:
        src = talk
    if (t % 3.2) > 3.05 and not (t0 <= t <= t1):
        src = blink
    z = 1 + 0.04 * t / dur
    bob = math.sin(t * 2.2) * 3
    pz = src.resize((int(pw * z), int(ph * z)), Image.LANCZOS)
    cw, chh = pw, ph
    left = (pz.width - cw) // 2
    top = (pz.height - chh) // 2 + int(bob)
    top = max(0, min(top, pz.height - chh))
    panel = pz.crop((left, top, left + cw, top + chh))
    frame = Image.new('RGB', (W, H), (246, 241, 232))
    py = H - ph - 110
    frame.paste(panel, ((W - pw) // 2, py))
    d = ImageDraw.Draw(frame)
    d.rectangle(((W - pw) // 2 - 4, py - 4, (W + pw) // 2 + 4, py + ph + 4), outline=(20, 20, 20), width=8)
    # 吹き出し
    if t >= t0 - 0.2:
        k = max(0, min(len(line), int((t - t0) / 0.07) + 1))
        txt = line[:k]
        bx, by, bw, bh = 90, py - 270, 900, 190
        d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=60, fill=(255, 255, 255), outline=(20, 20, 20), width=6)
        d.polygon([(bx + 380, by + bh - 4), (bx + 470, by + bh - 4), (bx + 440, by + bh + 60)], fill=(255, 255, 255), outline=(20, 20, 20))
        d.line([(bx + 382, by + bh - 3), (bx + 468, by + bh - 3)], fill=(255, 255, 255), width=8)
        d.text((bx + bw // 2, by + bh // 2), txt, font=font, fill=(20, 20, 20), anchor='mm')
    frame.save(f'{frames_dir}/{i:04d}.png')

subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{frames_dir}/%04d.png',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], check=True)
print('ok', out)
