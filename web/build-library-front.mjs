// Transfer the original surveyed block, window frames, carved lettering,
// stairs and ramps. Rebuild only the three central bays as one entrance.
// https://gsao.fudan.edu.cn/2d/69/c1792a11625/page.htm
import {Color,Matrix4,Vector3} from 'three';
export function libraryFront(doc,{box,face,frame}){
 const f=frame([0,0]),brick=0x904936,cream=0xd9d6c5,bronze=0x6a4b30,steel=0x383e3c;
 const colors={'Library ivory panels':cream,'Library dark steel':steel,'Library green grey glazing':0x48605d,
  'Library entry steps':0xa29d93,'Library gold signage':0xb78a49,'Library muted red brick':brick};
 for(const n of doc.getRoot().listNodes()){
  const matrix=new Matrix4().fromArray(n.getWorldMatrix());
  for(const p of n.getMesh()?.listPrimitives()??[]){
   const mat=p.getMaterial().getName(),color=colors[mat];
   // Mortar alone was 450k triangles. The campus wall shader draws its joints.
   if(mat==='Library mortar'||mat==='Library bronze doors')continue;
   const pos=p.getAttribute('POSITION'),ix=p.getIndices();
   if(mat==='Library gold signage'&&pos.getCount()<200)continue; // old handles
   const group=mat.endsWith('brick')?'56':mat.endsWith('glazing')?'glass':mat.endsWith('steps')?'paving':mat;
   if(color===undefined)throw Error('Unknown library material '+mat);
   const points=Array.from({length:pos.getCount()},(_,i)=>new Vector3().fromArray(pos.getElement(i,[])).applyMatrix4(matrix));
   if(mat==='Library gold signage')for(const point of points){
    point.x+=3.06;
    point.z+=.094;
   }
   for(let i=0;i<ix.getCount();i+=3){
    const tri=[0,1,2].map(j=>points[ix.getScalar(i+j)]);
    if(tri.every(v=>v.x>.1&&v.x<16.65)&&group!=='paving')continue;
    face(group,color,...tri);
   }
  }
 }
 const block=(x,y,z,w,h,d,color)=>box('joinery',color,f,x,y,z,w,h,d);
 // Narrower side lights above masonry sills. Only the central double leaf
 // reaches the landing. The transom and upper windows follow the same rhythm.
 for(const s of [-1,1]){
  box('56',brick,f,8.3+s*6.15,5.85,-8.33,2.01,10.7,.74);
  box('56',brick,f,8.3+s*2.24,5.85,-8.33,.76,10.7,.74);
  box('56',brick,f,8.3+s*3.88,.84,-8.38,2.54,1.36,.64);
  block(8.3+s*3.88,1.51,-8.15,2.56,.14,.51,cream);
  block(8.3+s*2.24,3.28,-7.87,.21,.42,.23,steel);
  block(8.3+s*2.24,3.28,-7.74,.14,.25,.05,cream);
 }
 for(const s of [-1,0,1]){
  const x=8.3+s*3.88,w=s?2.49:3.7;
  block(x,4.98,-8.39,w,1.47,.33,cream);
  block(x,4.16,-8.14,w,.155,1.15,cream);
  block(x,5.67,-8.15,w,.11,.51,cream);
  for(const [lo,hi] of [[s?1.58:.69,4.03],[5.71,10.22]]){
   const h=hi-lo,y=(lo+hi)/2,door=!s&&lo<2;
   box('glass',door?0x233432:0x48605d,f,x,y,-8.44,w,h,.096);
   const count=door?2:s?3:4;
   for(let j=0;j<=count;j++)block(x+(w-.083)*(j/count-.5),y,-8.31,.089,h,.16,door?bronze:steel);
   for(const dy of [.04,h-.04,h*.75])block(x,lo+dy,-8.29,w,.091,.18,door?bronze:steel);
  }
 }
 for(const x of [8.09,8.51])box('handles',0xb48841,f,x,1.86,-8.13,.055,.58,.16);
}
