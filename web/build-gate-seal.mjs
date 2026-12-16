// Raised woodwork on the Yan Garden gate. The drawing is in the coordinates
// of the supplied 800 x 534 detail, with a joint between the two door leaves.
import {Shape,Path,ExtrudeGeometry} from 'three';

// The old gate uses 旦 on the left, 復 on the right, joined across the split.
// Outlines and counters are separate so the holes expose the recessed wood.
const sealScript=[
 'M292 260 Q286 214 327 207 Q356 197 369 228 Q372 246 378 230 Q384 216 393 219 L393 238 Q376 238 370 262 Q373 298 339 302 Q294 309 292 260 Z M309 249 Q304 230 325 225 Q348 220 352 244 Q326 245 309 249 Z M310 266 Q321 258 352 260 Q354 285 332 286 Q311 286 310 266 Z',
 'M372 195 Q384 188 393 190 L393 208 Q377 217 372 195 Z',
 'M300 316 Q312 320 352 315 Q371 315 374 284 Q380 261 393 255 L393 351 L377 351 L375 327 L300 333 Z',
 'M399 155 Q415 164 408 191 Q455 184 484 185 Q493 191 490 201 Q462 201 423 204 Q402 205 405 229 L400 258 Z',
 'M419 228 Q416 214 435 211 L476 209 Q493 209 488 229 Q486 241 467 240 L436 241 Q422 241 419 228 Z M432 225 Q430 229 437 230 L470 229 Q480 226 474 220 L439 221 Q433 221 432 225 Z',
 'M420 266 Q416 247 440 246 L477 245 Q494 245 489 266 Q486 279 466 279 L436 280 Q422 281 420 266 Z M432 262 Q431 269 440 268 L469 267 Q479 265 474 257 L439 258 Q433 258 432 262 Z',
 'M422 290 Q442 285 474 286 Q489 287 485 304 Q478 325 459 333 Q470 344 473 361 Q455 356 447 342 Q432 349 412 355 Q402 346 419 338 L440 329 L436 317 Q424 321 410 330 Q404 315 416 310 L431 306 L429 300 Q414 302 422 290 Z M448 299 L451 319 Q467 313 468 300 Z'
];

// Hand-drawn serif capitals in a 30 by 42 em box. All are solids in the
// baked model, including the arc text, with no dependency on browser fonts.
const capitals={
 F:'M1 0 L29 0 L29 11 L26 11 L23 5 L12 5 L12 18 L20 18 L22 14 L25 14 L25 27 L22 27 L20 23 L12 23 L12 37 L17 39 L17 42 L1 42 L1 39 L5 37 L5 5 L1 3 Z',
 U:'M0 0 L14 0 L14 3 L10 5 L10 28 Q10 38 16 38 Q23 38 23 28 L23 5 L19 3 L19 0 L31 0 L31 3 L28 5 L28 28 Q28 43 15 43 Q3 43 3 29 L3 5 L0 3 Z',
 D:'M0 0 L14 0 Q31 0 31 21 Q31 42 14 42 L0 42 L0 39 L4 37 L4 5 L0 3 Z M11 5 L11 37 L15 37 Q24 37 24 21 Q24 5 15 5 Z',
 A:'M0 42 L0 39 L3 37 L14 0 L18 0 L29 37 L32 39 L32 42 L18 42 L18 39 L21 37 L19 29 L10 29 L8 37 L12 39 L12 42 Z M11 24 L18 24 L14.4 11 Z',
 N:'M0 0 L10 0 L24 28 L24 5 L20 3 L20 0 L32 0 L32 3 L29 5 L29 42 L23 42 L8 13 L8 37 L12 39 L12 42 L0 42 L0 39 L3 37 L3 5 L0 3 Z',
 I:'M7 0 L23 0 L23 3 L19 5 L19 37 L23 39 L23 42 L7 42 L7 39 L11 37 L11 5 L7 3 Z',
 V:'M0 0 L14 0 L14 3 L11 5 L17 30 L24 5 L20 3 L20 0 L32 0 L32 3 L29 5 L18 42 L13 42 L3 5 L0 3 Z',
 E:'M1 0 L28 0 L28 11 L25 11 L22 5 L12 5 L12 18 L19 18 L21 14 L24 14 L24 27 L21 27 L19 23 L12 23 L12 37 L23 37 L26 30 L29 30 L29 42 L1 42 L1 39 L5 37 L5 5 L1 3 Z',
 R:'M0 0 L15 0 Q29 0 29 11 Q29 19 21 22 Q24 24 26 31 Q28 39 32 39 L32 42 L23 42 Q21 40 19 31 Q17 23 11 24 L11 37 L15 39 L15 42 L0 42 L0 39 L4 37 L4 5 L0 3 Z M11 5 L11 19 L15 19 Q22 19 22 12 Q22 5 15 5 Z',
 S:'M26 2 L26 13 L23 13 Q21 4 14 5 Q3 9 16 17 Q33 25 26 37 Q20 46 3 41 L2 29 L6 29 Q9 39 17 37 Q26 32 13 25 Q0 20 3 9 Q6 -4 26 2 Z',
 T:'M0 0 L30 0 L30 12 L27 12 L24 5 L19 5 L19 37 L24 39 L24 42 L6 42 L6 39 L11 37 L11 5 L6 5 L3 12 L0 12 Z',
 Y:'M0 0 L14 0 L14 3 L10 5 L16 19 L23 5 L20 3 L20 0 L32 0 L32 3 L29 5 L19 25 L19 37 L23 39 L23 42 L7 42 L7 39 L11 37 L11 25 L3 5 L0 3 Z',
 1:'M5 9 L16 0 L20 0 L20 36 L25 39 L25 42 L6 42 L6 39 L12 36 L12 10 L6 14 Z',
 9:'M5 37 Q21 37 22 22 Q4 31 1 15 Q0 0 14 0 Q30 0 29 19 Q28 42 5 42 Z M9 14 Q9 26 22 17 Q22 5 15 5 Q8 5 9 14 Z',
 0:'M1 21 Q1 0 15 0 Q29 0 29 21 Q29 42 15 42 Q1 42 1 21 Z M9 21 Q9 37 15 37 Q21 37 21 21 Q21 5 15 5 Q9 5 9 21 Z',
 5:'M5 0 L27 0 L26 7 L11 7 L10 15 Q28 12 29 27 Q29 43 4 42 L4 37 Q21 36 21 28 Q21 19 4 22 Z'
};

function outline(d){
 const tokens=d.match(/[MLQZ]|-?[0-9.]+/g),shape=new Shape();
 let i=0,p;
 const num=()=>Number(tokens[i++]);
 while(i<tokens.length){
  const cmd=tokens[i++];
  if(cmd==='M'){
   if(p){p=new Path();shape.holes.push(p);}else p=shape;
   p.moveTo(num(),num());
  }else if(cmd==='Q')p.quadraticCurveTo(num(),num(),num(),num());
  else if(cmd==='L')p.lineTo(num(),num());
  else if(cmd==='Z')p.closePath();
  else throw Error('Unexpected seal command '+cmd);
 }
 return shape;
}

export function gateSeal(f,tier,face){
 const scale=.00277,z=.14,split=2.5;
 const xyz=(x,y,h)=>f(x*scale,1.91-y*scale,z+h*scale);
 function relief(d,place,depth,height,bevel){
  const geometry=new ExtrudeGeometry(outline(d),{
   depth:height,curveSegments:tier===2?6:tier?3:2,bevelEnabled:bevel>0,
   bevelThickness:bevel,bevelSize:bevel,bevelSegments:1
  });
  const pos=geometry.getAttribute('position');
  for(let i=0;i<pos.count;i+=3){
   // Distant or data-saving views retain the complete lettering without
   // spending triangles on its tiny side walls or the hidden back faces.
   const front=[i,i+1,i+2].every(j=>pos.getZ(j)>=height-.05);
   if(!tier&&!front)continue;
   if([i,i+1,i+2].every(j=>pos.getZ(j)<=-bevel+.001))continue;
   const triangle=[i,i+1,i+2].map(j=>xyz(...place(pos.getX(j),pos.getY(j)),depth+pos.getZ(j)));
   // Image Y runs downwards, reverse winding for the outward face.
   if(front&&tier){
    const shade=[i,i+1,i+2].map(j=>{
     const [x,y]=place(pos.getX(j),pos.getY(j));
     return xyz(x<0?Math.min(x+1.15,-split):x+1.15,y+2.75,depth+1.52);
    });
    face('seal',0x302725,...shade.reverse());
   }
   face('seal',front?0x9c8677:0x483934,...triangle.reverse());
  }
  geometry.dispose();
 }
 // Each half terminates at the same vertical cut, including both raised rims.
 for(const side of [-1,1]){
  const profile=[[split,-21],[198,-21],[201,-18],[201,3],[199,6],[194,6],[192,1],[192,-2],
   [132,-2],[131,3],[129,6],[125,6],[124,2],[124,-4],[split,-4]];
  const at=(i,j)=>{
   const [r,h]=profile[j],a=(i/count-.5)*Math.PI;
   return xyz(side*(split+(r-split)*Math.cos(a)),r*Math.sin(a),h);
  };
  const count=tier===2?72:tier?44:26;
  for(let i=0;i<count;i++)for(let j=0;j<profile.length-1;j++){
   const c=[0x584239,0x382c28,0x53423b,0x856b59,0xa48c79,0x453431,0x332c28,
    0x67554d,0x463731,0x917962,0xab9681,0x634b3a,0x443329,0x876753][j];
   const quad=[at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)];
   if(side>0)quad.reverse();
   face('seal',c,...quad);
  }
  for(const i of [0,count])for(let j=3;j<profile.length-1;j++){
   const a=at(i,j),b=at(i,j+1),vertices=[a,b,xyz(side*split,(b.y-1.91)/-scale,-21),xyz(side*split,(a.y-1.91)/-scale,-21)];
   face('seal',0x362820,...(side*(i?1:-1)>0?vertices:vertices.reverse()));
  }
 }
 for(const d of sealScript)relief(d,(x,y)=>[x-396,y-273],-4,10,tier===2?.56:0);
 function letter(ch,degrees,radius,flip=false){
  const a=degrees*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
  relief(capitals[ch],(x,y)=>{
   const u=x-15,v=y-21;
   return flip?[radius*s+u*c+v*s,radius*c+v*c-u*s]:[radius*s+u*c-v*s,-radius*c+v*c+u*s];
  },-2,9,tier===2?.57:0);
 }
 const name='FUDANUNIVERSITY',angles=[-110,-96,-81,-66,-51,-30,-14,8,21,35,49,63,75,87,102];
 Array.from(name).forEach((ch,i)=>letter(ch,angles[i],161));
 Array.from('1905').forEach((ch,i)=>letter(ch,[-31,-12,12,31][i],161,true));
}
