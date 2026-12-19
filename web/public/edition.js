// Static references also work when opened directly, outside the React app.
(() => {
  const url = new URL(location.href);
  const pref = url.searchParams.get('lang');
  const key = 'FudanCampus.language';
  let saved;
  try { saved = localStorage.getItem(key); } catch {}
  const requested = pref === 'en' || pref === 'zh' ? pref : saved;
  const en = url.pathname.endsWith('-en.html');
  const file = url.pathname.split('/').pop().replace(/-en\.html$/, '.html');
  const route = english => {
    const next = new URL(url);
    next.pathname = next.pathname.replace(/[^/]+$/, english ? file.replace('.html', '-en.html') : file);
    next.searchParams.set('lang', english ? 'en' : 'zh');
    return next;
  };
  if (pref === 'en' || pref === 'zh') {
    try { localStorage.setItem(key, pref); } catch {}
  }
  if ((pref === 'zh' && en) || (!en && (requested === 'en' || (!requested && /^en(-|$)/i.test(navigator.language))))) {
    location.replace(route(!en));
    return;
  }
  document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.querySelector('[data-edition]');
    toggle.href = route(!en);
    toggle.addEventListener('click', () => { toggle.href = route(!en).href.split('#')[0] + location.hash; });
    for (const a of document.querySelectorAll('a[href^="./?view="],a[href="./"]')) {
      const next = new URL(a.href);
      next.searchParams.set('lang', en ? 'en' : 'zh');
      a.href = next.href;
    }
  });
})();
