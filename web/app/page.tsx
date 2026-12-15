'use client';
import {lazy,Suspense,useEffect,useState} from 'react';

const CampusScene=lazy(()=>import('./campus-scene'));
export default function Home(){
 const [exploring,setExploring]=useState<boolean|null>(null);
 useEffect(()=>{
   const params=new URLSearchParams(location.search);
   setExploring(params.has('map')||params.has('walk')||params.has('view')||params.has('vr')||params.has('perf'));
 },[]);
 if(exploring===null)return null;
 if(exploring)return <Suspense fallback={<p role="status">正在载入校园场景…</p>}><CampusScene/></Suspense>;
 return <main className="campus-entry">
   <img className="entry-photo" src="./campus-gate.webp" srcSet="./campus-gate-small.webp 720w, ./campus-gate.webp 1800w" sizes="100vw" alt="复旦大学邯郸校区校门实景" fetchPriority="high"/>
   <div className="entry-content"><div className="entry-campus">复旦大学 · 邯郸校区</div>
   <h1>校园漫游</h1><p>在实时渲染的三维校园中，跟随电影式镜头穿过光华楼、东花园春樱、复旦校门与曦园；也可随时接管镜头，自由观察或落地步行。</p>
   <ol className="entry-stops" aria-label="电影巡游七景">{['光华楼','东花园春樱','复旦校门','曦园','第三教学楼','理科图书馆','邯郸全景'].map(n=><li key={n}>{n}</li>)}</ol>
   <div className="entry-links"><a href="./cinematic/">观看实时电影巡游 <span aria-hidden="true">→</span></a><a href="?walk">开始步行漫游</a><a href="?map">校园地图</a><a href="?view=overview">校园鸟瞰</a><a href="?view=wenke">探索邯郸路南侧</a><a href="?view=zhengda">南区体育场馆</a><a href="?vr=stereo&landmark=27&perf=1">WebVR 体验</a></div><p className="entry-contributor">46 第一教学楼、51 综合办公楼 · 郑德泓 · 计算机拔尖人才实验班 ｜ 27 光华楼、29 相辉堂、43 子彬院精修与 WebVR ｜ <a style={{color:'inherit'}} href="./model-credits.html#thanks">致谢</a></p></div>
 </main>;
}
