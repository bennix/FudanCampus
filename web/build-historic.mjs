// West campus exterior studies. All coordinates are in the existing campus
// frame (north is -Z). Shells seal interiors, trim and garden paths do not.
export function historicDistrict({garden,tier,box,frame,face,slab,shell,edges,pane,sash,beam,tuft,tree,planeTree,hedge,lamp,v}){
 const white=0xeeeade,grey=0xa59d91,tiles=0x39434a,wood=0x75372a,red=0x913d26,ink=0x302b26;
 const trim=(f,x,y,z,w,h,d,color=white)=>box('trim',color,f,x,y,z,w,h,d);
 const pave=(f,x,y,z,w,h,d,color=grey)=>box('paving',color,f,x,y,z,w,h,d);
 const sub=(f,x,z)=>((a,y,b=0)=>f(x+a,y,z+b));
 const pi=Math.PI;
 function lathe(group,f,profile,color,sides=tier?24:12){
  const pt=([y,r],a)=>f(r*Math.sin(a),y,r*Math.cos(a));
  for(let i=1;i<profile.length;i++)for(let j=0;j<sides;j++){
   const a=j*2*pi/sides,b=(j+1)*2*pi/sides;
   face(group,color,pt(profile[i-1],a),pt(profile[i-1],b),pt(profile[i],b),pt(profile[i],a));
  }
 }
 // Swept tile courses with rising corners, a short hip, and recessed gable.
 function roof(f,w,d,y,rise,hip,paint=tiles,lift=.42){
  const cols=tier===2?Math.ceil(w/.135):10,rows=tier?7:4;
  const at=(u,t,s)=>f(u*(w-hip*t),y+rise*(.45*t+.55*t*t)+lift*Math.abs(u)**6*(1-.7*t),s*d*(1-t));
  for(const side of [-1,1]){
   const pt=(i,j)=>at(side*(2*i/cols-1),j/rows,side);
   for(let i=0;i<cols;i++){
    for(let j=0;j<rows;j++)face('tiles',paint,pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1));
    beam('tiles',paint,pt(i,0),pt(i+1,0),.21);
    if(tier===2)for(let j=0;j<rows;j++)beam('tiles',paint,pt(i,j),pt(i,j+1),.081);
   }
   // Under-eaves and the tiled return at each end.
   const a=at(side,0,1),b=at(side,0,-1),top=at(side,1,1);
   const c=f(side*(w-hip*.55),y+.28*rise,0);
   const gable=rise>2.39;
   for(const s of [-1,1]){
    for(let i=0;i<rows;i++){
     const p=at(side,i/rows,s),q=at(side,(i+1)/rows,s);
     if(!gable)face('bridge eave',paint,p,q,c);
     beam('tiles',paint,p,q,.14);
     if(gable){
      const edge=t=>f(side*(w-hip),y+.96*rise*t,s*d*(1-t));
      face('bridge eave',paint,p,q,edge((i+1)/rows),edge(i/rows));
     }
    }
   }
   if(!gable)face('bridge eave',paint,a,b,c);
   beam('tiles',paint,top,top.clone().add(v(side*.22,lift*.56,0)),.17);
  }
  beam('tiles',paint,at(-1,1,1),at(1,1,1),.26);
  trim(f,0,y-.11,0,2*w-1,.14,2*d-.62,wood);
 }
 // https://news.fudan.edu.cn/2019/0606/c1060a97143/page.htm
 function japan({ring}){
  shell('48',ring,-.12,7.58,white);
  const south=frame([-233,-42.48]);
  for(const {f,w,south:normal} of edges(ring)){
   if(w<2)continue;
   const count=Math.round(w/2.02),step=w/count;
   trim(f,0,.52,.08,w,.5,.18,grey);
   for(let j=0;j<count;j++){
    const x=(j+.5-count/2)*step;
    trim(f,x-step/2+.09,4,.16,.17,7.18,.36);
    for(const y of [2.05,5.54]){
     if(normal>.95&&y<3&&x>3&&x<7.4)continue;
     sash(f,x,y,step*.63,2.19,0x4a4942,3,.079);
     if(tier)for(const dy of [-.52,0])pane(f,x,y+dy,.13,step*.65,.049,ink);
    }
    if(tier&&normal>.95&&x<3){
     trim(f,x,4.24,.28,step,.075,.08,wood);
     for(let k=-4;k<=4;k++)trim(f,x+k*.18,3.91,.26,.036,.7,.038,wood);
    }
   }
   trim(f,0,3.55,.12,w,.19,.27);
   trim(f,0,7.37,.22,w,.21,.52);
  }
  roof(frame([-233,-49]),10.83,7.15,7.6,2.34,2.65,0x505958,.39);
  const portal=sub(south,5.03,0);
  // The east gable is taller than the ridge of the long west wing.
  const wing=(u,y,z)=>portal(-z,y,u-6.23);
  roof(wing,7.13,4.33,7.68,3.15,1.03,0x454e52,.48);
  for(const s of [-1,1]){
   const g=frame([-227.97,-48.71+s*6.13],s>0?0:pi);
   face('trim',white,g(-4.22,7.58),g(4.22,7.58),g(0,10.78));
   for(let j=-10;j<=10;j++){
    const h=2.66-Math.abs(j)*.224;
    trim(g,.34*j,7.6+h/2,.05,.038,h,.05,0x70665b);
   }
   sash(g,0,8.47,2,.98,wood,5,.12);
  }
  for(let i=0;i<3;i++)pave(portal,0,.325+i*.13,1.48,6.78-i*.64,.15,3.36-i*.46);
  sash(portal,0,2.02,3.53,2.77,ink,5,.4);
  for(const x of [-2.33,-1.96,1.96,2.33])trim(portal,x,2.18,1.74,.26,3.05,.28);
  trim(portal,0,3.63,1.28,5.4,.35,2.4);
  trim(portal,0,3.63,2.51,3.3,.36,.075,wood);
  roof(sub(portal,0,1.32),3.11,1.55,3.94,.71,1.23,tiles,.27);
  return 10.92;
 }
 // The former museum is the H-shaped Yizhu Hall (now the alumni hall).
 // https://alumni.fudan.edu.cn/52/90/c29410a414352/page.htm
 function yizhu(){
  const f=frame([-289.6,-61.6],pi);
  box('39',white,f,0,3.31,0,9.2,6.86,8.4);
  roof(f,5.98,5.06,6.8,2.04,1.18);
  for(const s of [-1,1]){
   box('39',0xbab8ae,f,s*6.79,3.31,0,4.7,6.86,12.8);
   const wing=(x,y,z)=>f(6.79*s-z,y,x);
   roof(wing,7.29,3.06,6.85,2.46,1.38,tiles,.43);
   const side=frame([-289.6-s*9.15,-61.6],s*pi/2);
   for(const x of [-4.4,-2.2,0,2.2,4.4])for(const y of [1.95,5.17])sash(side,x,y,1.28,1.93,wood,3);
  }
  for(const dir of [-1,1]){
   const g=frame([-289.6,-61.6],dir===1?pi:0);
   for(const x of [-3.46,-1.18,1.18,3.46]){
    for(const y of [2.02,5.16])if(y>3||Math.abs(x)>2)sash(g,x,y,1.64,1.88,wood,3,4.28);
    if(x!==1.18)trim(g,x-1.12,3.53,4.43,.23,6.41,.37,0xaaa89c);
   }
   trim(g,0,3.48,4.32,9.15,.22,.31,grey);
   trim(g,0,1.53,4.3,2.34,2.87,.2,0x503025);
   trim(g,0,3.09,4.45,2.54,.45,.12,ink);
   trim(g,0,1.51,4.415,.047,2.67,.08,ink);
   for(const x of [-.18,.18])trim(g,x,1.46,4.47,.043,.39,.072,0xcd9f60);
   for(const s of [-1,1]){
    const wing=sub(g,6.79*s,6.4);
    for(const x of [-1.05,1.05]){
     for(const y of [2,5.16])sash(wing,x,y,1.53,1.88,0x482c22,3);
     trim(wing,x,3.52,.09,1.83,.69,.19,white);
    }
    for(const x of [-2,0,2])trim(wing,x,3.48,.16,.2,6.58,.3);
    face('trim',0xe2dbca,wing(-3.05,6.84,-.46),wing(3.05,6.84,-.46),wing(0,9.32,-.46));
    for(const x of [-2.53,2.53])beam('timber',wood,wing(x,6.92,-.42),wing(0,9.13,-.42),.18);
    trim(wing,0,7.24,-.34,4.45,.13,.16,wood);
    trim(wing,0,.33,.09,4.84,.6,.3,grey);
    pave(g,s*4.07,.32,6.31,4.1,.51,1.68,white);
    hedge(-289.6+s*4.08-1.72,-61.6-dir*6.3,3.45,1.07,true);
   }
   for(let j=0;j<3;j++)pave(g,0,.08+j*.115,5.47,4.1-j*.3,.13,2.73-j*.57);
  }
  for(const x of [-301.7,-277.2])planeTree([x,-71.6,11.9],6,false);
  return 9.61;
 }
 // 2025 A block. East-facing exhibition entrance along the pedestrian lane.
 // https://news.fudan.edu.cn/2025/0519/c4a145424/page.htm
 function history({ring}){
  const brick=0x777875,steel=0x33424b;
  shell('H01',ring,-.12,12.75,brick,0x788454);
  for(const {f,w,south} of edges(ring)){
   trim(f,0,12.79,0,w,.29,.31,0x535955);
   if(w<4||south===0&&Math.abs(f(0,0).x+344)<.01)continue;
   const bays=Math.floor(w/2.29),step=w/bays;
   for(let j=0;j<bays;j++){
    const x=(j+.5-bays*.5)*step;
    for(let k=0;k<3;k++){
     const y=2.25+k*3.99;
     const w1=k===2&&south!==0?step*.9:step*.52;
     sash(f,x,y,w1,2.41,steel,2,.046);
     for(const s of [-1,1])trim(f,x,y+s*1.44,.09,w1+.13,.34,.19,0xc5c4ba);
     trim(f,x-step*.44,y,.11,.51,4,.32,brick);
    }
   }
  }
  const f=frame([-344,-114],-pi/2);
  for(const s of [-1,1]){
   trim(f,6.92*s,6.4,.35,2.11,12.78,.96,brick);
   trim(f,5.41*s,6.36,.19,.46,12.66,.4,steel);
  }
  for(const y of [2.14,6.25,10.09])sash(f,0,y,10.61,2.99,steel,13,.11);
  trim(f,0,4.08,.58,11.61,.33,2.87,steel);
  trim(f,0,11.98,.24,11.34,.4,.64,0xc8c7c0);
  for(let j=-17;j<=17;j++)trim(f,.302*j,6.24,.36,.074,3.24,.43,steel);
  for(let i=-2;i<=2;i++){
   trim(f,i*1.87,2.21,.23,.094,3.18,.26,steel);
   if(i!==0)trim(f,i*1.87-Math.sign(i)*.18,1.76,.37,.055,.75,.12,0xb9a88a);
  }
  trim(f,0,3.04,.31,10.75,.093,.14,steel);
  for(let i=0;i<3;i++)pave(f,0,.104+i*.114,1.3,11.8,.13,2.75-i*.56);
  for(const z of [-128,-101,-85]){
   const g=frame([-343,z]);
   trim(g,-5.8,13.41,0,5.53,1.34,5.29,grey);
   for(let j=0;j<4;j++)trim(g,-6.82+(j%2)*1.87,14.31,(j<2?-1:1)*1.15,1.42,.72,1.42,steel);
   hedge(-342.34,z,2.1,.74,true);lamp(-341.3,z+2.6);
  }
  return 13.23;
 }
 // Reconstructed gate at the west edge of Yan Garden. Three steps and
 // paired ramps, a timber grille and the curved garden wall.
 // https://www.fudan.edu.cn/2019/0424/c426a95980/page.htm
 function oldGate(){
  const f=frame([-259.2,-41.6]);
  pave(f,0,.31,0,11,.72,1.9,0x908c82);
  for(const s of [-1,1]){
   const g=frame([-259.2,-41.6],s===1?0:pi);
   for(let i=0;i<3;i++)pave(g,0,.17+i*.134,1.57-i*.19,3.76,.19,1.29-i*.38,0xb8b3a5);
   for(const x of [-2.59,2.59])face('paving',0xbab4a7,g(x-.7,.676,.94),g(x-.7,.115,2.26),g(x+.7,.115,2.26),g(x+.7,.676,.94));
   trim(f,s*4.41,2.21,0,2.22,3.78,.71);
   trim(f,s*4.41,.64,0,2.29,.83,.91,0x898a82);
   trim(f,s*4.41,1.17,0,2.36,.17,.95,grey);
   trim(f,s*4.41,4.13,0,2.42,.24,1.07,tiles);
   for(let j=0;j<13;j++)beam('tiles',tiles,f(s*(3.38+j*.18),4.26,-.63),f(s*(3.38+j*.18),4.26,.63),.13);
   for(const x of [1.74,3.26]){
    box('timber',red,f,s*x,2.74,0,.29,4.22,.33);
    trim(f,s*x,.78,0,.39,.29,.46,grey);
   }

   for(const x of [-5.18,-3.61,3.61,5.18])trim(g,x,2.66,.376,.09,2.46,.098,0xd7d2c6);
   for(const y of [1.45,3.85])for(const x of [-4.39,4.39])trim(g,x,y,.385,1.61,.13,.082,0xd4d0c6);
   // Bronze seal and the two faces of the name board.
   const medal=(u,h,w)=>g(u,1.91-w,h+.15);
   lathe('seal',medal,[[0,.54],[.061,.54],[.073,.51],[.073,.005]],0x80502e,32);
   trim(g,0,4.37,.41,3.24,.92,.1,0x352921);
   for(const y of [3.96,4.78])trim(g,0,y,.477,3.21,.041,.025,0xb28447);
   lamp(-259.2+s*5.31,-37.2);
   hedge(-259.2+s*7.21-1.52,-38.7,3.2,1.26);
   for(let i=0;i<3;i++)tree([-259.2+s*8.18,-34+5*i,7.96-i*.42],i+3);
  }
  for(const y of [.9,2.83,3.1,3.79,4.19,4.8])box('timber',wood,f,0,y,0,6.53,y>3.36?.28:.12,y>3.36?.77:.18);
  for(let j=-16;j<=16;j++)box('timber',j%2?wood:red,f,j*.191,1.94,0,.072,2.53+.19*Math.cos(j*.38),.113);
  for(let j=-8;j<=8;j++){
   trim(f,j*.364,4.91,0,.24,.23,2.42,wood);
   trim(f,j*.364,4.85,0,.12,.15,2.52,0xc5965a);
  }
  roof(f,5.96,1.51,5.14,.87,1.88,0x28333b,.68);
  const arc=a=>[-264.63-5.1*Math.sin(a),-36.5-5.1*Math.cos(a)];
  for(let i=0;i<12;i++){
   const [x,z]=arc(i*pi/12),[X,Z]=arc((i+1)*pi/12);
   const section=frame([(x+X)/2,(z+Z)/2],Math.atan2(Z-z,X-x));
   trim(section,0,1.37,0,1.41,2.91,.43);
   trim(section,0,2.87,0,1.51,.19,.68,tiles);
   if(i%3===0)trim(section,0,1.69,0,.82,.97,.49,0x716f63);
  }
 }
 function stone(x,y,z,r,h,seed){
  const count=tier?8:5,angle=seed*2.4;
  const ring=(j,k)=>{
   const a=j*2*pi/count+angle+.15*k;
   const radius=r*[.81,1,.72,.14][k]*(1+.15*Math.sin(j+seed+k));
   return v(x+Math.cos(a)*radius+h*.053*k,y+h*([0,.36,.82,1][k]+.061*Math.sin(j*2+seed)),z+Math.sin(a)*radius*.84);
  };
  for(let i=0;i<count;i++)for(let k=0;k<3;k++)
   face('rock', [0x95938a,0x7e8076,0xb8b5a7,0x9c9c91][(i+seed)%4],ring(i,k),ring(i,k+1),ring((i+1)%count,k+1),ring((i+1)%count,k));
  for(let i=0;i<count;i++)face('rock',grey,ring(i,3),v(x+h*.16,y+h,z),ring((i+1)%count,3));
 }
 function pond(){
  slab('lawn',0x75944a,garden.grass[0],.105,garden.grass.slice(1));
  slab('still water',0x316567,garden.pond,.013);
  let seed=0;
  for(const {f,w} of edges(garden.pond)){
   const count=Math.ceil(w/.78);
   for(let j=0;j<count;j++){
    const p=f(w*((j+.5)/count-.5),0,-.09);
    if(Math.abs(p.z+29)<1.39)continue;
    const r=.41+.2*Math.pow(Math.sin(seed*1.6),2);
    stone(p.x,-.09,p.z,r,r*(.87+.51*Math.sin(seed*4)**2),seed++);
    if(j%2===0)tuft(f(w*(j/count-.5),.34,-.48),.68,.53,0x537031,4);
   }
  }
  // The low arch spans the narrow waist. Top faces form the walk surface.
  const p=(x,z,y)=>v(-214+x,.148+.71*(1-(x/4)**2)+y,-29+z);
  const count=tier?36:16;
  for(let j=0;j<count;j++){
   const x=-4+8*j/count,b=x+8/count;
   face('bridge',j%2?0x81472d:0x764027,p(x,1,0),p(b,1,0),p(b,-1,0),p(x,-1,0));
   for(const s of [-1,1]){
    face('bridge',grey,p(x,s,0),p(x,s,-.22),p(b,s,-.22),p(b,s,0));
    for(const h of [.16,.52,.66])beam('timber',h===.66?0xbf713a:0x934722,p(x,.94*s,h),p(b,.94*s,h),.145);
   }
  }
  for(const s of [-1,1])for(let i=-4;i<=4;i++)beam('timber',wood,p(i,.94*s,.015),p(i,.94*s,.67),.116);
  for(let i=0;i<43;i++){
   const x=-214+Math.sin(i*4.4)*2.68,z=(i%2?-33.49:-24.03)+Math.cos(i*2.3)*1.39;
   const r=.16+.14*Math.sin(9*i)**2;
   const pad=frame([x,z],i*2.4);
   for(let j=1;j<9;j++){
    const a=t=>pad(Math.sin(t*.698)*r,.053+.016*Math.sin(t+i),Math.cos(t*.698)*r);
    face('flower',i%2?0x609046:0x668c4b,pad(0,.036),a(j),a(j+1));
    if(i%6===0)face('flower',0xe4a1ac,pad(0,.05),pad(.14*Math.sin(j),.22,.14*Math.cos(j)),pad(.14*Math.sin(j+1),.22,.14*Math.cos(j+1)));
   }
  }
  for(let i=0;i<13;i++){
   const x=-214+Math.sin(i)*3.33,z=-35.6-Math.cos(i*2)*.94;
   stone(x,.09,z,.79+.23*Math.cos(i),.78+1.57*Math.sin(i*3.8)**2,i);
  }
  for(let i=0;i<14;i++){
   if(i===3||i===4)continue;
   const a=i*.476;
   tuft(v(-204.9+3.46*Math.cos(a),.77,-33.65+3.23*Math.sin(a)),1.13,.88,0x426c2a,6);
   if(i<8)tuft(v(-217+i,.61,-36.96),1.46,1.09,0x46702d,6);
  }
  for(let j=0;j<5;j++){
   const x=-212.4+j*.125;
   face('bridge waterfall',j%2?0x97bdb5:0x709898,v(x,.064,-33.93),v(x+.15,.064,-33.93),v(x+.15,1.48,-35.14),v(x,1.48,-35.14));
  }
 }
 function belfry(){
  // https://gsao.fudan.edu.cn/2d/a1/c1792a11681/page.htm
  const f=frame([-204.9,-33.65]);
  for(let i=0;i<10;i++)stone(-204.9+Math.sin(i*2.4)*2.21,-.04,-33.65+Math.cos(i*2.4)*2.21,.92,1.16,i);
  pave(f,0,.68,0,5.15,1.23,4.93);
  for(let j=0;j<7;j++)pave(f,0,.18+j*.17,4.11-j*.28,1.94,.19,.34);
  for(const x of [-1.75,1.75])for(const z of [-1.75,1.75]){
   trim(f,x,3.23,z,.32,3.87,.32);
   beam('trim',white,f(x,4.26,z),f(x*.52,5.02,z),.32);
   beam('trim',white,f(x,4.26,z),f(x,5.02,z*.52),.32);
  }
  trim(f,0,5.11,0,4.64,.28,4.64);
  roof(f,2.54,2.54,5.38,1.06,2.22,0x984537,.08);
  const suspended=(x,y,z)=>f(x,1.19+y*.779,z);
  lathe('bell',suspended,[[2.76,.68],[2.86,.69],[2.98,.6],[3.24,.56],[4.12,.5],[4.36,.38],[4.51,.14],[5.1,.09]],0x63503c);
  for(const y of [3.02,3.19,3.82,4.08])lathe('bell',suspended,[[y,.594-(y-3)*.069],[y+.046,.595-(y-3)*.069]],0xa08960);
  stone(-207.14,.14,-31.22,.95,.88,7);
 }
 for(const [key,height,color] of [['walks',.141,0xbcb49e],['access',.111,0x969891],['museum',.105,0xb7b7ad]]){
  for(const [outer,...holes] of garden[key])slab('paving',color,outer,height,holes);
 }
 pave(frame([-228,-40.15]),0,.206,0,3.61,.16,3.24);
 oldGate();pond();belfry();
 for(const [i,[x,z,h]] of [
  [-246,-40,10],[-244,-27,9],[-242,-17,13],[-232,-16,10],[-229,-23,6],[-224,-15,9],
  [-221,-36,8],[-215,-41,11],[-209,-39,11],[-203,-39,13],[-198,-31,8],[-199,-19,12],
  [-206,-16,9],[-211,-14,8],[-247,-15,9],[-253,-18,11]
 ].entries())(i%3===0?planeTree:tree)([x,z,h],i,false);
 for(let i=0;i<13;i++){
  const x=-218.6+i*1.94;
  tuft(v(x,1.72,-40+.74*Math.sin(i*7)),2.56,2.22,0x386039,7);
 }
 for(let j=0;j<9;j++)hedge(-248+j*5.4,-14.57,5.11,1.08,j%2===0);
 for(const [x,z] of [[-243,-35.8],[-227,-21],[-221,-18],[-222,-40],[-206,-21],[-198,-24],[-250,-34]])lamp(x,z);
 // Upright bamboo canes on the western garden path.
 for(let i=0;i<(tier?42:12);i++){
  const x=-247.3+Math.sin(i*2.3)*1.08,z=-27+Math.cos(i)*5.36,h=3.7+1.33*Math.cos(i*4.2);
  beam('Tree bark',0x728042,v(x,.05,z),v(x+.27,h,z),.066);
  for(let k=0;k<3;k++)tuft(v(x+.3*Math.sin(i+k),h-.44*k,z),.76,.4,0x59803d,3);
 }
 return {'39':yizhu,'48':japan,H01:history};
}
