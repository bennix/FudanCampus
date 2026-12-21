import {inClaimedPlanting} from './lib/claimed-area.mjs';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {Document,NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dequantize,prune,meshopt,getBounds} from '@gltf-transform/functions';
import {MeshoptDecoder,MeshoptEncoder} from 'meshoptimizer';
import {Vector3,Matrix4} from 'three';
import sharp from 'sharp';
const pub=new URL('./public/',import.meta.url),path=new URL('campus-lod.json',pub),lod=JSON.parse(fs.readFileSync(path));
const asset=JSON.parse(fs.readFileSync(new URL('campus-manifest.json',pub))).shared.find(a=>a.id==='05');
await Promise.all([MeshoptDecoder.ready,MeshoptEncoder.ready]);
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder});
const source=await io.read(new URL(asset.url,pub).pathname);await source.transform(dequantize());
const tiles=new Map();let crowns=0;
// Drop whole trees where the new street network or north housing replaces
// legacy planting. Process trunks first so each crown follows its own tree.
const plan=JSON.parse(fs.readFileSync(new URL('campus-plan.json',pub)));
const streets=plan.surface.filter(([type])=>type==='shoulder'||type==='statueWalk');
const plots=JSON.parse(fs.readFileSync(new URL('main-map.json',pub))).buildings;
function contains(ring,x,z){
 let inside=false;
 for(let i=0,j=ring.length-1;i<ring.length;j=i++){
  const [a,b]=ring[i],[c,d]=ring[j];
  if((b>z)!==(d>z)&&x<(c-a)*(z-b)/(d-b)+a)inside=!inside;
 }
 return inside;
}
const trunks=[],plantings=[];
const isCrown=n=>/Canopy/i.test(n.getName());
for(const node of [...source.getRoot().listNodes()].sort((a,b)=>Number(isCrown(a))-Number(isCrown(b)))){
 if(!node.getMesh()||(!isCrown(node)&&!/Tree bark/i.test(node.getName())))continue;
 const matrix=new Matrix4().fromArray(node.getWorldMatrix());
 for(const p of node.getMesh().listPrimitives()){
  const pos=p.getAttribute('POSITION').getArray(),idx=p.getIndices().getArray(),keys=new Map(),verts=[],parent=[],canonical=[];
  for(let i=0;i<pos.length;i+=3){const v=new Vector3(pos[i],pos[i+1],pos[i+2]).applyMatrix4(matrix),key=[v.x,v.y,v.z].map(x=>Math.round(x*10000)).join(',');let id=keys.get(key);if(id===undefined){id=verts.length;keys.set(key,id);verts.push(v);parent.push(id);}canonical.push(id);}
  const root=i=>{while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;};
  for(let i=0;i<idx.length;i+=3){const a=root(canonical[idx[i]]);parent[root(canonical[idx[i+1]])]=a;parent[root(canonical[idx[i+2]])]=a;}
  const parts=new Map();for(let i=0;i<verts.length;i++){const r=root(i),a=parts.get(r)??[];a.push(verts[i]);parts.set(r,a);}
  const removed=new Set(),ids=new Map();
  for(const [id,points] of parts){
   const lo=new Vector3(Infinity,Infinity,Infinity),hi=new Vector3(-Infinity,-Infinity,-Infinity);for(const v of points){lo.min(v);hi.max(v);}const center=lo.clone().add(hi).multiplyScalar(.5),radius=hi.clone().sub(lo).multiplyScalar(.5);
   const {x,z}=center;
   if(!isCrown(node)){
    const gateAxis=Math.abs(x+40)<9.5&&z< -12&&z> -74;
    const garden=x> -271&&x< -194&&z> -51&&z< -10;
    const museum=(x> -364&&x< -331&&z> -150&&z< -71)||(x> -304&&x< -277&&z> -95&&z< -54);
    const forecourt=(x>206&&x<250&&z> -268&&z< -202)||(Math.abs(x+40)<11&&z> -259&&z< -214);
    const studentCentre=x>58&&x<88&&z> -53&&z< -10;
    const clear=studentCentre||forecourt||gateAxis||garden||museum||z< -345||plots.some(b=>contains(b.ring,x,z))||streets.some(([,outer,...holes])=>contains(outer,x,z)&&!holes.some(h=>contains(h,x,z)));
    if(clear)removed.add(id);
    const plant=clear||inClaimedPlanting(x,z)?0:plantings.push([x,lo.y,z,0,hi.y,0x56783b]);
    ids.set(id,plant);
    trunks.push({x,z,clear,plant});
    continue;
   }
   const seed=crowns++;
   let nearest=Infinity,clear=false,plant=0;
   for(const trunk of trunks){
    const dist=(trunk.x-x)**2+(trunk.z-z)**2;
    if(dist<nearest){nearest=dist;clear=trunk.clear;plant=trunk.plant;}
   }
   if(clear)continue;
   if(plant)plantings[plant-1][4]=Math.max(plantings[plant-1][4],hi.y);
   const key=`${Math.floor(center.x/80)}_${Math.floor(center.z/80)}`,a=tiles.get(key)??[];a.push({plant,center,radius,color:p.getMaterial().getBaseColorFactor(),seed});tiles.set(key,a);
  }
  if(ids.size)p.setAttribute('_PLANT',source.createAccessor().setType('SCALAR')
    .setArray(Uint16Array.from(canonical,i=>ids.get(root(i))??0)).setBuffer(p.getAttribute('POSITION').getBuffer()));
  if(removed.size)p.getIndices().setArray(idx.filter(i=>!removed.has(root(canonical[i]))));
 }
 if(isCrown(node))node.dispose();
}
source.getRoot().listScenes()[0].setExtras({plantings});
await source.transform(prune(),meshopt({encoder:MeshoptEncoder,level:'medium',quantizePosition:16}));
const trunkBytes=await io.writeBinary(source),trunkUrl='models/lod/shared-05-trunks.glb';fs.writeFileSync(new URL(trunkUrl,pub),trunkBytes);
let trunkTriangles=0;for(const n of source.getRoot().listNodes())for(const p of n.getMesh()?.listPrimitives()??[])trunkTriangles+=p.getIndices().getCount()/3;
const trunkTier={url:trunkUrl,bytes:trunkBytes.length,revision:createHash('sha256').update(trunkBytes).digest('hex').slice(0,12),triangles:trunkTriangles};lod.assets.find(a=>a.id==='shared-05').tiers=[trunkTier,trunkTier,trunkTier];
let svg='<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128">';for(const [x,y,r]of [[22,32,-35],[47,22,20],[77,30,50],[101,50,30],[31,64,-50],[67,61,25],[92,83,60],[46,96,-20],[72,108,10]])svg+=`<ellipse cx="${x}" cy="${y}" rx="10" ry="20" transform="rotate(${r} ${x} ${y})" fill="white"/>`;svg+='</svg>';const png=await sharp(Buffer.from(svg)).png().toBuffer();
const previous=lod.assets;
const updated=new Map();
for(const [key,clusters]of tiles){
 const id='campus-tree-'+key,tiers=[];let bounds;
 for(const [level,count]of [['far',32],['middle',72],['near',128]]){
  const doc=new Document(),buffer=doc.createBuffer(),scene=doc.createScene();const texture=doc.createTexture('Leaf clusters').setImage(png).setMimeType('image/png');const material=doc.createMaterial('Natural campus foliage').setBaseColorTexture(texture).setAlphaMode('MASK').setAlphaCutoff(.45).setDoubleSided(true).setRoughnessFactor(1);
  const ps=[],ns=[],uv=[],cs=[],indices=[],ids=[];
  for(const c of clusters){let seed=c.seed+123;const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
   for(let i=0;i<count;i++){
    const z=rand()*2-1,a=rand()*Math.PI*2,rr=Math.sqrt(1-z*z),rad=.35+.65*Math.cbrt(rand());const center=new Vector3(Math.cos(a)*rr*c.radius.x*rad,z*c.radius.y*rad,Math.sin(a)*rr*c.radius.z*rad).add(c.center);
    const normal=new Vector3(rand()-.5,rand()*.75+.2,rand()-.5).normalize(),right=new Vector3().crossVectors(normal,new Vector3(0,0,1)).normalize(),up=new Vector3().crossVectors(normal,right).normalize();const size=(level==='far'?.92:level==='middle'?.72:.58)*(.8+rand()*.4),shade=.72+rand()*.55,base=ps.length/3;
    for(const [x,y,u,v]of [[-1,-1,0,0],[1,-1,1,0],[1,1,1,1],[-1,1,0,1]]){const point=center.clone().addScaledVector(right,x*size).addScaledVector(up,y*size);ids.push(c.plant);ps.push(...point.toArray());ns.push(...normal.toArray());uv.push(u,v);cs.push(...c.color.slice(0,3).map(v=>Math.min(1,v*shade)));}
    indices.push(base,base+1,base+2,base,base+2,base+3);
   }
  }
  const acc=(type,a)=>doc.createAccessor().setType(type).setArray(a).setBuffer(buffer);
  const prim=doc.createPrimitive().setAttribute('_PLANT',acc('SCALAR',new Uint16Array(ids))).setAttribute('POSITION',acc('VEC3',new Float32Array(ps))).setAttribute('NORMAL',acc('VEC3',new Float32Array(ns))).setAttribute('TEXCOORD_0',acc('VEC2',new Float32Array(uv))).setAttribute('COLOR_0',acc('VEC3',new Float32Array(cs))).setIndices(acc('SCALAR',new Uint32Array(indices))).setMaterial(material);
  scene.setExtras({crownIDs:[...new Set(clusters.map(c=>c.plant))]});
  scene.addChild(doc.createNode('Campus leaf canopy').setMesh(doc.createMesh().addPrimitive(prim)).setExtras({campusVegetation:true}));bounds=getBounds(scene);
  await doc.transform(meshopt({encoder:MeshoptEncoder,level:'medium',quantizePosition:16}));const bytes=await io.writeBinary(doc),url=`models/lod/${id}-${level}.glb`;fs.writeFileSync(new URL(url,pub),bytes);tiers.push({url,bytes:bytes.length,triangles:indices.length/3,revision:createHash('sha256').update(bytes).digest('hex').slice(0,12)});
 }
 updated.set(id,{id,sourceId:'shared-05',name:'校园树木 '+key,sourceRevision:asset.revision,position:asset.position??[0,0,0],rotation:asset.rotation??[0,0,0],bounds,nearDistance:80,mediumDistance:200,tiers});
}
// Preserve the existing order to keep unrelated downloads and collisions stable.
lod.assets=previous.filter(a=>!a.id.startsWith('campus-tree-')||updated.has(a.id))
 .map(a=>updated.get(a.id)??a);
for(const a of updated.values())if(!previous.some(b=>a.id===b.id))lod.assets.push(a);
fs.writeFileSync(path,JSON.stringify(lod,null,2)+'\n');console.log('CAMPUS_TREES',crowns,tiles.size);
