'use strict';

const $ = id => document.getElementById(id);
const records = JSON.parse($('data').textContent);
const body = $('index').tBodies[0];
const rows = [...body.rows];
const bars = new Map(rows.map(row => [records[row.dataset.code], row.querySelector('.bar')]));
const links = [...$('map').querySelectorAll('.place')];
const tiers = [...document.querySelectorAll('.tier')];
const fields = ['region', 'maturity', 'verdict'];
let tier = '';
let sort = 'rank';
let ascending = true;

function normalize(text) {
  return text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’'. -]/g, '');
}

const aliases = { AE: 'uae', CD: 'drc', CI: 'ivorycoast', CZ: 'czechrepublic',
  MM: 'burma', TL: 'easttimor', TR: 'turkey', US: 'usa' };
const members = records.EU.members;

function matchesName(code, name, query) {
  return normalize(name).includes(query) || aliases[code]?.includes(query);
}

const toggleFilters = $('toggleFilters');
toggleFilters.onclick = () => {
  const open = toggleFilters.getAttribute('aria-expanded') === 'true';
  toggleFilters.setAttribute('aria-expanded', String(!open));
};
$('filterOptions').addEventListener('keydown', event => {
  if (event.key === 'Escape' && toggleFilters.offsetWidth) {
    toggleFilters.setAttribute('aria-expanded', 'false');
    toggleFilters.focus();
  }
});

function describeFilters() {
  const labels = fields.filter(key => $(key).value)
    .map(key => $(key).selectedOptions[0].textContent.replace(/ \(\d+\)$/, ''));
  if (tier) labels.push(tier);
  if (sort !== 'rank' || !ascending) {
    labels.push($('order').selectedOptions[0].textContent + (ascending ? ' ↑' : ' ↓'));
  }
  $('filterSummary').textContent = labels.join(' · ');
  $('filterSummary').hidden = !labels.length;
}

function filter() {
  const query = normalize($('q').value.trim());
  const code = query === 'uk' ? 'GB' : query.toUpperCase();
  const byCode = Object.hasOwn(records, code) || Object.hasOwn(members, code);
  const memberNames = query ? Object.entries(members)
    .filter(([key, name]) => byCode ? key === code : matchesName(key, name, query))
    .map(([, name]) => name) : [];
  const label = $('memberMatch');
  label.hidden = !memberNames.length;
  label.textContent = memberNames.length === 1
    ? memberNames[0] + ' · Shared EU score'
    : memberNames.length + ' matching EU countries';
  const active = new Set();
  for (const row of rows) {
    const d = row.dataset;
    const matches = (!tier || d.tier === tier) &&
      fields.every(key => !$(key).value || $(key).value === d[key]) &&
      ((d.code === 'EU' && memberNames.length > 0) ||
        (byCode ? d.code === code : matchesName(d.code, records[d.code].name, query)));
    row.hidden = !matches;
    if (matches) active.add(d.code);
  }
  for (const link of links) {
    const dim = !active.has(link.dataset.code);
    link.classList.toggle('dim', dim);
    link.setAttribute('tabindex', dim ? -1 : 0);
    link.setAttribute('aria-hidden', dim);
  }
  for (const button of tiers) button.setAttribute('aria-pressed', tier === button.dataset.tier);
  $('count').textContent = active.size;
  $('empty').hidden = active.size > 0;
  describeFilters();
  $('clear').hidden = !query && !tier && fields.every(key => !$(key).value);
}

for (const key of fields) $(key).addEventListener('change', filter);
$('q').addEventListener('input', filter);
$('clear').onclick = () => {
  for (const key of [...fields, 'q']) $(key).value = '';
  tier = '';
  filter();
  $('q').focus();
};
for (const button of tiers) button.onclick = () => {
  tier = tier === button.dataset.tier ? '' : button.dataset.tier;
  filter();
};

function value({dataset}) {
  const record = records[dataset.code];
  if (sort === 'rank') return Number(dataset.rank);
  if (sort === 'region') return dataset.region;
  return record.score[sort] ?? record[sort];
}

const headings = document.querySelectorAll('[data-sort]');
function reorder(key) {
  ascending = key === sort ? !ascending : ['rank','name','region','verdict','maturity'].includes(key);
  sort = key;
  for (const th of headings) {
    th.setAttribute('aria-sort', th.dataset.sort === sort ? (ascending ? 'ascending' : 'descending') : 'none');
  }
  $('order').value = key;
  $('direction').textContent = ascending ? '↑' : '↓';
  describeFilters();
  rows.sort((a,b) => {
    const x = value(a), y = value(b);
    const cmp = typeof x === 'number' ? x - y : x.localeCompare(y);
    return (ascending ? cmp : -cmp) || a.dataset.rank - b.dataset.rank;
  });
  body.append(...rows);
}
for (const th of headings) th.querySelector('button').onclick = () => reorder(th.dataset.sort);
$('order').onchange = () => reorder($('order').value);
$('direction').onclick = () => reorder(sort);

// Compare across filters. The native dialog handles Escape, focus trapping and focus return.
const checks = [...body.querySelectorAll('input')];
// Keep columns in the order picked, even if the ranking order changes.
const selected = new Set();
function updateSelection() {
  for (const el of checks) {
    if (el.checked) selected.add(el);
    else selected.delete(el);
  }
  const picked = [...selected];
  for (const el of checks) el.disabled = !el.checked && picked.length >= 4;
  $('picks').replaceChildren();
  for (const el of picked) {
    const button = document.createElement('button');
    button.textContent = el.value + ' ×';
    button.setAttribute('aria-label', 'Remove ' + records[el.value].name);
    button.onclick = () => {
      el.checked = false;
      updateSelection();
      if (!$('tray').hidden) $('clearPicks').focus();
    };
    $('picks').append(button);
  }
  $('tray').hidden = !picked.length;
  $('open').disabled = picked.length < 2;
  $('hint').textContent = picked.length === 1 ? 'Select 1–3 more' : picked.length + ' of 4 selected';
}
body.onchange = updateSelection;
body.onclick = event => {
  if (event.target.closest('a,input') || window.getSelection().toString()) return;
  event.target.closest('tr')?.querySelector('input').click();
};
$('clearPicks').onclick = () => {
  for (const el of checks) el.checked = false;
  updateSelection();
};
$('open').onclick = () => {
  const chosen = [...selected].map(el => records[el.value]);
  const table = document.createElement('table');
  if (chosen.length > 2) table.className = 'many';
  const top = table.createTHead().insertRow();
  const heading = (row, scope, label) => {
    const cell = document.createElement('th');
    cell.scope = scope;
    cell.append(label);
    row.append(cell);
  };
  heading(top, 'col', 'Metric');
  for (const c of chosen) {
    const a = document.createElement('a');
    a.href = c.href;
    a.textContent = c.name;
    heading(top, 'col', a);
  }
  const tbody = table.createTBody();
  const metrics = [
    ['Friction', c => c.score.total + '/100 · ' + c.score.tier],
    ['Launch verdict', c => c.verdict], ['Law status', c => c.maturity],
    ['Digital tax', c => c.score.tax + '/20'], ['Privacy rep', c => c.score.rep + '/25'],
    ['Portals', c => c.score.portals + '/30'], ['Cloud transfers', c => c.score.cloud + '/25'],
    ['Local rep rule', c => c.rep], ['Self-service', c => c.self_serve],
    ['MoR coverage', c => c.mor], ['VAT / GST', c => c.vat, 'vat_summary'],
    ['US/EU hosting', c => c.cloud], ['Breach notice', c => c.breach, 'breach_summary']
  ];
  for (const [label, get, summaryKey] of metrics) {
    const row = tbody.insertRow();
    heading(row, 'row', label);
    for (const c of chosen) {
      const cell = row.insertCell();
      cell.dataset.name = c.name;
      if (summaryKey && c[summaryKey]) {
        const details = document.createElement('details');
        details.className = 'field';
        const summary = document.createElement('summary');
        summary.textContent = c[summaryKey];
        details.append(summary, document.createTextNode(get(c)));
        cell.append(details);
      } else {
        cell.textContent = get(c);
      }
      if (label === 'Friction') cell.append(scoreBar(c));
    }
  }
  $('comparison').replaceChildren(table);
  $('comparison').scrollTo(0, 0);
  $('compare').showModal();
};

function scoreBar(country) {
  return bars.get(country).cloneNode(true);
}

// Display one tooltip for both SVG polygons and small-market pins.
const tip = $('tip');
const map = $('map');
let drag;
function showTip(link, x, y) {
  const c = records[link.dataset.code];
  const title = document.createElement('b');
  title.textContent = c.name;
  const score = document.createElement('strong');
  score.className = c.score.tier;
  score.textContent = '#' + c.rank + '  ·  ' + c.score.total + '/100  ·  ' + c.score.tier;
  const bar = scoreBar(c);
  tip.replaceChildren(title, score, bar, c.verdict + ' · ' + c.maturity);
  tip.classList.add('visible');
  moveTip(x, y);
}
function moveTip(x, y) {
  const left = Math.max(8, Math.min(x + 14, innerWidth - tip.offsetWidth - 8));
  const top = y > tip.offsetHeight + 24 ? y - tip.offsetHeight - 12 : y + 14;
  tip.style.transform = 'translate(' + left + 'px,' + top + 'px)';
}
function hideTip() { tip.classList.remove('visible'); }
for (const link of links) {
  link.onpointerenter = e => {
    if (!drag && e.pointerType !== 'touch') showTip(link, e.clientX, e.clientY);
  };
  link.onpointermove = e => moveTip(e.clientX, e.clientY);
  link.onpointerleave = link.onblur = hideTip;
  link.onfocus = () => {
    const rect = link.getBoundingClientRect();
    if (link.matches(':focus-visible')) showTip(link, rect.left + rect.width/2, rect.top);
  };
}
window.addEventListener('scroll', hideTip);
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') hideTip();
  if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !$('compare').open &&
      !e.target.closest('input,select,textarea,[contenteditable]')) {
    e.preventDefault();
    $('q').focus();
    $('q').select();
  }
});

// Pan in the projection's coordinate system without intercepting page scroll at 1×.
const {width, height} = map.viewBox.baseVal;
let zoom = 1;
function frame(cx, cy) {
  const w = width/zoom, h = height/zoom;
  const x = Math.max(0, Math.min(width - w, cx - w/2));
  const y = Math.max(0, Math.min(height - h, cy - h/2));
  map.setAttribute('viewBox', [x, y, w, h].join(' '));
}
function resize(z) {
  const v = map.viewBox.baseVal;
  zoom = z;
  frame(v.x + v.width/2, v.y + v.height/2);
  map.classList.toggle('zoomed', z > 1);
  $('out').disabled = $('reset').disabled = z === 1;
  $('in').disabled = z === 8;
}
$('in').onclick = () => resize(zoom * 2);
$('out').onclick = () => resize(zoom / 2);
$('reset').onclick = () => resize(1);
map.onpointerdown = e => {
  if (zoom === 1 || !e.isPrimary || e.button !== 0) return;
  const v = map.viewBox.baseVal;
  drag = {x:e.clientX, y:e.clientY, cx:v.x+v.width/2, cy:v.y+v.height/2};
};
map.onpointermove = e => {
  if (!drag || !e.isPrimary) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (!map.classList.contains('dragging') && Math.hypot(dx,dy) < 4) return;
  map.setPointerCapture(e.pointerId);
  map.classList.add('dragging');
  hideTip();
  const scale = width / zoom / map.clientWidth;
  frame(drag.cx - dx * scale, drag.cy - dy * scale);
};
window.addEventListener('pointerup', endDrag);
window.addEventListener('pointercancel', endDrag);
function endDrag() {
  drag = null;
  map.classList.remove('dragging');
}
window.addEventListener('pageshow', () => { filter(); updateSelection(); });
