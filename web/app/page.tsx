'use client';
import {lazy, Suspense, useEffect, useState, useSyncExternalStore} from 'react';
import {language, link, onLanguage, say} from '../lib/locale';
import {ui} from '../lib/copy';
import CampusFilm from './CampusFilm';
import LanguageSwitch from './LanguageSwitch';

const CampusScene=lazy(() => import('./campus-scene'));
const stops = ['光华楼','东花园春樱','复旦校门','曦园','第三教学楼','理科图书馆','邯郸全景'];
export default function Home(){
  const [exploring,setExploring] = useState<boolean|null>(null);
  const lang = useSyncExternalStore(onLanguage, language, () => 'zh');
  useEffect(()=>{
    const params = new URLSearchParams(location.search);
    setExploring(['map','walk','view','vr','perf'].some(key=>params.has(key)));
  },[]);
  useEffect(()=>{
    document.title = say('复旦大学 · 邯郸校区｜三维校园漫游','Fudan University · Handan Campus in 3D');
    document.querySelector('meta[name="description"]')?.setAttribute('content',say(
      '从复旦大学邯郸校区的正门走到光华楼。浏览校园地图、实时巡游，观看短片《日月之间》或阅读制作手记。',
      'Explore Fudan University’s Handan campus on foot, by map or on a real-time 3D tour. Watch Between Sun and Moon and see how we made the film.'
    ));
  },[lang]);
  if(exploring===null)return null;
  if(exploring)return <Suspense fallback={<p role="status">{ui('正在载入校园…')}</p>}><CampusScene/></Suspense>;
  return <main className="campus-entry">
    <img className="entry-photo" src="./campus-gate.webp" srcSet="./campus-gate-small.webp 720w, ./campus-gate.webp 1800w" sizes="100vw" alt={say('复旦大学邯郸校区校门实景','Photograph of the Handan campus gate at Fudan University')} fetchPriority="high"/>
    <div className="entry-content">
      <div className="entry-top"><div className="entry-campus">{say('复旦大学 · 邯郸校区','Fudan University · Handan Campus')}</div><LanguageSwitch/></div>
      <h1>{say('校园漫游','Campus Tour')}</h1>
      <p>{say('跟随镜头穿过光华楼、东花园春樱、复旦校门与曦园。途中可以随时接过镜头，环顾四周，或落地步行。','Follow the camera past the twin towers, cherry blossoms and garden paths. Take control at any point to look around or continue on foot.')}</p>
      <CampusFilm/>
      <ol className="entry-stops" aria-label={say('电影巡游七景','Seven stops on the tour')}>{stops.map(n=><li key={n}>{ui(n)}</li>)}</ol>
      <div className="entry-links">
        <a href={link('./cinematic/')}>{say('观看实时电影巡游','Start the live tour')} <span aria-hidden="true">→</span></a>
        <a href={link('?walk')}>{say('开始步行漫游','Walk the campus')}</a>
        <a href={link('?view=yanyuan-gate')}>{say('走进燕园','Enter Yan Garden')}</a>
        <a href={link('?map')}>{ui('校园地图')}</a>
        <a href={link('?view=overview')}>{say('校园鸟瞰','Aerial view')}</a>
        <a href={link('?view=wenke')}>{ui('邯郸路南侧')}</a>
        <a href={link('?view=zhengda')}>{say('南区体育场馆','South Campus sports')}</a>
        <a href={link('?vr=stereo&landmark=27&perf=1')}>{ui('WebVR 体验')}</a>
      </div>
      <a className="film-link" href={link('./making-of/')}>
        <svg viewBox="0 0 48 36" aria-hidden="true"><path fill="#fa8067" d="M1 10 47 1 16 18Z"/><path fill="#b1312b" d="m16 18 31-17-25 22-6 11Z"/><path fill="#ef5140" d="M47 1 34 32 20 21Z"/></svg>
        <span>{say('《日月之间》 · 校园电影制作手记','Between Sun and Moon · Making the film')}</span><b aria-hidden="true">↗</b>
      </a>
      <p className="entry-contributor">{say('第一教学楼与综合办公楼 · 郑德泓 · 计算机拔尖人才实验班 ｜ 光华楼、相辉堂、子彬院精修与 WebVR','Teaching Building 1 and Administration Building by Zheng Dehong, Computer Science Honors Program. Includes WebVR and detailed models of Guanghua, Xianghui and Zibin.')} · <a style={{color:'inherit'}} href={link('./model-credits.html#thanks')}>{say('致谢','Credits')}</a></p>
    </div>
  </main>;
}
