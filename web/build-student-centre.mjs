import {Matrix4,Vector3} from 'three';

// 74 faces Wangdao Road. The southern wing at 75 fronts Handan Road.
// The photograph study uses a south-facing ellipse on the old 75 anchor.
// Keep its raised letters, shop and columns, rotating them with the entrance.
const centre=[69.6,-42.4],pearl=0xd9c7a6,steel=0x435154;
const pink=0xaf8f85,shadow=0x755e55;
function storefront(doc,{face},f){
 const colors={'cream concrete':0xfff3d8,'supermarket red fascia':0xb1142b,'charcoal frames':0x2a3232,
  'brushed steel':0xadb6b6,'bronze characters':0x694424,'pink grey ceramic 1':0xd3c4ac,
  'shop glass':0x305353,'pale yellow stair parapet':0xd99f37};
 for(const n of doc.getRoot().listNodes()){
  const name=n.getName(),title=name.length===1;
  if(!title&&!/^(复旦|FUDAN|勤工|shop |shopfront|glass door|red |round ceramic|left pale|parcel vending)/.test(name))continue;
  const m=new Matrix4().fromArray(n.getWorldMatrix());
  for(const p of n.getMesh()?.listPrimitives()??[]){
   const material=p.getMaterial().getName(),color=colors[material];
   if(color===undefined)throw Error('Unknown storefront material '+material);
   const group=title||/^(复旦|FUDAN|勤工)/.test(name)?'letters':material==='shop glass'?'glass':'storefront';
   const pos=p.getAttribute('POSITION'),ix=p.getIndices();
   const points=Array.from({length:pos.getCount()},(_,i)=>{
    const v=new Vector3().fromArray(pos.getElement(i,[])).applyMatrix4(m);
    return f(v.x-72.8,v.y,(v.z+19.04)/.9);
   });
   for(let i=0;i<ix.getCount();i+=3)face(group,color,...[0,1,2].map(j=>points[ix.getScalar(i+j)]));
  }
 }
}

export function activityCentre(doc,kit){
 const {frame,face,beam,box,pane}=kit;
 const f=frame(centre,Math.PI),tau=Math.PI*2;
 const at=(a,r,y)=>f(r*Math.sin(a),y,r*Math.cos(a));
 const count=120;
 function arc(start,end,fn){
  const n=Math.ceil((end-start)*count/tau);
  for(let i=0;i<n;i++)fn(start+(end-start)*i/n,start+(end-start)*(i+1)/n);
 }
 // Give every horizontal return an underside, including the exposed soffit
 // above the recessed shop. Only the occupied ground floor seals the walk mask.
 function collar(r0,r1,y0,y1,color,start=0,end=tau){
  const group='ceramic';
  arc(start,end,(a,b)=>{
   const quad=(r,y,R,Y)=>face(group,color,at(a,r,y),at(b,r,y),at(b,R,Y),at(a,R,Y));
   quad(r1,y0,r1,y1);quad(r1,y1,r0,y1);quad(r0,y1,r0,y0);quad(r0,y0,r1,y0);
  });
  if(end-start<tau)for(const [a,b] of [[start,true],[end,false]]){
   const ends=[at(a,r0,y0),at(a,r1,y0),at(a,r1,y1),at(a,r0,y1)];
   face(group,color,...(b?ends:ends.reverse()));
  }
 }
 const recess=Math.acos(5.19/7.74);
 arc(recess,tau-recess,(a,b)=>{
  face('74',pink,at(a,7.74,0),at(b,7.74,0),at(b,7.74,3.45),at(a,7.74,3.45));
  face('74',pink,at(a,7.74,3.45),at(b,7.74,3.45),f(0,3.45,5.19));
 });
 box('storefront',0x394749,f,0,1.77,5.13,11.49,3.4,.128);
 storefront(doc,kit,f);
 arc(0,tau,(a,b)=>{
  face('soffit',0x9b8c80,at(a,8,3.43),f(0,3.43),at(b,8,3.43));
  face('roof',0x79726c,at(a,8,11.69),at(b,8,11.69),f(0,11.69));
 });
 // Continuous circular courses with recessed joints, open handrail facing north.
 let bottom=3.43;
 for(const y of [4.01,6.84,9.65,11.69]){
  collar(7.79,8,bottom,y,pink);
  if(y<11.69){
   collar(7.83,7.935,y,y+.127,shadow);
   collar(7.91,8.055,y+.127,y+.18,0xc1a297);
  }
  bottom=y+.18;
 }
 collar(7.69,8,11.69,12.4,pink,.23,tau-.23);
 collar(7.66,8.04,12.4,12.47,0xcdb2a8,.23,tau-.23);
 for(const h of [11.84,12.11,12.4])arc(-.23,.23,(a,b)=>beam('trim',steel,at(a,7.86,h),at(b,7.86,h),.048));
 for(let j=-3;j<=3;j++)beam('trim',steel,at(j*.076,7.86,11.67),at(j*.076,7.86,12.44),.061);
 // The straight first flight leads into a curved, raised gallery. Leave
 // pedestrian headroom between the two buildings and below the bridge.
 for(let i=0;i<20;i++)box('steps',0x91847c,f,9.16,.24+(i+1)*.078,6.37-i*.32,2.01,(i+1)*.156,.331);
 for(const x of [8.18,10.14]){
  for(const side of [-1,1]){
   const u=x+.09*side;
   const p=[f(u,.24,6.54),f(u,3.34,.12),f(u,4.21,.12),f(u,1.11,6.54)];
   face('trim',pearl,...(side<0?p:p.reverse()));
  }
  beam('trim',pearl,f(x,1.11,6.54),f(x,4.21,.12),.216);
 }
 const ribbon=(a,b,c,d)=>{
  face('bridge',pearl,a,b,c,d);
 };
 arc(Math.PI/2-.02,Math.PI,(a,b)=>{
  const strip=(r,y,R,Y)=>ribbon(at(a,r,y),at(b,r,y),at(b,R,Y),at(a,R,Y));
  strip(10.18,3.36,7.57,3.36);strip(7.57,3.08,10.18,3.08);
  strip(10.18,3.08,10.18,4.21);strip(10.02,4.21,10.02,3.36);strip(10.18,4.21,10.02,4.21);
 });
 for(const [x,z] of [[9,-1.2],[6.3,-6.3],[.95,-9.15],[-.95,-9.15],[.95,-16.3],[-.95,-16.3]])
  box('posts',0xcebd9f,f,x,1.56,z,.32,3.09,.32);
 box('bridge',pearl,f,0,3.22,-12.84,2.6,.28,10.47);
 for(const s of [-1,1])box('bridge',pearl,f,s*1.21,3.77,s<0?-12.7:-14,.18,.9,s<0?10.6:8.05);
 box('bridge',pearl,f,-.61,3.78,-7.76,1.28,.88,.19);
 // Door and cap at the upper landing.
 const landing=frame([centre[0]-7.72,centre[1]],Math.PI/2);
 pane(landing,0,4.57,.31,1.88,2.42,0x253738);
 box('trim',steel,landing,0,5.91,1.12,2.46,.19,2);
 box('paving',0xaea99b,f,-2,.15,-6.7,24.5,.29,33.44);
}

export function southWing({frame,box,sash,pane}){
 const f=frame([72.8,-18.25]),wall=0xc4ae99;
 box('75',wall,f,0,6.49,0,25.6,13.18,12.5);
 box('75',0xbfa591,f,8.54,14.69,-1.15,8.52,3.28,10.2);
 box('trim',pearl,f,8.54,16.38,-1.15,8.93,.22,10.61);
 // The fourth-storey sill and upper fascia carry the building name.
 box('trim',0xc5b59e,f,8.54,16.04,4,8.6,.68,.18);
 box('trim',0x867e73,f,0,13.14,0,26.03,.21,12.95);
 box('trim',pearl,f,0,12.96,0,26.16,.16,13.02);
 for(const s of [-1,1]){
  const g=frame([72.8,-18.25+s*6.25],s>0?0:Math.PI);
  box('trim',0x77736a,g,0,.49,.08,25.73,.85,.121);
  if(s>0)box('paving',0x938b7e,g,5.64,.265,.89,4.1,.57,1.83);
  for(let j=-4;j<=4;j++){
   const x=j*2.82;
   if((s>0&&j===2)||(s<0&&j===1)){
    for(let k=0;k<2;k++){
     sash(g,x,3.46+k*6.28,2.21,5.88,steel,3);
     for(const dy of [-1.59,0,1.53])box('trim',pearl,g,x,3.46+k*6.28+dy,.127,2.23,.068,.09);
    }
    if(s>0)box('trim',steel,g,x,3.25,1,3.7,.16,2.21);
    pane(g,x,1.61,.17,2.12,2.64,0x314441);
    if(s<0)pane(g,x,4.58,.17,2.12,2.43,0x314441);
   }else for(let k=0;k<4;k++)sash(g,x,2.08+k*3.13,1.66,1.72,pearl,2);
  }
  for(const j of [-3,0,3]){
   for(const h of [4.52,7.65,10.78]){
    const x=j*2.82+1.36;
    box('trim',0x837f76,g,x,h-.39,.22,1.01,.075,.5);
    box('trim',0xb3b3a7,g,x,h,.23,.9,.69,.42);
    for(let k=-2;k<=2;k++)box('trim',0x676f6c,g,x,h+k*.107,.45,.67,.04,.035);
   }
  }
  const side=frame([72.8+s*12.8,-18.25],-s*Math.PI/2);
  for(let j=-1;j<=1;j++)for(let k=0;k<(s>0?5:4);k++)
   sash(side,j*3.18,2.07+k*3.13,1.63,1.76,pearl,2);
  for(const u of [-5.44,5.44])box('trim',steel,side,u,6.57,.085,.108,12.74,.113);
  for(let j=-1;j<=1;j++)sash(frame([81.34,-19.4+s*5.1],s>0?0:Math.PI),j*2.76,14.62,1.59,1.56,pearl,2);
 }
}
