import assert from 'node:assert/strict';
import fs from 'node:fs';
import {derive, derivedUrl, detailsOf, hospitalSharedSource} from './lib/course-shared.mjs';

const publicDir = new URL('./public/', import.meta.url);
const manifestFile = new URL('campus-manifest.json', publicDir);
const manifest = JSON.parse(fs.readFileSync(manifestFile));
assert(manifest.buildings.some(asset => asset.id === '38'), 'Export building 38 first');
const shared = manifest.shared.find(asset => asset.id === '01');
assert(shared, 'Shared district 01 is missing');
assert([hospitalSharedSource.url, derivedUrl].includes(shared.url), 'Review the new district source before replacing the hospital');

const input = fs.readFileSync(new URL(hospitalSharedSource.url, publicDir));
assert.deepEqual(detailsOf(hospitalSharedSource.url, input), hospitalSharedSource);
const {bytes, counts} = derive(input);
Object.assign(shared, detailsOf(derivedUrl, bytes));
fs.writeFileSync(new URL(derivedUrl, publicDir), bytes);
fs.writeFileSync(manifestFile, JSON.stringify(manifest, null, 2) + '\n');
console.log('Removed one legacy hospital mesh and', Object.values(counts).reduce((sum, count) => sum + count, 0), 'detail triangles');
