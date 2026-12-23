// The world: islands from D (made by page.py), what is happening now from live.js.
const E = D.edges.map(e => {
  const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  p.setAttribute('d', e.d);
  const n = Math.ceil(p.getTotalLength()), pts = [];
  for (let i = 0; i <= n; i++) { const q = p.getPointAtLength(i); pts.push([q.x, q.y]); }
  return { ...e, pts: e.up ? pts.reverse() : pts };  // from the feature that needs to the one it needs
});
const F = D.feats, real = F.filter(f => !f.place), TOWN = F.length - 1, LAB = F.findIndex(f => f.look == 'laboratory');
F.forEach(f => { f.base = f.st; f.files = []; f.changed = []; });
const PAD = 140, TOP = 60, WIDE = 760;

// ---- the parts that stand still
function bridge(c, e, glow) {
  const p = e.pts, side = i => {
    const [x, y] = p[i], dx = x - p[i - 1][0], dy = y - p[i - 1][1], l = Math.hypot(dx, dy) || 1;
    return [x, y, -dy / l, dx / l];
  };
  if (!glow) for (let i = 1; i < p.length; i++) { const [x, y, u, v] = side(i); for (let k = -3; k <= 3; k += .5) dot(c, '#3d93b8', x + u * k, y + v * k + 3); }
  for (let i = 1; i < p.length; i++) {
    const [x, y, u, v] = side(i);
    for (let k = -3; k <= 3; k += .5) dot(c, Math.abs(k) > 2.4 ? (glow ? '#fff2a8' : '#7a4d2d') : i % 4 == 0 ? (glow ? '#e0a21a' : '#a8703f') : (glow ? '#ffd94d' : '#dba76c'), x + u * k, y + v * k);
  }
  const tip = (m, s) => {
    const [x, y] = p[m], [u, v] = p[Math.max(0, Math.min(p.length - 1, m + 4 * s))], l = Math.hypot(u - x, v - y) || 1, ax = (u - x) / l, ay = (v - y) / l;
    for (let k = 0; k < 4; k += .5) { dot(c, '#4a2a14', x - ax * k - ay * k * .7, y - ay * k + ax * k * .7); dot(c, '#4a2a14', x - ax * k + ay * k * .7, y - ay * k - ax * k * .7); }
  }, m = p.length >> 1;
  tip(Math.min(p.length - 1, m + (e.both ? 5 : 2)), 1);
  if (e.both) tip(Math.max(0, m - 5), -1);
}
const sheet = () => { const k = document.createElement('canvas'); k.width = D.w + PAD * 2; k.height = D.h + PAD * 2; const c = k.getContext('2d'); c.translate(PAD, PAD); return c; };
let ground, land, glow = { of: -1 };
function paint() {
  ground = sheet(); land = sheet(); glow = { of: -1 };
  F.forEach((f, i) => isle(ground, f, i + 1));
  E.forEach(e => bridge(land, e));
  land.drawImage(ground.canvas, -PAD, -PAD);
}
function glowing(i) {  // the bridges of one island, in yellow, never over an island
  if (glow.of != i) {
    const c = sheet();
    E.forEach(e => { if (e.a == i || e.b == i) bridge(c, e, true); });
    c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'destination-out'; c.drawImage(ground.canvas, 0, 0);
    glow = { of: i, canvas: c.canvas };
  }
  return glow.canvas;
}
const KIND = { built: 'solid', cooking: 'half', planned: 'faint' };
const busy = i => F[i].st == 'cooking' || F[i].work || (i == now && !F[i].place);
const spot = (f, i) => [f.x + (busy(i) ? 22 : f.look == 'town' ? -1 : -4), f.y + (busy(i) ? 25 : 28)];
const stand = i => { const f = F[i]; return [f.x + (f.look == 'town' ? 16 : busy(i) ? 31 : 29), f.y + 35]; };

// ---- names, counts, bubble
const cv = $('#world'), cx = cv.getContext('2d'), names = $('#names');
let pan = null, drag = null, S = 3, cam = [0, 0], here = TOWN, hero = null, walk = null, open = null, now = -1;
let calm = matchMedia('(prefers-reduced-motion:reduce)').matches, T = 1500, last = 0;
const many = (list, n = 8) => list.slice(0, n).join(', ') + (list.length > n ? ` and ${list.length - n} more` : '');
F.forEach((f, i) => {
  const b = document.createElement('button');
  b.dataset.i = i; b.innerHTML = '<span><b></b><em></em></span>'; b.querySelector('b').textContent = f.name;
  names.append(b);
  $(`#text>article[data-i="${i}"] .looks`).textContent = PLACES[f.look].slice(0, 2).join(': ');
});
function count() {
  $('#bar').replaceChildren(); $('#sum').textContent = Object.keys(KIND).map(s => {
    const list = real.filter(f => f.st == s);
    list.forEach(() => { const i = document.createElement('i'); i.className = s; $('#bar').append(i); });
    return `${list.length} ${s}`;
  }).join(', ');
  $$('#names>button').forEach((b, i) => {
    const f = F[i];
    b.className = 'isle px ' + f.st;
    b.setAttribute('aria-label', `${f.name}${f.place ? '' : ', ' + f.st}, looks like a ${PLACES[f.look][0].toLowerCase()}`);
  });
}
function tell() {  // the small second line under a name
  const t = {};
  if (typeof open == 'number' || walk && walk.visit) E.forEach(e => {
    if (e.a == here) t[e.b] = e.both ? 'they help each other' : 'it needs this';
    if (e.b == here) t[e.a] = e.both ? 'they help each other' : 'it helps this';
  });
  $$('#names em').forEach((m, i) => m.textContent = t[i] || (i == now ? 'Claude is working here' : F[i].changed.length ? 'changed' : i == TOWN ? 'home town' : ''));
}
function say(s) { $('#say').hidden = !s; if (s) $('#say p').textContent = s; }
function bubble() {  // next to the town if the sea is free there, else in the top strip, else at the bottom
  const b = $('#say'), f = F[TOWN];
  if (b.hidden) return;
  b.className = ''; b.style.left = b.style.top = '';
  const x = (f.x + f.w / 2 + 3 - cam[0]) * S, y = (f.y + 10 - cam[1]) * S, right = x + b.offsetWidth, low = y + b.offsetHeight;
  const covers = F.some(o => { const u = (o.x - cam[0]) * S, w = o.w / 2 * S, v = (o.y - cam[1]) * S; return x < u + w && right > u - w && y < v + 60 * S && low > v - 10 * S; });
  if (!covers && right < innerWidth && low < innerHeight) { b.style.left = x + 'px'; b.style.top = y + 'px'; return; }
  const strip = $('#top').getBoundingClientRect().right + 12;
  b.className = 'strip';
  if (strip + b.offsetWidth < innerWidth) b.style.left = strip + 'px'; else b.className = 'low';
}

// ---- camera
function room() { const w = innerWidth, h = innerHeight, side = open !== null && w > WIDE ? 476 : 0, low = open !== null && w <= WIDE ? h * .62 : 0; return [w - side, h - low - TOP]; }
const goal = () => { const [w, h] = innerWidth > WIDE ? room() : [innerWidth, innerHeight - TOP]; return Math.max(1.75, Math.min(4, Math.floor(Math.min(w / (D.w + 6), h / (D.h + 4)) * 4) / 4)); };
function fitView(s) {
  S = typeof s == 'number' ? s : goal();
  names.classList.toggle('far', S < 2.25);
  cv.width = Math.ceil(innerWidth / S); cv.height = Math.ceil(innerHeight / S);
  cv.style.width = cv.width * S + 'px'; cv.style.height = cv.height * S + 'px';
  look(true);
}
function look(atOnce) {
  const [w, h] = room(), vw = w / S, vh = h / S, aim = pan || [hero[0] - vw / 2, hero[1] - vh / 2];
  const ax = D.w <= vw ? (D.w - vw) / 2 : Math.max(-6, Math.min(D.w - vw + 6, aim[0]));
  const ay = D.h <= vh ? (D.h - vh) / 2 : Math.max(-6, Math.min(D.h - vh + 10, aim[1]));
  const k = atOnce || calm || drag ? 1 : .14;
  cv.style.cursor = D.w > vw || D.h > vh ? 'grab' : '';
  cam[0] += (ax - cam[0]) * k; cam[1] += (ay - TOP / S - cam[1]) * k;
}

// ---- ways over the bridges and the sea
const onLand = (x, y, m = 0) => F.findIndex(f => Math.abs(x - f.x) < f.w / 2 + m && y > f.y && y < f.y + 46);
function straight(out, points) {
  points.forEach(p => { const u = out[out.length - 1], n = Math.ceil(Math.hypot(p[0] - u[0], p[1] - u[1])); for (let i = 1; i <= n; i++) out.push([u[0] + (p[0] - u[0]) * i / n, u[1] + (p[1] - u[1]) * i / n]); });
  return out;
}
function sail(a, b) {  // shortest way over the sea, on a grid of small squares; passing under a bridge counts as a detour
  const q = 3, ox = -15, oy = -6, w = Math.ceil((D.w + 30) / q), h = Math.ceil((D.h + 24) / q), cost = new Uint8Array(w * h).fill(1);
  const at = (x, y) => Math.round((y - oy) / q) * w + Math.round((x - ox) / q), s = stand(a), t = stand(b);
  E.forEach(e => e.pts.forEach(p => cost[at(p[0], p[1])] = 6));
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const x = ox + i * q, y = oy + j * q; if (F.some(f => Math.abs(x - f.x) < f.w / 2 + 7 && y > f.y - 4 && y < f.y + 66)) cost[j * w + i] = 0; }
  const from = at(s[0], F[a].y + 69), to = at(t[0], F[b].y + 69), dist = new Float64Array(w * h).fill(1e9), prev = new Int32Array(w * h).fill(-1), todo = [[from]];
  dist[from] = 0;
  for (let k = 0; k < todo.length && dist[to] > k / 2; k++) for (const n of todo[k] || []) {
    if (dist[n] * 2 < k - 1) continue;
    const x = n % w, y = n / w | 0;
    for (let v = -1; v < 2; v++) for (let u = -1; u < 2; u++) {
      const X = x + u, Y = y + v, m = Y * w + X;
      if (X < 0 || Y < 0 || X >= w || Y >= h || !cost[m]) continue;
      const z = dist[n] + cost[m] * (u && v ? 1.41 : 1);
      if (z < dist[m] - 1e-9) { dist[m] = z; prev[m] = n; const c = Math.ceil(z * 2); (todo[c] = todo[c] || []).push(m); }
    }
  }
  const mid = [];
  for (let n = to; n >= 0; n = prev[n]) mid.unshift([ox + n % w * q, oy + (n / w | 0) * q]);
  const o = straight([s], [...mid, t]);
  return o.map((p, i) => { const r = Math.min(6, i, o.length - 1 - i), z = o.slice(i - r, i + r + 1), x = z.reduce((n, p) => n + p[0], 0) / z.length, y = z.reduce((n, p) => n + p[1], 0) / z.length; return [x, y, onLand(x, y) < 0 ? 1 : 0]; });
}
function route(a, b) {
  if (a == b) return [stand(b)];
  const from = { [a]: null }, q = [a];
  while (q.length) { const n = q.shift(); for (const e of E) for (const [u, v, r] of [[e.a, e.b, 0], [e.b, e.a, 1]]) if (u == n && !(v in from)) { from[v] = [u, e, r]; q.push(v); } }
  if (!(b in from)) return sail(a, b);
  const legs = [], out = [stand(a)];
  for (let n = b; from[n]; n = from[n][0]) legs.unshift(from[n]);
  legs.forEach(([, e, r]) => { const p = r ? [...e.pts].reverse() : e.pts; straight(out, [p[0]]); p.forEach(x => out.push(x)); });
  return straight(out, [stand(b)]);
}
function travel(i, end) {  // `end` opens the panel when the user asked for this trip
  const r = route(here, i); here = i;
  if (calm || r.length < 2) { walk = null; hero = stand(i); tell(); if (end) end(); return; }
  walk = { r, at: 0, v: Math.max(75, r.length / 1.7), end, visit: !!end }; tell();
}
const press = i => $$('.isle').forEach(b => b.setAttribute('aria-pressed', b.dataset.i == i));
function goTo(i) {
  i = +i; pan = null; say(''); press(i);
  if (open !== null && open !== i) { open = null; $('#panel').classList.add('shut'); }
  travel(i, () => show(i));
}

// ---- the panel
function show(i, focus = true) {
  open = i; const f = F[i];
  $$('#text>article').forEach(a => a.hidden = a.dataset.i != i);
  $('#panel').classList.remove('shut'); $('#mark').className = 'px ' + f.st; $('#mark').hidden = !!f.place; $('#mark span').textContent = f.st;
  $('#text').scrollTop = 0; if (focus) $(`#text>article[data-i="${i}"] h2`).focus({ preventScroll: true });
  press(i); tell(); stage();
}
function shut() {
  const i = open; open = null; $('#panel').classList.add('shut'); press(-1); tell();
  $(`.isle[data-i="${i}"]`).focus({ preventScroll: true });
  follow();
}
const shot = $('#shot'), sc = shot.getContext('2d');
function stage() {
  const k = 3, f = F[open], g = GR[f.st], c = sc;
  shot.width = Math.ceil(shot.clientWidth / k); shot.height = Math.ceil(shot.clientHeight / k);
  const w = shot.width, h = shot.height, mx = w >> 1;
  c.fillStyle = '#8fd3ec'; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 3; i++) { const u = (T / 40000 + i * .37) % 1.2 - .1; dot(c, '#fff', u * w, 4 + i * 5, 14, 3); dot(c, '#fff', u * w + 3, 3 + i * 5, 8, 5); }
  dot(c, g[0], 0, h - 11, w, 11); dot(c, g[2], 0, h - 11, w, 1);
  for (let i = 0; i < 40; i++) dot(c, g[1], rnd(i, 7) * w, h - 9 + rnd(i, 8) * 9);
  if (busy(open)) { place(c, f.look, KIND[f.st], mx + 30, h - 8); chef(c, mx - 12, h - 5, T); }
  else if (f.st == 'planned') { place(c, f.look, 'faint', mx, h - 7); fog(c, mx, h - 44, 120, T, 3); }
  else { place(c, f.look, 'solid', mx, h - 8); alive(c, f.look, mx, h - 8, T); if (f.look != 'town') { put(c, TREE, mx - 52, h - 19); put(c, TREE, mx + 42, h - 17); } }
}

// ---- what is happening now
let seen = '', told = null;
function explainLive(d) { const s = JSON.stringify(d); if (s != seen) { seen = s; told = d; news(); } fresh(); }
function news() {
  const d = told, before = F.map(f => f.st).join();
  F.forEach(f => {
    const started = !f.place && d.started && d.started[f.name];
    f.work = !!started; f.st = started && f.base != 'built' ? 'cooking' : f.base; f.files = started || []; f.changed = !f.place && d.changed && d.changed[f.name] || [];
  });
  if (F.map(f => f.st).join() != before) { paint(); count(); }
  $('#live').hidden = !d.live; $('#problem').hidden = !d.problem; $('#problem').textContent = d.problem || '';
  F.forEach((f, i) => {
    const note = $(`#text>article[data-i="${i}"] .note`), lines = [];
    if (f.work) lines.push(`Claude is ${f.base == 'built' ? 'changing' : 'building'} this.` + (f.files.length ? ` Files so far: ${many(f.files)}.` : ''));
    else if (f.changed.length) lines.push(`Changed since this was written: ${many(f.changed)}.`);
    if (i == TOWN && d.unknown && d.unknown.length) lines.push(`New files that belong to no feature yet: ${many(d.unknown)}.`);
    note.textContent = lines.join(' '); note.hidden = !lines.length;
  });
  tell();
  if (d.story && d.story != D.stamp && keep('tried') != d.story) again(d.story);
}
function fresh() {  // which island Claude works on; after ten quiet minutes nobody does
  const d = told, n = d && d.now, was = now;
  now = n && Date.now() / 1000 - n.at < 600 ? (n.lab ? LAB : real.findIndex(f => f.name == n.name)) : -1;
  if (now != was) { tell(); if (open === null && !walk && hero) follow(); }
}
function follow() { if (now >= 0 && now != here && open === null) { say(''); travel(now); } }
function keep(key, value) {  // survives loading the page again; some browsers refuse, then the page just starts fresh
  try { if (value === undefined) return JSON.parse(sessionStorage.getItem('explain ' + key)); sessionStorage.setItem('explain ' + key, JSON.stringify(value)); } catch (e) { return null; }
}
function again(story) {
  keep('tried', story);
  if (keep('tried') != story) return;
  const pane = open !== null && $$('[role=tab]', $(`#text>article[data-i="${open}"]`)).findIndex(t => t.getAttribute('aria-selected') == 'true');
  keep('view', { here: F[here].name, open: open === null ? null : F[open].name, pane, scroll: $('#text').scrollTop });
  location.reload();
}
function ask() { const s = document.createElement('script'); s.src = 'live.js?' + Date.now(); s.onload = s.onerror = () => s.remove(); document.head.append(s); }

// ---- every frame
function frame(time) {
  requestAnimationFrame(frame);
  const dt = Math.min(100, time - last);
  if (dt < 40) return;
  last = time; if (!calm) T += dt;
  const z = goal(); if (S != z) fitView(calm || Math.abs(z - S) <= .25 ? z : S + Math.sign(z - S) * .25);
  if (walk) {
    walk.at += walk.v * dt / 1000;
    const p = walk.r[Math.min(walk.r.length - 1, walk.at | 0)];
    walk.flip = p[0] < hero[0]; hero = p;
    if (walk.at >= walk.r.length - 1) { const end = walk.end; walk = null; hero = stand(here); if (end) end(); else { tell(); follow(); } }
  } else hero = stand(here);
  look();
  const c = cx, ox = Math.round(-cam[0]), oy = Math.round(-cam[1]);
  c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = '#58b4d8'; c.fillRect(0, 0, cv.width, cv.height);
  const turn = (n, size) => (n % size + size) % size;
  for (let i = 0; i < 70; i++) { const u = (T / 2600 + rnd(i, 1)) % 1; if (u < .5) dot(c, '#83cfe8', turn(rnd(i, 2) * (cv.width + 60) + ox, cv.width + 60) - 30, turn(rnd(i, 5) * (cv.height + 40) + oy, cv.height + 40) - 20, 3 + (u > .2 ? 3 : 0), 1); }
  c.drawImage(land.canvas, ox - PAD, oy - PAD); c.setTransform(1, 0, 0, 1, ox, oy);
  if (open !== null || walk && walk.visit) c.drawImage(glowing(here), -PAD, -PAD);
  F.forEach((f, i) => {
    if (f.x + ox < -90 || f.x + ox > cv.width + 90) return;
    if (f.st == 'built' && f.look != 'town' && !busy(i) && rnd(i, 3) < .7) put(c, TREE, f.x - f.w / 2 + 4, f.y + 6);
    place(c, f.look, KIND[f.st], ...spot(f, i));
    if (busy(i)) chef(c, f.x - 13, f.y + 35, T); else if (f.st == 'planned') fog(c, f.x, f.y - 4, 84, T, i); else alive(c, f.look, ...spot(f, i), T + i * 700);
  });
  const [hx, hy, sea] = hero, X = Math.round(hx) - 6, Y = Math.round(hy) - 15, step = walk && !sea ? [0, 1, 0, 2][(T / 110 | 0) % 4] : 0, up = step ? 1 : 0;
  c.globalAlpha = .25; dot(c, '#1b2a3a', X + 2, Y + 14, 8, 2); c.globalAlpha = 1;
  if (!sea) put(c, LEGS[step], X, Y + 13 - up);
  put(c, HERO, X, Y - up + (sea ? 1 : 0), walk && walk.flip);
  if (sea) put(c, BOAT, X - 4, Y + 11 + (T / 300 | 0) % 2);
  $$('.isle').forEach((b, i) => { const f = F[i]; b.style.setProperty('--w', (f.w + 10) * S + 'px'); b.style.left = (f.x + ox) * S + 'px'; b.style.top = (f.y + 41 + oy) * S + 'px'; });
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
  const b = e.target.closest('.isle,.go'); if (b) return drag && drag.on || goTo(b.dataset.i);
  const t = e.target.closest('[role=tab]'); if (t) tab(t);
});
$('#shut').onclick = shut;
function pause(on) { calm = on; $('#pause').setAttribute('aria-pressed', on); $('#pause span').textContent = on ? 'Play animation' : 'Pause animation'; }
$('#pause').onclick = () => pause(!calm);
addEventListener('pointerdown', e => { if (e.target == cv || e.target.closest('.isle')) drag = { x: e.clientX, y: e.clientY, cam: [...cam] }; });
addEventListener('pointerup', () => setTimeout(() => drag = null));
addEventListener('pointercancel', () => drag = null);
addEventListener('pointermove', e => {
  if (!drag || !drag.on && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
  drag.on = 1; pan = [drag.cam[0] - (e.clientX - drag.x) / S, drag.cam[1] + TOP / S - (e.clientY - drag.y) / S];
});
cv.onclick = e => {
  if (drag && drag.on) return;
  const x = e.clientX / S + cam[0], y = e.clientY / S + cam[1], i = F.findIndex(f => Math.abs(x - f.x) < f.w / 2 && y > f.y - 6 && y < f.y + 50);
  if (i >= 0) goTo(i); else if (open !== null) shut();
};
document.addEventListener('keydown', e => {
  if (e.key == 'Escape' && open !== null) return shut();
  const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
  if (!d || e.target.closest('#text')) return;
  e.preventDefault();
  let best = null, least = 1e9;
  F.forEach((f, i) => { const x = f.x - F[here].x, y = f.y - F[here].y, along = x * d[0] + y * d[1], off = Math.abs(x * d[1]) + Math.abs(y * d[0]); if (i != here && along > 8 && along + off * 2 < least) { least = along + off * 2; best = i; } });
  if (best !== null) goTo(best);
});

// ---- start, or go on where the page was before it loaded again
paint(); count(); if (calm) pause(true);
const view = keep('view'), find = name => F.findIndex(f => f.name == name);
keep('view', null);
if (view && find(view.here) >= 0) here = find(view.here);
hero = stand(here); addEventListener('resize', () => fitView()); fitView(); tell();
if (view && find(view.open) >= 0) {
  show(find(view.open), false);
  const t = $$('[role=tab]', $(`#text>article[data-i="${open}"]`))[view.pane]; if (t) tab(t);
  $('#text').scrollTop = view.scroll;
} else if (!view) say(real.length ? 'Click an island. I’ll show you what it does.' : 'Nothing here yet. Islands appear when you agree on a plan.');
ask(); setInterval(() => { ask(); fresh(); }, 1000);
requestAnimationFrame(frame);
