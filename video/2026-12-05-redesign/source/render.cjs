// node render.cjs <fps> <dur> <workers> [from] [to]
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [fps, dur, W, from = 0, to] = process.argv.slice(2).map(Number);
  const N = Math.round(dur * fps), end = to ? Math.round(to * fps) : N, start = Math.round(from * fps);
  fs.mkdirSync(__dirname + '/frames', { recursive: true });
  const b = await chromium.launch();
  const t0 = Date.now(); let done = 0;
  await Promise.all([...Array(W).keys()].map(async k => {
    const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
    await p.goto('file://' + __dirname + '/' + (process.env.PAGE || 'index.html') + '?render');
    await p.evaluate(() => window.ready);
    for (let i = start + k; i < end; i += W) {
      await p.evaluate(t => window.render(t), i / fps);
      await p.screenshot({ path: `${__dirname}/frames/${String(i).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 93 });
      if (++done % 300 === 0) console.log(done, '/', end - start, ((Date.now() - t0) / 1000).toFixed(0) + 's');
    }
  }));
  await b.close();
  console.log('DONE', ((Date.now() - t0) / 1000).toFixed(0) + 's');
})();
