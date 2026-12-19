export type Language = 'en' | 'zh';
const storage = 'FudanCampus.language';
export function resolveLanguage(query: string | null, saved: string | null, browser: string): Language {
  for (const code of [query, saved]) if (code === 'zh' || code === 'en') return code;
  return /^en(-|$)/i.test(browser) ? 'en' : 'zh';
}

const listeners = new Set<() => void>();
let current: Language = 'zh';
function apply(code: Language, remember: boolean) {
  current = code;
  document.documentElement.lang = code === 'zh' ? 'zh-CN' : 'en';
  if (remember) {
    try { localStorage.setItem(storage, code); } catch { /* URL still works with storage disabled. */ }
  }
  listeners.forEach(callback => callback());
}

if (typeof window !== 'undefined') {
  const query = new URLSearchParams(location.search).get('lang');
  let saved: string | null = null;
  try { saved = localStorage.getItem(storage); } catch { /* Private browsing */ }
  apply(resolveLanguage(query, saved, navigator.language), query === 'en' || query === 'zh');
}
export const language = () => current;
export const say = (zh: string, en: string) => current === 'en' ? en : zh;
export function onLanguage(callback: () => void) {
  listeners.add(callback);
  return () => { listeners.delete(callback); };
}
export function switchLanguage() {
  const next = current === 'zh' ? 'en' : 'zh';
  const url = new URL(location.href);
  url.searchParams.set('lang', next);
  history.replaceState(history.state, '', url);
  apply(next, true);
}
export function link(href: string) {
  let [path, anchor] = href.split('#');
  if (current === 'en' && /(?:model-credits|technical-report|elevation-research-report)\.html$/.test(path)) {
    path = path.replace(/\.html$/, '-en.html');
  }
  return path + (path.includes('?') ? '&' : '?') + 'lang=' + current + (anchor ? '#' + anchor : '');
}
