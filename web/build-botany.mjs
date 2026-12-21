// Reusable, opaque geometry. Dimensions below are metres for a 10 m tree,
// or a 2 m shrub. Every leaf begins on a twig and folds along its midrib.
import fs from 'node:fs';
import {Document,NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {meshopt,weld} from '@gltf-transform/functions';
import {MeshoptEncoder} from 'meshoptimizer';
import {Vector3,Color} from 'three';

await MeshoptEncoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder});
const doc=new Document(),buffer=doc.createBuffer(),scene=doc.createScene('Campus planting');
const v=(x,y,z)=>new Vector3(x,y,z);
const polar=(a,r,h)=>v(Math.cos(a)*r,h,Math.sin(a)*r);
const up=v(0,1,0);
const bark=new Color(0x675646);
const palette=[0x46602f,0x607836,0x6f873c,0x819947,0x90a955].map(c=>new Color(c));

function plant(name,shrub,detail,seed){
 const random=()=>(seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296;
 const positions=[],normals=[],colors=[],indices=[];
 function vertex(p,n,col,brightness){
  positions.push(p.x,p.y,p.z);
  normals.push(n.x,n.y,n.z);
  for(const c of col)colors.push(Math.min(255,Math.round(c*brightness*255)));
  return positions.length/3-1;
 }
 function stem(path,radii,sides){
  const axis=path.at(-1).clone().sub(path[0]).cross(v(1,0,0)).normalize();
  for(let i=0;i<path.length;i++){
   const dir=path[Math.min(i+1,path.length-1)].clone().sub(path[Math.max(0,i-1)]).normalize();
   const other=dir.clone().cross(axis).normalize();
   axis.crossVectors(other,dir).normalize();
   const first=positions.length/3;
   for(let j=0;j<sides;j++){
    const a=j*2*Math.PI/sides;
    const n=axis.clone().multiplyScalar(Math.cos(a)).addScaledVector(other,Math.sin(a));
    const radius=radii[i]*(1+.095*Math.sin(j*26.7+i*.45));
    vertex(path[i].clone().addScaledVector(n,radius),n,bark,.85+.25*Math.sin(j*1.65));
    if(sides>4&&j>1&&i===0)indices.push(first,first+j,first+j-1);
    if(sides>4&&j>1&&i===path.length-1)indices.push(first,first+j-1,first+j);
    if(i){
     const a=first+j,b=first+(j+1)%sides;
     indices.push(a-sides,b-sides,b,b,a,a-sides);
    }
   }
  }
 }
 const unit=shrub?.22:1;
 function leaf(root,a,length,tilt,color,brightness){
  const dir=polar(a,length,length*tilt),side=polar(a+Math.PI/2,length*(.27+.14*random()),0);
  const tip=root.clone().add(dir);
  const normal=up.clone().addScaledVector(dir,-tilt/length).normalize();
  const base=vertex(root,normal,color,brightness*.63);
  const mid=root.clone().lerp(tip,.5);
  mid.y+=.13*length;
  const ridge=vertex(mid,normal,color,brightness*1.19);
  tip.y-=.15*length;
  const end=vertex(tip,normal,color,brightness*1.04);
  for(const sign of [-1,1]){
   const n=normal.clone().addScaledVector(side,sign*.84/length).normalize();
   // Taper the edges toward the petiole and the fine drooping tip.
   const offsets=detail?[[.11,.52],[.34,1],[.63,.91],[.84,.51]]:[[.28,.87],[.64,.89]];
   let prev=base;
   for(const [t,w] of offsets){
    const pt=root.clone().lerp(tip,t).addScaledVector(side,w*sign);
    pt.y+=length*Math.sin(Math.PI*t)*(.13+.045*sign);
    const edge=vertex(pt,n,color,brightness*(.78+.27*t));
    indices.push(...(sign>0?[prev,edge,ridge]:[prev,ridge,edge]));
    prev=edge;
   }
   indices.push(...(sign>0?[prev,end,ridge]:[prev,ridge,end]));
  }
 }
 if(name==='bed'||name==='bush'){
  // A ring of cupped petals with folded basal leaves on each flower stem.
  for(let i=0;i<(name==='bed'?4:13);i++){
   const a=i*2.4;
   const from=polar(a,.11*random(),0),bud=polar(a,.22+.53*random(),1.08+.66*random());
   stem([from,bud],[.038,.017],3);
   for(let j=0;j<6;j++)
    leaf(from.clone().lerp(bud,.09+j*.145),a+j*2.4,.44+.13*random(),.67+random()*.68,palette[j%4],.87);
   if(name!=='bed')continue;
   for(let j=0;j<6;j++){
    const angle=j*2.4,outer=j%2,red=new Color([0xc0321a,0xf26124,0xd72917,0xf78327][i]);
    const start=vertex(bud,up,red,.46);
    let prev=start;
    for(const [height,width,r] of [[.11,.11,.14],[.25,.13,.17],[.34,.069,.14]]){
     const n=polar(angle,1,.2);
     const centre=bud.clone().add(polar(angle,r+.027*outer,height-.043*outer));
     const side=polar(angle+Math.PI/2,width,0);
     const a=vertex(centre.clone().sub(side),n,red,.68+height*1.56);
     const b=vertex(centre.add(side),n,red,.76+height*1.4);
     if(prev===start)indices.push(start,a,b);
     else indices.push(prev,a,b,prev,b,prev+1);
     prev=a;
    }
   }
  }
 }else{
 const origin=v(0,-.11,0),fork=v(.1,shrub?.24:3.05,-.11);
 if(!shrub){
  stem([origin,v(.012,.34,0),v(-.044,1.09,.04),v(.064,2.18,-.03),fork],[.42,.31,.26,.227,.204],detail?14:9);
  for(let i=0;i<7;i++){
   const a=i*2.4;
   stem([polar(a,.15,.77),polar(a,.29,.25),polar(a,.63,-.05)],[.088,.127,.04],6);
  }
 }else stem([origin,fork],[.065,.054],5);
 // The same seed and scaffold are used at both distances.
 const shoots=[],arms=[];
 if(!shrub){
  for(let i=0;i<4;i++){
   const a=i*2.4+.3*random();
   const start=fork.clone().lerp(v(.064,2.18,-.03),i===3?0:.63*random());
   const elbow=start.clone().add(polar(a,.37+random()*.42,.68+i*.21));
   const end=elbow.clone().add(polar(a+.38,.38+random()*.56,.94+i*.22));
   stem([start,elbow,end],[.164,.13,.085],detail?9:6);
   arms.push([a,elbow,end]);
  }
 }
 for(let i=0;i<(shrub?8:11);i++){
  const arm=arms[i%4];
  const a=shrub?i*2.399+.41*random():arm[0]+(i%3-1)*.89+.32*random();
  const level=i/(shrub?8:11);
  const start=shrub?fork:i<4?arm[2]:arm[1].clone().lerp(arm[2],random());
  const top=polar(a,unit*(3.5-2.4*level+.64*random()),unit*((shrub?3.2:4.38)+3.8*level+.97*random()));
  const bend=start.clone().lerp(top,.43).add(polar(a+1.2,unit*.53,unit*.21));
  const joint=bend.clone().lerp(top,.51).add(polar(a-.8,unit*.21,unit*.17));
  stem([start,bend,joint,top],[.091,.076,.056,.028].map(r=>r*unit),detail?8:5);
  for(let j=0;j<(shrub?4:7);j++){
   const base=j===0?top:joint.clone().lerp(j%2?bend:top,random());
   const angle=a+j*2.4+random()*.52;
   const crown=base.clone().add(polar(angle,unit*(.74+random()*.75),unit*(.34+random()*1.29)));
   const elbow=base.clone().lerp(crown,.55).add(polar(angle+1.3,.17*unit,.27*unit));
   stem([base,elbow,crown],[.052*unit,.036*unit,.015*unit],detail?6:4);
   for(let k=0;k<(shrub?3:7);k++){
    const p=k===0?crown:crown.clone().lerp(elbow,random());
    const b=angle+k*2.4+random()*.51;
    const tip=p.clone().add(polar(b,unit*(.48+random()*.58),unit*(random()*1.34-.48)));
    shoots.push([p,tip,b]);
   }
  }
 }
 const distant=name==='treeFar';
 for(const [p,tip,a] of shoots){
  stem([p,tip],[.022*unit,.007*unit],detail?4:3);
  const count=distant?1:detail?(shrub?3:5):2;
  const tint=Math.floor(random()*3);
  for(let i=0;i<count;i++){
   const from=i?tip.clone().lerp(p,random()*.91):tip;
   const b=a+i*2.4+random()*.87;
   const end=from.clone().add(polar(b,unit*(.34+random()*.4),unit*(random()*.84-.24)));
   stem([from,end],[.009*unit,.003*unit],3);
   const quantity=distant?3:detail?8:4;
   for(let j=0;j<quantity;j++){
    const root=from.clone().lerp(end,(j+1)/quantity);
    const col=palette[tint+Math.floor(random()*3)];
    const length=unit*(distant?.43:detail?.161:.307)*(.76+random()*.74)*(shrub?1.37:1);
    leaf(root,b+(j%2?1:-1)*(.34+random()*1.4),length,random()*1.42-.82,col,
     (.63+.46*random())*(.46+.58*Math.min(root.y/(unit*9),1)));
   }
  }
 }
 }
 const acc=(type,values)=>doc.createAccessor().setType(type).setArray(values).setBuffer(buffer);
 const primitive=doc.createPrimitive()
  .setMaterial(doc.createMaterial(name).setDoubleSided(true).setMetallicFactor(0).setRoughnessFactor(.84))
  .setAttribute('POSITION',acc('VEC3',new Float32Array(positions)))
  .setAttribute('NORMAL',acc('VEC3',new Float32Array(normals)))
  .setAttribute('COLOR_0',acc('VEC3',new Uint8Array(colors)).setNormalized(true))
  .setIndices(acc('SCALAR',new Uint32Array(indices)));
 scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(primitive)));
 console.log(name,indices.length/3,'triangles');
}
plant('treeFar',false,false,217);
plant('bed',true,false,145);
plant('bush',true,false,331);
for(const detail of [false,true]){
 plant('tree'+Number(detail),false,detail,217);
 plant('shrub'+Number(detail),true,detail,822);
}
await doc.transform(weld(),meshopt({encoder:MeshoptEncoder,level:'medium',quantizePosition:16}));
const bytes=await io.writeBinary(doc);
fs.writeFileSync(new URL('./lib/botany.glb',import.meta.url),bytes);
console.log('Botany',bytes.length,'bytes');
