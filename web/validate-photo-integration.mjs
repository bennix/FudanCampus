import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {NodeIO} from '@gltf-transform/core';
import {fileURLToPath} from 'node:url';
const pub=new URL('./public/',import.meta.url),out=new URL('../field-review/campus-photo-integration/',import.meta.url);
const read=p=>JSON.parse(fs.readFileSync(p)),before=read(new URL('manifest-before.json',out)),current=read(new URL('campus-manifest.json',pub)),cleanup=read(new URL('cleanup.json',out)),placements=read(new URL('placement.json',out));
const hash=b=>createHash('sha256').update(b).digest('hex').slice(0,12);
// 46/51 (PR #2), 27/29/43 (PR #3) and 56/61 (Handan photo study) are separately validated photo contributions.
const claimed=new Set(['46','51']);
const refined=new Set(['27','29','43']);
const handan=new Set(['56','61']);
const allowedBuildings=new Set([...claimed,...refined,...handan]);
assert.deepEqual(current.buildings.filter(a=>!allowedBuildings.has(a.id)),before.buildings.filter(a=>!allowedBuildings.has(a.id)),'Unrelated building modules changed');
for(const a of before.buildings.filter(a=>claimed.has(a.id)))assert.equal(hash(fs.readFileSync(new URL(a.url,pub))),a.revision,'Previous claimed source was overwritten');
for(const id of claimed){const a=current.buildings.find(a=>a.id===id);assert.equal(a?.url,`map-review/components/${id}.glb`);assert.deepEqual(a.position,[-167.2,.5,-116]);}
for(const a of before.shared){
 if(a.id==='01'){
  const derived=current.shared.find(b=>b.id==='01');
  assert.equal(derived?.url,'models/shared/01-hanbing-v14-refined.glb','Refined historic district derivative missing');
  const originalBytes=fs.readFileSync(new URL(a.url,pub));
  assert.equal(hash(originalBytes),a.revision,'Original historic district was overwritten');
  continue;
 }
 if(['00','05'].includes(a.id)){
  const derived=current.shared.find(b=>b.id===a.id);
  const expectedUrl=a.id==='00'?'models/shared/00-surroundings-refined.glb':'models/shared/05-surroundings-refined.glb';
  assert.equal(derived?.url,expectedUrl,`Surroundings derivative missing for ${a.id}`);
  const derivedBytes=fs.readFileSync(new URL(derived.url,pub));
  assert.equal(derivedBytes.length,derived.bytes,`Size mismatch for ${derived.url}`);
  assert.equal(hash(derivedBytes),derived.revision,`Revision mismatch for ${derived.url}`);
  const originalBytes=fs.readFileSync(new URL(a.url,pub));
  assert.equal(hash(originalBytes),a.revision,`Original shared-${a.id} was overwritten`);
  const cleaned=cleanup.find(r=>r.before.url===a.url)?.after;
  if(cleaned){
   const cleanedBytes=fs.readFileSync(new URL(cleaned.url,pub));
   assert.equal(hash(cleanedBytes),cleaned.revision,`Photo cleanup baseline ${cleaned.url} was overwritten`);
  }
  continue;
 }
 if(a.id==='02'&&current.handanPhotoIntegration){
  const derived=current.shared.find(b=>b.id==='02');
  assert.equal(derived?.url,'models/handan-study/shared-02.glb','Handan cleaned shared-02 derivative missing');
  const derivedBytes=fs.readFileSync(new URL(derived.url,pub));
  assert.equal(derivedBytes.length,derived.bytes,`Size mismatch for ${derived.url}`);
  assert.equal(hash(derivedBytes),derived.revision,`Revision mismatch for ${derived.url}`);
  const originalBytes=fs.readFileSync(new URL(a.url,pub));
  assert.equal(hash(originalBytes),a.revision,'Original shared-02 was overwritten');
  const cleaned=cleanup.find(r=>r.before.url===a.url)?.after;
  if(cleaned){
   const cleanedBytes=fs.readFileSync(new URL(cleaned.url,pub));
   assert.equal(hash(cleanedBytes),cleaned.revision,`Photo cleanup baseline ${cleaned.url} was overwritten`);
  }
  continue;
 }
 const expected=cleanup.find(r=>r.before.url===a.url)?.after??a;
 assert.deepEqual(current.shared.find(b=>b.id===a.id),expected,`Unexpected source change ${a.id}`);
 const b=fs.readFileSync(new URL(a.url,pub));if(!a.url.endsWith('.parts.json'))assert.equal(hash(b),a.revision,'Previous source was overwritten');
}
for(const sid of ['surroundings-xianghui-zibin','surroundings-guanghua-wne']){
 const a=current.shared.find(x=>x.id===sid);
 assert(a,`Missing surroundings asset ${sid}`);
 const b=fs.readFileSync(new URL(a.url,pub));
 assert.equal(b.length,a.bytes,`Size mismatch ${sid}`);
 assert.equal(hash(b),a.revision,`Revision mismatch ${sid}`);
}
const io=new NodeIO();
for(const key of ['xiyuan','yeyaozhen','teaching3']){
 const a=current.shared.find(a=>a.id==='photo-'+key);assert(a);const bytes=fs.readFileSync(new URL(a.url,pub));assert.equal(hash(bytes),a.revision);assert.equal(bytes.length,a.bytes);
 const doc=await io.read(fileURLToPath(new URL(a.url,pub)));const nodes=doc.getRoot().listNodes();assert(nodes.some(n=>n.getMesh()));
 assert(!nodes.some(n=>n.getName().includes('annex exterior stairs')||n.getName().includes('annex stair rail')));
 if(key==='teaching3'&&!current.handanPhotoIntegration){
  const sphere=nodes.find(n=>n.getName().replaceAll('_',' ')==='metal sphere sculpture');assert(sphere,'Metal sphere missing');
  const p=sphere.getMesh().listPrimitives()[0].getAttribute('POSITION');const lo=p.getMin([]),hi=p.getMax([]);const d=lo.map((v,i)=>hi[i]-v);assert(Math.max(...d)-Math.min(...d)<.0001,`Sculpture flattened: ${d}`);
  assert(Math.abs((lo[0]+hi[0])/2-30.4)<.01);assert(Math.abs((lo[2]+hi[2])/2+94.7)<.01);
 }
}
for(const id of ['00','02']){
 const a=current.shared.find(a=>a.id===id),doc=await io.read(fileURLToPath(new URL(a.url,pub)));
 assert(!doc.getRoot().listNodes().some(n=>['60','75'].includes(String(n.getExtras().building_id))||n.getName().includes('曦园')),'Old placeholder remains');
}
assert.deepEqual(placements.map(a=>a.key).sort(),['teaching3','xiyuan','yeyaozhen']);
console.log('PASS: photo studies, 46/51 claimed neighbourhood, refined 27/29/43, and Handan 56/61/teaching3 placed; original modules/sources preserved');
if(current.handanPhotoIntegration)await import('./validate-handan-study.mjs');
