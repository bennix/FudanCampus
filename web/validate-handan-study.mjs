import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {NodeIO} from '@gltf-transform/core';
const root=new URL('../',import.meta.url),pub=new URL('./public/',import.meta.url);
const read=url=>JSON.parse(fs.readFileSync(url));
const current=read(new URL('campus-manifest.json',pub));
assert(current.handanPhotoIntegration,'Missing integration contract');
const report=read(new URL(current.handanPhotoIntegration.report,root));
const before=read(new URL(report.baselineManifest,root));
const oldLod=read(new URL(report.baselineLod,root)),lod=read(new URL('campus-lod.json',pub));
assert.deepEqual(report.targetBuildings,['56','61']);assert.deepEqual(report.targetShared,['02','photo-teaching3']);
for(const a of before.buildings.filter(a=>a.id!=='56'))assert.deepEqual(current.buildings.find(b=>b.id===a.id),a,`Unrelated module changed ${a.id}`);
for(const a of before.shared.filter(a=>!report.targetShared.includes(a.id)))assert.deepEqual(current.shared.find(b=>b.id===a.id),a,`Unrelated shared changed ${a.id}`);
for(const a of oldLod.assets.filter(a=>!['buildings-56','shared-02','shared-photo-teaching3'].includes(a.sourceId??a.id)))assert.deepEqual(lod.assets.find(b=>b.id===a.id),a,`Unrelated LOD changed ${a.id}`);
function verify(a){const b=fs.readFileSync(new URL(a.url,pub));assert.equal(b.length,a.bytes);assert.equal(createHash('sha256').update(b).digest('hex').slice(0,12),a.revision);}
// Previous originals remain available, including the original 56 and photo-teaching3.
for(const a of [...before.buildings,...before.shared])if(!a.url.endsWith('.parts.json'))verify(a);
for(const a of report.buildingAssets){assert.deepEqual(current.buildings.find(b=>b.id===a.id),a);verify(a);assert(fs.existsSync(new URL(a.editableSource,root)));}
for(const a of report.sharedAssets){assert.deepEqual(current.shared.find(b=>b.id===a.id),a);verify(a);}
for(const a of report.lodAssets){assert.deepEqual(lod.assets.find(b=>b.id===a.id),a);for(const t of a.tiers)verify(t);}
const io=new NodeIO(),load=url=>io.read(new URL(url,pub).pathname);
const old=await load(before.shared.find(a=>a.id==='02').url),clean=await load(current.shared.find(a=>a.id==='02').url);
const nodes=clean.getRoot().listNodes();assert(!nodes.some(n=>String(n.getExtras().building_id)==='61'));
const inside=v=>v.every((c,i)=>c>=report.cleanupBox.min[i]&&c<=report.cleanupBox.max[i]);
let removed=0;
for(const a of old.getRoot().listNodes()){
 if(String(a.getExtras().building_id)==='61')continue;
 const b=nodes.find(n=>n.getName()===a.getName());assert(b,`Missing unrelated node ${a.getName()}`);
 assert.deepEqual(b.getWorldMatrix(),a.getWorldMatrix());assert.deepEqual(b.getExtras(),a.getExtras());
 if(!a.getMesh())continue;
 const pa=a.getMesh().listPrimitives(),pb=b.getMesh().listPrimitives();assert.equal(pa.length,pb.length);
 for(let i=0;i<pa.length;i++){
  const p=pa[i],q=pb[i];
  for(const semantic of p.listSemantics())assert.deepEqual(q.getAttribute(semantic).getArray(),p.getAttribute(semantic).getArray(),`Unrelated vertex attribute changed ${a.getName()} ${semantic}`);
  assert.equal(q.getMaterial()?.getName(),p.getMaterial()?.getName());
  const ix=p.getIndices(),pos=p.getAttribute('POSITION'),m=a.getWorldMatrix(),expected=[];
  for(let j=0;j<ix.getCount();j+=3){
   const indices=[0,1,2].map(k=>ix.getScalar(j+k));
   const vs=indices.map(i=>{const v=pos.getElement(i,[]);return [0,1,2].map(k=>m[k]*v[0]+m[k+4]*v[1]+m[k+8]*v[2]+m[k+12]);});
   if(a.getExtras().building_id==null&&vs.every(inside))removed++;else expected.push(...indices);
  }
  assert.deepEqual(Array.from(q.getIndices().getArray()),expected,`Non-target triangles changed ${a.getName()}`);
 }
}
assert.equal(removed,4428);assert.equal(report.removedTriangles,removed);
const library=current.buildings.find(a=>a.id==='56'),libraryDoc=await load(library.url);
for(const part of ['west reading wing','east reading wing','central stem','north book stacks','courtyard Vegetation']){
 assert(libraryDoc.getRoot().listNodes().some(n=>n.getName().includes(part)),`Library E-plan feature missing: ${part}`);
}
assert(library.bounds.max[2]-library.bounds.min[2]>40,'Library is still a frontage-only bar');
const second=current.buildings.find(a=>a.id==='61'),secondDoc=await load(second.url);
assert(secondDoc.getRoot().listNodes().some(n=>n.getName().includes('L wing')),'Second teaching building return wing missing');
assert(second.bounds.max[2]-second.bounds.min[2]>30,'L footprint not extended northward');
// November 5 field photos correct both the storey count and entrance direction.
assert(second.bounds.max[1]<11.5,'Second teaching building still has the erroneous fourth storey');
const westSign=secondDoc.getRoot().listNodes().find(n=>n.getName().includes('第二教学楼')&&n.getMesh());
assert(westSign,'Missing second teaching building entrance sign');
const signPos=westSign.getMesh().listPrimitives()[0].getAttribute('POSITION');
assert(signPos.getMax([])[0]<second.bounds.min[0]+2,'Second teaching entrance sign is not on the western face');
assert(secondDoc.getRoot().listNodes().some(n=>n.getName().includes('east open gallery')),'Missing photographed east opening');
if(report.teaching2Detail){
 if(report.autoRefinement){
  // A later, explicitly scoped three-building iteration supersedes the old
  // second-building-only freeze; protect the rest against its own baseline.
  const protection=read(new URL(report.autoRefinement.protectionBaseline,root));
  const saved=read(new URL(protection.manifest,root)),savedLod=read(new URL(protection.lod,root));
  for(const b of saved.buildings.filter(b=>!['56','61'].includes(b.id)))assert.deepEqual(current.buildings.find(a=>a.id===b.id),b);
  for(const b of saved.shared.filter(b=>b.id!=='photo-teaching3'))assert.deepEqual(current.shared.find(a=>a.id===b.id),b);
  for(const a of savedLod.assets.filter(a=>!['buildings-56','buildings-61','shared-photo-teaching3'].includes(a.sourceId??a.id)))assert.deepEqual(lod.assets.find(b=>b.id===a.id),a);
  for(const [path,sha] of Object.entries(protection.hashes)){
   const target=/^web\/public\/models\/handan-study\/(?:56|61|teaching3|buildings-(?:56|61)-(?:far|medium|near)|(?:handan-teaching3-(?:structure|surface)|landscape-tree-handan-teaching3)-(?:far|medium|near))\.glb$/.test(path);
   if(protection.allowed_model_files.includes(path)){assert(target,'Overbroad mutable asset list');continue;}
   assert.equal(createHash('sha256').update(fs.readFileSync(new URL(path,root))).digest('hex'),sha,`Protected file changed: ${path}`);
  }
 }else{
 const saved=read(new URL('field-review/teaching2-detail-20261105/manifest-before.json',root));
 const savedLod=read(new URL('field-review/teaching2-detail-20261105/lod-before.json',root));
 for(const b of saved.buildings.filter(b=>b.id!=='61'))assert.deepEqual(current.buildings.find(a=>a.id===b.id),b,'Non-61 building changed in focused revision');
 assert.deepEqual(current.shared,saved.shared,'Shared modules changed in focused revision');
 for(const a of savedLod.assets.filter(a=>a.id!=='buildings-61'))assert.deepEqual(lod.assets.find(b=>b.id===a.id),a,'Non-61 LOD changed in focused revision');
 const hashes=read(new URL('field-review/teaching2-detail-20261105/unchanged-assets-before.json',root));
 for(const [path,sha] of Object.entries(hashes))assert.equal(createHash('sha256').update(fs.readFileSync(new URL(path,root))).digest('hex'),sha,`Non-61 file modified: ${path}`);
 }
 for(const feature of ['east stair outward flight 0 tread','east stair return flight 1 tread','west north straight stair lower tread','west north straight stair upper tread','west stair intermediate landing','south garden entrance','north court entrance','west hall lower entrance','west hall upper entrance']){
  assert(secondDoc.getRoot().listNodes().some(n=>n.getName().includes(feature)),`Missing detailed 61 feature ${feature}`);
 }
 const brick=secondDoc.getRoot().listMaterials().find(m=>m.getName()==='T2 field terracotta 240x63mm');
 assert(brick?.getBaseColorTexture()&&brick.getNormalTexture()&&brick.getMetallicRoughnessTexture(),'Brick PBR textures not exported');
 assert(brick.getBaseColorTexture().getSize()[0]>=2048,'Near brick texture lost resolution');
 const stair=secondDoc.getRoot().listNodes().find(n=>n.getName().includes('west north straight stair upper tread and riser'));
 const stairPositions=stair.getMesh().listPrimitives()[0].getAttribute('POSITION');
 // Original cedar island reaches north to about z=-91.0; the outdoor flight
 // must start on the paved strip beyond it, not inside the unchanged flowerbed.
 assert(stairPositions.getMax([])[2]+second.position[2]<-98.5,'Straight stair must be outside the annex NORTH face');
}
for(const feature of ['west covered walk roof','west covered walk post','east glazed gallery roof','east recessed door hood']){
 assert(libraryDoc.getRoot().listNodes().some(n=>n.getName().includes(feature)),`Missing field-photo library detail: ${feature}`);
}
const third=await load(current.shared.find(a=>a.id==='photo-teaching3').url);
for(const feature of ['west gable field half landing light','connected stepped L roof','north recessed shoulder','street access ramp','cycle shelter roof']){
 assert(third.getRoot().listNodes().some(n=>n.getName().includes(feature)),`Missing field-photo third teaching detail: ${feature}`);
}
const sphere=third.getRoot().listNodes().find(n=>n.getName().replaceAll('_',' ')==='Sculpture Shuoguo shell');assert(sphere);
const pos=sphere.getMesh().listPrimitives()[0].getAttribute('POSITION'),lo=pos.getMin([]),hi=pos.getMax([]);
const dims=lo.map((x,i)=>hi[i]-x);assert(sphere.getExtras().aperture);
assert(third.getRoot().listNodes().filter(n=>n.getName().includes('Shuoguo kernel')).length>=20);
const reg=report.campusRegistration;
const fruitX=reg?reg.anchorX+reg.xScale*(28.2-reg.anchorX):28.2;
assert(Math.abs(dims[0]-1.66)<.0001);assert(Math.abs((lo[0]+hi[0])/2-fruitX)<.001);assert(Math.abs((lo[2]+hi[2])/2+93.3)<.001);
assert(!third.getRoot().listNodes().some(n=>/annex exterior stair/i.test(n.getName())));
console.log('PASS: Handan replacements; L-shaped 61; E-plan 56 with courtyard trees; split-shell Shuoguo sculpture with golden kernels; 4428 old detail triangles removed; all unrelated source geometry and LOD entries unchanged');
