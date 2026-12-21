// The collision builder rounds world coordinates to millimetres. Encode the
// difference from the previous vertex per axis as a signed ZigZag varint.
export function packVertices(vertices){
 const bytes=new Uint8Array(4+vertices.length*5);
 new DataView(bytes.buffer).setUint32(0,vertices.length,true);
 const last=[0,0,0];
 let cursor=4;
 for(let i=0;i<vertices.length;i++){
  const axis=i%3,mm=Math.round(vertices[i]*1000);
  const delta=mm-last[axis];
  last[axis]=mm;
  // Preserve signed zero so old and new collision buffers compare byte for byte.
  let bits=Object.is(vertices[i],-0)?0x7fffffff:(delta<<1)^(delta>>31);
  while(bits>=128){bytes[cursor++]=bits|128;bits>>>=7;}
  bytes[cursor++]=bits;
 }
 return bytes.subarray(0,cursor);
}

export function unpackVertices(bytes){
 const length=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).getUint32(0,true);
 if(length%9||length>bytes.length-4)throw Error('碰撞数据长度异常');
 const vertices=new Float32Array(length),last=[0,0,0];
 let cursor=4;
 for(let i=0;i<length;i++){
  let bits=0,shift=0,b;
  do{
   if(cursor>=bytes.length||shift>28)throw Error('碰撞坐标数据异常');
   b=bytes[cursor++];bits|=(b&127)<<shift;shift+=7;
  }while(b&128);
  const axis=i%3;
  if(bits===0x7fffffff){last[axis]=0;vertices[i]=-0;continue;}
  last[axis]+=(bits>>>1)^-(bits&1);
  vertices[i]=last[axis]/1000;
 }
 if(cursor!==bytes.length)throw Error('碰撞数据结尾异常');
 return vertices;
}

export async function loadVertices(base,signal){
 if(typeof DecompressionStream==='function'){
  try{
   const compressed=await fetch(base+'walk-collision-delta.bin?v=measured-landmarks',{signal,priority:'high'});
   if(compressed.ok&&compressed.body){
    const stream=compressed.body.pipeThrough(new DecompressionStream('gzip'));
    return unpackVertices(new Uint8Array(await new Response(stream).arrayBuffer()));
   }
  }catch(error){if(signal?.aborted)throw error;}
 }
 const response=await fetch(base+'walk-collision.bin?v=measured-landmarks',{signal});
 if(!response.ok)throw Error('碰撞数据加载失败');
 return new Float32Array(await response.arrayBuffer());
}
