import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import fs from 'node:fs';
import { createHash } from 'node:crypto';
import { gzipSync, gunzipSync } from 'node:zlib';
import path from 'node:path';
import sharp from 'sharp';

const base = '/FudanCampus/';

export default defineConfig({
  base,
  publicDir: false,
  plugins: [
    {
      name: 'campus-delivery-assets',
      async closeBundle() {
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
        // The full-size photos stay linked from the lightweight in-view comparison.
        for (const name of ['library-entry','library-street','library-side']) {
          await sharp(path.join(pub, name+'.jpg')).rotate().resize({width:1400,withoutEnlargement:true})
            .webp({quality:82}).toFile(path.join(out, name+'.webp'));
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
        // Nearby vegetation tiles are often only a few KB. Keep individual GLBs
        // for fallback, but pay the round-trip cost once per far-view cluster.
        type Tile = {id:string;bounds:{min:number[]};tiers:{url:string;bytes:number;bundle?:unknown}[]};
        const tiles:Tile[] = lod.assets.filter((a:Tile)=>/^(campus-tree|landscape-tree|landscape-shrub)-/.test(a.id));
        const row = (a:Tile)=>Math.floor(a.bounds.min[2]/100);
        tiles.sort((a,b)=>row(a)-row(b)||a.bounds.min[0]-b.bounds.min[0]);
        while (tiles.length) {
          const group = [];
          let length = 0;
          do {
            const file = tiles.shift()!.tiers[0];
            group.push({file, offset:length, data:fs.readFileSync(path.join(out,file.url))});
            length += file.bytes;
          } while (tiles.length && length + tiles[0].tiers[0].bytes <= 1200000);
          const packed = gzipSync(Buffer.concat(group.map(part=>part.data)));
          const hash = createHash('sha256').update(packed).digest('hex').slice(0,12);
          const url = 'models/foliage-' + hash + '.bin';
          fs.writeFileSync(path.join(out,url),packed);
          const decoded = gunzipSync(packed);
          for (const {file,offset,data} of group) {
            if (!decoded.subarray(offset,offset+file.bytes).equals(data)) throw Error('Incorrect vegetation offset: '+file.url);
            file.bundle = {url,offset,length};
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
  build: { outDir: 'dist-pages', rollupOptions: { input: { main: path.resolve('index.html'), cinematic: path.resolve('cinematic/index.html'), makingOf: path.resolve('making-of/index.html') } } },
});
