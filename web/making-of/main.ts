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
  links.forEach(({anchor, href}) => {anchor.href = link(href);});
  attributes.forEach(({node, attr, en}) => node.setAttribute(attr,say(node.dataset.zh!,en)));
}
button.addEventListener('click', switchLanguage);
onLanguage(localize);
localize();

const slider = document.querySelector<HTMLInputElement>('input[type=range]')!;
slider.oninput = () => slider.parentElement!.style.setProperty('--reveal', slider.value+'%');
