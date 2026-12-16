// Geometry in campus metres. The plan supplies both the paved areas and
// the two overlapping basins so the SVG and the walkable mesh stay aligned.
function ground({slab},plan,level){
 for(const [ring,...holes] of plan.paths)slab('paving',0xc0b9ad,ring,level,holes);
 for(const [ring,...holes] of plan.lawn)slab('lawn',0x809d4d,ring,level-.035,holes);
}

export function danyuan(kit,{ring,id},plan){
 const {tier,frame,shell,edges,box,sash,face,beam,tree,lamp}=kit;
 const cream=0xe5d9bf,ivory=0xf2e9d1,metal=0x949896,steel=0x323c3d;
 const f=frame([230.4,-267.9]);
 const part=(color,...args)=>box('trim',color,f,...args);
 ground(kit,plan,.117);
 shell(id,ring,-.13,9.25,cream);
 // Three public levels, set-back service gallery and two lookout towers.
 box(id,cream,f,-.33,11.16,-13.17,39.5,4.1,23.04);
 part(ivory,-.33,13.25,-13.17,39.94,.24,23.52);
 box(id,cream,f,0,14.3,-14.1,32.1,2.24,19.42);
 part(ivory,0,15.45,-14.1,32.58,.17,19.76);
 for(const {f:g,w,south} of edges(ring)){
  if(south>.6||w<3)continue;
  const n=Math.max(1,Math.round(w/5));
  for(let j=0;j<n;j++)for(const y of [2.56,6.98])
   sash(g,w*((j+.5)/n-.5),y,w/n-.74,2.48,metal,4);
  box('trim',ivory,g,0,9.18,.1,w,.22,.31);
  box('trim',metal,g,0,.41,.02,w,.73,.12);
 }
 for(const s of [-1,1]){
  for(let j=0;j<4;j++)sash(frame([230.07+s*19.75,-281.07],-s*Math.PI/2),(j-1.5)*5.5,11.14,4.98,2.37,metal,4);
  const g=frame([230.4+s*18.25,-272.27]);
  box(id,cream,g,0,7.38,0,5.47,14.92,6.75);
  for(const y of [12.86,14.14,14.96])box('trim',ivory,g,0,y,0,6.14,.22,7.36);
  for(let j=0;j<4;j++){
   const side=frame([230.4+s*18.25,-272.27],j*Math.PI/2);
   const width=j%2?6.75:5.47,z=j%2?2.735:3.375;
   for(let k=-1;k<=1;k++){
    sash(side,k*width*.267,13.53,width*.211,.72,steel,1,z+.042);
    if(j!==2){
     sash(side,k*width*.267,6.46,width*.225,11.39,steel,1,z+.04);
     if(tier)for(const y of [3,6,9])box('trim',steel,side,k*width*.267,y,z+.097,width*.23,.075,.082);
    }
   }
  }
  const rim=(y,r)=>[g(-r,y,r),g(r,y,r),g(r,y,-r),g(-r,y,-r)];
  const low=rim(15.06,2.99),top=rim(17.38,1.59);
  for(let i=0;i<4;i++){
   const j=(i+1)%4;
   face('Danyuan roof',0x30535e,low[i],low[j],top[j],top[i]);
   beam('trim',steel,low[i],top[i],.115);
   if(tier)for(let k=1;k<6;k++)beam('trim',0x446571,low[i].clone().lerp(low[j],k/6),top[i].clone().lerp(top[j],k/6),.049);
  }
  box('trim',steel,g,0,17.41,0,3.43,.15,3.43);
  part(cream,s*5.3,14.82,-4.55,.6,3.88,1.9);
  part(steel,s*5.3,15.97,-3.58,.47,.37,.07);
  tree([230.4+s*19.4,-263.3,6.9],s+4);
  tree([230.4+s*23,-251,9.4],s+3);
  lamp(230.4+s*15.5,-260.9);
 }
 for(let j=-3;j<=3;j++){
  sash(f,j*4.32,11.13,3.92,1.65,metal,4,-1.59);
  sash(f,j*4.32,14.09,3.86,1.23,steel,3,-4.34);
 }
 // The lower screen follows the bowed south wall, including its returns.
 const curve=x=>2.07-.0177*Math.min(10.4,Math.abs(x))**2;
 const point=(x,y,d=0)=>f(x,y,curve(x)+d);
 for(let i=-10;i<10;i++){
  const x=i*1.46,r=x+1.46;
  const panel=(a,b,c,d,y,z,paint,role='trim')=>face(role,paint,point(a,y,c),point(b,y,c),point(b,z,d),point(a,z,d));
  panel(x,r,.08,.08,.16,8.61,i%4?0x173337:0x243a3c,'dining glass');
  panel(x,r,.1,.1,8.56,9.86,ivory);
  panel(x,r,.13,-.47,9.86,9.86,cream);
  panel(x,r,.16,.16,8.52,8.7,ivory);
  for(const y of [2.93,6.79])panel(x,r,.116,.116,y,y+.058,steel);
  if(Math.abs(i+.5)<2||Math.abs(Math.abs(i+.5)-7)<1.2){
   panel(x+.1,r-.1,.123,.123,.16,2.93,0x102429,'dining glass');
   panel(x+.72,x+.76,.14,.14,.16,2.93,metal);
   if(tier)for(const u of [.63,.83])part(0xbbc4b8,x+u,1.48,curve(x+u)+.19,.036,.61,.056);
  }
 }
 for(let i=-10;i<=10;i++)part(metal,i*1.46,4.41,curve(i*1.46)+.159,.088,8.46,.158);
 for(const s of [-1,1]){
  const x=14.6*s;
  part(cream,x+.49*s,4.91,curve(x),.98,9.86,.51);
  for(const d of [6.3,9.3])tree([230.4+s*d,-262.62,4.63],d>7?2:3);
 }
 for(let j=0;j<2;j++)box('paving',0xb1aea1,f,0,.081+j*.066,2.18-j*.19,28,.149+j*.033,1.43-j*.38);
 // Keep a clear route through the centre of the bicycle parking.
 if(tier){
  for(const side of [-1,1])for(let j=0;j<10;j++){
   const g=frame([230.4+side*(5.44+1.35*j),-260.1+Math.sin(j)*.31],.73+.43*Math.sin(j*2.4));
   const color=[0x3b665d,0x62889a,0x7d3b2c,0xc2ad88,0x53646d][j%5];
   for(const x of [-.54,.54]){
    const rim=(i,r)=>g(x+r*Math.cos(i*Math.PI/8),.455+r*Math.sin(i*Math.PI/8));
    for(let i=0;i<16;i++){
     const quad=[rim(i,.328),rim(i+1,.328),rim(i+1,.29),rim(i,.29)];
     face('trim',steel,...quad);face('trim',steel,...quad.reverse());
     if(tier===2&&i%4===0)beam('trim',metal,g(x,.455),rim(i,.29),.016);
    }
   }
   const tube=(x,y,u,v,c=color)=>beam('trim',c,g(x,y),g(u,v),.054);
   tube(-.54,.455,-.05,.4);tube(-.54,.455,-.129,.86);
   tube(-.05,.4,-.155,.98);tube(-.05,.4,.412,.86);tube(.54,.455,.353,1.088);
   tube(-.12,.814,.412,.86);tube(-.27,.97,-.061,.97,steel);
   beam('trim',steel,g(.353,1.088,-.28),g(.353,1.088,.28),.048);
  }
 }
 return 17.5;
}

export function scienceCourt(kit,{id,ring},plan){
 const {tier,frame,box,sash,edges,shell,face,slab,lamp,tree}=kit;
 const f=frame([-39.2,-259.2]),brick=0xa45b40,stone=0xe2dfd6,black=0x30363a;
 shell(id,ring,-.1,20.64,brick);
 for(const {f:g,w,south} of edges(ring)){
  const n=w>30?11:2,bay=w/n;
  box('trim',stone,g,0,20.54,0,w+.36,.28,.48);
  for(let j=0;j<n;j++){
   const x=(j+.5-n/2)*bay;
   for(let k=0;k<6;k++){
    if(south>.99&&!k&&j===5)continue;
    const y=k*3.44;
    box('trim',stone,g,x,y+.69,.019,bay-.65,1.41,.083);
    sash(g,x,y+2.37,bay-.84,1.86,black,5,.092);
   }
   if(tier)box(id,brick,g,x-bay/2+.16,10.31,.052,.33,20.66,.23);
  }
 }
 for(const x of [-1.68,-.56,.56,1.68])sash(f,x,1.92,1.03,2.69,black,1,.22);
 for(let i=0;i<3;i++)box('paving',0xa29c93,f,0,.18+.057*i,1.33-.2*i,6,.39+.114*i,2.9-.4*i);
 box('paving',0xbfb9aa,f,0,.105,5.52,10,.39,11.21);
 for(const s of [-1,1]){
  lamp(-39.2+12*s,-254);
  for(const dx of [9,16,23])tree([-39.2+s*dx,-255.5,dx===9?11.2:9.4],dx===9?6:2);
 }
 ground(kit,plan,.389);
 for(const [i,rim] of plan.basins.entries()){
  const water=plan.water[i],h=i?.76:.566;
  slab('granite',0xc3b29c,rim,h,[water]);
  slab('still water',0x425f4d,water,h-.083);
  for(const [r,outer] of [[rim,true],[water,false]]){
   for(const {f:g,w} of edges(r)){
    const a=outer?w/2:-w/2;
    face('granite',0xb5a38c,g(-a,.03),g(a,.03),g(a,h),g(-a,h));
   }
  }
 }
 for(const [x,z,theta] of [[-45.63,-241.4,-1.29],[-34.3,-240.66,1.38],[-39.2,-244.93,.33]]){
  const g=frame([x,z],theta);
  box('granite',0xcbbca9,g,0,.812,0,2.46,.11,.47);
  for(const a of [-.89,.89])box('granite',0xa89c8c,g,a,.565,0,.207,.414,.396);
 }
 sundial(kit,plan.centre);
 return 20.68;
}

function sundial({tier,frame,box,face,beam},centre){
 const f=frame(centre),pi=Math.PI,pink=0xb39f8c,grey=0x8b8780;
 // Tapered plinth with a carved lotus foot and projecting cap.
 const course=(y,r)=>[f(-r,y,r),f(r,y,r),f(r,y,-r),f(-r,y,-r)];
 let base=course(.37,.624);
 for(const [y,r] of [[.508,.624],[.614,.516],[.621,.47],[.695,.47],[.73,.381],[.73,.333],[1.578,.333],[1.578,.503],[1.725,.503],[1.725,.329],[1.82,.329],[1.916,.24]]){
  const top=course(y,r);
  for(let j=0;j<4;j++){
   const k=(j+1)%4;
   face('granite',pink,base[j],base[k],top[k],top[j]);
  }
  base=top;
 }
 face('granite',pink,...base);
 for(let i=0;i<4;i++){
  const g=frame(centre,i*pi/2);
  for(let k=-5;k<=5;k++){
   const petal=(s,t)=>g((k+s)*(.11-.019*t),.512+.102*t,.623-.102*t);
   const middle=g(k*.101,.593,.603);
   const pts=[petal(-.47,.24),petal(-.17,0),petal(.17,0),petal(.47,.24),petal(.32,.73),petal(0,1),petal(-.32,.73)];
   for(let j=0;j<pts.length;j++)face('granite',0xc3b1a1,pts[j],pts[(j+1)%pts.length],middle);
  }
 }
 box('granite',grey,f,0,1.933,0,.45,.035,.28);
 // Flared stone saddle, with five spirals on each face.
 const arch=(a,r,z)=>f(Math.sin(a)*r,2.52-Math.cos(a)*r,z);
 for(let i=-12;i<12;i++){
  const a=i*.065,b=a+.065;
  for(const z of [.127,-.127]){
   const pts=[arch(a,.58,z),arch(b,.58,z),arch(b,.41,z),arch(a,.41,z)];
   face('granite',0x59544d,...(z>0?pts:pts.reverse()));
  }
  for(const r of [.41,.58]){
   const z=r>.5?.127:-.127;
   face('granite',grey,arch(a,r,z),arch(a,r,-z),arch(b,r,-z),arch(b,r,z));
  }
 }
 for(const s of [-1,1]){
  const a=s*.78,z=s*.127;
  face('granite',grey,arch(a,.58,z),arch(a,.58,-z),arch(a,.41,-z),arch(a,.41,z));
  for(let k=-2;k<=2;k++){
   const center=arch(.304*k,.495,z);
   const spiral=t=>{
    const r=.009+t*.067,angle=t*2.82*pi+.28*k;
    return center.clone().add(f(Math.cos(angle)*r,Math.sin(angle)*r,.012*s).sub(f(0,0)));
   };
   const n=tier?28:13;
   for(let j=0;j<n;j++)beam('volute',0xbab6b0,spiral(j/n),spiral((j+1)/n),.03);
  }
 }
 // Equatorial plate. The two faces, edge bevels and pin are solid geometry.
 const tilt=31.3*pi/180,c=Math.cos(tilt),s=Math.sin(tilt);
 const disk=(a,r,z)=>f(Math.cos(a)*r,2.492+c*r*Math.sin(a)+s*z,-s*r*Math.sin(a)+c*z);
 const n=tier?96:56;
 for(let i=0;i<n;i++){
  const a=i*2*pi/n,b=(i+1)*2*pi/n;
  for(const sign of [-1,1]){
   const [u,v]=sign>0?[a,b]:[b,a];
   face('dial',0x98928b,disk(0,0,.06*sign),disk(u,.499,.06*sign),disk(v,.499,.06*sign));
   face('granite',grey,disk(u,.51,.046*sign),disk(v,.51,.046*sign),disk(v,.499,.06*sign),disk(u,.499,.06*sign));
  }
  face('granite',grey,disk(a,.51,-.046),disk(b,.51,-.046),disk(b,.51,.046),disk(a,.51,.046));
 }
 for(let i=0;i<12;i++){
  const a=i*pi/6,b=(i+1)*pi/6;
  const pin=(t,y)=>disk(t,y>.1?.007:.011,y);
  face('gnomon',0x635c52,pin(a,.048),pin(b,.048),pin(b,.44),pin(a,.44));
  face('gnomon',0xa69b86,pin(a,.44),pin(b,.44),disk(0,0,.44));
 }
}
