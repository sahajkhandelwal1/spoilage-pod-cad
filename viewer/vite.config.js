import { defineConfig } from 'vite';
import fs from 'node:fs';
import path from 'node:path';

// Serves ../out (pod.glb, parts.json) as static files and accepts rendered stills from the page.
const out = path.resolve(__dirname, '../out');

function saveStills() {
  return {
    name: 'save-stills',
    configureServer(server) {
      server.middlewares.use('/__save', (req, res) => {
        if (req.method !== 'POST') { res.statusCode = 405; return res.end(); }
        const name = new URL(req.url, 'http://x').searchParams.get('name') || 'still.png';
        if (!/^[a-z0-9_-]+\.png$/i.test(name)) { res.statusCode = 400; return res.end('bad name'); }
        const chunks = [];
        req.on('data', (c) => chunks.push(c));
        req.on('end', () => {
          const dir = path.join(out, 'renders');
          fs.mkdirSync(dir, { recursive: true });
          fs.writeFileSync(path.join(dir, name), Buffer.concat(chunks));
          res.end('ok');
        });
      });
    },
  };
}

// The built site needs only the model and its part data, not the stills or STEP files in ../out.
function copyModel() {
  return {
    name: 'copy-model',
    apply: 'build',
    closeBundle() {
      for (const f of ['pod.glb', 'parts.json']) {
        const src = path.join(out, f);
        if (!fs.existsSync(src)) throw new Error(`${f} is missing from out/. Run: uv run python -m pod.export`);
        fs.copyFileSync(src, path.resolve(__dirname, 'dist', f));
      }
    },
  };
}

export default defineConfig({
  publicDir: out,
  plugins: [saveStills(), copyModel()],
  build: { outDir: 'dist', chunkSizeWarningLimit: 2000, copyPublicDir: false },
});
