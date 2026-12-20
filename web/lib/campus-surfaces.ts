import {ShaderChunk,type MeshStandardMaterial} from 'three';

// Several landmarks, including Zibin Hall and Guanghua, store occlusion, roughness and metalness in one RGB texture.
// Keep one sampler and UV varying across LOD changes, including the tour's glass shader.
export function preparePackedMaterial(m:MeshStandardMaterial){
 if(!m.aoMap||m.aoMap!==m.roughnessMap||m.aoMap!==m.metalnessMap)return;
 const compile=m.onBeforeCompile,key=m.customProgramCacheKey();
 m.roughnessMap=m.metalnessMap=null;
 m.customProgramCacheKey=()=>key+'-guanghua-orm';
 m.onBeforeCompile=function(shader,renderer){
  compile.call(this,shader,renderer);
  shader.fragmentShader=shader.fragmentShader
   .replace('#include <roughnessmap_fragment>',`
    vec3 guanghuaOrm = texture2D( aoMap, vAoMapUv ).rgb;
    float roughnessFactor = roughness * guanghuaOrm.g;`)
   .replace('#include <metalnessmap_fragment>','float metalnessFactor = metalness * guanghuaOrm.b;')
   .replace('#include <aomap_fragment>',ShaderChunk.aomap_fragment.replace('texture2D( aoMap, vAoMapUv )','guanghuaOrm'));
 };
}

// Work in world metres. Meshopt stores quantized positions with a different
// transform on every mesh, so local repeats would jump between detail tiers.
const grain = `
float sampleGrain(vec2 p){
 vec3 q=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
 q+=dot(q,q.yzx+19.19);
 return fract((q.x+q.y)*q.z);
}
float broadGrain(vec2 p){
 vec2 cell=floor(p),f=fract(p);
 f=f*f*(3.-2.*f);
 return mix(mix(sampleGrain(cell),sampleGrain(cell+vec2(1,0)),f.x),
            mix(sampleGrain(cell+vec2(0,1)),sampleGrain(cell+1.),f.x),f.y);
}
float joint(vec2 p,vec2 width){
 vec2 a=fwidth(p),q=.5-abs(fract(p)-.5);
 vec2 f=smoothstep(width,width+a+.002,q);
 return (1.-min(f.x,f.y))*(1.-smoothstep(.22,.75,max(a.x,a.y)));
}
`;

const finishes = {
 ceramic:`
  vec2 d=p.xz-vec2(69.6,-42.4);
  vec2 tile=vec2(atan(d.x,d.y)*46.47,p.y/.135);
  float lines=joint(tile,vec2(.016,.025));
  float glaze=sampleGrain(floor(tile));
  float fade=1.-smoothstep(.26,.9,length(fwidth(tile)));
  diffuseColor.rgb*=(.93+.095*fine+.11*(glaze-.5)*fade)*(1.-.37*lines);
 `,
 panel:`
  float along=abs(n.x)>.5?p.z:p.x;
  vec2 panel=vec2(along/1.16,p.y/3.24);
  float rib=joint(vec2(along/.29,p.y*.01),vec2(.048,0.));
  diffuseColor.rgb*=(.94+.08*fine)*(1.-.23*joint(panel,vec2(.009,.005))-.11*rib);
 `,
 roller:`
  float roll=p.y/.178;
  float corrugation=cos(roll*6.2831853)*(1.-smoothstep(.15,.5,fwidth(roll)));
  diffuseColor.rgb*=.94+.06*fine+.17*corrugation;
 `,
 granite:`
  vec2 uv=abs(n.y)>.7?p.xz:vec2(dot(p.xz,normalize(vec2(n.z,-n.x))),p.y);
  if (p.y>1.93 && abs(p.x+40.)<.63 && abs(p.z+235.9)<.63) uv=vec2(p.x,p.y-.42*p.z);
  float chips=sampleGrain(floor(uv*265.));
  float grains=sampleGrain(floor(uv*137.));
  float pattern=.71+.28*grains+.29*chips+.24*step(.925,chips)-.36*step(grains,.083);
  diffuseColor.rgb*=mix(pattern,1.,smoothstep(.003,.021,length(fwidth(uv))))*(.86+.19*broadGrain(uv*16.));
  float underCap=smoothstep(1.41,1.59,p.y)*(1.-step(1.581,p.y));
  diffuseColor.rgb*=1.-.42*underCap;
 `,
 diningGlass:`
  vec3 ray=reflect(normalize(p-cameraPosition),n);
  vec2 uv=vec2(ray.x,ray.y);
  float trees=.048+.18*broadGrain(uv*14.)+.055*broadGrain(uv*112.);
  float sky=smoothstep(trees-.012,trees+.021,ray.y);
  vec3 tint=mix(vec3(.01,.02,.016),vec3(.041,.104,.119),sky);
  diffuseColor.rgb=mix(diffuseColor.rgb,tint,.72);
 `,
 weatheredWood:`
  bool post=abs(p.x+214.)>3.8 || abs(fract((p.x+214.)/1.29+.5)-.5)<.054;
  vec2 uv=abs(n.y)>.75?p.xz:post?vec2(p.x+p.z,p.y):p.yx;
  float grain=broadGrain(uv*vec2(56.,2.)+broadGrain(uv*4.));
  diffuseColor.rgb*=.65+.52*grain+.22*fine;
 `,
 oak:`
  vec2 uv=vec2((p.x+p.z*.48)*1.3,p.y);
  float curl=broadGrain(uv*vec2(21.,2.5));
  float streak=broadGrain(uv*vec2(154.,11.)+curl*2.);
  float pores=sampleGrain(floor(uv*vec2(510.,142.)));
  diffuseColor.rgb*=.41+.57*curl+.63*streak+.25*pores;
  diffuseColor.rgb+=vec3(.036,.034,.033)*smoothstep(.57,.92,streak);
 `,

 museumGlass:`
  vec3 ray=reflect(normalize(p-cameraPosition),n);
  vec2 uv=vec2(ray.z,ray.y);
  float trees=broadGrain(uv*vec2(25.,8.))*.16+broadGrain(uv*113.)*.06;
  float sky=smoothstep(trees-.014,trees+.026,ray.y);
  float haze=smoothstep(.36,.8,broadGrain(uv*6.5)+.24*broadGrain(uv*34.));
  vec3 blue=mix(vec3(.035,.154,.46),vec3(.46,.65,.86),haze);
  vec3 shade=mix(vec3(.019,.041,.029),vec3(.107,.128,.139),broadGrain(uv*45.));
  diffuseColor.rgb=mix(diffuseColor.rgb,mix(shade,blue,sky),.55);
 `,
 greyBrick:`
  vec2 uv=abs(n.y)>.7?p.xz:vec2(dot(p.xz,normalize(vec2(n.z,-n.x))),p.y);
  vec2 tile=uv/vec2(.249,.072);
  vec2 stepSize=max(fwidth(tile),vec2(.002));
  tile.x+=.5*mod(floor(tile.y),2.);
  vec2 jointWidth=vec2(.014,.038);
  vec2 coverage=min(clamp((jointWidth+.5*stepSize-(.5-abs(fract(tile)-.5)))/stepSize,0.,1.),2.*jointWidth/stepSize);
  coverage=mix(coverage,2.*jointWidth,smoothstep(vec2(.35),vec2(.94),stepSize));
  float seam=1.-(1.-coverage.x)*(1.-coverage.y);
  float brick=sampleGrain(floor(tile));
  diffuseColor.rgb*=.88+.12*broadGrain(uv*1.5)+.12*fine;
  diffuseColor.rgb*=1.+.38*(brick-.5)*(1.-smoothstep(.2,.96,length(stepSize)));
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.43,.43,.42),seam*.58);
 `,

 pond:`
  vec3 ray=reflect(normalize(p-cameraPosition),vec3(0.,1.,0.));
  vec2 uv=p.xz+ray.xz*3.2;
  float ripple=broadGrain(uv*vec2(2.4,21.))-.5;
  float trees=smoothstep(.38,.69,broadGrain(uv*.74+vec2(ripple,.26*ripple)));
  vec3 reflection=mix(vec3(.043,.106,.072),vec3(.32,.48,.53),trees);
  diffuseColor.rgb=mix(diffuseColor.rgb,reflection,.12+.43*pow(1.-abs(ray.y),2.));
  diffuseColor.rgb+=.018*ripple;
 `,
 wall:`
  vec2 uv=abs(n.y)>.7?p.xz:vec2(dot(p.xz,normalize(vec2(n.z,-n.x))),p.y);
  vec2 course=uv/vec2(.25,.088);
  // Differentiate before staggering brick rows. A half-brick jump at
  // every other course must not be interpreted as a large pixel footprint.
  vec2 footprint=max(fwidth(course),vec2(.002));
  course.x+=mod(floor(course.y),2.)*.5;
  float clay=step(diffuseColor.g*1.8,diffuseColor.r);
  vec2 dist=.5-abs(fract(course)-.5);
  vec2 halfJoint=vec2(.014,.035);
  vec2 coverage=clamp((halfJoint+.5*footprint-dist)/footprint,0.,1.);
  coverage=min(coverage,2.*halfJoint/footprint);
  coverage=mix(coverage,2.*halfJoint,smoothstep(vec2(.4),vec2(.95),footprint));
  float mortar=1.-(1.-coverage.x)*(1.-coverage.y);
  float masonry=sampleGrain(floor(course));
  diffuseColor.rgb*=.9+.12*broadGrain(uv*.81)+.08*fine;
  diffuseColor.rgb*=1.+clay*(masonry-.5)*.27*(1.-smoothstep(.15,.5,length(footprint)));
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.44,.35,.27),mortar*.48*clay);
  diffuseColor.rgb*=.79+.21*smoothstep(0.,1.,p.y);
 `,
 bark:`
  vec2 uv=vec2(p.x+p.z,p.y);
  float streak=broadGrain(uv*vec2(15.,2.)+broadGrain(uv*4.));
  diffuseColor.rgb*=.54+.55*streak+.42*fine;
 `,
 timber:`
  vec2 uv=vec2(dot(p.xz,vec2(1.)),p.y);
  diffuseColor.rgb*=(.72+.3*broadGrain(uv*vec2(17.,1.2))+.17*fine)*(1.-.37*joint(uv/vec2(.19,3.3),vec2(.013,.003)));
 `,
 ground:`
  float lawn=step(diffuseColor.r*1.14,diffuseColor.g);
  float paved=step(.27,diffuseColor.r)*(1.-lawn);
  vec2 stones=p.xz/vec2(.64,.36);
  stones.x+=.5*mod(floor(stones.y),2.);
  float seams=joint(stones,vec2(.01,.014));
  float patches=broadGrain(p.xz*.42);
  float fleck=broadGrain(p.xz*3.6);
  diffuseColor.rgb*=.8+.18*patches+.22*fine;
  diffuseColor.rgb*=1.-.32*seams*paved;
  diffuseColor.rgb*=1.+lawn*(.37*patches+.27*fleck-.34);
 `,
 tiles:`
  vec2 uv=vec2(p.x+p.z,p.y*1.76);
  diffuseColor.rgb*=(.82+.18*fine+.16*broadGrain(uv))*(1.-.42*joint(uv/vec2(.21,.16),vec2(.026,.038)));
 `,
 panes:`
  vec3 ray=reflect(normalize(p-cameraPosition),n);
  float bearing=atan(ray.x,ray.z);
  vec2 sky=vec2(bearing*7.,ray.y*18.);
  float grove=.04+.21*broadGrain(vec2(bearing*5.,3.))+.095*(broadGrain(sky*2.5)-.5);
  float skyline=smoothstep(grove-.024,grove+.024,ray.y);
  vec3 reflection=mix(vec3(.055,.107,.068)*(.45+broadGrain(sky*5.)),vec3(.39,.54,.64),skyline);
  float fresnel=pow(1.-abs(dot(normalize(cameraPosition-p),n)),3.);
  diffuseColor.rgb=mix(diffuseColor.rgb*.69,reflection,.32+fresnel*.39);
 `,
};

export function finishSurface(m:MeshStandardMaterial,asset:string){
 if(m.map||m.normalMap)return false;
 const extension=/^shared-(south-|03|landscape-front-)/.test(asset);
 const simple=/^shared-0[0124]$/.test(asset)||/^buildings-[357]$/.test(asset)||asset.startsWith('photo-yeyaozhen-');
 const science=asset==='buildings-55'||asset==='buildings-56';
 if(!extension&&!simple&&!science)return false;
 const name=m.name;
 if(asset==='buildings-56'&&name==='Library gold signage'){
  // The three raised characters catch the light against the red brick.
  m.color.setHex(0xffe4a7);
  return true;
 }
 const kind=name==='yan_rail'||name==='yan_deck'?'weatheredWood'
  :name==='yan_arch'||name==='yan_taihu'||name==='yan_shore'||name==='yan_trim'?'granite'
  :name==='yan_studyGlass'?'panes'
  :name==='ceramic'||name==='74'?'ceramic'
  :name==='7'||name==='metal panels'?'panel':name==='shutters'?'roller'
  :name==='granite'||name==='dial'||name==='volute'?'granite':name==='dining glass'?'diningGlass':name==='museum glass'?'museumGlass':name==='seal'||name==='gate oak'?'oak':name==='H01'?'greyBrick':name==='still water'?'pond':/^glass$|Dark blue grey glazing|Chemistry glazing|Library green grey glazing/i.test(name)?'panes'
  :/^(Trunk|Tree bark)$/.test(name)?'bark'
  :name==='S74'||name==='timber'?'timber'
  :/^(?:[NSAH]?\d+[A-Z]?|bridge)$|Warm ivory plaster/.test(name)?'wall'
  :/^tiles$|Charcoal grey roof tiles/.test(name)?'tiles'
  :/^(paving|lawn)$|Walkway stone|asphalt|Dry olive lawn|Courtyard lawn/i.test(name)?'ground':null;
 if(!kind)return false;
 if(kind==='panes'||kind==='museumGlass'){m.roughness=.25;m.metalness=.26;}
 m.customProgramCacheKey=()=>`handan-${kind}`;
 m.onBeforeCompile=shader=>{
  shader.vertexShader='varying vec3 campusP;\n'+shader.vertexShader.replace('#include <begin_vertex>',
   '#include <begin_vertex>\ncampusP=(modelMatrix*vec4(position,1.)).xyz;');
  shader.fragmentShader='varying vec3 campusP;\n'+grain+shader.fragmentShader.replace('#include <color_fragment>',`
   #include <color_fragment>
   {
    vec3 p=campusP;
    vec3 n=normalize(cross(dFdx(p),dFdy(p)));
    vec2 local=vec2(p.x+p.y,p.z+p.y);
    float fine=mix(sampleGrain(floor(local*89.)),.5,smoothstep(.006,.045,length(fwidth(local))));
    ${finishes[kind]}
   }
  `);
 };
 return true;
}
