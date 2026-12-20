import {test} from 'node:test';import assert from 'node:assert/strict';
import * as THREE from 'three';import {WalkWorld,Walker,blockedInterior,labelBehindFacade} from '../lib/campus-walk.ts';
import fs from 'node:fs';
function box(x,y,z,w,h,d){const g=new THREE.BoxGeometry(w,h,d).toNonIndexed();g.translate(x,y,z);return [...g.attributes.position.array];}
const floor=box(0,-.1,0,100,.2,100);
const ring=[[-5,-5],[5,-5],[5,5],[-5,5],[-5,-5]],hole=[[-2,-2],[2,-2],[2,2],[-2,2],[-2,-2]];
test('closed building interior blocks doors while open courtyard stays accessible',()=>{const p=[{bounds:[-5,-5,5,5],rings:[ring,hole]}];assert.equal(blockedInterior(0,0,p),false);assert.equal(blockedInterior(3,0,p),true);assert.equal(blockedInterior(8,0,p),false);assert.equal(blockedInterior(1.9,0,p),true);});
test('open ground allows walking in arbitrary directions, keeps human eye height',()=>{const w=new Walker(new WalkWorld(new Float32Array(floor),[]),new THREE.Vector3());for(let i=0;i<120;i++)w.move(new THREE.Vector3(1,0,1).normalize(),1/60);assert(w.eye().x>3&&w.eye().z>3);assert(Math.abs(w.eye().y-1.67)<.03);});
test('sustained movement and long frames cannot tunnel through thin walls',()=>{const world=new WalkWorld(new Float32Array([...floor,...box(2,1,0,.1,2,12)]),[]);const w=new Walker(world,new THREE.Vector3());for(let i=0;i<180;i++)w.move(new THREE.Vector3(1,0,0),i%2?1/60:1,4.5);assert(w.eye().x<1.66,w.eye().x);assert(w.eye().x>1.5);});
test('sealed building cannot be entered through a geometrically open doorway',()=>{const world=new WalkWorld(new Float32Array(floor),[{bounds:[2,-3,6,3],rings:[[[2,-3],[6,-3],[6,3],[2,3],[2,-3]]]}]);const w=new Walker(world,new THREE.Vector3());for(let i=0;i<240;i++)w.move(new THREE.Vector3(1,0,0),1/60);assert(w.eye().x<=1.71);});
test('actual campus collision loads and new outdoor regions have safe spawns',()=>{const bytes=fs.readFileSync(new URL('../public/walk-collision.bin',import.meta.url));const data=new Float32Array(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));const interiors=JSON.parse(fs.readFileSync(new URL('../public/walk-interiors.json',import.meta.url)));const world=new WalkWorld(data,interiors);for(const p of [[-40,0,14],[21,0,-85],[72,0,0],[30,0,-21]]){const w=new Walker(world,new THREE.Vector3(...p));for(let i=0;i<60;i++){w.move(new THREE.Vector3(0,0,-1),1/60);assert(!world.blocked(w.eye().x,w.eye().z));assert(Number.isFinite(w.eye().y));}assert(w.eye().y>0);}});
test('both gate lanes open from either side and allow a full crossing',async()=>{
 const {createGateArms}=await import('../lib/gate-arms.mjs');
 const bytes=fs.readFileSync(new URL('../public/walk-collision.bin',import.meta.url));
 const world=new WalkWorld(new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4),JSON.parse(fs.readFileSync(new URL('../public/walk-interiors.json',import.meta.url))));
 for(const x of [-42,-38])for(const sign of [-1,1]){
  const gate=createGateArms(),walker=new Walker(world,new THREE.Vector3(x,0,-9.16-sign*12));
  const clearance=gate.group.children[0].position.y-world.floor(x,-9.16);
  assert(Math.abs(clearance-1.15)<.025,`hinge height above the lane: ${clearance}`);
  const direction=new THREE.Vector3(0,0,sign);let passed=false;
  for(let i=0;i<380;i++){
   walker.move(direction,1/60,4.5);const eye=walker.eye();gate.update(eye,1/60);
   if(Math.abs(eye.z+9.16)<.3){passed=true;assert(gate.group.children[0].rotation.z>1.4);assert(gate.group.children[1].rotation.z< -1.4);}
  }
  assert(passed);assert((walker.eye().z+9.16)*sign>10);
  for(let i=0;i<100;i++)gate.update(walker.eye(),1/60);
  assert.equal(gate.group.children[0].rotation.z,0);
 }
});
test('walk from the default gate viewpoint across the raised road and through the entrance',()=>{
 const bytes=fs.readFileSync(new URL('../public/walk-collision.bin',import.meta.url));
 const world=new WalkWorld(new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4),JSON.parse(fs.readFileSync(new URL('../public/walk-interiors.json',import.meta.url))));
 for(const fps of [20,30,60])for(const speed of [2.5,4.5]){
  const w=new Walker(world,new THREE.Vector3(-46,0,27.6));
  const direction=new THREE.Vector3(6,0,-34).normalize();
  for(let i=0;i<Math.ceil(46/speed*fps);i++)w.move(direction,1/fps,speed);
  assert(w.eye().z < -15,JSON.stringify(w.eye()));
 }
});
test('small jump lands, rejects airborne repeats and remains stable across frame rates',()=>{
 for(const fps of [20,30,60,120]){
  const w=new Walker(new WalkWorld(new Float32Array(floor),[]),new THREE.Vector3());
  for(let i=0;i<10;i++)w.move(new THREE.Vector3(),1/fps);
  const initial=w.eye().y;assert(w.jump());assert.equal(w.jump(),false);let peak=initial;
  for(let i=0;i<fps;i++){w.move(new THREE.Vector3(1,0,0),1/fps);peak=Math.max(peak,w.eye().y);}
  assert(peak-initial>.2&&peak-initial<.36);assert(Math.abs(w.eye().y-initial)<.02);assert(w.eye().x>2);assert(w.jump());
 }
});
test('jump collides with low ceilings, walls and sealed interiors',()=>{
 const world=new WalkWorld(new Float32Array([...floor,...box(0,1.95,0,10,.1,10),...box(1,1,0,.1,2,10)]),[]);
 // Spawn beneath the canopy rather than letting the outdoor spawn search choose its roof.
 world.spawn=start=>new WalkWorld(new Float32Array(floor),[]).spawn(start);
 const w=new Walker(world,new THREE.Vector3());for(let i=0;i<10;i++)w.move(new THREE.Vector3(),1/60);
 assert(w.jump());for(let i=0;i<90;i++){w.move(new THREE.Vector3(1,0,0),1/60);assert(w.eye().y<1.88);assert(w.eye().x<.66);}assert(Math.abs(w.eye().y-1.67)<.03);
 const sealed=new WalkWorld(new Float32Array(floor),[{bounds:[1,-3,6,3],rings:[[[1,-3],[6,-3],[6,3],[1,3],[1,-3]]]}]);
 const other=new Walker(sealed,new THREE.Vector3());for(let i=0;i<10;i++)other.move(new THREE.Vector3(),1/60);
 for(let i=0;i<120;i++){other.jump();other.move(new THREE.Vector3(1,0,0),1/60);assert(!sealed.blocked(other.eye().x,other.eye().z));}
});

test('Handan map destinations have unique IDs and reachable outdoor spawns',()=>{
 const read=name=>JSON.parse(fs.readFileSync(new URL('../public/'+name+'.json',import.meta.url)));
 const places=read('buildings').buildings.filter(b=>b.id!=='A05');
 assert.equal(new Set(places.map(b=>b.id)).size,places.length);
 assert.equal(places.filter(b=>b.source==='north-map'&&/^N\d+$/.test(b.id)).length,121);
 assert(places.some(b=>b.id==='1'&&b.name==='留学生公寓'));
 assert.equal(places.filter(b=>b.source==='south-map').length,128);
 const bytes=fs.readFileSync(new URL('../public/walk-collision.bin',import.meta.url));
 const world=new WalkWorld(new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4),read('walk-interiors'));
 const anchors=new Map(read('campus-lod').assets.map(a=>[a.id,a.labelPosition]));
 for(const b of read('map-review/labels').buildings){
  if(b.id==='46'||b.id==='51')anchors.set('buildings-'+b.id,[b.position[0]-167.2,0,b.position[2]-116]);
 }
 for(const b of places){
  const [x,,z]=anchors.get('buildings-'+b.id)??b.position;
  const {start}=world.spawn(new THREE.Vector3(x,0,z));
  assert(!world.blocked(start.x,start.z),b.name);
  assert(Math.hypot(start.x-x,start.z-z)<45,b.name);
 }
});

test('south passage, gate approach and main avenues stay walkable after planting',()=>{
 const bytes=fs.readFileSync(new URL('../public/walk-collision.bin',import.meta.url));
 const interiors=JSON.parse(fs.readFileSync(new URL('../public/walk-interiors.json',import.meta.url)));
 const world=new WalkWorld(new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4),interiors);
 for(const [x,z,dx,dz] of [[-72,99,24,0],[-40,19,0,50],[-56,-62,0,-117],[-20,-62,0,-117],[-12,-120,69,0]]){
  const walker=new Walker(world,new THREE.Vector3(x,0,z));
  const dir=new THREE.Vector3(dx,0,dz).normalize();
  for(let i=0;i<Math.hypot(dx,dz)*15;i++)walker.move(dir,1/60,4);
  assert(Math.hypot(walker.eye().x-x-dx,walker.eye().z-z-dz)<.5,JSON.stringify(walker.eye()));
 }
 assert(world.blocked(-45,118));
 assert(world.blocked(-158,316));
 assert(!world.blocked(-60,99));
});

test('campus index, roof clicks and scene anchors resolve to the same places',()=>{
 const read=name=>JSON.parse(fs.readFileSync(new URL('../public/'+name+'.json',import.meta.url)));
 const places=new Map(read('buildings').buildings.map(b=>[b.id,b]));
 const plan=read('campus-plan'),assets=read('campus-lod').assets;
 assert.equal(plan.buildings.length,plan.buildingIds.length);
 for(const id of plan.buildingIds)if(id)assert(places.has(id),id);
 for(const [id,b] of places){
  if(b.category==='building')assert(plan.buildingIds.includes(id),b.name);
  if(b.asset)assert(assets.some(a=>a.id===b.asset),b.name);
 }
 for(const a of assets.filter(a=>a.id.startsWith('buildings-'))){
  assert.deepEqual(places.get(a.id.slice(10)).position,a.labelPosition,a.name);
 }
 for(const [id,name] of Object.entries({13:'抹云楼',41:'老校门',48:'日本研究中心',H01:'新校史馆',49:'燕园',57:'国旗坪',59:'立人生物楼',74:'叶耀珍学生活动中心（本超）',75:'叶耀珍楼（南楼）',80:'篮球场',95:'屠海鸣图书馆','27G':'光华楼前草坪'})){
  assert.equal(places.get(id).name,name);
 }
 assert.equal(places.get('57').position[0],-40);
 assert(places.get('27G').position[0]>100);
 for(const block of read('main-map').buildings){
  const {asset,position}=places.get(block.id);
  assert.deepEqual([position[0],position[2]],block.anchor);
  assert(assets.find(a=>a.id===asset).tiers.every(t=>t.url.startsWith('models/handan/district-')));
 }
});

test('the new north gym has a sealed diagonal footprint and a clear approach',()=>{
 const read=name=>JSON.parse(fs.readFileSync(new URL('../public/'+name+'.json',import.meta.url)));
 const gym=read('campus-lod').assets.find(a=>a.id==='buildings-3');
 assert(gym.tiers.every(t=>t.url==='models/handan/gym-near.glb'));
 const plan=read('campus-plan');
 assert(plan.buildingIds.some((id,i)=>id==='3'&&plan.buildings[i][0].length===4));
 const data=fs.readFileSync(new URL('../public/walk-collision.bin',import.meta.url));
 const world=new WalkWorld(new Float32Array(data.buffer,data.byteOffset,data.length/4),read('walk-interiors'));
 assert(world.blocked(-468,-515));
 assert(world.blocked(-446,-532));
 assert(!world.blocked(-443,-494));
 assert(!world.blocked(-478,-540));
});

function campusRoutes(){
 const read=name=>JSON.parse(fs.readFileSync(new URL('../public/'+name+'.json',import.meta.url)));
 const bytes=fs.readFileSync(new URL('../public/walk-collision.bin',import.meta.url));
 const world=new WalkWorld(new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4),read('walk-interiors'));
 function route([x,z],...points){
  const w=new Walker(world,new THREE.Vector3(x,0,z));
  let peak=w.eye().y;
  for(const [x,z] of points){
   const delta=()=>new THREE.Vector3(x-w.eye().x,0,z-w.eye().z);
   const direction=delta().normalize(),steps=Math.ceil(delta().length()*15)+50;
   for(let i=0;i<steps&&delta().length()>.18;i++){
    w.move(direction,1/60,4);
    peak=Math.max(peak,w.eye().y);
   }
   assert(delta().length()<.2,JSON.stringify({x,z,eye:w.eye()}));
  }
  return {peak,eye:w.eye()};
 }
 return {route,world,read};
}

test('the library steps and both curved ramps connect the street and landing in either direction',()=>{
 const {world,route,read}=campusRoutes();
 const {libraryEntry:{ramps}}=read('campus-plan');
 const paths=[[[-88.5,-77.8],[-88.5,-80.8],[-88.5,-88]]];
 for(const ring of ramps){
  const n=ring.length/2-1;
  const centre=i=>[(ring[i][0]+ring.at(-1-i)[0])/2,ring[i][1]];
  const start=centre(n)[0];
  paths.push([[start,-80.8],...[1,.75,.5,.25,0].map(t=>centre(t*n)),[centre(0)[0],-88],[-88.5,-88]]);
 }
 for(const path of paths){
  const up=route(...path);
  assert(Math.abs(up.eye.y-2.92)<.04&&up.peak<3.05,JSON.stringify(up));
  const down=route(...path.reverse());
  assert(Math.abs(down.eye.y-2.155)<.04,JSON.stringify(down));
 }
 assert(world.blocked(-88.5,-90));
});

test('the new gate axis, both plaza entrances and Yan Garden bridge are walkable',()=>{
 const {world,route,read}=campusRoutes();
 for(const x of [-47.2,-32.8])route([-40,26],[-40,-53],[x,-53],[x,-66.4]);
 assert(route([-259.2,-22],[-259.2,-30],[-254,-29],[-249,-31],[-241,-34],[-233,-34],
  [-229,-35],[-224,-33],[-220,-29],[-209,-29]).peak>2.45);
 assert(route([-209,-29],[-219,-29]).peak>2.45);
 route([-221.83,-15.6],[-221.83,-22.3],[-224,-28],[-228,-36]);
 route([-204.9,-29],[-204.9,-33.65]);
 route([-229,-35],[-228,-39],[-228,-41.5]);
 route([-338,-114],[-342,-114]);
 route([-289.6,-85],[-289.6,-69.5]);
 route([-88.5,-63],[-88.5,-88]);
 for(const [x,z] of [[-233,-49],[-350,-114],[-289.6,-61.6]])assert(world.blocked(x,z));
 assert(!world.blocked(-214,-29));
 const plan=read('campus-plan');
 assert(!plan.buildingIds.includes('49'));
 assert.deepEqual(plan.water,[[plan.garden.pond]]);
 for(const id of ['39','41','48','H01'])assert(plan.buildingIds.includes(id));
});

test('the museum steps meet their respective doorways and return paths',()=>{
 const {route,world}=campusRoutes();
 for(const [start,door,inside,height] of [
  [[-337.5,-114],[-343,-114],[-345,-114],.472],
  [[-289.6,-82],[-289.6,-66.9],[-289.6,-63],.522],
 ]){
  const {eye}=route(start,door);
  assert(Math.abs(eye.y-1.68-height)<.05,JSON.stringify(eye));
  route(door,start);
  assert(world.blocked(...inside));
 }
});

test('the sundial and Danyuan map entries have clear walkable approaches',()=>{
 const {route,world,read}=campusRoutes();
 const plan=read('campus-plan'),places=read('buildings').buildings;
 const dial=places.find(b=>b.id==='SD'),hall=places.find(b=>b.id==='5E');
 assert.deepEqual([dial.position[0],dial.position[2]],plan.sundial.centre);
 assert.equal(plan.sundial.water.length,2);
 assert.equal(hall.name,'旦苑餐厅（本部食堂）');
 assert(plan.buildingIds.includes(hall.id));
 route([-40,-230],[-40,-234.76]);
 route([-39.13,-232.8],[-39.6,-234.68]);
 route([-41.25,-233.5],[-43.7,-235.6],[-47,-237],[-47,-247],[-39.2,-248],[-39.2,-258]);
 route([230.4,-246],[230.4,-257.9],[230.4,-264.99]);
 assert(world.blocked(230.4,-272));
});

test('walking labels respect intervening walls without hiding the museum itself',()=>{
 const interiors=JSON.parse(fs.readFileSync(new URL('../public/walk-interiors.json',import.meta.url)));
 const viewer=new THREE.Vector3(-337.5,1.8,-114);
 const labels=JSON.parse(fs.readFileSync(new URL('../public/buildings.json',import.meta.url))).buildings;
 const hidden=id=>labelBehindFacade(viewer,new THREE.Vector3(...labels.find(b=>b.id===id).position),interiors);
 assert.equal(hidden('H01'),false);
 assert.equal(hidden('36'),true);
 assert.equal(labelBehindFacade(viewer,new THREE.Vector3(-371,80,-121),interiors),false);
});

test('the courtyard path connects the Teaching 5 staircase and both Teaching 6 approaches',()=>{
 const {world,route}=campusRoutes();
 for(const point of [[-49,116],[-49,151]])assert(world.blocked(...point));
 route([-34,130],[-45.5,128],[-49,125],[-52,126],[-49,132],[-49,143]);
});

test('north canteen, warehouse and both student centre wings have separate clickable and walkable approaches',()=>{
 const {world,read,route}=campusRoutes();
 const plan=read('campus-plan');
 for(const id of ['5','7','74','75'])assert.equal(plan.buildingIds.filter(x=>x===id).length,1,id);
 for(const p of [[-351.2,-514.4],[-364.8,-272],[69.6,-42.4],[72.8,-17.6]])assert(world.blocked(...p));
 route([69.6,-53.7],[69.6,-48.4]);
 route([78.4,-7.6],[78.4,-11]);
 const path=route([75,-30.5],[63,-30.5]);
 assert(path.peak<2.5,JSON.stringify(path));
 route([-364.8,-254],[-364.8,-258]);
 for(const x of [-346.2,-356.2]){
  const start=[x,-484],top=[x,-492.5];
  const up=route(start,top);
  assert(Math.abs(up.eye.y-3.28)<.08);
  route(top,start);
 }
});
