// The village: houses and groups from D (made by page.py), where they stand from scene.js, what is happening now from live.js.
const F = D.feats, E = D.edges, real = F.filter(f => !f.place), TOWN = F.length - 1, LAB = F.findIndex(f => f.look == 'laboratory');
F.forEach(f => { f.base = f.st; f.files = []; f.changed = []; f.w = wide(f); });
const needs = i => E.filter(e => e.a == i).map(e => e.b), helps = i => E.filter(e => e.b == i).map(e => e.a);
const TOP = 60, LOW = 14, SIDE = 476, WIDE = 760, PAD = 24;
const HUE = { needs: '#1f55c4', helps: '#b5267f', me: '#ffd21f' }, PALE = { needs: '#a5cdf3', helps: '#eac2df' };
const later = (i, k) => F[i].st == 'planned' || F[k].st == 'planned';
const bond = (how, i, k) => how == 'both' ? 'needed and helped' : `${later(i, k) ? 'will be' : 'is'} ${how == 'needs' ? 'needed' : 'helped'}`;  // what house i, that someone points at, has to do with house k
function reason(i, k) {  // in the close-up of house i: what house k gives to it or gets from it
  const say = (verb, e) => e && e.why ? `${later(i, k) ? `will ${verb}` : verb + 's'} ${e.why}` : '';
  return [say('give', E.find(e => e.a == i && e.b == k)), say('get', E.find(e => e.a == k && e.b == i))].filter(Boolean).join(' and ');
}
const stars = F.map((_, i) => i).filter(i => helps(i).length > 2).sort((a, b) => helps(b).length - helps(a).length).slice(0, 3), star = i => stars.includes(i);  // the three that help the most others
function main(i) {  // the four links that stand out: the first of each side, then the strongest (page.py sorts them)
  const all = E.filter(e => e.a == i || e.b == i), first = [all.find(e => e.a == i), all.find(e => e.b == i)].filter(Boolean);
  return [...new Set([...first, ...all].map(e => e.a == i ? e.b : e.a))].slice(0, 4);
}
function linked(i) {  // {house: how house i is linked to it}
  const t = {};
  needs(i).forEach(k => t[k] = 'needs'); helps(i).forEach(k => t[k] = t[k] ? 'both' : 'helps');
  return t;
}

// ---- the parts that stand still
const page = (w, h) => { const k = document.createElement('canvas'); k.width = w; k.height = h; return k.getContext('2d'); };
let art = {};
function ground(i, mark, thin) {  // the plot of a house without its building; `mark` puts a colored ring around it
  const key = i + (mark || '') + (thin ? ' thin' : ''), f = F[i];
  if (art[key]) return art[key];
  const draw = hue => { const c = page(f.w + 24, 64); plot(c, f.w / 2 + 12, 12, f.w, i == TOWN ? 'square' : f.st, i + 1, hue, thin); return c.canvas; };
  if (mark != 'both') return art[key] = draw(HUE[mark]);
  const c = page(f.w + 24, 64), w = f.w / 2 + 12;
  c.drawImage(draw(HUE.needs), 0, 0, w, 64, 0, 0, w, 64); c.drawImage(draw(HUE.helps), w, 0, w, 64, w, 0, w, 64);
  return art[key] = c.canvas;
}
function square(c, b) {  // the paved square of a group, or of one side of the close-up
  const r = 8, base = b.kind ? PALE[b.kind] : '#dcc8a0', kerb = b.kind ? HUE[b.kind] : '#a98d5e';
  const out = (x, y) => Math.hypot(Math.max(b.x + r - x, 0, x - b.x - b.w + r), Math.max(b.y + r - y, 0, y - b.y - b.h + r)) - r;
  for (let y = Math.floor(b.y) - 3; y < b.y + b.h + 3; y++) for (let x = Math.floor(b.x) - 3; x < b.x + b.w + 3; x++) {
    const d = out(x, y); if (d <= 2) dot(c, d > 0 ? kerb : base, x, y);
  }
  for (let y = Math.ceil(b.y) + 5; y < b.y + b.h - 5; y += 7) for (let x = Math.ceil(b.x) + 5; x < b.x + b.w - 7; x += 9) {  // some flat stones
    const n = rnd(x, y), u = x + n * 40 % 5 | 0, v = y + n * 70 % 4 | 0; if (n < .4) continue;
    dot(c, 'rgba(70,45,10,.12)', u, v + 1, n > .7 ? 4 : 3, 2); dot(c, 'rgba(255,255,255,.3)', u, v, n > .7 ? 4 : 3, 2);
  }
}
function lane(c, b) {  // from the houses on one side to the one in the middle; the arrows say who helps whom
  const [x0, y] = b.from, x1 = b.to[0];
  dot(c, HUE[b.kind], x0, y - 8, x1 - x0, 16); dot(c, PALE[b.kind], x0, y - 6, x1 - x0, 12);
  for (let x = x0 + 9; x < x1 - 8; x += 10) for (let k = 0; k < 4; k++) for (const v of [k - 4, 3 - k]) dot(c, HUE[b.kind], x + k, y + v, 3, 1);
}
const turf = (() => {  // grass, with a few flowers
  const c = page(160, 160); dot(c, '#7fbd63', 0, 0, 160, 160);
  for (let i = 0; i < 700; i++) dot(c, i % 3 ? '#77b45c' : '#8ac86f', rnd(i, 11) * 160, rnd(i, 12) * 160, 1 + i % 2, 1);
  for (let i = 0; i < 42; i++) { const x = 4 + rnd(i, 13) * 150 | 0, y = 4 + rnd(i, 14) * 150 | 0; dot(c, '#5c9a47', x, y, 1, 3); dot(c, '#5c9a47', x + 2, y - 1, 1, 4); dot(c, '#5c9a47', x + 4, y + 1, 1, 2); }
  for (let i = 0; i < 13; i++) { const x = 4 + rnd(i, 15) * 150 | 0, y = 4 + rnd(i, 16) * 150 | 0, q = ['#ffffff', '#ffe066', '#ffb3cf'][i % 3]; dot(c, q, x - 1, y, 3, 1); dot(c, q, x, y - 1, 1, 3); dot(c, i % 3 == 1 ? '#e08a1e' : '#ffd24a', x, y); }
  return c.canvas;
})();
function taken(s) {  // the parts of the ground that are in use
  const free = p => !s.boxes.some(b => p[0] > b.x && p[0] < b.x + b.w && p[1] > b.y && p[1] < b.y + b.h);
  const alone = F.flatMap((f, i) => s.spots[i] && free(s.spots[i]) ? [{ x: s.spots[i][0] - f.w / 2, y: s.spots[i][1] - 20, w: f.w, h: 90 }] : []);
  return [...s.boxes, ...alone, ...(s.lanes || []).map(l => ({ x: l.from[0], y: l.from[1] - 8, w: l.to[0] - l.from[0], h: 16 }))];
}
function wood(s, w, h) {  // where trees stand: never close to a house, a square or a lane
  const full = taken(s), trees = [];
  for (let j = Math.floor(-h / 38); j * 38 < s.h + h; j++) for (let i = Math.floor(-w / 44); i * 44 < s.w + w; i++) {
    const x = i * 44 + rnd(i, j) * 20 | 0, y = j * 38 + rnd(j, i + 7) * 14 | 0;
    if (rnd(i + 90, j + 40) < .5 && !full.some(b => x > b.x - 17 && x < b.x + b.w + 17 && y > b.y - 17 && y < b.y + b.h + 34)) trees.push([x, y, rnd(i + 5, j)]);
  }
  return trees;
}
const empty = b => b.kind && !scene.lanes.some(g => g.kind == b.kind);  // a side of the close-up without houses
function layer() {  // everything that stands still, as large as the window or larger
  const w = Math.max(PAD, cv.width - scene.w + PAD), h = Math.max(PAD, cv.height - scene.h + PAD), c = page(scene.w + w * 2, scene.h + h * 2);
  c.translate(w, h); scene.trees = wood(scene, w, h);
  scene.trees.forEach(([x, y, n]) => { dot(c, 'rgba(30,60,20,.22)', x - 5, y - 1, 11, 3); if (n < .5) put(c, TREE, x - 5, y - 10); else put(c, PINE, x - 5, y - 15); });
  scene.boxes.forEach(b => { if (!empty(b)) square(c, b); }); (scene.lanes || []).forEach(b => lane(c, b));
  return { image: c.canvas, w, h };
}

// ---- what is on the screen: the whole map, or the close-up of one house
const cv = $('#world'), cx = cv.getContext('2d'), names = $('#names');
let spare = 0, ways = {};  // spare: kept free at the bottom for the count of tokens, if that would cover a house; ways: walks between two houses
let whole, near = null, scene, back, S = 2, cam = [0, 0], pan = null, drag = null, move = null, fade = 1, begin = true;
let here = TOWN, hero = null, walk = null, open = null, over = -1, now = -1, rest = false;  // now: the house Claude works on; rest: it is done, or has nothing to do
let calm = matchMedia('(prefers-reduced-motion:reduce)').matches, T = 1500, last = 0;
const cur = F.map(() => ({ x: 0, y: 0, a: 0 }));  // where each house is on the screen now, and how clear
const small = () => innerWidth <= WIDE;
const at = i => near ? near.spots[i] : whole.spots[i];
const busy = i => F[i].st == 'cooking' || F[i].work || !F[i].place && (i == now || staying(i).some(m => m.does == 'build'));
const stand = i => { const [x, y] = at(i); return [x + (F[i].look == 'town' ? 16 : 24), y + 35]; };
function room() {
  const side = open !== null && !small() ? SIDE : 0, low = open !== null ? small() ? innerHeight * .62 : LOW + spare : tour >= 0 ? tall + 26 : LOW + spare;
  return [innerWidth - side, innerHeight - low - TOP];
}
function plan(free) {  // where everything goes, with this much kept free at the bottom
  spare = free; const high = innerHeight - TOP - LOW - spare;
  whole = wholeMap(F, D.groups, { w: innerWidth, h: high });
  near = open !== null && !F[open].place && !small() ? closeUp(open, needs(open), helps(open), { w: innerWidth - SIDE, h: high }, E.some(e => e.why && (e.a == open || e.b == open))) : null;
  if (near && (near.w * near.S > innerWidth - SIDE || near.h * near.S > high)) near = null;  // no room: the lit map and the lists in the panel
  scene = near || whole; S = scene.S;
}
function corner() {  // the count of tokens stands in a corner at the bottom; false if it would cover a house there
  const b = $('#spent'), [w, h] = room(), x = (w - scene.w * S) / 2, y = TOP + (h - scene.h * S) / 2, top = innerHeight - 22 - b.offsetHeight;
  b.style.left = '16px'; if (!b.offsetWidth) return true;
  const low = [...F.flatMap((f, i) => at(i) ? [[at(i)[0] * S + x, (f.w / 2 + 8) * S, at(i)[1] * S + y + 41 * S + (near ? 104 : 72)]] : []), ...scene.boxes.map(o => [(o.x + o.w / 2) * S + x, 150, o.y * S + y + 20])].filter(([, , end]) => end > top);
  const spot = scene.w * S > w || scene.h * S > h ? undefined : [16, w - 16 - b.offsetWidth].find(l => l > 15 && !low.some(([mid, half]) => mid + half > l - 6 && mid - half < l + b.offsetWidth + 6));
  if (spot !== undefined) b.style.left = spot + 'px';
  return spot !== undefined;
}
function arrange(smooth) {  // everything gets its place; `smooth` lets the houses glide there
  const from = cur.map(p => ({ ...p })), me = hero && [(hero[0] - cam[0]) * S, (hero[1] - cam[1]) * S];
  plan(0); if (!corner()) plan($('#spent').offsetHeight + 8);
  walk = track = null; ways = {}; crew.forEach(m => { m.walk = null; m.i = m.to; });
  pan = begin && here == TOWN && whole.h * S > innerHeight - TOP - LOW - spare ? Object.assign([0, 0], { start: 1 }) : null;  // a high map starts at the top
  cv.width = Math.ceil(innerWidth / S); cv.height = Math.ceil(innerHeight / S);
  cv.style.width = cv.width * S + 'px'; cv.style.height = cv.height * S + 'px';
  names.classList.toggle('far', S < 2); document.body.classList.toggle('close', !!near); document.body.classList.toggle('open', open !== null); $('#whole').hidden = !near;
  hero = stand(near ? open : here); look(true); back = layer();
  move = smooth && !calm ? { from, me, t: 0 } : null; fade = move ? 0 : 1; letters();
  if (!smooth) cur.forEach((p, i) => p.a = at(i) ? 1 : 0);
  $('#signs').replaceChildren(...scene.boxes.map(b => {
    const s = document.createElement('div'), n = document.createElement('b'); s.append(n);
    s.className = 'sign px ' + (empty(b) ? 'none' : b.kind || '');
    const left = b.kind == 'helps' ? needs(open).filter(k => helps(open).includes(k)).length : 0;  // they stand on the other side
    n.textContent = !b.kind ? b.name : b.count ? `It ${b.kind} ${b.count}${left ? ` (${left} on the left)` : ''}` : b.kind == 'needs' ? 'It needs nothing' : 'Nothing needs it';
    return s;
  }));
  tell();
}
const ruler = document.createElement('b'), widths = {}; ruler.id = 'ruler'; document.body.append(ruler);
function wordWidth(word, px) {
  const key = px + word;
  if (!(key in widths)) { ruler.style.fontSize = px + 'px'; ruler.textContent = word; widths[key] = ruler.getBoundingClientRect().width; }
  return widths[key];
}
function rows(name, px, room) {  // how many lines a name takes; Infinity if a word is wider than its label
  let n = 1, x = 0;
  for (const w of name.split(/\s+/)) { const k = wordWidth(w, px); if (k > room) return Infinity; if (x && x + px / 4 + k > room) { n++; x = k; } else x += (x ? px / 4 : 0) + k; }
  return n;
}
function letters() {  // a name that is too long for its label gets smaller letters; a word that is still too wide goes on two lines
  const most = S < 2 ? 13 : 15, side = S < 2 ? 5 : 10;
  $$('#names>button').forEach((b, i) => {
    const sizes = [[most, side], ...[0, 1, 2, 3, 4, 5].map(k => [most - k, 4]).filter(([px]) => px > 9)];
    const lines = ([px, pad]) => rows(F[i].name, px, (F[i].w + 10) * S - 12 - 2 * pad);  // 12: the frame, and a little to spare
    const [px, pad] = sizes.find(z => z[0] > 11 && lines(z) < 3) || sizes.find(z => lines(z) < 9) || [12, 4];
    b.style.setProperty('--f', px + 'px'); b.style.setProperty('--p', pad + 'px'); b.style.setProperty('--c', S < 2 || lines([px, pad]) < 3 ? 3 : 2);  // --c: lines for a reason
  });
}
function look(atOnce) {
  const [w, h] = room(), vw = w / S, vh = h / S, eye = open === null ? hero : [at(open)[0], at(open)[1] + 26], aim = pan || [eye[0] - vw / 2, eye[1] - vh / 2];
  const fit = (size, view, want) => size <= view ? (size - view) / 2 : Math.max(-6, Math.min(size - view + 6, want));
  const k = atOnce || calm || drag ? 1 : .14;
  cam[0] += (fit(scene.w, vw, aim[0]) - cam[0]) * k; cam[1] += (fit(scene.h, vh, aim[1]) - TOP / S - cam[1]) * k;
}
function seat(dt) {  // the place of every house for this frame
  const lit = shown();
  if (move) { move.t += dt / 420; if (move.t >= 1) move = null; } else fade = Math.min(1, fade + (calm ? 1 : .12));
  const e = move ? 1 - (1 - move.t) ** 3 : 1;
  F.forEach((f, i) => {
    const p = at(i), c = cur[i], from = move && move.from[i], want = !p ? 0 : lit && i != lit.me && !lit.how[i] ? .3 : 1;
    if (p) {
      const x = (p[0] - cam[0]) * S, y = (p[1] - cam[1]) * S, glide = from && from.a > .05;
      c.x = glide ? from.x + (x - from.x) * e : x; c.y = glide ? from.y + (y - from.y) * e : y;
    }
    c.a = calm ? want : Math.abs(want - c.a) < .03 ? want : c.a + (want - c.a) * .3;
  });
}

// ---- names, counts, links, bubble
const KIND = { built: 'solid', cooking: 'half', planned: 'faint' };
const many = (list, n = 8) => list.slice(0, n).join(', ') + (list.length > n ? ` and ${list.length - n} more` : '');
F.forEach((f, i) => {
  const b = document.createElement('button');
  b.dataset.i = i; b.innerHTML = '<span><b></b><em></em></span>'; b.querySelector('b').textContent = f.name;
  b.onmouseenter = () => point(i); b.onmouseleave = b.onblur = () => point(-1);
  b.onfocus = () => { if (!quiet && b.matches(':focus-visible')) { point(i); reach(i); } };
  names.append(b);
  $(`#text>article[data-i="${i}"] .looks`).textContent = PLACES[f.look].slice(0, 2).join(': ');
});
let quiet = false;
const W = D.walk || []; let tour = -1, track = null, tall = 0;  // one use, stop by stop: where the reader is (-1: not walking), the way there, how high the card is
function reach(i) {  // bring a house into the window
  const [w, h] = room(), p = cur[i], half = f => f.w / 2 * S;
  if (at(i) && (p.x < half(F[i]) || p.x > w - half(F[i]) || p.y < TOP + 20 * S || p.y + 60 * S > TOP + h)) pan = [at(i)[0] - w / S / 2, at(i)[1] + 26 - h / S / 2];
}
let dark = 0;
function point(i) {  // the light goes out a little later, so that it doesn't flash between two houses
  if (i < 0) { dark = dark || setTimeout(() => { dark = 0; if (over >= 0) { over = -1; tell(); } }, 150); return; }
  clearTimeout(dark); dark = 0;
  if (i != over && !(drag && drag.on)) { over = i; tell(); }
}
function shown() {  // the house whose links are lit on the whole map
  const me = near ? -1 : open !== null && !F[open].place ? open : over;
  if (me < 0 || F[me].place) return tour < 0 || open !== null ? null : { me: W[tour].i, how: Object.fromEntries(W.map(w => [w.i, 'stop']).filter(([i]) => i != W[tour].i)), weak: [], tour: true };
  const how = linked(me), most = main(me);
  return { me, how, weak: Object.keys(how).map(Number).filter(k => !most.includes(k)) };
}
function count() {  // how many houses of each kind
  $('#bar').replaceChildren(); $('#sum').textContent = Object.keys(KIND).map(s => {
    const list = real.filter(f => f.st == s);
    list.forEach(() => { const i = document.createElement('i'); i.className = s; $('#bar').append(i); });
    return `${list.length} ${s}`;
  }).join(', ') + (real.some(f => f.fresh) ? `, ${real.filter(f => f.fresh).length} new` : '');
  $('#bar').classList.toggle('many', real.length > 22);
}
function tell() {  // the names: their color, the small second line, and the sentence at the top
  const lit = shown(), how = lit ? lit.how : near ? linked(open) : {};
  $$('#names>button').forEach((b, i) => {
    const stops = lit && lit.tour ? W.flatMap((w, k) => w.i == i ? [k + 1] : []).join(' and ') : '';
    const f = F[i], weak = !!lit && lit.weak.includes(i), why = near && near.why && how[i] && i != now ? reason(open, i) : '', team = staying(i).length, extra = i == now ? 'Claude is working here' : rest && i == here ? 'Claude is resting here' : team ? `${team} worker${team > 1 ? 's' : ''} here` : f.changed.length ? 'changed' : i == TOWN ? 'village square' : star(i) && !near ? `★ helps ${helps(i).length} others` : '';
    b.className = `house px ${f.st} ${how[i] || ''}${weak ? ' weak' : ''}${lit && lit.me == i ? ' me' : ''}${star(i) && !near ? ' star' : ''}`;
    b.setAttribute('aria-pressed', i === open);
    b.setAttribute('aria-label', `${f.name}${f.place ? '' : ', ' + f.st}, looks like a ${PLACES[f.look][0].toLowerCase()}${f.fresh ? ', new since you last looked' : ''}${team ? `, ${team} worker${team > 1 ? 's' : ''} here` : ''}${stops ? ', stop ' + stops : how[i] ? ', ' + (why || bond(how[i], lit ? lit.me : open, i)) : star(i) ? `, helps ${helps(i).length} others` : ''}`);
    $('em', b).textContent = stops ? 'stop ' + stops : why || (lit && how[i] && !weak || near && how[i] == 'both' ? bond(how[i], lit ? lit.me : open, i) : extra);
  });
  const hud = $('#hud'), talk = !!lit && !lit.tour && open === null && !small();
  if (talk && !hud.classList.contains('lit')) hud.style.minWidth = hud.offsetWidth + 'px'; else if (!talk) hud.style.minWidth = '';  // so that nothing next to it moves
  hud.classList.toggle('lit', talk); $('#line').hidden = !talk;
  if (lit && !lit.tour) {
    say('');
    const key = (kind, n) => { const s = document.createElement('span'); s.className = 'key ' + kind; s.textContent = n ? `${kind} ${n}` : kind == 'needs' ? 'needs nothing' : 'nothing needs it'; return s; };
    const line = $('#line'); line.replaceChildren(F[lit.me].name + ' ', key('needs', needs(lit.me).length), ' and ', key('helps', helps(lit.me).length));
    if (lit.weak.length && talk) { line.append(' (thick ring: the main ones)'); if (line.scrollWidth > line.clientWidth) line.lastChild.remove(); }
  }
}
function say(s) { $('#say').hidden = !s; if (s) $('#say p').textContent = s; }
function bubble() {  // next to the town if there is room, else in the top strip, else at the bottom where it covers nothing
  const b = $('#say'), [tx, ty] = whole.spots[TOWN];
  if (b.hidden) return;
  const px = (v, k) => (v - cam[k]) * S, put = (x, y, name = '', most = '') => { b.className = name; b.style.maxWidth = most; b.style.left = x === null ? '' : x + 'px'; b.style.top = y === null ? '' : y + 'px'; };
  const used = [...whole.boxes.map(o => [px(o.x, 0), px(o.y, 1) - 20, px(o.x + o.w, 0), px(o.y + o.h, 1)]), ...F.flatMap((f, i) => i == TOWN ? [] : [[cur[i].x - f.w / 2 * S, cur[i].y - 20 * S, cur[i].x + f.w / 2 * S, cur[i].y + 66 * S]])], card = $('#spent').getBoundingClientRect();
  if (card.width) used.push([card.left, card.top, card.right, card.bottom]);
  const free = (x, y) => x + b.offsetWidth < innerWidth && y + b.offsetHeight < innerHeight && !used.some(([l, t, r, u]) => x < r && x + b.offsetWidth > l && y < u && y + b.offsetHeight > t);
  put(null, null);
  const x = px(tx + F[TOWN].w / 2 + 3, 0), y = px(ty + 10, 1), strip = $('#top').getBoundingClientRect().right + 12;
  if (free(x, y)) return put(x, y);
  put(null, null, 'strip'); if (strip + b.offsetWidth < innerWidth) return put(strip, null, 'strip');
  const rest = innerWidth - strip - 16;
  put(null, null, 'strip tight', rest + 'px'); if (rest > 230 && b.offsetHeight < 56) return put(strip, null, 'strip tight', rest + 'px');
  put(null, null, 'low');
  const most = innerWidth - b.offsetWidth - 17, low = innerHeight - b.offsetHeight - 17, spot = [16, most, most / 2].find(l => l > 15 && free(l, low));
  put(spot === undefined ? 16 : spot, null, 'low');
}

// ---- the character walks to the house Claude works on
function straight(out, points) {
  points.forEach(p => { const u = out[out.length - 1], n = Math.ceil(Math.hypot(p[0] - u[0], p[1] - u[1])); for (let i = 1; i <= n; i++) out.push([u[0] + (p[0] - u[0]) * i / n, u[1] + (p[1] - u[1]) * i / n]); });
  return out;
}
function route(a, b) {  // shortest way around the houses and trees, on a grid of small squares
  const q = 3, ox = -15, oy = -6, w = Math.ceil((whole.w + 30) / q), h = Math.ceil((whole.h + 24) / q), free = new Uint8Array(w * h).fill(1);
  const cell = (x, y) => Math.round((y - oy) / q) * w + Math.round((x - ox) / q), s = stand(a), t = stand(b);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = ox + i * q, y = oy + j * q; if (F.some((f, k) => { const [u, v] = whole.spots[k]; return Math.abs(x - u) < f.w / 2 + 7 && y > v - 4 && y < v + 66; }) || whole.trees.some(([u, v]) => Math.abs(x - u) < 11 && y > v - 15 && y < v + 14)) free[j * w + i] = 0; }
  const from = cell(s[0], whole.spots[a][1] + 69), to = cell(t[0], whole.spots[b][1] + 69), dist = new Float64Array(w * h).fill(1e9), prev = new Int32Array(w * h).fill(-1), todo = [[from]];
  dist[from] = 0;
  for (let k = 0; k < todo.length && dist[to] > k / 2; k++) for (const n of todo[k] || []) {
    if (dist[n] * 2 < k - 1) continue;
    const x = n % w, y = n / w | 0;
    for (let v = -1; v < 2; v++) for (let u = -1; u < 2; u++) {
      const X = x + u, Y = y + v, m = Y * w + X;
      if (X < 0 || Y < 0 || X >= w || Y >= h || !free[m]) continue;
      const z = dist[n] + (u && v ? 1.41 : 1);
      if (z < dist[m] - 1e-9) { dist[m] = z; prev[m] = n; const c = Math.ceil(z * 2); (todo[c] = todo[c] || []).push(m); }
    }
  }
  const mid = [];
  for (let n = to; n >= 0; n = prev[n]) mid.unshift([ox + n % w * q, oy + (n / w | 0) * q]);
  const o = straight([s], [...mid, t]);
  return o.map((p, i) => { const r = Math.min(6, i, o.length - 1 - i), z = o.slice(i - r, i + r + 1), x = z.reduce((n, p) => n + p[0], 0) / z.length, y = z.reduce((n, p) => n + p[1], 0) / z.length; return [x, y]; });
}
function stop(k) {  // go to this stop of the walk; -1 ends it
  const was = tour; tour = k; say(''); begin = false; pan = null;
  if (k >= 0) {
    const i = W[k].i, past = W.slice(0, k).map(w => w.i), b = document.createElement('b');
    b.textContent = F[i].name;
    $('#stop').replaceChildren(b, W[k].say, ...E.filter(e => e.a == i && e.why && past.includes(e.b)).slice(0, 2).map(e => { const s = document.createElement('span'); s.textContent = `${F[e.b].name} gives it ${e.why}.`; return s; }));
    $('#where').textContent = `${k + 1} of ${W.length}`; $('#prev').disabled = !k; $('#next').textContent = k == W.length - 1 ? 'Done' : 'Next';
  }
  card(); if (k >= 0 && open === null) { if (W[k].i != here) travel(W[k].i); if (was < 0) $('#next').focus({ preventScroll: true }); } else if (was >= 0 && open === null) $('#follow').focus({ preventScroll: true });
  tell();
}
function card() {
  document.body.classList.toggle('walking', tour >= 0); $('#tour').hidden = tour < 0 || open !== null; $('#follow').hidden = W.length < 2 || tour >= 0 || open !== null; tall = $('#tour').offsetHeight;
}
function travel(i) {
  if (pan && pan.start) pan = null;
  const r = i == here || calm ? [] : route(here, i);
  here = i; tell();
  walk = r.length > 1 ? { r, at: 0, v: Math.max(75, r.length / 1.7) } : null; track = tour >= 0 && walk ? r : null;
}

// ---- the agents that work for Claude: each is a small worker that comes from the village square, looks around at a house and goes home when it is done
const crew = new Map(); let met = false, out = [];  // out: those that live.js names and that did something in the last ten minutes
const staying = i => [...crew.values()].filter(m => m.i == i && !m.walk);
const some = n => n == 1 ? 'A worker' : `${n} workers`;
function staff() {  // every second: who is out, and where
  const was = JSON.stringify(out);
  out = (told && told.workers || []).filter(w => Date.now() / 1000 - w.at < 600).map(w => { const i = w.lab ? LAB : real.findIndex(f => f.name == w.name); return { id: w.id, to: i < 0 ? TOWN : i, does: w.does, job: w.job || (w.kind ? `${w.kind} agent` : 'an agent'), file: w.file }; });
  if (JSON.stringify(out) == was) return;
  out.forEach(w => {
    let m = crew.get(w.id);
    if (!m) { const i = met ? TOWN : w.to, k = staying(i).length; crew.set(w.id, m = { i, t: since([2, 0, 4, 7, 3, 1, 5, 6][k % 8]), stay: 9, walk: null, coat: crew.size % COATS.length }); }
    m.to = w.to; m.does = w.does; m.gone = false;
  });
  crew.forEach((m, id) => { if (!out.some(w => w.id == id)) { m.gone = true; m.to = TOWN; } });
  met = met || !!told; $('#live span').textContent = out.length ? `, ${out.length} worker${out.length > 1 ? 's' : ''}` : '';
  notes(); tell();
}
function spot(i, p) { const [x, y] = at(i); return [x + p.x * F[i].w / 64, y + p.y]; }
function shift(dt) {  // the workers move on
  let asked = false, moved = false;
  crew.forEach((m, id) => {
    if (m.walk) {
      m.walk.at += m.walk.v * dt / 1000;
      if (m.walk.at >= m.walk.r.length - 1) { m.walk = null; m.i = m.walkTo; m.t = since(2); m.stay = 0; moved = true; }
      return;
    }
    if (!calm) { m.t += dt / 1000; m.stay += dt / 1000; }
    if (m.to == m.i) { if (m.gone) { crew.delete(id); moved = true; } return; }
    if (near || calm || open !== null && small()) { m.t = since([2, 0, 4, 7, 3, 1, 5, 6][staying(m.to).length % 8]); m.i = m.to; moved = true; return; }
    if (move || asked || !m.gone && m.stay < 3) return;  // first it looks around for a while
    const p = around(m.t); if (p.y < 36) { m.t += dt / 250; return; }  // it leaves from the front, and hurries to get there
    const key = m.i + ' ' + m.to; if (!ways[key]) { asked = true; ways[key] = route(m.i, m.to); }  // finding a way takes time: one in each picture
    const r = straight(straight([spot(m.i, p)], [ways[key][0]]).concat(ways[key]), [spot(m.to, around(since(2)))]);
    m.walk = { r, at: 0, v: Math.max(62, r.length / 3.2) }; m.walkTo = m.to; moved = true;
  });
  if (moved) tell();
}
function team(c, i, x, y, front) {  // the workers at this house, behind it or in front of it
  staying(i).slice(0, 8).forEach(m => { const p = around(m.t); if (p.y > 26 == front) agent(c, Math.round(x + p.x * F[i].w / 64), Math.round(y + p.y), T, m.coat, m.does == 'build', p); });
}

// ---- what Claude used: tokens, and what they would cost
let paid = null;
const amount = n => n < 1000 ? String(n) : n < 999500 ? Math.round(n / 1000) + 'k' : (n / 1e6).toFixed(n < 99.95e6 ? 1 : 0) + 'M';
const money = v => `${paid.currency} ${v > 0 && v < .005 ? '0.01' : v < 1000 ? v.toFixed(2) : Math.round(v)}`;
const day = s => new Date(s).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
function purse() {
  const b = $('#spent'), size = b.offsetHeight + ' ' + b.hidden; paid = told.tokens || null; b.hidden = !paid; const over = paid && paid.more ? 'over ' : '';
  const p = $(`#text>article[data-i="${TOWN}"] .paid`); p.hidden = !paid;
  if (paid) {
    const cells = [['This session', amount(paid.now[0]) + ' tokens', over + money(paid.now[1])], [paid.counting ? 'Project (counting)' : 'Whole project', amount(paid.all[0]) + ' tokens', over + money(paid.all[1])], ...(paid.all[2] > .005 ? [['Saved by reuse', '', money(paid.all[2])]] : [])];
    $('span', b).replaceChildren(...cells.flat().map((s, k) => { const c = document.createElement(k % 3 ? 'b' : 'i'); c.textContent = s; return c; }));
    p.textContent = `Tokens are what Claude and its agents read and wrote. They are counted from the logs on this computer${paid.since ? `, since ${day(paid.since)}` : ''}. The price is what they cost without a subscription (prices of ${day(paid.checked)}, 1 dollar = ${paid.currency} ${paid.per_dollar.toFixed(2)}). With a subscription you pay its fixed price instead.`
      + (paid.more ? ' Some have no known price, so the real sum is higher.' : '')
      + (paid.all[2] > .005 ? ` Saved by reuse: Claude reads most of its earlier text again at a low price. At the full price, this project would cost ${money(paid.all[2])} more.` : '');
  }
  if (size != b.offsetHeight + ' ' + b.hidden) arrange(!begin);
}

// ---- the panel
function show(i, focus = true, smooth = true) {
  const f = F[i]; i = +i; here = open = i; over = -1; begin = false; say('');
  $$('#text>article').forEach(a => a.hidden = a.dataset.i != i);
  $('#panel').classList.remove('shut'); $('#mark').className = 'px ' + f.st; $('#mark').hidden = !!f.place; $('#mark span').textContent = f.st;
  $('#text').scrollTop = 0; if (focus) $(`#text>article[data-i="${i}"] h2`).focus({ preventScroll: true });
  arrange(smooth); stage(); card(); read(i);
}
function shut() {
  const i = open; open = null; over = -1; $('#panel').classList.add('shut'); arrange(true); card(); if (tour >= 0) stop(tour);
  quiet = true; $(`.house[data-i="${i}"]`).focus({ preventScroll: true }); quiet = false;
}
// ---- what changed since the reader last looked: this browser remembers which text of each house was read
const SEEN = 'explain seen ' + location.pathname;
let known = null;
function memo(key, value) { try { return value === undefined ? localStorage.getItem(key) : localStorage.setItem(key, value); } catch (e) { return null; } }  // some browsers refuse: then there are no flags
function remember() { memo(SEEN, JSON.stringify(known)); }
function wake() {
  try { known = JSON.parse(memo(SEEN)); } catch (e) { /* as on a first visit */ }
  const first = !known; known = Object.fromEntries(real.map(f => [f.name, first ? f.mark : known[f.name]]));
  real.forEach(f => { f.fresh = known[f.name] == f.mark ? '' : known[f.name] ? 'Changed' : 'New'; }); if (first) remember();
}
function read(i) {  // its text is open now
  const f = F[i], a = $(`#text>article[data-i="${i}"]`), list = i == TOWN ? real.filter(f => f.fresh) : f.fresh ? [f] : [];
  const old = $('.fresh', a); if (old) old.remove();
  if (!list.length) return;
  const p = document.createElement('p'); p.className = 'note fresh'; $('h2', a).after(p);
  const done = () => { list.forEach(f => { f.fresh = ''; known[f.name] = f.mark; }); remember(); count(); tell(); };
  if (i != TOWN) { p.textContent = f.fresh + ' since you last looked.'; return done(); }
  const b = document.createElement('button'); b.textContent = 'Mark all as seen'; b.onclick = () => { done(); p.remove(); $('h2', a).focus({ preventScroll: true }); };
  p.append(`New or changed since you last looked: ${many(list.map(f => f.name))}.`, b);
}
const shot = $('#shot'), sc = shot.getContext('2d');
function stage() {
  const k = shot.clientHeight < 150 ? 2 : 3, f = F[open], g = GR[f.st], c = sc;
  shot.width = Math.ceil(shot.clientWidth / k); shot.height = Math.ceil(shot.clientHeight / k);
  const w = shot.width, h = shot.height, mx = w >> 1;
  c.fillStyle = '#8fd3ec'; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 3; i++) { const u = (T / 40000 + i * .37) % 1.2 - .1; dot(c, '#fff', u * w, 4 + i * 5, 14, 3); dot(c, '#fff', u * w + 3, 3 + i * 5, 8, 5); }
  dot(c, g[0], 0, h - 11, w, 11); dot(c, g[2], 0, h - 11, w, 1);
  for (let i = 0; i < 40; i++) dot(c, g[1], rnd(i, 7) * w, h - 9 + rnd(i, 8) * 9);
  team(c, open, mx, h - 42, false);
  if (busy(open)) { place(c, f.look, KIND[f.st], mx + 34, h - 8); builder(c, mx - 24, h - 5, rest ? 700 : T); }
  else if (f.st == 'planned') place(c, f.look, 'faint', mx, h - 7);
  else { place(c, f.look, 'solid', mx, h - 8); alive(c, f.look, mx, h - 8, T); if (f.look != 'town') { put(c, TREE, mx - 52, h - 19); put(c, TREE, mx + 42, h - 17); } }
  team(c, open, mx, h - 42, true);
}

// ---- what is happening now
let seen = '', told = null;
function explainLive(d) { const s = JSON.stringify(d); if (s != seen) { seen = s; told = d; news(); } fresh(); cheer(); }
function news() {
  const d = told, before = F.map(f => f.st).join();
  F.forEach(f => {
    const started = !f.place && d.started && d.started[f.name];
    f.work = !!started; f.st = started && f.base != 'built' ? 'cooking' : f.base; f.files = started || []; f.changed = !f.place && d.changed && d.changed[f.name] || [];
  });
  if (F.map(f => f.st).join() != before) { art = {}; count(); }
  $('#live').hidden = !d.live; $('#problem').hidden = !d.problem; $('#problem').textContent = d.problem || '';
  notes(); purse(); tell();
  leaving = !!d.story && d.story != D.stamp && keep('tried') != d.story && !party && again(d.story);
}
function notes() {  // the sentence above the text of a house
  const d = told;
  F.forEach((f, i) => {
    const note = $(`#text>article[data-i="${i}"] .note:not(.fresh)`), lines = [];
    if (f.work) lines.push(`Claude is ${f.base == 'built' ? 'changing' : 'building'} this.` + (f.files.length ? ` Files so far: ${many(f.files)}.` : ''));
    else if (f.changed.length) lines.push(`Changed since this was written: ${many(f.changed)}.`);
    for (const [does, one, more] of [['look', 'looks around', 'look around'], ['build', 'builds', 'build']]) {
      const list = out.filter(w => w.to == i && w.does == does && i != TOWN);
      if (list.length) lines.push(`${some(list.length)} ${list.length > 1 ? more : one} here: ${many(list.map(w => w.job + (w.file ? ` (${w.file})` : '')), 5)}.`);
    }
    if (i == TOWN && out.length) lines.push(`${some(out.length)} ${out.length > 1 ? 'are' : 'is'} out: ${many(out.map(w => w.job + (w.to == TOWN ? '' : ` (at ${F[w.to].name})`)))}.`);
    if (i == TOWN && d.unknown && d.unknown.length) lines.push(`New files that belong to no feature yet: ${many(d.unknown)}.`);
    note.textContent = lines.join(' '); note.hidden = !lines.length;
  });
}
function fresh() {  // which house Claude works on, or if it rests; ten quiet minutes are rest too, but not while its agents are out
  const d = told, n = d && d.now, was = now + ' ' + rest, late = at => Date.now() / 1000 - at >= 600;
  if (d) staff();
  rest = !!d && !!d.live && d.awake !== undefined && late(d.awake) && !out.length;
  now = n && !rest && !late(n.at) ? (n.lab ? LAB : real.findIndex(f => f.name == n.name)) : -1;
  if (now + ' ' + rest != was) tell();
}
// ---- what is done: every task is shown once, when somebody looks at this page
const DONE = 'explain done ' + location.pathname;
let shownTo = null, party = 0, jump = -1e9, leaving = false;  // shownTo: the last task that was shown; party: the box is on the screen; leaving: the page loads again
function cheer() {
  const list = told && told.live && told.done; if (!list) return;
  const newest = Math.max(0, ...list.map(t => t.n)), known = memo(DONE);
  if (shownTo === null && known === null) memo(DONE, newest);  // a first visit: what was done before is no news
  shownTo = Math.max(shownTo === null && known === null ? newest : shownTo, +known);
  const fine = list.filter(t => t.n > shownTo);
  if (!fine.length || party || leaving || document.hidden || !document.hasFocus()) return;
  memo(DONE, shownTo = newest);
  const box = document.createElement('div'), card = document.createElement('div'), line = (...what) => { const p = document.createElement('p'); p.append(...what); card.append(p); };
  fine.slice(-3).forEach(t => { const tick = document.createElement('span'), b = document.createElement('b'), s = document.createElement('span'); tick.innerHTML = '<svg viewBox="0 0 24 20" aria-hidden="true"><path d="M3 10l6 6L21 4"/></svg>'; b.textContent = t.name; s.append(b, ' done'); line(tick.firstChild, s); });
  if (fine.length > 3) line(`and ${fine.length - 3} more done`);
  box.className = 'px' + (calm ? ' still' : ''); box.append(card); $('#done').replaceChildren(box); jump = T;
  party = setTimeout(() => { party = 0; $('#done').replaceChildren(); news(); cheer(); }, 4000 + 1000 * card.children.length);
}
function follow() { if (now >= 0 && now != here && open === null && tour < 0) { say(''); travel(now); } }
function keep(key, value) {  // survives loading the page again; some browsers refuse, then the page just starts fresh
  try { if (value === undefined) return JSON.parse(sessionStorage.getItem('explain ' + key)); sessionStorage.setItem('explain ' + key, JSON.stringify(value)); } catch (e) { return null; }
}
function again(story) {
  keep('tried', story);
  if (keep('tried') != story) return false;
  const pane = open !== null && $$('[role=tab]', $(`#text>article[data-i="${open}"]`)).findIndex(t => t.getAttribute('aria-selected') == 'true');
  keep('view', { tour, here: F[here].name, pan: pan && !pan.start && open === null ? [...pan] : null, open: open === null ? null : F[open].name, pane, scroll: $('#text').scrollTop });
  location.reload(); return true;
}
function ask() { const s = document.createElement('script'); s.src = 'live.js?' + Date.now(); s.onload = s.onerror = () => s.remove(); document.head.append(s); }

// ---- every frame
const tmp = page(150, 116), grass = cx.createPattern(turf, 'repeat');
function house(c, i, x, y, mark, thin) {
  const f = F[i], w = f.look == 'town' ? -1 : -3, b = busy(i);
  c.drawImage(ground(i, mark, thin), x - f.w / 2 - 12, y - 12);
  if (f.st == 'built' && f.look != 'town' && !b) put(c, TREE, x - f.w / 2 + 3, y + 6);
  team(c, i, x, y, false);
  place(c, f.look, KIND[f.st], x + (b ? 9 : w), y + (b ? 23 : 28));
  if (b) builder(c, x - 11, y + 37, rest ? 700 : T); else if (f.st != 'planned') alive(c, f.look, x + w, y + 28, T + i * 700);
  team(c, i, x, y, true);
  if (f.fresh) pennant(c, x + f.w / 2 - 11, y - 11, T);
}
function frame(time) {
  requestAnimationFrame(frame);
  const dt = Math.min(100, time - last);
  if (dt < 40) return;
  last = time; if (!calm) T += dt;
  if (walk) {
    walk.at += walk.v * dt / 1000;
    const p = walk.r[Math.min(walk.r.length - 1, walk.at | 0)];
    walk.flip = p[0] < hero[0]; hero = p;
    if (walk.at >= walk.r.length - 1) walk = null;
  }
  if (!walk) { hero = stand(near ? open : here); if (!move) follow(); }
  shift(dt); look(); seat(dt);
  const c = cx, ox = Math.round(-cam[0]), oy = Math.round(-cam[1]), lit = shown();
  c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.fillStyle = grass; c.translate(ox, oy); c.fillRect(-ox, -oy, cv.width, cv.height); c.translate(-ox, -oy);
  c.globalAlpha = fade; c.drawImage(back.image, ox - back.w, oy - back.h); c.globalAlpha = 1;
  if (track && !move) track.forEach((p, i) => { if (i % 6 == 3 && (!walk || i < walk.at)) dot(c, 'rgba(60,40,20,.45)', p[0] - cam[0] + (i % 12 > 5 ? 1 : -2), p[1] - cam[1], 2, 2); });
  cur.forEach((p, i) => {
    const x = Math.round(p.x / S), y = Math.round(p.y / S);
    if (!p.a || x < -90 || x > cv.width + 90 || y < -70 || y > cv.height + 50) return;
    const mark = lit && (lit.me == i ? 'me' : lit.tour ? '' : lit.how[i]), thin = !!mark && lit.weak.includes(i);
    if (p.a == 1) return house(c, i, x, y, mark, thin);
    tmp.clearRect(0, 0, 150, 116); house(tmp, i, 75, 46, mark, thin);
    c.globalAlpha = p.a; c.drawImage(tmp.canvas, x - 75, y - 46); c.globalAlpha = 1;
  });
  if (!near && !move) crew.forEach(m => { if (!m.walk) return; const k = m.walk.at | 0, p = m.walk.r[k], q = m.walk.r[Math.max(0, k - 3)]; c.globalAlpha = lit ? .4 : 1; agent(c, Math.round(p[0] - cam[0]), Math.round(p[1] - cam[1]), T, m.coat, m.does == 'build', { step: true, flip: p[0] < q[0] }); c.globalAlpha = 1; });
  const e = move ? 1 - (1 - move.t) ** 3 : 1, me = move && move.me, to = [(hero[0] - cam[0]) * S, (hero[1] - cam[1]) * S], [hx, hy] = me ? [0, 1].map(k => me[k] + (to[k] - me[k]) * e) : to;
  const hop = T - jump < 1600 && !walk && !me ? Math.abs(Math.sin((T - jump) / 128)) * 6 : 0, X = Math.round(hx / S) - 6, Y = Math.round(hy / S - hop) - 15, step = walk || me ? [0, 1, 0, 2][(T / 110 | 0) % 4] : 0, up = step ? 1 : 0;
  if (rest && !party && !walk && !me && tour < 0) asleep(c, X + 6, Y + 15, T);
  else {
    c.globalAlpha = .25; dot(c, '#1b2a3a', X + 2, Math.round(hy / S) - 1, 8, 2); c.globalAlpha = 1;
    put(c, LEGS[step], X, Y + 13 - up); put(c, HERO, X, Y - up, walk && walk.flip);
  }
  $$('.house').forEach((b, i) => {
    const p = cur[i], s = b.style; s.setProperty('--w', (F[i].w + 10) * S + 'px');
    s.left = p.x + 'px'; s.top = p.y + 41 * S + 'px'; s.opacity = p.a; s.visibility = at(i) ? '' : 'hidden';
  });
  $$('.sign').forEach((s, k) => { const b = scene.boxes[k]; s.style.left = (b.x + b.w / 2 - cam[0]) * S + 'px'; s.style.top = (empty(b) ? b.y + b.h / 2 - cam[1] : b.y - cam[1]) * S + 'px'; s.style.opacity = fade; });
  bubble(); if (open !== null) stage();
}

// ---- mouse, keys, buttons
$$('.steps').forEach(ol => {
  const li = [...ol.children], w = document.createElement('div'); let k = 0;
  if (li.length < 2) return ol.classList.add('all');
  w.className = 'walk'; w.innerHTML = '<button>Back</button><button>Next</button><span></span><button class="all">Show all</button>'; ol.after(w);
  const [b, n, all] = $$('button', w), draw = () => { li.forEach((l, i) => l.classList.toggle('now', i == k)); $('span', w).textContent = `Step ${k + 1} of ${li.length}`; b.disabled = !k; n.disabled = k == li.length - 1; };
  b.onclick = () => { k--; draw(); }; n.onclick = () => { k++; draw(); };
  all.onclick = () => { const on = ol.classList.toggle('all'); all.textContent = on ? 'One at a time' : 'Show all'; b.hidden = n.hidden = $('span', w).hidden = on; };
  draw();
});
function tab(t) { const a = t.closest('article'); $$('[role=tab]', a).forEach(q => q.setAttribute('aria-selected', q == t)); $$('.pane', a).forEach(q => q.hidden = q.dataset.t != t.dataset.t); }
document.addEventListener('click', e => {
  const b = e.target.closest('.house,.go'); if (b) return drag && drag.on || show(b.dataset.i);
  const t = e.target.closest('[role=tab]'); if (t) tab(t);
});
$('#shut').onclick = $('#whole').onclick = shut;
function pause(on) { calm = on; $('#pause').setAttribute('aria-pressed', on); $('#pause b').firstChild.data = on ? 'Play' : 'Pause'; $('#pause').title = (on ? 'Play' : 'Pause') + ' animation'; }
$('#pause').onclick = () => pause(!calm); $('#spent').onclick = () => show(TOWN);
$('#follow').onclick = () => stop(0); $('#leave').onclick = () => stop(-1); $('#prev').onclick = () => stop(Math.max(0, tour - 1)); $('#next').onclick = () => stop(tour == W.length - 1 ? -1 : tour + 1);
const under = e => cur.findIndex((p, i) => at(i) && Math.abs(e.clientX - p.x) < F[i].w / 2 * S && e.clientY > p.y - 14 * S && e.clientY < p.y + 48 * S);
addEventListener('pointerdown', e => { if (e.target == cv || e.target.closest('.house')) drag = { x: e.clientX, y: e.clientY, cam: [...cam] }; });
addEventListener('pointerup', () => setTimeout(() => drag = null));
addEventListener('pointercancel', () => drag = null);
addEventListener('pointermove', e => {
  if (e.target == cv && e.pointerType != 'touch') { const i = under(e); point(i); cv.style.cursor = i >= 0 ? 'pointer' : scene.w > cv.width || scene.h > cv.height ? 'grab' : ''; }
  if (!drag || !drag.on && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
  drag.on = 1; pan = [drag.cam[0] - (e.clientX - drag.x) / S, drag.cam[1] + TOP / S - (e.clientY - drag.y) / S];
});
addEventListener('scroll', () => scrollTo(0, 0));  // the browser scrolls to a focused name by itself; the map has its own way (reach)
cv.onmouseleave = () => point(-1);
addEventListener('wheel', e => {
  if (e.target.closest('#panel')) return;
  const [w, h] = room(), clamp = (v, size, view) => size <= view ? 0 : Math.max(-6, Math.min(size - view + 6, v));
  pan = [clamp((pan ? pan[0] : cam[0]) + e.deltaX / S, scene.w, w / S), clamp((pan ? pan[1] : cam[1] + TOP / S) + e.deltaY / S, scene.h, h / S)];
}, { passive: true });
cv.onclick = e => {
  if (drag && drag.on) return;
  const i = under(e);
  if (i >= 0) show(i); else if (open !== null) shut();
};
document.addEventListener('keydown', e => {
  if (e.key == 'Escape' && (open !== null || tour >= 0)) return open !== null ? shut() : stop(-1);
  if (tour >= 0 && e.target.closest('#tour') && /^Arrow(Left|Right)$/.test(e.key)) { e.preventDefault(); return stop(Math.max(0, Math.min(W.length - 1, tour + (e.key == 'ArrowRight' ? 1 : -1)))); }
  const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
  if (!d || e.target.closest('#text')) return;
  e.preventDefault();
  const on = document.activeElement.closest('.house'), me = on ? +on.dataset.i : here;
  let best = null, least = 1e9;
  F.forEach((f, i) => { if (!at(i) || !at(me)) return; const x = at(i)[0] - at(me)[0], y = at(i)[1] - at(me)[1], along = x * d[0] + y * d[1], off = Math.abs(x * d[1]) + Math.abs(y * d[0]); if (i != me && along > 8 && along + off * 2 < least) { least = along + off * 2; best = i; } });
  if (best !== null) $(`.house[data-i="${best}"]`).focus({ preventScroll: true });
});

// ---- start, or go on where the page was before it loaded again
const view = keep('view'), find = name => F.findIndex(f => f.name == name);
keep('view', null); wake(); count(); if (calm) pause(true);
if (view && find(view.here) >= 0) here = find(view.here);
if (view && W[view.tour]) here = W[view.tour].i;
arrange(false); card(); addEventListener('resize', () => { arrange(false); card(); });
if (view && W[view.tour]) stop(view.tour);
if (view && view.pan) { pan = view.pan; look(true); }
if (view && find(view.open) >= 0) {
  show(find(view.open), false, false);
  const t = $$('[role=tab]', $(`#text>article[data-i="${open}"]`))[view.pane]; if (t) tab(t);
  $('#text').scrollTop = view.scroll;
} else if (!view) say(real.length ? (matchMedia('(hover:none)').matches ? 'Tap a house to see its links and what it does.' : 'Point at a house to see its links. Click it to read more.') + (scene.w * S > innerWidth || scene.h * S > innerHeight - TOP ? ' Drag the map to see the rest.' : '') : 'Nothing here yet. Houses appear when you agree on a plan.');
addEventListener('focus', cheer); ask(); setInterval(() => { ask(); fresh(); }, 1000);
requestAnimationFrame(frame);
