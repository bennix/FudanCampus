import assert from 'node:assert/strict';
import fs from 'node:fs';
import {decode, derive, derivedUrl, detailsOf, hospitalSharedSource, idOf} from './lib/course-shared.mjs';

const publicDir = new URL('./public/', import.meta.url);
const read = url => fs.readFileSync(new URL(url, publicDir));
const manifest = JSON.parse(read('campus-manifest.json'));
const source = read(hospitalSharedSource.url);
assert.deepEqual(detailsOf(hospitalSharedSource.url, source), hospitalSharedSource);
const shared = manifest.shared.find(asset => asset.id === '01');
assert.equal(shared?.url, derivedUrl);
const updated = read(shared.url);
assert.deepEqual(detailsOf(shared.url, updated), {url: shared.url, bytes: shared.bytes, revision: shared.revision});
assert(updated.equals(derive(source).bytes), 'Shared district differs from the targeted hospital removal');

const map = JSON.parse(fs.readFileSync(new URL('../references/buildings.json', import.meta.url)));
for (const id of ['16', '38']) {
  const entries = manifest.buildings.filter(asset => asset.id === id);
  assert.equal(entries.length, 1, `Expected one building ${id}`);
  const [asset] = entries;
  const model = read(asset.url);
  assert.deepEqual(detailsOf(asset.url, model), {url: asset.url, bytes: asset.bytes, revision: asset.revision});
  const geometry = decode(model).json.nodes.filter(node => node.mesh != null);
  assert(geometry.length && geometry.every(node => idOf(node) === id), `Incorrect geometry tags for ${id}`);
  for (const evidence of ['OBSERVED', 'INFERRED']) {
    assert(geometry.some(node => node.extras?.evidence === evidence), `Missing ${evidence} geometry for ${id}`);
  }
  const record = map.find(building => building.id === id);
  assert.deepEqual(asset.position, [(record.x - 1200) * .8, 0, (record.y - 1000) * .8]);
}
console.log('PASS: buildings 16/38 match their map anchors and shared district replaces only the legacy hospital geometry');
