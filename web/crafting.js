'use strict';

// Two modes, same markup and logic:
//   - dev (web/crafting.html opened via serve_web.sh): fetch()es these JSON files
//     at runtime, same convention as app.js's DEFAULT_CAPTURE_URL.
//   - published (docs/crafting.html, built by tools/build_bom_site.py): data
//     is embedded as window.BOM_STATIC / BOM_RECIPES_DATA / BOM_CATALOG_NAMES,
//     no fetch happens at all -- mirrors app.js's CLAN_CHEST_STATIC pattern.
const RECIPES_URL = '../data/recipes.json';
const CATALOG_URL = '../data/item_catalog.json';

// Mirrors tools/bom.py's MAX_DEPTH.
const MAX_DEPTH = 20;

const ui = {
  banner: document.getElementById('banner'),
  dataSource: document.getElementById('data-source'),
  dataMeta: document.getElementById('data-meta'),
  search: document.getElementById('item-search'),
  matchMaterials: document.getElementById('match-materials'),
  options: document.getElementById('item-options'),
  qty: document.getElementById('qty-input'),
  empty: document.getElementById('bom-empty'),
  output: document.getElementById('bom-output'),
  title: document.getElementById('bom-title'),
  tree: document.getElementById('bom-tree'),
  flatBody: document.querySelector('#bom-flat tbody'),
};

const state = {
  catalogNames: new Map(), // template_id(number) -> name
  recipesByTemplateId: new Map(), // template_id(number) -> recipe object
  itemOptions: [], // [{tid, label}], sorted by label
  currentTid: null,
  // material name (lowercase) -> Set of result template_ids that consume it.
  // Only consulted when the "also search materials" checkbox is on -- a
  // common ingredient like Enchantment is used by dozens of recipes, so this
  // is noisy by default.
  materialNameToResultIds: new Map(),
};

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

async function fetchJson(url) {
  const response = await fetch(url, { cache: 'no-store' });
  if (!response.ok) throw new Error(`HTTP ${response.status} fetching ${url}`);
  return response.json();
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));
}

function nameOf(templateId) {
  if (state.catalogNames.has(templateId)) return state.catalogNames.get(templateId);
  const recipe = state.recipesByTemplateId.get(templateId);
  if (recipe && recipe.result_display_name) return recipe.result_display_name;
  return `item #${templateId}`;
}

/* ------------------------------------------------------------------ */
/* Loading                                                             */
/* ------------------------------------------------------------------ */

function applyData(recipesDoc, catalogNamesObj, kind) {
  state.catalogNames = new Map();
  for (const [tid, name] of Object.entries(catalogNamesObj || {})) {
    if (name) state.catalogNames.set(Number(tid), name);
  }

  state.recipesByTemplateId = new Map();
  for (const recipe of Object.values(recipesDoc.recipes || {})) {
    const tid = recipe.result_item_template_id;
    if (tid == null) continue;
    const key = Number(tid);
    const existing = state.recipesByTemplateId.get(key);
    const existingHasMaterials = existing && existing.needed_items && existing.needed_items.length;
    const newHasMaterials = recipe.needed_items && recipe.needed_items.length;
    if (existingHasMaterials && !newHasMaterials) continue; // keep whichever has materials captured
    state.recipesByTemplateId.set(key, recipe);
  }

  state.itemOptions = Array.from(state.recipesByTemplateId.keys())
    .map((tid) => ({ tid, label: `${nameOf(tid)} (#${tid})` }))
    .sort((a, b) => a.label.localeCompare(b.label));

  state.materialNameToResultIds = new Map();
  for (const [tid, recipe] of state.recipesByTemplateId) {
    for (const item of recipe.needed_items || []) {
      const matName = state.catalogNames.get(Number(item.template_id));
      if (!matName) continue;
      const key = matName.toLowerCase();
      if (!state.materialNameToResultIds.has(key)) state.materialNameToResultIds.set(key, new Set());
      state.materialNameToResultIds.get(key).add(tid);
    }
  }

  ui.dataSource.dataset.kind = kind;
  ui.dataSource.textContent = `${state.itemOptions.length} craftable item(s)`;
  ui.dataMeta.textContent = recipesDoc.generated_at
    ? `recipes.json generated ${recipesDoc.generated_at}`
    : '';
  setBanner(null, '');
  renderOptions(ui.search.value || '');
}

function showLoadError(err) {
  ui.dataSource.dataset.kind = 'none';
  ui.dataSource.textContent = 'No data loaded';
  ui.dataMeta.textContent = '';
  setBanner(
    'error',
    `Could not load crafting data (${err.message}). Run "python3 tools/export_recipes.py" ` +
    'from the repository root, then reload this page.',
  );
}

async function load() {
  if (window.BOM_STATIC) {
    try {
      if (!window.BOM_RECIPES_DATA) throw new Error('no embedded recipe data');
      applyData(window.BOM_RECIPES_DATA, window.BOM_CATALOG_NAMES || {}, 'embedded');
    } catch (err) {
      showLoadError(err);
    }
    return;
  }

  try {
    const [recipesDoc, catalogDoc] = await Promise.all([
      fetchJson(RECIPES_URL),
      fetchJson(CATALOG_URL),
    ]);
    const catalogNamesObj = {};
    for (const entry of Object.values(catalogDoc.items || {})) {
      if (entry && entry.template_id != null && entry.name) {
        catalogNamesObj[entry.template_id] = entry.name;
      }
    }
    applyData(recipesDoc, catalogNamesObj, 'capture');
  } catch (err) {
    showLoadError(err);
  }
}

/* ------------------------------------------------------------------ */
/* Item picker                                                         */
/* ------------------------------------------------------------------ */

function renderOptions(filterText) {
  const needle = filterText.trim().toLowerCase();
  if (!needle) {
    ui.options.innerHTML = '';
    for (const { tid, label } of state.itemOptions) {
      const opt = document.createElement('option');
      opt.value = String(tid);
      opt.textContent = label;
      ui.options.appendChild(opt);
    }
    return;
  }

  const byId = new Map();
  for (const opt of state.itemOptions) {
    if (opt.label.toLowerCase().includes(needle)) byId.set(opt.tid, opt.label);
  }

  if (ui.matchMaterials && ui.matchMaterials.checked) {
    for (const [matNameLower, resultIds] of state.materialNameToResultIds) {
      if (!matNameLower.includes(needle)) continue;
      for (const tid of resultIds) {
        if (!byId.has(tid)) byId.set(tid, `${nameOf(tid)} (#${tid})`);
      }
    }
  }

  const matches = Array.from(byId.entries())
    .map(([tid, label]) => ({ tid, label }))
    .sort((a, b) => a.label.localeCompare(b.label));

  ui.options.innerHTML = '';
  for (const { tid, label } of matches) {
    const opt = document.createElement('option');
    opt.value = String(tid);
    opt.textContent = label;
    ui.options.appendChild(opt);
  }
}

/* ------------------------------------------------------------------ */
/* BOM expansion (ported from tools/bom.py: expand() / flatten())      */
/* ------------------------------------------------------------------ */

function expand(templateId, quantity, stack) {
  const node = { templateId, name: nameOf(templateId), quantity };

  if (stack.includes(templateId)) {
    node.cycle = true;
    return node;
  }
  if (stack.length >= MAX_DEPTH) {
    node.maxDepthReached = true;
    return node;
  }

  const recipe = state.recipesByTemplateId.get(templateId);
  if (!recipe) {
    node.rawMaterial = true;
    return node;
  }

  const needed = recipe.needed_items || [];
  if (!needed.length) {
    node.recipeKnownNoMaterials = true;
    return node;
  }

  const nextStack = [...stack, templateId];
  node.children = needed.map((item) => {
    const childTid = Number(item.template_id);
    const perUnitUnknown = item.quantity == null;
    const perUnit = perUnitUnknown ? 1 : item.quantity;
    const child = expand(childTid, quantity * perUnit, nextStack);
    if (perUnitUnknown) child.quantityUnknown = true;
    return child;
  });
  return node;
}

function flatten(node, totals) {
  const children = node.children;
  if (!children || !children.length) {
    if (node.rawMaterial || node.recipeKnownNoMaterials || node.cycle || node.maxDepthReached) {
      const entry = totals.get(node.templateId) || { name: node.name, quantity: 0, quantityUnknown: false };
      entry.quantity += node.quantity;
      if (node.quantityUnknown) entry.quantityUnknown = true;
      totals.set(node.templateId, entry);
    }
    return;
  }
  for (const child of children) flatten(child, totals);
}

function flagLabel(node) {
  const flags = [];
  if (node.quantityUnknown) flags.push('qty unknown, assumed 1x');
  // A leaf with no other flag is a plain raw material -- that's the normal,
  // expected case and doesn't need its own label; only anomalies below do.
  if (node.recipeKnownNoMaterials) flags.push('recipe known, but its materials have not been captured yet');
  if (node.cycle) flags.push('CYCLE DETECTED, stopped expanding');
  if (node.maxDepthReached) flags.push('max depth reached, stopped expanding');
  return flags.join('; ');
}

function formatQty(n) {
  return Number.isInteger(n) ? String(n) : n.toFixed(2);
}

/* ------------------------------------------------------------------ */
/* Rendering                                                            */
/* ------------------------------------------------------------------ */

function renderTreeNode(node, container) {
  const row = document.createElement('div');
  row.className = 'bom-tree-row';
  const flag = flagLabel(node);
  row.innerHTML =
    `<span class="bom-qty">${formatQty(node.quantity)}x</span> ` +
    `<span class="bom-name">${escapeHtml(node.name)}</span> ` +
    `<span class="bom-id">#${node.templateId}</span>` +
    (flag ? ` <span class="bom-flag">${escapeHtml(flag)}</span>` : '');
  container.appendChild(row);

  if (node.children && node.children.length) {
    const childWrap = document.createElement('div');
    childWrap.className = 'bom-tree-children';
    for (const child of node.children) renderTreeNode(child, childWrap);
    container.appendChild(childWrap);
  }
}

function renderBom() {
  if (state.currentTid == null) {
    ui.empty.hidden = false;
    ui.output.hidden = true;
    return;
  }

  const qty = Math.max(1, Number(ui.qty.value) || 1);
  const tree = expand(state.currentTid, qty, []);

  ui.empty.hidden = true;
  ui.output.hidden = false;
  ui.title.textContent = `${formatQty(qty)}x ${tree.name} (#${state.currentTid})`;

  ui.tree.innerHTML = '';
  renderTreeNode(tree, ui.tree);

  const totals = new Map();
  flatten(tree, totals);
  ui.flatBody.innerHTML = '';
  if (!totals.size) {
    const tr = document.createElement('tr');
    tr.innerHTML = '<td colspan="3" class="bom-flat-empty">(nothing — every ingredient fully expands into other recipes)</td>';
    ui.flatBody.appendChild(tr);
  } else {
    const rows = Array.from(totals.entries()).sort((a, b) => a[1].name.localeCompare(b[1].name));
    for (const [tid, info] of rows) {
      const tr = document.createElement('tr');
      tr.innerHTML =
        `<td>${formatQty(info.quantity)}x</td>` +
        `<td>${escapeHtml(info.name)} (#${tid})</td>` +
        `<td>${info.quantityUnknown ? '<span class="bom-flag">qty unknown for at least one source</span>' : ''}</td>`;
      ui.flatBody.appendChild(tr);
    }
  }
}

/* ------------------------------------------------------------------ */
/* Wiring                                                               */
/* ------------------------------------------------------------------ */

ui.search.addEventListener('input', () => renderOptions(ui.search.value));
if (ui.matchMaterials) {
  ui.matchMaterials.addEventListener('change', () => renderOptions(ui.search.value));
}
ui.options.addEventListener('change', () => {
  const val = ui.options.value;
  state.currentTid = val ? Number(val) : null;
  renderBom();
});
ui.qty.addEventListener('input', renderBom);

load();
