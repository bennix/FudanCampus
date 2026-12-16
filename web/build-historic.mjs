import {gateSeal} from './build-gate-seal.mjs';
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
 // North elevation of Yizhu Hall, seen from the lawn. The two wings
 // have a short tiled skirt below each decorated triangular gable.
 // https://alumni.fudan.edu.cn/52/90/c29410a414352/page.htm
 function yizhu(){
  const f=frame([-289.6,-61.6],pi);
  const plaster=0xe5e0d3,stone=0x858181,brick=0x85858a,sashRed=0x71382e,tile=0x454544;
  box('39',plaster,f,0,2.77,0,9.2,5.78,8.4);
  roof(f,5.98,5.06,5.63,1.96,1.18,tile,.42);
  for(let i=-1;i<=1;i++){
   trim(f,i*3.34,7.73,0,.24,.42,.28,tile);
   trim(f,i*3.34,7.96,0,.37,.073,.37,tile);
  }
  for(const s of [-1,1]){
   box('39',plaster,f,s*6.79,2.77,0,4.7,5.78,12.8);
   const wing=(x,y,z)=>f(6.79*s-z,y,x);
   roof(wing,7.29,3.06,5.68,2.69,1.02,tile,.44);
   const side=frame([-289.6-s*9.15,-61.6],s*pi/2);
   for(const x of [-4.4,-2.2,0,2.2,4.4])for(const y of [1.81,4.42])sash(side,x,y,1.28,1.66,sashRed,3);
  }
  function window(g,x,y,w,h,n){
   trim(g,x,y,.083,w+.131,h+.126,.16,sashRed);
   pane(g,x,y,.181,w,h,0x78817a);
   for(let j=1;j<n;j++)trim(g,x+w*(j/n-.5),y,.198,.058,h,.055,sashRed);
   for(const dy of [.26,-.37])trim(g,x,y+h*dy,.199,w,.05,.06,sashRed);
   if(tier)for(let i=0;i<n;i++)trim(g,x+w*((i+.5)/n-.5),y+.38*h,.199,.032,h*.239,.052,sashRed);
   trim(g,x,y-h*.5-.087,.139,w+.233,.074,.24,stone);
  }
  function gable(g){
   const wall=sub(g,0,.075);
   face('trim',plaster,wall(-2.8,5.62),wall(2.8,5.62),wall(0,8.24));
   for(const s of [-1,1]){
    beam('trim',0x726461,wall(2.65*s,5.99,.06),wall(0,8.23,.06),.16);
    beam('tiles',tile,wall(2.87*s,5.87,.17),wall(0,8.38,.17),.17);
    if(tier)for(let i=0;i<3;i++){
     const y=6.67+i*.24;
     trim(g,s*(.95-i*.27),y,.14,.35,.095,.06,0xa18c8a);
     trim(g,s*(.79-i*.27),y+.088,.14,.069,.155,.06,0xa18c8a);
    }
   }
   trim(g,0,6.61,.148,3.43,.103,.11,0x958082);
   trim(g,0,7.2,.154,1.07,.085,.12,0xa18c8a);
   trim(g,0,8.39,.13,.15,.29,.23,tile);
   // Curved run of the little hip roof with a raised outer edge.
   const cols=tier===2?43:16;
   const p=(i,t)=>{
    const a=i*2/cols-1;
    return g(a*(3.11-.82*t),5.62+.86*t+(.58-.28*t)*a**6,1.02-.97*t);
   };
   for(let i=0;i<cols;i++){
    face('bridge eave',tile,p(i,0),p(i+1,0),p(i+1,1),p(i,1));
    beam('tiles',tile,p(i,0),p(i+1,0),.14);
    if(tier)beam('tiles',0x575550,p(i,0),p(i,1),.079);
    if(tier&&i%2===0)beam('timber',sashRed,p(i,0).add(v(0,-.076,0)),g(5.1*(i/cols-.5),5.49,.04),.073);
   }
   for(const i of [0,cols])beam('tiles',tile,p(i,0),p(i,1),.17);
  }
  // Carved stone lions on square plinths. Stack tapered rings to give the
  // head, muzzle, mane, paws and seated haunches independent silhouettes.
  function lion(g){
   const rock=0x76736c,mane=0x58574e;
   for(const [y,w,h] of [[.205,.62,.19],[.439,.49,.29],[.64,.56,.12]])trim(g,0,y,0,w,h,w,rock);
   const form=(x,y,z,r,h,col=rock)=>lathe('carving',sub(g,x,z),[
    [y-h,.01],[y-h*.66,r*.8],[y,r],[y+h*.76,r*.72],[y+h,.009]],col,tier?10:6);
   form(0,.98,-.032,.205,.33);
   form(0,1.326,0,.244,.253,mane);
   form(0,1.32,.138,.186,.16);
   form(0,1.303,.283,.071,.052,mane);
   if(tier){
    trim(g,0,.45,.262,.31,.194,.041,0x626058);
    trim(g,0,1.239,.278,.17,.03,.028,0x393936);
    form(0,1.193,.213,.124,.057);
    for(let j=0;j<9;j++){
     const a=j*Math.PI/8;
     form(.226*Math.cos(a),1.332+.207*Math.sin(a),.157,.062,.07);
    }
   }
   for(const s of [-1,1]){
    form(s*.158,.827,-.068,.102,.15);
    form(s*.108,.952,.144,.082,.241);
    form(s*.116,.755,.196,.094,.069);
    form(s*.159,1.479,.065,.077,.085);
    if(tier){
     form(s*.087,1.386,.274,.028,.028,0x383832);
     for(let j=0;j<4;j++)form(s*.208,1.15+j*.095,.108,.057,.06);
    }
   }
  }
  for(const dir of [-1,1]){
   const g=frame([-289.6,-61.6],dir===1?pi:0),c=sub(g,0,4.2);
   trim(c,0,2.89,.055,9.12,.153,.244,stone);
   trim(c,0,5.42,.195,9.17,.15,.44,plaster);
   trim(c,0,2.615,.07,3.07,.159,.247,0xbdb49f);
   // Unlettered tablet over the historic door.
   trim(c,0,2.97,.169,1.83,.38,.078,0x413d32);
   window(c,0,4.32,1.255,1.33,4);
   for(const s of [-1,1]){
    window(c,s*.995,4.32,.405,1.33,2);
    window(c,s*2.68,4.32,1.64,1.33,4);
    window(c,s*2.68,1.51,1.64,1.47,4);
    for(const x of [1.52,3.76,4.37])trim(c,s*x,2.81,.169,.235,5.45,.36,plaster);
    trim(c,2.69*s,3.043,.093,1.91,.68,.178,stone);
    trim(c,2.69*s,3.043,.193,1.71,.51,.071,plaster);
    // A pair of panelled timber doors with a narrow lattice on each side.
    trim(c,.351*s,1.37,.114,.687,1.685,.195,0x793c37);
    if(tier)for(const y of [.93,1.725]){
     trim(c,.351*s,y,.22,.535,.648,.035,0x542c2b);
     trim(c,.351*s,y,.248,.47,.584,.046,0x85413c);
    }
    trim(c,.086*s,1.412,.29,.029,.249,.05,0xb5a06f);
    trim(c,.83*s,1.434,.174,.149,1.974,.286,plaster);
    window(c,1.116*s,1.803,.31,.69,2);
    trim(c,1.392*s,1.52,.131,.166,2.14,.263,plaster);
    const wing=sub(g,s*6.79,6.4);
    for(const x of [-1.043,1.043]){
     for(const y of [1.52,4.32])window(wing,x,y,1.265,1.39,3);
     trim(wing,x,3.03,.098,1.62,.696,.21,stone);
     trim(wing,x,3.03,.217,1.45,.49,.048,plaster);
    }
    for(const x of [-2.12,0,2.12])trim(wing,x,2.81,.155,.265,5.51,.378,plaster);
    trim(wing,-s*1.937,2.74,.269,1.075,5.24,.38,brick);
    trim(wing,-s*1.937,5.158,.52,1.14,.146,.23,plaster);
    trim(wing,0,5.47,.24,4.8,.21,.59,plaster);
    gable(wing);
   }
   trim(c,0,2.31,.19,2.926,.18,.38,plaster);
   for(let j=0;j<4;j++)pave(g,0,.126+j*.054,5.76-j*.148,3.52-.064*j,.144+j*.108,3.09-j*.296,0x797875);
  }
  // Paired, curving stone beds open onto the crosswalk and the lawn.
  for(const s of [-1,1]){
   lion(sub(f,s*1.65,6.864));
   const pt=(i,y,dr=0)=>{
    const t=i*pi/24;
    return f(s*(3.58-(1.627+dr)*Math.cos(t)),y,5.71+(1.83+dr)*Math.sin(t));
   };
   for(let i=0;i<12;i++){
    for(const [bottom,top,extra] of [[.04,.59,0],[.59,.69,.059]]){
     const side=[pt(i,bottom,extra),pt(i+1,bottom,extra),pt(i+1,top,extra),pt(i,top,extra)];
     if(s<0)side.reverse();
     face('trim',plaster,...side);
     const cap=[pt(i,top,extra),pt(i+1,top,extra),pt(i+1,top,-.18),pt(i,top,-.18)];
     face('trim',plaster,...(s>0?cap:cap.reverse()));
    }
   }
   trim(f,s*4.12,.351,7.428,1.12,.59,.25,plaster);
   trim(f,s*4.12,.65,7.45,1.156,.11,.305,plaster);
   for(let i=0;i<15;i++){
    const x=2.309+i*.47,h=i<5?1.51+.16*Math.sin(i*1.7):1.15+.16*Math.cos(i);
    for(const z of [5.61,6.92])tuft(f(s*x,h*.59,z-(i<3?.57:0)),.748,h*.645,i%3?0x385226:0x566e30,tier?7:4);
    if(i<4)tuft(f(s*(x+.31),1.995+.163*Math.sin(i*2),5.45),.82,.982,0x415629,tier?6:4);
   }
  }
  for(const x of [-302.8,-276.35])planeTree([x,-70.5,12.52],6,false);
  for(const x of [-298,-295,-292,-285,-281])tree([x,-52.5,11.6+Math.sin(x)*1.46],6);
  return 8.61;
 }
 // 2025 Fudan Yuan A block. Local +Z points east, +X north along the lane.
 // https://news.fudan.edu.cn/2025/0514/c5a145355/page.htm
 function history({ring}){
  const brick=0x696971,steel=0x253043,shadow=0x17202c,ivory=0xe6e2d8;
  shell('H01',ring,-.12,12.75,brick,0x788454);
  const f=frame([-344,-114],-pi/2);
  const masonry=(x,y,z,w,h,d)=>box('H01',brick,f,x,y,z,w,h,d);
  const metal=(x,y,z,w,h,d,color=steel)=>trim(f,x,y,z,w,h,d,color);
  const glass=(x,y,z,w,h,color=0x295681)=>face('museum glass',color,
    f(x-w/2,y-h/2,z),f(x+w/2,y-h/2,z),f(x+w/2,y+h/2,z),f(x-w/2,y+h/2,z));
  // The east wings have inset openings on two floors and a glazed third
  // floor. Keep the secondary elevations within the registered footprint.
  for(const {f:g,w,south} of edges(ring)){
   if(g(1,0).z<g(0,0).z&&g(0,0).x>=-344)continue;
   trim(g,0,12.79,0,w,.29,.31,0x535955);
   if(w<4)continue;
   const bays=Math.floor(w/2.29),step=w/bays;
   for(let j=0;j<bays;j++){
    const x=(j+.5-bays*.5)*step;
    for(let k=0;k<3;k++){
     const y=2.25+k*3.99,w1=k===2&&south!==0?step*.9:step*.52;
     sash(g,x,y,w1,2.41,steel,2,.046);
     for(const s of [-1,1])trim(g,x,y+s*1.44,.09,w1+.13,.34,.19,0xc5c4ba);
     trim(g,x-step*.44,y,.11,.51,4,.32,brick);
    }
   }
  }
  function ribbon(a,b,y,h,z,n){
   const step=(b-a)/n;
   metal((a+b)/2,y,z,b-a,h,.14);
   for(let i=0;i<n;i++){
    const x=a+(i+.5)*step;
    glass(x,y,z+.081,step-.095,h-.19,[0x366298,0x3572b4,0x275689][i%3]);
    if(tier){
     metal(x,y+h*.18,z+.114,step,.061,.074);
     if(i%3===1)metal(x+.16*step,y-h*.17,z+.114,.057,h*.65,.074);
    }
   }
   for(let i=0;i<=n;i++)metal(a+i*step,y,z+.111,.092,h,.12);
  }
  for(const [s,n,end] of [[-1,8,36],[1,10,29]]){
   const start=8.32,step=(end-start)/n,mid=s*(start+end)/2;
   masonry(mid,4.71,1.12,end-start,9.42,.29);
   for(let i=0;i<n;i++){
    const x=s*(start+(i+.5)*step),w=Math.min(1.48,step*.61);
    masonry(x+s*(step+w)/4,4.71,1.385,(step-w)/2,9.42,.27);
    masonry(x-s*(step+w)/4,4.71,1.385,(step-w)/2,9.42,.27);
    for(let k=0;k<2;k++){
     const y=2.34+k*4.43,vent=i===0&&s<0;
     metal(x,y,1.294,w,3.11,.054,shadow);
     glass(x,y,1.336,w-.14,2.95,k?0x225f9f:0x28405a);
     for(const dy of [-1.82,1.82])metal(x,y+dy,1.34,w,.54,.12,ivory);
     if(tier){
      metal(x,y+.62,1.387,w,.075,.09);
      if(i%3!==1)metal(x,y-.44,1.38,.082,2.07,.09);
      if(vent)for(let j=0;j<12;j++)metal(x,y+1.48-j*.073,1.4,w,.048,.13,shadow);
     }
    }
   }
   for(const y of [.23,4.56,9.03])masonry(mid,y,1.4,end-start,y>8?.78:.34,.29);
   ribbon(Math.min(s*end,s*start),Math.max(s*end,s*start),11.1,3.26,1.1,2*n);
   metal(mid,12.78,1.24,end-start,.12,.54);
  }
  // The left lettering pier is wider than its opposite. A shadow slot and
  // an exposed downpipe flank the projecting brickwork.
  masonry(-6.95,6.66,1.24,2.93,13.56,1.1);
  masonry(7.39,6.52,1.24,2.29,13.28,1.1);
  for(const [x,y,w] of [[-6.95,13.46,2.99],[7.39,13.18,2.35]])metal(x,y,1.24,w,.09,1.14);
  metal(-8.78,4.71,1.34,.69,9.38,.08,shadow);
  metal(5.36,6.39,.22,1.99,12.72,.33,steel);
  for(const y of [2.24,6.48,10.71])sash(f,5.36,y,1.47,2.45,steel,2,.405);
  metal(6.36,6.39,1.89,.117,12.64,.13,0x444958);
  for(let i=1;i<7;i++)metal(6.36,i*1.92,1.88,.17,.07,.22);
  // Continuous clerestory over a recessed, ivory-lined lintel.
  masonry(-.5,12.22,.28,10.05,1.02,.61);
  metal(-.5,11.55,.46,10.06,.29,.94,ivory);
  metal(-.5,11.12,.21,10.06,.59,.31,ivory);
  ribbon(-5.5,4.49,9.8,2.11,.17,11);
  masonry(-.5,8.29,.32,10.03,.97,.66);
  // Four screens in a deep steel surround. Stagger short return plates in
  // adjacent slots so the checkerboard remains open when seen obliquely.
  metal(-.5,6.05,.13,10.05,3.38,.2,shadow);
  for(const y of [4.61,7.49])metal(-.5,y,.92,10.04,.41,1.35);
  for(let j=0;j<4;j++){
   const x=-4.25+j*2.5;
   glass(x,6.04,.26,2.36,2.51,0x234777);
   for(const side of [-1,1])metal(x+side*1.17,6.04,1.34,.14,2.58,.48);
   const count=tier?8:6;
   for(let i=0;i<count;i++){
    const u=x+2.18*((i+.5)/count-.5);
    metal(u,6.04,1.33,.057,2.49,.19,0x374359);
    if(tier)for(let k=0;k<5;k++)metal(u+(i%2?-.044:.044),5.01+.466*k+(i%2)*.18,1.381,.151,.208,.16,0x151e2d);
   }
  }
  // Separate the shallow roof from the steps and the dark door recess.
  metal(-.29,4.27,1.39,10.55,.31,2.79);
  metal(-.29,4.41,2.81,10.61,.069,.18,0x637083);
  metal(-.29,4.085,1.47,10.39,.073,2.52,shadow);
  metal(-.29,2.19,.08,10.49,4.11,.14,shadow);
  for(const x of [-4.86,-2.85,1.78,4.03]){
   metal(x,2.25,1.69,.271,3.94,.531,steel);
   if(tier)metal(x+.106,2.25,1.973,.035,3.75,.045,0x596776);
  }
  for(const x of [-3.86,-2.12,-1.05,.02,1.09,2.91]){
   const centre=x> -2.8&&x<1.7,w=centre?1.01:1.53;
   glass(x,2.24,.28,w,3.53,centre?0x293e4a:0x14222c);
   metal(x,2.97,.35,w,.113,.16,0x383a3b);
   if(centre&&tier)metal(x+(x<-.5?.41:-.41),1.58,.47,.043,.57,.15,0xaaa18d);
  }
  if(tier){
   for(const u of [-4.86,-2.85,1.78,4.03]){
    metal(u,2.89,2.09,.057,.062,.34,0x858690);
    metal(u,2.81,2.24,.092,.131,.14,shadow);
   }
   for(const x of [-1.585,-.515,.555])metal(x,2.243,.312,.091,3.58,.105,steel);
   for(let j=-6;j<=5;j++)metal(j*.78,4.032,1.47,.054,.07,2.52,0x252a34);
  }
  for(let i=0;i<3;i++)pave(f,-.25,.145+i*.058,1.71-i*.195,10.96,.19+i*.116,3.54-i*.39,0xb7b9bf);
  for(const z of [-128,-101,-85]){
   const g=frame([-343,z]);
   trim(g,-5.8,13.41,0,5.53,1.34,5.29,grey);
   for(let j=0;j<4;j++)trim(g,-6.82+(j%2)*1.87,14.31,(j<2?-1:1)*1.15,1.42,.72,1.42,steel);
  }
  for(const [x,w] of [[-20.89,30.18],[17.39,23.16]]){
   pave(f,x,.14,2.41,w,.26,1.48,0xadaeaf);
   for(let j=0;j<w/.46;j++){
    const u=x-w/2+j*.46;
    tuft(f(u,.55,2.49+.13*Math.sin(j)),.65,.43+.15*Math.cos(4*j),j%3?0x3f6325:0x567938,tier?5:3);
   }
  }
  // Slender triangular fittings on the footway, clear of the doorway.
  for(const u of [-25,-14,-6.12,10,21]){
   const g=sub(f,u,3.14);
   lathe('lamps',g,[[.1,.088],[.64,.088],[.69,.051],[3.19,.051]],0x495060,8);
   for(const s of [-1,1])beam('lamps',steel,g(0,3.15),g(s*.26,3.46),.05);
   lathe('lamps',g,[[3.44,.26],[3.49,.31],[3.51,.01]],steel,12);
  }
  return 13.57;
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
    box('gate oak',0x514037,f,s*x,2.74,0,.29,4.22,.33);
    trim(f,s*x,.78,0,.39,.29,.46,grey);
   }

   for(const x of [-5.18,-3.61,3.61,5.18])trim(g,x,2.66,.376,.09,2.46,.098,0xd7d2c6);
   for(const y of [1.45,3.85])for(const x of [-4.39,4.39])trim(g,x,y,.385,1.61,.13,.082,0xd4d0c6);
   gateSeal(g,tier,face);
   // Plain dark boards, mounted across the transom under the tiled eaves.
   trim(g,0,4.33,.482,3.23,1.106,.208,0x221f1e);
   trim(g,0,4.33,.593,3.15,1.04,.023,0x292827);
   lamp(-259.2+s*5.31,-37.2);
   hedge(-259.2+s*7.21-1.52,-38.7,3.2,1.26);
   for(let i=0;i<3;i++)tree([-259.2+s*8.18,-34+5*i,7.96-i*.42],i+3);
  }
  for(const y of [.9,2.83,3.1,3.79,4.19,4.8])box('gate oak',0x504038,f,0,y,0,6.53,y>3.36?.28:.12,y>3.36?.77:.18);
  // Two narrow stiles straddle a continuous centre joint through the crest.
  for(const s of [-1,1]){
   box('gate oak',0x544339,f,s*.073,1.94,0,.131,2.54,.17);
   for(let j=1;j<=15;j++)box('gate oak',j%2?0x56463f:0x473b35,f,s*(j*.203+.062),1.94,0,.104,2.54,.167);
  }
  for(let j=-8;j<=8;j++){
   trim(f,j*.364,4.91,0,.24,.23,2.42,0x463429);
   trim(f,j*.364,4.85,0,.12,.15,2.52,0x78614d);
  }
  roof(f,5.96,1.51,5.14,.87,1.88,0x28333b,.68);
  // Close the gap below the ridge when looking up at the plaque.
  trim(f,0,5.19,0,9.23,.23,2.36,0x392e29);
  trim(f,0,5.958,0,8.22,.24,.36,0x293337);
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
 for(const [key,height,color] of [['walks',.141,0xbcb49e],['access',.111,0x969891],['museum',.105,0xb7b7ad],['court',.118,0x595f69],['alumniLawn',.054,0x869b4b]]){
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
