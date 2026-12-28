'use strict';

(function () {
  const STORAGE_KEY = 'clan-chest-ui-lang';
  const LOCALES = window.CLAN_CHEST_LOCALES || {};
  let currentLang = 'en';

  function localeStrings(lang) {
    const locale = LOCALES[lang];
    return locale && locale.strings ? locale.strings : {};
  }

  function t(key, vars) {
    const current = localeStrings(currentLang);
    const fallback = localeStrings('en');
    let text = current[key];
    if (text === undefined) text = fallback[key];
    if (text === undefined) return key;
    if (vars) {
      text = text.replace(/\{(\w+)\}/g, (match, name) => (
        Object.prototype.hasOwnProperty.call(vars, name) ? String(vars[name]) : match
      ));
    }
    return text;
  }

  function defaultLanguage() {
    const preferred = window.CLAN_CHEST_INDEX_DEFAULT_LANG || 'en';
    if (LOCALES[preferred]) return preferred;
    if (LOCALES.en) return 'en';
    return Object.keys(LOCALES)[0] || 'en';
  }

  function savedLanguage() {
    try {
      return localStorage.getItem(STORAGE_KEY) || '';
    } catch (err) {
      return '';
    }
  }

  function urlLanguage() {
    return new URLSearchParams(window.location.search).get('lang') || '';
  }

  function chooseInitial() {
    for (const code of [urlLanguage(), savedLanguage(), defaultLanguage()]) {
      if (code && LOCALES[code]) return code;
    }
    return defaultLanguage();
  }

  function fillLanguageSelect() {
    const select = document.getElementById('ui-language');
    if (!select) return;
    select.replaceChildren();
    for (const code of Object.keys(LOCALES)) {
      const option = document.createElement('option');
      option.value = code;
      option.textContent = LOCALES[code].name || code;
      select.appendChild(option);
    }
    select.value = currentLang;
  }

  function applyLanguage() {
    document.documentElement.lang = currentLang;
    const select = document.getElementById('ui-language');
    if (select) select.value = currentLang;

    const title = localeStrings(currentLang).site_title
      || localeStrings('en').site_title
      || window.CLAN_CHEST_SITE_TITLE
      || document.title;
    if (title) {
      document.title = title;
      const heading = document.getElementById('site-title');
      if (heading) heading.textContent = title;
    }

    document.querySelectorAll('[data-i18n]').forEach((node) => {
      node.textContent = t(node.dataset.i18n, node.dataset);
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach((node) => {
      node.placeholder = t(node.dataset.i18nPlaceholder);
    });
    document.querySelectorAll('[data-i18n-aria-label]').forEach((node) => {
      node.setAttribute('aria-label', t(node.dataset.i18nAriaLabel));
    });
    document.querySelectorAll('[data-i18n-title]').forEach((node) => {
      node.title = t(node.dataset.i18nTitle, node.dataset);
    });
  }

  function setLanguage(lang) {
    if (!LOCALES[lang]) return;
    currentLang = lang;
    try {
      localStorage.setItem(STORAGE_KEY, lang);
    } catch (err) {
      // Local storage may be unavailable; the switch still works.
    }
    try {
      const url = new URL(window.location.href);
      url.searchParams.set('lang', lang);
      window.history.replaceState(null, '', url);
    } catch (err) {
      // Some file:// contexts do not allow history updates.
    }
    applyLanguage();
  }

  currentLang = chooseInitial();
  fillLanguageSelect();
  applyLanguage();

  const languageSelect = document.getElementById('ui-language');
  if (languageSelect) {
    languageSelect.addEventListener('change', () => setLanguage(languageSelect.value));
  }
})();
