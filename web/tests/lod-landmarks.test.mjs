import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Box3,Vector3,Raycaster,Group,PerspectiveCamera} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {prepareLandmarkGeometry} from '../lib/landmark-geometry.ts';
import {fifthStairs} from '../lib/fifth-stairs.mjs';
import {TeachingSphere} from '../lib/teaching-sphere.ts';
import {createGateArms,removeBakedArms} from '../lib/gate-arms.mjs';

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

test('all six flights and turns at Teaching 5 have coping and an open route to each gallery',async()=>{
 const {origin:[ox,oz],angle,halfRun:r,landing,front,rear,inner,outer,floor,deck,rail}=fifthStairs;
 const c=Math.cos(angle),s=Math.sin(angle);
 for await(const scene of models('shared-south-academic')){
  function check(x,z,y,guard=true){
   // Start below the next landing so an intact upper floor cannot hide a gap.
   const start=new Vector3(ox+c*x-s*z,y+1.6,oz+s*x+c*z);
   const hit=new Raycaster(start,new Vector3(0,-1,0)).intersectObject(scene)[0];
   const expected=y+(guard?rail+.044:0);
   assert(hit&&Math.abs(hit.point.y-expected)<.025,
    JSON.stringify({x,z,expected,actual:hit?.point.y,part:hit?.object.name}));
   if(guard)assert.equal(hit.object.name,'fifth_coping');
  }
  for(let i=0;i<6;i++){
   const dir=i%2?-1:1,low=deck+i*floor/2,high=low+floor/2;
   const sides=dir>0?[outer,front]:[rear,inner];
   for(const t of [.04,.5,.96])for(const z of sides)check(dir*r*(2*t-1),z,low+t*floor/2);
   const mid=dir*(r+landing/2);
   check(mid,front,high);
   check(dir*(r+landing),(rear+front)/2,high);
   check(dir*r,(inner+outer)/2,high);
   if(dir>0)check(mid,rear,high);
   else check(mid,1.48,high,false);
   if(i===5)check(-r,(outer+front)/2,high);
  }
 }
});

test('Teaching 6 has flush north wings, a recessed gallery and an unobstructed roof',async()=>{
 for await(const scene of models('shared-south-academic')){
  function top(x,z){
   const hit=new Raycaster(new Vector3(x,22,z),new Vector3(0,-1,0)).intersectObject(scene)[0];
   return hit?.point.y??0;
  }
  for(const [x,z] of [[-29,134.3],[-70,133.1]]){
   assert(top(x,z)<1,'unexpected gallery outside the end wall');
   assert(Math.abs(top(x,z+2)-15.75)<.025,'wing must still have five floors');
  }
  assert(Math.abs(top(-57.8,157.4)-15.75)<.025);
  assert(Math.abs(top(-53,145.9)-12.735)<.025);
 }
});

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

test('the Third Teaching Building sphere spins independently and keeps its angle across LOD changes',async()=>{
 const model=new Group(),motion=new TeachingSphere(),camera=new PerspectiveCamera(37,1,.1,1000);
 camera.position.set(31.5,2.5,-89.9);
 camera.lookAt(30.4,2.65,-94.7);
 let angle=0,now=0;
 for await(const scene of models('photo-teaching3-structure')){
  for(const old of model.children)old.visible=false;
  scene.userData.lodAssetId='photo-teaching3-structure';
  model.add(scene);motion.sync(model);
  const beads=scene.getObjectByName('Bronze spheres'),shell=beads.parent;
  const plinth=scene.getObjectByName('sphere_sculpture_pedestal');
  const at=o=>o.getWorldPosition(new Vector3());
  const base=at(plinth),centre=at(shell);
  assert.equal(shell.rotation.y,angle);
  assert(motion.hit(new Raycaster(camera.position,centre.clone().sub(camera.position).normalize()).ray));
  assert(!motion.hit(new Raycaster(camera.position,new Vector3(0,1,0)).ray));
  motion.update(camera,now);
  for(let i=0;i<10;i++)assert(motion.update(camera,now+=100));
  angle+=Math.PI/10;
  assert(Math.abs(shell.rotation.y-angle)<1e-6);
  model.updateMatrixWorld(true);
  assert(centre.equals(at(shell))&&base.equals(at(plinth))&&plinth.rotation.y===0);
  assert(Math.abs(beads.matrixWorld.elements[2]+.83*Math.sin(angle))<.001);
  assert(!motion.update(camera,now+=500,false));
  assert(Math.abs(shell.rotation.y-angle)<1e-6);
  camera.rotateY(Math.PI);
  assert(!motion.update(camera,now+=100));
  camera.lookAt(centre);
  motion.turnBy(-Math.PI/20);
  angle=shell.rotation.y;
 }
});

test('the gate inscription spans the middle bay and is seated against the lintel',async()=>{
 const asset=assets.find(a=>a.id==='buildings-65');
 for(const file of asset.tiers)assert(file.triangles<10000 && file.bytes<150000);
 for await(const scene of models(asset.id)){
  assert(!scene.getObjectByName('Gate_pale_mortar'));
  const title=new Box3().setFromObject(scene.getObjectByName('Gate_university_name'),true);
  const front=(mesh,x,y)=>new Raycaster(new Vector3(x,y,5),new Vector3(0,0,-1))
   .intersectObject(scene.getObjectByName(mesh))[0].point.z;
  const brick=scene.getObjectByName('Gate_warm_red_brick');
  const pier=new Raycaster(new Vector3(0,4,0),new Vector3(1,0,0)).intersectObject(brick)[0];
  const span=(title.max.x-title.min.x)/(2*pier.point.x);
  assert(span>.70 && span<.79);
  const surface=front('Gate_white_concrete',0,7);
  assert(title.min.z<=surface && title.min.z>surface-.003);
  assert(Math.abs(title.max.z-surface-.055)<.002);
  assert(Math.abs(front('Gate_warm_red_brick',11.7,4.75)-1.45)<.001);
 }
});

test('the entrance has raised motor housings and no second beam at the original height',async()=>{
 const {position}=assets.find(a=>a.id==='buildings-65');
 const {group}=createGateArms();
 group.updateMatrixWorld(true);
 for await(const scene of models('buildings-65')){
  scene.position.fromArray(position);
  removeBakedArms(scene);
  for(const pivot of group.children){
   const {x,y,z}=pivot.position;
   const housing=new Raycaster(new Vector3(x,2,z),new Vector3(0,-1,0)).intersectObject(scene)[0];
   assert(housing&&Math.abs(housing.point.y-y-.21)<.01);
   const beam=new Raycaster(new Vector3((x-40)/2,2,z),new Vector3(0,-1,0),0,1);
   assert.equal(beam.intersectObject(scene).length,0);
   assert(Math.abs(beam.intersectObject(group)[0].point.y-1.575)<.01);
  }
 }
});

test('science library has one pair of handles and intact lettering and approaches',async()=>{
 for await(const scene of models('buildings-56')){
  const handles=new Box3().setFromObject(scene.getObjectByName('handles'));
  assert(handles.min.x>8&&handles.max.x<8.6);
  const title=new Box3().setFromObject(scene.getObjectByName('Library_gold_signage'));
  assert(title.min.y>5&&title.max.y>8.8);
  const material=scene.getObjectByName('Library_gold_signage').material;
  assert(material.metalness>.8 && material.roughness<.4);
  const brick=scene.getObjectByName('56');
  for(const y of [5.85,7.56,9.12]){
   const ray=new Raycaster(new Vector3(-2,y,0),new Vector3(0,0,-1));
   const wall=ray.intersectObject(brick)[0].point.z;
   assert(title.min.z<=wall && title.min.z>=wall-.003);
   assert(Math.abs(title.max.z-wall-.038)<.002);
  }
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

test('the round student hall has a full roof and wall, including the back of the gallery',async()=>{
 for await(const scene of models('photo-yeyaozhen-structure')){
  for(let i=0;i<72;i++){
   const a=(i+.37)*Math.PI/36,dir=new Vector3(Math.sin(a),0,Math.cos(a));
   const outside=new Vector3(69.6,8,-42.4).addScaledVector(dir,12);
   // The separate stair tower projects in front of the east wall.
   const side=new Raycaster(outside,dir.clone().negate()).intersectObject(scene.getObjectByName('ceramic'))[0];
   assert(side&&Math.abs(side.distance-4)<.1,'open wall at '+i);
   for(const r of [2,6.8,7.85]){
    const above=new Vector3(69.6,16,-42.4).addScaledVector(dir,r);
    const hit=new Raycaster(above,new Vector3(0,-1,0)).intersectObject(scene)[0];
    assert(hit&&hit.point.y>=11.68,'open roof at '+i);
   }
  }
  assert(scene.getObjectByName('letters'));
  assert(scene.getObjectByName('bridge'));
 }
 for await(const scene of models('photo-yeyaozhen-south')){
  const south=new Box3().setFromObject(scene.getObjectByName('75'));
  assert(south.min.z> -25&&south.max.z< -11&&south.max.x-south.min.x>25);
 }
});

test('canteen roof spans the old opening and the side walls meet the frontage',async()=>{
 for await(const scene of models('buildings-5')){
  for(let x=-23;x<=23;x+=2)for(let z=-18;z<=20;z+=2){
   const hit=new Raycaster(new Vector3(x,22,z),new Vector3(0,-1,0)).intersectObject(scene)[0];
   assert(hit&&hit.point.y>14.7,'open roof '+[x,z]);
  }
  for(const s of [-1,1])for(const y of [2,7,10])for(const z of [18.9,19.8,20.7]){
   const ray=new Raycaster(new Vector3(s*29,y,z),new Vector3(-s,0,0));
   assert(ray.intersectObject(scene.getObjectByName('5'))[0]?.distance<5.1);
  }
 }
});

test('warehouse has four separate shutters, high glazing and a dark metal roof',async()=>{
 for await(const scene of models('buildings-7')){
  const front=(x,y)=>new Raycaster(new Vector3(x,y,18),new Vector3(0,0,-1)).intersectObject(scene)[0];
  for(const x of [-7.5,-2.5,2.5,7.5])assert.equal(front(x,3).object.name,'shutters');
  for(const x of [-2,-1,0,1,2])assert.equal(front(x*4.63,8.13).object.name,'glass');
  const roof=new Raycaster(new Vector3(.43,20,0),new Vector3(0,-1,0)).intersectObject(scene)[0];
  assert(roof.object.geometry.getAttribute('color').getX(roof.face.a)<.17);
 }
});

test('crowns on the two verge strips clear the angled windows even in the far tier',async()=>{
 for await(const scene of models('shared-claimed-46-51-landscape')){
  const v=new Vector3();let count=0,low=Infinity,high=-Infinity;
  scene.traverse(n=>{
   if(!n.isMesh||!/周边Tree叶片|周边树干/.test(n.name))return;
   const pos=n.geometry.getAttribute('position');
   for(let i=0;i<pos.count;i++){
    v.fromBufferAttribute(pos,i).applyMatrix4(n.matrixWorld);
    const q=v.z+.209*v.x;
    if(v.y<2||q<5||q>26)continue;
    low=Math.min(low,q);high=Math.max(high,q);count++;
   }
  });
  assert(count>100&&low>9&&high<22.8,JSON.stringify({count,low,high}));
 }
});

test('Yan Garden keeps its passage, arch and study windows through all three tiers',async()=>{
 for await(const scene of models('shared-01')){
  const bounds=key=>new Box3().setFromObject(scene.getObjectByName('yan_'+key));
  const wall=scene.getObjectByName('yan_wall');
  const ray=x=>new Raycaster(new Vector3(x,1.65,-16),new Vector3(0,0,-1),0,5);
  assert.equal(ray(-221.83).intersectObject(wall).length,0);
  assert(ray(-224).intersectObject(wall).length>0);
  assert(bounds('deck').max.y>.86 && bounds('arch').min.y<0);
  assert(bounds('rail').max.y>1.5 && bounds('studyGlass').max.y>8.9);
  assert(bounds('taihu').max.y>4 && bounds('petal').max.y>.29);
  assert(bounds('pads').min.z< -31 && bounds('pads').max.z> -23);
 }
});

test('all 39 lotus blades meet their petioles to within 2 mm at every distance',async()=>{
 for await(const scene of models('shared-01')){
  const stem=scene.getObjectByName('yan_stem'),leaf=scene.getObjectByName('yan_pads');
  assert(leaf.geometry.attributes.uv);
  const positions=stem.geometry.attributes.position,groups=[];
  for(let i=0;i<positions.count;i++){
   const p=new Vector3().fromBufferAttribute(positions,i).applyMatrix4(stem.matrixWorld);
   const group=groups.find(g=>g.some(v=>Math.hypot(v.x-p.x,v.z-p.z)<.056));
   if(group)group.push(p);else groups.push([p]);
  }
  assert.equal(groups.length,44); // 39 leaf stalks and five flower stalks
  let attached=0;
  for(const points of groups){
   const high=Math.max(...points.map(p=>p.y)),tip=points.filter(p=>p.y>=high-.002);
   const hub=tip.reduce((s,v)=>s.add(v),new Vector3()).divideScalar(tip.length);
   const ray=new Raycaster(new Vector3(hub.x,1,hub.z),new Vector3(0,-1,0));
   if(ray.intersectObject(leaf).some(h=>Math.abs(h.point.y-hub.y)<.002))attached++;
  }
  assert.equal(attached,39);
 }
});

test('3D plant meshes have opaque surfaces and all original sprays are addressable',async()=>{
 const data=await readFile(new URL('../lib/botany.glb',import.meta.url));
 const {scene}=await loader.parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.length),'');
 const count=name=>scene.getObjectByName(name).geometry.index.count/3;
 for(const name of ['tulip00','tulip10','redTip1','evergreen1','bush','treeFar','tree0','tree1','shrub0','shrub1']){
  const m=scene.getObjectByName(name).material;
  assert(!m.map&&!m.alphaMap&&!m.transparent&&m.alphaTest===0);
 }
 for(const name of ['tulip10','tulip11','tulip12']){
  const box=new Box3().setFromObject(scene.getObjectByName(name),true);
  assert(box.min.y<0&&box.max.y>.34&&box.max.y<.61);
  assert(count(name)>=3000);
 }
 assert(count('tree1')>180000&&count('tree0')<40000&&count('shrub1')>count('shrub0'));
 for(const asset of ['shared-01','shared-02','shared-south-avenues','shared-south-landscape',
  'shared-landscape-front-xianghui','shared-landscape-front-science','buildings-5','buildings-56']){
  for await(const group of models(asset)){
   const plants=group.userData.plantings,seen=new Set();
   assert(plants.length>0,asset);
   if(asset==='shared-south-avenues'){
    for(const [name,count] of [['tulip',266],['redTip',55],['evergreen',8]])
     assert.equal(plants.filter(p=>p[6]===name).length,count);
    for(const [x,y,z] of plants.filter(p=>p[6]==='tulip')){
     assert(Math.abs(y-(.53-.13*(z+58.15)))<.001);
     assert(Math.abs(x+40)<5.3);
    }
   }
   group.traverse(o=>{
    const ids=o.geometry?.attributes._plant;
    if(!ids)return;
    const ix=o.geometry.index;
    for(let i=0;i<ix.count;i+=3){
     const id=ids.getX(ix.getX(i));
     assert.equal(id,ids.getX(ix.getX(i+1)));
     assert.equal(id,ids.getX(ix.getX(i+2)));
     if(!id)continue;
     assert(id<=plants.length);
     seen.add(id);
    }
   });
   assert.equal(seen.size,plants.length,asset);
  }
 }
});

test('streamed crown IDs resolve to the same trunk across tile boundaries and LOD changes',async()=>{
 const [trunks]=await Array.fromAsync(models('shared-05'));
 const plants=trunks.userData.plantings;
 assert(plants.length>300);
 for(const tile of assets.filter(a=>a.id.startsWith('campus-tree-'))){
  let expected;
  for await(const scene of models(tile.id)){
   const ids=new Set(scene.userData.crownIDs);
   if(expected)assert.deepEqual(ids,expected);
   expected=ids;
   scene.traverse(o=>{
    if(!o.isMesh)return;
    const tags=o.geometry.attributes._plant;
    assert(tags);
    for(let j=0;j<tags.count;j++)assert(ids.has(tags.getX(j)));
   });
   for(const id of ids)assert(id===0||plants[id-1]?.[4]>0);
  }
 }
});
