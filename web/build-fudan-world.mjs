import {mainGate} from './build-main-gate.mjs';
import {addGarden,gardenMaterial} from './build-yan-garden.mjs';
import {fifthStairs} from './lib/fifth-stairs.mjs';
import {fifthFlights} from './build-fifth-stairs.mjs';
import {canteen,warehouse} from './build-north-services.mjs';
import {activityCentre,southWing} from './build-student-centre.mjs';
import {danyuan,scienceCourt} from './build-main-axis.mjs';
import {libraryFront} from './build-library-front.mjs';
// Procedural exterior models on the south-map.json ODbL footprints. X east, Z south.
import {historicDistrict} from './build-historic.mjs';
import fs from 'node:fs';
import sharp from 'sharp';
import {createHash} from 'node:crypto';
import {Document,NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {getBounds,meshopt,weld} from '@gltf-transform/functions';
import {MeshoptEncoder} from 'meshoptimizer';
import {Color,ShapeUtils,Vector2,Vector3} from 'three';

const pub=new URL('./public/',import.meta.url);
const read=file=>JSON.parse(fs.readFileSync(new URL(file,pub)));
const north=read('north-map.json'),plan=read('campus-plan.json');
const map=read('south-map.json'),lod=read('campus-lod.json'),manifest=read('campus-manifest.json'),labels=read('buildings.json');
await MeshoptEncoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder});
const brick=0xa5523e, cream=0xede4cd, stone=0xc6bca7, pale=0xf5f2e6, roof=0x888780,
      iron=0x44545a, glass=0x426276, blue=0x7393a3, gold=0xbd8c54, wood=0x944c2b;
const colorCache=new Map();
const v=(x,y,z)=>new Vector3(x,y,z);
const at=([x,z],y)=>v(x,y,z);
const mean=ring=>ring.reduce(([x,z],[a,b])=>[x+a/ring.length,z+b/ring.length],[0,0]);
let tier,doc,scene,buffer,batches;
let plantings=[],plantID=0;
function plant(x,y,z,r,h,color,kind){
 const row=[x,y,z,r,h,color].map(n=>Math.round(n*1000)/1000);
 if(kind)row.push(kind);
 return plantings.push(row);
}

// Batch by collision role, not by individual window or trim.
function face(group,color,...pts){
 if(!batches.has(group))batches.set(group,{position:[],normal:[],color:[],indices:[]});
 const b=batches.get(group),i=b.position.length/3;
 const n=pts[1].clone().sub(pts[0]).cross(pts[2].clone().sub(pts[0])).normalize();
 if(!n.lengthSq())return;
 if(!colorCache.has(color))colorCache.set(color,new Color(color).toArray().map(x=>Math.round(x*255)));
 for(const p of pts){
  if(['Canopy','Trunk','Tree bark','flower'].includes(group))(b.plants??=[]).push(plantID);
  b.position.push(p.x,p.y,p.z);b.normal.push(n.x,n.y,n.z);b.color.push(...colorCache.get(color));
 }
 b.indices.push(i,i+1,i+2);
 if(pts.length===4)b.indices.push(i,i+2,i+3);
}
function slab(group,color,ring,y,holes=[]){
 const points=[ring,...holes].flat();
 const vec=r=>r.map(([x,z])=>new Vector2(x,z));
 for(const [a,b,c] of ShapeUtils.triangulateShape(vec(ring),holes.map(vec)))
  face(group,color,at(points[c],y),at(points[b],y),at(points[a],y));
}
// Local x follows the facade from left to right, z points out.
function frame([x,z],angle=0){
 const c=Math.cos(angle),s=Math.sin(angle);
 return (u,y,w=0)=>v(x+c*u-s*w,y,z+s*u+c*w);
}
function box(group,color,f,x,y,z,w,h,d){
 const a=w/2,b=h/2,c=d/2;
 const corners=Y=>[f(x-a,Y,z-c),f(x-a,Y,z+c),f(x+a,Y,z+c),f(x+a,Y,z-c)];
 const lo=corners(y-b),hi=corners(y+b);
 face(group,color,...hi);face(group,color,...lo.slice().reverse());
 for(let i=0;i<4;i++){
  const j=(i+1)%4;
  face(group,color,lo[i],lo[j],hi[j],hi[i]);
 }
}
function beam(group,color,a,b,w){
 const axis=b.clone().sub(a).normalize();
 const u=axis.clone().cross(Math.abs(axis.y)>.95?v(1,0,0):v(0,1,0)).normalize().multiplyScalar(w/2);
 const l=axis.clone().cross(u);
 const ring=p=>[u,l,u.clone().negate(),l.clone().negate()].map(r=>p.clone().add(r));
 const start=ring(a),end=ring(b);
 for(let i=0;i<4;i++){
  const j=(i+1)%4;
  face(group,color,start[i],start[j],end[j],end[i]);
 }
}
function edges(ring){
 return ring.map(([x,z],i)=>{
  const [x2,z2]=ring[(i+1)%ring.length],w=Math.hypot(x-x2,z-z2);
  return {f:frame([(x+x2)/2,(z+z2)/2],Math.atan2(z-z2,x-x2)),w,south:(x-x2)/w};
 });
}
function shell(id,ring,base,top,wall,cap=roof){
 slab(id,cap,ring,top);
 for(const {f,w} of edges(ring))face(id,wall,f(-w/2,base),f(w/2,base),f(w/2,top),f(-w/2,top));
}
function pane(f,x,y,z,w,h,color){
 face('glass',color,f(x-w/2,y-h/2,z),f(x+w/2,y-h/2,z),f(x+w/2,y+h/2,z),f(x-w/2,y+h/2,z));
}
function portal(f,width,trim,front=0){
 const w=Math.min(width-.6,7);
 box('trim',trim,f,0,2.83,front+.8,w,.22,1.85);
 for(const x of [-1,1]){
  box('posts',trim,f,x*(w/2-.21),1.37,front+1.45,.28,2.76,.28);
  pane(f,x*w*.18,1.3,.13,w*.35,2.55,glass);
 }
 if(tier===2)for(const x of [-.36,0,.36])box('trim',iron,f,x*w,1.32,.16,.08,2.6,.08);
}
const levels={'文科楼':13,'第五教学楼':4,'第六教学楼':5,'美国研究中心':4,'复旦南区食堂':3,
 '南区学生活动中心28#':3,'南区学生活动中心29#':3,'南区浴室':2,'文科图书馆':4,'泛海楼':6};
function halls({id,name,ring,dorm}){
 const fifth=name==='第五教学楼',sixth=name==='第六教学楼',tower=name==='文科楼',dining=name==='复旦南区食堂';
 const america=name==='美国研究中心',teaching=fifth||sixth;
 const wall=id==='1'?0xc7c6b9:name==='文科图书馆'?0xbd8b65:fifth||america||dining?brick:tower?0xc4ae91:dorm?[0xdacbb4,0xc5b59e,0xd4bca4][Number(id.slice(-1))%3]:cream;
 const count=levels[name]??(name.startsWith('南侧未命名')?(Math.max(...edges(ring).map(e=>e.w))>26?5:3):id==='1'?23:id==='2'?2:id==='6N'?3:id.startsWith('N')?7:dorm?6:5),floor=dorm?2.65:dining?3.85:3.15;
 const baseFloors=tower?3:dining?2:count;
 const centreZ=mean(ring)[1];
 const entry=edges(ring).sort((a,b)=>b.w*(1+b.south*.65)-a.w*(1+a.south*.65))[0];
 function block(shape,start,end,paint){
  shell(id,shape,start?start*floor:-.12,end*floor,paint);
  for(const {f,w,south} of edges(shape)){
   if(w<1.35)continue;
   // Six has flush window walls on the ends of its two north wings.
   // Only the recessed frontage between them carries an external gallery.
   const gallery=w>8&&((fifth&&south>.75)||(sixth&&south<-.75&&f(0,0).z>centreZ));
   const stairs=gallery&&fifth&&f(fifthStairs.offset,0).distanceTo(at(fifthStairs.origin,0))<.05;
   const bays=Math.max(1,Math.round(w/(dorm?2.65:3.15))),step=w/bays;
   const curtain=paint===glass||america&&w<8;
   const entrance=!start&&f(0,0).distanceTo(entry.f(0,0))<.01;
   for(let i=start;i<end;i++){
    const y=i*floor+floor*.52;
    if(gallery){
     box('trim',pale,f,0,i*floor+.04,.76,w,.19,1.65);
     if(i){
      const {offset,halfRun,landing,deck,rail}=fifthStairs;
      const right=offset-halfRun;
      const spans=stairs?[[-w/2,right-landing],[right,w/2]]:[[-w/2,w/2]];
      for(const [a,b] of spans){
       const top=fifth?deck+rail:1;
       box('trim',fifth?0xebe8dc:cream,f,(a+b)/2,i*floor+(top+.1)/2,1.48,b-a,top-.1,.14);
       if(fifth)box('trim',0x787973,f,(a+b)/2,i*floor+top+.022,1.48,b-a,.044,.17);
      }
     }
     // No free-standing uprights above the last supported gallery deck.
     if(i<end-1)for(let k=0;k<=bays;k++)
      box('posts',fifth?brick:cream,f,(k-bays/2)*step,(i+.5)*floor,1.32,.22,floor,.23);
    }
    if(!tier){
     pane(f,0,y,.04,w*.91,floor*.46,glass);continue;
    }
    if(!dorm||i===end-1)box('trim',pale,f,0,(i+1)*floor-.03,.08,w,.15,.21);
    for(let k=0;k<bays;k++){
     const x=(k+.5-bays/2)*step;
     if(!i&&entrance&&Math.abs(x)<Math.min(w/2,3.7))continue;
     const width=step*(curtain?.96:teaching||tower?.83:.66),h=floor*(curtain?.85:.55);
     pane(f,x,y,.045,width,h,(k+i)%4===1?blue:glass);
     if(tier===2){
      pane(f,x,y,.062,.055,h,stone);
      pane(f,x,y+h*.22,.065,width,.055,iron);
      box('trim',pale,f,x,y-h/2,.105,width+.16,.105,.23);
      if(dorm&&south>.7&&k%2===0)box('trim',stone,f,x+width/2+.23,y-.26,.22,.57,.47,.47);
     }
    }
   }
   if(entrance&&w>4)portal(f,w,dorm?iron:pale,gallery?1.5:0);
  }
 }
 block(ring,0,baseFloors,wall);
 if(name==='文科图书馆'){
  const f=frame([36.6,96.65],-.019);
  for(const side of [-1,1])for(let i=0;i<4;i++)box('posts',cream,f,side*(5.35+i*.8),6.34,.62,.36,12.72,1.34);
  box('trim',stone,f,0,3.82,1.07,17.9,.48,2.35);
 }
 if(id==='1'){
  for(let i=1;i<count;i++)box('trim',cream,entry.f,0,i*floor,.34,entry.w,.18,.8);
 }
 if(id.startsWith('N')&&tier&&entry.w>8){
  for(let i=1;i<count;i++){
   box('trim',stone,entry.f,0,i*floor,.41,entry.w*.82,.16,.86);
   box('trim',cream,entry.f,0,i*floor+.46,.8,entry.w*.82,.63,.1);
  }
 }
 if(tower)block([[-60,83],[-26.5,81.7],[-26.3,88],[-59.8,89.3]],3,13,wall);
 if(dining)block(ring.map(([x,z])=>[-432+(x+432)*.82,291+(z-291)*.82]),2,3,glass);
 if(tier&&entry.w>9&&!tower&&!sixth)box('trim',stone,entry.f,0,count*floor+.78,-3.4,4.8,1.56,3.8);
 if(fifth)fifthFlights({frame,box,face});
 return count*floor+2;
}
function link({ring}){
 for(const y of [3.15,6.3,9.45]){
  shell('bridge',ring,y-.22,y,cream,pale);
  slab('bridge underside',stone,ring,y-.22);
  for(const {f,w} of edges(ring)){
   if(w<4)continue;
   box('bridge',brick,f,0,y+.4,0,w,.8,.15);
   if(tier)box('bridge',iron,f,0,y+1,0,w,.065,.06);
  }
 }
 for(const p of [[-64.5,96.6],[-64.2,105.2],[-56.7,102.5],[-57,96.4]])
  box('posts',cream,frame(p),0,4.72,0,.52,9.45,.52);
 return 10.5;
}
function sports({id,ring,name}){
 const arena=name==='正大体育馆',h=arena?11.8:8.9;
 shell(id,ring,-.12,h,arena?iron:0x427779,stone);
 for(const {f,w} of edges(ring)){
  const floors=arena?3:2,bays=Math.round(w/3.3);
  for(let i=0;i<floors;i++){
   const y=h/floors*(i+.5);
   box('trim',pale,f,0,(i+1)*h/floors-.12,.22,w,.32,.54);
   for(let j=0;j<bays;j++){
    const x=w*((j+.5)/bays-.5);
    pane(f,x,y,.06,w/bays-.12,arena?3.08:i?1.43:2.9,(i+j)%3?glass:blue);
    if(tier)box('trim',stone,f,x,y,.16,.09,3.45,.12);
   }
  }
  if(tier&&arena)for(let k=0;k<6;k++)box('trim',iron,f,0,h-.6-k*.21,.3,w,.12,.35);
 }
 if(arena){
  // Tensioned membrane in concentric rings up to the crown. A separate arch spans the roof.
  const f=frame([-158,316.4],-.286);
  const point=([x,z],r)=>v(-158+(x+158)*r,h+8*(1-r*r),316.4+(z-316.4)*r);
  const n=tier?12:5;
  for(let j=0;j<ring.length;j++){
   const a=ring[j],b=ring[(j+1)%ring.length];
   for(let k=0;k<n;k++){
    const r=k/n,R=(k+1)/n;
    face('membrane',j%2?pale:0xe2e5df,point(a,r),point(b,R),point(a,R));
    if(k)face('membrane',j%2?pale:0xe2e5df,point(a,r),point(b,r),point(b,R));
    if(tier)beam('ribs',stone,point(a,r),point(a,R),.25);
   }
  }
  const arch=z=>f(0,h+15.2*(1-(z/36)**2),z);
  for(let z=-36;z<36;z+=2){
   beam('ribs',pale,arch(z),arch(z+2),1.23);
   if(z%4===0&&z>-36)beam('ribs',iron,arch(z),f(0,h+7*(1-(z/36)**2),z),.115);
  }
  const west=edges(ring).sort((a,b)=>a.f(0,0,1).x-a.f(0,0).x-b.f(0,0,1).x+b.f(0,0).x)[0];
  portal(west.f,west.w,pale);
  return 27;
 }
 const f=frame([-256.3,314.3],.355),w=25*map.scale,d=50*map.scale;
 box('pool',0x299dbb,f,0,h+.085,0,w,.14,d);
 for(let j=0;j<=8;j++){
  const x=w*(j/8-.5);
  box('pool',j===0||j===8?pale:0xf5ca58,f,x,h+.19,0,.085,.09,d);
  if(!j)continue;
  box('pool',0x14536e,f,x-w/16,h+.16,0,.105,.025,d-2);
  for(const s of [-1,1])box('pool',pale,f,x-w/16,h+.4,s*(d/2+.4),.62,.7,.65);
 }
 for(let j=0;j<6;j++)box('stands',j%2?pale:0x55849a,f,w/2+2+j*.75,h+(j+1)*.22,0,.76,(j+1)*.44,23);
 for(const {f,w} of edges(ring))box('stands',pale,f,0,h+.43,0,w,.88,.22);
 return h+3;
}
function bookstore({id,ring}){
 const f=frame([15,112.5],Math.PI/2);
 shell(id,ring,-.1,6.8,wood,iron);
 for(const {f,w} of edges(ring)){
  box('trim',iron,f,0,3.22,.27,w,.31,.7);
  box('trim',iron,f,0,6.78,.27,w,.21,.74);
  const n=Math.round(w/1.6);
  for(let j=0;j<n;j++){
   const x=w*((j+.5)/n-.5);
   pane(f,x,4.97,.05,w/n-.17,2.68,glass);
   pane(f,x,1.57,.05,w/n-.11,2.68,iron);
   box('trim',wood,f,x-w/(2*n),4.9,.17,.11,3.55,.35);
  }
 }
 // Recessed shopfront, serving counter, display shelves and stools.
 box('posts',wood,f,-3,.55,.48,7.2,1.09,.84);
 box('trim',gold,f,-3,1.12,.52,7.5,.14,1.17);
 box('trim',iron,f,-3,2.73,.53,7.5,.11,1.24);
 if(tier)for(let i=0;i<3;i++){
  box('trim',gold,f,-3,1.33+i*.45,.13,6.8,.055,.18);
  for(let j=0;j<40;j++)box('trim',[stone,cream,wood,blue][(j+2*i)%4],f,j*.163-6.2,1.52+i*.45,.15,.13,.24+j%3*.04,.11);
 }
 for(let j=0;j<4;j++){
  box('posts',iron,f,-5.4+j*1.62,.38,1.6,.16,.75,.16);
  box('posts',gold,f,-5.4+j*1.62,.78,1.6,.48,.13,.48);
 }
 portal((x,y,z=0)=>f(x+5,y,z),5,iron);
 return 7;
}
// Crossed, alpha-cut leaf sprays. The same branching pattern survives LOD swaps.
let seed=723;
const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
let leaves='';
for(let i=0;i<46;i++){
 const a=i*2.4,r=Math.sqrt(random())*101,cx=128+r*Math.cos(a),cy=128+r*Math.sin(a);
 for(let j=0;j<38;j++){
  const x=cx+random()*44-22,y=cy+random()*44-22,shade=72+random()*28;
  leaves+='<ellipse cx="'+x+'" cy="'+y+'" rx="6" ry="2.8" transform="rotate('+random()*180+' '+x+' '+y+')" fill="rgb('+shade+'%,'+shade+'%,'+shade+'%)"/>';
 }
}
const leafTexture=await sharp(Buffer.from('<svg width="256" height="256" xmlns="http://www.w3.org/2000/svg">'+leaves+'</svg>')).png({palette:true}).toBuffer();
function tuft(p,r,h,color,count){
 const parent=plantID;
 if(!parent)plantID=plant(p.x,p.y-h*.87,p.z,r,h,color);
 for(let j=0;j<count;j++){
  const a=j*2.4+p.x,dx=v(Math.cos(a),0,Math.sin(a)).multiplyScalar(r);
  const dy=v(-Math.sin(a)*.47,j%3===0?.38:1,Math.cos(a)*.47).multiplyScalar(h);
  const corners=[[-1,1],[1,1],[1,-1],[-1,-1]].map(([x,y])=>p.clone().addScaledVector(dx,x).addScaledVector(dy,y));
  face('Canopy',color,...corners);
 }
 plantID=parent;
}
function tree([x,z,h],i){
 const f=frame([x,z]),c=i%8;
 const tint=[0x426b3f,0x709143,0x547c34,0x68854b,0x759537,0x365f38,0x568245,0x896439][c];
 plantID=plant(x,-.045,z,0,h,tint);
 box('Trunk',0x69533b,f,0,h*.25-.06,0,h*.048,h*.53,h*.048);
 const slim=c===6;
 for(let j=0;j<(tier===2?10:tier?7:5);j++){
  const a=j*2.4+i*1.7,r=slim?h*.052:h*(j%5===0?.02:.2);
  const p=f(Math.sin(a)*r,h*(slim?.45+(j%5)*.12:j%5===0?.82:.56+Math.sin(j*8)*.086),Math.cos(a)*r);
  if(tier&&j<5)beam('Tree bark',0x5f4937,f(0,h*.33),p,h*.029);
  tuft(p,h*(slim?.17:.268),h*.237,tint,tier===2?4:3);
 }
 plantID=0;
}
// Plane trees have a high fork and a spreading crown over both lanes.
function planeTree([x,z,h],i,avenue=true){
 const f=frame([x,z]),bark=0x66503f;
 const wood=(a,b,r,s,color=bark)=>{
  const axis=b.clone().sub(a).normalize();
  const u=axis.clone().cross(v(1,0,0)).normalize(),w=axis.clone().cross(u);
  const sides=tier===2?8:5;
  function point(p,r,j){
   const angle=2*Math.PI*j/sides;
   return p.clone().addScaledVector(u,r*Math.cos(angle)).addScaledVector(w,r*Math.sin(angle));
  }
  for(let j=0;j<sides;j++)face('Trunk',color,point(a,r,j),point(a,r,j+1),point(b,s,j+1),point(b,s,j));
 };
 if(avenue)box('paving',0x564937,f,0,.402,0,1.24,.02,1.24);
 plantID=plant(x,avenue?.31:0,z,0,h,0x577e38);
 const fork=f(.14*Math.sin(i),h*.31,.12*Math.cos(i));
 wood(f(0,.33),f(0,1.61),.34,.245,avenue?0xd9d4c1:bark);
 wood(f(0,1.608),fork,.25,.228);
 for(let j=0;j<6;j++){
  const a=j*2.4+i*1.7,r=h*(j===0?.06:.246);
  const tip=f(Math.sin(a)*r,h*(j===0?.84:.65+Math.sin(j+i)*.058),Math.cos(a)*r);
  const joint=f(Math.sin(a)*r*.63,h*.452,Math.cos(a)*r*.63);
  if(tier){
   wood(fork,joint,.154,.105);
   wood(joint,tip,.109,.045);
   if(tier===2)wood(joint,tip.clone().add(v(1.6*Math.cos(a),.4,-1.6*Math.sin(a))),.085,.028);
  }else beam('Tree bark',bark,fork,tip,.29);
  const tint=[0x557d32,0x4e742b,0x638a36,0x466a2e,0x577e38][(i+j)%5];
  tuft(tip,h*.254,h*.216,tint,tier?6:4);
  if(tier)tuft(tip.clone().add(v(0,1.12,0)),h*.205,h*.178,0x72963e,4);
 }
 plantID=0;
}
function hedge(x,z,length,h=.72,flowers=false){
 for(let j=0;j<length/.42;j++){
  const p=v(x+j*.42,h*.56,z+Math.cos(j)*.11);
  tuft(p,.57,h*.74,j%3===0?0x597839:0x3c612d,tier?5:3);
  if(flowers&&tier)for(let k=0;k<6;k++){
   const a=j*5+k*2.4;
   const center=v(p.x+.27*Math.sin(a),p.y+h*(.33+.13*Math.sin(a*8)),p.z+.31*Math.cos(a));
   const petal=[0xd44460,0xffce8c,0xe97271][(j+k)%3];
   for(const axis of [v(.065,0,0),v(0,0,.065)])
    face('flower',petal,center.clone().sub(axis),center.clone().add(axis),center.clone().add(v(0,.12,0)));
  }
 }
}
// South gate looking north. The two walks flank a low, banked flower bed.
// https://gsao.fudan.edu.cn/2d/9a/c1792a11674/page.htm
function gateGarden(){
 const f=frame([-40,-58.15]),granite=0xad856e;
 box('paving',0xe4b347,f,0,.401,1.78,21,.044,.14);
 box('paving',granite,f,0,.46,-.1,11.2,.24,.2);
 const bank=(x,z)=>f(x,.53-.13*z,z);
 face('planting soil',0x523e2e,bank(-5.5,0),bank(5.5,0),bank(5.5,-3.6),bank(-5.5,-3.6));
 face('lawn',0x506938,bank(5.5,-3.6),bank(-5.5,-3.6),f(-5.5,.28,-4.3),f(5.5,.28,-4.3));
 for(const s of [-1,1]){
  box('paving',granite,f,s*5.49,.56,-2.11,.22,.55,4.22);
  box('paving',granite,f,s*8.92,.48,-2.19,.22,.3,4.38);
  for(const x of [5.48,8.92])box('paving',granite,f,s*x,.63,-.32,.37,.63,.42);
  for(let j=0;j<4;j++){
   const p=f(s*10.1,1.03,-.75-j*1.15);
   plantID=plant(p.x,.24,p.z,1.06,1.32,0x395e32,'evergreen');
   tuft(p,1.24,1.15,0x395e32,8);
   plantID=0;
  }
  // Mature trees frame the sightline from the open gates.
  for(let i=0;i<5;i++)planeTree([-40+s*(8.7+.54*Math.cos(i*3)), -16-7.35*i,14.9+Math.sin(i*4+s)*1.8],i+(s>0?7:0),false);
  for(let i=0;i<4;i++)planeTree([-40+s*10.9,-63-i*7.6,12.4+Math.sin(i*5+s)],i+4,false);
 }
 for(let i=0;i<4;i++)planeTree([-48+i*5.75,-89+Math.sin(i)*1.6,14.5+Math.sin(i*4)*1.6],i+9,false);
 for(let i=0;i<11;i++){
  for(let j=0;j<5;j++){
   const p=bank(i-5+.29*Math.cos(j*2.4),-3.25+.21*Math.sin(j*2.4));
   plantID=plant(p.x,p.y-.02,p.z,.472,.55+.046*Math.sin(i*3+j),0x4b682f,'redTip');
   tuft(p.add(v(0,.29,0)),.52,.43,j%2?0x687337:0x415827,tier?5:3);
   plantID=0;
  }
 }
 for(let i=0;i<38;i++)for(let j=0;j<7;j++){
  const p=bank(-5.13+i*.277+.068*Math.sin(j*7.31+i*3.3),-.27-j*.38+.06*Math.cos(i*4.8+j*2.1));
  plantID=plant(p.x,p.y,p.z,.28,.44,0x72973d,'tulip');
  tuft(p,.3,.32,(i+j)%2?0x547433:0x476429,2);
  const c=[0xd5362a,0xec5334,0xd86e24,0xad2c25][(i*3+j*5)%4];
  for(let k=0;k<=(tier?2:0);k++){
   const q=p.clone().add(v(.105*Math.cos(k*2.4+i),.22+.04*Math.sin(i+k),.09*Math.sin(k*2.4+i)));
   face('flower',c,q.clone().add(v(-.09,0,.01)),q.clone().add(v(0,.086,-.07)),q.clone().add(v(.09,0,.01)),q.clone().add(v(0,-.068,.064)));
  }
  plantID=0;
 }
}
function lamp(x,z){
 const f=frame([x,z]),dark=0x303736;
 box('lamps',dark,f,0,.25,0,.36,.76,.36);
 box('lamps',dark,f,0,2.24,0,.13,3.65,.13);
 box('lamps',dark,f,0,4,0,.47,.17,.47);
 box('lantern',0xffedbe,f,0,4.36,0,.38,.58,.38);
 box('lamps',dark,f,0,4.67,0,.72,.07,.72);
 if(tier){
  for(const y of [.58,.91,3.86,4.1,4.61])box('lamps',gold,f,0,y,0,y>4?.44:.23,.06,y>4?.44:.23);
  const corners=[[-1,1],[1,1],[1,-1],[-1,-1]].map(([u,w])=>{
   box('lamps',dark,f,u*.19,4.36,w*.19,.043,.58,.043);
   return f(u*.36,4.7,w*.36);
  });
  for(let i=0;i<4;i++)face('lamps',dark,corners[i],corners[(i+1)%4],f(0,4.98));
  box('lamps',dark,f,0,5,0,.075,.2,.075);
 }
}
function landscape(){
 const surfaces={lawn:[0x99b17b,-.062],path:[0xcec6af,-.038],plaza:[0xc39c83,-.011],
  court:[0x67968b,.018],field:[0x699669,.018],mark:[0xeae4cf,.049],road:[0x727776,.049],line:[0xe0d5af,.071]};
 for(const [key,ring,...holes] of map.ground){
  const [color,height]=surfaces[key];
  slab('paving',color,ring,height,holes);
 }
 map.trees.forEach(tree);
 for(const [x,z] of map.lamps)lamp(x,z);
 for(const [x,z] of [[-71,125],[-17,127],[-76,98],[-24,98],[-217,332],[-281,315],[-444,312]])lamp(x,z);
 for(const x of [-59,-41]){
  tree([x,141,6],1);
  hedge(x-2,139,4,.65,true);
  box('lawn',0x81a761,frame([x,141]),0,.017,0,6,.052,7);
 }
 for(const [x,z,h] of [[-73,128,6],[-24,128,6.7],[-79,94,8],[-15,96,8],[15,126,6],[-187,352,8],[-208,341,7],[-202,299,9]])
  tree([x,z,h],Math.round(Math.abs(x))%5);
 hedge(-74,129,9);hedge(-28,128,9);
 hedge(-182,351,9,.9,true);hedge(-277,338,15,.83,true);
}
// Detail layers use the existing local datums of 29, 55 and 56. Keep the accepted GLBs intact.
function xianghui(){
 const f=frame([-308.8,-176.8]),red=0xa23823,umber=0x54281c;
 for(const s of [-1,1]){
  // Glazed upper double door, recessed entrance and paired timber windows.
  box('joinery',umber,f,s*.397,.855,6.21,.793,1.63,.095);
  pane(f,s*.397,1.02,6.268,.672,1.06,0x243337);
  box('joinery',gold,f,s*.085,.81,6.3,.024,.21,.035);
  box('joinery',red,f,s*.342,2.69,5.698,.646,.88,.032);
  pane(f,s*.342,2.895,5.729,.55,.35,0x342925);
  if(tier)for(const y of [.64,1.32,1.49])box('joinery',umber,f,s*.397,y,6.29,.76,.03,.032);
  for(const cx of [3.45,5.66,7.34,9.59]){
   for(const [y,h] of [[1.05,1.14],[2.95,1.46]]){
    box('joinery',red,f,s*cx,y+.12,5.706,1.34,.048,.06);
    for(const off of [-.41,.41])box('joinery',red,f,s*cx+off,y,5.705,.056,h,.066);
    if(tier===2&&y>2&&cx===5.66){
     const shutter=frame([-308.8+s*(cx+.058),-170.9],-s*.92);
     for(const dx of [-.242,.242])box('joinery',red,shutter,dx,y,0,.04,h,.046);
     for(const dy of [-.70,-.35,.12,.42,.7])box('joinery',red,shutter,0,y+dy,0,.51,.04,.044);
    }
   }
  }
  for(const x of [2.25,4.65,8.35,11.15])
   for(const y of [.66,2.03,3.72])box('joinery',iron,f,s*x,y,5.79,.107,.046,.07);
  beam('joinery',stone,f(s*.87,2.624,7.56),f(s*2.65,1.47,7.56),.066);
 }
 box('joinery',0x706459,f,0,4.345,6.01,25.6,.09,.14);
 if(tier)for(let i=-35;i<=35;i++)box('joinery',0x544e49,f,i*.35,7.138,0,.09,.095,.23);
 // Frame the facade without obscuring the heritage marker or central approach.
 hedge(-322,-167.6,4.2,.68,true);hedge(-297.4,-167.6,2.65,.63,true);
 hedge(-316.4,-158,6.2,.81);hedge(-307.4,-158,13.9,.78);
 for(const [x,z] of [[-316.7,-144],[-316.7,-132],[-316.7,-120],[-316.7,-108]])lamp(x,z);
}
function science(){
 const f=frame([-97.6,-160.8],-Math.PI/2),red=0x672c24;
 for(const x of [-3.25,-2.56,-.85,.85,2.56,3.25])box('joinery',red,f,x,1.75,33.49,.105,3.01,.1);
 for(const y of [.33,2.44,3.16])box('joinery',red,f,0,y,33.49,6.58,.103,.11);
 for(const x of [-4.5,-2.25,0,2.25,4.5])for(const z of [34.7,37.6])
  box('lantern',0xfff9dd,f,x,4.152,z,.24,.045,.24);
 for(const x of [-5,5]){
  box('trim',stone,f,x,.39,36.9,.86,.24,.86);
  box('trim',cream,f,x,4.079,36.9,.89,.18,.89);
 }
 for(const x of [-11,-6,0,6,11])for(const y of [2.6,6.6,10.3]){
  if(!x&&y<3)continue;
  for(const s of [-1,1])box('joinery',0x474645,f,x+s*.85,y,33.113,.048,2.53,.047);
 }
 for(const z of [-172,-151]){
  tree([-63,z,7.7],0);
  hedge(-63,z,2.3,.86);
 }
 lamp(-61.3,-166.8);lamp(-61.3,-154.6);
 for(const x of [-122,-111,-104.5,-73,-67])planeTree([x,-83.2,10.6+Math.sin(x)],Math.round(-x),false);
 hedge(-127,-86,20,.76);hedge(-72,-86,6.5,.77);
 lamp(-106,-82.5);lamp(-70,-82.5);
}
// Fit facades to the registered map plots, including the re-entrant walls.
function sash(f,x,y,w,h,trim,panels,depth=.065){
 pane(f,x,y,depth,w+.17,h+.17,trim);
 pane(f,x,y,depth+.018,w,h,glass);
 if(!tier)return;
 for(let j=1;j<panels;j++)pane(f,x+w*(j/panels-.5),y,depth+.04,.052,h,trim);
 pane(f,x,y+h*.23,depth+.045,w,.056,trim);
 if(tier===2){
  box('trim',trim,f,x,y-h/2-.04,depth+.04,w+.26,.105,.245);
  pane(f,x,y+h*.45,depth+.036,w,h*.094,0x304654);
 }
}
function gym(ring){
 // The athletic hall is a skew quadrilateral, with its entrance facing southeast.
 const wall=13.6,facades=edges(ring),front=facades[0].f;
 shell('3',ring,0,wall,0xb6bcba,0x95a2a3);
 for(const [i,{f,w}] of facades.entries()){
  const n=i%2?8:16,step=(w-.55)/n;
  for(let j=0;j<n;j++){
   const x=(j+.5-n/2)*step;
   for(const level of [0,1]){
    if(!i&&!level&&Math.abs(x)<6.8)continue;
    sash(f,x,3.65+level*6.8,step*.91,5.16,stone,3);
   }
   if(i||Math.abs(x)>6.8)box('posts',pale,f,x,6.92,.44,.21,13.84,1.14);
   else box('posts',pale,f,x,10.22,.44,.21,7.24,1.14);
  }
  for(const h of [.54,6.73,13.53])box('trim',h<1?stone:pale,f,0,h,.21,w+.3,.38,.76);
 }
 const f=front;
 box('paving',0xbcae9c,f,0,.193,5,20,.38,10);
 for(const side of [-1,1]){
  box('trim',stone,f,side*9.25,.58,5,1.42,.47,6.6);
  for(let j=-4;j<=4;j++)tuft(f(side*9.25,1,5+j*.71),.84,.54,j%2?0x526d32:0x708543,6);
 }
 sash(f,0,2.36,12.45,4.45,iron,10,.36);
 for(const s of [-1,1])box('posts',stone,f,6.47*s,2.53,2.33,.38,5,.46);
 box('trim',pale,f,0,5,1.36,13.87,.31,3.05);
 box('trim',iron,f,0,5.2,2.9,13.91,.76,.14);
 for(let j=-5;j<=5;j++)box('trim',pale,f,j*1.24,2.44,.42,.073,4.57,.085);
 box('trim',pale,f,0,3.04,.42,12.46,.1,.1);
 const mid=mean(ring),angle=Math.atan2(ring[0][1]-ring[1][1],ring[0][0]-ring[1][0]);
 const roofPlane=frame(mid,angle);
 box('trim',0x74939f,roofPlane,0,14.03,0,60,.24,30);
 for(let i=-5;i<=5;i++)box('trim',pale,roofPlane,i*5.98,14.14,0,.5,1.15,34);
}
function hipRoof(ring,h){
 const xs=ring.map(p=>p[0]),zs=ring.map(p=>p[1]);
 const l=Math.min(...xs)-.42,r=Math.max(...xs)+.42,n=Math.min(...zs)-.42,s=Math.max(...zs)+.42;
 const x=(l+r)/2,z=(n+s)/2,d=Math.min(r-l,s-n),top=h+Math.min(3.28,d*.23);
 const a=v(l,h,n),b=v(l,h,s),c=v(r,h,s),e=v(r,h,n);
 const p=r-l>s-n?v(l+d*.38,top,z):v(x,top,n+d*.38);
 const q=r-l>s-n?v(r-d*.38,top,z):v(x,top,s-d*.38);
 const loop=r-l>s-n?[a,b,c,e]:[e,a,b,c],tiles=0x505c60;
 for(const i of [0,2]){
  const start=i?q:p,end=i?p:q;
  face('tiles',tiles,loop[i],loop[i+1],start);
  face('tiles',tiles,loop[i+1],loop[(i+2)%4],end,start);
  if(tier)for(const corner of [loop[i],loop[i+1]])beam('tiles',iron,corner,start,.18);
 }
 beam('tiles',iron,p,q,.27);
 return top;
}
const storeys={
  '6M':2,11:4,15:5,18:5,21:5,22:5,24:5,30:3,31:3,32:3,44:4,45:5,
  47:2,48:4,50:2,63:1,64:1,66:1,70:3,72:3,77:4,78:3,81:3,84:4,89:2
};
function district({id,ring,floors,hip}){
 const historic=hip&&!id.startsWith('87'),house=id.startsWith('87')||['70','71','72','73','77','78','79','81','83','88'].includes(id);
 const pitched=hip||['50','52','70','71','72','77','78','81'].includes(id);
 const red=['21','22','45','59','61','63','64','66','91','93','95'].includes(id);
 const fins=['23','44','85','91','92','95'].includes(id);
 const bands=['22','24','45','61','85','85W','89','91','92','93','94','96'].includes(id);
 const wall=historic?0xb4aea1:red?0x944f3e:house?0xc2b4a0:bands?0xb1b2ad:fins?0xd8d3be:0xd3c6ac;
 const frameColor=historic?0x734333:house?0xe1d6bd:red?0xcac3b6:0x9fa8a6;
 const count=storeys[id]??floors,floor=historic?3.55:house?3.08:count===1?3.95:3.44;
 const height=count*floor;
 shell(id,ring,-.08,height,wall);
 const sides=edges(ring).sort((a,b)=>b.w*(1+.62*b.south)-a.w*(1+.62*a.south));
 for(const {f,w,south} of sides){
  const entry=f===sides[0].f;
  const bays=Math.max(1,Math.floor((w+.85)/(house?3.05:bands?3.85:3.45)));
  const step=(w-.54)/bays;
  box('trim',stone,f,0,.36,.04,w,.67,.19);
  box('trim',pitched?iron:pale,f,0,height-.12,.09,w+.19,.25,pitched?.82:.48);
  if(step<1.25)continue;
  const gallery=house&&south>.74&&w>15&&['73','79','83','88'].includes(id);
  for(let j=0;j<bays;j++){
   const x=(j+.5-bays*.5)*step;
   if(fins)box('posts',pale,f,x-step/2,height/2,.24,.19,height,.65);
   for(let k=0;k<count;k++){
    if(entry&&!k&&Math.abs(x)<3.6)continue;
    const width=step*(bands?.92:historic?.49:house?.57:.7);
    const h=floor*(historic?.6:bands?.62:.53);
    sash(f,x,(k+.52)*floor,width,h,frameColor,width>2.02?3:2);
    if(tier===2&&house&&k&&j%2===0&&w>10)
     box('trim',0xbfb9aa,f,x+step*.39,k*floor+.62,.24,.55,.47,.42);
    if(historic&&tier)box('trim',cream,f,x,(k+.52)*floor+h/2+.11,.1,width+.37,.17,.27);
   }
  }
  for(let k=1;k<count;k++){
   if(gallery){
    box('trim',pale,f,0,k*floor,.49,w,.17,1.16);
    box('trim',stone,f,0,k*floor+.38,.99,w,.65,.12);
    if(tier)box('trim',iron,f,0,k*floor+.94,.99,w,.07,.08);
   }else if(bands||historic||k===1)box('trim',historic?stone:pale,f,0,k*floor-.04,.105,w,.18,bands?.52:.29);
  }
  if(entry&&w>4){
   portal(f,w,historic?stone:pale);
   if(historic||fins||id==='59'){
    for(const s of [-1,1])for(const d of [0,.52])
     box('posts',historic?stone:cream,f,s*(3.76+d),height/2,.26,.3,height,.71);
    box('trim',stone,f,0,3.14,.89,8.97,.33,2.16);
   }
  }
 }
 return pitched?hipRoof(ring,height):height;
}
async function writeTier(key){
 if(plantings.length)scene.setExtras({plantings});
 plantings=[];
 if(key==='district-01')addGarden(tier,face,batches);
 for(const [group,b] of batches){
  const node=doc.createNode(group);
  if(/^[NSAH]?\d+[A-Z]?$/.test(group))node.setExtras({building_id:group});
  if(['Canopy','Trunk','Tree bark','flower'].includes(group))node.setExtras({campusVegetation:true});
  const material=doc.createMaterial(group).setMetallicFactor(group==='glass'?.26:0)
    .setRoughnessFactor(group==='glass'?.31:.87).setDoubleSided(group.startsWith('bridge'));
  const acc=(type,values)=>doc.createAccessor().setType(type).setArray(values).setBuffer(buffer);
  const p=doc.createPrimitive().setMaterial(material)
    .setAttribute('POSITION',acc('VEC3',new Float32Array(b.position)))
    .setAttribute('NORMAL',acc('VEC3',new Float32Array(b.normal)))
    .setAttribute('COLOR_0',acc('VEC3',new Uint8Array(b.color)).setNormalized(true))
    .setIndices(acc('SCALAR',new Uint32Array(b.indices)));
  if(group==='Library gold signage'||group==='Gate brass plaques')material.setMetallicFactor(.84).setRoughnessFactor(.31);
  if(group==='Gate university name')material.setRoughnessFactor(.44);
  if(b.plants)p.setAttribute('_PLANT',acc('SCALAR',new Uint16Array(b.plants)));
  if(b.uv)p.setAttribute('TEXCOORD_0',acc('VEC2',new Float32Array(b.uv)));
  if(group.startsWith('yan_'))gardenMaterial(group,material);
  if(group==='still water')material.setRoughnessFactor(.23).setMetallicFactor(.22);
  if(group==='lantern')material.setEmissiveFactor([.92,.76,.46]);
  if(group==='flower')material.setDoubleSided(true);
  if(group==='Canopy'){
   const uvs=new Float32Array(b.position.length/3*2);
   for(let i=0;i<uvs.length;i+=8)uvs.set([0,0,1,0,1,1,0,1],i);
   const ns=p.getAttribute('NORMAL').getArray();
   for(let i=0;i<ns.length;i+=3)ns.set([0,1,0],i);
   p.setAttribute('TEXCOORD_0',acc('VEC2',uvs));
   material.setDoubleSided(true).setAlphaMode('MASK').setAlphaCutoff(.44)
    .setBaseColorTexture(doc.createTexture('Leaf sprays').setMimeType('image/png').setImage(leafTexture));
  }
  scene.addChild(node.setMesh(doc.createMesh(group).addPrimitive(p)));
 }
 await doc.transform(weld(),meshopt({encoder:MeshoptEncoder,level:'medium',quantizePosition:16}));
 const data=await io.writeBinary(doc),url='models/handan/'+key+'-'+['far','medium','near'][tier]+'.glb';
 fs.writeFileSync(new URL(url,pub),data);
 const triangles=doc.getRoot().listMeshes().reduce((n,m)=>n+m.listPrimitives()[0].getIndices().getCount()/3,0);
 return {url,revision:createHash('sha256').update(data).digest('hex').slice(0,12),bytes:data.length,triangles};
}
function section(b){
 if(b.name.startsWith('南侧未命名'))return mean(b.ring)[1]>255?'extraSouth':'extraAcademic';
 if(b.name.startsWith('南区一期')||['正大体育馆','南区露天游泳池'].includes(b.name))return 'sports';
 if(b.name.includes('南区'))return 'residences';
 return 'academic';
}
fs.mkdirSync(new URL('models/handan/',pub),{recursive:true});
manifest.shared=manifest.shared.filter(a=>!a.id.startsWith('south-')&&!a.id.startsWith('landscape-front-'));
lod.assets=lod.assets.filter(a=>!a.id.startsWith('shared-03')&&!a.id.startsWith('shared-south-')&&!a.id.startsWith('shared-landscape-front-'));
labels.buildings=labels.buildings.filter(b=>!['south-map','north-map'].includes(b.source)&&!/^N[0-9]+$/.test(b.id)&&b.id!=='1');
// The untouched Blender exports remain the source of the coordinate frames.
// Replace every delivery tier, so no batched windows from the old blocks survive.
const plots=read('main-map.json').buildings;
const labelFor=id=>labels.buildings.find(b=>b.id===id);
// Keep the original scan and inscription above the plaza paving in every tier.
const monument=lod.assets.find(a=>a.id==='shared-58');
const plazaY=.395,dy=plazaY-monument.position[1];
manifest.shared.find(a=>a.id==='58').position=monument.position=[0,plazaY,0];
for(const point of [monument.bounds.min,monument.bounds.max,labelFor('58').position])point[1]+=dy;
labels.buildings=labels.buildings.filter(b=>!['34','35','H01'].includes(b.id));
labels.buildings.push({id:'H01',name:'新校史馆',source:'fudan-yuan',category:'building'});
Object.assign(labelFor('49'),{position:[-216.8,5.2,-29],category:'landmark',asset:'shared-01'});
const rename={
 '5E':'旦苑餐厅（本部食堂）',13:'抹云楼',30:'景莱堂（蔡冠深人文馆，300号）',
 33:'复旦科教供应服务中心（900号）',37:'运动场',39:'老校史馆（奕住堂·今校友馆）',48:'日本研究中心',49:'燕园',59:'立人生物楼',
 74:'叶耀珍学生活动中心（本超）',75:'叶耀珍楼（南楼）',89:'艺教中心',92:'新闻学院',94:'新闻学院综合楼',95:'屠海鸣图书馆'
};
for(const [id,name] of Object.entries(rename))labelFor(id).name=name;
labels.buildings=labels.buildings.filter(b=>b.source!=='map-index'&&b.id!=='49G'&&b.id!=='A05');
labels.version='handan-map-2';
labelFor('57').position=[-40,4,-151];
labelFor('57').mapPixel=[1150,811.25];
for(const [id,name,x,z] of [
 ['4','北区学生公寓',-406,-507],['26','停车场',177,-285],['27G','光华楼前草坪',126.4,-149.6],
 ['SD','日晷',...plan.sundial.centre],['41','老校门',-259.2,-41.6],['67','宣传栏',-13.6,-35.2],['67B','宣传栏（篮球场西侧）',202,-100],
 ['80','篮球场',216,-100],['87','燕园宾馆',324,-221],
 ['RW','日月西路',-56,-101],['RE','日月东路',-20,-101],['GA','光华大道',36,-120],
]){
 labels.buildings.push({id,name,position:[x,4,z],source:'map-index',category:'landmark'});
}
Object.assign(labelFor('SD'),{asset:'shared-02'});
Object.assign(labelFor('41'),{position:[-259.2,7.3,-41.6],asset:'shared-01'});
for(const a of lod.assets.filter(a=>a.id.startsWith('buildings-'))){
 const id=a.id.slice(10);
 if(id==='5'||id==='7')a.labelPosition=[a.position[0],id==='5'?16.6:12.8,a.position[2]];
 if(id==='55')a.labelPosition=[-97.6,14.5,-160.8];
 if(id==='56')a.labelPosition=[-88.5,13.1,-94];
 if(id==='3')a.labelPosition=[mean(north.gym.ring)[0],16,mean(north.gym.ring)[1]];
 if(id==='46'||id==='51'){
  const entry=read('map-review/labels.json').buildings.find(b=>b.id===id);
  a.labelPosition=entry.position.map((n,i)=>n+a.position[i]);
 }
 labelFor(id).position=a.labelPosition;
}
function region(b){
 const [x,z]=mean(b.ring);
 return x>280?'shared-04':x< -130&&z> -184?'shared-01':'shared-02';
}
// Only delivery meshes change. Keep photo sources and their coordinate frames.
async function buildLandmarks(){
 for(const [id,key] of [['56','science-library'],['65','main-gate']]){
  const model=manifest.buildings.find(b=>b.id===id),asset=lod.assets.find(a=>a.id==='buildings-'+id);
  const original=await io.read(new URL(model.url,pub).pathname);
  tier=2;doc=new Document();scene=doc.createScene(asset.name);buffer=doc.createBuffer();batches=new Map();
  if(id==='56')libraryFront(original,{box,face,frame,tuft},plan.libraryEntry,asset.position);
  else mainGate(original,{box,face,frame});
  const entry=await writeTier(key);
  asset.tiers=Array(3).fill(entry);
  asset.bounds=getBounds(scene);
  for(const end of ['min','max'])asset.bounds[end]=asset.bounds[end].map((n,i)=>n+asset.position[i]);
  console.log(key,entry.triangles,entry.bytes);
 }
}
const landmarksOnly=process.argv.includes('--landmarks-only');
const gardenOnly=process.argv.includes('--garden-only');
for(const id of landmarksOnly?['shared-01','shared-02']:gardenOnly?['shared-01']:['buildings-3','shared-01','shared-02','shared-04']){
 const asset=lod.assets.find(a=>a.id===id),key=id==='buildings-3'?'gym':'district-'+id.slice(-2);
 const tiers=[];
 const group=plots.filter(b=>b.id!=='74'&&region(b)===id);
 for(tier=key==='gym'?2:0;tier<3;tier++){
  doc=new Document();scene=doc.createScene(asset.name);buffer=doc.createBuffer();batches=new Map();
  if(key==='gym'){
   // One detailed tier for this small building. Use the same local origin at every distance.
   gym(north.gym.ring.map(([x,z])=>[x-asset.position[0],z-asset.position[2]]));
  }
  const kit={tier,box,frame,face,slab,shell,edges,pane,sash,beam,tuft,tree,planeTree,hedge,lamp,v};
  const historic=id==='shared-01'?historicDistrict({...kit,garden:plan.garden}):{};
  for(const b of group){
   const h=b.id==='5E'?danyuan(kit,b,plan.dining):
    b.id==='19'?scienceCourt(kit,b,plan.sundial):
    historic[b.id]?.(b)??district(b);
   if(b.id==='59'||b.id==='95'){
    const [x,z]=b.id==='59'?[19,-148]:[430,-69];
    const half=b.id==='95'?10:17;
    for(const side of [-1,1]){
     hedge(x+side*half-4,z,8,.77,true);
     lamp(x+side*(half-5),z+1.5);
    }
    box('paving',0xb8b2a2,frame([x,z]),0,.13,0,9,.34,b.id==='95'?6:13);
   }
   const [x,z]=b.anchor;
   labelFor(b.id).position=[x,+(h+1.2).toFixed(2),z];
   labelFor(b.id).asset=id;
  }
  tiers.push(await writeTier(key));
 }
 asset.tiers=key==='gym'?Array(3).fill(tiers[0]):tiers;
 const bounds=getBounds(scene);
 for(const end of ['min','max'])bounds[end]=bounds[end].map((n,i)=>n+asset.position[i]);
 asset.bounds=bounds;
 console.log(key,group.length,tiers.map(t=>[t.triangles,t.bytes]));
}
if(gardenOnly){
 const original=read('campus-lod.json');
 for(const id of ['shared-01']){
  const {tiers,bounds}=lod.assets.find(a=>a.id===id);
  Object.assign(original.assets.find(a=>a.id===id),{tiers,bounds});
 }
 fs.writeFileSync(new URL('campus-lod.json',pub),JSON.stringify(original,null,2)+'\n');
 process.exit(0);
}
// Supersede all three versions together so a quality change cannot bring
// back a missing wall or the former second copy of the round building.
const study=landmarksOnly?null:await io.read(new URL(manifest.shared.find(b=>b.id==='photo-yeyaozhen').url,pub).pathname);
for(const [assetId,key,build,label,height] of [
 ['buildings-5','canteen',canteen,'5'],
 ['buildings-7','warehouse',warehouse,'7'],
 ['photo-yeyaozhen-structure','district-74',kit=>activityCentre(study,kit),'74',13.68],
 ['photo-yeyaozhen-south','district-75',southWing,'75',17.7],
]){
 if(landmarksOnly&&key!=='canteen'&&key!=='warehouse')continue;
 const asset=lod.assets.find(a=>a.id===assetId||
   (label==='75'&&a.id==='photo-yeyaozhen-surface'));
 if(!asset)throw Error('Missing source asset for '+key);
 const place=labelFor(label);
 asset.id=assetId;
 asset.name=place.name;
 place.asset=assetId;
 if(height)place.position[1]=height;
 tier=2;doc=new Document();scene=doc.createScene(asset.name);buffer=doc.createBuffer();batches=new Map();
 build({box,frame,face,beam,pane,sash,tuft});
 const entry=await writeTier(key);
 asset.tiers=Array(3).fill(entry);
 asset.bounds=getBounds(scene);
 for(const end of ['min','max'])asset.bounds[end]=asset.bounds[end].map((n,i)=>n+asset.position[i]);
 console.log(key,entry.triangles,entry.bytes);
}
await buildLandmarks();
const northBuildings=north.buildings.map(b=>{
 const id=b.osm==='302226353'?'1':'N'+b.name.match(/[0-9]+/)[0].padStart(3,'0');
 return {...b,id,dorm:true};
});
for(const [id,w,d] of [['2',9.6,10.4],['6N',11.2,14.4]]){
 const {name,position:[x,,z]}=labels.buildings.find(b=>b.id===id);
 northBuildings.push({id,name,dorm:false,ring:[[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,v])=>[x+u*w/2,z+v*d/2])});
}
const names={extraSouth:'南侧住宅与附属建筑',extraAcademic:'南侧教学区附属建筑',north1:'北区西北组团',north2:'北区东组团',north3:'北区西南组团',avenues:'光华大道与日月路等校园道路',academic:'邯郸路南侧教学区',sports:'正大体育馆、南区泳池与一期宿舍',residences:'南区食堂、学活与宿舍',landscape:'南区道路与绿化',xianghui:'相辉堂南立面与花境',science:'理科图书馆与化学楼入口'};
const planted=['avenues','landscape','science','xianghui'];
for(const [key,name] of Object.entries(names)){
 if(landmarksOnly&&!planted.includes(key))continue;
 const tiers=[],id=['xianghui','science'].includes(key)?'landscape-front-'+key:'south-'+key;
 for(tier=0;tier<3;tier++){
  doc=new Document();scene=doc.createScene(name);buffer=doc.createBuffer();batches=new Map();
  if(key.startsWith('north')){
   for(const b of northBuildings){
    const [x,z]=mean(b.ring);
    if((x>-375?'north2':z<-483?'north1':'north3')!==key)continue;
    const height=halls(b);
    if(!tier&&b.dorm)labels.buildings.push({id:b.id,name:b.name,position:[+x.toFixed(2),+(height+1).toFixed(2),+z.toFixed(2)],source:'north-map',category:'building',asset:key==='north1'?'shared-03':'shared-03-'+key});
   }
  }
  if(key==='avenues'){
   const palette={statueWalk:[0xbeb8aa,plazaY],gateLine:[0xd6ae61,.412],plaza:[0xb3a693,.478],verge:[0x728e4f,.505],libraryWalk:[0xb8b4a6,.502],libraryRoad:[0x64696d,.485],
    libraryMark:[0xe7debf,.512],lawn:[0x7f9d58,.284],shoulder:[0xa19780,.116],walkway:[0xc7bfab,.391],curb:[0xe2dfd2,.415],asphalt:[0x50575a,.36],dash:[0xe7debf,.38]};
   for(const [surface,ring,...holes] of plan.surface){
    const [color,y]=palette[surface];
    slab('paving',color,ring,y,holes);
   }
   plan.planes.forEach((pt,i)=>planeTree(pt,i));
   plan.trees.forEach(tree);
   for(const [x,z] of plan.lamps)lamp(x,z);
   gateGarden();
  }
  if(key==='landscape')landscape();
  if(key==='xianghui')xianghui();
  if(key==='science')science();
  for(const [index,item] of map.buildings.entries()){
   if(section(item)!==key)continue;
   const b={...item,id:'S'+String(index+1).padStart(2,'0'),dorm:item.name.startsWith('南区')&&item.name.endsWith('号楼')};
   const height=b.osm==='14884525'?link(b):!b.osm?bookstore(b):['72259335','296012277'].includes(b.osm)?sports(b):halls(b);
   if(!tier){
    const [x,z]=mean(b.ring);
    labels.buildings.push({id:b.id,name:b.name,position:[+x.toFixed(2),+(height+1).toFixed(2),+z.toFixed(2)],
      source:'south-map',asset:'shared-'+id,category:b.osm==='14884525'?'landmark':'building'});
   }
  }
  tiers.push(await writeTier(key));
 }
 const {triangles,...source}=tiers[2];
 const isNorth=key.startsWith('north');
 if(!isNorth)manifest.shared.push({id,name,...source});
 const registration=isNorth?{id:key==='north1'?'shared-03':'shared-03-'+key,sourceId:'shared-03',sourceRevision:manifest.shared.find(a=>a.id==='03').revision}:{id:'shared-'+id,sourceRevision:source.revision};
 lod.assets.push({...registration,name,labelPosition:null,position:[0,0,0],rotation:[0,0,0],
  bounds:getBounds(scene),nearDistance:105,mediumDistance:240,tiers});
 console.log(key,tiers.map(t=>[t.triangles,t.bytes]));
}
if(landmarksOnly){
 // Preserve all unrelated registrations, including manually reviewed models.
 const original=read('campus-lod.json'),sources=read('campus-manifest.json');
 for(const a of lod.assets){
  const source=manifest.shared.find(m=>a.id==='shared-'+m.id&&planted.some(key=>a.tiers[2].url==='models/handan/'+key+'-near.glb'));
  if(!source&&!['shared-01','shared-02','buildings-5','buildings-7','buildings-56','buildings-65'].includes(a.id))continue;
  if(source)Object.assign(sources.shared.find(m=>m.id===source.id),source);
  const {tiers,bounds,sourceRevision}=a;
  Object.assign(original.assets.find(m=>m.id===a.id),{tiers,bounds,sourceRevision});
 }
 for(const [key,data] of [['campus-manifest',sources],['campus-lod',original]])
  fs.writeFileSync(new URL(key+'.json',pub),JSON.stringify(data,null,2)+'\n');
 process.exit(0);
}
for(const [file,data] of Object.entries({'campus-manifest':manifest,'campus-lod':lod,buildings:labels}))
 fs.writeFileSync(new URL(file+'.json',pub),JSON.stringify(data,null,2)+'\n');
