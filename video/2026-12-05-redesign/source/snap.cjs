// usage: node snap.cjs out.png t1 t2 ...   -> contact sheet (3 cols, 640px wide each)
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
(async () => {
  const [out, ...ts] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + __dirname + '/' + (process.env.PAGE || 'index.html') + '?render');
  await p.evaluate(() => window.ready);
  const files = []; require("fs").mkdirSync(__dirname + "/snaps", { recursive: true });
  for (const t of ts) {
    await p.evaluate(t => window.render(t), +t);
    const f = `${__dirname}/snaps/t${(+t).toFixed(2)}.jpg`;
    await p.screenshot({ path: f, type: 'jpeg', quality: 85 }); files.push(f);
  }
  await b.close();
  if (errs.length) console.log('ERR', errs);
  const cols = Math.min(3, files.length), rows = Math.ceil(files.length / cols);
  const args = ['-loglevel', 'error', '-y'];
  files.forEach(f => args.push('-i', f));
  const parts = files.map((_, i) => `[${i}]scale=640:-1,drawtext=text='${ts[i]}':x=10:y=10:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.6[v${i}]`);
  const layout = files.map((_, i) => `${(i % cols) * 640}_${Math.floor(i / cols) * 360}`).join('|');
  const fc = parts.join(';') + ';' + files.map((_, i) => `[v${i}]`).join('') + (files.length > 1 ? `xstack=inputs=${files.length}:layout=${layout}:fill=black` : 'null');
  execFileSync('ffmpeg', [...args, '-filter_complex', fc, '-frames:v', '1', out]);
  console.log('ok', out);
})();
