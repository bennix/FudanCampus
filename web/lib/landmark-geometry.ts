import * as THREE from 'three';

// The three releases share the same cornice elevation, but their position
// attributes use different local quantization transforms. Cut in scene metres.
function guanghua(group:THREE.Group){
 group.updateMatrixWorld(true);
 group.traverse(mesh=>{
  if(!(mesh instanceof THREE.Mesh))return;
  const g=mesh.geometry as THREE.BufferGeometry,idx=g.index;
  if(!idx)return;
  if(!g.boundingBox)g.computeBoundingBox();
  if(g.boundingBox!.clone().applyMatrix4(mesh.matrixWorld).max.y<90.05)return;
  const silver=mesh.material.name.includes('Silver curtain');
  const p=g.getAttribute('position'),v=new THREE.Vector3(),ys=new Float32Array(p.count);
  for(let j=0;j<p.count;j++)ys[j]=v.fromBufferAttribute(p,j).applyMatrix4(mesh.matrixWorld).y;
  const keep=[];
  for(let j=0;j<idx.count;j+=3){
   const a=idx.getX(j),b=idx.getX(j+1),c=idx.getX(j+2);
   if(Math.max(ys[a],ys[b],ys[c])>90.7||silver&&Math.min(ys[a],ys[b],ys[c])>90.05)continue;
   keep.push(a,b,c);
  }
  if(keep.length!==idx.count)g.setIndex(keep);
 });

 // Reference: https://gsao.fudan.edu.cn/2d/58/c1792a11608/page.htm
 // Three blue courses, fine joints, a thin cap and a stepped mast base on
 // the front parapet. Batch both crowns into two opaque draw calls.
 const V=THREE.Vector3;
 for(const glass of [true,false]){
  const pos:number[]=[],colors:number[]=[];
  function quad(color:number,a:THREE.Vector3,b:THREE.Vector3,c:THREE.Vector3,d:THREE.Vector3){
   const rgb=new THREE.Color(color);
   for(const p of [a,b,c,a,c,d]){
    pos.push(p.x,p.y,p.z);colors.push(rgb.r,rgb.g,rgb.b);
   }
  }
  for(const x of [-15.545,15.545]){
   function course(y:number,halfW:number,halfD:number,z=0){
    return [new V(x-halfW,y,z+halfD),new V(x+halfW,y,z+halfD),new V(x+halfW,y,z-halfD),new V(x-halfW,y,z-halfD)];
   }
   function ledge(y:number,w:number,d:number,h:number,color:number,z=0){
    const lo=course(y,w,d,z),hi=course(y+h,w,d,z);
    for(let i=0;i<4;i++){
     const j=(i+1)%4;
     quad(color,lo[i],lo[j],hi[j],hi[i]);
    }
    quad(color,hi[0],hi[1],hi[2],hi[3]);
    quad(color,lo[3],lo[2],lo[1],lo[0]);
   }
   if(glass){
    const slope=(t:number)=>course(90.91+t*5.7,6.94-t*2.68,12.54-t*2.73);
    for(let k=0;k<3;k++){
     const lo=slope(k/3),hi=slope((k+1)/3);
     for(let i=0;i<4;i++){
      const j=(i+1)%4,n=i%2?16:9;
      const at=(u:number,t:number)=>lo[i].clone().lerp(lo[j],u).lerp(hi[i].clone().lerp(hi[j],u),t);
      // Butt the glass and the pressure strips together, so even a 16-bit
      // mobile depth buffer never has to resolve two coplanar quads.
      const patch=(tint:number,u:number,w:number,a:number,b:number)=>
       quad(tint,at(u,a),at(w,a),at(w,b),at(u,b));
      patch(0x23445c,0,1,0,.046);
      for(let l=0;l<n;l++){
       const u=l/n,w=(l+1)/n;
       patch(0x305d7d,u,u+.002,.046,1);
       patch([0x3f80ab,0x3c79a5,0x37739e][k],u+.002,w,.046,1);
      }
     }
    }
   }else{
    ledge(90.26,7.57,13.39,.29,0xbfb8ab);
    ledge(90.55,7.35,13.06,.18,0xe0d8c9);
    ledge(90.73,7.12,12.76,.19,0xadafae);
    ledge(96.59,4.35,9.92,.27,0x1b344d);
    ledge(96.86,4.17,9.74,.05,0x747f88);
    for(let i=0;i<3;i++)ledge(90.57+i*.52,1.21-i*.26,.69-i*.10,.52,0xe6dfd0,13.03);
    ledge(92.13,.35,.35,.6,0xded7c5,13.03);
    ledge(92.73,.046,.046,6.86,0x9ca7af,13.03);
   }
  }
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));
  geometry.computeVertexNormals();
  const material=new THREE.MeshStandardMaterial({vertexColors:true,roughness:glass?.46:.78,metalness:glass?.35:.03});
  const roof=new THREE.Mesh(geometry,material);
  roof.name=material.name=glass?'Guanghua blue roof':'Guanghua cornice and mast';
  group.add(roof);
 }
}

// A shell with two continuous lips around the opening. The surfaces share
// longitude samples, with the inner normals facing into the hollow sphere.
function sculpture(mesh:THREE.Mesh){
 const pos:number[]=[],normal:number[]=[],idx:number[]=[];
 const vertex=(a:number,t:number,inner:boolean)=>{
  const c=Math.cos(t),x=c*Math.sin(a),y=Math.sin(t),z=c*Math.cos(a);
  const r=inner?.964:1,s=inner?-1:1;
  pos.push(x*r,y*r,z*r);normal.push(s*x,s*y,s*z);
 };
 const contour=[[-1.25,.27],[-1,.5],[-.8,.64],[-.55,.86],[-.3,.91],[-.11,.76],[.19,.77],[.4,.64],[.68,.61],[.95,.36],[1.14,.18]];
 function edge(a:number){
  const i=contour.findIndex(([u])=>a<u);
  if(i<=0)return [0,0];
  const [u,y]=contour[i-1],[w,h]=contour[i];
  const top=y+(h-y)*(a-u)/(w-u)+.014*Math.sin(27*a);
  const bottom=.33-.03*a+.023*Math.sin(15*a)+.012*Math.cos(27*a);
  const weight=Math.min(1,(a+1.25)*5,(1.14-a)*4);
  const low=THREE.MathUtils.lerp(top,bottom,weight);
  return [Math.asin(Math.min(low,top)),Math.asin(top)];
 }
 const segments=144,steps=32;
 for(const upper of [true,false]){
  const base=pos.length/3;
  for(let i=0;i<=segments;i++){
   const a=-Math.PI+i*2*Math.PI/segments;
   const [low,high]=edge(a);
   for(let j=0;j<=steps;j++){
    const t=upper?THREE.MathUtils.lerp(high,Math.PI/2,j/steps):THREE.MathUtils.lerp(-Math.PI/2,low,j/steps);
    vertex(a,t,false);vertex(a,t,true);
    if(i&&j){
     const d=base+2*(i*(steps+1)+j),c=d-2*(steps+1);
     idx.push(c-2,d-2,d,c-2,d,c,c-1,d+1,d-1,c-1,c+1,d+1);
    }
   }
   if(i){
    const d=base+2*(i*(steps+1)+(upper?0:steps)),c=d-2*(steps+1);
    if(upper)idx.push(c,c+1,d+1,c,d+1,d);
    else idx.push(c,d,d+1,c,d+1,c+1);
   }
  }
 }
 const shell=new THREE.BufferGeometry();
 shell.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
 shell.setAttribute('normal',new THREE.Float32BufferAttribute(normal,3));
 shell.setIndex(idx);
 mesh.geometry.dispose();mesh.geometry=shell;
 mesh.material=new THREE.MeshStandardMaterial({color:0xe1ded8,metalness:.69,roughness:.34});
 const centers:THREE.Vector3[]=[];
 // Offset close-packed rows conform to the inside of the sphere. The second
 // layer shows through the gaps and at glancing angles.
 for(const r of [.872,.708]){
  for(let k=0;k<7;k++){
   const t=.122+k*.183/r*.89,y=r*Math.sin(t),radius=r*Math.cos(t);
   const step=2*Math.asin(.091/radius);
   for(let j=-9;j<=9;j++){
    const a=(j+(k%2)*.5)*step;
    if(Math.abs(a)>1.47||t>1.38)continue;
    centers.push(new THREE.Vector3(radius*Math.sin(a),y,radius*Math.cos(a)));
   }
  }
 }
 const beads=new THREE.InstancedMesh(new THREE.SphereGeometry(.089,16,12),
   new THREE.MeshStandardMaterial({color:0xd29b51,metalness:.72,roughness:.33}),centers.length);
 beads.name='Bronze spheres';
 centers.forEach((c,i)=>{
  beads.setMatrixAt(i,new THREE.Matrix4().makeTranslation(c));
  beads.setColorAt(i,new THREE.Color().setScalar(.49+.48*Math.pow(Math.sin(i*18.1),2)));
 });
 mesh.add(beads);
}

export function prepareLandmarkGeometry(group:THREE.Group,id:string){
 if(id==='buildings-27')guanghua(group);
 if(id==='photo-teaching3-structure'){
  const mesh=group.getObjectByName('metal_sphere_sculpture')??group.getObjectByName('metal sphere sculpture');
  if(mesh instanceof THREE.Mesh)sculpture(mesh);
 }
}
