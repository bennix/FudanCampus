import {BufferGeometry, Matrix4, Mesh, MeshStandardMaterial, ShaderMaterial, Vector3, type Light} from 'three';
import {Reflector} from 'three/addons/objects/Reflector.js';

const gardenLayer=4;
const centre=new Vector3(-214,.013,-29);

// One shared off-screen pass for the three Yan Garden meshes. The original
// polygon still defines the shoreline and receives shadows. Only the garden
// layer is rendered in the reflected camera, never the water itself.
export function yanReflection(sun:Light,ambient:Light){
 const mirror=new Reflector(new BufferGeometry(),{textureWidth:640,textureHeight:384,multisample:0});
 mirror.position.copy(centre);
 mirror.rotation.x=-Math.PI/2;
 mirror.updateMatrixWorld();
 const inverse=mirror.matrixWorld.clone().invert();
 const projection={value:new Matrix4()},strength={value:0};
 sun.layers.enable(gardenLayer);
 ambient.layers.enable(gardenLayer);

 function attach(mesh:Mesh){
  const material=mesh.material;
  if(!(material instanceof MeshStandardMaterial)||material.name!=='still water'){
   mesh.layers.enable(gardenLayer);
   return;
  }
  const compile=material.onBeforeCompile;
  material.customProgramCacheKey=()=>'handan-yan-reflection';
  material.onBeforeCompile=function(shader,renderer){
   compile.call(this,shader,renderer);
   Object.assign(shader.uniforms,{
    gardenProjection:projection,gardenStrength:strength,gardenMap:{value:mirror.getRenderTarget().texture}
   });
   shader.fragmentShader=`
    uniform mat4 gardenProjection;
    uniform float gardenStrength;
    uniform sampler2D gardenMap;
   `+shader.fragmentShader.replace('#include <opaque_fragment>',`
    if(gardenStrength>0.){
     vec4 proj=gardenProjection*vec4(campusP,1.);
     vec2 uv=proj.xy/proj.w;
     vec2 d=campusP.xz;
     vec2 wave=vec2(broadGrain(d*vec2(3.,14.)),broadGrain(d*vec2(8.,19.)))-.5;
     wave+=.33*(broadGrain(d*vec2(23.,51.))-.5);
     vec3 reflected=texture2D(gardenMap,uv+wave*vec2(.009,.027)).rgb;
     float incidence=abs(normalize(cameraPosition-campusP).y);
     float fresnel=.11+.68*pow(1.-incidence,3.);
     outgoingLight=mix(outgoingLight,reflected*vec3(.79,.89,.83),gardenStrength*fresnel);
    }
    #include <opaque_fragment>
   `);
  };
  mesh.onBeforeRender=(renderer,scene,camera,geometry,mat,group)=>{
   const distance=camera.position.distanceTo(centre);
   strength.value=renderer.xr.isPresenting||camera.position.y<=centre.y?0:Math.min(1,Math.max(0,(36-distance)/12));
   if(!strength.value)return;
   mirror.getReflectionCamera(camera).layers.set(gardenLayer);
   mirror.onBeforeRender(renderer,scene,camera,geometry,mat,group);
   projection.value.multiplyMatrices((mirror.material as ShaderMaterial).uniforms.textureMatrix.value,inverse);
  };
 }
 return {attach,dispose:()=>mirror.dispose()};
}
