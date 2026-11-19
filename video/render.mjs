// render.mjs: turn a seek(t) page into an MP4 with motion blur (and its own audio, if the page has any).
// From the explainer-default skill, with three changes for this project:
//   - the page is served over a tiny local HTTP server (the 3D model cannot be fetched from file://)
//   - Chromium is launched with the GPU enabled, since every frame is a real WebGL render
//   - ffmpeg comes from the project-local ffmpeg-static package, so nothing is installed system-wide
//
//   node render.mjs demo.html out.mp4 [fps=60] [subframes=4] [workers=4]
//   node render.mjs demo.html sheet.png --stills 0.5,1.2,3   (contact sheet for checking)
//   node render.mjs --serve                                   (preview at http://127.0.0.1:4173/video/demo.html)
import { chromium } from 'playwright';
import ffmpegPath from 'ffmpeg-static';
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync, rmSync, copyFileSync, createReadStream, statSync, existsSync } from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..');                       // project root: serves /video and /out
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.css': 'text/css', '.png': 'image/png', '.woff2': 'font/woff2' };
function serve(port = 0) {
  const server = http.createServer((req, res) => {
    const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    const file = path.join(root, rel);
    if (!file.startsWith(root) || !existsSync(file) || statSync(file).isDirectory()) { res.statusCode = 404; return res.end('not found'); }
    res.setHeader('Content-Type', TYPES[path.extname(file)] || 'application/octet-stream');
    res.setHeader('Content-Length', statSync(file).size);
    createReadStream(file).pipe(res);
  });
  return new Promise((r) => server.listen(port, '127.0.0.1', () => r(server)));
}

const [, , html, out, a3 = '60', a4 = '4', a5 = '4'] = process.argv;
if (html === '--serve') {
  await serve(4173);
  console.log('preview: http://127.0.0.1:4173/video/demo.html   (Ctrl+C to stop)');
} else {
  if (!html || !out) { console.log('usage: node render.mjs page.html out.mp4 [fps] [subframes] [workers]'); process.exit(1); }
  const run = (args) => new Promise((res, rej) => { const p = spawn(ffmpegPath, args, { stdio: 'inherit' }); p.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()); });
  const server = await serve();
  const url = `http://127.0.0.1:${server.address().port}/${path.relative(root, path.resolve(html)).split(path.sep).join('/')}?render`;
  const browser = await chromium.launch({ args: ['--headless=new', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-webgl'] });

  // Read the size first, then open every page at exactly that size.
  const ready = () => window.VIDEO && typeof window.seek === 'function';
  const probe = await browser.newPage();
  probe.on('console', (m) => { if (m.type() === 'error') console.warn('page error:', m.text()); });
  await probe.goto(url);
  await probe.waitForFunction(ready, null, { timeout: 120000 });
  const V = await probe.evaluate(() => window.VIDEO);
  const gpu = await probe.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown'; });
  console.log('renderer:', gpu);
  await probe.close();

  async function openPage() {
    const page = await browser.newPage({ viewport: { width: V.w, height: V.h }, deviceScaleFactor: 1 });
    await page.goto(url);
    await page.waitForFunction(ready, null, { timeout: 120000 });
    await page.evaluate(async () => { await Promise.all([...document.fonts].map(f => f.load().catch(() => {}))); await document.fonts.ready; });
    return page;
  }
  const shot = async (page, t) => { await page.evaluate(t => window.seek(t), t); return page.screenshot({ type: 'jpeg', quality: 95 }); };

  if (a3 === '--stills') {
    const page = await openPage();
    const times = a4.split(',').map(Number), dir = out + '.frames';
    mkdirSync(dir, { recursive: true });
    for (let i = 0; i < times.length; i++) writeFileSync(`${dir}/${String(i).padStart(3, '0')}.jpg`, await shot(page, times[i]));
    await browser.close();
    const cols = Math.min(3, times.length), rows = Math.ceil(times.length / cols);
    await run(['-v', 'error', '-y', '-framerate', '1', '-i', `${dir}/%03d.jpg`, '-vf', `scale=${Math.min(960, V.w)}:-1,tile=${cols}x${rows}:padding=6:color=gray`, '-frames:v', '1', out]);
    rmSync(dir, { recursive: true });
    console.log('stills ->', out); process.exit(0);
  }

  const fps = +a3, sub = Math.max(1, +a4), workers = Math.max(1, +a5), N = Math.round(V.duration * fps);
  const base = out.replace(/\.mp4$/, ''), silent = base + '_silent.mp4';
  const vf = sub > 1 ? ['-vf', `tmix=frames=${sub},select='eq(mod(n\\,${sub})\\,${sub - 1})',setpts=N/(${fps}*TB)`] : [];
  const t0 = Date.now(); let doneFrames = 0;
  const per = Math.ceil(N / workers), segs = [];
  await Promise.all(Array.from({ length: workers }, async (_, w) => {
    const a = w * per, b = Math.min(N, a + per); if (a >= b) return;
    const seg = `${base}_seg${w}.mp4`; segs[w] = seg;
    const page = await openPage();
    const ff = spawn(ffmpegPath, ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps * sub), '-i', '-', ...vf,
      '-r', String(fps), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'medium', seg], { stdio: ['pipe', 'inherit', 'inherit'] });
    const closed = new Promise(r => ff.on('close', r));
    for (let f = a; f < b; f++) {
      for (let s = 0; s < sub; s++) {             // 180-degree shutter: sub-frames spread over half a frame
        const buf = await shot(page, (f + (sub > 1 ? (s / sub) * 0.5 : 0)) / fps);
        if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      }
      if (++doneFrames % 30 === 0) process.stdout.write(`\r${doneFrames}/${N} frames  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
    }
    ff.stdin.end(); await closed; await page.close();
  }));
  const list = base + '_segs.txt';
  writeFileSync(list, segs.filter(Boolean).map(s => `file '${path.resolve(s)}'`).join('\n'));
  await run(['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', silent]);
  segs.filter(Boolean).forEach(s => rmSync(s)); rmSync(list);
  console.log(`\nvideo -> ${silent}  (${((Date.now() - t0) / 1000).toFixed(0)}s)`);

  const page = await openPage();
  const hasAudio = await page.evaluate(() => typeof window.buildAudio === 'function');
  if (hasAudio) {
    const b64 = await page.evaluate(async (dur) => {
      const sr = 48000, ctx = new OfflineAudioContext(2, Math.ceil(sr * dur), sr);
      await window.buildAudio(ctx);
      const b = await ctx.startRendering(), L = b.getChannelData(0), R = b.getChannelData(b.numberOfChannels > 1 ? 1 : 0);
      const i16 = new Int16Array(L.length * 2);
      for (let i = 0; i < L.length; i++) { i16[2 * i] = Math.max(-1, Math.min(1, L[i])) * 32767; i16[2 * i + 1] = Math.max(-1, Math.min(1, R[i])) * 32767; }
      const u8 = new Uint8Array(i16.buffer); let s = '';
      for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
      return btoa(s);
    }, V.duration);
    const pcm = base + '.pcm'; writeFileSync(pcm, Buffer.from(b64, 'base64'));
    await run(['-v', 'error', '-y', '-i', silent, '-f', 's16le', '-ar', '48000', '-ac', '2', '-i', pcm,
      '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', out]);
    rmSync(pcm); console.log('with audio ->', out);
  } else {
    copyFileSync(silent, out); rmSync(silent);             // silent brief: one file, no soundtrack
    console.log('silent video ->', out);
  }
  await browser.close();
  server.close();
}
