import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Box3,Vector3,Raycaster} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {prepareLandmarkGeometry} from '../lib/landmark-geometry.ts';

globalThis.self=globalThis;
globalThis.createImageBitmap=async()=>({width:1,height:1,close(){}});
const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const root=new URL('../public/',import.meta.url);
const {assets}=JSON.parse(await readFile(new URL('campus-lod.json',root)));
async function* models(id){
 const asset=assets.find(a=>a.id===id);
 for(const file of new Set(asset.tiers.map(t=>t.url))){
  const data=await readFile(new URL(file,root));
  const {scene}=await loader.parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.length),'');
  prepareLandmarkGeometry(scene,id);
  scene.updateMatrixWorld(true);
  yield scene;
 }
}

test('both blue roofs rise 5.7 m above the new sill, with no old masts underneath',async()=>{
 for await(const scene of models('buildings-27')){
  const roof=scene.getObjectByName('Guanghua blue roof');
  const bounds=new Box3().setFromObject(roof);
  assert(Math.abs(bounds.max.y-bounds.min.y-5.7)<.01);
  assert(Math.abs(bounds.max.x+bounds.min.x)<.01);
  for(const sign of [-1,1]){
   const top=new Raycaster(new Vector3(sign*15.545,110,0),new Vector3(0,-1,0)).intersectObject(scene)[0];
   assert.equal(top.object.name,'Guanghua cornice and mast');
   assert(Math.abs(top.point.y-96.91)<.01);
  }
 }
});

test('a ray passes through the lip to bronze spheres, while the lower hemisphere stays closed',async()=>{
 for await(const scene of models('photo-teaching3-structure')){
  const beads=scene.getObjectByName('Bronze spheres');
  assert(beads.isInstancedMesh&&beads.count>30);
  const shell=beads.parent;
  const rayAt=h=>new Raycaster(shell.localToWorld(new Vector3(0,h,2)),new Vector3(0,0,-1));
  assert.equal(rayAt(.55).intersectObject(shell)[0].object,beads);
  assert.equal(rayAt(-.55).intersectObject(shell)[0].object,shell);
 }
});

test('science library has one pair of handles and intact lettering and approaches',async()=>{
 for await(const scene of models('buildings-56')){
  const handles=new Box3().setFromObject(scene.getObjectByName('handles'));
  assert(handles.min.x>8&&handles.max.x<8.6);
  const title=new Box3().setFromObject(scene.getObjectByName('Library_gold_signage'));
  assert(title.min.y>5&&title.max.y>8.8);
  assert(new Box3().setFromObject(scene.getObjectByName('paving')).max.z> -3.5);
 }
});

test('the library landing, five stair edges and both curved ramps match the plan',async()=>{
 const {libraryEntry:{stairs,ramps}}=JSON.parse(await readFile(new URL('campus-plan.json',root)));
 const {position,bounds}=assets.find(a=>a.id==='buildings-56');
 assert.equal(stairs.length,5);
 assert.equal(ramps.length,2);
 for await(const scene of models('buildings-56')){
  scene.position.fromArray(position);
  scene.updateMatrixWorld(true);
  function height(x,z,expected){
   const ray=new Raycaster(new Vector3(x,2,z),new Vector3(0,-1,0));
   const hit=ray.intersectObject(scene)[0];
   assert(hit&&hit.face.normal.y>.95&&Math.abs(hit.point.y-expected)<.012,
    JSON.stringify({x,z,expected,height:hit?.point.y}));
  }
  for(const [i,[[x,z],[right]]] of stairs.entries()){
   const mid=(x+right)/2;
   height(mid,z-.2,1.25-i*.153);
   if(i<4)height(mid,z+.2,1.25-(i+1)*.153);
  }
  for(const ring of ramps){
   const n=ring.length/2-1;
   assert(Math.abs(ring[0][0]-ring[n][0])>2);
   assert(Math.abs(ring[0][0]-ring[n/2][0])<.7);
   assert(bounds.max[2]>=ring[n][1]-.01);
   for(let i=0;i<n;i++){
    const [x,z]=ring[i],[r]=ring.at(-1-i);
    height((x+r)/2,z+.05,1.25-(i/n+.05/5.65)*.765);
   }
  }
 }
});

test('both sides of the Yan Garden gate keep a split seal and the tablet above it',async()=>{
 for await(const scene of models('shared-01')){
  const seal=scene.getObjectByName('seal');
  const panes=new Box3().setFromObject(scene.getObjectByName('museum_glass'));
  assert(panes.max.y>10&&panes.min.y<1);
  const lions=new Box3().setFromObject(scene.getObjectByName('carving'));
  assert(lions.min.x< -291&&lions.max.x> -288);
  for(const s of [-1,1]){
   const ray=(dx,y)=>new Raycaster(new Vector3(-259.2+dx,y,-41.6+s*2),new Vector3(0,0,-s));
   for(const y of [1.48,1.91,2.34])assert.equal(ray(0,y).intersectObject(seal).length,0);
   for(const x of [-.42,.42])assert(ray(x,1.91).intersectObject(seal)[0].distance<2);
   const tablet=ray(0,4.33).intersectObject(scene)[0];
   assert(Math.abs(tablet.distance-1.395)<.025,JSON.stringify(tablet.point));
  }
 }
});

test('the dial, two pools, dining hall curtain wall and twin roofs survive every detail tier',async()=>{
 const {sundial}=JSON.parse(await readFile(new URL('campus-plan.json',root)));
 for await(const scene of models('shared-02')){
  const [x,z]=sundial.centre;
  const pin=new Box3().setFromObject(scene.getObjectByName('gnomon'));
  const dial=new Box3().setFromObject(scene.getObjectByName('dial'));
  assert(Math.abs(dial.getCenter(new Vector3()).x-x)<.01&&Math.abs(dial.getCenter(new Vector3()).z-z)<.01);
  assert(pin.max.y>2.7&&pin.max.z>z+.35&&dial.max.y>2.93);
  const down=(x,z)=>new Raycaster(new Vector3(x,20,z),new Vector3(0,-1,0));
  for(const [x,z] of [[-42.08,-242.7],[-38.78,-240.18]])
   assert.equal(down(x,z).intersectObject(scene)[0].object.name,'still_water');
  for(const s of [-1,1]){
   const hit=down(230.4+18.25*s+.36,-270).intersectObject(scene)[0];
   assert.equal(hit.object.name,'Danyuan_roof');
  }
  const front=dx=>new Raycaster(new Vector3(230.4+dx,5,-254),new Vector3(0,0,-1)).intersectObject(scene.getObjectByName('dining_glass'))[0].distance;
  assert(front(10)>front(.5)+1.5);
 }
});
