// Keep the original block, window frames and lettering. Rebuild the
// entrance bays and both approaches against the current street level.
// https://gsao.fudan.edu.cn/2d/69/c1792a11625/page.htm
import {Matrix4,Vector3} from 'three';
const landingY=1.25,streetY=.485,lift=landingY-.69;
export function libraryFront(doc,{box,face,frame,tuft},entry,origin){
 const local=frame([0,0]),f=(x,y,z)=>local(x,y+lift,z);
 const brick=0x904936,cream=0xd9d6c5,bronze=0x6a4b30,steel=0x383e3c;
 const colors={'Library ivory panels':cream,'Library dark steel':steel,'Library green grey glazing':0x48605d,
  'Library entry steps':0xa29d93,'Library gold signage':0xeac27c,'Library muted red brick':brick};
 for(const n of doc.getRoot().listNodes()){
  const matrix=new Matrix4().fromArray(n.getWorldMatrix());
  for(const p of n.getMesh()?.listPrimitives()??[]){
   const mat=p.getMaterial().getName(),color=colors[mat];
   // Mortar alone was 450k triangles. The campus wall shader draws its joints.
   if(mat==='Library mortar'||mat==='Library bronze doors')continue;
   const pos=p.getAttribute('POSITION'),ix=p.getIndices();
   if(mat==='Library gold signage'&&pos.getCount()<200)continue; // old handles
   const group=mat.endsWith('brick')?'56':mat.endsWith('glazing')?'glass':mat.endsWith('steps')?'paving':mat;
   if(color===undefined)throw Error('Unknown library material '+mat);
   const points=Array.from({length:pos.getCount()},(_,i)=>new Vector3().fromArray(pos.getElement(i,[])).applyMatrix4(matrix));
   // Remove the previous flights and kerbs, preserving the condenser grilles
   // in the same stone batch. Extend the building foot down into the apron.
   for(const point of points)if(point.y>.01)point.y+=lift;
   if(mat==='Library gold signage')for(const point of points){
    point.x+=3.06;
    point.z-=.042; // 40 mm relief, back seated 2 mm into the brick
   }
   for(let i=0;i<ix.getCount();i+=3){
    const tri=[0,1,2].map(j=>points[ix.getScalar(i+j)]);
    if(tri.every(v=>v.x>.1&&v.x<16.65)&&group!=='paving')continue;
    if(group==='paving'&&tri.every(p=>p.y<.9+lift))continue;
    if(mat==='Library ivory panels'&&tri.every(p=>p.z> -8.3&&p.y<.9+lift&&
      ((p.x> -8&&p.x< -5)||(p.x>20.9&&p.x<24))))continue;
    face(group,color,...tri);
   }
  }
 }
 const block=(x,y,z,w,h,d,color)=>box('joinery',color,f,x,y,z,w,h,d);
 // Narrower side lights above masonry sills. Only the central double leaf
 // reaches the landing. The transom and upper windows follow the same rhythm.
 for(const s of [-1,1]){
  box('56',brick,f,8.3+s*6.15,5.85,-8.33,2.01,10.7,.74);
  box('56',brick,f,8.3+s*2.24,5.85,-8.33,.76,10.7,.74);
  box('56',brick,f,8.3+s*3.88,.84,-8.38,2.54,1.36,.64);
  block(8.3+s*3.88,1.51,-8.15,2.56,.14,.51,cream);
  block(8.3+s*2.24,3.28,-7.87,.21,.42,.23,steel);
  block(8.3+s*2.24,3.28,-7.74,.14,.25,.05,cream);
 }
 for(const s of [-1,0,1]){
  const x=8.3+s*3.88,w=s?2.49:3.7;
  block(x,4.98,-8.39,w,1.47,.33,cream);
  block(x,4.16,-8.14,w,.155,1.15,cream);
  block(x,5.67,-8.15,w,.11,.51,cream);
  for(const [lo,hi] of [[s?1.58:.69,4.03],[5.71,10.22]]){
   const h=hi-lo,y=(lo+hi)/2,door=!s&&lo<2;
   box('glass',door?0x233432:0x48605d,f,x,y,-8.44,w,h,.096);
   const count=door?2:s?3:4;
   for(let j=0;j<=count;j++)block(x+(w-.083)*(j/count-.5),y,-8.31,.089,h,.16,door?bronze:steel);
   for(const dy of [.04,h-.04,h*.75])block(x,lo+dy,-8.29,w,.091,.18,door?bronze:steel);
  }
 }
 for(const x of [8.09,8.51])box('handles',0xb48841,f,x,1.86,-8.13,.055,.58,.16);
 // The plan stores world X/Z. Reuse its outlines for the mesh and collision.
 const world=frame([-origin[0],-origin[2]]);
 const at=([x,z],y)=>world(x,y,z);
 const [left,right]=entry.stairs[0];
 const [back,front]=[Math.min(...entry.landing.map(p=>p[1])),left[1]];
 const xs=entry.landing.map(p=>p[0]),width=Math.max(...xs)-Math.min(...xs);
 const centre=(left[0]+right[0])/2;
 const base=.28,granite=0xa7a49f,edge=0xc1bfb6;
 // Only skin the deck. Its front edge is the first riser below.
 const l=Math.min(...xs),r=Math.max(...xs);
 face('paving',granite,world(l,landingY,back),world(l,landingY,front),
  world(r,landingY,front),world(r,landingY,back));
 // Each riser has a pale sawn edge and a darker recessed face. The treads
 // flare out to meet the insides of the two curving kerbs.
 const rise=(landingY-streetY)/entry.stairs.length;
 entry.stairs.forEach(([a,b],i)=>{
  const y=landingY-i*rise;
  if(i){
   const [l,r]=entry.stairs[i-1];
   face('paving',0x908f8e,at(l,y),at(a,y),at(b,y),at(r,y));
  }
  const lip=.047;
  const panel=(top,bottom,color)=>face('trim',color,at(a,bottom),at(b,bottom),at(b,top),at(a,top));
  panel(y,y-lip,edge);
  panel(y-lip,y-rise,0x504f50);
 });
 entry.ramps.forEach((ring,index)=>{
  const side=index?1:-1,last=ring.length/2-1;
  // Sweep the running surface and side walls from the landing to the driveway.
  // Both stone kerbs taper into the asphalt at the foot of each slope.
  function section(i){
   const [a,z]=ring[i],[b]=ring[ring.length-1-i],t=i/last;
   const y=landingY-(landingY-streetY)*t,h=y+.115*Math.min(1,(1-t)*6);
   const inner=a+side*.16,outer=b-side*.16;
   return [[a,base],[a,h],[inner,h],[inner,y],[outer,y],[outer,h],[b,h],[b,base]]
    .map(([x,height])=>world(x,height,z));
  }
  let prev=section(0);
  for(let i=1;i<=last;i++){
   const next=section(i);
   for(let k=0;k<7;k++){
    const quad=[prev[k],next[k],next[k+1],prev[k+1]];
    if(i===last&&(k===2||k===4))quad.splice(2,1);
    if(side<0)quad.reverse();
    const drive=k===3;
    face(drive?'paving':'trim',drive?granite:k%2?edge:0x88847b,...quad);
   }
   prev=next;
  }
  const end=[prev[0],prev[7],prev[6],prev[1]];
  face('trim',granite,...(side>0?end:end.reverse()));
  const x=centre+side*width/2;
  const cap=[world(x,base,front),world(x,base,back),world(x,landingY,back),world(x,landingY,front)];
  face('trim',granite,...(side>0?cap:cap.reverse()));
  box('trim',0xbdb8aa,world,x-side*.08,landingY+.0575,(front+back)/2,.16,.115,front-back);
  // Low stone planters abut the outside of the landing.
  const mid=x+side*1.52;
  box('trim',0xa49d8d,world,mid,.984,front-.49,3.04,1.41,1.96);
  box('trim',edge,world,mid,1.72,front-.49,3.13,.09,2.05);
  box('trim',0x58493c,world,mid,1.77,front-.49,2.84,.04,1.77);
  for(let j=0;j<12;j++)tuft(world(mid+(j%6-2.5)*.45,1.88,front-.86+Math.floor(j/6)*.67),
    .44,.25+.12*Math.sin(j*4),j%3?0x476634:0x6a813f,5);
 });
}
