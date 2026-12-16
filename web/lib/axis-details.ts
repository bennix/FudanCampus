import * as THREE from 'three';

// One transparent atlas for the dial, dedication and four separate letters
// following the curve of the restaurant. No network request for either sign.
export function axisInscriptions(){
 const canvas=document.createElement('canvas');
 canvas.width=canvas.height=1024;
 const c=canvas.getContext('2d')!;
 c.textAlign='center';c.textBaseline='middle';
 const kai='"STKaiti","Kaiti SC","KaiTi","Songti SC",serif';
 c.save();
 c.translate(320,320);
 c.strokeStyle=c.fillStyle='#342f29';
 for(const r of [118,189,246,293,300]){
  c.lineWidth=r===300?2.5:1.6;
  c.beginPath();c.arc(0,0,r,0,2*Math.PI);c.stroke();
 }
 for(let i=0;i<96;i++){
  c.save();c.rotate(i*Math.PI/48);
  c.lineWidth=i%4?1.28:2.6;
  c.beginPath();c.moveTo(0,293);c.lineTo(0,i%4?248:237);c.stroke();
  c.restore();
 }
 for(let i=0;i<24;i++){
  c.save();c.rotate(i*Math.PI/12);
  c.font='bold 31px Georgia,serif';
  c.fillText(String(i%12||12),0,217);
  c.beginPath();c.moveTo(0,191);c.lineTo(0,198);c.stroke();
  if(i%2===0){
   c.font='bold 38px '+kai;c.fillText('午未申酉戌亥子丑寅卯辰巳'[i/2],0,154);
   c.rotate(Math.PI/12);
   c.beginPath();c.moveTo(0,118);c.lineTo(0,189);c.stroke();
  }
  c.restore();
 }
 c.restore();
 c.fillStyle=c.strokeStyle='#314739';
 c.font='bold 21px '+kai;
 c.fillText('复旦大学九十周年校庆纪念',832,42,351);
 c.fillText('农学院校友联谊会敬赠',875,297,242);
 c.fillText('一九九五年　五月',895,336,200);
 // Stone seal script in the two horizontal rows on the south face.
 const strokes=[
  'M16 75C-1 40 9 8 34 8S70 42 53 75M15 43H54M18 76H52',
  'M22 75C-3 51 4 6 34 6C58 6 68 34 53 63Q49 72 59 76M14 37Q29 35 37 52M22 21Q42 21 45 34',
  'M36 3V30M9 4Q8 22 25 26L10 12M60 3Q62 24 45 26L56 11M5 40Q36 13 66 40M14 77Q11 43 35 43Q58 43 48 61Q45 75 59 77M34 43V77',
  'M35 3V78M9 5Q8 19 26 21L15 9M59 5Q60 19 44 21L54 9M7 31Q18 23 26 33M43 33Q54 23 64 31M6 44H65M14 55Q23 65 27 50M44 50Q47 65 58 55M9 66H62',
  'M17 52C-1 22 12 4 34 4S68 26 52 52ZM14 30H55M4 68Q26 65 40 69T65 70',
  'M7 14Q18 4 22 13L7 24M19 26L6 42M18 34V76M28 15Q38 9 37 3M37 11H60M34 28Q34 17 45 17T56 28V40H34ZM35 29H54M39 43L28 57M36 50H57Q52 67 29 76M31 58Q43 73 64 75',
  'M17 52C-1 22 12 4 34 4S68 26 52 52ZM14 30H55M4 68Q26 65 40 69T65 70',
  'M28 7Q28 24 7 26M41 7Q46 25 65 26M9 36H61M7 48H63M37 36L22 57H51Q54 73 32 77'
 ];
 c.lineWidth=4.8;c.lineJoin=c.lineCap='round';
 for(const [i,d] of strokes.entries()){
  c.save();c.translate(669+85*(i%4),84+94*Math.floor(i/4));c.stroke(new Path2D(d));c.restore();
 }
 c.font='bold 166px '+kai;
 for(const [i,ch] of Array.from('旦苑餐厅').entries()){
  c.fillStyle='#632f29';c.fillText(ch,130+i*251,813);
  c.fillStyle='#c04132';c.fillText(ch,126+i*251,807);
 }
 const positions:number[]=[],uv:number[]=[];
 const quad=(x:number,y:number,z:number,w:number,h:number,u:number,v:number,a:number,b:number,tilt=0,yaw=0)=>{
  for(const [i,j] of [[0,0],[1,0],[1,1],[0,0],[1,1],[0,1]]){
   const dx=(i-.5)*w,dy=(j-.5)*h;
   positions.push(x+dx*Math.cos(yaw),y+dy*Math.cos(tilt),z-dy*Math.sin(tilt)+dx*Math.sin(yaw));
   uv.push((u+i*a)/1024,1-(v+(1-j)*b)/1024);
  }
 };
 const tilt=31.3*Math.PI/180;
 quad(-40,2.492+.063*Math.sin(tilt),-235.9+.063*Math.cos(tilt),1.035,1.035,0,0,640,640,tilt);
 quad(-40,1.221,-235.563,.625,.633,644,0,376,382);
 for(let i=0;i<4;i++){
  const x=(i-1.5)*3.4;
  quad(230.4+x,9.2,-267.9+2.07-.0177*x*x+.19,1.68,1.46,12+251*i,698,228,216,0,Math.atan(-.0354*x));
 }
 const geom=new THREE.BufferGeometry();
 geom.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
 geom.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
 const map=new THREE.CanvasTexture(canvas);map.colorSpace=THREE.SRGBColorSpace;
 const mesh=new THREE.Mesh(geom,new THREE.MeshBasicMaterial({map,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1}));
 mesh.name='Science court and Danyuan inscriptions';
 return mesh;
}
