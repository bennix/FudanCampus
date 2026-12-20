'use client';
import {useEffect, useRef, useState} from 'react';
import {language, link, say} from '../lib/locale';
import LanguageSwitch from './LanguageSwitch';

const poster = new URL('../making-of/stills/yan-gate.webp', import.meta.url).href;
const source = './between-sun-and-moon.mp4?v=yan-garden-gate-light';

export default function CampusFilm() {
  const dialog = useRef<HTMLDialogElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const [started, setStarted] = useState(false);
  const [failed, setFailed] = useState(false);
  const title = say('日月之间', 'Between Sun and Moon');
  const watch = say('观看短片', 'Watch the film');

  useEffect(() => {
    function syncFilm() {
      const url = new URL(location.href);
      if (url.searchParams.has('film')) {
        dialog.current!.showModal();
        dialog.current!.querySelector<HTMLButtonElement>('.film-start')?.focus();
      } else dialog.current!.close();
      // Keep any language chosen during playback when returning to the tour.
      if (url.searchParams.has('lang') && url.searchParams.get('lang') !== language()) {
        url.searchParams.set('lang', language());
        history.replaceState(history.state, '', url);
      }
    }
    syncFilm();
    window.addEventListener('popstate', syncFilm);
    return () => window.removeEventListener('popstate', syncFilm);
  }, []);

  function play() {
    const player = video.current!;
    if (!player.src) player.src = source;
    setStarted(true);
    player.focus();
    player.play().catch(() => setStarted(false));
  }

  function close() {
    const player = video.current!;
    player.pause();
    player.removeAttribute('src');
    player.load();
    setStarted(false);
    setFailed(false);
    const url = new URL(location.href);
    if (!url.searchParams.has('film')) return;
    if (history.state?.fromCampus) history.back();
    else {
      url.searchParams.delete('film');
      history.replaceState(history.state, '', url);
    }
  }

  return <>
    <a className="film-preview" href={link('?film')} aria-haspopup="dialog" onClick={event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      history.pushState({fromCampus:true}, '', event.currentTarget.href);
      dialog.current!.showModal();
      play();
    }}>
      <span className="film-frame"><img src={poster} alt=""/><span className="film-play"/></span>
      <span><small>{watch}　·　01:08</small><strong>{title}</strong></span>
    </a>
    <dialog className="film-player" ref={dialog} aria-labelledby="film-title" onClose={close}
      onClick={event => {if (event.target === event.currentTarget) dialog.current!.close();}}>
      <div className="film-bar">
        <span id="film-title">{title}</span>
        <LanguageSwitch/>
        <button className="film-close" aria-label={say('关闭影片', 'Close film')} onClick={() => dialog.current!.close()}>×</button>
      </div>
      <div className="film-screen">
        <video ref={video} tabIndex={started ? 0 : -1} controls={started} playsInline preload="none" poster={poster} aria-label={title}
          onError={() => setFailed(true)}/>
        {failed ? <a className="film-fallback" href={source}>{say('打开 MP4 文件', 'Open the MP4 file')} ↗</a>
          : !started && <button type="button" className="film-start" aria-label={watch} onClick={play}><span className="film-play"/></button>}
      </div>
      <div className="film-bar">
        <span>01:08　·　35 MB</span>
        <a href={link('./making-of/')}>{say('制作手记', 'Making the film')} ↗</a>
      </div>
    </dialog>
  </>;
}
