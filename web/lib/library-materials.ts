import * as THREE from 'three';
/** Soft outdoor illumination for library glass/metal only; not a captured panorama. */
export function libraryReflectionEnvironment(renderer:THREE.WebGLRenderer){
 const width=512,height=256,data=new Uint8Array(width*height*4);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  const v=1-y/(height-1),a=x/width*Math.PI*2;
  const cloud=Math.max(0,Math.sin(a*3+.6)*Math.cos(v*19)+Math.sin(a*7-v*13)*.25)*.07;
  let color:number[];
  if(v<.5){const t=v*2;color=[.46+.25*t+cloud,.61+.16*t+cloud,.73+.10*t+cloud];}
  else{const trees=Math.max(0,Math.sin(a*5)*.035+Math.sin(a*13)*.018);const t=Math.min(1,(v-.5)/.16);color=v<.54+trees?[.20,.25,.18]:[.39-.13*t,.41-.12*t,.35-.10*t];}
  const i=(y*width+x)*4;for(let c=0;c<3;c++)data[i+c]=Math.round(255*THREE.MathUtils.clamp(color[c],0,1));data[i+3]=255;
 }
 const map=new THREE.DataTexture(data,width,height,THREE.RGBAFormat);map.mapping=THREE.EquirectangularReflectionMapping;map.colorSpace=THREE.SRGBColorSpace;map.needsUpdate=true;
 const pmrem=new THREE.PMREMGenerator(renderer),target=pmrem.fromEquirectangular(map);target.texture.userData.lifetime='scene';map.dispose();pmrem.dispose();return target;
}
export function prepareLibraryFinish(material:THREE.MeshStandardMaterial,environment:THREE.Texture,anisotropy:number){
 if(!material.userData.libraryFinish)return;
 for(const texture of [material.map,material.normalMap,material.roughnessMap,material.metalnessMap])if(texture)texture.anisotropy=Math.min(8,anisotropy);
 if(material.userData.libraryReflection){material.envMap=environment;material.envMapIntensity=material.userData.libraryReflection==='glass'?.65:.8;material.needsUpdate=true;}
}
