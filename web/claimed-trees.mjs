// The two buildings and the grass strips run diagonally through the local
// 46/51 survey. q is the transverse coordinate, increasing towards 51.
// Refit the six trees in the two rows before thinning any leaf cards.
// Limit enlarged far-tier leaf cards to the same window setback as the
// branch tips. The low hedge remains flush with the foundation.
export function clearWindows(p){
 const q=p[2]+.209*p[0];
 if(p[1]>1&&q>5&&q<26)p[2]+=Math.max(9.24,Math.min(22.38,q))-q;
 return p;
}

export function spaceFrontageTrees(doc){
 for(const n of doc.getRoot().listNodes()){
  const leaves=n.getName().includes('周边Tree叶片');
  if(!leaves&&!n.getName().includes('周边树干'))continue;
  for(const primitive of n.getMesh().listPrimitives()){
   const pos=primitive.getAttribute('POSITION'),p=[];
   for(let i=0;i<pos.getCount();i++){
    const [x,y,z]=pos.getElement(i,p),q=z+.209*x;
    if(q<5||q>26||leaves&&y<1)continue; // keep low clipped hedges
    const front=q<14.55;
    const root=front?(x< -13?9.525:x<4?9.51:9.85):(x< -13?20.29:x<4?19.995:19.67);
    const target=front?10.45:18.36;
    // Keep the trunk round at ground level. Prune across the street only,
    // preserving height and the spread parallel to the windows.
    const width=1-Math.min(1,Math.max(0,(y-1.5)/3))*(front?.54:.45);
    pos.setElement(i,clearWindows([x,y,z+target-root+(width-1)*(q-root)]));
   }
  }
 }
}
