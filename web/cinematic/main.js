import {TeachingSphere} from '../lib/teaching-sphere';
import {loadVertices} from '../lib/walk-transfer.mjs';
import * as T from 'three';
import { finish,skyline } from './finish';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CampusLod, viewAssets } from '../lib/campus-lod';
import { WalkWorld, Walker } from '../lib/campus-walk';
import { createGateArms } from '../lib/gate-arms.mjs';
import { lightRig, prepare } from './lighting';

const $=s=>document.querySelector(s);
const mobile=matchMedia('(pointer:coarse)').matches;
const reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
const shots=[
  ['光华楼',[187,14,-111],[131,35,-224],49,-.38,[131,0,-125]],
  ['东花园春樱',[166,1.85,-144],[163.13,3,-153.8],42,-.5,[161.5,0,-137.3]],
  ['复旦校门',[-40,2.05,26],[-40,4,-6.4],37,.41],
  ['曦园',[15,5.8,-18],[26,1.2,-32],45,.36,[-3,0,0]],
  ['第三教学楼',[33,4,-83],[26,6.2,-101],60,-.3,[31,0,-82]],
  ['理科图书馆',[-83,3.8,-65],[-88.5,3.8,-87.8],49,-.4,[-88.5,0,-77.8]],
  ['邯郸全景',[-305,415,238],[-40,0,-245],52,.42,[-40,0,14]]
].map(([name,p,t,fov,arc,entry=p])=>({name,p:new T.Vector3(...p),t:new T.Vector3(...t),fov,arc,entry:new T.Vector3(...entry)}));
const scene=new T.Scene(),model=new T.Group(),camera=new T.PerspectiveCamera(45,1,.12,4200);
const renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'});
const canvas=renderer.domElement;
$('#world').append(canvas);canvas.tabIndex=0;canvas.setAttribute('aria-label','拖动环视，步行时使用方向键移动');
renderer.shadowMap.enabled=true;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.type=T.PCFSoftShadowMap;
renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.02;
const controls=new OrbitControls(camera,canvas);
Object.assign(controls,{enableDamping:true,dampingFactor:.085,maxDistance:1850,minDistance:2,rotateSpeed:.55,maxPolarAngle:Math.PI*.75});
const rig=lightRig(scene,renderer,mobile),gate=createGateArms();
scene.add(model,gate.group,skyline());
const render=!mobile&&renderer.extensions.has('EXT_color_buffer_float')?finish(renderer,camera):s=>renderer.render(s,camera);
rig.preset(true);
let warm=true,index=0,mode=reduced?'orbit':'tour',walker,world,drag,elapsed=0,clock=0,last=0,refresh=-1,dirty=true,ready=false;
const keys=new Set(),up=new T.Vector3(0,1,0),direction=new T.Vector3();
const current=()=>shots[index];
const duration=14;
const veil=document.createElement('div');
veil.id='cut';$('#world').append(veil);
const progress=document.createElement('div');
progress.id='progress';$('#hud').append(progress);
function cut(){
  const running=mode==='tour';
  veil.style.opacity=running?String(1-T.MathUtils.smoothstep(Math.min(elapsed,duration-elapsed),.04,.68)):'0';
  progress.style.transform=`scaleX(${running?elapsed/duration:0})`;
}
function frameLens(){
  camera.aspect=innerWidth/innerHeight;
  const portrait=camera.aspect<.9&&!walker;
  camera.fov=walker?67:current().fov+(portrait?(index===0?25:16):0);
  if(!walker&&index===5)camera.fov=T.MathUtils.clamp(T.MathUtils.radToDeg(2*Math.atan(.73/camera.aspect)),current().fov,114);
  if(portrait&&index!==5)camera.setViewOffset(innerWidth,innerHeight,0,innerHeight*.08,innerWidth,innerHeight);
  else camera.clearViewOffset();
}
function resize(){
  renderer.setPixelRatio(Math.min(devicePixelRatio,mobile?1.25:1.6));renderer.setSize(innerWidth,innerHeight);
  frameLens();
}
resize();addEventListener('resize',resize);
function setCamera(){
  const shot=current();
  controls.target.copy(shot.t);camera.position.copy(shot.p);
  camera.near=shot.p.y>100?1:.12;frameLens();
  controls.enableDamping=false;controls.update();controls.enableDamping=true;
}
function walkHere(){
  const shot=current();
  walker=new Walker(world,shot.entry);camera.position.copy(walker.eye());
  camera.lookAt(shot.t);camera.rotation.reorder('YXZ');
  camera.near=.08;frameLens();canvas.focus();
}
function display(){
  $('#place').textContent=current().name;$('#counter').textContent=`0${index+1} / 0${shots.length}`;
  document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===mode));
  document.querySelectorAll('#stops button').forEach((b,i)=>b.setAttribute('aria-current',i===index));
  document.body.classList.toggle('walking',mode==='walk');
  $('#hint').textContent=mode==='walk'?(mobile?'方向键移动 · 拖动环视':'WASD 移动 · Shift 快走 · 拖动环视'):
    mode==='tour'?'拖动画面接管镜头':mobile?'单指旋转 · 双指缩放':'拖动旋转 · 滚轮缩放 · 右键平移';
}
function show(i){
  index=(i+shots.length)%shots.length;elapsed=0;keys.clear();refresh=-1;
  if(mode==='walk')walkHere();else setCamera();
  display();cut();dirty=true;
}
async function change(next){
  if(next===mode)return;
  if(next==='walk'&&!world){
    const button=$('[data-mode=walk]');button.disabled=true;$('#hint').textContent='正在加载室外碰撞…';
    try{
      const [vertices,areas]=await Promise.all([loadVertices('../'),fetch('../walk-interiors.json')]);
      if(!areas.ok)throw Error('碰撞数据不可用');
      world=new WalkWorld(vertices,await areas.json());
    }catch(error){$('#hint').textContent='无法载入步行数据，请重试';console.error(error);return;}
    finally{button.disabled=false;}
  }
  const previous=mode;mode=next;controls.enabled=mode!=='walk';keys.clear();drag=null;
  if(previous==='walk')walker=null;
  if(previous==='tour'&&next==='orbit'){display();cut();}else show(index);
}
shots.forEach(({name},i)=>{
  const b=document.createElement('button');b.title=name;b.setAttribute('aria-label',name);b.onclick=()=>show(i);$('#stops').append(b);
});
$('#next').onclick=()=>show(index+1);$('#prev').onclick=()=>show(index-1);
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>change(b.dataset.mode));
$('#light').onclick=()=>{warm=!warm;rig.preset(warm);$('#light span').textContent=warm?'斜阳':'晴昼';};
$('#hide').onclick=$('#restore').onclick=()=>document.body.classList.toggle('clean');
$('#full').hidden=!document.fullscreenEnabled;
$('#full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
controls.addEventListener('start',()=>{if(mode==='tour')change('orbit');});
canvas.onpointerdown=e=>{if(!walker)return;drag=e.pointerId;canvas.setPointerCapture(e.pointerId);};
canvas.onpointermove=e=>{
  if(!walker||e.pointerId!==drag)return;
  camera.rotation.y-=e.movementX*.004;camera.rotation.x=T.MathUtils.clamp(camera.rotation.x-e.movementY*.004,-1.35,1.35);
};
canvas.onlostpointercapture=()=>drag=null;
addEventListener('keydown',e=>{
  if(e.metaKey||e.altKey||e.ctrlKey)return;
  if(e.code==='KeyH'&&!e.repeat)$('#hide').click();
  if(e.code==='Escape'){document.body.classList.remove('clean');change('orbit');}
  if(walker){keys.add(e.code);if(e.code.startsWith('Arrow'))e.preventDefault();}
  else if(!e.repeat&&['ArrowLeft','ArrowRight'].includes(e.code))show(index+(e.code==='ArrowRight'?1:-1));
});
addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>keys.clear());
for(const b of document.querySelectorAll('.pad button')){
  b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);keys.add(b.dataset.key);};
  b.onlostpointercapture=()=>keys.delete(b.dataset.key);
}
function move(dt){
  const down=(a,b)=>Number(keys.has(a)||keys.has(b));
  direction.set(down('KeyD','ArrowRight')-down('KeyA','ArrowLeft'),0,down('KeyS','ArrowDown')-down('KeyW','ArrowUp')).normalize().applyAxisAngle(up,camera.rotation.y);
  walker.move(direction,dt,down('ShiftLeft','ShiftRight')?5.8:2.7);camera.position.copy(walker.eye());
}
function travel(dt){
  elapsed+=dt;
  if(elapsed>=duration)show(index+1);
  cut();
  const t=T.MathUtils.smoothstep(elapsed,0,duration),shot=current();
  camera.position.copy(shot.p).sub(shot.t).applyAxisAngle(up,shot.arc*t).multiplyScalar(1-.085*t).add(shot.t);
  camera.position.y+=Math.sin(Math.PI*t)*(index===0?5:.45);camera.lookAt(shot.t);
}
const url=new URL('../campus-lod.json',location.href);
const shotAssets=['guanghua','cherry','gate','xiyuan','teaching3','library','overview'].map(viewAssets);
const sculpture=new TeachingSphere();
const lod=new CampusLod(model,url.href,mobile,prepare,()=>{sculpture.sync(model);dirty=true;});
function frame(now){
  if(document.hidden)return;
  const dt=Math.min(.075,(now-last)*.001);last=now;clock+=dt;
  if(walker)move(dt);else if(mode==='tour'&&ready)travel(dt);else controls.update();
  if(now-refresh>180||refresh<0||dirty){lod.update(camera,walker?[]:shotAssets[index],!ready&&index===0);refresh=now;}
  if(dirty){
    renderer.shadowMap.needsUpdate=true;dirty=false;
    if(!ready&&['shared-00','buildings-27','shared-guanghua-landscape'].every(id=>model.children.some(g=>g.userData.lodAssetId===id))){
      ready=true;$('#loading').classList.add('ready');
    }
  }
  if(gate.update(walker?camera.position:null,dt))renderer.shadowMap.needsUpdate=true;
  sculpture.update(camera,now,!reduced);
  rig.update(camera,walker?camera.position:controls.target,clock);
  render(scene);
}
show(0);
fetch(url).then(r=>r.json()).then(manifest=>{
  lod.initialize(manifest);renderer.setAnimationLoop(frame);
  if(import.meta.env.DEV)window.campus={camera,model,renderer,controls,get walker(){return walker;}};
}).catch(()=>$('#loading').textContent='校园清单加载失败，请刷新重试');
setTimeout(()=>{if(!ready&&model.children.length)$('#loading').textContent='正在载入光华楼与道路，请稍候…';},6500);
setTimeout(()=>{if(!ready&&model.children.some(g=>g.userData.lodAssetId)){ready=true;$('#loading').classList.add('ready');}},20000);
