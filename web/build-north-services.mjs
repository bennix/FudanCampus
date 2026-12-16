// Local metres, positive Z faces the approach. See references/north-canteen-front.webp.
// Back and side elevations follow the existing survey envelope.
const metal=0x4a585e,light=0xd9ddda,silver=0x949f9f,slate=0x394b59;
function apron(face,f,halfWidth,edge,top,run){
 const a=f(-halfWidth,top,edge),b=f(halfWidth,top,edge),c=f(halfWidth,-.15,edge+run),d=f(-halfWidth,-.15,edge+run);
 face('paving',0x99978b,d,c,b,a);
 face('trim',0x827e75,a,f(-halfWidth,-.15,edge),d);
 face('trim',0x827e75,b,c,f(halfWidth,-.15,edge));
}
export function canteen({box,frame,beam,pane,sash,tuft,face}){
 const f=frame([0,0]);
 const part=(c,...args)=>box('trim',c,f,...args);
 // Single continuous shell from the rear service wall to the glazed front.
 box('5',0x8d9a9e,f,0,6.23,1,48,12.7,39.6);
 part(metal,0,.42,1,48.27,.81,39.83);
 part(light,0,12.54,1,48.52,.34,40.12);
 // Raised clerestory and standing seam metal roof with a cantilevered lip.
 box('metal panels',slate,f,0,13.7,1.45,45.65,2.12,36.7);
 part(0x263946,0,14.79,3.38,49.62,.33,44.32);
 part(0x637682,0,15.05,3.38,49.72,.21,44.39);
 for(let i=-21;i<=21;i++)part(metal,i*1.15,15.18,3.38,.061,.102,44.35);
 for(let i=-23;i<=23;i++){
  part(0x627683,i*.98,13.65,19.85,.089,2.13,.17);
  if(i%4===0)part(metal,i*.98,14.39,22.96,.21,.54,5.19);
 }
 for(const h of [13.05,13.5])part(silver,0,h,21,48.14,.063,.068);
 for(let j=-16;j<=16;j++)part(light,j*1.5,13.06,21,.058,.94,.068);
 // Two-storey mullions, transoms and recessed entrances between the X panels.
 for(const x of [-10,-5,0,5,10]){
  for(const y of [3.61,8.95]){
   const doors=y<4&&Math.abs(x)===5;
   pane(f,x,y,20.84,4.88,4.81,doors?0x1c333b:0x395664);
   for(let j=-2;j<=2;j++){
    const u=x+j*.96;
    part(silver,u-.48,y,20.91,.069,4.85,.12);
    if(doors)part(light,u+.31,2.55,21.02,.042,.85,.09);
   }
   for(const dy of doors?[.85,1.67]:[-1.6,.61,1.57])part(silver,x,y+dy,20.93,4.92,.073,.125);
   if(!doors)part(metal,x,y-2.24,20.98,4.9,.25,.13);
  }
 }
 for(let j=-3;j<=2;j++)part(metal,2.5+j*5,6.64,21.19,.37,11.48,.79);
 for(const y of [6.11,11.72])part(light,0,y,21.25,47.95,.46,.94);
 part(metal,0,5.79,22,25.41,.25,2.89);
 part(silver,0,5.63,23.39,25.46,.19,.19);
 for(const s of [-1,1]){
  for(let j=0;j<2;j++){
   const x=s*(15.43+5.52*j);
   part(0xacb9c1,x,6.48,20.92,5.5,10.76,.18);
   for(const y of [3.59,8.97]){
    for(const h of [-1,1]){
     const a=f(x-2.6,y-2.57*h,21.26),b=f(x+2.6,y+2.57*h,21.26);
     beam('trim',light,a,b,.67);
    }
    part(light,x,y,21.29,1.32,1.15,.43);
   }
   part(light,x+s*2.7,6.59,21.17,.26,11.44,.62);
  }
  const side=frame([24*s,1],-s*Math.PI/2);
  for(let j=-4;j<=4;j++){
   for(const y of [3.64,8.98])sash(side,j*4.24,y,3.39,3.02,light,4);
   box('trim',light,side,j*4.24+2.09,6.36,.17,.245,12.1,.53);
  }
  box('trim',light,side,0,6.15,.2,39.8,.39,.58);
  // A shallow stone stair, separate curved steel handrails and planters.
  const cx=s*5;
  for(let i=0;i<6;i++)box('paving',0xb9b4a9,f,cx,.53+i*.09,27.55-i*.47,8,.34+i*.18,.48);
  for(const x of [cx-3.87,cx+3.87]){
   for(const z of [24.45,25.34,26.35,27.56]){
    const h=1.64-(z-24.45)*.293;
    part(metal,x,h+.4,z,.07,1.03,.07);
   }
   for(let j=0;j<12;j++){
    const end=t=>f(x,2.57-t*.94+.39*Math.sin(Math.PI*t),24.4+t*3.26);
    beam('trim',0x74553f,end(j/12),end((j+1)/12),.106);
   }
  }
  for(const x of [s*.63,s*9.6]){
   part(0x797572,x,1.32,25.51,.99,1.71,1.52);
   for(let j=-1;j<=1;j++)tuft(f(x,2.27,25.51+j*.37),.52,.33,0x516d34,6);
  }
 }
 box('paving',0xbab7ae,f,0,.79,22.97,45.3,1.61,4.21);
 box('paving',0xadaca0,f,0,.24,27.43,24,.56,3.14);
 apron(face,f,12,29,.52,3.7);
 for(const s of [-1,1]){
  box('paving',0x73695a,f,s*16.29,.74,25.77,11.64,1.02,1.43);
  for(let i=-7;i<=7;i++)tuft(f(s*16.29+i*.74,1.64,25.77),.88,.77,i%2?0x416131:0x5d7835,8);
 }
 const rear=frame([0,-18.8],Math.PI);
 for(let j=-5;j<=5;j++){
  for(const y of [3.51,8.94])sash(rear,4.16*j,y,3.12,2.82,silver,3);
 }
}

// No confirmed facade photograph. Keep the original 24 m square footprint,
// four loading doors and five high windows. Palette and side vents are inferred.
export function warehouse({box,frame,pane,sash,beam,face}){
 const f=frame([0,0]),part=(c,...args)=>box('trim',c,f,...args);
 box('7',0x899990,f,0,5.49,0,24,11.17,24);
 box('trim',0x68695f,f,0,.55,0,24.2,1.25,24.2);
 part(0x293b43,0,11.07,0,24.91,.32,24.96);
 part(0x54656c,0,11.33,0,24.99,.24,25);
 for(let i=-13;i<=13;i++)part(0x364950,i*.92,11.49,0,.052,.119,24.98);
 for(const x of [-7.5,-2.5,2.5,7.5]){
  part(0x29393c,x,3.01,12.16,4.43,5.49,.27);
  box('shutters',0x687d84,f,x,2.99,12.32,4.02,5.11,.084);
  part(metal,x,.57,12.38,4,.13,.08);
  part(metal,x,1.33,12.42,.57,.068,.1);
  for(const u of [-1.4,-.47,.47,1.4])pane(f,x+u,4.45,12.39,.81,.39,0x26393c);
 }
 part(metal,0,6.17,12.91,22.81,.18,2.23);
 part(0xb18153,0,6.19,14.07,22.86,.22,.13);
 for(let i=-2;i<=2;i++)beam('trim',metal,f(i*5,5.12,12),f(i*5,6.13,13.89),.132);
 box('paving',0x94938a,f,0,.19,13.75,23,.54,3.63);
 apron(face,f,11.5,15.565,.46,3.33);
 for(let side=0;side<4;side++){
  const angle=side*Math.PI/2;
  const wall=frame([-12*Math.sin(angle),12*Math.cos(angle)],angle);
  for(let i=-2;i<=2;i++){
   sash(wall,i*4.63,8.43,3.32,1.91,metal,3);
   if(side&&i%2===0){
    box('trim',0x263b41,wall,i*4.63,4.37,.083,2.44,1.52,.19);
    for(let j=-3;j<=3;j++)box('trim',silver,wall,i*4.63,4.37+j*.201,.203,2.38,.096,.135);
   }
  }
  for(const s of [-1,1])box('trim',metal,wall,s*11.78,5.63,.14,.19,10.86,.34);
  box('trim',metal,wall,0,10.68,.16,24.53,.175,.33);
 }
}
