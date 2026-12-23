// 動き入りGLBを、1/12秒ごとに止めて撮る（コマ撮り）。透明背景のPNGを連番で保存
const { chromium } = require('playwright');
(async () => {
  const [model, outdir, shotName, w, h] = process.argv.slice(2);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: +w, height: +h } });
  p.on('pageerror', e => console.log('error:', e.message));
  await p.goto(`http://localhost:8765/tools/studio3d/index.html?headless=1&alpha=1&tex=1&w=${w}&h=${h}&model=${encodeURIComponent(model)}`);
  await p.waitForFunction(() => window.ready, null, { timeout: 120000 });
  await p.evaluate(n => window.shot(n), shotName);
  const dur = await p.evaluate(() => window.clipDur);
  const n = Math.round(dur * 12);
  for (let i = 0; i <= n; i++) {
    await p.evaluate(t => window.setTime(t), i / 12);
    const d = await p.evaluate(() => document.querySelector('canvas').toDataURL('image/png'));
    require('fs').writeFileSync(`${outdir}/f${String(i).padStart(3, '0')}.png`, Buffer.from(d.split(',')[1], 'base64'));
  }
  console.log('frames', n + 1, 'dur', dur);
  await b.close();
})();
