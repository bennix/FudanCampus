// Run after scripts/export_yan_garden.py. Store the reduced geometry only,
// in tenths of a millimetre. No Blender or film project is required by Pages.
import fs from 'node:fs';
import {gzipSync} from 'node:zlib';
import {MeshoptSimplifier as mesh} from 'meshoptimizer';

await mesh.ready;
const raw=fs.readFileSync(process.argv[2]);
const limits={inscription:9200,rail:360,arch:620,tiles:2700,vine:56,foliage:24500,
  shore:170,pollen:16,petal:1850,stem:44,pads:256,taihu:3100};
const parts=[];
for(let cursor=0;cursor<raw.length;){
  const end=raw.indexOf(10,cursor);
  const [key,p,i]=raw.toString('utf8',cursor,end).split(' ');
  cursor=end+1;
  const vertices=new Float32Array(raw.buffer.slice(raw.byteOffset+cursor,raw.byteOffset+cursor+p*4));
  cursor+=p*4;
  let indices=new Uint32Array(raw.buffer.slice(raw.byteOffset+cursor,raw.byteOffset+cursor+i*4));
  cursor+=i*4;
  const goal=limits[key]*3;
  if(indices.length>goal){
    // Keep long slender stems when a coarse simplification would erase them.
    for(let error=.1;error>1e-7;error*=.2){
      const [next]=mesh.simplify(indices,vertices,3,goal,error,['Permissive']);
      if(next.length>=goal*.65){indices=next;break;}
    }
  }
  if(!indices.length) throw Error('Empty '+key);
  const [remap,size]=mesh.compactMesh(indices);
  const pos=new Int32Array(size*3);
  remap.forEach((id,j)=>{
    if(id<size) for(let k=0;k<3;k++)pos[id*3+k]=Math.round(vertices[j*3+k]*10000);
  });
  parts.push([key,[...pos],[...indices]]);
}
const data=gzipSync(JSON.stringify(parts),{level:9});
fs.writeFileSync(new URL('./yan-garden.json.gz',import.meta.url),data);
console.log(parts.length,'parts',parts.reduce((n,[,,i])=>n+i.length/3,0),'triangles',data.length,'bytes');
