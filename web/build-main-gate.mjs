import {Matrix4,Vector3} from 'three';

// The uncompressed Blender export uses the local centre of landmark 65.
// Leave the lane, hinges and folds of the calligraphy in that frame.
const colors={
 'Gate warm red brick':0x9d503f,'Gate white concrete':0xd9d8ce,'Gate black iron':0x333834,
 'Gate grey threshold':0xb0b3a8,'Gate brass plaques':0xe0b767,'Gate traffic blue':0x3569a2,
 'Gate red lettering':0xb64435,
};
export function mainGate(doc,{box,face,frame}){
 for(const node of doc.getRoot().listNodes()){
  const world=new Matrix4().fromArray(node.getWorldMatrix());
  for(const mesh of node.getMesh()?.listPrimitives()??[]){
   const name=mesh.getMaterial().getName();
   if(name==='Gate pale mortar')continue; // staggered courses in the wall shader
   if(!colors[name])throw Error('Unknown gate material '+name);
   const wordmark=node.getName().includes('字标');
   const pos=mesh.getAttribute('POSITION'),ix=mesh.getIndices();
   const pts=Array.from({length:pos.getCount()},(_,i)=>{
    const v=new Vector3().fromArray(pos.getElement(i,[])).applyMatrix4(world);
    if(wordmark){
     // Spaces between contours in the supplied font. In gate-front.jpg
     // the complete name occupies about three quarters of the clear span.
     const glyph=v.x<-.83?0:v.x<-.04?1:v.x<.91?2:3;
     v.x+=(glyph-1.5)*1.92-[-1.424,-.428,.424,1.467][glyph];
     v.z=v.z<1.79?1.724:1.78;
    }
    if(name==='Gate white concrete'){
     // Extend screen backs to the masonry. Seat the roof on the piers.
     if(Math.abs(v.z-1.495)<.001&&Math.abs(v.x)>10)v.z=1.448;
     if(Math.abs(v.y-7.83)<.001)v.y=7.799;
    }
    return v;
   });
   for(let i=0;i<ix.getCount();i+=3)
    face(wordmark?'Gate university name':name,wordmark?0x772b27:colors[name],
     pts[ix.getScalar(i)],pts[ix.getScalar(i+1)],pts[ix.getScalar(i+2)]);
  }
 }
 const f=frame([0,0]);
 const trim=(color,...args)=>box('Gate edging',color,f,...args);
 for(const s of [-1,1]){
  trim(0x878d84,0,8.195,s*2.62,28.14,.035,.08);
  trim(0xe3e0d7,0,8.265,s*2.7,28.35,.09,.035);
  const x=s*9.15;
  trim(0x5e503c,x,3.65,1.46,.97,.83,.035);
  for(const dx of [-.406,.406])for(const dy of [-.335,.335])
   trim(0x886e43,x+dx,3.65+dy,1.573,.031,.031,.012);
 }
}
