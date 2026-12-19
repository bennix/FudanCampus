import LanguageSwitch from './LanguageSwitch';
import {ui} from '../lib/copy';
import {link, say} from '../lib/locale';
import {useEffect,useRef,useState,type PointerEvent} from 'react';
import './campus-map.css';

export type Place={id:string;name:string;x:number;z:number};
export type Location={x:number;z:number;angle:number;places:Place[]};
type Point=[number,number];
// Internal IDs disambiguate repeated index numbers and separate campus zones.
export function mapNumber(id:string){
 if(['27G','GA','RW','RE','80B','85W'].includes(id))return '';
 return id.match(/^([0-9]+)[A-Z]?$/)?.[1]??'';
}
type Plan=Record<'land'|'roads'|'water'|'buildings'|'green',Point[][][]>&{context:Point[][];buildingIds:(string|null)[];sundial?:{water:Point[][]};libraryEntry?:{landing:Point[];stairs:Point[][];ramps:Point[][]}};
const categories={
 地标:(p:Place)=>['74','75','5','7','27','27G','57','29','43','49','54','65','17','59','S07','3','55','56','41','58','39','48','H01','5E','SD','19','20'].includes(p.id),
 全部:()=>true,
 本部:(p:Place)=>p.x<=280&&p.z>=-340&&p.z<=15,
 教学楼:(p:Place)=>/教学楼|图书馆|物理楼|化学楼|文科楼|科学楼|生物楼|学院|实验室|研究所|研究中心|材料|物理所|抹云楼/.test(p.name),
 宿舍:(p:Place)=>/宿舍|公寓|(?:南区(?:一期)?|北区)\d+号楼/.test(p.name),
 南区:(p:Place)=>p.z>15,
 北区:(p:Place)=>p.z< -340,
 园景:(p:Place)=>/园|国旗坪|草坪|日晷/.test(p.name),
 街景:(p:Place)=>/门|书局|礼品|邮局|食堂|银行|大道|日月|停车场|宣传栏/.test(p.name),
 东区:(p:Place)=>p.x>280,
 文体:(p:Place)=>/体育|球场|游泳|活动|艺术|相辉堂|校史馆|博物|书局/.test(p.name)
};
const overview={x:-25,z:-62,zoom:1};
const path=(paths:Point[][][])=>paths.map(poly=>poly.map(r=>'M'+r.join('L')+'Z').join('')).join('');
const visitedKey='fudan-campus-visits';
export function visitedPlaces():Set<string>{
 try{return new Set(JSON.parse(localStorage.getItem(visitedKey)??'[]'));}catch{return new Set();}
}
export function markVisit(ids:Set<string>,id:string){
 if(ids.has(id))return;
 ids.add(id);
 try{localStorage.setItem(visitedKey,JSON.stringify([...ids]));}catch{/* Private mode */}
}

export default function CampusMap({location:here,go,close}:{location:Location;go:(x:number,z:number,id?:string,view?:string)=>void;close:()=>void}){
 const dialog=useRef<HTMLDialogElement>(null),svg=useRef<SVGSVGElement>(null);
 const [layers,setLayers]=useState<{context:string;land:string;green:string;water:string;basins:string;roads:string;entry:string;stairs:string;roofs:{d:string;id?:string}[]}>();
 const [category,setCategory]=useState<keyof typeof categories>('地标');
 const [view,setView]=useState(overview);
 const [visited]=useState(visitedPlaces);
 const [notice,setNotice]=useState('');
 const [scale,setScale]=useState(.5);
 const points=useRef(new Map<number,Point>()),dragged=useRef(false);
 const places=here.places.filter(categories[category]);
 const jump=(p:Place)=>go(p.x,p.z,p.id);
 useEffect(()=>{
  const ctrl=new AbortController();
  const modal=dialog.current!;
  modal.showModal();
  const observer=new ResizeObserver(([{contentRect:rect}])=>{
   if(rect.width&&rect.height)setScale(Math.min(rect.width/1240,rect.height/1320));
  });
  observer.observe(svg.current!);
  fetch('./campus-plan.json',{signal:ctrl.signal}).then(r=>r.json() as Promise<Plan>).then((data:Plan)=>{
   const entry=data.libraryEntry;
   setLayers({
    basins:path((data.sundial?.water??[]).map(r=>[r])),
    entry:entry?path([[entry.landing],...entry.ramps.map(r=>[r]),[[...entry.stairs.map(r=>r[0]),...entry.stairs.map(r=>r[1]).reverse()]]]):'',
    stairs:entry?.stairs.map(r=>'M'+r.join('L')).join('')??'',
    context:data.context.map(r=>'M'+r.join('L')).join(''),land:path(data.land),green:path(data.green),water:path(data.water??[]),roads:path(data.roads),roofs:data.buildings.map((poly,i)=>({d:path([poly]),id:data.buildingIds?.[i]??undefined}))});
  }).catch(()=>{if(!ctrl.signal.aborted)setNotice('地图暂不可用，仍可按建筑前往。');});
  return ()=>{observer.disconnect();ctrl.abort();modal.close();};
 },[]);
 function zoom(ratio:number,x=view.x,z=view.z){
  setView(v=>{
   const zoom=Math.min(16,Math.max(1,v.zoom*ratio));
   return zoom===1?overview:{x:x+(v.x-x)*v.zoom/zoom,z:z+(v.z-z)*v.zoom/zoom,zoom};
  });
 }
 function world(x:number,y:number){
  return new DOMPoint(x,y).matrixTransform(svg.current!.getScreenCTM()!.inverse());
 }
 function move(e:PointerEvent<SVGSVGElement>){
  const prev=points.current.get(e.pointerId);
  if(!prev)return;
  const {clientX:x,clientY:y}=e;
  if(!dragged.current&&Math.hypot(x-prev[0],y-prev[1])<5)return;
  dragged.current=true;
  points.current.set(e.pointerId,[x,y]);
  const other=[...points.current].find(([id])=>id!==e.pointerId)?.[1];
  if(other){
   const mid=world((x+other[0])/2,(y+other[1])/2);
   zoom(Math.hypot(x-other[0],y-other[1])/Math.max(1,Math.hypot(prev[0]-other[0],prev[1]-other[1])),mid.x,mid.y);
  }else{
   const a=world(...prev),b=world(x,y);
   setView(v=>({...v,x:Math.max(-560,Math.min(510,v.x+a.x-b.x)),z:Math.max(-670,Math.min(550,v.z+a.y-b.y))}));
  }
 }
 function pick(e:PointerEvent<SVGSVGElement>){
  points.current.delete(e.pointerId);
  if(dragged.current)return;
  const target=document.elementFromPoint(e.clientX,e.clientY);
  const id=target?.closest('[data-place]')?.getAttribute('data-place');
  const p=here.places.find(place=>place.id===id);
  if(p){go(p.x,p.z,p.id,target?.closest('[data-view]')?.getAttribute('data-view')??undefined);return;}
  const pos=world(e.clientX,e.clientY);
  if(!target?.closest('[data-campus]')){setNotice('请选择校区范围内的位置。');return;}
  const distance=(p:Place)=>Math.hypot(p.x-pos.x,p.z-pos.y);
  const nearby=here.places.filter(p=>distance(p)<7).sort((a,b)=>distance(a)-distance(b))[0];
  if(nearby)jump(nearby);
  else go(pos.x,pos.y);
 }
 const w=1240/view.zoom,h=1320/view.zoom;
 const px=scale*view.zoom;
 const metres=[200,100,50,25,10,5].find(n=>n*px<=120)??5;
 const r=Math.min(19,(places.length>50&&view.zoom<3?3.6:6.4)/scale)/view.zoom;
 const font=Math.max(r*2,11/px);
 const names=places.map(p=>({x:p.x,z:p.z,width:r*2,height:r*2}));
 names.push({x:here.x,z:here.z,width:r*2.5,height:r*3});
 const textOffset=(p:Place)=>{
  const width=Array.from(ui(p.name)).reduce((n,ch)=>n+(ch.charCodeAt(0)>255?1:.62),0)*font;
  if(Math.abs(p.x-view.x)+width/2+font*.4>w/2)return;
  // Leave room for the location arrow when it sits on top of a landmark.
  const gap=Math.hypot(p.x-here.x,p.z-here.z)<r*2 ? 2*r+font : r+font*.82;
  for(const dz of [-gap,gap]){
   const z=p.z+dz;
   if(names.some(b=>Math.abs(p.x-b.x)<(width+b.width)/2+font*.55&&Math.abs(z-b.z)<(font+b.height)/2+font*.24))continue;
   names.push({x:p.x,z,width,height:font});
   return dz;
  }
 };
 const title=(p:Place)=>mapNumber(p.id)?mapNumber(p.id)+' · '+ui(p.name):ui(p.name);
 return <dialog ref={dialog} className="campus-map" aria-labelledby="map-title" onCancel={close}>
  <LanguageSwitch/><button className="map-close" onClick={close} aria-label={ui('关闭校园地图')}>×</button>
  <div className="map-menu">
   <h2 id="map-title">{ui('邯郸校区')}</h2>
   <p>{ui('拖动或缩放地图，点校内任意位置前往。')}</p>
   <div className="map-tools">
    <button onClick={()=>zoom(1.6)} aria-label={ui('放大地图')}>＋</button><button onClick={()=>zoom(.625)} aria-label={ui('缩小地图')}>−</button>
    <button onClick={()=>setView(overview)}>{ui('全校')}</button>
    <button onClick={()=>setView({x:here.x,z:here.z,zoom:4})}>{ui('我的位置')}</button>
   </div>
   <div className="map-tabs">{(Object.keys(categories) as (keyof typeof categories)[]).map(k=><button key={k} aria-pressed={category===k} onClick={()=>setCategory(k)}>{ui(k)}</button>)}</div>
   <select aria-label={ui('按建筑前往')} value="" onChange={e=>jump(here.places.find(p=>p.id===e.target.value)!)}>
    <option value="" disabled>{say(`按建筑前往 · 全校 ${here.places.length} 处`,`Find a place · ${here.places.length} locations`)}</option>
    {here.places.map(p=><option key={p.id} value={p.id}>{title(p)}</option>)}
    <option disabled>{ui('97 · 宣传文化干部培训中心（原图位置待核）')}</option>
   </select>
   <div className="map-list">{places.map(p=><button key={p.id} className={visited.has(p.id)?'done':''} onClick={()=>jump(p)}>{visited.has(p.id)?'✓ ':''}{ui(p.name)} ↗</button>)}</div>
   <small role="status">{ui(notice)||ui('放大可见更多楼名。金色为待打卡地点，绿色为已到访。')}</small>
  </div>
  <div className="map-pane">
   <svg ref={svg} viewBox={[view.x-w/2,view.z-h/2,w,h].join(' ')} aria-label={ui('校园平面图')}
    onWheel={e=>{const p=world(e.clientX,e.clientY);zoom(Math.exp(-e.deltaY*.002),p.x,p.y);}}
    onPointerDown={e=>{svg.current!.setPointerCapture(e.pointerId);points.current.set(e.pointerId,[e.clientX,e.clientY]);dragged.current=points.current.size>1;}}
    onPointerMove={move} onPointerUp={pick} onPointerCancel={e=>points.current.delete(e.pointerId)}>
    {layers&&<path d={layers.context} stroke="#c6d5da" strokeWidth={4} fill="none" pointerEvents="none"/>}
    <g data-campus="" fillRule="evenodd" strokeLinejoin="round">
     {layers&&<>
      <path d={layers.land} fill="#fdf8e8" stroke="#938b70" strokeWidth="1.5"/>
      <path d={layers.green} fill="#accc92"/>
      <path d={layers.water} fill="#74aeaa" data-place="49"/>
      <path d={layers.roads} fill="#d6c8b7"/>
      <path d={layers.basins} data-place="SD" fill="#74aeaa" stroke="#9b9484" strokeWidth=".32" style={{cursor:'pointer'}}><title>{ui('日晷与双池')}</title></path>
      {layers.entry&&<g data-place="56" data-view="library-entry" stroke="#847d70" style={{cursor:'pointer'}}>
       <title>{ui('理科图书馆 · 台阶与坡道')}</title>
       <path d={layers.entry} fill="#f6efdd" strokeWidth=".24"/>
       <path d={layers.stairs} fill="none" strokeWidth=".15"/>
      </g>}
      <g fill="#a5bed6" stroke="#667d96" strokeWidth=".75">
       {layers.roofs.map(({d,id},i)=><path key={i} data-place={id} d={d}/>)}
      </g>
     </>}
    </g>
    {places.map(p=>{
     const offset=textOffset(p);
     return <g key={p.id} data-place={p.id} transform={`translate(${p.x},${p.z})`} style={{cursor:'pointer'}}>
      <title>{title(p)}</title>
      <circle r={r} fill={visited.has(p.id)?'#137967':'#ef9519'} stroke="white" strokeWidth={r*.24}/>
      {offset!==undefined&&<text y={offset} dominantBaseline="central" textAnchor="middle" fontSize={font} fontWeight="700" fill="#17354b" stroke="white" strokeWidth={r*.47} paintOrder="stroke">{ui(p.name)}</text>}
     </g>;
    })}
    <path d="M0 -22L16 16L0 10L-16 16Z" transform={`translate(${here.x} ${here.z}) rotate(${here.angle}) scale(${r/13})`} stroke="white" strokeWidth={3} fill="#245bd5" pointerEvents="none"/>
   </svg>
   <strong>▲ N</strong>
   <span className="map-scale" style={{width:metres*px}} title={ui('按场景距离估算')}>{say('约 ', '≈ ')}{metres} m</span>
   <a href={link("./model-credits.html")} target="_blank" rel="noreferrer">{ui('© OpenStreetMap 贡献者 · 致谢')}</a>
  </div>
 </dialog>;
}
