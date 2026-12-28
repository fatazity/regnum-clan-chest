'use strict';

/* ------------------------------------------------------------------ */
/* Constants                                                          */
/* ------------------------------------------------------------------ */

const DEFAULT_CAPTURE_URL = '../data/clan_chest_capture.json';
const SAMPLE_URL = '../data/sample_capture.json';
const AUTO_RELOAD_MS = 5000;
const UI_LANG_STORAGE_KEY = 'clan-chest-ui-lang';

const LOCALES = window.CLAN_CHEST_LOCALES || {};
let currentLang = 'en';

const QUALITY_NAMES = {
  13: 'Defective',
  14: 'Worn',
  15: 'Common',
  16: 'Superior',
  17: 'Enhanced',
  18: 'Great',
  19: 'Master',
  20: 'Artisan',
  21: 'Arcane',
  22: 'Unique',
};

const QUALITY_COLORS = {
  Defective: '#8b949e',
  Worn: '#8b949e',
  Common: '#c9d1d9',
  Enhanced: '#3fb950',
  Superior: '#58a6ff',
  Great: '#39c5cf',
  Master: '#bc8cff',
  Artisan: '#d29922',
  Arcane: '#a371f7',
  Unique: '#f85149',
  Legendary: '#ff8b3d',
};

const QUALITY_RANK = {
  Defective: 0,
  Worn: 1,
  Common: 2,
  Enhanced: 3,
  Superior: 4,
  Great: 5,
  Master: 6,
  Artisan: 7,
  Arcane: 8,
  Unique: 9,
  Legendary: 10,
};

const RARITY_NAMES = {
  1: 'Common',
  2: 'Special',
  3: 'Magical',
  4: 'Epic',
  5: 'Legendary',
  6: 'Unique',
};

const RARITY_COLORS = {
  Common: '#c9d1d9',
  Special: '#3fb950',
  Magical: '#58a6ff',
  Epic: '#bc8cff',
  Legendary: '#ff8b3d',
  Unique: '#f85149',
};

const RARITY_RANK = {
  Common: 0,
  Special: 1,
  Magical: 2,
  Epic: 3,
  Legendary: 4,
  Unique: 5,
};

const CLASS_NAMES = { 1: 'Warrior', 2: 'Archer', 3: 'Mage' };
const SUBCLASS_NAMES = {
  2002: 'Barbarian',
  2003: 'Knight',
  2004: 'Hunter',
  2005: 'Marksman',
  2007: 'Conjurer',
  2008: 'Warlock',
  2009: 'Assasin',
};

const KNOWN_CLASSES = ['Warrior', 'Archer', 'Mage'];
const KNOWN_SUBCLASSES = ['Barbarian', 'Knight', 'Hunter', 'Marksman', 'Conjurer', 'Warlock', 'Assasin'];

const SUBCLASS_TO_CLASS = {
  Barbarian: 'Warrior',
  Knight: 'Warrior',
  Hunter: 'Archer',
  Marksman: 'Archer',
  Conjurer: 'Mage',
  Warlock: 'Mage',
};

const SPEED_KEYS = {
  1: 'speed_1',
  2: 'speed_2',
  3: 'speed_3',
  4: 'speed_4',
  5: 'speed_5',
  6: 'speed_6',
  7: 'speed_7',
};

const MODIFIER_LABEL_OVERRIDES = {
  '2_9': 'normal_protection',
  '14_27': 'armor_set',
};

const HIDDEN_STAT_CATEGORIES = new Set([30, 31]);

/* ------------------------------------------------------------------ */
/* DOM                                                                */
/* ------------------------------------------------------------------ */

const el = (id) => document.getElementById(id);

const ui = {
  appTitle: el('app-title'),
  indexLink: el('index-link'),
  language: el('ui-language'),
  dataLangBadge: el('data-lang-badge'),
  footerNote: el('footer-note'),
  search: el('search'),
  category: el('category-filter'),
  quality: el('quality-filter'),
  rarity: el('rarity-filter'),
  material: el('material-filter'),
  levelMin: el('level-min'),
  levelMax: el('level-max'),
  className: el('class-filter'),
  subclassName: el('subclass-filter'),
  myLevel: el('my-level'),
  stat: el('stat-filter'),
  statMin: el('stat-min'),
  sort: el('sort-select'),
  clearFilters: el('clear-filters'),
  emptyClear: el('empty-clear'),
  fileInput: el('file-input'),
  reloadBtn: el('reload-btn'),
  sampleBtn: el('sample-btn'),
  autoReload: el('auto-reload'),
  dataSource: el('data-source'),
  dataMeta: el('data-meta'),
  banner: el('banner'),
  resultCount: el('result-count'),
  results: el('results'),
  empty: el('empty'),
  emptyTitle: document.querySelector('.empty-title'),
  emptySub: document.querySelector('.empty-sub'),
};

/* ------------------------------------------------------------------ */
/* State                                                              */
/* ------------------------------------------------------------------ */

const state = {
  rawItems: [],
  items: [],
  meta: {},
  sourceLabel: '',
  sourceType: 'none',
  sample: false,
  lastLoadedText: '',
};

let searchRenderTimer = null;
let autoReloadTimer = null;

/* ------------------------------------------------------------------ */
/* Small helpers                                                      */
/* ------------------------------------------------------------------ */

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  })[ch]);
}

function toArray(value) {
  if (Array.isArray(value)) return value;
  if (value && typeof value === 'object') return Object.values(value);
  return [];
}

function numOrNull(value) {
  if (value === null || value === undefined || value === '') return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

function cleanText(value) {
  if (value === null || value === undefined) return '';
  const s = String(value);
  return s.startsWith('[err]') ? '' : s;
}

function formatWeight(value) {
  const n = numOrNull(value);
  if (n === null) return '';
  return `${Number((n / 1000).toFixed(2))} kg`;
}

function uniqueStrings(values) {
  const seen = new Set();
  const out = [];
  for (const value of values) {
    if (value === null || value === undefined) continue;
    const s = String(value).trim();
    if (!s || seen.has(s)) continue;
    seen.add(s);
    out.push(s);
  }
  return out;
}

function formatDate(value) {
  if (!value) return '';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())} `
    + `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())} UTC`;
}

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

function defaultUiLanguage() {
  const preferred = window.CLAN_CHEST_DEFAULT_UI_LANG || window.CLAN_CHEST_LANG || 'en';
  if (LOCALES[preferred]) return preferred;
  if (LOCALES.en) return 'en';
  return Object.keys(LOCALES)[0] || 'en';
}

function urlLanguage() {
  return new URLSearchParams(window.location.search).get('lang') || '';
}

function savedUiLanguage() {
  try {
    return localStorage.getItem(UI_LANG_STORAGE_KEY) || '';
  } catch (err) {
    return '';
  }
}

function chooseInitialLanguage() {
  const candidates = [urlLanguage(), savedUiLanguage(), defaultUiLanguage()];
  for (const code of candidates) {
    if (code && LOCALES[code]) return code;
  }
  return defaultUiLanguage();
}

function fillLanguageSelect() {
  if (!ui.language) return;
  ui.language.replaceChildren();
  for (const code of Object.keys(LOCALES)) {
    const option = document.createElement('option');
    option.value = code;
    option.textContent = LOCALES[code].name || code;
    ui.language.appendChild(option);
  }
  ui.language.value = currentLang;
}

function applyLanguage() {
  document.documentElement.lang = currentLang;
  if (ui.language) ui.language.value = currentLang;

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
    node.title = t(node.dataset.i18nTitle);
  });

  const clan = window.CLAN_CHEST_CLAN || '';
  document.title = clan ? t('page_title_clan', { clan }) : t('page_title_default');
  if (ui.appTitle) {
    ui.appTitle.textContent = clan ? t('app_title_clan', { clan }) : t('app_title_default');
  }

  if (ui.footerNote) {
    if (window.CLAN_CHEST_STATIC) {
      ui.footerNote.textContent = clan
        ? t('static_footer_clan', { clan })
        : t('static_footer_default');
    } else {
      ui.footerNote.textContent = t('dev_footer');
    }
  }

  if (ui.dataLangBadge) {
    const dataLang = window.CLAN_CHEST_LANG || '';
    if (window.CLAN_CHEST_STATIC && dataLang) {
      ui.dataLangBadge.textContent = t('data_language_value', { lang: dataLang.toUpperCase() });
      ui.dataLangBadge.title = t('data_language_title');
      ui.dataLangBadge.hidden = false;
    } else {
      ui.dataLangBadge.textContent = '';
      ui.dataLangBadge.hidden = true;
    }
  }
}

function setLanguage(lang) {
  if (!LOCALES[lang]) return;
  currentLang = lang;
  try {
    localStorage.setItem(UI_LANG_STORAGE_KEY, lang);
  } catch (err) {
    // Local storage may be unavailable (private mode, file://); the switch still works.
  }
  try {
    const url = new URL(window.location.href);
    url.searchParams.set('lang', lang);
    window.history.replaceState(null, '', url);
  } catch (err) {
    // Some file:// contexts do not allow history updates.
  }
  applyLanguage();
  if (state.rawItems.length) {
    normalizeItems();
    rebuildFilterOptions();
  }
  updateStatus();
  render();
}

function initUiLanguage() {
  currentLang = chooseInitialLanguage();
  fillLanguageSelect();
  applyLanguage();
}

function setBanner(kind, text) {
  if (!text) {
    ui.banner.hidden = true;
    ui.banner.textContent = '';
    ui.banner.classList.remove('error');
    return;
  }
  ui.banner.hidden = false;
  ui.banner.textContent = text;
  ui.banner.classList.toggle('error', kind === 'error');
}

function collectValues(value, out, seen) {
  if (value === null || value === undefined) return;
  const t = typeof value;
  if (t === 'string') {
    if (!value.startsWith('[err]')) out.push(value);
    return;
  }
  if (t === 'number' || t === 'boolean') {
    out.push(String(value));
    return;
  }
  if (t !== 'object') return;
  if (seen.has(value)) return;
  seen.add(value);
  if (Array.isArray(value)) {
    for (const v of value) collectValues(v, out, seen);
  } else {
    for (const v of Object.values(value)) collectValues(v, out, seen);
  }
}

/* ------------------------------------------------------------------ */
/* Item normalization                                                 */
/* ------------------------------------------------------------------ */

function modifierLabel(m) {
  if (!m || typeof m !== 'object') return t('unknown_attribute');
  if (m.name) return String(m.name);
  if (m.label) return String(m.label);
  if (m.category !== undefined || m.type !== undefined) {
    const key = `${m.category ?? '?'}_${m.type ?? '?'}`;
    if (MODIFIER_LABEL_OVERRIDES[key]) return t(MODIFIER_LABEL_OVERRIDES[key]);
    return t('attribute_label', { key });
  }
  return t('unknown_attribute');
}

function modifierNumbers(m) {
  const fields = ['min', 'max', 'value', 'value_1', 'value_2', 'value_a', 'value_b', 'amount', 'percent'];
  const out = [];
  for (const field of fields) {
    const n = numOrNull(m[field]);
    if (n !== null) out.push(n);
  }
  return out;
}

function formatModifierValue(m) {
  const min = numOrNull(m.min);
  const max = numOrNull(m.max);
  if (min !== null && max !== null) return min === max ? `${min}` : `${min}–${max}`;
  if (min !== null) return `${min}`;
  if (max !== null) return `${max}`;

  for (const [a, b] of [['value_1', 'value_2'], ['value_a', 'value_b']]) {
    const va = numOrNull(m[a]);
    const vb = numOrNull(m[b]);
    if (va !== null && vb !== null) return va === vb ? `${va}` : `${va}–${vb}`;
    if (va !== null) return `${va}`;
    if (vb !== null) return `${vb}`;
  }

  for (const k of ['value', 'amount', 'percent']) {
    const v = m[k];
    if (typeof v === 'string' && v !== '') return v;
    const n = numOrNull(v);
    if (n !== null) return `${n}`;
  }
  for (const k of ['value_1', 'value_2', 'value_a', 'value_b']) {
    if (typeof m[k] === 'string' && m[k] !== '') return m[k];
  }
  return '';
}

function modifierScore(m) {
  const nums = modifierNumbers(m);
  return nums.length ? Math.max(...nums) : -Infinity;
}

function resolveItem(raw, index) {
  if (!raw || typeof raw !== 'object') return null;

  const item = { ...raw };

  item.modifiers = toArray(item.modifiers).filter((m) => m && typeof m === 'object');
  const kindModifier = item.modifiers.find((m) => Number(m.category) === 31) || null;
  item.rarity_id = numOrNull(item.rarity_id)
    ?? (kindModifier ? numOrNull(kindModifier.type) : null);
  item.rarity_name = cleanText(item.rarity_name)
    || (kindModifier ? cleanText(kindModifier.name) : '')
    || (item.rarity_id ? (RARITY_NAMES[item.rarity_id] || '') : '');

  item.required_classes = toArray(item.required_classes)
    .map((id) => numOrNull(id))
    .filter((id) => id !== null);

  let classNames = uniqueStrings(toArray(item.required_class_names).map((name) => cleanText(name)));
  if (!classNames.length) {
    classNames = uniqueStrings(item.required_classes.map((id) => CLASS_NAMES[id] || t('class_fallback', { id })));
  }
  item.required_class_names = classNames;

  item.quality = numOrNull(item.quality);
  let qualityName = cleanText(item.quality_name);
  if (!qualityName && item.quality !== null && item.quality >= 0) {
    qualityName = QUALITY_NAMES[item.quality] || t('quality_fallback', { id: item.quality });
  }
  item.quality_name = qualityName;

  item.material = numOrNull(item.material);
  let materialName = cleanText(item.material_name);
  if (!materialName && item.material !== null && item.material >= 0) {
    materialName = t('material_fallback', { id: item.material });
  }
  item.material_name = materialName;

  item.subcategory = numOrNull(item.subcategory);
  let subcategoryName = cleanText(item.subcategory_name);
  if (!subcategoryName && item.subcategory !== null && item.subcategory >= 0) {
    subcategoryName = t('subcategory_fallback', { id: item.subcategory });
  }
  item.subcategory_name = subcategoryName;

  item.required_subclass = numOrNull(item.required_subclass);
  const rawSubclass = cleanText(item.required_subclass_name);
  if (rawSubclass && !['NA', 'None', 'none'].includes(rawSubclass)) {
    item.required_subclass_name = String(rawSubclass);
  } else if (item.required_subclass && item.required_subclass > 0) {
    item.required_subclass_name = SUBCLASS_NAMES[item.required_subclass]
      || t('subclass_fallback', { id: item.required_subclass });
  } else {
    item.required_subclass_name = '';
  }

  item.name = cleanText(item.name)
    || cleanText(item.display_name)
    || t('item_fallback', { id: item.template_id ?? '?' });
  item.real_level = numOrNull(item.real_level)
    ?? numOrNull(item.item_real_level)
    ?? numOrNull(item.required_level)
    ?? 0;
  item.required_level = numOrNull(item.required_level) ?? 0;
  item.count = numOrNull(item.count) ?? 1;
  item.stackable = Boolean(item.stackable);
  item.requires_warmaster = Boolean(item.requires_warmaster);

  item.speed_name = '';
  const speed = numOrNull(item.speed);
  if (speed !== null && speed !== 0) {
    item.speed_name = SPEED_KEYS[speed]
      ? t(SPEED_KEYS[speed])
      : t('speed_fallback', { speed: item.speed });
  }

  item.stats = item.modifiers
    .filter((m) => !HIDDEN_STAT_CATEGORIES.has(Number(m.category)))
    .map((m) => ({
      label: modifierLabel(m),
      value: formatModifierValue(m),
      score: modifierScore(m),
    }));

  const searchParts = [];
  collectValues(raw, searchParts, new Set());
  searchParts.push(item.quality_name, item.material_name, item.subcategory_name);
  if (item.rarity_name) searchParts.push(item.rarity_name);
  if (item.speed_name) searchParts.push(item.speed_name);
  searchParts.push(...item.stats.map((s) => s.label));
  searchParts.push(...itemRequiredClasses(item));
  if (item.required_subclass_name) searchParts.push(item.required_subclass_name);
  item.searchText = searchParts.join(' ').toLowerCase();

  item._raw = raw;
  item._index = index;
  return item;
}

function itemRequiredClasses(item) {
  if (item.required_class_names.length) return item.required_class_names;
  if (item.required_subclass_name) {
    const implied = SUBCLASS_TO_CLASS[item.required_subclass_name];
    if (implied) return [implied];
  }
  return [];
}

function normalizeItems() {
  state.items = (state.rawItems || [])
    .map((raw, index) => resolveItem(raw, index))
    .filter(Boolean);
}

/* ------------------------------------------------------------------ */
/* Filter option building                                             */
/* ------------------------------------------------------------------ */

function fillSelect(select, values, placeholder, preferredValue) {
  const current = preferredValue !== undefined ? preferredValue : select.value;
  select.replaceChildren();

  const first = document.createElement('option');
  first.value = '';
  first.textContent = placeholder;
  select.appendChild(first);

  for (const value of values) {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = value;
    select.appendChild(option);
  }

  select.value = values.includes(current) ? current : '';
}

function rebuildFilterOptions() {
  const items = state.items;
  const prev = {
    category: ui.category.value,
    quality: ui.quality.value,
    rarity: ui.rarity.value,
    material: ui.material.value,
    className: ui.className.value,
    subclassName: ui.subclassName.value,
    stat: ui.stat.value,
  };

  const categories = uniqueStrings(items.map((i) => i.subcategory_name)).sort((a, b) => a.localeCompare(b));
  const qualities = uniqueStrings(items.map((i) => i.quality_name)).sort((a, b) => (
    (QUALITY_RANK[b] ?? -1) - (QUALITY_RANK[a] ?? -1) || a.localeCompare(b)
  ));
  const rarities = uniqueStrings(items.map((i) => i.rarity_name)).sort((a, b) => (
    (RARITY_RANK[b] ?? -1) - (RARITY_RANK[a] ?? -1) || a.localeCompare(b)
  ));
  const materials = uniqueStrings(items.map((i) => i.material_name)).sort((a, b) => a.localeCompare(b));

  const classValues = uniqueStrings([
    ...KNOWN_CLASSES,
    ...items.flatMap((i) => i.required_class_names),
  ]);
  classValues.sort((a, b) => {
    const ia = KNOWN_CLASSES.indexOf(a);
    const ib = KNOWN_CLASSES.indexOf(b);
    if (ia !== -1 || ib !== -1) return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib);
    return a.localeCompare(b);
  });

  const subclassValues = uniqueStrings([
    ...KNOWN_SUBCLASSES,
    ...items.map((i) => i.required_subclass_name),
  ]);
  subclassValues.sort((a, b) => {
    const ia = KNOWN_SUBCLASSES.indexOf(a);
    const ib = KNOWN_SUBCLASSES.indexOf(b);
    if (ia !== -1 || ib !== -1) return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib);
    return a.localeCompare(b);
  });

  const statValues = uniqueStrings(items.flatMap((i) => i.stats.map((s) => s.label))).sort((a, b) => a.localeCompare(b));

  fillSelect(ui.category, categories, t('any'), prev.category);
  fillSelect(ui.quality, qualities, t('any'), prev.quality);
  fillSelect(ui.rarity, rarities, t('any'), prev.rarity);
  fillSelect(ui.material, materials, t('any'), prev.material);
  fillSelect(ui.className, classValues, t('any'), prev.className);
  fillSelect(ui.subclassName, subclassValues, t('any'), prev.subclassName);
  fillSelect(ui.stat, statValues, t('any'), prev.stat);
}

/* ------------------------------------------------------------------ */
/* Filtering and sorting                                              */
/* ------------------------------------------------------------------ */

function readFilters() {
  return {
    search: ui.search.value.trim().toLowerCase(),
    category: ui.category.value,
    quality: ui.quality.value,
    rarity: ui.rarity.value,
    material: ui.material.value,
    levelMin: numOrNull(ui.levelMin.value),
    levelMax: numOrNull(ui.levelMax.value),
    className: ui.className.value,
    subclassName: ui.subclassName.value,
    myLevel: numOrNull(ui.myLevel.value),
    stat: ui.stat.value,
    statMin: numOrNull(ui.statMin.value),
  };
}

function applyFilters(items, f) {
  const tokens = f.search ? f.search.split(/\s+/).filter(Boolean) : [];

  return items.filter((item) => {
    for (const token of tokens) {
      if (!item.searchText.includes(token)) return false;
    }

    if (f.category && item.subcategory_name !== f.category) return false;
    if (f.quality && item.quality_name !== f.quality) return false;
    if (f.rarity && item.rarity_name !== f.rarity) return false;
    if (f.material && item.material_name !== f.material) return false;
    if (f.levelMin !== null && !(item.real_level >= f.levelMin)) return false;
    if (f.levelMax !== null && !(item.real_level <= f.levelMax)) return false;

    if (f.stat) {
      const matching = item.stats.filter((s) => s.label === f.stat);
      if (!matching.length) return false;
      if (f.statMin !== null) {
        const best = Math.max(...matching.map((s) => s.score));
        if (!(best >= f.statMin)) return false;
      }
    }

    // Usability: items without a requirement are usable by everyone.  Some
    // items only list a subclass; derive the parent class from it.
    if (f.className) {
      const requiredClasses = itemRequiredClasses(item);
      if (requiredClasses.length > 0 && !requiredClasses.includes(f.className)) {
        return false;
      }
    }
    if (f.subclassName && item.required_subclass_name
        && item.required_subclass_name !== f.subclassName) {
      return false;
    }
    if (f.myLevel !== null && item.required_level > f.myLevel) return false;

    return true;
  });
}

function applySort(items, sort) {
  const sorted = [...items];
  const byName = (a, b) => a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: 'base' });

  switch (sort) {
    case 'level-desc':
      sorted.sort((a, b) => (b.real_level || 0) - (a.real_level || 0) || byName(a, b));
      break;
    case 'level-asc':
      sorted.sort((a, b) => (a.real_level || 0) - (b.real_level || 0) || byName(a, b));
      break;
    case 'req-asc':
      sorted.sort((a, b) => (a.required_level || 0) - (b.required_level || 0) || byName(a, b));
      break;
    case 'quality-desc':
      sorted.sort((a, b) => (
        (QUALITY_RANK[b.quality_name] ?? -1) - (QUALITY_RANK[a.quality_name] ?? -1) || byName(a, b)
      ));
      break;
    case 'quality-asc':
      sorted.sort((a, b) => (
        (QUALITY_RANK[a.quality_name] ?? -1) - (QUALITY_RANK[b.quality_name] ?? -1) || byName(a, b)
      ));
      break;
    case 'rarity-desc':
      sorted.sort((a, b) => (
        (RARITY_RANK[b.rarity_name] ?? -1) - (RARITY_RANK[a.rarity_name] ?? -1) || byName(a, b)
      ));
      break;
    case 'rarity-asc':
      sorted.sort((a, b) => (
        (RARITY_RANK[a.rarity_name] ?? -1) - (RARITY_RANK[b.rarity_name] ?? -1) || byName(a, b)
      ));
      break;
    case 'count-desc':
      sorted.sort((a, b) => (b.count || 1) - (a.count || 1) || byName(a, b));
      break;
    case 'name-asc':
    default:
      sorted.sort(byName);
      break;
  }

  return sorted;
}

/* ------------------------------------------------------------------ */
/* Rendering                                                          */
/* ------------------------------------------------------------------ */

function qualityColor(item) {
  return QUALITY_COLORS[item.quality_name] || '#8b949e';
}

function rarityColor(item) {
  return RARITY_COLORS[item.rarity_name] || '#58a6ff';
}

function requirementText(item) {
  const parts = [];
  const requiredClasses = itemRequiredClasses(item);
  if (requiredClasses.length) {
    parts.push(requiredClasses.join(' / '));
  } else if (item.required_level > 0) {
    parts.push(t('any_class'));
  }
  if (item.required_level > 0) parts.push(t('level_short', { level: item.required_level }));
  if (item.required_subclass_name) parts.push(item.required_subclass_name);
  if (item.requires_warmaster) parts.push(t('warmaster'));
  if (!parts.length) return '';
  return t('requires_prefix', { parts: parts.join(' / ') });
}

function propertyRows(item) {
  const rows = [];
  if (item.weight !== undefined && item.weight !== null) rows.push([t('weight'), formatWeight(item.weight)]);
  if (item.range !== undefined && item.range !== null && Number(item.range) !== 0) rows.push([t('range'), item.range]);
  if (item.durability_max !== undefined && item.durability_max !== null) {
    rows.push([t('durability'), `${item.durability_curr ?? '?'} / ${item.durability_max}`]);
  }
  if (item.uses_max !== undefined && item.uses_max !== null) {
    const usesMax = numOrNull(item.uses_max);
    if (usesMax && usesMax > 0) rows.push([t('uses'), `${item.uses_curr ?? '?'} / ${item.uses_max}`]);
  }
  if (item.speed_name) rows.push([t('attack_speed'), item.speed_name]);
  if (item.stackable !== undefined) rows.push([t('stackable'), item.stackable ? t('yes') : t('no')]);
  if (item.equipable_flag !== undefined && item.equipable_flag !== null) {
    rows.push([t('equipable'), item.equipable_flag ? t('yes') : t('no')]);
  }
  return rows;
}

function statChip(stat) {
  return `<div class="stat"><span class="stat-label">${escapeHtml(stat.label)}</span>`
    + `${stat.value !== '' ? `<span class="stat-value">${escapeHtml(stat.value)}</span>` : ''}</div>`;
}

function renderCard(item) {
  const qColor = qualityColor(item);
  const rColor = rarityColor(item);
  const stats = item.stats;
  const visibleStats = stats.slice(0, 8);
  const hiddenStats = stats.slice(8);
  const props = propertyRows(item);
  const req = requirementText(item);

  const rarityBadge = item.rarity_name
    ? `<span class="badge" style="--r:${rColor}">${escapeHtml(item.rarity_name)}</span>`
    : '';
  const qualityBadge = item.quality_name
    ? `<span class="badge" style="--q:${qColor}">${escapeHtml(item.quality_name)}</span>`
    : '';
  const countBadge = item.count > 1
    ? `<span class="badge count">× ${escapeHtml(item.count)}</span>`
    : '';
  const levelBadge = item.real_level > 0
    ? `<span class="badge">${escapeHtml(t('level_short', { level: item.real_level }))}</span>`
    : '';
  const reqBadge = req
    ? `<span class="badge req">${escapeHtml(req)}</span>`
    : '';

  const propsHtml = props.length
    ? `<dl class="props">${props.map(([k, v]) => (
      `<div class="prop"><dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd></div>`
    )).join('')}</dl>`
    : '';

  const statsHtml = visibleStats.length
    ? `<div class="stats">${visibleStats.map(statChip).join('')}</div>`
    : '';
  const moreStatsHtml = hiddenStats.length
    ? `<details class="more-stats"><summary>${escapeHtml(t('show_all_stats', { count: stats.length }))}</summary>`
      + `<div class="stats">${hiddenStats.map(statChip).join('')}</div></details>`
    : '';

  const descriptionHtml = item.description
    ? `<div class="item-desc">${escapeHtml(item.description)}</div>`
    : '';

  const subParts = [item.subcategory_name, item.material_name].filter(Boolean).map(escapeHtml).join(' · ');

  return `<article class="item-card" style="--r:${rColor};--q:${qColor}">
    <div class="card-top">
      <div>
        <h3 class="item-name" title="${escapeHtml(item.name)}">${escapeHtml(item.name)}</h3>
        <div class="item-sub">${subParts}</div>
      </div>
      <div class="badges">${rarityBadge}${qualityBadge}${countBadge}</div>
    </div>
    <div class="tags">${levelBadge}${reqBadge}</div>
    ${propsHtml}
    ${statsHtml}
    ${moreStatsHtml}
    ${descriptionHtml}
    <details class="raw" data-index="${item._index}">
      <summary>${escapeHtml(t('raw_data'))}</summary>
      <pre></pre>
    </details>
  </article>`;
}

function render() {
  const total = state.items.length;

  if (!total) {
    ui.results.replaceChildren();
    ui.results.hidden = true;
    ui.empty.hidden = false;
    ui.emptyTitle.textContent = t('no_data_loaded');
    ui.emptySub.textContent = t('no_data_help');
    ui.emptyClear.hidden = true;
    ui.resultCount.textContent = t('no_data_loaded');
    return;
  }

  const filters = readFilters();
  const filtered = applyFilters(state.items, filters);
  const sorted = applySort(filtered, ui.sort.value);

  ui.resultCount.textContent = t('showing_items', { shown: filtered.length, total });

  if (!filtered.length) {
    ui.results.replaceChildren();
    ui.results.hidden = true;
    ui.empty.hidden = false;
    ui.emptyTitle.textContent = t('empty_no_matching');
    ui.emptySub.textContent = t('empty_no_matching_hint');
    ui.emptyClear.hidden = false;
    return;
  }

  ui.empty.hidden = true;
  ui.results.hidden = false;
  ui.results.innerHTML = sorted.map(renderCard).join('');
}

function updateStatus() {
  if (!state.items.length) {
    ui.dataSource.textContent = t('no_data_loaded');
    ui.dataSource.dataset.kind = 'none';
    ui.dataMeta.textContent = '';
  } else {
    ui.dataSource.textContent = t('source_prefix', {
      source: state.sourceLabel || t('unknown'),
    });
    ui.dataSource.dataset.kind = state.sourceType;
    const parts = [];
    if (state.meta.captured_at) {
      parts.push(t('captured_prefix', { date: formatDate(state.meta.captured_at) }));
    }
    parts.push(t('chest_items_prefix', { count: state.items.length }));
    if (state.meta.max_capacity !== undefined && state.meta.max_capacity !== null) {
      parts.push(t('max_capacity_prefix', { count: state.meta.max_capacity }));
    }
    if (state.meta.canadmin !== undefined) {
      parts.push(t('can_manage_prefix', { value: state.meta.canadmin ? t('yes') : t('no') }));
    }
    ui.dataMeta.textContent = parts.join(' · ');
  }
}

/* ------------------------------------------------------------------ */
/* Data loading                                                       */
/* ------------------------------------------------------------------ */

async function fetchJson(url) {
  const response = await fetch(url, { cache: 'no-store' });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const text = await response.text();
  let data;
  try {
    data = JSON.parse(text);
  } catch (err) {
    throw new Error(`JSON parse failed: ${err.message}`);
  }
  return { data, text };
}

function setData(data, text, label, sourceType, forceSample) {
  if (!data || !Array.isArray(data.items)) {
    throw new Error('JSON is missing an items array');
  }
  state.rawItems = data.items;
  normalizeItems();
  state.meta = data.meta && typeof data.meta === 'object' ? data.meta : {};
  state.sourceLabel = label;
  state.sourceType = sourceType;
  state.sample = Boolean(forceSample || state.meta.sample);
  state.lastLoadedText = text;

  rebuildFilterOptions();
  updateStatus();
  if (state.sample) {
    setBanner('warning', t('sample_banner'));
  } else {
    setBanner(null, '');
  }
  render();
}

async function loadCapture(silent) {
  if (state.sourceType === 'manual') return;
  try {
    const { data, text } = await fetchJson(DEFAULT_CAPTURE_URL);
    if (silent && state.sourceType === 'capture' && text === state.lastLoadedText) return;
    setData(data, text, 'clan_chest_capture.json', 'capture', false);
  } catch (err) {
    if (!silent) {
      setBanner('error', t('capture_not_found', { url: DEFAULT_CAPTURE_URL }));
    }
  }
}

async function loadSample() {
  try {
    const { data, text } = await fetchJson(SAMPLE_URL);
    setData(data, text, t('source_sample'), 'sample', true);
  } catch (err) {
    setBanner('error', t('sample_load_error', { error: err.message }));
  }
}

function applyStaticClan() {
  const clan = window.CLAN_CHEST_CLAN || '';
  document.body.classList.add('static');
  if (window.CLAN_CHEST_INDEX_URL && ui.indexLink) {
    ui.indexLink.href = window.CLAN_CHEST_INDEX_URL;
    ui.indexLink.hidden = false;
  }
  return clan;
}

async function loadInitial() {
  if (window.CLAN_CHEST_STATIC) {
    const clan = applyStaticClan();
    if (!window.CLAN_CHEST_DATA) {
      updateStatus();
      render();
      setBanner('error', t('no_embedded_data'));
      return;
    }
    try {
      setData(
        window.CLAN_CHEST_DATA,
        JSON.stringify(window.CLAN_CHEST_DATA),
        clan || t('unknown'),
        'embedded',
        false
      );
    } catch (err) {
      updateStatus();
      render();
      setBanner('error', t('embedded_load_error', { error: err.message }));
    }
    return;
  }

  try {
    const { data, text } = await fetchJson(DEFAULT_CAPTURE_URL);
    setData(data, text, 'clan_chest_capture.json', 'capture', false);
    return;
  } catch (err) {
    // Fall back to the bundled sample.
  }

  try {
    const { data, text } = await fetchJson(SAMPLE_URL);
    setData(data, text, t('source_sample'), 'sample', true);
  } catch (err) {
    updateStatus();
    render();
    setBanner('error', t('initial_load_error'));
  }
}

async function loadFile(file) {
  if (!file) return;
  try {
    const text = await file.text();
    const data = JSON.parse(text);
    setData(data, text, t('source_manual', { name: file.name }), 'manual', false);
    ui.autoReload.checked = false;
    updateAutoReload();
  } catch (err) {
    setBanner('error', t('manual_load_error', { name: file.name, error: err.message }));
  } finally {
    ui.fileInput.value = '';
  }
}

/* ------------------------------------------------------------------ */
/* Actions                                                            */
/* ------------------------------------------------------------------ */

function clearFilters() {
  ui.search.value = '';
  ui.category.value = '';
  ui.quality.value = '';
  ui.rarity.value = '';
  ui.material.value = '';
  ui.levelMin.value = '';
  ui.levelMax.value = '';
  ui.className.value = '';
  ui.subclassName.value = '';
  ui.myLevel.value = '';
  ui.stat.value = '';
  ui.statMin.value = '';
  render();
}

function scheduleRender() {
  if (searchRenderTimer) return;
  searchRenderTimer = setTimeout(() => {
    searchRenderTimer = null;
    render();
  }, 120);
}

function updateAutoReload() {
  if (ui.autoReload.checked) {
    if (!autoReloadTimer) {
      autoReloadTimer = setInterval(() => {
        if (state.sourceType !== 'manual') loadCapture(true);
      }, AUTO_RELOAD_MS);
    }
  } else if (autoReloadTimer) {
    clearInterval(autoReloadTimer);
    autoReloadTimer = null;
  }
}

/* ------------------------------------------------------------------ */
/* Events                                                             */
/* ------------------------------------------------------------------ */

ui.search.addEventListener('input', scheduleRender);

for (const control of [
  ui.category, ui.quality, ui.rarity, ui.material, ui.levelMin, ui.levelMax,
  ui.className, ui.subclassName, ui.myLevel, ui.stat, ui.statMin, ui.sort,
]) {
  control.addEventListener('input', render);
  control.addEventListener('change', render);
}

ui.clearFilters.addEventListener('click', clearFilters);
ui.emptyClear.addEventListener('click', clearFilters);
ui.reloadBtn.addEventListener('click', () => loadCapture(false));
ui.sampleBtn.addEventListener('click', loadSample);
ui.autoReload.addEventListener('change', updateAutoReload);
if (ui.language) {
  ui.language.addEventListener('change', () => setLanguage(ui.language.value));
}

ui.fileInput.addEventListener('change', () => loadFile(ui.fileInput.files[0]));

document.addEventListener('dragover', (event) => {
  event.preventDefault();
});

document.addEventListener('drop', (event) => {
  event.preventDefault();
  const file = event.dataTransfer && event.dataTransfer.files && event.dataTransfer.files[0];
  if (file) loadFile(file);
});

ui.results.addEventListener('click', (event) => {
  const summary = event.target.closest('.raw > summary');
  if (!summary) return;
  const details = summary.parentElement;
  const pre = details.querySelector('pre');
  if (!pre || pre.dataset.loaded) return;
  const item = state.items[Number(details.dataset.index)];
  if (!item) return;
  pre.textContent = JSON.stringify(item._raw, null, 2);
  pre.dataset.loaded = '1';
});

/* ------------------------------------------------------------------ */
/* Start                                                              */
/* ------------------------------------------------------------------ */

initUiLanguage();
loadInitial();
