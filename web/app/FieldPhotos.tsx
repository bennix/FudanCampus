import {ui} from '../lib/copy';
import {say} from '../lib/locale';
import { useEffect, useState } from 'react';

export default function FieldPhotos({expanded}:{expanded:boolean}) {
 const [visible,setVisible]=useState(expanded);
 useEffect(()=>{const close=(e:KeyboardEvent)=>{if(e.key==='Escape'){setBuilding(null);setVisible(false);}};window.addEventListener('keydown',close);return()=>window.removeEventListener('keydown',close);},[]);
 const [building, setBuilding] = useState<'46'|'51'|null>(null);
 if(!visible)return <button className="field-photos-reopen" onClick={()=>setVisible(true)}>{ui('建筑实拍')}</button>;
 return <section className="field-photos" aria-label={ui('建筑实拍参考')}>
  <button className="field-photos-close" aria-label={ui('关闭实拍窗体')} onClick={()=>{setBuilding(null);setVisible(false);}}>{ui('× 关闭')}</button>
  <button onClick={()=>setBuilding(building==='46'?null:'46')}>{ui('一教 · 实拍 7 张')}</button>{' '}
  <button onClick={()=>setBuilding(building==='51'?null:'51')}>{ui('综合楼 · 实拍 11 张')}</button>
  {building&&<div style={{maxHeight:'55vh',overflowY:'auto'}}>
   <p>{ui('郑德泓 · 计算机拔尖人才实验班')}<br/>{ui('从朝校门侧开始逆时针绕行，保留拍摄编号。')}</p>
   {Array.from({length:building==='46'?7:11},(_,i)=>i+1).map(n=><figure key={`${building}-${n}`} style={{margin:'12px 0'}}>
    <a href={`./field-photos/${building}/${n}.jpg`} target="_blank" rel="noreferrer"><img loading="lazy" src={`./field-photos/${building}/${n}.jpg`} alt={`${ui(building==='46'?'第一教学楼':'综合办公楼')}${say('实拍',' · photo')} ${n}`} style={{width:'100%',height:'auto'}}/></a>
    <figcaption>{ui('原图')} {n}{building==='51'&&n===6?ui('：邻楼第一教学楼与两楼间道路'):''}</figcaption>
   </figure>)}
  </div>}
 </section>;
}
