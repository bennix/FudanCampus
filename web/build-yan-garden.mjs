import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {BufferGeometry,Float32BufferAttribute,Vector3} from 'three';
import {MeshoptSimplifier as mesh} from 'meshoptimizer';

// Film geometry in campus space. Keep the path, opening and deck at full
// precision even in the far tier, which also supplies the walking mesh.
const parts=JSON.parse(gunzipSync(fs.readFileSync(new URL('./yan-garden.json.gz',import.meta.url))));
const colors={
  stucco:0xe0ddce,studyGlass:0x324d52,sill:0xb4ab99,joinery:0x624739,
  brass:0xbf9653,interior:0x17252b,inscription:0xf8cd7e,rail:0x51443b,
  arch:0xaba798,trim:0x9e9888,lettering:0xe9dbab,tiles:0x454842,
  vine:0x596036,wall:0xebe9df,path:0xc3b39c,foliage:0x527336,tablet:0x636959,
  shore:0x797969,deck:0x685950,pollen:0xe4ac35,petal:0xef9bad,
  stem:0x64834a,pads:0x528049,taihu:0x989c91,
};
const omittedFar=new Set(['vine','pollen','inscription','brass','foliage','interior']);
const smooth=new Set(['foliage','taihu','shore','pads','petal','stem','vine','pollen']);
const reduced=new Set([...smooth,'lettering','inscription','tiles','rail','arch']);
reduced.delete('stem');
reduced.delete('pads');
await mesh.ready;

// The film export contains 26 individual sloped boards. Chamfer the two
// exposed long edges by 5 mm while preserving the walking surface.
function plank(face,p){
  const [a,b,c,d]=Array.from({length:4},(_,i)=>new Vector3().fromArray(p,i*3));
  const e=.005, inset=e/b.distanceTo(c);
  const near=[a,b.clone().setY(b.y-e),b.clone().lerp(c,inset),c.clone().lerp(b,inset),c.clone().setY(c.y-e),d];
  const far=near.map(v=>v.clone().setZ(p[14]));
  const color=[0x65574d,0x695c52,0x605248,0x706155][Math.abs(Math.round(a.x/.31))%4];
  for(let i=0;i<6;i++){
    const j=(i+1)%6;
    face('yan_deck',color,near[i],far[i],far[j],near[j]);
  }
  for(let i=1;i<5;i++){
    face('yan_deck',color,near[0],near[i],near[i+1]);
    face('yan_deck',color,far[0],far[i+1],far[i]);
  }
}

// Each blade and its corresponding petiole are separate parts in the export.
// Use the centre of the top ring as the origin for the radial veins.
const hubs=parts.filter(([k])=>k==='stem').map(([,coords])=>{
  const points=Array.from({length:coords.length/3},(_,i)=>new Vector3().fromArray(coords,i*3).multiplyScalar(.0001));
  const top=Math.max(...points.map(v=>v.y));
  const ring=points.filter(v=>v.y>top-.002);
  return ring.reduce((sum,v)=>sum.add(v),new Vector3()).divideScalar(ring.length);
});

export function addGarden(tier,face,batches){
  let leaf=0;
  for(const [key,coords,raw] of parts){
    if(!tier&&omittedFar.has(key))continue;
    const p=Float32Array.from(coords,x=>x/10000);
    if(key==='deck'){
      plank(face,p);
      continue;
    }
    let ix=new Uint32Array(raw);
    if(tier<2&&reduced.has(key)&&ix.length>120){
      const target=Math.max(12,Math.round(ix.length/3*(tier?.40:.12)))*3;
      const [next]=mesh.simplify(ix,p,3,target,tier?.035:.075,['Permissive']);
      if(next.length>=target*.7)ix=next;
    }
    const name='yan_'+key;
    const color=colors[key];
    if(!smooth.has(key)){
      const point=j=>new Vector3().fromArray(p,ix[j]*3);
      for(let j=0;j<ix.length;j+=3)face(name,color,point(j),point(j+1),point(j+2));
      continue;
    }
    // Smooth curved shapes without rounding off the architectural boundaries.
    const geo=new BufferGeometry();
    geo.setAttribute('position',new Float32BufferAttribute(p,3));
    geo.setIndex(Array.from(ix));geo.computeVertexNormals();
    const normals=geo.getAttribute('normal').array;
    if(!batches.has(name))batches.set(name,{position:[],color:[],normal:[],indices:[]});
    const batch=batches.get(name);
    const hub=key==='pads'?hubs[leaf++]:null;
    const offset=batch.position.length/3;
    for(let i=0;i<p.length;i+=3){
      const x=p[i],y=p[i+1],z=p[i+2];
      let tone=.91+.10*Math.sin(x*19+z*11)+.05*Math.sin(y*34+z*4);
      if(key==='shore'||key==='taihu')tone*=.6+.39*Math.min(1,Math.max(0,y*2.6))+.11*normals[i+1];
      if(key==='petal')tone=.9+.17*Math.sin(y*14-2);
      if(hub){
        const dx=x-hub.x,dz=z-hub.z;
        (batch.uv??=[]).push(.5+dx,.5+dz);
        tone=.84+.12*Math.sin(hub.x*73)+.19*Math.min(1,Math.hypot(dx,dz)*6);
      }
      batch.position.push(x,y,z);
      batch.normal.push(normals[i],normals[i+1],normals[i+2]);
      for(const shift of [16,8,0]){
        const v=(((color>>shift)&255)/255)*tone;
        batch.color.push(Math.min(255,Math.round(255*((v+.055)/1.055)**2.4)));
      }
    }
    for(const id of ix)batch.indices.push(offset+id);
  }
}

export function gardenMaterial(group,m){
  const key=group.slice(4);
  m.setDoubleSided(true);
  if(key==='studyGlass')m.setRoughnessFactor(.21).setMetallicFactor(.27).setAlphaMode('BLEND').setBaseColorFactor([1,1,1,.84]);
  if(['brass','inscription'].includes(key))m.setMetallicFactor(.62).setRoughnessFactor(.34);
  if(key==='rail'||key==='deck')m.setRoughnessFactor(key==='rail'?.56:.78);
}
