import {say, switchLanguage} from '../lib/locale';

export default function LanguageSwitch() {
  return <button type="button" className="language-switch" onClick={switchLanguage}
    lang={say('en', 'zh-CN')} aria-label={say('Switch to English', '切换为中文')}>
    {say('English', '中文')}
  </button>;
}
