import * as T from 'three';
import {finishSurface} from '../lib/campus-surfaces';
import { buildingDetails, detailSurface } from '../lib/campus-details';
import { removeBakedArms } from '../lib/gate-arms.mjs';
import { patchIds, pruneLegacyPatch } from '../app/CampusPatch';

const time = { value: 0 };
const noise = `
float hash(vec2 p){
  vec3 q=fract(p.xyx*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z);
}
float field(vec2 p){
  vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}`;

export function lightRig(scene,renderer,mobile){
  const sun = new T.DirectionalLight();
  const fill = new T.HemisphereLight(0xd6eaff,0xa79983,1.36);
  const axis = new T.Vector3();
  sun.castShadow=true;
  sun.shadow.mapSize.setScalar(mobile?1024:3072);
  sun.shadow.normalBias=.048;
  sun.shadow.bias=-.00006;
  sun.shadow.radius=2;
  scene.add(fill,sun,sun.target);
  scene.fog=new T.FogExp2();
  const sky = new T.Mesh(new T.SphereGeometry(2900,48,32),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,
    uniforms:{sunDir:{value:axis},clock:time,high:{value:new T.Color()},low:{value:new T.Color()},glow:{value:sun.color}},
    vertexShader:`varying vec3 ray;
      void main(){ray=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`uniform vec3 sunDir,high,low,glow;uniform float clock;varying vec3 ray;
      ${noise}
      void main(){
        vec3 d=normalize(ray);float h=max(.0,d.y);float a=max(0.,dot(d,sunDir));
        vec3 c=mix(low,high,1.-exp(-h*5.8));
        c=mix(c,vec3(.12,.135,.10),smoothstep(.0,.17,-d.y));
        vec2 uv=d.xz/(h+.06)*1.6+vec2(clock*.004,0.);
        float f=0.;float w=.54;
        for(int i=0;i<5;i++){f+=field(uv)*w;uv=mat2(1.72,1.22,-1.22,1.72)*uv+12.4;w*=.51;}
        float cloud=smoothstep(.55,.82,f)*smoothstep(.015,.22,h);
        c=mix(c,mix(low*.73,vec3(1.8,1.7,1.57),smoothstep(.4,.9,f)),cloud);
        c+=glow*(.40*pow(a,6.)*smoothstep(0.,.2,h)+1.6*pow(a,64.)+5.*pow(a,900.)+13.*smoothstep(.99993,.99998,a));
        gl_FragColor=vec4(c,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  }));
  sky.renderOrder=1000;
  const envScene=new T.Scene();
  const pmrem=new T.PMREMGenerator(renderer);
  let environment, radius=0;
  function preset(warm){
    axis.set(...(warm?[-.94,.42,.32]:[.38,1,.57])).normalize();
    sun.color.set(warm?0xffd29b:0xfff4e3);
    sun.intensity=warm?3.65:3.08;
    fill.intensity=warm?1.12:1.4;
    sky.material.uniforms.high.value.set(warm?0x266599:0x3575b7);
    sky.material.uniforms.low.value.set(warm?0xf1dfc8:0xc2e0fc);
    scene.fog.color.copy(sky.material.uniforms.low.value);
    sky.position.setScalar(0);envScene.add(sky);
    environment?.dispose();environment=pmrem.fromScene(envScene,0,.1,4000);
    scene.environment=environment.texture;scene.environmentIntensity=.39;
    scene.add(sky);radius=0;
  }
  function update(camera,focus,seconds){
    time.value=seconds;sky.position.copy(camera.position);
    scene.fog.density=.00228/(1+Math.max(0,camera.position.y-8)/112);
    const span=camera.position.distanceTo(focus);
    const size=span<65?63:span<220?150:span<500?310:850;
    if(size!==radius||Math.hypot(focus.x-sun.target.position.x,focus.z-sun.target.position.z)>size*.27){
      radius=size;
      sun.target.position.set(focus.x,10,focus.z);sun.position.copy(sun.target.position).addScaledVector(axis,1100);
      Object.assign(sun.shadow.camera,{left:-size,right:size,top:size,bottom:-size,near:1,far:2200});
      sun.shadow.camera.updateProjectionMatrix();renderer.shadowMap.needsUpdate=true;
    }
  }
  return {preset,update};
}

function surface(mat,legacy){
  if(!mat.isMeshStandardMaterial)return;
  if(legacy)detailSurface(mat);
  if(/glass|glazing|玻璃/i.test(mat.name)){
    mat.metalness=.56;mat.roughness=.13;
    const tower=/Guanghua blue/.test(mat.name);
    if(tower)mat.color.multiplyScalar(.67);
    mat.customProgramCacheKey=()=>tower?'curtain-wall':'campus-glass';
    mat.onBeforeCompile=shader=>{
      shader.vertexShader='varying vec3 pane;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npane=position;');
      shader.fragmentShader='varying vec3 pane;\n'+noise+'\n'+shader.fragmentShader.replace('#include <color_fragment>',`
        #include <color_fragment>
        vec2 cell=floor(vec2(pane.x+pane.z,pane.y)/${tower?'vec2(3.2,3.7)':'vec2(1.5,3.5)'});
        float tint=hash(cell);
        diffuseColor.rgb*=.63+.72*tint;
        if(tint>.94)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.41,.31,.21),.21);
      `).replace('#include <normal_fragment_maps>',`
        #include <normal_fragment_maps>
        normal=normalize(normal+vec3(.012*(tint-.5),.02*(hash(cell+5.)-.5),0.));
      `).replace('#include <lights_fragment_maps>',`
        #include <lights_fragment_maps>
        radiance*=1.45+1.05*tint;`);
    };
    return;
  }
  if(/still water|fountain water/i.test(mat.name)){
    mat.roughness=.15;mat.metalness=.24;
    mat.customProgramCacheKey=()=> 'pond';
    mat.onBeforeCompile=shader=>{
      shader.uniforms.campusTime=time;
      shader.vertexShader='varying vec2 pond;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npond=position.xz;');
      shader.fragmentShader='varying vec2 pond;uniform float campusTime;\n'+noise+'\n'+shader.fragmentShader.replace('#include <normal_fragment_maps>',`
        #include <normal_fragment_maps>
        vec2 drift=vec2(campusTime*.21,campusTime*.09);
        vec2 waves=vec2(field(pond*vec2(2.,7.)+drift),field(pond*vec2(6.,3.)-drift))-.5;
        normal=normalize(normal+mat3(viewMatrix)*vec3(waves.x,0.,waves.y)*.18);
      `).replace('#include <lights_fragment_maps>','#include <lights_fragment_maps>\nradiance*=2.1;');
    };
    return;
  }
  const plant=/leaf|leaves|blossom|canopy|foliage|^plant \d|WEB VEG1/i.test(mat.name);
  const grass=/lawn|grass|turf/i.test(mat.name);
  const paving=/asphalt|walkway|pavers/i.test(mat.name);
  if(!plant&&!grass&&!paving)return;
  mat.customProgramCacheKey=()=>plant?'wind':grass?'turf':'paving';
  mat.onBeforeCompile=shader=>{
    shader.uniforms.campusTime=time;
    shader.vertexShader='varying vec3 localP;uniform float campusTime;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      localP=position;
      ${plant?`float wind=sin(position.x*.72+campusTime*1.55+position.z*.48)+.41*sin(position.y*2.5+campusTime*2.38);
        transformed.xz+=vec2(.044,.021)*wind;`:''}`);
    if(plant)return;
    shader.fragmentShader='varying vec3 localP;\n'+noise+'\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec2 land=localP.xz;
      float variation=.65*field(land*.27)+.35*field(land*2.1);
      float fleck=(hash(floor(land*85.))-.5)*(1.-smoothstep(.005,.05,length(fwidth(land))));
      ${grass?`diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.106,.178,.048),.48)*(.56+.77*variation+.24*fleck);`:
        `diffuseColor.rgb*=.77+.32*variation+.24*fleck;`}`);
  };
}

export function prepare(group){
  const id=group.userData.lodAssetId;
  const claimed=['buildings-46','buildings-51','shared-claimed-46-51-landscape'].includes(id);
  const refined=['buildings-27','buildings-29','buildings-43','shared-surroundings-guanghua-wne','shared-surroundings-xianghui-zibin'].includes(id);
  if(!claimed)pruneLegacyPatch(group,id);
  if(id==='buildings-65')removeBakedArms(group);
  const detail=patchIds.has(id.replace('buildings-',''))?undefined:buildingDetails(id);if(detail)group.add(detail);
  const seen=new Set();
  group.traverse(o=>{
    if(!o.isMesh)return;
    if(['shared-02','shared-03'].includes(id)&&['3','5','7'].includes(String(o.userData.building_id)))o.visible=false;
    const road=id==='shared-00'&&/road|path/i.test(o.name);
    const terrain=id==='shared-guanghua-landscape'&&o.userData.feature_id==='GROUND';
    for(const m of [o.material].flat()){
      if(!seen.has(m)){if(!finishSurface(m,id))surface(m,!claimed&&!refined);seen.add(m);}
      if(road||terrain){m.polygonOffset=true;m.polygonOffsetFactor=road?0:2;m.polygonOffsetUnits=road?-1:4;}
    }
    o.castShadow=!road&&!terrain&&!o.name.includes('Continuous');o.receiveShadow=true;
  });
}
