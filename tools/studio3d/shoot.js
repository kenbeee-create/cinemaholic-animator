// 3Dスタジオで決まったカメラの型を撮って、PNGに保存する。使い方：node tools/studio3d/shoot.js [出力フォルダ] [型...]
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2] || 'output/3d';
  const names = process.argv.slice(3);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 600, height: 800 } });
  p.on('console', m => { if (m.type() === 'error') console.log('console:', m.text()); });
  p.on('pageerror', e => console.log('error:', e.message));
  await p.goto('http://localhost:8765/tools/studio3d/index.html?headless=1&w=600&h=800');
  await p.waitForFunction(() => window.ready, null, { timeout: 60000 });
  const list = names.length ? names : await p.evaluate(() => Object.keys(window.SHOTS));
  for (const n of list) {
    await p.evaluate(n => window.shot(n), n);
    await p.locator('canvas').screenshot({ path: `${out}/gonbe_${n}.png` });
    console.log('撮影:', n);
  }
  await b.close();
})();
