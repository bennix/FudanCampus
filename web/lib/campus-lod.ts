import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {allocateTiers,type Tier} from './lod-policy';
export type LodAsset={id:string;name:string;labelPosition?:[number,number,number];position:[number,number,number];rotation:[number,number,number];bounds:{min:[number,number,number];max:[number,number,number]};nearDistance:number;mediumDistance:number;tiers:{url:string;revision:string;bytes:number;packedBytes?:number;bundle?:{url:string;offset:number;length:number};triangles:number}[]};
export type LodManifest={version:number;assets:LodAsset[]};
// A preset may look at a landmark from far outside its bounding box.
const landmarks:Record<string,string>={
 gate:'65',chemistry:'55',library:'56',physics:'20',guanghua:'27',xianghui:'29',zibin:'43',
 teaching4:'17',teaching:'46',office:'51',hanbing:'42',yifu:'16','yifu-science':'14',
 canteen:'5',gym:'3',warehouse:'7',
};
export function viewAssets(key:string):string[]{
 const stem=key.split('-')[0],building=landmarks[key]??landmarks[stem];
 if(building){
  const ids=['buildings-'+building];
  if(['chemistry','library'].includes(stem))ids.push('shared-landscape-front-science');
  if(stem==='gate')ids.push('shared-58','shared-south-avenues');
  if(key==='gym')ids.push('shared-03-north3','shared-03');
  if(stem==='xianghui')ids.push('shared-landscape-front-xianghui');
  if(stem==='guanghua')ids.push('shared-guanghua-landscape');
  return ids;
 }
 if(stem==='yeyaozhen')return ['photo-yeyaozhen-structure','photo-yeyaozhen-south'];
 if(['teaching3','xiyuan'].includes(stem))return ['photo-'+stem+'-structure','photo-'+stem+'-surface'];
 if(stem==='teaching5'||stem==='teaching6'||['wenke','bookstore','arts-library','south'].includes(key))return ['shared-south-academic'];
 if(['zhengda','south-pool','south-campus'].includes(key))return ['shared-south-sports'];
 if(key==='south-dining')return ['shared-south-residences'];
 if(key==='dormitories')return ['shared-03','shared-03-north2','shared-03-north3'];
 if(['yanyuan','oldgate','japan','history','yizhu'].includes(stem))return ['shared-01'];
 if(key==='danyuan-area')return ['shared-02','buildings-27'];
 if(stem==='sundial'||stem==='danyuan'||key==='science-hall')return ['shared-02'];
 if(stem==='cherry'||stem==='heart')return ['shared-guanghua-landscape','guanghua-cherry'];
 if(stem==='claimed')return ['buildings-46','buildings-51','shared-claimed-46-51-landscape'];
 if(key==='riyue'||key==='avenue')return ['shared-south-avenues'];
 if(stem==='statue')return ['shared-58','shared-south-avenues'];
 if(key==='overview'||key==='map')return ['shared-00','buildings-27','shared-south-avenues','shared-south-landscape'];
 return [];
}
export function disposeGroup(group:THREE.Object3D){
 const geometries=new Set<THREE.BufferGeometry>(),materials=new Set<THREE.Material>(),textures=new Set<THREE.Texture>();
 group.traverse(o=>{if(o instanceof THREE.Mesh){if(o instanceof THREE.InstancedMesh)o.dispose();geometries.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:[o.material]){materials.add(m);for(const v of Object.values(m))if(v instanceof THREE.Texture&&!v.isRenderTargetTexture)textures.add(v);}}});
 geometries.forEach(g=>g.dispose());textures.forEach(t=>t.dispose());materials.forEach(m=>m.dispose());
}
export type LodProgress={total:number;loaded:number;active:number;failed:number;complete:boolean};
export class CampusLod {
 private progressKey="";
 private report(){
  if(this.stopped)return;
  const total=this.entries.length,loaded=this.entries.filter(e=>e.ready&&e.current===e.target).length,failed=this.entries.filter(e=>e.failures>0&&(!e.ready||e.current!==e.target)).length;
  const progress={total,loaded,active:this.active,failed,complete:total>0&&loaded===total&&this.active===0};
  const key=JSON.stringify(progress);if(key!==this.progressKey){this.progressKey=key;this.onProgress(progress);}
 }
 private loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
 private stopped=false;
 private active=0;
 private camPos=new THREE.Vector3();
 private slowUntil=0;
 private bundles=new Map<string,Promise<ArrayBuffer|undefined>>();
 private bundleAbort=new AbortController();
 private async inflate(url:URL,signal:AbortSignal,length:number){
  const response=await fetch(url,{signal});
  if(!response.ok||!response.body)return;
  const data=await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  if(data.byteLength===length)return data;
 }
 private constrained(){
  const connection=(globalThis.navigator as Navigator & {connection?:{effectiveType?:string;saveData?:boolean}})?.connection;
  return connection?.saveData||['slow-2g','2g','3g'].includes(connection?.effectiveType??'')||performance.now()<this.slowUntil;
 }
 private entries:{asset:LodAsset;box:THREE.Box3;far:THREE.Group;ready:boolean;detail?:THREE.Group;current:Tier;target:Tier;wanted:Tier;request?:AbortController;retryAt:number;failures:number}[]=[];
 private pending=new Set<AbortController>();
 private queue:typeof this.entries=[];
 private cursor=0;
 pause(){this.queue=[];}
 constructor(private root:THREE.Group,private base:string,private mobile:boolean,private prepare:(g:THREE.Group)=>void,private changed:()=>void,private onProgress:(progress:LodProgress)=>void=()=>{}){}
 private async load(asset:LodAsset,tier:Tier,signal:AbortSignal){
  const file=asset.tiers[tier];const url=new URL(file.url,this.base);url.searchParams.set('v',file.revision);
  const started=performance.now();
  let transferUrl=url;
  let data:ArrayBuffer|undefined;
  if(typeof DecompressionStream==='function'){
   const bundle=file.bundle;
   if(bundle){
    // Only far tiles are bundled. Their requests live until scene disposal,
    // independently of individual detail upgrades and camera switches.
    let pending=this.bundles.get(bundle.url);
    if(!pending){
     pending=this.inflate(new URL(bundle.url,this.base),this.bundleAbort.signal,bundle.length).catch(()=>undefined);
     this.bundles.set(bundle.url,pending);
    }
    const bytes=await pending;
    data=bytes?.slice(bundle.offset,bundle.offset+file.bytes);
    if(signal.aborted)throw new DOMException('Aborted','AbortError');
   }
   if(!data&&file.packedBytes){
    const packed=new URL(url);packed.pathname+='.bin';
    try{data=await this.inflate(packed,signal,file.bytes);if(data)transferUrl=packed;}
    catch(error){if(signal.aborted)throw error;}
   }
  }
  const transferred=transferUrl===url?file.bytes:file.packedBytes!;
  if(!data){
   const response=await fetch(url,{signal});
   if(!response.ok)throw Error(`${asset.name}: ${response.status}`);
   data=await response.arrayBuffer();
  }
  if(signal.aborted)throw new DOMException('Aborted','AbortError');
  // A delayed first byte on small files is latency, not a bandwidth estimate.
  if(!file.bundle&&transferred>=256*1024){
   const records=performance.getEntriesByName(transferUrl.href,'resource');
   const resource=records[records.length-1] as PerformanceResourceTiming|undefined;
   const elapsed=resource?.responseStart?resource.responseEnd-resource.responseStart:performance.now()-started;
   if(elapsed>1500&&transferred*this.active/elapsed<180)this.slowUntil=performance.now()+30000;
  }
  const gltf=await this.loader.parseAsync(data,new URL('.',url).href);const g=gltf.scene;
  if(this.stopped||signal.aborted){disposeGroup(g);throw new DOMException('Aborted','AbortError');}
  g.userData.lodAssetId=asset.id;g.position.fromArray(asset.position);g.rotation.fromArray(asset.rotation);this.prepare(g);return g;
 }
 private placeholder(asset:LodAsset){
  const g=new THREE.Group();g.name='Loading: '+asset.name;g.userData.loadingPlaceholder=true;
  const box=new THREE.Box3(new THREE.Vector3(...asset.bounds.min),new THREE.Vector3(...asset.bounds.max)),size=box.getSize(new THREE.Vector3());
  // Bounds are already in world space. Never cover a whole shared district with a tall box.
  if(asset.id!=='buildings-65'&&size.x<200&&size.z<200&&!/vegetation|tree|shrub|landscape|surface|cherry/.test(asset.id)){
   const mesh=new THREE.Mesh(new THREE.BoxGeometry(Math.max(.1,size.x),Math.max(.1,size.y),Math.max(.1,size.z)),new THREE.MeshLambertMaterial({color:0xc8c9bd}));mesh.position.copy(box.getCenter(new THREE.Vector3()));g.add(mesh);
  }
  if(asset.id==='shared-00'){
   const ground=new THREE.Mesh(new THREE.BoxGeometry(size.x,.1,size.z),new THREE.MeshLambertMaterial({color:0xbac5a3}));ground.position.set((box.min.x+box.max.x)/2,box.min.y-.05,(box.min.z+box.max.z)/2);g.add(ground);
  }
  return g;
 }
 initialize(manifest:LodManifest){
  this.entries=manifest.assets.map(asset=>{const far=this.placeholder(asset);this.root.add(far);return {asset,box:new THREE.Box3(new THREE.Vector3(...asset.bounds.min),new THREE.Vector3(...asset.bounds.max)),far,ready:false,current:0 as Tier,target:0 as Tier,wanted:0 as Tier,retryAt:0,failures:0};});
  this.changed();this.report();

 }

 update(camera:THREE.Camera,focus:readonly string[]=[],essentialsOnly=false){
  if(this.stopped)return;
  camera.updateMatrixWorld();
  const camPos=camera.getWorldPosition(this.camPos);
  const items=this.entries.map(e=>({id:e.asset.id,distance:e.box.distanceToPoint(camPos),priority:e.box.distanceToPoint(camPos)+e.box.getSize(new THREE.Vector3()).length()*.075,current:e.current,nearDistance:e.asset.nearDistance,mediumDistance:e.asset.mediumDistance,triangles:e.asset.tiers.map(t=>t.triangles)}));
  // Reserve detail for the selected facade before nearby street furniture.
  for(const item of items){
   const rank=focus.indexOf(item.id);
   if(rank>=0)item.priority=-1000+rank;
  }
  const limited=this.constrained();
  const targets=allocateTiers(items,this.mobile||!!limited);
  for(const e of this.entries){
   let wanted=targets.get(e.asset.id)!;
   if(limited&&wanted>0&&e.asset.tiers[wanted].bytes>1024*1024)wanted=e.asset.tiers[1].bytes<=1024*1024?1:0;
   // Some tiers point at byte-identical files. Keep the existing GPU objects.
   const tiers=e.asset.tiers;
   while(wanted>0&&tiers[wanted].revision&&tiers[wanted].revision===tiers[wanted-1].revision)wanted=(wanted-1) as Tier;
   e.target=wanted;
   if(!e.ready)wanted=0;
   if(wanted===2&&e.current===0&&(!tiers[1].revision||tiers[0].revision!==tiers[1].revision))wanted=1;
   if(e.wanted!==wanted){e.request?.abort();e.retryAt=0;e.failures=0;}
   e.wanted=wanted;
   // Downgrade immediately, retain the overview while a replacement is loading.
   if(e.current>wanted){if(e.detail){this.root.remove(e.detail);disposeGroup(e.detail);e.detail=undefined;}e.far.visible=true;e.current=0;this.changed();}
  }
  // Load visible ground with the selected landmark. Only then upgrade trees
  // or transfer distant districts. The camera can reprioritize pending work.
  const street=camPos.z>32?'shared-south-landscape':'shared-south-avenues';
  const ranked=items.map((item,i)=>{
   const entry=this.entries[i];
   let priority=item.priority;
   if(!entry.ready){
    if(item.id==='shared-00'||item.id===street||item.id==='shared-05')priority=Math.min(priority,-900);
    else if(item.id.startsWith('buildings-'))priority-=25;
   }else priority=priority<0?-800:priority+16;
   return {entry,priority};
  });
  this.queue=ranked.filter(({entry,priority})=>!essentialsOnly||(!entry.ready&&priority< -850))
   .sort((a,b)=>a.priority-b.priority).map(item=>item.entry);
  this.cursor=0;
  this.drain();
  this.report();
 }

 private drain(){
  if(this.stopped)return;
  const limit=this.constrained()?1:this.mobile?3:5;
  while(this.cursor<this.queue.length&&this.active<limit){
   const e=this.queue[this.cursor++];
   if(e.request||(e.ready&&e.wanted===e.current)||performance.now()<e.retryAt)continue;
   const tier=e.wanted,request=new AbortController();e.request=request;this.pending.add(request);this.active++;
   this.load(e.asset,tier,request.signal).then(g=>{
    if(this.stopped||e.wanted!==tier||request.signal.aborted){disposeGroup(g);return;}
    if(e.detail){this.root.remove(e.detail);disposeGroup(e.detail);}
    this.root.add(g);
    if(tier===0){this.root.remove(e.far);disposeGroup(e.far);e.far=g;e.ready=true;}
    else{e.detail=g;e.far.visible=false;}
    e.current=tier;e.failures=0;this.changed();
   }).catch(error=>{if(!request.signal.aborted&&!this.stopped){console.warn('LOD detail unavailable; overview retained',e.asset.id,error);e.failures++;e.retryAt=performance.now()+Math.min(60000,5000*2**e.failures);}}).finally(()=>{if(e.request===request)e.request=undefined;this.pending.delete(request);this.active--;
    // Refill free network slots without waiting for the camera's next update.
    if(!this.constrained()||e.current===e.target||e.failures)this.drain();
    if(this.bundles.size&&this.entries.every(item=>item.ready))this.bundles.clear();
    this.report();
   });
  }
 }
 stats(){
  let ready=0,far=0,medium=0,near=0,triangles=0;
  for(const e of this.entries){
   if(e.ready)ready++;
   if(e.current===2)near++;else if(e.current===1)medium++;else far++;
   triangles+=e.asset.tiers[e.current]?.triangles??0;
  }
  return {total:this.entries.length,ready,far,medium,near,triangles};
 }
 dispose(){this.stopped=true;this.pause();this.bundleAbort.abort();this.bundles.clear();this.pending.forEach(r=>r.abort());for(const e of this.entries){this.root.remove(e.far);disposeGroup(e.far);if(e.detail){this.root.remove(e.detail);disposeGroup(e.detail);}}this.entries=[];}
}
