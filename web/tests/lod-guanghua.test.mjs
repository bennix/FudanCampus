import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {MeshStandardMaterial,ShaderLib,Texture} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {prepareGuanghuaMaterial} from '../lib/campus-surfaces.ts';

test('Guanghua walls and glazing keep one packed texture binding in all three views',async()=>{
 // Decode the shipped GLBs with real texture references, without a browser image decoder.
 globalThis.self=globalThis;
 globalThis.createImageBitmap=async()=>({width:1,height:1,close(){}});
 const root=new URL('../public/',import.meta.url);
 const manifest=JSON.parse(await readFile(new URL('campus-lod.json',root)));
 const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
 for(const tier of manifest.assets.find(a=>a.id==='buildings-27').tiers){
  const bytes=await readFile(new URL(tier.url,root));
  const {scene}=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
  const materials=new Set();
  scene.traverse(o=>{if(o.isMesh&&o.material.map)materials.add(o.material);});
  for(const name of ['Blue glazing','Rose grey Guanghua stone','Pale Guanghua stone edges']){
   assert([...materials].some(m=>m.name.includes(name)),tier.url+' '+name);
  }
  for(const m of materials){
   const {map,normalMap,aoMap}=m;
   assert(aoMap&&aoMap===m.metalnessMap&&aoMap===m.roughnessMap);
   prepareGuanghuaMaterial(m);
   prepareGuanghuaMaterial(m); // Multiple facade meshes share each material.
   assert.equal(m.map,map);
   assert.equal(m.normalMap,normalMap);
   assert.equal(m.aoMap,aoMap);
   assert.equal(m.metalnessMap,null);
   assert.equal(m.roughnessMap,null);
   assert(!m.transparent&&m.depthWrite);
   const shader={...ShaderLib.standard};
   m.onBeforeCompile(shader);
   assert.equal(shader.fragmentShader.match(/texture2D\(\s*aoMap,/g)?.length,1);
   for(const channel of ['r','g','b'])assert(shader.fragmentShader.includes('guanghuaOrm.'+channel));
  }
 }
});

test('preserves cinematic shading and leaves separate material textures alone',()=>{
 const orm=new Texture(),m=new MeshStandardMaterial({aoMap:orm,roughnessMap:orm,metalnessMap:new Texture()});
 const previous=shader=>{shader.fragmentShader+='\n// cinematic glazing';};
 m.onBeforeCompile=previous;
 m.customProgramCacheKey=()=>'campus-glass';
 prepareGuanghuaMaterial(m);
 assert.equal(m.onBeforeCompile,previous);
 assert(m.metalnessMap);
 m.metalnessMap=orm;
 prepareGuanghuaMaterial(m);
 const shader={...ShaderLib.standard};
 m.onBeforeCompile(shader);
 assert(shader.fragmentShader.includes('// cinematic glazing'));
 assert.notEqual(m.customProgramCacheKey(),'campus-glass');
});
