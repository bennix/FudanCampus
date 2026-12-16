import {fifthStairs as layout} from './lib/fifth-stairs.mjs';

// White solid balustrades and a thin darker coping, as in the Fudan
// News photograph. Keep the stair and landing edges closed at every LOD.
export function fifthFlights({frame,box,face}){
 const {origin,angle,halfRun:r,landing,front,rear,inner,outer,floor,deck,rail}=layout;
 const f=frame(origin,angle),height=floor/2,edge=r+landing;
 const wall=0xebe8dc,concrete=0xbeb9ad,cap=0x787973;
 const post=(x,y,z,w,h,d)=>box('stairs',concrete,f,x,y,z,w,h,d);
 // A sheared rectangular section. Unlike a round beam this keeps the
 // parapet faces vertical and joins the horizontal landing without a gap.
 function slope(group,color,dir,y,z,width,low,high){
  const end=(x,h)=>[
   f(x,h+low,z-width/2),f(x,h+high,z-width/2),
   f(x,h+high,z+width/2),f(x,h+low,z+width/2),
  ];
  const left=end(-r,y+(dir<0?height:0)),right=end(r,y+(dir>0?height:0));
  face(group,color,...left.slice().reverse());
  face(group,color,...right);
  for(let k=0;k<4;k++){
   const j=(k+1)%4;
   face(group,color,left[k],left[j],right[j],right[k]);
  }
 }
 function guard(x,y,z,w,d){
  box('fifth guards',wall,f,x,y+(rail-.2)/2,z,w,rail+.2,d);
  box('fifth coping',cap,f,x,y+rail+.022,z,w+.018,.044,d+.018);
 }
 for(let i=0;i<6;i++){
  const dir=i%2?-1:1,low=deck+i*height,high=low+height;
  const [a,b]=dir>0?[outer,front]:[rear,inner];
  slope('stairs',concrete,dir,low,(a+b)/2,b-a,-.18,0);
  for(let j=0;j<10;j++){
   const rise=height/10;
   post(dir*r*((j+.5)/5-1),low+j*rise+rise/2,(a+b)/2,r/5,rise,b-a);
  }
  for(const z of [a,b]){
   slope('fifth guards',wall,dir,low,z,.132,-.2,rail);
   slope('fifth coping',cap,dir,low,z,.159,rail,rail+.044);
  }
  const x=dir*(r+landing/2),half=dir>0;
  // Right-hand turns are enclosed on three sides. Left landings have
  // an opening to the gallery, aligned with the break in its balustrade.
  const back=half?rear:1.55;
  post(x,high-.1,(front+back)/2,landing,.2,front-back);
  const bottom=half?rear+.066:back,top=front-.066;
  guard(x+dir*.033,high,front,landing+.066,.132);
  guard(dir*edge,high,(top+bottom)/2,.132,top-bottom);
  if(half)guard(x+.033,high,rear,landing+.066,.132);
  else guard(-r,high,(back+rear)/2,.132,rear-back);
  // Close the gap between the flights, including the unused final bay.
  const stop=i===5?front:outer;
  guard(dir*r,high,(inner+stop)/2,.132,stop-inner);
 }
 // Cantilever the three half-landings from a single pier at the inner edge.
 post(edge-.22,(deck+height*5)/2,rear+.24,.33,deck+height*5,.36);
}
