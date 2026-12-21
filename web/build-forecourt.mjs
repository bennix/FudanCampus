import {Color,Vector3} from 'three';

const polar=(a,r,y)=>new Vector3(Math.cos(a)*r,y,Math.sin(a)*r);
const tau=Math.PI*2;

// Each instance is a clump of three individual bulbs in metres.
// The bank falls 13 cm per metre. Roots extend through that plane.
export function tulips({vertex,indices,random},light,variant){
 const shades=[0xb5102a,0xea3421,0xe84a28,0xda481b,0xffa125,0xe23348];
 function surface(rows,cols,sample){
  let row=[];
  for(let i=0;i<=rows;i++){
   const previous=row;row=[];
   for(let j=0;j<=cols;j++){
    const [p,n,c,f]=sample(i/rows,j/cols);
    row.push(vertex(p,n.normalize(),c,f));
    if(i&&j)indices.push(previous[j-1],row[j-1],row[j],previous[j-1],row[j],previous[j]);
   }
  }
 }
 for(let i=0;i<3;i++){
  const a=i*tau/3+.37*random(),root=polar(a,.067+.028*random(),-.046);
  const height=.35+random()*.14,lean=polar(a+.51,.021+random()*.033,0);
  const stalk=t=>root.clone().addScaledVector(lean,t*t).add(new Vector3(0,t*height,0));
  const stem=new Color(0x739448),base=stalk(1);
  surface(light?2:4,light?4:7,(t,u)=>{
   const n=polar(tau*u,1,0);
   return [stalk(t).addScaledVector(n,.0054-.002*t),n,stem,.51+t*.72];
  });
  // Long, waxy blades clasp the stem. Vary the roll across the midrib.
  for(let j=0;j<4;j++){
   const angle=a+j*2.4,origin=stalk(.082+.072*j);
   const length=Math.min(height*.61,.195+.105*random()),span=.027+.013*random(),green=new Color(j%2?0x385e43:0x597544);
   surface(light?3:8,light?2:4,(t,u)=>{
    const s=u*2-1,b=angle+t*(.5+Math.sin(a*.8+j)*.47),r=Math.sin(Math.PI*(.07+t*.93))**.71;
    const p=origin.clone().add(polar(angle,.025*t+(.135-.023*j)*t*t,length*(1.78*t-(.72+.22*Math.sin(j*2.9+a))*t*t)));
    p.add(polar(b+Math.PI/2,s*span*r,.013*r*Math.abs(s)));
    return [p,polar(b,-1+.45*t,.12+t),green,(.32+.83*t)*(1+.17*Math.cos(6.28*s))];
   });
  }
  // Two alternating whorls. Their lower edges meet the stem at a common
  // receptacle, with rounded, slightly flared lips above the widest point.
  const petal=new Color(shades[(variant*2+i)%shades.length]);
  const heightCup=.081+.026*random(),width=.032+.013*random(),open=.13+.82*random();
  const yellow=new Color(0xffbb34),lip=new Color(0xffd595),core=new Color(0x55201a);
  for(let j=0;j<6;j++){
   const inner=j%2,bearing=j*tau/6+a;
   const reach=heightCup*(.91+.16*random());
   const spread=open+.31*(random()-.5);
   surface(light?5:8,light?4:7,(t,u)=>{
    const s=u*2-1,edge=s*s;
    const angle=bearing+s*(1.04-.22*t**4)+.09*t*s;
    const curve=Math.sin(Math.PI*t*.84)**.73;
    const radius=width*(.04+curve*(inner?.83:1.05)+spread*t**4*(inner?.26:.76));
    const y=t*reach*(1-.26*edge*t**3-.045*inner+.027*Math.cos(angle*4)*t);
    const rib=Math.sin(17*u+1.4*j);
    const p=base.clone().add(polar(angle,radius*(1-.15*edge+.027*rib),y)).addScaledVector(lean,.38*t);
    const n=polar(angle+.29*s+.053*rib,1,-.85*Math.cos(t*2.74)-.24*spread*t);
    const c=petal.clone().lerp(yellow,.63*(1-t)**4).lerp(lip,(.15+.26*edge)*t**7);
    return [p,n,c,(.32+.74*t+.12*edge+.065*rib)*(inner?.67:1)];
   });
  }
  if(!light){
   for(let j=0;j<7;j++){
    const a=j*tau/6;
    surface(3,4,(t,u)=>{
     const n=polar(tau*u,1,0);
     const p=base.clone().addScaledVector(lean,.18*t).add(polar(a,j===6?0:.011*t,heightCup*t*(j===6?.68:.57)));
     const r=j===6?.0038:t<.5?.0017:.0031;
     return [p.addScaledVector(n,r),n,j===6?yellow:core,.82];
    });
   }
  }
 }
}

// Red-tip hedge behind the tulips, wider evergreen mounds at both flanks.
// New foliage is confined to shoot tips. Interior leaves stay dark green.
export function hedgePlant({vertex,indices,random,stem},light,side){
 const branches=side?58:22;
 for(let i=0;i<branches;i++){
  const a=i*2.4,spread=Math.sqrt((i+.5)/branches);
  const low=side&&i>=32;
  const height=low?.12+.43*random():.88-.28*spread**2+.21*random();
  const root=polar(a,(side?.51:.29)*spread,-.115),joint=polar(a+.24,(side?.62:.51)*spread,height*.43);
  const tip=polar(a,(low?.81:1.02)*spread,height);
  stem([root,joint,tip],[.021,.013,.004],3);
  const shoots=light?2:low?3:4;
  for(let j=0;j<shoots;j++){
   const angle=a+j*2.4+.31*random();
   const from=j===0?tip:joint.clone().lerp(tip,(j-.6)/shoots);
   const end=from.clone().add(polar(angle,.22+.051*random(),.09+.18*random()));
   stem([from,end],[.008,.002],3);
   const count=light?6:side?14:11;
   for(let k=0;k<count;k++){
    const t=(k+1)/count,b=angle+k*2.4;
    const p=from.clone().lerp(end,t),l=(.135+.09*random())*(side?.61:.81);
    const fresh=j===0&&t>.52&&!low;
    const c=new Color(side?(fresh?0x799543:low?0x264723:0x345524):(fresh?0xa34431:t>.69?0x6e7132:0x334e2a));
    const tone=(.69+.42*random())*(.66+.36*p.y);
    const dir=polar(b,l,l*(random()*.91-.26)),normal=polar(b,-.34,1).normalize();
    const start=vertex(p,normal,c,tone*.65);
    const mid=p.clone().addScaledVector(dir,.47);mid.y+=.13*l;
    const ridge=vertex(mid,normal,c,tone*1.11),finish=vertex(p.clone().add(dir),normal,c,tone);
    for(const sign of [-1,1]){
     const edge=mid.clone().add(polar(b+Math.PI/2,l*sign*.32,-.065*l));
     const n=normal.clone().add(polar(b+Math.PI/2,sign*.35,0)).normalize();
     const left=vertex(edge.clone().addScaledVector(dir,-.16),n,c,tone*.89);
     const right=vertex(edge.addScaledVector(dir,.16),n,c,tone);
     indices.push(...(sign>0?[start,left,ridge,ridge,left,right,ridge,right,finish]:
      [start,ridge,left,ridge,right,left,ridge,finish,right]));
    }
   }
  }
 }
}
