// usage: node render.js outdir fps nframes [t0 list...]
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const root = __dirname;
const types = { '.html': 'text/html', '.js': 'text/javascript' };
const server = http.createServer((req, res) => {
  const f = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});
(async () => {
  await new Promise(r => server.listen(0, r));
  const port = server.address().port;
  const [outdir, fpsS, nS, ...times] = process.argv.slice(2);
  fs.mkdirSync(outdir, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const L = process.env.LAYOUT || 'v';
  const page = await browser.newPage({ viewport: L === 'h' ? { width: 1920, height: 1080 } : { width: 1080, height: 1920 } });
  page.on('console', m => console.log('page:', m.text()));
  page.on('pageerror', e => console.log('pageerror:', e.message));
  await page.goto(`http://localhost:${port}/index.html?layout=${L}`);
  await page.waitForFunction(() => window.sceneReady === true, null, { timeout: 60000 });
  const fps = +fpsS;
  const list = times.length ? times.map(Number) : [...Array(+nS).keys()].map(i => i / fps);
  const t0 = Date.now();
  for (let i = 0; i < list.length; i++) {
    const url = await page.evaluate(t => { window.renderAt(t); return document.querySelector('canvas').toDataURL('image/png'); }, list[i]);
    fs.writeFileSync(path.join(outdir, `f${String(i).padStart(4, '0')}.png`), Buffer.from(url.split(',')[1], 'base64'));
    if (i % 50 === 0) console.log(`frame ${i}/${list.length} ${((Date.now() - t0) / (i + 1)).toFixed(0)} ms/frame`);
  }
  await browser.close(); server.close();
})();
