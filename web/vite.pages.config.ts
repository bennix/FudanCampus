import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import fs from 'node:fs';
import { gzipSync } from 'node:zlib';
import path from 'node:path';

const base = '/FudanCampus/';

export default defineConfig({
  base,
  publicDir: false,
  plugins: [
    {
      name: 'campus-delivery-assets',
      closeBundle() {
        const pub = path.resolve('public');
        const out = path.resolve('dist-pages');
        const manifest = JSON.parse(fs.readFileSync(path.join(pub, 'campus-manifest.json'), 'utf8'));
        const copy = (relative: string) => {
          const source = path.resolve(pub, relative);
          if (!source.startsWith(pub + path.sep)) throw Error('Asset outside public directory');
          const destination = path.join(out, relative);
          fs.mkdirSync(path.dirname(destination), { recursive: true });
          fs.copyFileSync(source, destination);
        };
        for (const entry of fs.readdirSync(pub, { withFileTypes: true })) {
          if (entry.isFile() && !entry.name.endsWith('.glb')) copy(entry.name);
        }
        const lod = JSON.parse(fs.readFileSync(path.join(pub, 'campus-lod.json'), 'utf8'));
        const assets = [...lod.assets.flatMap((asset: {tiers: {url:string}[]}) => asset.tiers), ...manifest.shared, ...manifest.buildings, ...manifest.buildings.map((asset: { overview: unknown }) => asset.overview)];
        for (const building of ['46','51']) {
          for (const file of fs.readdirSync(path.join(pub,'field-photos',building))) copy(path.join('field-photos',building,file));
        }
        copy('map-review/labels.json');
        for (const asset of assets) {
          copy(asset.url);
          if (asset.url.endsWith('.parts.json')) {
            const descriptor = JSON.parse(fs.readFileSync(path.join(pub, asset.url), 'utf8'));
            for (const part of descriptor.parts) copy(path.join(path.dirname(asset.url), part.url));
          }
        }
        // Pages does not reliably apply HTTP compression to binary GLBs.
        // Keep originals available for older browsers and for direct model links.
        const sizes = new Map<string, number>();
        for (const {tiers} of lod.assets) {
          for (const [tier, file] of tiers.slice(0, 2).entries()) {
            const target = path.join(out, file.url);
            // Reserve Pages storage for the original high-resolution models.
            const threshold = file.bytes * (tier === 0 ? .9 : .7);
            if (!sizes.has(target)) {
              const packed = gzipSync(fs.readFileSync(target));
              sizes.set(target, packed.length);
              if (packed.length < threshold) fs.writeFileSync(target + '.bin', packed);
            }
            if (sizes.get(target)! < threshold) file.packedBytes = sizes.get(target);
          }
        }
        fs.writeFileSync(path.join(out, 'campus-lod.json'), JSON.stringify(lod));
      },
    },
    {
      name: 'campus-pages-asset-paths',
      enforce: 'pre',
      transform(code, id) {
        if (!id.split('?')[0].endsWith('/app/campus-scene.tsx')) return;
        // Local vinext keeps root URLs; Pages serves the same app in a subdirectory.
        return { code: code.replace(/(['"])\/(?=[a-z][a-z0-9-]*\.(?:jpg|png|glb|json|bin))/g, `$1${base}`), map: null };
      },
    },
    react(),
  ],
  build: { outDir: 'dist-pages', rollupOptions: { input: { main: path.resolve('index.html'), cinematic: path.resolve('cinematic/index.html') } } },
});
