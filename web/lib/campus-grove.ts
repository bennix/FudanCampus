import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';

// Keep every original mesh available for aerial views and slow connections.
// A plant ID covers both the old trunk and all its sprays. Only remove them
// when a complete replacement is actually being drawn at the same location.
type Plant=[number,number,number,number,number,number,('tulip'|'redTip'|'evergreen')?];
type Choice={group:T.Object3D,id:number,p:Plant,d:number};
type Batch={mesh:T.InstancedMesh,local:T.Matrix4};
// Irregular bark ridges in world metres. Thin leaves receive a small
// transmitted component on their reverse side instead of opaque black.
function surface(m:T.MeshStandardMaterial){
 m.onBeforeCompile=shader=>{
  shader.vertexShader='varying vec3 plantP;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
   #include <begin_vertex>
   plantP=(instanceMatrix*vec4(position,1.)).xyz;
  `);
  shader.fragmentShader='varying vec3 plantP;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
   #include <color_fragment>
   if(diffuseColor.r>diffuseColor.g*1.1 && diffuseColor.r<.3){
    float u=plantP.x*.87+plantP.z*.68;
    float y=plantP.y;
    float twist=sin(.43*y+u*5.)+sin(y*2.3+u*11.)*.38;
    float ribs=sin(145.*u+twist*7.)*.14+sin(58.*u+twist*3.)*.24;
    diffuseColor.rgb*=.97+ribs*(1.-smoothstep(.004,.03,length(fwidth(plantP))));
   }
  `).replace('#include <opaque_fragment>',`
   if(diffuseColor.g>diffuseColor.r)outgoingLight+=diffuseColor.rgb*(gl_FrontFacing?.055:.15);
   #include <opaque_fragment>
  `);
 };
}

const url=new URL('./botany.glb',import.meta.url).href;
const originals=new WeakMap<T.BufferGeometry,Uint16Array|Uint32Array>();
function mask(group:T.Object3D,hidden:Set<number>){
 group.traverse(o=>{
  if(!(o instanceof T.Mesh))return;
  const g=o.geometry as T.BufferGeometry,ids=g.attributes._plant,ix=g.index;
  if(!ids||!ix)return;
  if(!originals.has(g))originals.set(g,ix.array.slice() as Uint16Array|Uint32Array);
  const source=originals.get(g)!;
  let count=0;
  for(let j=0;j<source.length;j+=3){
   if(hidden.has(ids.getX(source[j])))continue;
   ix.array[count++]=source[j];
   ix.array[count++]=source[j+1];
   ix.array[count++]=source[j+2];
  }
  ix.needsUpdate=true;
  g.setDrawRange(0,count);
 });
}

export function campusGrove(scene:T.Scene,mobile:boolean,redraw:()=>void){
 const batches=new Map<string,Batch>();
 const masked=new Map<T.Object3D,Set<number>>();
 const previous=new T.Vector3(Infinity,0,0);
 const frustum=new T.Frustum(),sphere=new T.Sphere();
 const matrix=new T.Matrix4(),rotation=new T.Quaternion(),yAxis=new T.Vector3(0,1,0);
 const scale=new T.Vector3(),position=new T.Vector3(),color=new T.Color(),white=new T.Color();
 let requested=false,disposed=false,dirty=true,showing=false,aspect=0;
 const forward=new T.Vector3(),lastDirection=new T.Vector3();
 async function load(){
  requested=true;
  try{
   const gltf=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url);
   gltf.scene.updateMatrixWorld(true);
   gltf.scene.traverse(o=>{
    if(!(o instanceof T.Mesh))return;
    if(disposed){o.geometry.dispose();o.material.dispose();return;}
    surface(o.material);
    const mesh=new T.InstancedMesh(o.geometry,o.material,384);
    mesh.name='Botany '+o.name;
    mesh.count=0;
    mesh.castShadow=mesh.receiveShadow=!mobile;
    mesh.frustumCulled=false; // Individual crowns are tested below.
    mesh.layers.enable(4); // also visible to the garden reflection camera
    batches.set(o.name,{mesh,local:o.matrixWorld.clone()});
    scene.add(mesh);
   });
   dirty=true;
   redraw();
  }catch(error){console.warn('Using overview planting',error);}
 }
 function update(model:T.Group,camera:T.Camera,show:boolean){
  if(!requested&&show&&camera.position.y<60)void load();
  if(!batches.size)return;
  camera.getWorldDirection(forward);
  if(!dirty&&aspect===camera.projectionMatrix.elements[0]&&showing===show&&camera.position.distanceToSquared(previous)<.16&&forward.dot(lastDirection)>.998)return;
  aspect=camera.projectionMatrix.elements[0];showing=show;previous.copy(camera.position);lastDirection.copy(forward);dirty=false;
  frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
  const options:Choice[]=[];
  if(show&&camera.position.y<65)for(const group of model.children){
   const plants=group.userData.plantings as Plant[]|undefined;
   if(!plants||!group.visible)continue;
   for(let i=0;i<plants.length;i++){
    const p=plants[i],[x,y,z,r,h]=p;
    sphere.center.set(x,y+(r?h:h*.56),z).add(group.position);
    sphere.radius=r?Math.max(r,h)*1.45:h*.75;
    const d=camera.position.distanceTo(sphere.center);
    if(d>(r?Math.min(46,31+10*Math.abs(r)):Math.min(98,35+h*4.5))||!frustum.intersectsSphere(sphere))continue;
    options.push({group,id:i+1,p,d});
   }
  }
  for(const {mesh} of batches.values())mesh.count=0;
  const next=new Map<T.Object3D,Set<number>>();
  let treeBudget=mobile?520000:1510000,shrubBudget=mobile?235000:540000;
  for(const {group,id,p,d} of options.sort((a,b)=>a.d-b.d)){
   const [x,y,z,r,h,tint,bed]=p;
   const budget=r?shrubBudget:treeBudget;
   const near=d<(r?Math.max(3.8,r*8):18)*(mobile?.58:1);
   let key:string;
   if(bed){
    // A single quality choice for the entire bed avoids partial replacement.
    const detail=Math.hypot(camera.position.x+40,camera.position.z+60)<(mobile?6:25);
    key=bed+Number(detail);
    if(bed==='tulip')key+=Math.floor(1.49+1.49*Math.sin(x*2.1+z*.92+Math.sin(id)*1.27));
   }
   else if(!r)key=near&&budget>650000?'tree1':d>36||budget<175000?'treeFar':'tree0';
   else key=(r<.62&&d>5)||budget<172000?'bush':near?'shrub1':'shrub0';
   const {mesh,local}=batches.get(key)!,cost=mesh.geometry.index!.count/3;
   if((!bed&&budget<cost)||mesh.count>=mesh.instanceMatrix.count)continue;
   if(!bed){if(r)shrubBudget-=cost;else treeBudget-=cost;}
   const a=x*37.42+z*15.17;
   const width=r?Math.abs(r)*(key==='bush'?1.2:.96):h*.086;
   position.set(x,y,z).add(group.position);
   rotation.setFromAxisAngle(yAxis,a);
   scale.set(width*(1+.1*Math.sin(a)),r?h*.97:h*.094,width);
   if(bed==='tulip')scale.set(1,.96+.115*Math.sin(a*2.37),1);
   matrix.compose(position,rotation,scale);
   if(bed==='tulip'){
    matrix.elements[1]-=.13*matrix.elements[2];
    matrix.elements[9]-=.13*matrix.elements[10];
   }
   mesh.setMatrixAt(mesh.count,matrix.multiply(local));
   color.setHex(tint).multiplyScalar(2.6).lerp(white,.68);
   if(bed)color.setRGB(.92+.12*Math.sin(a),.91+.14*Math.cos(a),.92+.11*Math.sin(a));
   mesh.setColorAt(mesh.count++,color);
   if(!next.has(group))next.set(group,new Set());
   next.get(group)!.add(id);
  }
  // Legacy trunks form one batch, but their crowns stream in separate tiles.
  const trunks=model.children.find(g=>g.userData.lodAssetId==='shared-05');
  const ids=trunks&&next.get(trunks);
  if(ids)for(const group of model.children){
   if(!group.visible||!group.userData.lodAssetId?.startsWith('campus-tree-'))continue;
   const local=new Set<number>();
   for(const id of group.userData.crownIDs??[])if(ids.has(id))local.add(id);
   if(local.size)next.set(group,local);
  }
  let changed=false;
  for(const [group,ids] of masked){
   if(!group.parent){masked.delete(group);continue;}
   if(!next.has(group)){changed=true;mask(group,new Set());masked.delete(group);}
   else if(ids.size===next.get(group)!.size&&[...ids].every(i=>next.get(group)!.has(i)))next.delete(group);
  }
  for(const [group,ids] of next){mask(group,ids);masked.set(group,ids);}
  for(const {mesh} of batches.values()){
   mesh.visible=mesh.count>0;
   mesh.instanceMatrix.needsUpdate=true;
   if(mesh.instanceColor)mesh.instanceColor.needsUpdate=true;
  }
  return changed||next.size>0;
 }
 return {update,invalidate(){dirty=true;},dispose(){
  disposed=true;
  for(const {mesh} of batches.values()){
   mesh.removeFromParent();mesh.geometry.dispose();mesh.dispose();
   (mesh.material as T.Material).dispose();
  }
  masked.clear();
 }};
}
