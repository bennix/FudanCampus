/// <reference types="vite/client" />
'use client';
import LanguageSwitch from './LanguageSwitch';
import {ui} from '../lib/copy';
import {language, link, onLanguage, say} from '../lib/locale';
import CampusMap,{mapNumber,markVisit,visitedPlaces,type Location} from './CampusMap';
import {TeachingSphere,bindSphereDrag} from '../lib/teaching-sphere';
import {prepareLandmarkGeometry} from '../lib/landmark-geometry';
import {finishSurface,preparePackedMaterial} from '../lib/campus-surfaces';
import {campusGrove} from '../lib/campus-grove';
import {yanReflection} from '../lib/yan-reflection';
import FieldPhotos from './FieldPhotos';
import {createCampusXR} from './CampusXR';
import {patchIds,patchPose,pruneLegacyPatch} from './CampusPatch';
import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import {loadVertices} from '../lib/walk-transfer.mjs';
import {WalkWorld,Walker,labelBehindFacade,type Interior} from '../lib/campus-walk';
import {CampusLod,viewAssets,type LodProgress,type LodManifest} from '../lib/campus-lod';
import {buildingDetails, daylightSky, detailSurface} from '../lib/campus-details';
import {CampusXRController, VR_LANDMARKS, type XRTelemetry} from '../lib/campus-xr';
const stops = ['gate','chemistry','physics','library','guanghua'] as const;
type Stop = typeof stops[number];
import {createGateArms,removeBakedArms} from '../lib/gate-arms.mjs';
type LabelMode='auto'|'full'|'off';
type Building={id:string;name:string;position:[number,number,number];source:string;category:string;asset?:string};
type PerfSnapshot={
 fps:number;frameMs:number;calls:number;triangles:number;geometries:number;textures:number;
 lod:{total:number;ready:number;far:number;medium:number;near:number;triangles:number};
 mode:string;view:string;
};
const destinations:Record<string,string>={
 'S03':'teaching5','S26':'teaching6','74':'yeyaozhen','75':'yeyaozhen-south','5':'canteen','7':'warehouse',
 '5E':'danyuan','SD':'sundial','56':'library','39':'yizhu','41':'oldgate','48':'japan','49':'yanyuan','H01':'history','58':'statue',
 '29':'xianghui-front','65':'gate','27G':'guanghua-lawn','S06':'south-pool','S07':'zhengda',
 'S02':'wenke','S15':'south-dining','S27':'arts-library','42':'hanbing','46':'teaching','51':'office',
 '4':'dormitories','RW':'riyue','GA':'avenue',
};
const approaches:Record<string,[number,number]>={
 danyuan:[230.4,-246],'danyuan-area':[230.4,-246],'danyuan-door':[230.4,-257.9],sundial:[-39.13,-232.8],'sundial-dial':[-41.25,-233.5],'sundial-pools':[-40,-230],
 library:[-88.5,-77.8],'library-entry':[-88.5,-80.8],
 gate:[-40,26],'yanyuan-gate':[-221.83,-15.6],'yanyuan-bell':[-204.9,-27],history:[-337.5,-114],'history-door':[-337.5,-114],'yizhu-door':[-289.6,-73],yizhu:[-289.6,-82],oldgate:[-259.2,-26],'oldgate-tablet':[-259.2,-36.65],'oldgate-seal':[-259.2,-39],japan:[-229,-33],yanyuan:[-220,-21],
 yeyaozhen:[69.6,-53.7],'yeyaozhen-rear':[75,-30.5],'yeyaozhen-south':[78.4,-7.6],
 canteen:[-351.2,-483.3],'canteen-door':[-346.2,-484],warehouse:[-364.8,-254],
 gym:[-443,-494],liren:[19,-135],'science-hall':[-39,-246],'tu-library':[430,-59],
 south:[-40,52],wenke:[-42,100],teaching5:[-34,130],'teaching5-stairs':[-45.5,128],teaching6:[-52,126],'teaching6-north':[-49,132],bookstore:[6,116],'arts-library':[36,105],
 'south-campus':[-219,325],zhengda:[-195,326],'south-pool':[-284,330],'south-dining':[-430,320],
};
const libraryPhotos=[
 ['entry','理科图书馆入口宽平台、中央石阶和两侧弧形坡道'],
 ['street','理科图书馆沿街立面'],
 ['side','理科图书馆侧向细节'],
] as const;
const INITIAL_XR:XRTelemetry={
 mode:'off',nativeSupported:false,teleportValid:false,teleportDistance:null,
 gazeProgress:0,gazeTargetLabel:'',activeLandmark:null,eyeHeight:1.68,rigPosition:[0,0,0],
};
const views:{name:string;p:number[];t:number[];fov?:number;key?:string}[]=[
 {name:'全校鸟瞰',key:'overview',p:[-565,1050,1160],t:[-40,0,-58]},
 {name:'日月西路',key:'riyue',p:[-56,4.1,-55],t:[-56,3.1,-151],fov:59},
 {name:'光华大道',key:'avenue',p:[-23,3.9,-120],t:[105,2.3,-119],fov:61},
 {name:'邯郸路南侧',key:'south',p:[-200,195,308],t:[-27,0,105],fov:48},
 {name:'文科楼与五教',key:'wenke',p:[-2,45,174],t:[-47,14,97],fov:47},
 {name:'第五教学楼',key:'teaching5',p:[-34,6,131],t:[-49,6,118],fov:58},
 {name:'五教转角楼梯',key:'teaching5-stairs',p:[-42.2,12.5,132.6],t:[-49.4,5.6,121.62],fov:62},
 {name:'第六教学楼',key:'teaching6',p:[-52,9,126],t:[-49,6,148],fov:58},
 {name:'六教北侧俯视',key:'teaching6-north',p:[-23,36,99],t:[-47.5,6,146],fov:54},
 {name:'经世书局',key:'bookstore',p:[-1,4.3,119],t:[15,3,112.5],fov:49},
 {name:'南区全景',key:'south-campus',p:[-575,346,690],t:[-300,0,337],fov:47},
 {name:'正大体育馆',key:'zhengda',p:[-232,46,363],t:[-159,10,316],fov:48},
 {name:'南区露天游泳池',key:'south-pool',p:[-306,53,345],t:[-256,8,314],fov:48},
 {name:'复旦南区食堂',key:'south-dining',p:[-426,24,331],t:[-432,5,295],fov:52},
 {name:'相辉堂正面',key:'xianghui-front',p:[-308.8,3.9,-146],t:[-308.8,2.65,-171],fov:38},
 {name:'文科图书馆',key:'arts-library',p:[47,12,124],t:[35,6,96],fov:51},
 {name:'第三教学楼',key:'teaching3',p:[-10,26,-66],t:[21,6,-102],fov:50},
 {name:'三教金属球',key:'teaching3-sphere',p:[31.5,2.5,-89.9],t:[30.4,2.65,-94.7],fov:37},
 {name:'叶耀珍学生活动中心',key:'yeyaozhen',p:[75.6,5,-69],t:[69.6,6.72,-42.4],fov:55},
 {name:'叶耀珍楼与连廊',key:'yeyaozhen-rear',p:[38,26,-17],t:[70.4,6.4,-30.5],fov:54},
 {name:'叶耀珍楼（南楼）',key:'yeyaozhen-south',p:[89,9,14],t:[73,7.2,-18],fov:49},
 {name:'燕园',key:'yanyuan',p:[-226,13,-12],t:[-216,2,-29.5],fov:52},
 {name:'燕园门洞',key:'yanyuan-gate',p:[-222.32,1.64,-13.96],t:[-221.83,1.98,-19.45],fov:46},
 {name:'燕园小桥',key:'yanyuan-bridge',p:[-218,2.35,-20.3],t:[-214,1.32,-30],fov:48},
 {name:'燕园世纪钟亭',key:'yanyuan-bell',p:[-209.1,3.34,-24.47],t:[-204.9,3.36,-33.65],fov:52},
 {name:'老校门',key:'oldgate',p:[-259.2,2,-21.6],t:[-259.2,3.35,-41.6],fov:35},
 {name:'老校门匾额',key:'oldgate-tablet',p:[-259.2,3.56,-36.65],t:[-259.2,4.43,-41.1],fov:39},
 {name:'老校门校徽',key:'oldgate-seal',p:[-259.2,1.92,-39.78],t:[-259.2,1.91,-41.47],fov:51},
 {name:'日本研究中心',key:'japan',p:[-237.5,4.8,-24],t:[-234.2,5,-43],fov:49},
 {name:'新校史馆',key:'history',p:[-335.86,1.95,-99.55],t:[-343,5.7,-106.23],fov:65},
 {name:'新馆门廊',key:'history-door',p:[-337.34,1.77,-109.5],t:[-343.6,4.34,-113.27],fov:84},
 {name:'老校史馆（奕住堂）',key:'yizhu',p:[-289.6,1.95,-91.4],t:[-289.6,4.14,-67],fov:37},
 {name:'奕住堂正门',key:'yizhu-door',p:[-289.6,1.66,-77],t:[-289.6,2.47,-66],fov:36},
 {name:'曦园',key:'xiyuan',p:[-3,27,0],t:[24,2,-33],fov:48},
 {name:'第四教学楼',key:'teaching4',p:[-186.4,18,-157],t:[-154.4,9,-204],fov:48},
 {name:'四教书本雕塑',key:'teaching4-books',p:[-135,7,-179],t:[-142.7,3.5,-193.2],fov:48},
 {name:'四教背面',key:'teaching4-rear',p:[-123,20,-251],t:[-154.4,10,-204],fov:48},
 {name:'立人生物楼',p:[-12,19,-108],t:[15,8,-159],fov:52,key:'liren'},
 {name:'日晷',key:'sundial',p:[-38.57,2.67,-231.97],t:[-40,1.704,-235.9],fov:49},
 {name:'晷面刻度',key:'sundial-dial',p:[-41.51,3.47,-232.9],t:[-40,2.445,-235.9],fov:26},
 {name:'日晷与双池',key:'sundial-pools',p:[-33.7,9.2,-223.4],t:[-40,1.52,-241.7],fov:48},
 {name:'科学楼',p:[-65,23,-216],t:[-43,10,-266],fov:52,key:'science-hall'},
 {name:'屠海鸣图书馆',p:[445,14,-45],t:[430,6,-80],fov:48,key:'tu-library'},
 {name:'北区食堂',p:[-385,28,-449],t:[-351.2,7,-512.4],fov:47,key:'canteen'},
 {name:'北区食堂入口',p:[-351.2,4.8,-474.6],t:[-351.2,6.67,-493.5],fov:79,key:'canteen-door'},
 {name:'北区体育馆',p:[-392,24,-499],t:[-461,6,-513],fov:45,key:'gym'},
 {name:'仓库',p:[-393.8,19,-236],t:[-364.8,5,-272],fov:40,key:'warehouse'},
 {name:'毛主席像',p:[-35,3,-45],t:[-40,4.1,-66.4],fov:36,key:'statue'},
 {name:'正门郁金香花坛',p:[-39.32,1.57,-56.58],t:[-40,.995,-59.8],fov:32,key:'statue-flowers'},
 {name:'光华楼',key:'guanghua',p:[131.2,12,-129],t:[131.2,46,-224.8],fov:68},
 {name:'光华楼塔顶',key:'guanghua-roof',p:[167.2,99,-156.8],t:[131.2,84,-224.8],fov:35},
 {name:'旦苑餐厅',key:'danyuan',p:[210.8,2.22,-196.4],t:[217.6,6.28,-261],fov:37},
 {name:'光华楼与旦苑',key:'danyuan-area',p:[281,85,-75],t:[178,39,-239],fov:48},
 {name:'旦苑正门',key:'danyuan-door',p:[230.4,2.13,-241.4],t:[230.4,7.4,-266],fov:54},
 {name:'光华楼前草坪',key:'guanghua-lawn',p:[236,115,-47],t:[127,12,-177],fov:50},
 {name:'草坪俯视',key:'lawn-top',p:[126,205,-160],t:[126,0,-160.1],fov:48},
 {name:'理科图书馆',key:'library',p:[-88.5,4.1,-59.5],t:[-88.5,5.25,-89.5],fov:44},
 {name:'理图台阶与坡道',key:'library-entry',p:[-76,5,-63.5],t:[-88.2,3,-85.8],fov:48},
 {name:'恒隆物理楼',key:'physics',p:[-48,7,-173.4],t:[-40,9,-202.4],fov:85},
 {name:'化学楼',key:'chemistry',p:[-46.8,3,-158.8],t:[-64.8,6,-160.8],fov:68},
 {name:'46/51 街区鸟瞰',key:'claimed',p:patchPose([-88,120,150]),t:patchPose([0,0,18]),fov:46},
 {name:'46/51 地图俯视',key:'claimed-top',p:patchPose([10,220,20.01]),t:patchPose([10,0,20]),fov:40},
 {name:'第一教学楼正面',key:'teaching',p:patchPose([-39,16,27]),t:patchPose([0,5,5]),fov:55},
 {name:'第一教学楼后侧',key:'teaching-rear',p:patchPose([38,19,-60]),t:patchPose([0,5,-14]),fov:49},
 {name:'综合楼东侧入口',key:'office',p:patchPose([50,11,77]),t:patchPose([13,6,43]),fov:58},
 {name:'综合楼西侧庭院',key:'office-court',p:patchPose([-9,2.2,46]),t:patchPose([7,3.6,43]),fov:65},
 {name:'复旦正门',key:'gate',p:[-40,2.05,26],t:[-40,4,-6.4],fov:37},
 {name:'校门内景',key:'gate-inside',p:[-40,1.98,-12],t:[-40,4,-66.4],fov:31},
 {name:'校门背面',key:'gate-rear',p:[-38,3,-28.4],t:[-40,4.1,-6.4],fov:55},
 {name:'逸夫楼',key:'yifu',p:[-89,9,-186.2],t:[-120,11,-255.2]},
 {name:'逸夫科技楼',key:'yifu-science',p:[-190,8,-153.4],t:[-208,14,-198.4]},
 {name:'寒冰馆',key:'hanbing',p:[-216.4,26,-128.8],t:[-258.4,5,-176.8]},
 {name:'相辉堂',key:'xianghui',p:[-288,12,-152],t:[-308.8,3.5,-178],fov:48},
 {name:'子彬院',key:'zibin',p:[-255.2,10,-96],t:[-255.2,6,-142],fov:48},
 {name:'主校区',key:'main-campus',p:[-380,500,460],t:[30,0,-160]},
 {name:'地图俯视',key:'map',p:[-32,1640,-57],t:[-32,0,-58]},
 {name:'光华楼与东区',key:'east-campus',p:[580,410,250],t:[190,20,-200]},
 {name:'北区宿舍',key:'dormitories',p:[-505,282,-260],t:[-389,0,-505]},
 {name:'东花园春樱',key:'cherry',p:[161.5,2.6,-137.3],t:[163.13,3.3,-153.8],fov:52},
 {name:'春樱俯视',key:'cherry-top',p:[163.13,20,-153.5],t:[163.13,3.3,-153.8],fov:52},
 {name:'爱心长椅',key:'heart',p:[137.37,1.33,-126.27],t:[137.37,1.03,-129.8],fov:40},
];
export default function CampusScene(){
 const [spinning,setSpinning]=useState(()=>typeof window==='undefined'||!matchMedia('(prefers-reduced-motion: reduce)').matches);
 const spinEnabled=useRef(spinning);
 const [campusMap,showMap]=useState<Location|null>(null);
 const mapOpen=useRef(false);
 const setCampusMap=(location:Location|null)=>{mapOpen.current=!!location;showMap(location);};
 const routeHint=useRef<HTMLOutputElement>(null);
 const [stop,setStop]=useState<Stop|null>(null);
 const [walking,setWalking]=useState(false);const [walkLoading,setWalkLoading]=useState(false);const [walkMessage,setWalkMessage]=useState('');
 const [xrState,setXrState]=useState<XRTelemetry>(INITIAL_XR);
 const [vrAiming,setVrAiming]=useState(false);
 const [showPerf,setShowPerf]=useState(false);
 const [perf,setPerf]=useState<PerfSnapshot>({fps:0,frameMs:0,calls:0,triangles:0,geometries:0,textures:0,lod:{total:0,ready:0,far:0,medium:0,near:0,triangles:0},mode:'desktop',view:'overview'});
 const [quality,setQuality]=useState<'auto'|'battery'|'detail'>('auto');
 const mount=useRef<HTMLDivElement>(null);
 const compass=useRef<SVGSVGElement>(null);
 const api=useRef<{
  map:()=>void;go:(x:number,z:number,id?:string,view?:string)=>void;
  visit:(stop:Stop)=>void;lock:()=>void;walk:(v:boolean)=>void;move:(key:string,down:boolean)=>void;
  view:(n:number)=>void;trees:(v:boolean)=>void;rotate:(v:boolean)=>void;labels:(v:LabelMode)=>void;
  vrEnter:(forceMode?:'stereo'|'mono',landmarkId?:string)=>void;vrExit:()=>void;
  vrDisplay:(next:'stereo'|'mono')=>void;vrTeleportAim:(active:boolean)=>void;vrJump:(landmarkId:string)=>void;
 }|null>(null);
 const [loadProgress,setLoadProgress]=useState<LodProgress|null>(null);
 const [status,setStatus]=useState('正在载入校园…');const [active,setActive]=useState(0);const [trees,setTrees]=useState(true);const [rotate,setRotate]=useState(false);const [reference,setReference]=useState<'map'|'photo'|'yifu'|'science'|'guanghua'|'library'|'gate'|'physics'|'chemistry'|'office'|null>(null);const [labelMode,setLabelMode]=useState<LabelMode>('auto');
 useEffect(()=>{if(!mount.current)return;const el=mount.current;
 let needsRender=true;
 let selected:Building|undefined;
 let activeViewKey='overview',walkViewKey='',lastDetailCheck=-Infinity;
 const mobile=quality==='battery'||(quality==='auto'&&(matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency||8)<=4));
 const scene=new THREE.Scene();const sky=daylightSky();scene.background=sky;scene.fog=new THREE.Fog('#cdd6d6',1800,3400);
 const camera=new THREE.PerspectiveCamera(43,el.clientWidth/el.clientHeight,1,4500);
 const sphereLens=()=>camera.aspect<.8?Math.min(90,THREE.MathUtils.radToDeg(2*Math.atan(.27/camera.aspect))):37;
 // Keep both ramp feet in frame without moving behind the plane trees.
 const libraryLens=()=>{
  const base=views.find(v=>v.key===activeViewKey)?.fov??43;
  return THREE.MathUtils.clamp(THREE.MathUtils.radToDeg(2*Math.atan(.565/camera.aspect)),base,112);
 };
 const overviewTarget=new THREE.Vector3().fromArray(views[0].t);
 camera.position.fromArray(views[0].p);
 if(camera.aspect<.8)camera.position.sub(overviewTarget).multiplyScalar(1.65).add(overviewTarget);
 const renderer=new THREE.WebGLRenderer({antialias:!mobile,powerPreference:mobile?'low-power':'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,mobile?1.5:2));renderer.shadowMap.enabled=!mobile;renderer.shadowMap.type=THREE.PCFShadowMap;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;el.appendChild(renderer.domElement);
 const textureAnisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),mobile?4:16);
 const pmrem=new THREE.PMREMGenerator(renderer),room=new RoomEnvironment();const metalEnvironment=pmrem.fromScene(room,.04);room.dispose();
 // Outdoor sky gradient PMREM IBL for physically grounded glazing and facade reflections.
 const skyScene=new THREE.Scene();skyScene.add(new THREE.Mesh(new THREE.SphereGeometry(20,16,12),new THREE.ShaderMaterial({side:THREE.BackSide,vertexShader:'varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',fragmentShader:'varying vec3 vP;void main(){float h=normalize(vP).y;vec3 sky=mix(vec3(0.76,0.85,0.94),vec3(0.42,0.62,0.88),clamp(h,0.0,1.0));vec3 gnd=vec3(0.32,0.33,0.29);gl_FragColor=vec4(h>=0.0?sky:mix(vec3(0.68,0.72,0.75),gnd,clamp(-h*2.2,0.0,1.0)),1.0);}'})));
 const skyEnvironment=pmrem.fromScene(skyScene,.02);
 skyScene.traverse(o=>{if(o instanceof THREE.Mesh){o.geometry.dispose();(o.material as THREE.Material).dispose();}});
 pmrem.dispose();
 scene.environment=skyEnvironment.texture;scene.environmentIntensity=.55;
 const layer=document.createElement('div');layer.className='building-labels';el.appendChild(layer);
 const controls=new OrbitControls(camera,renderer.domElement);controls.target.copy(overviewTarget);controls.enableDamping=true;controls.dampingFactor=.09;controls.zoomSpeed=.55;controls.rotateSpeed=.65;controls.minDistance=3;controls.maxDistance=3000;controls.maxPolarAngle=Math.PI*.85;controls.autoRotateSpeed=.35;controls.addEventListener('change',()=>{needsRender=true;});
 const ambient=new THREE.HemisphereLight(0xe8f0ff,0x73715b,2.0);scene.add(ambient);const sun=new THREE.DirectionalLight(0xfff1d5,3);sun.position.set(-340,650,320);sun.castShadow=!mobile;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-800,right:800,top:800,bottom:-800,near:1,far:1800});sun.shadow.bias=-.0003;scene.add(sun);sun.target.position.set(0,0,-280);scene.add(sun.target);
 let model:THREE.Group|undefined;let canceled=false;let transition:{p:THREE.Vector3;t:THREE.Vector3}|undefined;let mode:LabelMode=labelMode;let showTrees=trees;controls.autoRotate=rotate;
 const labels:{data:Building;point:THREE.Vector3;button:HTMLButtonElement}[]=[];
 const refreshLabels=()=>{
  layer.setAttribute('aria-label',ui('建筑浮动标签'));
  renderer.domElement.setAttribute('aria-label',ui('校园三维场景，步行或 WebVR 时拖动调整视线'));
  for(const {button,data} of labels){
   const name=ui(data.name),number=mapNumber(data.id);
   button.title=number?number+' · '+name:name;
   button.setAttribute('aria-label',button.title+ui('，点击靠近'));
   button.querySelector('.label-name')!.textContent=name;
  }
  needsRender=true;
 };
 const stopLanguage=onLanguage(refreshLabels);
 const abort=new AbortController();
 let walker:Walker|undefined,walkWorld:WalkWorld|undefined,walkRequested=false,yaw=0,pitch=0,drag:number|undefined;
 const keys=new Set<string>(),previousPosition=camera.position.clone(),previousTarget=controls.target.clone();
 const grove=campusGrove(scene,mobile,()=>{needsRender=true;renderer.shadowMap.needsUpdate=true;});
 const pond=mobile?null:yanReflection(sun,ambient);
 const gate=createGateArms();scene.add(gate.group);
 const sculpture=new TeachingSphere();
 const campusSunOffset=sun.position.clone().sub(sun.target.position),localSunOffset=new THREE.Vector3(-40,100,45),sunOffset=campusSunOffset.clone();
 const shadowArea=(radius:number,x:number,z:number)=>{
   if(mobile)return;
   sun.target.position.set(x,0,z);sun.position.copy(sun.target.position).add(sunOffset);
   Object.assign(sun.shadow.camera,{left:-radius,right:radius,top:radius,bottom:-radius});
   sun.shadow.camera.updateProjectionMatrix();renderer.shadowMap.needsUpdate=true;
 };
 const vrSim=new CampusXRController(scene,camera,renderer,state=>{if(!canceled)setXrState(state);});
 const draggingSphere=bindSphereDrag(renderer.domElement,camera,sculpture,
  ()=>activeViewKey==='teaching3-sphere'&&!walker&&!vrSim.isActive()&&!mapOpen.current,
  ()=>{needsRender=true;},abort.signal);
 const ensureWalkWorld=async()=>{
  if(walkWorld)return walkWorld;
  const [vertices,interiors]=await Promise.all([
   loadVertices('./',abort.signal),
   fetch('/walk-interiors.json',{signal:abort.signal}).then(r=>{
    if(!r.ok)throw Error('碰撞数据加载失败');
    return r.json() as Promise<Interior[]>;
   }),
  ]);
  if(canceled)return undefined;
  walkWorld=new WalkWorld(vertices,interiors);
  vrSim.setWalkWorld(walkWorld);
  return walkWorld;
 };
 // Match the approved 46/51 local presentation while keeping sky IBL campus-wide.
 let localLighting=false;
 const updateAreaLighting=()=>{
  const walkingOrXR=!!walker||renderer.xr.isPresenting||vrSim.isActive();
  const focus=vrSim.isActive()?vrSim.rig.position:walkingOrXR?xr.position():controls.target;
  const local=focus.x>-265&&focus.x<-65&&focus.z>-178&&focus.z<-25&&(walkingOrXR||camera.position.distanceTo(controls.target)<450);
  if(local!==localLighting){localLighting=local;ambient.intensity=local?2.3:2.0;sun.intensity=local?2:3;renderer.toneMappingExposure=local?.95:1.15;scene.environmentIntensity=local?0:.55;sunOffset.copy(local?localSunOffset:campusSunOffset);sun.position.copy(sun.target.position).add(sunOffset);sun.shadow.camera.far=local?350:1800;sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=local?.12:0;needsRender=true;renderer.shadowMap.needsUpdate=true;}
  if(!walkingOrXR&&!mobile){
   const street=(activeViewKey==='riyue'||activeViewKey==='avenue')&&camera.position.y<18;
   const close=/^(gate|statue|statue-flowers|oldgate|library|library-entry|japan|yanyuan(?:-.+)?)$/.test(activeViewKey)
    &&camera.position.distanceTo(controls.target)<65;
   const radius=close?(activeViewKey==='statue-flowers'?10:activeViewKey==='statue'?22:32):street?52:local?110:800;
   sun.shadow.normalBias=close||street?.018:local?.12:0;
   sun.shadow.bias=close||street?(local?-.000025:-.000005):-.0003;
   if(close||street){
    const {x,z}=street?camera.position:controls.target;
    if(sun.shadow.camera.right!==radius||Math.hypot(x-sun.target.position.x,z-sun.target.position.z)>4)
     shadowArea(radius,x,z);
    return;
   }
   if(sun.shadow.camera.right!==radius)shadowArea(radius,local?-167.2:0,local?-101:-280);
  }
 };
 const updateLook=()=>{if(!walker)return;camera.position.copy(walker.eye());if(!mobile&&(sun.shadow.camera.right!==70||Math.hypot(camera.position.x-sun.target.position.x,camera.position.z-sun.target.position.z)>16))shadowArea(70,camera.position.x,camera.position.z);camera.rotation.set(pitch,yaw,0,'YXZ');needsRender=true;};
 const endWalk=()=>{walkViewKey='';shadowArea(800,0,-280);if(document.pointerLockElement===renderer.domElement)document.exitPointerLock();setStop(null);destination=undefined;walkRequested=false;walker=undefined;keys.clear();drag=undefined;setWalking(false);setWalkLoading(false);setWalkMessage('');controls.enabled=true;camera.near=1;camera.fov=activeViewKey.startsWith('library')?libraryLens():43;camera.updateProjectionMatrix();camera.position.copy(previousPosition);controls.target.copy(previousTarget);needsRender=true;};
 // The door, rather than the centre of a footprint or an aerial camera
 // target, defines the direction from each of these sidewalk approaches.
 const faceEntry=(key:string)=>{
  if(key==='yanyuan-gate'){yaw=0;pitch=.03;}
  if(key.startsWith('history')){yaw=Math.PI/2;pitch=.26;}
  if(key.startsWith('danyuan')){yaw=0;pitch=.16;}
 };
 const startWalk=async()=>{if(walkRequested)return;if(vrSim.isActive())await exitVR();walkRequested=true;setWalkLoading(true);setWalkMessage('正在准备室外碰撞，请稍候…');
  try{const world=await ensureWalkWorld();if(!world||!walkRequested||canceled)return;previousPosition.copy(camera.position);previousTarget.copy(controls.target);transition=undefined;
   const start=camera.position.y<7?camera.position.clone():controls.target.clone().add(camera.position.clone().sub(controls.target).setY(0).normalize().multiplyScalar(18));
   const entry=approaches[activeViewKey];
   if(entry)start.set(entry[0],0,entry[1]);
   else if(camera.position.y>100)start.set(-40,0,14);
   walker=new Walker(world,start);yaw=Math.atan2(walker.eye().x-controls.target.x,walker.eye().z-controls.target.z);pitch=activeViewKey==='gym'?.17:0;controls.enabled=false;controls.autoRotate=false;setRotate(false);camera.near=.08;camera.fov=65;camera.updateProjectionMatrix();renderer.domElement.focus();setWalking(true);setWalkMessage('室外自由行走 · 建筑内部不开放');
   faceEntry(activeViewKey);
   if(activeViewKey.startsWith('library')){
    yaw=0;
    setStop('library');
    destination=views.find(item=>item.key==='guanghua');
   }
   updateLook();
  }catch(e){if(!canceled){walkRequested=false;setWalkMessage(e instanceof Error?e.message:'步行模式准备失败');}}finally{if(!canceled)setWalkLoading(false);}
 };
 const enterVR=async(forceMode?:'stereo'|'mono',landmarkId?:string)=>{
  if(walker||walkRequested)endWalk();
  setWalkLoading(true);setWalkMessage('正在初始化 WebVR 碰撞与空间定位…');
  try{
   const world=await ensureWalkWorld();
   if(!world||canceled)return;
   previousPosition.copy(camera.position);previousTarget.copy(controls.target);transition=undefined;
   controls.enabled=false;controls.autoRotate=false;setRotate(false);
   const start=camera.position.y>90?new THREE.Vector3(131.2,0,-138):camera.position.y<7?camera.position.clone():controls.target.clone().add(camera.position.clone().sub(controls.target).setY(0).normalize().multiplyScalar(22));
   const look=camera.position.y>90?new THREE.Vector3(131.2,36,-224.8):controls.target.clone();
   await vrSim.enterVR(start,look,forceMode);
   if(landmarkId)vrSim.jumpToLandmark(landmarkId);
   setWalkMessage('');needsRender=true;
  }catch(e){if(!canceled)setWalkMessage(e instanceof Error?e.message:'WebVR 启动失败');}
  finally{if(!canceled)setWalkLoading(false);}
 };
 const exitVR=async()=>{
  setVrAiming(false);await vrSim.exitVR();keys.clear();drag=undefined;
  controls.enabled=true;camera.position.copy(previousPosition);controls.target.copy(previousTarget);needsRender=true;
 };
 let destination:typeof views[number]|undefined;
 const visit=(key:Stop)=>{
   if(!walker||!walkWorld)return;
   const v=views.find(item=>item.key===key)!;
   try {
     const [x,z]=approaches[key]??[v.p[0],v.p[2]];
     walker=new Walker(walkWorld,new THREE.Vector3(x,0,z));
     yaw=Math.atan2(walker.eye().x-v.t[0],walker.eye().z-v.t[2]);
     pitch=Math.atan2(v.t[1]-walker.eye().y,Math.hypot(walker.eye().x-v.t[0],walker.eye().z-v.t[2]));
     destination=views.find(item=>item.key===stops[(stops.indexOf(key)+1)%stops.length]);
     walkViewKey=key;lastDetailCheck=-Infinity;keys.clear();updateLook();setStop(key);setWalkMessage(v.name);renderer.domElement.focus();
   }catch(e){setWalkMessage(e instanceof Error?e.message:'无法到达该地点');}
 };
 const visited=visitedPlaces();
 const openMap=()=>{
  if(!labels.length||vrSim.isActive()||renderer.xr.isPresenting)return;
  if(document.pointerLockElement===renderer.domElement)document.exitPointerLock();
  keys.clear();drag=undefined;
  const at=walker?.eye()??controls.target;
  const dir=camera.getWorldDirection(new THREE.Vector3());
  lod?.pause();
  setCampusMap({x:at.x,z:at.z,angle:Math.atan2(dir.x,-dir.z)*180/Math.PI,
   places:labels.map(({data,point})=>({id:data.id,name:data.name,x:point.x,z:point.z}))});
 };
 const go=(x:number,z:number,id?:string,view?:string)=>{
  const label=labels.find(l=>l.data.id===id);
  const index=view?views.findIndex(v=>v.key===view):label?views.findIndex(v=>v.key===destinations[label.data.id]||v.name===label.data.name):-1;
  if(walker&&walkWorld){
   try{
    const pose=label&&stops.includes(views[index]?.key as Stop)?views[index].p:undefined;
    const entry=approaches[views[index]?.key??''];
    walker=new Walker(walkWorld,new THREE.Vector3(entry?.[0]??pose?.[0]??x,0,entry?.[1]??pose?.[2]??z));
    if(label)yaw=Math.atan2(walker.eye().x-label.point.x,walker.eye().z-label.point.z);
    walkViewKey=views[index]?.key??'map-point';lastDetailCheck=-Infinity;
    pitch=views[index]?.key==='gym'?.17:0;faceEntry(walkViewKey);keys.clear();
    destination=label?.data.id==='56'?views.find(item=>item.key==='guanghua'):undefined;
    setStop(label?.data.id==='56'?'library':null);updateLook();
    setWalkMessage(label?.data.name??'已到达地图所选位置');
   }catch{setWalkMessage('附近没有可通行的落脚点，请在地图上重新选择。');setCampusMap(null);return;}
  }else{
   const url=new URL(location.href);
   if(index>=0){
    setActive(index);api.current?.view(index);url.searchParams.set('view',views[index].key!);
   }else{
    selected=label?.data;activeViewKey='map-point';lastDetailCheck=-Infinity;setActive(-1);url.searchParams.delete('view');
    camera.fov=47;camera.updateProjectionMatrix();needsRender=true;
    transition={p:new THREE.Vector3(x-32,46,z+54),t:new THREE.Vector3(x,label?label.point.y*.4:0,z)};
   }
   history.replaceState(null,'',url);
  }
  if(id)markVisit(visited,id);
  needsRender=true;
  setCampusMap(null);
 };
 function forView(key:string){
  const view=views.find(v=>v.key===key);
  const direct=labels.find(({data})=>destinations[data.id]===key||data.name===view?.name);
  if(key==='teaching5-stairs'||key==='teaching6-north')return forView(key.split('-')[0]);
  if(key==='yeyaozhen-rear')return forView('yeyaozhen');
  if(key.startsWith('sundial-'))return forView('sundial');
  if(key==='danyuan-area')return forView('danyuan');
  if(key.startsWith('oldgate-'))return forView('oldgate');
  if(key.endsWith('-door'))return forView(key.slice(0,-5));
  if(['overview','map','claimed','claimed-top'].includes(key))return undefined;
  const building=viewAssets(key)[0]?.match(/^buildings-(.+)$/)?.[1];
  return direct?.data??labels.find(({data})=>data.id===building)?.data;
 }
 const keyDown=(e:KeyboardEvent)=>{
  if(document.querySelector('dialog.campus-map[open]')){
   if(e.code==='KeyM'&&!e.repeat)setCampusMap(null);
   return;
  }
  if(e.code==='KeyM'&&!e.repeat&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!(e.target as HTMLElement)?.closest('input,select,textarea')){
   e.preventDefault();openMap();return;
  }
  if(e.code==='Escape'){if(vrSim.isActive()){void exitVR();return;}if(walker){endWalk();return;}}
  if(!walker&&!vrSim.isActive())return;
  if((e.target as HTMLElement)?.closest('input,select,textarea,button'))return;
  if(vrSim.isActive()&&e.code==='KeyT'){e.preventDefault();vrSim.setSimTeleportAim(true);setVrAiming(true);return;}
  if(walker&&e.code==='Space'){e.preventDefault();if(!e.repeat)walker.jump();return;}
  if(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','ShiftLeft','ShiftRight'].includes(e.code)){e.preventDefault();keys.add(e.code);}
 };
 const keyUp=(e:KeyboardEvent)=>{keys.delete(e.code);if(vrSim.isActive()&&e.code==='KeyT'){vrSim.setSimTeleportAim(false);setVrAiming(false);}};
 const clearKeys=()=>{keys.clear();drag=undefined;};
 const lookDown=(e:PointerEvent)=>{
  if(!walker&&!vrSim.isActive())return;
  if(vrSim.isActive()&&e.button===2){e.preventDefault();vrSim.setSimTeleportAim(true);setVrAiming(true);return;}
  drag=e.pointerId;renderer.domElement.setPointerCapture(e.pointerId);renderer.domElement.focus();
 };
 const lookMove=(e:PointerEvent)=>{
  if(walker&&(document.pointerLockElement===renderer.domElement||drag===e.pointerId)){yaw-=e.movementX*.004;pitch=THREE.MathUtils.clamp(pitch-e.movementY*.004,-1.2,1.2);updateLook();}
  else if(vrSim.isActive()&&!vrSim.isNativePresenting()&&drag===e.pointerId){vrSim.adjustSimLook(e.movementX*.004,e.movementY*.004);needsRender=true;}
 };
 const lookUp=(e:PointerEvent)=>{if(vrSim.isActive()&&e.button===2){vrSim.setSimTeleportAim(false);setVrAiming(false);}drag=undefined;};
 const preventContext=(e:MouseEvent)=>{if(vrSim.isActive())e.preventDefault();};
 renderer.domElement.tabIndex=0;refreshLabels();renderer.domElement.style.touchAction='none';
 window.addEventListener('keydown',keyDown);window.addEventListener('keyup',keyUp);window.addEventListener('blur',clearKeys);window.addEventListener('pointerup',clearKeys);document.addEventListener('visibilitychange',clearKeys);renderer.domElement.addEventListener('pointerdown',lookDown);renderer.domElement.addEventListener('pointermove',lookMove);renderer.domElement.addEventListener('pointerup',lookUp);renderer.domElement.addEventListener('contextmenu',preventContext);

 const manifestUrl='/campus-lod.json?v=tulip-bed';
 const prepare=(group:THREE.Group)=>{
  const assetId=String(group.userData.lodAssetId??'');
  const claimed=['buildings-46','buildings-51','shared-claimed-46-51-landscape'].includes(assetId);
  const refined=['buildings-27','buildings-29','buildings-43','shared-surroundings-guanghua-wne','shared-surroundings-xianghui-zibin'].includes(assetId);
  if(!claimed)pruneLegacyPatch(group,assetId);
  if(assetId==='buildings-65')removeBakedArms(group);
  prepareLandmarkGeometry(group,assetId);
  const detail=patchIds.has(assetId.replace('buildings-',''))?undefined:buildingDetails(assetId);
  if(detail)group.add(detail);
  group.traverse(o=>{
   if(o instanceof THREE.Mesh){
    const materials=Array.isArray(o.material)?o.material:[o.material];
    for(const material of materials){
     if(material instanceof THREE.MeshStandardMaterial)preparePackedMaterial(material);
     for(const value of Object.values(material)){
      if(value instanceof THREE.Texture){
       value.anisotropy=textureAnisotropy;value.minFilter=THREE.LinearMipmapLinearFilter;value.magFilter=THREE.LinearFilter;value.needsUpdate=true;
      }
     }
     if(material instanceof THREE.MeshStandardMaterial){
      // Retain high-res baked normal maps on refined 27/29/43 landmarks; apply micro-detail bump to legacy shells.
      if(!claimed&&!refined&&!finishSurface(material,assetId))detailSurface(material);
      if(['Library gold signage','Gate brass plaques','yan_brass','yan_inscription'].includes(material.name))
       material.envMap=skyEnvironment.texture;
      material.envMapIntensity=(material.metalness>.35||material.roughness<.35)?1.25:material.roughness>=.7?.35:.65;
     }
    }
    if(assetId==='shared-01')pond?.attach(o);
    if(['shared-02','shared-03'].includes(assetId)&&['3','5','7'].includes(String(o.userData.building_id??'')))o.visible=false;
    const road=assetId==='shared-00'&&/road|path/i.test(o.name);
    const terrain=assetId==='shared-guanghua-landscape'&&o.userData.feature_id==='GROUND';
    if(road||terrain){const adjust=(m:THREE.Material)=>{const c=m.clone();c.polygonOffset=true;c.polygonOffsetFactor=road?0:2;c.polygonOffsetUnits=road?-1:4;return c;};o.material=Array.isArray(o.material)?o.material.map(adjust):adjust(o.material);}
    if(o.name.replaceAll('_',' ')==='metal sphere sculpture'){const material=(o.material as THREE.MeshStandardMaterial).clone();material.envMap=metalEnvironment.texture.clone();material.envMapIntensity=1.1;o.material=material;}
    const flatClaimed=claimed&&/道路|绿地|草坪|石板路/.test(o.name);
    o.castShadow=!mobile&&!flatClaimed&&!o.name.includes('Continuous')&&!o.name.endsWith('inscriptions');o.receiveShadow=!mobile;
    if(o.userData.photoStudy&&/^(ground|pond[ _]water|planted[ _]island[ _]lawn)$/.test(o.name)){o.castShadow=false;o.receiveShadow=false;}
   }
   if(/Canop|Trunk|Tree bark/i.test(o.name)||o.userData.campusVegetation===true)o.visible=showTrees;
  });
 };
 let lod:CampusLod|undefined;let lodReady=false;
 Promise.all([fetch(manifestUrl,{signal:abort.signal}).then(r=>{if(!r.ok)throw Error('模型清单不可用');return r.json() as Promise<LodManifest>;}),fetch('/buildings.json',{signal:abort.signal}).then(r=>{if(!r.ok)throw Error('标签文件不可用');return r.json() as Promise<{buildings:Building[]}>;})]).then(async([manifest,data])=>{
  if(canceled)return;model=new THREE.Group();scene.add(model);
  setLoadProgress(null);
  lod=new CampusLod(model,new URL(manifestUrl,location.href).href,mobile,prepare,()=>{grove.invalidate();sculpture.sync(model!);renderer.shadowMap.needsUpdate=true;needsRender=true;},p=>{if(!canceled)setLoadProgress(p);});
  lod.initialize(manifest);
  if(canceled)return;lodReady=true;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true;
  const params=new URLSearchParams(location.search);
  const vrParam=params.get('vr');
  if(vrParam==='stereo'||vrParam==='mono'||vrParam==='sim'){
   await enterVR(vrParam==='mono'?'mono':'stereo',params.get('landmark')??undefined);
  }else if(params.has('walk')){
   walkViewKey=stops[0];
   const entry=views.find(v=>v.key===stops[0])!;
   camera.position.fromArray(entry.p);controls.target.fromArray(entry.t);controls.update();
   await startWalk();if(canceled)return;visit(stops[0]);
  }
  for(const item of data.buildings){
   const button=document.createElement('button');
   const number=mapNumber(item.id);
   button.className='building-label';button.hidden=true;button.dataset.buildingId=item.id;button.dataset.category=item.category;
   if(number){
    const badge=document.createElement('span');badge.className='label-id';badge.textContent=number;
    button.appendChild(badge);
   }
   const name=document.createElement('span');name.className='label-name';
   button.appendChild(name);layer.appendChild(button);
   const point=new THREE.Vector3(...item.position);
   button.onclick=()=>go(point.x,point.z,item.id);
   labels.push({data:item,point,button});
  }
  selected=forView(activeViewKey);
  refreshLabels();
  if(params.has('map')){
   openMap();
   const url=new URL(location.href);url.searchParams.delete('map');url.searchParams.set('view','overview');history.replaceState(null,'',url);
  }
  setStatus(`已载入 ${data.buildings.filter(b=>b.category==='building').length} 栋建筑 · 光华楼 v9 · 相辉堂 v31 · 子彬院 v17 · WebVR 就绪`);
 }).catch(e=>{if(!canceled){console.error(e);setStatus('校园或标签载入失败，请刷新页面重试');}});
 api.current={
  visit,map:openMap,go,
  lock(){renderer.domElement.focus();renderer.domElement.requestPointerLock?.()?.catch(()=>setWalkMessage('可拖动画面调整视线'));},
  walk(v){if(v)void startWalk();else endWalk();},
  move(key,down){if(key==='Space'){if(down)walker?.jump();return;}if(down)keys.add(key);else keys.delete(key);},
  view(n){if(walker||walkRequested)endWalk();if(vrSim.isActive())void exitVR();activeViewKey=views[n].key??views[n].name;selected=forView(activeViewKey);lastDetailCheck=-Infinity;needsRender=true;camera.fov=activeViewKey.startsWith('library')?libraryLens():views[n].fov??43;camera.updateProjectionMatrix();transition={p:new THREE.Vector3(...views[n].p as [number,number,number]),t:new THREE.Vector3(...views[n].t as [number,number,number])};if(camera.aspect<.8&&!activeViewKey.startsWith('library')){
   if(n===0||['south','south-campus','dormitories','map'].includes(activeViewKey))transition.p.sub(transition.t).multiplyScalar(1.65).add(transition.t);
   else if(['gate','oldgate','guanghua-roof'].includes(activeViewKey)){
    const framing:Record<string,number>={gate:44,oldgate:28,'guanghua-roof':126};
    const delta=transition.p.clone().sub(transition.t);
    delta.y=0;
    transition.p.addScaledVector(delta.normalize(),Math.max(0,framing[activeViewKey]-transition.p.distanceTo(transition.t)));
    camera.fov=activeViewKey==='guanghua-roof'?60:83;camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='teaching3-sphere'){
    camera.fov=sphereLens();camera.updateProjectionMatrix();
   }
   else if(/^teaching[56]/.test(activeViewKey)){
    camera.fov=activeViewKey.endsWith('-stairs')?99:106;camera.updateProjectionMatrix();
   }
   else if(['yeyaozhen','yeyaozhen-south','yeyaozhen-rear','canteen','canteen-door','warehouse'].includes(activeViewKey)){
    const framing:Record<string,number>={yeyaozhen:110,'yeyaozhen-south':106,'yeyaozhen-rear':110,canteen:105,'canteen-door':112,warehouse:100};
    camera.fov=framing[activeViewKey];camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='danyuan-area'){
    transition.p.set(349,139,-107);transition.t.set(191,28,-241);
    camera.fov=74;camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='danyuan'||activeViewKey==='danyuan-door'){
    transition.p.set(226,2.1,activeViewKey==='danyuan'?-207:-226);
    transition.t.set(230.4,7.6,-267);
    camera.fov=90;camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='statue-flowers'){
    camera.fov=44;camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='sundial-dial'){
    camera.fov=44;camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='sundial'){
    camera.fov=66;camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='oldgate-tablet'){
    camera.fov=93;camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='history'||activeViewKey==='history-door'){
    if(activeViewKey==='history'){
     transition.p.set(-336.25,2.03,-99);
     transition.t.set(-343.25,5.6,-109.8);
    }
    camera.fov=95;camera.updateProjectionMatrix();
   }
   else if(activeViewKey==='japan'||activeViewKey==='yizhu'){
    if(activeViewKey==='japan')transition.p.set(-234,5.8,-20.3);
    else transition.p.set(-289.6,2.65,-93.5);
    camera.fov=89;camera.updateProjectionMatrix();
   }
   else{camera.fov=Math.min(88,camera.fov*1.65);camera.updateProjectionMatrix();}
  }},
  trees(v){grove.invalidate();needsRender=true;showTrees=v;model?.traverse(o=>{if(/Canop|Trunk|Tree bark/i.test(o.name)||o.userData.campusVegetation===true)o.visible=v;});renderer.shadowMap.needsUpdate=true;},
  rotate(v){needsRender=true;controls.autoRotate=v;},
  labels(v){mode=v;needsRender=true;},
  vrEnter(forceMode,landmarkId){void enterVR(forceMode,landmarkId);},
  vrExit(){void exitVR();},
  vrDisplay(next){vrSim.setSimDisplayMode(next);needsRender=true;},
  vrTeleportAim(active){vrSim.setSimTeleportAim(active);setVrAiming(active);needsRender=true;},
  vrJump(landmarkId){vrSim.jumpToLandmark(landmarkId);needsRender=true;},
 };
 const xr=createCampusXR({ui,onLanguage,scene,camera,renderer,host:el,ready:()=>lodReady,obstacles:()=>{const meshes:THREE.Mesh[]=[];model?.traverseVisible(o=>{if(o instanceof THREE.Mesh&&['46','51'].includes(String(o.userData.building_id??'')))meshes.push(o);});return meshes;},onEnter:()=>{if(vrSim.isActive())void exitVR();transition=undefined;walkRequested=false;walker=undefined;keys.clear();setWalking(false);setWalkLoading(false);controls.enabled=false;controls.autoRotate=false;layer.hidden=true;if(document.pointerLockElement===renderer.domElement)document.exitPointerLock();needsRender=true;},onExit:()=>{controls.enabled=true;layer.hidden=false;controls.target.copy(camera.position).add(new THREE.Vector3(0,0,-10).applyQuaternion(camera.quaternion));controls.update();needsRender=true;},status:setStatus});
 const xrLodCamera=new THREE.PerspectiveCamera();
 const qa=window as unknown as {__claimedReview?:{ready:()=>boolean;view:(key:string)=>void;stats:()=>unknown};__campusMetrics?:PerfSnapshot};
 if(new URLSearchParams(location.search).has('claimedReview'))qa.__claimedReview={ready:()=>lodReady,view:key=>api.current?.view(views.findIndex(v=>v.key===key)),stats:()=>{const ids=new Set<string>();model?.traverseVisible(o=>{if(o.userData.building_id)ids.add(String(o.userData.building_id));});return {ids:[...ids],calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,camera:camera.position.toArray(),target:controls.target.toArray()};}};
 const urlParams=new URLSearchParams(location.search);
 if(urlParams.get('perf')==='1')setShowPerf(true);
 const requestedView=urlParams.get('view');const initialView=views.findIndex(v=>v.key===requestedView);if(initialView>=0){setActive(initialView);api.current?.view(initialView);}
 const stopTransition=()=>{transition=undefined;};controls.addEventListener('start',stopTransition);
 const resize=()=>{
  needsRender=true;camera.aspect=el.clientWidth/el.clientHeight;
  if(!walker&&!vrSim.isActive()&&activeViewKey.startsWith('library'))camera.fov=libraryLens();
  if(!walker&&!vrSim.isActive()&&activeViewKey==='teaching3-sphere')camera.fov=sphereLens();
  camera.updateProjectionMatrix();renderer.setSize(el.clientWidth,el.clientHeight);
 };const observer=new ResizeObserver(resize);observer.observe(el);resize();
 const projected=new THREE.Vector3(),worldCamPos=new THREE.Vector3(),worldCamQuat=new THREE.Quaternion();let lastFrame=performance.now();
 const compassAxes=[new THREE.Vector3(0,0,-1),new THREE.Vector3(1,0,0),new THREE.Vector3(0,0,1),new THREE.Vector3(-1,0,0)];
 const compassRotation=new THREE.Quaternion();const compassVector=new THREE.Vector3();
 const compassMarks=Array.from(compass.current?.querySelectorAll('g[data-direction]')??[]);
 let lastCheckIn=0;
 let perfFrames=0,perfWindowStart=performance.now(),perfRenderSum=0,lastDrawCalls=0,lastTriangles=0;
 renderer.setAnimationLoop(()=>{
  const now=performance.now();
  const vrMode=vrSim.getMode();
  const simActive=vrMode!=='off';
  const nativePresenting=renderer.xr.isPresenting;
  if(!nativePresenting&&!simActive&&(document.hidden||now-lastFrame<1000/(mobile?30:60)))return;
  const dt=Math.min((now-lastFrame)/1000,.05);lastFrame=now;
  if(simActive){vrSim.update(dt,keys);needsRender=true;}
  else if(nativePresenting){xr.update(dt);needsRender=true;}
  else if(walker){const forward=Number(keys.has('KeyW')||keys.has('ArrowUp'))-Number(keys.has('KeyS')||keys.has('ArrowDown')),side=Number(keys.has('KeyD')||keys.has('ArrowRight'))-Number(keys.has('KeyA')||keys.has('ArrowLeft'));const direction=new THREE.Vector3(side,0,-forward).normalize().applyAxisAngle(new THREE.Vector3(0,1,0),yaw);walker.move(direction,dt,keys.has('ShiftLeft')||keys.has('ShiftRight')?4.5:2.5);updateLook();}
  else if(transition){needsRender=true;const alpha=1-Math.exp(-8*dt);camera.position.lerp(transition.p,alpha);controls.target.lerp(transition.t,alpha);camera.lookAt(controls.target);if(camera.position.distanceTo(transition.p)<.03&&controls.target.distanceTo(transition.t)<.03){camera.position.copy(transition.p);controls.target.copy(transition.t);transition=undefined;}}
  else controls.update(dt);
  updateAreaLighting();
  if(gate.update(walker?camera.position:null,dt)){needsRender=true;renderer.shadowMap.needsUpdate=true;}
  if(lodReady&&now-lastDetailCheck>200){
   lastDetailCheck=now;
   if(!mapOpen.current){
    if(simActive)lod?.update(camera);
    else{
     xrLodCamera.position.copy(transition?.p??xr.position());
     const focus=viewAssets(walkViewKey||activeViewKey);
     if(!walker&&selected?.asset&&!focus.includes(selected.asset))focus.unshift(selected.asset);
     lod?.update(xrLodCamera,focus,walkRequested&&!walker);
    }
   }
  }
  if(walker&&destination&&routeHint.current){
    const [x,z]=approaches[destination.key??'']??[destination.p[0],destination.p[2]];
    const dx=x-camera.position.x,dz=z-camera.position.z;
    const angle=Math.atan2(dx,-dz)+yaw;
    const arrow=['↑','↗','→','↘','↓','↙','←','↖'][(Math.round(angle/(Math.PI/4))%8+8)%8];
    const distance=Math.round(Math.hypot(dx,dz));
    const hint=distance<5?say(`已到达 · ${destination.name}`,`Arrived · ${ui(destination.name)}`):say(`${arrow} 前往${destination.name} · 直线 ${distance} 米`,`${arrow} ${ui(destination.name)} · ${distance} m direct`);
    if(routeHint.current.textContent!==hint)routeHint.current.textContent=hint;
  }
  if(walker&&now-lastCheckIn>750){
   const pos=walker.eye();
   for(const {data,point} of labels)if(Math.hypot(point.x-pos.x,point.z-pos.z)<15)markVisit(visited,data.id);
   lastCheckIn=now;
  }
  if(sculpture.update(camera,now,spinEnabled.current&&!draggingSphere()&&!mapOpen.current))needsRender=true;
  if(!needsRender&&!simActive)return;needsRender=false;
  if(model&&grove.update(model,camera,showTrees&&!simActive&&!nativePresenting))renderer.shadowMap.needsUpdate=true;
  const tRender0=performance.now();
  if(vrMode==='stereo'){
   const st=vrSim.renderStereo(el.clientWidth,el.clientHeight);lastDrawCalls=st.calls;lastTriangles=st.triangles;
  }else{
   renderer.render(scene,camera);lastDrawCalls=renderer.info.render.calls;lastTriangles=renderer.info.render.triangles;
  }
  perfRenderSum+=performance.now()-tRender0;perfFrames++;
  if(now-perfWindowStart>=500){
   const elapsedSec=(now-perfWindowStart)/1000;
   const snapshot:PerfSnapshot={
    fps:Math.round(perfFrames/Math.max(elapsedSec,.001)),
    frameMs:Number((perfRenderSum/Math.max(perfFrames,1)).toFixed(2)),
    calls:lastDrawCalls,triangles:lastTriangles,
    geometries:renderer.info.memory.geometries,textures:renderer.info.memory.textures,
    lod:lod?.stats()??{total:0,ready:0,far:0,medium:0,near:0,triangles:0},
    mode:simActive?`vr-${vrMode}`:nativePresenting?'webxr':walker?'walk':'desktop',view:activeViewKey,
   };
   qa.__campusMetrics=snapshot;
   if(!canceled)setPerf(snapshot);
   perfFrames=0;perfRenderSum=0;perfWindowStart=now;
  }
  camera.getWorldQuaternion(worldCamQuat);compassRotation.copy(worldCamQuat).invert();
  compassMarks.forEach((mark,i)=>{
   compassVector.copy(compassAxes[i]).applyQuaternion(compassRotation);
   const px=64+compassVector.x*43,py=64-compassVector.y*43;
   const line=mark.querySelector('line')!,label=mark.querySelector('text')!;
   line.setAttribute('x2',String(px));line.setAttribute('y2',String(py));
   label.setAttribute('x',String(px));label.setAttribute('y',String(py));
   mark.setAttribute('opacity',compassVector.z<0?'.55':'1');
  });
  camera.getWorldPosition(worldCamPos);
  const focusDistance=camera.position.distanceTo(controls.target);
  const width=el.clientWidth,height=el.clientHeight;
  const occupied:{x:number;y:number;half:number}[]=[];
  // Reserve space for the chosen destination before projecting nearby labels.
  const focus=walker?undefined:selected;
  const candidates=[];
  for(const item of labels){
   const {data,point,button}=item;
   const chosen=data===focus;
   if(activeViewKey==='danyuan-area'&&!walker&&mode==='auto'&&!['27','5E'].includes(data.id)){
    button.hidden=true;continue;
   }
   const important=['27','27G','65','57','3','58','29','55','56','95','S07','S02','S15','5E','SD'].includes(data.id);
   const distance=worldCamPos.distanceTo(point);
   const range=walker?45:focusDistance<155?Math.min(96,focusDistance*1.35+6):Infinity;
   const updated=data.source==='south-map'||data.source==='north-map';
   const autoRange=data.name.startsWith('南侧未命名')?0:updated?(/号楼$/.test(data.name)?64:mobile?82:135):mobile?200:350;
   projected.copy(point).project(camera);
   if(simActive||mode==='off'||projected.z<=-1||projected.z>=1||
      (walker&&distance>=65)||Math.abs(projected.x)>1||projected.y< -1||
      (!chosen&&(projected.y>1||mode==='auto'&&(distance>=range||!important&&distance>=autoRange)))){
    button.hidden=true;continue;
   }
   const x=(projected.x*.5+.5)*width,y=(-projected.y*.5+.5)*height;
   if(!chosen&&mode==='auto'&&(y<(width<=700?180:108)||y>height-(width<=1050?123:100)||width>700&&x<285)){
    button.hidden=true;continue;
   }
   if(walker&&walkWorld&&mode==='auto'&&labelBehindFacade(worldCamPos,point,walkWorld.interiors)){
    button.hidden=true;continue;
   }
   const expanded=mode==='full'||chosen||important||distance<310||!mapNumber(data.id);
   const half=expanded?Math.min(140,23+ui(data.name).length*(language()==="en"?3.8:6.2)):14;
   candidates.push({button,x,y,half,expanded,chosen,priority:chosen?-2:important?-1:distance});
  }
  candidates.sort((a,b)=>a.priority-b.priority);
  for(const {button,x,y,half,expanded,chosen} of candidates){
   const px=Math.max(half+3,Math.min(width-half-3,x));
   const py=chosen?Math.max(width<=700?(height<=450?147:181):116,Math.min(height-(width<=1050?123:98),y)):y;
   if(!chosen&&mode==='auto'&&occupied.some(b=>Math.abs(b.x-px)<b.half+half&&Math.abs(b.y-py)<28)){
    button.hidden=true;continue;
   }
   occupied.push({x:px,y:py,half});
   button.hidden=false;
   button.style.transform=`translate3d(${px}px,${py}px,0) translate(-50%,-100%)`;
   button.classList.toggle('expanded',expanded);
   button.classList.toggle('focused',chosen);
   button.style.zIndex=String(3000-occupied.length);
  }
 });
 return()=>{stopLanguage();canceled=true;window.removeEventListener('keydown',keyDown);window.removeEventListener('keyup',keyUp);window.removeEventListener('blur',clearKeys);window.removeEventListener('pointerup',clearKeys);document.removeEventListener('visibilitychange',clearKeys);renderer.domElement.removeEventListener('pointerdown',lookDown);renderer.domElement.removeEventListener('pointermove',lookMove);renderer.domElement.removeEventListener('pointerup',lookUp);renderer.domElement.removeEventListener('contextmenu',preventContext);abort.abort();api.current=null;observer.disconnect();renderer.setAnimationLoop(null);vrSim.dispose();controls.dispose();xr.dispose();delete qa.__claimedReview;delete qa.__campusMetrics;lod?.dispose();scene.traverse(o=>{if(o instanceof THREE.Mesh){o.geometry.dispose();for(const m of Array.isArray(o.material)?o.material:[o.material])m.dispose();}});sky.dispose();grove.dispose();pond?.dispose();metalEnvironment.dispose();skyEnvironment.dispose();renderer.dispose();el.removeChild(renderer.domElement);el.removeChild(layer);};
 },[quality]);
 const vrActive=xrState.mode!=='off';
 useEffect(()=>{
  const picker=mount.current?.parentElement?.querySelector('nav.viewpoints');
  picker?.querySelector('[aria-current]')?.scrollIntoView({block:'nearest',inline:'nearest'});
 },[active]);
 const photoView=['teaching','teaching-rear','office','office-court','claimed','claimed-top'].includes(views[active]?.key??'');
 const sourceKey=views[active]?.key?.split('-')[0]??'';
 const sources:Record<string,string>={teaching5:ui('五教楼梯资料'),teaching6:ui('六教俯拍资料'),yeyaozhen:ui('叶耀珍楼资料'),canteen:ui('北区食堂资料'),warehouse:ui('仓库建模说明'),danyuan:ui('旦苑实景资料'),sundial:ui('日晷与双池资料'),history:ui('新馆实景资料'),yizhu:ui('老馆实景资料'),oldgate:ui('老校门资料')};
 const vrStereo=xrState.mode==='stereo';
 return <main className={vrActive?'vr-active':walking?'walking':''}><div className="viewport" ref={mount}/>
 {vrActive&&<div className={`vr-overlay ${vrStereo?'stereo':'mono'}`} aria-hidden="true">{vrStereo?<><div className="vr-eye left"><span className="vr-eye-tag">L · 64mm IPD</span><div className="vr-reticle" style={{'--dwell':`${Math.round(xrState.gazeProgress*360)}deg`} as React.CSSProperties}/></div><div className="vr-eye right"><span className="vr-eye-tag">R · 64mm IPD</span><div className="vr-reticle" style={{'--dwell':`${Math.round(xrState.gazeProgress*360)}deg`} as React.CSSProperties}/></div></>:<div className="vr-eye mono-eye"><div className="vr-reticle" style={{'--dwell':`${Math.round(xrState.gazeProgress*360)}deg`} as React.CSSProperties}/></div>}</div>}
 <header><a className="mark" href={link("./")} aria-label={say("首页","Home")}>复</a><div><h1><a href={link("./")} style={{color:'inherit',textDecoration:'none'}}>{ui('复旦 · 校园空间')}</a></h1><p>{ui('邯郸校区 · 鸟瞰探索 / 室外步行 / WebVR')}</p></div><button className="map-open" disabled={!loadProgress} onClick={()=>api.current?.map()} title={ui('校园地图 (M)')}>{ui('地图 M')}</button><LanguageSwitch/></header>
 {campusMap&&<CampusMap location={campusMap} close={()=>setCampusMap(null)} go={(x,z,id,view)=>api.current?.go(x,z,id,view)}/>}
 <nav className="viewpoints" aria-label={ui('视角')}>{views.map((v,i)=><button key={v.name} className={active===i?'active':''} aria-current={active===i?'location':undefined} onClick={()=>{setActive(i);api.current?.view(i);const url=new URL(location.href);url.searchParams.set('view',v.key!);history.replaceState(null,'',url);}}>{ui(v.name)}</button>)}</nav>
 <aside><button disabled={walkLoading} className={walking?'selected':''} onClick={()=>api.current?.walk(!walking)}>{walkLoading?ui('准备步行…'):walking?ui('退出步行'):ui('步行漫游')}</button><button disabled={walkLoading} className={vrActive?'selected':''} onClick={()=>vrActive?api.current?.vrExit():api.current?.vrEnter()}>{vrActive?ui('退出 WebVR'):ui('WebVR 体验')}</button><button className={showPerf?'selected':''} onClick={()=>setShowPerf(!showPerf)}>{ui('性能')}</button><label className="label-control">{ui('画质')}<select aria-label={ui('画质')} value={quality} onChange={e=>{setWalking(false);setWalkLoading(false);setWalkMessage('');setQuality(e.target.value as typeof quality);setActive(0);setLoadProgress(null);setStatus('正在载入校园…');}}><option value="auto">{ui('自动适配')}</option><option value="battery">{ui('省电')}</option><option value="detail">{ui('高画质')}</option></select></label><label className="label-control">{ui('建筑标签')}<select aria-label={ui('建筑标签显示')} value={labelMode} onChange={e=>{const v=e.target.value as LabelMode;setLabelMode(v);api.current?.labels(v);}}><option value="auto">{ui('自动详略')}</option><option value="full">{ui('全部名称')}</option><option value="off">{ui('关闭')}</option></select></label><button className={trees?'selected':''} onClick={()=>{setTrees(!trees);api.current?.trees(!trees);}}>{ui('树木')} {trees?ui('开'):ui('关')}</button><button disabled={walking||vrActive} className={rotate?'selected':''} onClick={()=>{setRotate(!rotate);api.current?.rotate(!rotate);}}>{ui('环绕')} {rotate?ui('开'):ui('关')}</button><button className={reference?'selected':''} onClick={()=>setReference(reference?null:'map')}>{ui('地图对照')}</button></aside>
 {showPerf&&<section className="perf-hud" aria-label={ui('实时渲染性能监控')}><div className="perf-row"><strong>{ui('WebGL / WebVR 遥测')}</strong><span>{perf.mode.toUpperCase()}</span></div><div className="perf-grid"><div><em>FPS</em><b>{perf.fps}</b></div><div><em>{ui('帧耗')}</em><b>{perf.frameMs} ms</b></div><div><em>Draw Calls</em><b>{perf.calls}</b></div><div><em>{ui('渲染面数')}</em><b>{perf.triangles.toLocaleString()}</b></div><div><em>{ui('LOD 分布')}</em><b>N{perf.lod.near} · M{perf.lod.medium} · F{perf.lod.far}</b></div><div><em>{ui('显存对象')}</em><b>{perf.geometries} G / {perf.textures} T</b></div></div></section>}
 {vrActive&&<section className="vr-panel" aria-label={ui('WebVR 交互控制面板')}><div className="vr-panel-head"><LanguageSwitch/><strong>{xrState.mode==='native'?ui('WebXR 原生头显会话'):vrStereo?ui('WebVR 双目立体模拟（IPD 64 mm · 眼高 1.68 m）'):ui('WebVR 单目沉浸模拟（眼高 1.68 m）')}</strong>{xrState.mode!=='native'&&<button onClick={()=>api.current?.vrDisplay(vrStereo?'mono':'stereo')}>{ui('切换')}{vrStereo?ui('单目'):ui('双目立体')}</button>}<button className={vrAiming?'selected':''} onClick={()=>api.current?.vrTeleportAim(!vrAiming)}>{vrAiming?ui('确认瞬移 (T)'):ui('抛物线瞬移 (T)')}</button><button className={showPerf?'selected':''} onClick={()=>setShowPerf(!showPerf)}>{ui('性能')}</button><button onClick={()=>api.current?.vrExit()}>{ui('退出 VR')}</button></div><div className="vr-landmarks">{VR_LANDMARKS.map(lm=><button key={lm.id} className={xrState.activeLandmark?.id===lm.id?'active':''} onClick={()=>api.current?.vrJump(lm.id)}>{lm.id} {ui(lm.name)}</button>)}</div><p className="vr-status">{xrState.gazeTargetLabel?`${ui(xrState.gazeTargetLabel)} (${Math.round(xrState.gazeProgress*100)}%)`:vrAiming?xrState.teleportValid?`${say("瞬移目标可达 · 距离 ","Reachable · ")}${xrState.teleportDistance?.toFixed(1)} m${say("（松开 T 键 / 右键瞬移）"," · Release T or right-click to teleport")}`:ui('目标位于建筑封闭区或超距，请调整仰角'):xrState.activeLandmark?`${say("当前地标：","Landmark ")}${xrState.activeLandmark.id} ${ui(xrState.activeLandmark.name)} — ${ui(xrState.activeLandmark.summary)}`:ui('拖动调整视角 · WASD 移动 · 按住 T / 右键抛物线瞬移 · 俯视地面或凝视地标信标自动触发')}</p></section>}
 {!vrActive&&(walking||walkLoading||walkMessage)&&<section className="walk-panel" aria-label={ui('步行控制')}><p role="status">{ui(walkMessage)}</p>{walking&&<><div className="walk-actions"><select aria-label={ui('步行地点')} value={stop??''} onChange={e=>api.current?.visit(e.target.value as Stop)}><option value="" disabled>{ui('选择步行地点')}</option>{stops.map(key=><option key={key} value={key}>{ui(views.find(v=>v.key===key)?.name??'')}</option>)}</select>{stop&&<button onClick={()=>setReference(stop)}>{ui('对照实景')}</button>}<button className="mouse-look" onClick={()=>api.current?.lock()}>{ui('鼠标环视')}</button></div>{stop&&<output className="walk-route" ref={routeHint} aria-live="off"/>}<p>{ui('WASD / 方向键行走 · 拖动看向 · Shift 快走 · 空格轻跳 · Esc 退出')}</p><button onClick={()=>api.current?.move('Space',true)}>{ui('轻跳 · 空格')}</button><div className="walk-pad">{[['KeyW',ui('前进'),'↑'],['KeyA',ui('左移'),'←'],['KeyS',ui('后退'),'↓'],['KeyD',ui('右移'),'→']].map(([key,label,symbol])=><button key={key} aria-label={ui(label)} onPointerDown={e=>{e.preventDefault();e.currentTarget.setPointerCapture(e.pointerId);api.current?.move(key,true);}} onPointerUp={()=>api.current?.move(key,false)} onPointerCancel={()=>api.current?.move(key,false)} onLostPointerCapture={()=>api.current?.move(key,false)}>{symbol}</button>)}</div></>}</section>}
 {reference&&<div className="reference"><div className="reference-tabs"><button className={reference==='map'?'selected':''} onClick={()=>setReference('map')}>{ui('校园地图')}</button><button className={reference==='photo'?'selected':''} onClick={()=>setReference('photo')}>{ui('原始照片')}</button><button className={reference==='yifu'?'selected':''} onClick={()=>setReference('yifu')}>{ui('逸夫楼实景')}</button><button className={reference==='science'?'selected':''} onClick={()=>setReference('science')}>{ui('科技楼实景')}</button><button className={reference==='guanghua'?'selected':''} onClick={()=>setReference('guanghua')}>{ui('光华楼实景')}</button><button className={reference==='library'?'selected':''} onClick={()=>setReference('library')}>{ui('理图入口实景')}</button><button className={reference==='gate'?'selected':''} onClick={()=>setReference('gate')}>{ui('校门实景')}</button><button onClick={()=>setReference('physics')}>{ui('恒隆物理楼实景')}</button><button onClick={()=>setReference('chemistry')}>{ui('化学楼实景')}</button><button onClick={()=>setReference('office')}>{ui('综合办公楼实景')}</button><button onClick={()=>setReference(null)} aria-label={ui('关闭参考图片')}>×</button></div>{reference==='library'?<>
   <p>{ui('理科图书馆南侧入口 · 中央石阶和左右弧形坡道通向同一平台。台阶级数、坡度与宽度按照片估算。')}</p>
   {libraryPhotos.map(([key,alt],i)=><a key={key} href={`./library-${key}.jpg`} target="_blank" rel="noreferrer">
    <img loading={i?'lazy':'eager'} src={`./library-${key}.${import.meta.env.BASE_URL==='/FudanCampus/'?'webp':'jpg'}`} alt={ui(alt)}/>
   </a>)}
  </>:<a href={reference==='office'?'/office-building.jpg':reference==='chemistry'?'/chemistry-building.jpg':reference==='physics'?'/physics-building.jpg':reference==='map'?'/campus-map.png':reference==='yifu'?'/yifu-overall.jpg':reference==='science'?'/yifu-science-building.png':reference==='guanghua'?'/guanghua-building.png':reference==='gate'?'/gate-front.jpg':'/reference.jpg'} target="_blank" rel="noreferrer"><img src={reference==='office'?'/office-building.jpg':reference==='chemistry'?'/chemistry-building.jpg':reference==='physics'?'/physics-building.jpg':reference==='map'?'/campus-map.png':reference==='yifu'?'/yifu-overall.jpg':reference==='science'?'/yifu-science-building.png':reference==='guanghua'?'/guanghua-building.png':reference==='gate'?'/gate-front.jpg':'/reference.jpg'} alt={reference==='office'?ui('综合办公楼实景'):reference==='chemistry'?ui('化学楼一侧入口'):reference==='physics'?ui('恒隆物理楼实景'):reference==='map'?ui('复旦大学校园地图'):reference==='yifu'?ui('逸夫楼实景照片'):reference==='science'?ui('逸夫科技楼实景照片'):reference==='guanghua'?ui('光华楼实景照片'):reference==='gate'?ui('复旦校门参考照片'):ui('校园沙盘原始参考照片')}/></a>}{reference==='yifu'&&<a href="/yifu-entrance.jpg" target="_blank" rel="noreferrer"><img src="/yifu-entrance.jpg" alt={ui('逸夫楼入口雨棚与面砖近景')}/></a>}{reference==='gate'&&<><a href="/gate-front-wide.jpg" target="_blank" rel="noreferrer"><img src="/gate-front-wide.jpg" alt={ui('校门正面全景')}/></a><a href="/gate-rear.jpg" target="_blank" rel="noreferrer"><img src="/gate-rear.jpg" alt={ui('校门背面（校内看向校外）')}/></a></>}<p>{ui('楼号与旧地图图例对应，补充楼栋参照开放地图。点击图片可放大。')}</p></div>}
 {views[active]?.key==='teaching3-sphere'?
  <button className="field-photos-reopen" title={ui('左右拖动球体可手动旋转')} onClick={()=>{
   spinEnabled.current=!spinEnabled.current;setSpinning(spinEnabled.current);
  }}>{spinning?ui('暂停球体转动'):ui('继续转动球体')}</button>:
  views[active]?.key?.startsWith('library')?
  <button className="field-photos-reopen" onClick={()=>setReference('library')}>{ui('理图入口实拍')}</button>:
  sources[sourceKey]?<a className="field-photos-reopen" href={link(`./model-credits.html#${sourceKey}`)} target="_blank" rel="noreferrer">{sources[sourceKey]}</a>:
  <FieldPhotos key={String(photoView)} expanded={photoView}/>}
 {!vrActive&&<div className="label-hint">{views[active]?.key==='teaching3-sphere'&&!walking?ui('拖动球体旋转 · 拖动背景环视'):ui('选择左侧建筑探索 · 也可步行漫游或体验 WebVR')}</div>}
 <div className="campus-compass" role="img" aria-label={ui('校园方向：正门朝外为正南，方向随视角旋转')}>
  <svg ref={compass} viewBox="0 0 128 128" aria-hidden="true">
   <circle cx="64" cy="64" r="56" fill="none" stroke="#b7c4b7"/>
   {['北 N','东 E','南 S','西 W'].map((name,i)=><g key={name} data-direction={name} className={i===2?'compass-south':''}><line x1="64" y1="64" x2="64" y2="64"/><text x="64" y="64" textAnchor="middle" dominantBaseline="central">{ui(name)}</text></g>)}
   <circle cx="64" cy="64" r="3" fill="#29483b"/>
  </svg>
  <span>{ui('正门朝外 · 正南')}</span>
 </div>
 <footer><span title={ui(status)}><i/>{walkLoading?ui('准备步行资源…'):loadProgress?.complete?ui('当前视角资源已加载完毕'):loadProgress?`${say("资源加载","Loading")} ${loadProgress.loaded} / ${loadProgress.total}${loadProgress.failed?` · ${loadProgress.failed}${say(" 项正在重试"," retrying")}`:""}`:ui(status)}</span><span>{vrActive?ui('拖动环视 · WASD 移动 · T / 右键瞬移 · Esc 退出 VR'):walking?ui('WASD 行走 · 空格轻跳 · Esc 退出'):ui('拖动旋转 · 双指缩放 / 滚轮缩放')}</span><span className="note">{ui('地图时期名称 · 高度与外观近似 ·')} <a href={link("./model-credits.html")} target="_blank" rel="noreferrer">{ui('署名与致谢')}</a> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap</a> · <a href={link("./elevation-research-report.html")} target="_blank" rel="noreferrer">{ui('立面调研')}</a> · <a href={link("./technical-report.html")} target="_blank" rel="noreferrer">{ui('技术报告')}</a></span><progress className="resource-progress" aria-label={ui('校园资源加载进度')} title={ui('全部基础模型及当前视角所需细节；移动视角后会继续加载')} max={loadProgress?.total||1} value={loadProgress&&!walkLoading?loadProgress.loaded:undefined}/></footer></main>
}
