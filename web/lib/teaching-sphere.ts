import * as THREE from 'three';

const turn=Math.PI*2;
const period=20; // Seconds per turn for the virtual exhibit, not a measured speed.

// The shell carries the bronze inserts as children. Only turn that mesh, never
// the plinth, camera, or the building group that is replaced by the LOD loader.
export class TeachingSphere {
 private group?:THREE.Object3D;
 private mesh?:THREE.Object3D;
 private angle=0;
 private last?:number;
 private bounds=new THREE.Sphere();
 private frustum=new THREE.Frustum();
 private projection=new THREE.Matrix4();

 sync(model:THREE.Group){
  if(this.group?.parent===model&&this.group.visible)return;
  this.group=model.children.find(o=>o.visible&&o.userData.lodAssetId==='photo-teaching3-structure');
  this.mesh=this.group?.getObjectByName('Bronze spheres')?.parent??undefined;
  if(!this.mesh)return;
  this.mesh.rotation.y=this.angle;
  this.mesh.getWorldPosition(this.bounds.center);
  this.bounds.radius=this.mesh.getWorldScale(new THREE.Vector3()).x;
 }

 update(camera:THREE.Camera,now:number,enabled=true){
  if(!this.mesh||!enabled||camera.position.distanceToSquared(this.bounds.center)>80*80){
   this.last=undefined;
   return false;
  }
  // Don't wake an otherwise idle renderer for an out-of-view sculpture.
  camera.updateWorldMatrix(true,false);
  this.projection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
  if(!this.frustum.setFromProjectionMatrix(this.projection).intersectsSphere(this.bounds)){
   this.last=undefined;
   return false;
  }
  const elapsed=now-(this.last??now);
  if(this.last!==undefined&&elapsed<1000/30-1)return false;
  this.last=now;
  if(!elapsed)return false;
  this.turnBy(Math.min(elapsed,250)*turn/(1000*period));
  return true;
 }

 turnBy(radians:number){
  this.angle=(this.angle+radians)%turn;
  if(this.mesh)this.mesh.rotation.y=this.angle;
 }

 // Treat the hollow lip and the exposed beads as a single touch target.
 hit(ray:THREE.Ray){
  return !!this.mesh&&ray.intersectsSphere(this.bounds);
 }
}

// Capture only drags begun on the sculpture in its close-up. Background
// gestures continue to reach OrbitControls, including normal camera orbit.
export function bindSphereDrag(canvas:HTMLCanvasElement,camera:THREE.Camera,
 sphere:TeachingSphere,enabled:()=>boolean,redraw:()=>void,signal:AbortSignal){
 let drag:{id:number;x:number}|undefined;
 const end=(e:PointerEvent)=>{if(e.pointerId===drag?.id)drag=undefined;};
 canvas.addEventListener('pointerdown',e=>{
  if(!enabled()||e.button!==0||!e.isPrimary||drag)return;
  const r=canvas.getBoundingClientRect();
  const pointer=new THREE.Vector2((e.clientX-r.left)*2/r.width-1,1-(e.clientY-r.top)*2/r.height);
  const ray=new THREE.Raycaster();
  ray.setFromCamera(pointer,camera);
  if(!sphere.hit(ray.ray))return;
  e.stopImmediatePropagation();
  canvas.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,x:e.clientX};
 },{capture:true,signal});
 canvas.addEventListener('pointermove',e=>{
  if(!drag||drag.id!==e.pointerId||!enabled())return;
  sphere.turnBy((e.clientX-drag.x)*Math.PI/Math.min(canvas.clientWidth,canvas.clientHeight));
  drag.x=e.clientX;
  redraw();
 },{signal});
 for(const event of ['pointercancel','pointerup','lostpointercapture'] as const)
  canvas.addEventListener(event,end,{signal});
 window.addEventListener('blur',()=>{drag=undefined;},{signal});
 return ()=>!!drag;
}
