/**
 * Integrate refined & merged 27 (v9), 43 (v17), and 29 (v31) into production without altering protected 42.
 *
 * Updates:
 *   - web/public/models/buildings/27-refined.glb
 *   - web/public/models/buildings/43.glb
 *   - web/public/models/buildings/29.glb
 *   - web/public/campus-manifest.json entries 27, 43, 29
 *   - field-review/building-refinement/integration/refined-v9-v17-v31.json
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { Vector3 } from 'three';

const sha = (p) => createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const readJson = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));

const root = fileURLToPath(new URL('../', import.meta.url));
const pub = path.join(root, 'web', 'public');
const outDir = path.join(root, 'field-review', 'building-refinement', 'integration');
const manifestPath = path.join(pub, 'campus-manifest.json');
const manifest = readJson(manifestPath);

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

const targets = [
  {
    id: '27',
    source: path.join(root, 'field-review/building-refinement/27-guanghua/refinement-v9/export/27-pbr-v9-merged.glb'),
    relative: 'models/buildings/27-refined.glb',
    editableSource: 'field-review/building-refinement/27-guanghua/refinement-v9/27-pbr-v9-merged.blend',
    expectedNodes: 6,
    labelY: 97.5,
    extra: {
      facadeCorrection: {
        version: 9,
        source: '光华楼_面向正立面_全景.jpg + 光华楼_面向正立面_左立面.jpg + 27_ROOF-PLAN_fig4-east_fig5-west.gif',
        outerShellOnly: true,
        mergedMeshObjects: 6,
        refinementV9: 'Widened outer 5F wings overlapping outermost column of 8F inner windows, inner 8F 1F dual pillar pairs + central passway + flanking solid walls + consolidated mesh buckets',
        userDirected: true,
      },
    },
  },
  {
    id: '43',
    source: path.join(root, 'field-review/building-refinement/43-zibin/refinement-v17/export/43-geometry-v17-merged.glb'),
    relative: 'models/buildings/43.glb',
    editableSource: 'field-review/building-refinement/43-zibin/refinement-v17/43-geometry-v17-merged.blend',
    expectedNodes: 1,
    labelY: 17.2,
    extra: {
      refinementV17: {
        version: 17,
        mergedMeshObjects: 1,
        geometryBase: 'Widened 2-set dual-window front End Pavilions aligned flush with 1F-2F Central Bay (Y=-11.00) + symmetric 44.9deg opening-side roofs + matching Recessed Wings + widened front backing trapezoid + unburied attics + projecting limestone North portico',
        pbrUpgrade: 'Alpha-cutout procedural creeping ivy (爬山虎) across North back facade & NE/NW return walls + single consolidated mesh',
      },
    },
  },
  {
    id: '29',
    source: path.join(root, 'field-review/building-refinement/29-xianghui/export/29-campus-fit-v31-merged.glb'),
    relative: 'models/buildings/29.glb',
    editableSource: 'field-review/building-refinement/29-xianghui/29-campus-fit-v31-merged.blend',
    expectedNodes: 1,
    labelY: 9.2,
    extra: {
      refinementV31: {
        version: 31,
        mergedMeshObjects: 1,
        geometryBase: 'South Hall symmetric roof (raised sunken Dutch-gablet on both West & East) + zigzag stairs + 2F balcony coping + flat-crested 相辉堂 spine + Stage Tower + NE wing',
        pbrUpgrade: 'Symmetric 9-slat West & East gablet crimson louvers + bargeboards + existing Art-Deco strips, East portal, West 5x1F+2x2F facade, Glass Link & Stage fins + single consolidated mesh',
      },
    },
  },
];

const summaries = [];

for (const t of targets) {
  const bytes = fs.readFileSync(t.source);
  const hash = sha(t.source);
  const revision = hash.slice(0, 12);
  const dest = path.join(pub, t.relative);
  fs.writeFileSync(dest, bytes);

  const doc = await io.read(dest);
  const min = new Vector3(Infinity, Infinity, Infinity);
  const max = new Vector3(-Infinity, -Infinity, -Infinity);
  let nodes = 0, primitives = 0, triangles = 0, tagged = 0;

  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    nodes++;
    if (String(node.getExtras().building_id ?? '') === t.id) tagged++;
    const matrix = node.getWorldMatrix();
    for (const primitive of mesh.listPrimitives()) {
      primitives++;
      const pos = primitive.getAttribute('POSITION');
      triangles += (primitive.getIndices()?.getCount() ?? pos.getCount()) / 3;
      for (let i = 0; i < pos.getCount(); i++) {
        const p = new Vector3().fromArray(pos.getElement(i, [])).applyMatrix4({ elements: matrix });
        min.min(p);
        max.max(p);
      }
    }
  }

  if (nodes !== t.expectedNodes) {
    throw new Error(`[${t.id}] Unexpected node count ${nodes} !== ${t.expectedNodes}`);
  }
  if (tagged !== nodes) {
    throw new Error(`[${t.id}] Missing building_id on ${nodes - tagged} nodes`);
  }

  const entry = manifest.buildings.find((b) => b.id === t.id);
  if (!entry) throw new Error(`Building ${t.id} missing from campus-manifest.json`);

  entry.url = t.relative;
  entry.revision = revision;
  entry.bytes = bytes.length;
  entry.overview = { url: t.relative, revision, bytes: bytes.length };
  entry.bounds = { min: min.toArray(), max: max.toArray() };
  entry.editableSource = t.editableSource;
  if (Array.isArray(entry.labelPosition)) entry.labelPosition[1] = t.labelY;
  Object.assign(entry, t.extra);

  summaries.push({
    id: t.id,
    name: entry.name,
    url: t.relative,
    revision,
    sha256: hash,
    bytes: bytes.length,
    nodes,
    primitives,
    triangles,
    bounds: entry.bounds,
    editableSource: t.editableSource,
  });
}

fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
fs.mkdirSync(outDir, { recursive: true });
const report = { status: 'PASS', timestamp: '2026-11-25', integrated: summaries };
fs.writeFileSync(path.join(outDir, 'refined-v9-v17-v31.json'), JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify(report, null, 2));
