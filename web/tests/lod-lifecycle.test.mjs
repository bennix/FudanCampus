import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import ts from 'typescript';
import * as THREE from 'three';
// Transpile the controller only, retaining real Three.js resource lifecycles.
let source=await readFile(new URL('../lib/campus-lod.ts',import.meta.url),'utf8');
source=source.replace("'three'",JSON.stringify(import.meta.resolve('three'))).replace("'three/addons/loaders/GLTFLoader.js'",JSON.stringify(import.meta.resolve('three/addons/loaders/GLTFLoader.js'))).replace("'three/addons/libs/meshopt_decoder.module.js'",JSON.stringify(import.meta.resolve('three/addons/libs/meshopt_decoder.module.js'))).replace("'./lod-policy'",JSON.stringify(new URL('../lib/lod-policy.ts',import.meta.url).href));
const js=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {CampusLod,disposeGroup,viewAssets}=await import('data:text/javascript;base64,'+Buffer.from(js).toString('base64'));
const tick=()=>new Promise(r=>setImmediate(r));
const asset={id:'statue',name:'Statue',position:[0,0,0],rotation:[0,0,0],bounds:{min:[0,0,0],max:[1,8,1]},nearDistance:35,mediumDistance:140,tiers:[{triangles:1000},{triangles:30000},{triangles:400000}]};
const camera=new THREE.PerspectiveCamera();
const group=()=>{const g=new THREE.Group();g.add(new THREE.Mesh(new THREE.BoxGeometry(),new THREE.MeshBasicMaterial()));return g;};
test('departing during an upgrade discards the late result and retains overview',async()=>{
 const root=new THREE.Group(),lod=new CampusLod(root,'http://localhost/',false,()=>{},()=>{});
 const far=group();lod.load=async()=>far;lod.initialize({assets:[asset]});lod.update(camera);await tick();
 let resolve;lod.load=()=>new Promise(r=>{resolve=r;});camera.position.set(0,0,10);lod.update(camera);
 camera.position.set(0,0,1000);lod.update(camera);
 const late=group();let disposed=false;late.children[0].geometry.addEventListener('dispose',()=>disposed=true);resolve(late);await tick();
 assert.equal(root.children.length,1);assert.equal(root.children[0],far);assert.equal(far.visible,true);assert.equal(disposed,true);lod.dispose();
});
test('leaving a loaded detail releases GPU geometry and restores overview',async()=>{
 const root=new THREE.Group(),lod=new CampusLod(root,'http://localhost/',false,()=>{},()=>{});const far=group(),near=group();
 lod.load=async()=>far;lod.initialize({assets:[asset]});lod.update(camera);await tick();lod.load=async()=>near;
 let disposed=false;near.children[0].geometry.addEventListener('dispose',()=>disposed=true);
 camera.position.set(0,0,10);lod.update(camera);await tick();assert.equal(far.visible,false);
 camera.position.set(0,0,1000);lod.update(camera);assert.equal(disposed,true);assert.equal(far.visible,true);assert.equal(root.children.length,1);lod.dispose();assert.equal(root.children.length,0);
});
test('failed upgrade keeps overview and does not retry every frame',async(t)=>{
 t.mock.method(console,'warn',()=>{});
 const root=new THREE.Group(),lod=new CampusLod(root,'http://localhost/',false,()=>{},()=>{});const far=group();lod.load=async()=>far;lod.initialize({assets:[asset]});lod.update(camera);await tick();let count=0;lod.load=async()=>{count++;throw Error('offline');};
 camera.position.set(0,0,10);lod.update(camera);await tick();lod.update(camera);assert.equal(count,1);assert.equal(far.visible,true);lod.dispose();
});

test('instanced foliage releases instance buffers as well as geometry',()=>{
 const g=new THREE.Group(),mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(),new THREE.MeshBasicMaterial(),2);g.add(mesh);let instancesDisposed=false;mesh.addEventListener('dispose',()=>instancesDisposed=true);disposeGroup(g);assert.equal(instancesDisposed,true);
});

test('all queued assets have boxes before downloads complete, replaced only when ready',async()=>{
 const root=new THREE.Group(),lod=new CampusLod(root,'http://localhost/',true,()=>{},()=>{});
 const requests=[];
 lod.load=()=>new Promise(r=>requests.push(r));lod.initialize({assets:[asset,{...asset,id:'second'}]});camera.position.set(0,0,1000);lod.update(camera);
 assert.equal(root.children.length,2);assert(root.children.every(g=>g.userData.loadingPlaceholder&&g.children.length===1));
 const box=root.children[0];let disposed=false;box.children[0].geometry.addEventListener('dispose',()=>disposed=true);
 const far=group();requests[0](far);await tick();assert(root.children.includes(far));assert(!root.children.includes(box));assert(disposed);
 lod.update(camera);requests[1](group());await tick();assert(root.children.every(g=>!g.userData.loadingPlaceholder));lod.dispose();assert.equal(root.children.length,0);
});
test('failed overview retains placeholder, allows other assets and retries successfully',async(t)=>{
 t.mock.method(console,'warn',()=>{});const root=new THREE.Group(),lod=new CampusLod(root,'http://localhost/',false,()=>{},()=>{});
 lod.load=async a=>{if(a.id===asset.id)throw Error('offline');return group();};lod.initialize({assets:[asset,{...asset,id:'other'}]});lod.update(camera);await tick();
 assert.equal(root.children.length,2);assert.equal(root.children.filter(g=>g.userData.loadingPlaceholder).length,1);
 lod.entries[0].retryAt=0;lod.load=async()=>group();camera.position.set(0,0,1000);lod.update(camera);await tick();assert(root.children.every(g=>!g.userData.loadingPlaceholder));lod.dispose();
});

test('a nearby building progresses through all three tiers before distant downloads on one connection',async()=>{
 const lod=new CampusLod(new THREE.Group(),'http://localhost/',true,()=>{},()=>{});
 lod.constrained=()=>true;
 const log=[];lod.load=async(a,tier)=>{log.push([a.id,tier]);return group();};
 const distant={...asset,id:'distant',bounds:{min:[800,0,800],max:[810,8,810]}};
 const near={...asset,tiers:[{triangles:1000},{triangles:2000},{triangles:3000}]};
 lod.initialize({assets:[distant,near]});camera.position.set(0,0,10);
 for(let i=0;i<4;i++){lod.update(camera);await tick();}
 assert.deepEqual(log,[[near.id,0],[near.id,1],[near.id,2],[distant.id,0]]);lod.dispose();
});
test('slow connection serializes downloads and defers large close-ups',async()=>{
 const lod=new CampusLod(new THREE.Group(),'http://localhost/',false,()=>{},()=>{});
 lod.constrained=()=>true;
 const levels=[{triangles:100,bytes:5000},{triangles:900,bytes:50000},{triangles:5000,bytes:9000000}];
 const calls=[];lod.load=async(a,t)=>{calls.push([a.id,t]);return group();};
 lod.initialize({assets:[{...asset,tiers:levels},{...asset,id:'other',tiers:levels}]});
 camera.position.set(0,0,10);lod.update(camera);assert.equal(calls.length,1);await tick();
 for(let i=0;i<6;i++){lod.update(camera);await tick();}
 assert.equal(calls.length,4);assert(calls.every(([,tier])=>tier<2));lod.dispose();
});

test('progress waits for all staged detail and resumes on viewpoint changes',async()=>{
 const updates=[],lod=new CampusLod(new THREE.Group(),'http://localhost/',false,()=>{},()=>{},p=>updates.push(p));
 lod.load=async()=>group();lod.initialize({assets:[asset]});camera.position.set(0,0,10);
 for(let i=0;i<3;i++){lod.update(camera);await tick();if(i<2)assert.equal(updates.at(-1).complete,false);}
 assert.equal(updates.at(-1).complete,true);assert.equal(updates.at(-1).loaded,1);
 camera.position.set(0,0,1000);lod.update(camera);
 let resolve;lod.load=()=>new Promise(r=>resolve=r);camera.position.set(0,0,10);lod.update(camera);
 assert.equal(updates.at(-1).complete,false);assert.equal(updates.at(-1).active,1);
 resolve(group());await tick();assert.equal(updates.at(-1).complete,false);lod.dispose();
});
test('failed resources are reported and never count as complete',async(t)=>{
 t.mock.method(console,'warn',()=>{});let progress;
 const lod=new CampusLod(new THREE.Group(),'http://localhost/',false,()=>{},()=>{},p=>progress=p);
 lod.load=async()=>{throw Error('offline');};lod.initialize({assets:[asset]});camera.position.set(0,0,1000);lod.update(camera);await tick();
 assert.equal(progress.failed,1);assert.equal(progress.complete,false);assert.equal(progress.loaded,0);
 lod.entries[0].retryAt=0;lod.load=async()=>group();lod.update(camera);await tick();assert.equal(progress.complete,true);assert.equal(progress.failed,0);lod.dispose();
});

test('mobile prioritizes the chosen landmark, refills free slots and pauses for the map',async()=>{
 const lod=new CampusLod(new THREE.Group(),'http://localhost/',true,()=>{},()=>{});
 const calls=[],finish=[];
 lod.load=a=>new Promise(resolve=>{calls.push(a.id);finish.push(()=>resolve(group()));});
 const ids=['tree','shared-00','shared-05','shared-south-avenues','other','buildings-55'];
 lod.initialize({assets:ids.map(id=>({...asset,id}))});
 camera.position.set(0,0,1000);
 lod.update(camera,viewAssets('chemistry'));
 assert.equal(calls[0],'buildings-55');
 assert.equal(calls.length,3);
 finish.shift()();await tick();
 assert.equal(calls.length,4);
 lod.pause();
 finish.splice(0).forEach(done=>done());await tick();
 assert.equal(calls.length,4);
 lod.update(camera);
 assert.equal(calls.length,6);
 finish.forEach(done=>done());await tick();
 assert.equal(lod.stats().ready,6);
 lod.dispose();
});

test('tiers with identical revisions share a single model load',async()=>{
 const lod=new CampusLod(new THREE.Group(),'http://localhost/',false,()=>{},()=>{});
 const calls=[];
 lod.load=async(a,tier)=>{calls.push(tier);return group();};
 const tiers=[0,1,2].map(()=>({revision:'same',bytes:1000,triangles:100}));
 lod.initialize({assets:[{...asset,tiers}]});
 camera.position.set(0,0,10);
 for(let i=0;i<4;i++){lod.update(camera);await tick();}
 assert.deepEqual(calls,[0]);
 lod.dispose();
});

test('missing compressed files fall back to the original GLB',async t=>{
 const lod=new CampusLod(new THREE.Group(),'https://example.test/FudanCampus/',false,()=>{},()=>{});
 const requests=[];
 t.mock.method(globalThis,'fetch',async url=>{
  requests.push(url.pathname);
  return requests.length===1?new Response(null,{status:404}):new Response(new Uint8Array([1,2,3]));
 });
 lod.loader.parseAsync=async bytes=>{assert.deepEqual([...new Uint8Array(bytes)],[1,2,3]);return {scene:group()};};
 const tier={url:'models/test.glb',revision:'rev',bytes:3,packedBytes:2,triangles:100};
 const model=await lod.load({...asset,tiers:[tier]},0,new AbortController().signal);
 assert.deepEqual(requests,['/FudanCampus/models/test.glb.bin','/FudanCampus/models/test.glb']);
 disposeGroup(model);lod.dispose();
});

test('vegetation tiles share one download and decode their own byte ranges',async t=>{
 const {gzipSync}=await import('node:zlib');
 const requests=[],seen=[];
 const lod=new CampusLod(new THREE.Group(),'https://example.test/FudanCampus/',false,()=>{},()=>{});
 t.mock.method(globalThis,'fetch',async url=>{
  requests.push(url.pathname);
  return new Response(gzipSync(new Uint8Array([1,2,3,4,5])));
 });
 lod.loader.parseAsync=async data=>{seen.push([...new Uint8Array(data)]);return {scene:group()};};
 const tile=(offset,bytes)=>({...asset,tiers:[{url:'tile.glb',bytes,revision:'1',bundle:{url:'trees.bin',offset,length:5}}]});
 const groups=await Promise.all([tile(0,2),tile(2,3)].map(a=>lod.load(a,0,new AbortController().signal)));
 assert.deepEqual(requests,['/FudanCampus/trees.bin']);
 assert.deepEqual(seen,[[1,2],[3,4,5]]);
 groups.forEach(disposeGroup);lod.dispose();
});

test('a damaged vegetation bundle falls back to a single model',async t=>{
 const lod=new CampusLod(new THREE.Group(),'https://example.test/',true,()=>{},()=>{});
 const urls=[];
 t.mock.method(globalThis,'fetch',async url=>{
  urls.push(url.pathname);
  return new Response(new Uint8Array([8,9]));
 });
 lod.loader.parseAsync=async data=>{assert.deepEqual([...new Uint8Array(data)],[8,9]);return {scene:group()};};
 const file={url:'tree.glb',bytes:2,revision:'1',bundle:{url:'trees.bin',offset:0,length:10}};
 const model=await lod.load({...asset,tiers:[file]},0,new AbortController().signal);
 assert.deepEqual(urls,['/trees.bin','/tree.glb']);
 disposeGroup(model);lod.dispose();
});

test('both library views prioritize the same facade and roadside planting',()=>{
 for(const view of ['library','library-entry']){
  assert.deepEqual(viewAssets(view),['buildings-56','shared-landscape-front-science']);
 }
});
