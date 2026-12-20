import {link, onLanguage, say, switchLanguage} from '../lib/locale';

const button = document.querySelector<HTMLButtonElement>('.language-switch')!;
const links = Array.from(document.querySelectorAll<HTMLAnchorElement>('[data-campus]'),
  anchor => ({anchor, href: anchor.getAttribute('href')!}));
const attributes = Array.from(document.querySelectorAll<HTMLElement>('[data-zh]'), node => {
  const attr = node instanceof HTMLImageElement ? 'alt' : 'aria-label';
  return {node, attr, en:node.getAttribute(attr)!};
});
function localize() {
  button.textContent = say('English','中文');
  button.lang = say('en','zh-CN');
  document.title = say('日月之间 · 复旦校园电影制作手记','Between Sun and Moon · Rendering Fudan University');
  document.querySelector<HTMLMetaElement>('meta[name="description"]')!.content = say(
    '从复旦校园地图到两部短片。对照建模过程与同帧修订，分轨试听《日月之间》，按镜头回看成片。',
    'From a campus map to two films. Explore the models, compare matching frames and listen to the score and sound effects for Between Sun and Moon.'
  );
  links.forEach(({anchor, href}) => {anchor.href = link(href);});
  attributes.forEach(({node, attr, en}) => node.setAttribute(attr,say(node.dataset.zh!,en)));
}

button.addEventListener('click', () => {
  // Retain the current spread as paragraphs reflow in the other language.
  const blocks = document.querySelectorAll<HTMLElement>('article section > *, #contents, footer');
  const block = Array.from(blocks).find(el => el.getBoundingClientRect().bottom > 95);
  const top = block?.getBoundingClientRect().top;
  switchLanguage();
  if (block && top !== undefined && top < innerHeight) {
    window.scrollBy(0, block.getBoundingClientRect().top - top);
  }
});
onLanguage(localize);
localize();

for (const slider of document.querySelectorAll<HTMLInputElement>('.comparison input')) {
  const reveal = () => slider.parentElement!.style.setProperty('--reveal', slider.value+'%');
  slider.addEventListener('input', reveal);
  reveal();
}

const videos = document.querySelectorAll('video');
for (const player of videos) {
  player.addEventListener('play', () => {
    for (const other of videos) if (other !== player) other.pause();
  });
}

function play(player: HTMLVideoElement) {
  player.play().catch(error => {
    // A new selection can interrupt the preceding request before it starts.
    if (error.name !== 'AbortError') player.focus();
  });
}

// The three clips have identical picture and timebase. Only the selected mix loads.
const sound = document.querySelector<HTMLVideoElement>('.soundstage video')!;
const tracks: Record<string, string> = {
  mix: sound.src,
  score: new URL('./clips/score.mp4', import.meta.url).href,
  foley: new URL('./clips/foley.mp4', import.meta.url).href
};
const choices = document.querySelectorAll<HTMLButtonElement>('[data-track]');
for (const choice of choices) {
  choice.addEventListener('click', () => {
    const source = tracks[choice.dataset.track!];
    if (source !== sound.src) {
      const position = sound.ended ? 0 : sound.currentTime;
      sound.src = source;
      sound.currentTime = position;
      for (const item of choices) item.setAttribute('aria-pressed', String(item === choice));
    }
    play(sound);
  });
}

const film = document.querySelector<HTMLVideoElement>('#film')!;
film.src = '../between-sun-and-moon.mp4?v=guanghua-dusk';
const cues = document.querySelectorAll<HTMLButtonElement>('[data-frame]');
for (const cue of cues) {
  cue.addEventListener('click', () => {
    film.currentTime = (Number(cue.dataset.frame) - 1) / 24;
    play(film);
    film.scrollIntoView({block:'nearest'});
  });
}
film.addEventListener('timeupdate', () => {
  const frame = 1 + Math.round(film.currentTime * 24);
  let active = cues[0];
  for (const cue of cues) if (Number(cue.dataset.frame) <= frame) active = cue;
  const prev = document.querySelector('.cues [aria-current]');
  if (prev !== active) {
    prev?.removeAttribute('aria-current');
    active.setAttribute('aria-current', 'true');
  }
});
