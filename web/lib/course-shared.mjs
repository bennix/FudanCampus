
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';

export const derivedUrl = 'models/shared/01-course-38.glb';
export const hospitalSharedSource = {
  url: 'models/shared/01-hanbing-v14-refined.glb',
  bytes: 2438816,
  revision: '25bbd51f8d8e',
};
export const mask = {min: [-320.36, -.01, -65.16], max: [-302.04, 12.65, -45.43]};
const expected = {
  'Walkway stone details.004': 48,
  'Window frames and coping details.004': 756,
  'Dark blue grey glazing details.004': 732,
  'Weathered flat roof details.004': 12,
  'Pale limestone details.004': 48,
  'Warm ivory plaster details.004': 12,
};
export const idOf = node => String(node.extras?.building_id ?? '');
export const detailsOf = (url, bytes) => ({
  url, bytes: bytes.length, revision: createHash('sha256').update(bytes).digest('hex').slice(0,12),
});

export function decode(bytes) {
  assert.equal(bytes.readUInt32LE(0), 0x46546c67);
  assert.equal(bytes.readUInt32LE(4), 2);
  assert.equal(bytes.readUInt32LE(8), bytes.length);
  assert.equal(bytes.readUInt32LE(16), 0x4e4f534a);
  const end = 20 + bytes.readUInt32LE(12);
  assert.equal(bytes.readUInt32LE(end + 4), 0x004e4942);
  assert.equal(end + 8 + bytes.readUInt32LE(end), bytes.length);
  return {json: JSON.parse(bytes.subarray(20, end)), binary: bytes.subarray(end + 8)};
}

function encode(json, binary) {
  const content = Buffer.from(JSON.stringify(json));
  const pad = Buffer.alloc((4 - content.length % 4) % 4, 32);
  const header = Buffer.alloc(20);
  [0x46546c67, 2, 28 + content.length + pad.length + binary.length,
    content.length + pad.length, 0x4e4f534a].forEach((value, i) => header.writeUInt32LE(value, 4*i));
  const trailer = Buffer.alloc(8);
  trailer.writeUInt32LE(binary.length);
  trailer.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([header, content, pad, trailer, binary]);
}

function accessor(json, binary, index) {
  const a = json.accessors[index];
  const view = json.bufferViews[a.bufferView];
  const type = {5123: [2, 'readUInt16LE'], 5125: [4, 'readUInt32LE'], 5126: [4, 'readFloatLE']}[a.componentType];
  assert(type && !a.sparse && view.buffer === 0);
  const [size, read] = type;
  const components = {SCALAR: 1, VEC3: 3}[a.type];
  assert(components);
  const start = (view.byteOffset ?? 0) + (a.byteOffset ?? 0);
  const stride = view.byteStride ?? size * components;
  return Array.from({length: a.count}, (_, i) => Array.from({length: components},
    (_, j) => binary[read](start + i * stride + j * size)));
}

export function partition(json, binary, primitive) {
  assert.equal(primitive.mode ?? 4, 4);
  const positions = accessor(json, binary, primitive.attributes.POSITION);
  const indices = accessor(json, binary, primitive.indices).flat();
  assert.equal(indices.length % 3, 0);
  const inside = point => point.every((v, i) => v >= mask.min[i] && v <= mask.max[i]);
  const kept = [], removed = [];
  for (let i = 0; i < indices.length; i += 3) {
    const tri = indices.slice(i,i+3);
    const vertices = tri.map(j => positions[j]);
    const centroid = vertices[0].map((_, axis) => vertices.reduce((s,p) => s + p[axis],0)/3);
    const cut = vertices.every(inside);
    assert.equal(cut, inside(centroid), 'Mask bisects a centroid-selected triangle');
    (cut ? removed : kept).push(...tri);
  }
  return {kept, removed};
}

export function derive(bytes) {
  const {json, binary} = decode(bytes);
  assert.equal(json.scenes.length, 1);
  assert(!json.skins && !json.animations && !json.extensionsUsed);
  assert.equal(json.scenes[0].nodes.length, json.nodes.length);
  assert(json.nodes.every(node => !node.children?.length));
  const old = json.nodes.filter(node => idOf(node) === '38');
  assert.equal(old.length, 1, 'Expected one old hospital mesh');
  const buffers = [binary];
  let offset = binary.length;
  const counts = {};
  const nodes = [];
  for (const node of json.nodes) {
    if (idOf(node) === '38') continue;
    if (idOf(node) || !/details/i.test(node.name ?? '')) {
      nodes.push(node);
      continue;
    }
    assert(!node.matrix && !node.translation && !node.rotation && !node.scale);
    const mesh = json.meshes[node.mesh];
    assert.equal(json.nodes.filter(other => other.mesh === node.mesh).length, 1);
    let count = 0;
    const primitives = [];
    for (const primitive of mesh.primitives) {
      const {kept, removed} = partition(json, binary, primitive);
      count += removed.length / 3;
      if (!removed.length) {
        primitives.push(primitive);
        continue;
      }
      const indices = kept;
      assert(indices.length);
      const data = Buffer.alloc(indices.length * 4);
      indices.forEach((value, i) => data.writeUInt32LE(value, i * 4));
      const index = json.accessors.length;
      const bufferView = json.bufferViews.length;
      json.bufferViews.push({buffer: 0, byteOffset: offset, byteLength: data.length, target: 34963});
      json.accessors.push({bufferView, componentType: 5125, count: indices.length, type: 'SCALAR'});
      primitives.push({...primitive, indices: index});
      buffers.push(data);
      offset += data.length;
    }
    assert.equal(count, expected[node.name] ?? 0, node.name);
    if (count) counts[node.name] = count;
    if (primitives.length) {
      mesh.primitives = primitives;
      nodes.push(node);
    }
  }
  assert.deepEqual(counts, expected);
  const selected = new Set(nodes.map(node => node.mesh));
  const meshIds = new Map();
  json.meshes = json.meshes.filter((_, index) => {
    if (!selected.has(index)) return false;
    meshIds.set(index, meshIds.size);
    return true;
  });
  json.nodes = nodes.map(node => ({...node, mesh: meshIds.get(node.mesh)}));
  json.scenes[0].nodes = nodes.map((_, i) => i);
  json.buffers[0].byteLength = offset;
  return {bytes: encode(json, Buffer.concat(buffers)), counts};
}
