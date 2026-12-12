import * as T from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

// One depth-aware pass keeps the scene draw count unchanged.
export function finish(renderer,camera){
  const target=new T.WebGLRenderTarget(1,1,{
    type:T.HalfFloatType,samples:4,depthTexture:new T.DepthTexture(1,1)
  });
  const size=new T.Vector2();
  const uniforms={colorMap:{value:target.texture},depthMap:{value:target.depthTexture},px:{value:size},near:{value:camera.near},far:{value:camera.far}};
  const quad=new FullScreenQuad(new T.ShaderMaterial({
    uniforms,depthTest:false,depthWrite:false,
    vertexShader:`varying vec2 coord; void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`varying vec2 coord;uniform sampler2D colorMap,depthMap;uniform vec2 px;uniform float near,far;
      float depth(vec2 p){float z=texture2D(depthMap,p).x;return near*far/(far-z*(far-near));}
      void main(){
        float z=depth(coord);vec3 col=texture2D(colorMap,coord).rgb;
        float r=clamp(1.6*px.y/z,2.,24.);float ao=0.;vec3 mist=vec3(0.);
        for(int i=0;i<8;i++){
          float a=float(i)*2.39996;vec2 d=vec2(cos(a),sin(a))/px;
          float diff=z-depth(coord+d*r*(.2+.11*float(i)));
          ao+=smoothstep(.055,.55,diff)*(1.-smoothstep(1.,4.,diff));
          mist+=max(texture2D(colorMap,coord+d*(2.+float(i)*2.)).rgb-1.35,0.);
        }
        col*=1.-.079*ao;
        col+=mist*.014;
        float l=dot(col,vec3(.2126,.7152,.0722));
        col=mix(vec3(l),col,1.08);
        col=col*vec3(1.,.992,.98)+vec3(.002,.005,.01)*(1.-smoothstep(.0,.25,l));
        vec2 q=coord-.5;col*=1.-.41*dot(q,q);
        gl_FragColor=vec4(col,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  }));
  return scene=>{
    renderer.getDrawingBufferSize(size);target.setSize(size.x,size.y);
    uniforms.near.value=camera.near;uniforms.far.value=camera.far;
    renderer.setRenderTarget(target);renderer.render(scene,camera);renderer.setRenderTarget(null);quad.render(renderer);
  };
}

export function skyline(){
  let seed=91;
  const random=()=> (seed=seed*16807%2147483647)/2147483647;
  const blocks=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshStandardMaterial({roughness:1}),1350);
  const dummy=new T.Object3D();
  for(let i=0;i<blocks.count;i++){
    const angle=random()*Math.PI*2,rad=1.16+random()*.85;
    const h=9+random()**3*68;
    dummy.position.set(Math.sin(angle)*655*rad,h/2-1,Math.cos(angle)*490*rad-270);
    dummy.scale.set(14+random()*42,h,13+random()*30);dummy.updateMatrix();
    blocks.setMatrixAt(i,dummy.matrix);blocks.setColorAt(i,new T.Color().setHSL(.57,.07,.19+.23*random()));
  }
  return blocks;
}
