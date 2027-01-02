"""The Explore page: every project we know of, with filters, links that keep them, and a small whale that lights up what was found.

build_readme.py calls pages(). The page has the newest results and the first rows in it. The rest comes from the map's files in the
browser, so nothing here is as big as the map. Names and descriptions come from strangers: in the browser they only ever go in as text.
"""
import html
import json

import everything
import project_pages
import site_pages

WHERE = "explore/"
FIRST = 50  # Rows in the page itself. The script adds as many at a time.
STARS = [5, 25, 100, 500]
DAYS = [(1, "Last day"), (3, "Last 3 days"), (7, "Last 7 days")]
SORTS = [("gained", "Gaining stars"), ("pushed", "Last push"), ("new", "Newest"), ("name", "Name")]

STYLE = """nav, main, footer { width: min(100% - 2.5rem, 84rem); }
main { gap: 0; }
.head { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 33rem); gap: 1rem 3rem; align-items: end; }
.head h1 { font-size: clamp(2.9rem, 6.6vw, 5.4rem); }
.head .soft { max-width: 38rem; margin-top: .8rem; }
.where { margin: 0; }
.where canvas { display: block; width: 100%; aspect-ratio: 15 / 6; }
.where figcaption { min-height: 1.5rem; text-align: right; }
.where a { white-space: nowrap; }
.ask { display: flex; gap: .8rem; margin-top: 1.2rem; }
#q { flex: 1; min-width: 0; height: 3.7rem; padding: 0 1.2rem; border: 0; border-radius: .6rem; background: var(--ink); color: #240d12; font-weight: 600; font-size: 1.15rem; }
#q { color-scheme: light; }
#q::-webkit-search-cancel-button { filter: grayscale(1) brightness(.35); }
#q::placeholder { color: #7a5550; }
#q:focus-visible { outline: 4px solid var(--hot); }
.find { display: grid; grid-template-columns: 17.5rem minmax(0, 1fr); gap: 0 2.5rem; align-items: start; margin-top: 1.6rem; }
#filters { position: sticky; top: 0; max-height: 100vh; overflow: auto; overscroll-behavior: contain; padding: 1rem .8rem 2rem 0; scrollbar-width: thin; scrollbar-color: var(--line) transparent; }
#filters fieldset { margin: 0 0 1.5rem; padding: 0; border: 0; }
#filters legend, #filters .pick { margin-bottom: .2rem; padding: 0; font-weight: 800; }
#filters .pick { display: grid; gap: .35rem; margin-bottom: 1rem; }
#filters .pick select { width: 100%; padding-inline: .6rem; font-weight: 500; }
.row { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: .6rem; min-height: 2.2rem; cursor: pointer; }
.row:hover { color: #fff; }
.row input { min-height: 0; width: 1.2rem; height: 1.2rem; margin: 0; accent-color: var(--hot); cursor: pointer; }
.row b { font-weight: 500; font-size: .9rem; color: var(--soft); font-variant-numeric: tabular-nums; }
.row.zero:not(:has(:checked)) { opacity: .55; }
.row span:has(.cap) { padding-left: 1.3rem; text-indent: -1.3rem; }
.cap { display: inline-block; width: .8rem; height: .55rem; margin-right: .5rem; border-radius: .15rem; background: var(--cap); }
.bar { position: sticky; z-index: 2; top: 0; display: flex; flex-wrap: wrap; align-items: center; gap: .6rem 1rem; padding-block: .8rem; border-bottom: 3px solid var(--ink); background: var(--bg); }
.bar strong { font-weight: 850; font-stretch: 70%; font-size: 1.9rem; line-height: 1; }
.sum { display: flex; align-items: center; gap: 1rem; margin-right: auto; }
#clear { border: 0; padding-inline: .3rem; background: none; color: var(--link); text-decoration: underline; text-underline-offset: .18em; }
#clear:hover { color: var(--ink); }
.bar label { display: flex; align-items: center; gap: .6rem; }
.bar select { padding-inline: .6rem; }
#active { flex-basis: 100%; margin-top: -.3rem; font-size: .95rem; }
#open, #done, .title { display: none; }
#note { padding-top: .9rem; }
.hits { margin: 0; padding: 0; list-style: none; }
.hits li { position: relative; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 0 1.2rem; align-items: center; padding: 1.05rem .5rem 1.05rem .3rem; border-bottom: 1px solid var(--line); }
.hits li:hover { background: linear-gradient(90deg, #0000, var(--card) 12%, var(--card) 88%, #0000); }
.hits h2 { font-size: 1.3rem; font-weight: 800; font-stretch: 88%; word-spacing: 0; }
.hits h2 a { color: var(--ink); text-decoration-color: var(--hot); }
.hits h2 a:hover { color: var(--link); }
.hits h2 span { margin-left: .35rem; color: var(--soft); font-weight: 450; font-size: 1rem; font-stretch: 100%; }
.hits p { max-width: 46rem; }
.hits .what { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; margin-block: .15rem .3rem; }
.facts span { white-space: nowrap; }
.hits .said { color: var(--ink); font-weight: 700; }
.keep { min-width: 5.4rem; background: none; }
.keep[aria-pressed=true] { border-color: var(--ink); background: var(--ink); color: #240d12; }
#keep[aria-disabled=true] { opacity: .6; }
.from { display: flex; flex-wrap: wrap; gap: .7rem 1.2rem; align-items: center; padding-block: .9rem; border-bottom: 1px solid var(--edge); }
.none { padding-block: 2.5rem; }
.none p { font-size: 1.15rem; }
.none div { display: flex; flex-wrap: wrap; gap: .7rem; margin-top: 1rem; }
#more { margin-top: 1.5rem; }
@media (max-width: 62rem) {
  .head { grid-template-columns: minmax(0, 1fr); }
  .where { max-width: 33rem; }
  .where figcaption { text-align: left; }
  .find { display: block; }
  #open { display: inline-block; }
  #filters { display: none; }
  .choosing { overflow: hidden; }
  .choosing #filters { display: block; position: fixed; z-index: 5; inset: 0; padding: 1.2rem 1.25rem 7rem; background: var(--bg); }
  .choosing .title { display: flex; align-items: center; justify-content: space-between; margin-bottom: 1rem; font-weight: 850; font-stretch: 70%; font-size: 1.9rem; }
  #shut { font-size: 1rem; font-weight: 650; font-stretch: 100%; }
  .choosing #done { display: block; position: fixed; z-index: 6; inset: auto 0 0; min-height: 4.2rem; border: 0; border-radius: 0; background: var(--hot); color: #240d12; font-weight: 800; font-size: 1.15rem; }
  .row { min-height: 2.75rem; }
}
@media (max-width: 44rem) {
  .head h1 { font-size: 2.5rem; }
  .head .soft { font-size: .95rem; margin-top: .5rem; }
  .head { gap: .6rem; }
  .where canvas { height: 6.6rem; aspect-ratio: auto; }
  .ask { margin-top: .8rem; }
  .find { margin-top: .4rem; }
  #q { height: 3.3rem; padding-inline: 1rem; font-size: 1rem; }
  .bar { gap: .5rem .7rem; }
  .sum { width: 100%; justify-content: space-between; }
  #copy { display: none; } /* A phone has its own way to share a page. */
  .bar label { flex: 1; }
  .bar select { width: 100%; }
  .bar label span { position: absolute; clip-path: inset(50%); }
  .hits li { gap: 0 .9rem; padding-inline: 0; align-items: start; }
  .hits .t { margin-top: .2rem; }
  .hits li > div { display: contents; }
  .hits li .t { grid-row: 1 / 4; }
  .hits h2 { grid-column: 2; }
  .hits h2 span { display: block; margin: .1rem 0 0; font-size: .95rem; }
  .hits p { grid-column: 2 / 4; }
  .hits .facts { font-size: .95rem; }
  .keep { grid-column: 3; grid-row: 1; min-width: 0; padding-inline: .7rem; }
}"""

# What the page does with the data. It knows nothing about the page itself, so test_explore.py can run it by itself.
LOGIC = r"""const RESULTS = ['pass', 'update', 'older', 'untested'], SHARES = ['most', 'part', 'little'];
const DEFAULT = { q: '', result: [], blood: ['most'], kind: [], stars: 0, pushed: 0, list: false, fresh: false, saved: false, these: [], sort: '' };
const amount = share => share === '' || share >= 50 ? 'most' : share >= 10 ? 'part' : 'little';
const rowsOf = text => text.split('\n').slice(0, -1);
// The map's files and our results as one list. TRIED has the projects we have tried or listed, as the builder made them.
function gather(tried, most, partly) {
  const own = new Map(tried.map(t => [t.repo.toLowerCase(), t])), projects = [], seen = new Map();
  [...most, ...partly].forEach((line, i) => {
    const [region, hours, stars, repo, share = '', about = ''] = line.split('\t'), key = (repo || '').toLowerCase();
    if (!/^[\w.-]+\/[\w.-]+$/.test(key)) return;
    if (seen.has(key)) { if (share !== '') seen.get(key).share = Number(share); return; } // One can be in both files, and the second knows how much Blood it has
    const t = own.get(key);
    projects.push({ repo, key, n: i < most.length ? i : undefined, kind: Number(region), hours: Number(hours), stars: Number(stars), share: t?.share ?? (share === '' ? '' : Number(share)),
      about: t?.about ?? about, ours: t?.about !== undefined, result: t?.result ?? 'untested', said: t?.said ?? 'Not tried yet', listed: Boolean(t?.listed), page: t?.page, pushed: '', gained: 0 });
    seen.set(key, projects.at(-1));
  });
  for (const t of tried) if (!seen.has(t.repo.toLowerCase())) projects.push({ repo: t.repo, key: t.repo.toLowerCase(), kind: t.kind, hours: -Infinity, stars: t.stars ?? -1, share: t.share ?? '', about: t.about ?? '', ours: true, result: t.result, said: t.said, listed: t.listed, page: t.page, pushed: '', gained: 0 });
  for (const p of projects) p.words = `${p.repo} ${p.about}`.toLowerCase();
  return projects.sort((a, b) => b.stars - a.stars || (a.key < b.key ? -1 : 1));
}
function describe(projects, count, lines) { // The first line is a number, and then there's one line for each project of projects.txt
  if (lines.length === count + 1) for (const p of projects) if (p.n !== undefined && !p.ours) { p.about = lines[p.n + 1]; p.words = `${p.repo} ${p.about}`.toLowerCase(); }
}
function detail(projects, lines) {
  const by = new Map(projects.map(p => [p.key, p]));
  for (const line of lines.slice(1)) {
    const [name, , , , pushed, gained, share] = line.split('\t'), p = by.get(name.toLowerCase());
    if (!p) continue;
    if (/^\d{4}-\d\d-\d\d$/.test(pushed)) p.pushed = pushed;
    p.gained = Number(gained) || 0;
    if (p.share === '' && share) p.percent = Number(share);
  }
}
const MANY = 100; // Names in a link, so that it isn't too long for a browser or a message
// The filters as the end of an address, and back. Anything the address has that we don't know is left out.
// MINE has what this browser saved. The address names those projects, because nobody else's browser knows them.
// Saved projects show with any amount of Blood unless somebody chose one, so an address says it only if they did.
const usual = named => named ? SHARES : DEFAULT.blood;
function write(s, mine = new Set()) {
  const a = new URLSearchParams();
  if (s.q.trim()) a.set('q', s.q.trim());
  if (s.result.length) a.set('result', s.result.join(' '));
  if (s.blood.join() !== usual(s.saved || s.these.length).join()) a.set('blood', s.blood.join(' ') || 'none');
  if (s.kind.length) a.set('kind', s.kind.join(' '));
  for (const key of ['stars', 'pushed', 'sort']) if (s[key]) a.set(key, s[key]);
  for (const key of ['list', 'fresh']) if (s[key]) a.set(key, 1);
  if (s.saved || s.these.length) a.set('saved', (s.saved ? [...mine].slice(0, MANY) : s.these).join(' ') || 1);
  const text = String(a).replaceAll('%2F', '/'); // Older Safaris don't have a.size
  return text && '?' + text;
}
function readAddress(text, allowed, mine = new Set()) {
  const a = new URLSearchParams(text), some = (key, known) => { const has = (a.get(key) || '').split(' '); return known.filter(one => has.includes(String(one))); };
  const one = (key, known) => known.find(value => String(value) === a.get(key));
  const names = [...new Set((a.get('saved') || '').toLowerCase().split(' ').filter(name => /^[\w.-]+\/[\w.-]+$/.test(name)))].slice(0, MANY);
  const own = a.get('saved') === '1' || names.length > 0 && [...mine].slice(0, MANY).sort().join() === [...names].sort().join(); // Our own address, after a reload
  return { q: (a.get('q') || '').slice(0, 300), result: some('result', RESULTS), blood: a.get('blood') === 'none' ? [] : some('blood', SHARES).length ? some('blood', SHARES) : [...usual(own || names.length)], kind: some('kind', allowed.kind),
    stars: one('stars', allowed.stars) || 0, pushed: one('pushed', allowed.pushed) || 0, sort: one('sort', allowed.sort) || '', list: a.get('list') === '1', fresh: a.get('fresh') === '1', saved: own, these: own ? [] : names };
}
const before = (day, days) => new Date(Date.parse(day + 'T00:00Z') - days * 864e5).toISOString().slice(0, 10);
const BY = { gained: (a, b) => b.gained - a.gained, pushed: (a, b) => a.pushed < b.pushed ? 1 : a.pushed > b.pushed ? -1 : 0, new: (a, b) => b.hours - a.hours, stars: (a, b) => b.stars - a.stars, name: (a, b) => { const [x, y] = [a, b].map(p => p.key.split('/').reverse().join('/')); return x < y ? -1 : x > y ? 1 : 0; } };
// What to show, and for every choice how many it would show with the other filters as they are.
function choose(found, s, { saved, day, since }) {
  const since_ = s.pushed ? before(day, s.pushed) : '', tests = [
    ['result', p => !s.result.length || s.result.includes(p.result)],
    ['blood', p => s.blood.includes(amount(p.share))],
    ['kind', p => !s.kind.length || s.kind.includes(p.kind)],
    ['stars', p => p.stars >= s.stars || !s.stars],
    ['pushed', p => !s.pushed || p.pushed >= since_],
    ['list', p => !s.list || p.listed],
    ['fresh', p => !s.fresh || p.hours > since],
    ['saved', p => !s.saved || saved.has(p.key)],
    ['these', p => !s.these.length || s.these.includes(p.key)]];
  const hits = [], counts = { result: {}, blood: {}, kind: {}, list: 0, fresh: 0, saved: 0 }, without = {}, add = (box, key) => { box[key] = (box[key] || 0) + 1; };
  for (const p of found) {
    const failed = [];
    for (const [name, test] of tests) if (!test(p)) { failed.push(name); if (failed.length > 1) break; }
    if (failed.length > 1) continue;
    const only = failed[0], other = name => !only || only === name;
    if (!only) hits.push(p); else add(without, only);
    if (other('result')) add(counts.result, p.result);
    if (other('blood')) add(counts.blood, amount(p.share));
    if (other('kind')) add(counts.kind, p.kind);
    if (other('list') && p.listed) counts.list++;
    if (other('fresh') && p.hours > since) counts.fresh++;
    if (other('saved') && saved.has(p.key)) counts.saved++;
  }
  if (BY[s.sort]) hits.sort(BY[s.sort]);
  return { hits, counts, without };
}
// What a browser remembers about saved projects: their results on this release, and on the one before it that it saw.
function remember(old, blood, results) {
  const fine = one => one && typeof one.blood === 'string' && one.results && typeof one.results === 'object', now = fine(old?.now) ? old.now : null, before = fine(old?.before) ? old.before : null;
  if (!now || now.blood === blood) return { now: { blood, results }, before };
  return { now: { blood, results }, before: now };
}
// A project that hasn't been tried on both says nothing.
const changed = ({ now, before }) => !before ? [] : Object.entries(now.results).filter(([name, result]) => result !== 'untested' && Object.hasOwn(before.results, name) && ['pass', 'update', 'older'].includes(before.results[name]) && before.results[name] !== result).map(([name, result]) => [name, before.results[name], result]);
"""

SCRIPT = r"""const $ = id => document.getElementById(id), DATA = JSON.parse($('data').textContent), STEP = DATA.step;
const number = n => Number(n).toLocaleString('en-US'), count = (n, one) => `${number(n)} ${one}${n === 1 ? '' : 's'}`;
const make = (tag, text, cls) => { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; };
const boxes = [...document.querySelectorAll('#filters input')], allowed = { kind: DATA.kinds.map((_, i) => i), stars: DATA.stars, pushed: DATA.days, sort: [...$('sort').options].map(o => o.value).filter(Boolean) };
const still = matchMedia('(prefers-reduced-motion: reduce)'), narrow = matchMedia('(max-width: 62rem)');
let projects = [], limit = STEP, ready = false, dated = 'loading', hits = [], found = { hits: [], close: false }, asked = null, typed = 0;

// Saved projects stay in this browser.
const KEY = 'awesome-blood:saved';
function kept() { try { const list = JSON.parse(localStorage.getItem(KEY)); return new Set(Array.isArray(list) ? list.filter(name => typeof name === 'string') : []); } catch { return new Set(); } }
let saved = kept(), state = readAddress(location.search, allowed, saved);
function save(p) {
  saved = kept(); // Another tab can have changed it
  if (!saved.delete(p.key)) saved.add(p.key);
  try { localStorage.setItem(KEY, JSON.stringify([...saved])); } catch { saved = kept(); return false; }
  return true;
}
addEventListener('storage', e => { if (e.key === KEY) { saved = kept(); again(true); } });

function row(p) {
  if (p.row) { p.row.sync(); return p.row; }
  const li = p.row = make('li'), [owner, name] = p.repo.split('/'), tube = make('span', '', `t small ${p.result}`), box = make('div'), title = make('h2'), link = make('a', name), what = make('p', '', 'soft what'), facts = make('p', '', 'soft facts'), keep = make('button', '', 'keep');
  tube.append(make('i')); tube.setAttribute('aria-hidden', 'true'); tube.style.setProperty('--cap', DATA.caps[p.kind]);
  link.href = p.page ? `../projects/${p.page}/` : '../projects/any/#' + p.repo;
  title.append(link, ' ', make('span', owner)); keep.type = 'button';
  keep.addEventListener('click', () => {
    const done = save(p);
    if (state.saved) again(true); else { li.sync(); tally(); picked(); }
    if (!done) { $('note').hidden = false; $('note').textContent = "This browser doesn't let us save projects."; }
  });
  li.sync = () => {
    const share = p.share === '' ? p.percent : p.share, on = saved.has(p.key);
    what.textContent = p.about; what.hidden = !p.about;
    facts.replaceChildren(make('span', p.result === 'untested' ? p.said : DATA.says[p.result], 'said'), ...[p.stars >= 0 && count(p.stars, 'star'), state.sort === 'gained' && p.gained > 0 && `+${number(p.gained)} since the last count`, share !== undefined && `${share}% Blood`, DATA.kinds[p.kind],
      p.pushed && `pushed ${new Date(p.pushed + 'T00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })}`, p.listed && 'on our list'].filter(Boolean).flatMap(text => [' \u00b7 ', make('span', text)]));
    keep.textContent = on ? 'Saved' : 'Save'; keep.setAttribute('aria-pressed', String(on)); keep.setAttribute('aria-label', `Save ${p.repo}`);
  };
  li.addEventListener('pointerenter', () => whale.point(p)); li.addEventListener('pointerleave', () => whale.point(null));
  link.addEventListener('focus', () => whale.point(p)); link.addEventListener('blur', () => whale.point(null));
  box.append(title, what, facts); li.append(tube, box, keep); li.sync();
  return li;
}
const NAMES = { result: 'any result', blood: 'any amount of Blood', kind: 'every kind', stars: 'any number of stars', pushed: 'any last push', list: 'projects off our list', fresh: 'older projects', saved: "projects you haven't saved", these: "projects that aren't in the link" };
const wider = { result: [], blood: SHARES, kind: [], stars: 0, pushed: 0, list: false, fresh: false, saved: false, these: [] };
function nothing(without) {
  const box = make('div', '', 'none'), ways = make('div'), change = (text, next) => { const b = make('button', text); b.type = 'button'; b.addEventListener('click', () => { clearTimeout(typed); typed = 0; state = { ...state, ...next }; again(); $('q').focus(); }); ways.append(b); };
  box.append(make('p', state.saved && !saved.size ? 'You have no saved projects yet. Press Save next to one, and it stays in this browser.' : state.q.trim() && !found.hits.length ? `No project has “${state.q.trim()}” in its name or description.` : 'Nothing matches all of these filters.'));
  for (const [name, n] of Object.entries(without).sort((a, b) => b[1] - a[1]).slice(0, 3)) change(`Show ${NAMES[name]} (${number(n)})`, { [name]: wider[name] });
  change('Clear all', { ...DEFAULT, sort: state.sort });
  box.append(ways);
  return box;
}
let counts = null;
const linked = () => projects.filter(p => state.these.includes(p.key));
function tally() {
  counts.saved = choose(found.hits, state, setting()).counts.saved;
  for (const box of boxes) {
    const n = (box.name in DEFAULT && Array.isArray(DEFAULT[box.name]) ? counts[box.name][box.value] : counts[box.name]) || 0, label = box.closest('label');
    label.querySelector('b').textContent = number(n); label.classList.toggle('zero', !n);
  }
}
const setting = () => ({ saved, day: DATA.day, since: DATA.since });
function active() { return state.result.length + state.kind.length + (state.blood.join() !== 'most') + (state.these.length > 0) + ['stars', 'pushed', 'list', 'fresh', 'saved'].filter(key => state[key]).length; }
function controls() {
  if (!typed && $('q').value.trim() !== state.q.trim()) $('q').value = state.q; // Someone can be typing while the files load
  for (const box of boxes) box.checked = Array.isArray(DEFAULT[box.name]) ? state[box.name].map(String).includes(box.value) : state[box.name];
  $('stars').value = state.stars; $('pushed').value = state.pushed; 
  // Without a search the best match is the one with the most stars.
  const [best, stars] = $('sort').options, typed_ = Boolean(state.q.trim());
  best.textContent = typed_ ? 'Best match' : 'Most stars'; stars.hidden = stars.disabled = !typed_;
  $('sort').value = typed_ || state.sort !== 'stars' ? state.sort : '';
  const n = active(), name = box => [...box.nextElementSibling.childNodes].filter(one => one.nodeType === 3).map(one => one.data).join('').trim();
  $('active').textContent = [...boxes.filter(box => box.checked).map(name), state.stars && `${state.stars} or more stars`, state.pushed && `Pushed in the ${$('pushed').selectedOptions[0].textContent.toLowerCase()}`, state.these.length && 'Projects from a link'].filter(Boolean).join(' \u00b7 ');
  $('open').textContent = n ? `Filters (${n})` : 'Filters'; $('clear').hidden = !n && !state.q;
}
// The line above a list that came with a link.
function picked() {
  if ($('from').hidden = !state.these.length) return;
  const there = linked(), gone = state.these.length - there.length, left = there.filter(p => !saved.has(p.key)).length;
  const words = !there.length ? "None of the projects in this link are on this site now." : `${count(there.length, 'project')} picked by whoever made this link.${gone ? ` ${number(gone)} more ${gone === 1 ? "isn't" : "aren't"} on this site now.` : ''}`;
  const all = there.length && !left ? words + ' All of them are saved in this browser.' : words, line = $('from').querySelector('p');
  if (line.textContent !== all) line.textContent = all; // A screen reader says it again after every change
  $('keep').textContent = left ? 'Save all in this browser' : 'All saved'; $('keep').setAttribute('aria-disabled', String(!left)); $('keep').hidden = !there.length;
}
// `keep` leaves the list as long as it was, for changes that the reader didn't ask for.
function show(keep) {
  controls();
  if (!ready) return;
  const late = state.pushed || ['gained', 'pushed'].includes(state.sort);
  if (late && dated === 'loading') { $('hits').replaceChildren(); $('none').replaceChildren(); $('more').hidden = true; $('count').textContent = 'Loading the dates\u2026'; return; }
  if (!keep) limit = STEP;
  if (asked !== state.q) { found = search(projects, state.q, true); asked = state.q; }
  const got = choose(found.hits, state, setting());
  hits = got.hits; counts = got.counts;
  tally();
  // Only what changed is moved, so a link in the list keeps its focus.
  const next = hits.slice(0, limit).map(row), list = $('hits');
  let same = 0;
  while (next[same] && list.children[same] === next[same]) same++;
  while (list.children.length > same) list.lastElementChild.remove();
  list.append(...next.slice(same));
  $('none').replaceChildren(...hits.length ? [] : [nothing(got.without)]);
  picked();
  const unknown = state.pushed && state.blood.some(one => one !== 'most');
  $('note').hidden = !found.close && !unknown && !(late && dated === 'failed');
  $('note').textContent = [late && dated === 'failed' && "The dates and new stars didn't load. Reload the page to try again.", found.close && 'Nothing has all of those words. These come close.', unknown && "We don't know the last push of projects that are less than half Blood, so they're left out."].filter(Boolean).join(' ');
  $('count').replaceChildren(make('strong', number(hits.length)), hits.length === 1 ? ' project' : ' projects');
  $('done').textContent = `Show ${count(hits.length, 'project')}`;
  $('more').hidden = next.length >= hits.length;
  whale.light(hits);
}
function again(keep) { const to = location.pathname + write(state, saved); if (to !== location.pathname + location.search) history.replaceState(null, '', to); show(keep); }

// A small copy of the whale on the map. Each project is at the end of its own vessel.
const whale = {
  canvas: $('whale'), nodes: null, spots: null, glow: null, want: null, ring: null, frame: 0,
  async grow(mark, most) {
    const lines = rowsOf(await get('vessels.txt')).map(line => line.split(' ').map(Number)), [x, y, z, arteries, check] = lines.shift();
    if (String(check) !== mark || lines.length !== arteries + most) return; // Files of different weeks don't fit
    const turn = .18, flat = (a, b, c) => [a * Math.cos(turn) + c * Math.sin(turn), b], at = [[x, y, z]], ends = [];
    for (const [from, steps, cx, cy, cz, tx, ty, tz] of lines) {
      const a = at[from], c = [cx, cy, cz], b = [tx, ty, tz];
      for (let i = 1; i <= steps; i++) { const s = i / steps, n = 1 - s; at.push([0, 1, 2].map(q => a[q] * n * n + c[q] * 2 * n * s + b[q] * s * s)); }
      ends.push(at.length - 1);
    }
    this.nodes = at.map(p => flat(...p)); this.spots = new Map();
    const xs = this.nodes.map(p => p[0]), ys = this.nodes.map(p => p[1]), ends_ = list => list.reduce(([a, b], n) => [Math.min(a, n), Math.max(b, n)], [Infinity, -Infinity]);
    this.wide = ends_(xs); this.high = ends_(ys);
    for (const p of projects) if (p.n !== undefined) this.spots.set(p, this.nodes[ends[arteries + p.n]]);
    this.all = [...this.spots.keys()]; this.glow = new Float32Array(this.all.length); this.want = new Float32Array(this.all.length);
    this.size(); $('where').hidden = false; this.size(); this.light(hits);
    new ResizeObserver(() => { this.size(); this.draw(); }).observe(this.canvas);
  },
  size() {
    const box = this.canvas.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1);
    if (!box.width) return;
    this.canvas.width = box.width * d; this.canvas.height = box.height * d;
    const [left, right] = this.wide, [low, top] = this.high, edge = 9 * d, k = Math.min((this.canvas.width - 2 * edge) / (right - left), (this.canvas.height - 2 * edge) / (top - low));
    const space = narrow.matches ? (this.canvas.width - (right - left) * k) / 2 : edge;
    this.place = ([x, y]) => [this.canvas.width - space - (right - x) * k, this.canvas.height / 2 - (y - (top + low) / 2) * k];
    // The body doesn't change, so it's drawn once.
    const back = this.back = document.createElement('canvas'), g = back.getContext('2d');
    back.width = this.canvas.width; back.height = this.canvas.height; g.fillStyle = '#8f525766';
    for (const p of this.nodes) { const [x, y] = this.place(p); g.fillRect(x, y, 1.2 * d, 1.2 * d); }
  },
  light(hits) {
    if (!this.spots) return;
    const on = new Set(hits);
    let n = 0;
    this.all.forEach((p, i) => { this.want[i] = on.has(p) ? 1 : 0; n += this.want[i]; });
    this.said = !hits.length ? '' : n === hits.length ? n === 1 ? 'On the map' : `All ${number(n)} on the map` : `${number(n)} of ${number(hits.length)} on the map`;
    this.say(); this.start = performance.now(); this.from = this.glow.slice();
    cancelAnimationFrame(this.frame);
    const step = now => { const s = still.matches ? 1 : Math.min(1, (now - this.start) / 450), e = 1 - (1 - s) ** 3; this.glow.forEach((_, i) => { this.glow[i] = this.from[i] + (this.want[i] - this.from[i]) * e; }); this.draw(); if (s < 1) this.frame = requestAnimationFrame(step); };
    this.frame = requestAnimationFrame(step);
  },
  draw() {
    if (!this.back) return;
    const g = this.canvas.getContext('2d'), d = Math.min(2, devicePixelRatio || 1), few = Math.min(1, 60 / (1 + hits.length));
    g.clearRect(0, 0, this.canvas.width, this.canvas.height); g.drawImage(this.back, 0, 0); g.fillStyle = '#ff5f52';
    this.all.forEach((p, i) => {
      if (this.glow[i] < .02) return;
      const [x, y] = this.place(this.spots.get(p)), r = d * Math.min(8, .9 + 2.6 * few + .16 * Math.sqrt(Math.max(0, p.stars)));
      g.globalAlpha = this.glow[i] * (.55 + .45 * few); g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    });
    g.globalAlpha = 1;
    const spot = this.ring && this.spots.get(this.ring);
    if (spot) { const [x, y] = this.place(spot); g.strokeStyle = '#f6ece2'; g.lineWidth = 2 * d; g.beginPath(); g.arc(x, y, 8 * d, 0, 7); g.stroke(); }
  },
  say(text) { const said = text || this.said; $('said').textContent = said ? said + ' \u00b7 ' : ''; },
  point(p) { if (!this.spots || this.ring === p) return; this.ring = p; this.say(p && (this.spots.has(p) ? p.repo.split('/')[1] : `${p.repo.split('/')[1]} isn't on the map`)); this.draw(); },
  near(e) {
    if (!this.spots) return null;
    const box = this.canvas.getBoundingClientRect(), d = this.canvas.width / box.width, x = (e.clientX - box.left) * d, y = (e.clientY - box.top) * d;
    let best = null, least = 14 * d;
    this.all.forEach((p, i) => { if (!this.want[i]) return; const [a, b] = this.place(this.spots.get(p)), away = Math.hypot(a - x, b - y) - Math.min(4, Math.sqrt(Math.max(0, p.stars)) * .1) * d; if (away < least) { least = away; best = p; } });
    return best;
  }
};
whale.canvas.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; const p = whale.near(e); whale.canvas.style.cursor = p ? 'pointer' : ''; whale.point(p); });
whale.canvas.addEventListener('pointerleave', () => whale.point(null));
whale.canvas.addEventListener('click', e => { const p = whale.near(e); if (p) location.href = '../map/#' + p.repo; });

$('q').addEventListener('input', () => { clearTimeout(typed); typed = setTimeout(() => { typed = 0; state.q = $('q').value; again(); }, 120); });
$('filters').addEventListener('change', () => {
  const was = state.saved;
  for (const key of Object.keys(DEFAULT)) {
    const mine = boxes.filter(box => box.name === key);
    if (!mine.length) continue;
    state[key] = Array.isArray(DEFAULT[key]) ? mine.filter(box => box.checked).map(box => key === 'kind' ? Number(box.value) : box.value) : mine[0].checked;
  }
  if (state.saved && !was) { state.these = []; if (state.blood.join() === 'most') state.blood = [...SHARES]; } // Whoever wants their saved projects wants all of them
  state.stars = Number($('stars').value); state.pushed = Number($('pushed').value);
  again();
});
$('sort').addEventListener('change', () => { state.sort = $('sort').value; again(); });
$('clear').addEventListener('click', () => { clearTimeout(typed); typed = 0; state = { ...DEFAULT, sort: state.sort }; again(); $('q').focus({ preventScroll: true }); });
$('more').addEventListener('click', () => { const next = $('hits').children.length; limit += STEP; show(true); $('hits').children[next]?.querySelector('a').focus(); });
$('copy').addEventListener('click', async () => {
  let text = state.saved && saved.size > MANY ? `Copied the first ${MANY}` : 'Link copied';
  try { await navigator.clipboard.writeText(location.href); } catch { text = 'Copy it from the address bar'; }
  $('copy').textContent = text; setTimeout(() => { $('copy').textContent = 'Copy link'; }, 2000);
});
$('keep').addEventListener('click', () => {
  if ($('keep').getAttribute('aria-disabled') === 'true') return;
  const now = kept();
  for (const p of linked()) now.add(p.key);
  try { localStorage.setItem(KEY, JSON.stringify([...now])); } catch { $('from').querySelector('p').textContent = "This browser doesn't let us save projects."; return; }
  saved = now;
  show(true);
});
// On a small screen the filters cover the page until they're done.
function choosing(on) {
  document.body.classList.toggle('choosing', on); $('open').setAttribute('aria-expanded', String(on));
  for (const e of [document.querySelector('nav'), document.querySelector('.head'), document.querySelector('.ask'), $('results'), document.querySelector('footer')]) if (e) e.inert = on;
  (on ? $('shut') : $('open')).focus({ preventScroll: true });
}
$('open').addEventListener('click', () => choosing(true));
for (const id of ['done', 'shut']) $(id).addEventListener('click', () => choosing(false));
addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('choosing')) choosing(false); });
narrow.addEventListener('change', () => { if (!narrow.matches && document.body.classList.contains('choosing')) choosing(false); });
// Coming back to the page puts the reader where they were.
const back = history.state;
addEventListener('pagehide', () => { if (ready) history.replaceState({ limit, y: scrollY }, ''); });

const get = name => fetch('../map/' + name, { cache: 'no-cache' }).then(r => r.ok ? r.text() : Promise.reject(new Error(name)));
async function load() {
  $('failed').hidden = true;
  const first = $('count').innerHTML;
  if (location.search) { $('hits').hidden = true; $('count').textContent = 'Loading the projects\u2026'; }
  let most, lines;
  try {
    // A search needs the descriptions too, but the names are enough if they don't load.
    const [whole, partly, about] = (await Promise.all([get('projects.txt'), get('partly.txt'), get('about.txt').catch(() => '')])).map(rowsOf);
    most = whole.length; lines = about; projects = gather(DATA.tried, whole, partly); describe(projects, most, about); asked = null; ready = true;
    if (back?.limit > STEP) limit = back.limit;
    $('hits').replaceChildren(); $('hits').hidden = false; show(true);
    if (back?.y) scrollTo(0, back.y);
  } catch { $('failed').hidden = false; $('hits').hidden = false; $('count').innerHTML = first; return; }
  const there = scrollY;
  await get('details.tsv').then(rowsOf).then(rows => { detail(projects, rows); dated = 'here'; }).catch(() => { dated = 'failed'; });
  show(true);
  if (back?.y > there && scrollY === there) scrollTo(0, back.y); // The list was waiting for the dates, and nobody has scrolled since
  if (lines.length) whale.grow(lines[0], most).catch(() => {});
}
$('retry').addEventListener('click', load);
if (state.saved) history.replaceState(history.state, '', location.pathname + write(state, saved)); // The home page's link has no names
controls();
load();"""


def boxes(name, choices):
    """Checkboxes with the count that they'd show. The script fills in the rest of the counts."""
    return "".join(f'<label class="row"><input type="checkbox" name="{name}" value="{value}"{" checked" if on else ""}><span>{label}</span><b>{"" if n is None else f"{n:,}"}</b></label>\n' for value, label, on, n in choices)


def pages(root, world, blood, day, answers, page, own):
    """The page, by path. OWN has the lowercase names of projects with a page, and the name as it's written."""
    rows, near = world["rows"], [p for p in world["all"] if everything.mostly(p)]
    said = lambda p: p["said"] if p["result"] == "untested" else answers[p["result"]][0]
    tried = []
    for p in rows:
        one = {"repo": p["repo"], "result": p["result"], "listed": p["listed"], "kind": everything.REGIONS.index(p["kind"])}
        if p["repo"].lower() in own:
            one["page"] = own[p["repo"].lower()]
        if p["result"] == "untested":
            one["said"] = p["said"]
        if p["share"] is not None:
            one["share"] = p["share"]
        if p["listed"]:  # Our own words. The map has the others.
            one |= {"about": site_pages.words(p["about"]), "stars": p["stars"]}
        tried.append(one)
    data = {"blood": blood, "step": FIRST, "kinds": everything.REGIONS, "caps": site_pages.CAPS, "says": {s: a[0] for s, a in answers.items()}, "stars": STARS, "days": [d for d, _ in DAYS], "day": world["day"], "since": world["since"], "tried": tried}
    data = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    first = ""
    for p in sorted((p for p in near), key=lambda p: (-(-1 if p["stars"] is None else p["stars"]), p["repo"].lower()))[:FIRST]:
        owner, name = p["repo"].split("/")
        facts = [f'{p["stars"]:,} star{"" if p["stars"] == 1 else "s"}' if p["stars"] is not None else "", p["kind"], "on our list" if p["listed"] else ""]
        first += (f'<li><span class="t small {p["result"]}" style="--cap:{site_pages.CAPS[everything.REGIONS.index(p["kind"])]}" aria-hidden="true"><i></i></span><div><h2><a href="../{project_pages.address(p["repo"], own)}">{html.escape(name)}</a> <span>{html.escape(owner)}</span></h2>'
                  f'<p class="soft what">{p["about"]}</p><p class="soft facts"><span class="said">{said(p)}</span>{"".join(f" · <span>{f}</span>" for f in facts if f)}</p></div></li>\n')
    labels = {**{s: a[0] for s, a in answers.items()}, "untested": "No check result"}
    number = lambda key, value: sum(p[key] == value for p in near)
    shares = [(k, f'{name} <span class="soft">{what}</span>', k == "most", len(near) if k == "most" else sum(p["share"] is not None and everything.amount(p["share"]) == k for p in world["all"])) for k, name, what, _ in everything.SHARES]
    results = boxes("result", [(s, labels[s], False, number("result", s)) for s in site_pages.ORDER])
    kinds = boxes("kind", [(i, f'<i class="cap" style="--cap:{site_pages.CAPS[i]}"></i>{kind}', False, number("kind", kind)) for i, kind in enumerate(everything.REGIONS)])
    only = boxes("list", [(1, "On our list", False, number("listed", True))]) + boxes("fresh", [(1, "New this week", False, number("new", True))]) + boxes("saved", [(1, "Saved in this browser", False, 0)])
    stars = "".join(f'<option value="{n}">{n} or more</option>' for n in STARS)
    days = "".join(f'<option value="{d}">{name}</option>' for d, name in DAYS)
    sorts = "".join(f'<option value="{key}">{name}</option>' for key, name in SORTS)
    body = f"""<noscript><style>.ask, .where, #filters, .bar > :not(.sum, #active), #more {{ display: none !important; }}</style></noscript>
<div class="head"><div><h1>Explore Blood projects</h1>
<p class="soft">The colour of a cap is the kind of project. A full tube passes <code>blood check</code> on {blood}, which looks at types and ownership only. Being here isn't a recommendation.</p></div>
<figure class="where" id="where" hidden><canvas id="whale" role="img" aria-label="A small picture of the whale map, with the projects found lit up"></canvas><figcaption class="soft"><span id="said"></span><a href="../map/">Open the map</a></figcaption></figure></div>
<div class="ask"><input id="q" type="search" maxlength="300" autocomplete="off" spellcheck="false" placeholder="Search by name or what it does" aria-label="Search Blood projects"></div>
<div class="find">
<form id="filters" aria-label="Filters" onsubmit="return false">
<div class="title">Filters<button id="shut" type="button">Close</button></div>
<fieldset><legend>Result on {blood}</legend>
{results}</fieldset>
<fieldset><legend>How much Blood</legend>
{boxes("blood", shares)}</fieldset>
<fieldset><legend>Kind</legend>
{kinds}</fieldset>
<fieldset><legend>Only show</legend>
{only}</fieldset>
<label class="pick">Stars<select id="stars"><option value="0">Any number</option>{stars}</select></label>
<label class="pick">Last push, before the map of {world["day"]}<select id="pushed"><option value="0">Any time</option>{days}</select></label>
<button id="done" type="button">Show projects</button>
</form>
<section id="results" aria-label="Projects">
<div class="bar"><div class="sum"><p id="count" role="status"><strong>{len(near):,}</strong> projects</p><button id="clear" type="button" hidden>Clear all</button></div><button id="open" type="button" aria-expanded="false" aria-controls="filters">Filters</button><label><span>Sort by</span><select id="sort" aria-label="Sort by"><option value="">Most stars</option><option value="stars" hidden>Most stars</option>{sorts}</select></label><button id="copy" type="button">Copy link</button><p id="active" class="soft">Mostly Blood</p></div>
<p id="note" class="soft" role="status" hidden></p>
<div id="from" class="from" hidden><p role="status"></p><button id="keep" type="button">Save all in this browser</button></div>
<div id="failed" class="none" hidden><p>The list of projects didn't load. These are the most popular ones.</p><div><button id="retry" type="button">Try again</button></div></div>
<ul id="hits" class="hits">
{first}</ul>
<div id="none"></div>
<button id="more" type="button" hidden>Show more</button>
</section></div>
<script id="data" type="application/json">{data}</script>"""
    about = f"Search and filter {len(near):,} projects written in the Blood programming language: by result on Blood {blood}, kind, stars, last push and how much Blood they have."
    return {root / WHERE / "index.html": page(WHERE, f"Explore {len(near):,} Blood projects", about, body, site_pages.SEARCH_SCRIPT + LOGIC + SCRIPT, style=STYLE)}
