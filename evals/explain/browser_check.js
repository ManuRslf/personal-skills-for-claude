// Checks the map in a real browser. Put the pages of made_up.py in one folder and serve it:
//   python3 evals/explain/made_up.py <folder>
//   python3 -m http.server 8932 --bind 127.0.0.1 --directory <folder>
// and run this with Playwright.
// SHOTS: an existing folder for pictures, or '' for none.
async (first) => {
  const SITE = 'http://127.0.0.1:8932/', SHOTS = '';
  // a hidden browser, so that a real mouse on the screen can't disturb; each part has its own page; a few run at the same time, more would make the pictures too slow to measure
  const browser = await first.context().browser().browserType().launch({ headless: true, channel: 'chrome' });
  const part = (title, work) => async () => {
    const begun = Date.now();
    const context = await browser.newContext(), page = await context.newPage(), out = [], bad = [], state = { live: null };  // live: what live.js says; null: there is no such file
    const ok = (name, value) => out.push((value ? 'ok   ' : 'FAIL ') + name);
    const shot = async name => { if (SHOTS) await page.screenshot({ path: SHOTS + name + '.png' }); };
    const wait = ms => page.waitForTimeout(ms), until = (f, arg) => page.waitForFunction(f, arg).then(() => wait(120));
    const drawn = () => page.evaluate(() => new Promise(done => { let n = 0, was = last; const look = () => { if (last != was) { was = last; n++; } if (n > 1) done(); else requestAnimationFrame(look); }; look(); }));  // two more pictures are on the screen
    page.setDefaultTimeout(9000);
    page.on('pageerror', e => bad.push('error: ' + e.message));
    page.on('console', m => { if (m.type() === 'error') bad.push('console: ' + m.text()); });
    await page.route('**/live.js*', r => r.fulfill({ contentType: 'text/javascript', body: state.live ? `explainLive(${JSON.stringify(state.live)})` : '' }));
    const load = async (w = 1440, h = 900, file = 'map') => { await page.setViewportSize({ width: w, height: h }); await page.goto(SITE + file + '.html?' + Math.random()); await drawn(); await wait(300); };
    const index = name => page.evaluate(n => F.findIndex(f => f.name == n), name);
    const opened = async () => { await wait(100); await until(() => open !== null && !move && fade == 1); };
    const close = async () => { if (await page.evaluate(() => open !== null)) { await page.locator('#shut').click(); await until(() => !move && fade == 1); } };
    const go = async name => { await close(); await page.locator(`.house[data-i="${await index(name)}"]`).click(); await opened(); };
    const seen = sel => page.evaluate(s => $(`#text>article[data-i="${open}"] ${s}`)?.textContent, sel);
    const now = (name, extra = {}) => ({ name, file: 'x', at: Date.now() / 1000, ...extra });
    try { await load(); const base = await page.evaluate(() => ({ story: D.stamp, live: true, now: null, started: {}, changed: {}, unknown: [], problem: '' })); await work({ page, ok, out, shot, wait, until, drawn, load, index, opened, go, seen, now, state, base }); }
    catch (e) { bad.push(title + ': ' + e.message.slice(0, 600)); }
    await context.close();
    return { out: out.map(o => o.replace(/^(\S+ +)/, `$1${title}: `)), bad, took: `${title} ${Math.round((Date.now() - begun) / 1000)}` };
  };
  const walking = ({ page, until, wait }) => ({
    arrived: async () => { await until(() => !walk && !move); await wait(700); },
    fine: () => page.evaluate(() => { const r = $$('.house')[W[tour].i].getBoundingClientRect(), c = $('#tour').getBoundingClientRect(), way = new Set(W.map(w => w.i)), text = $('#stop').textContent;
        return [here == W[tour].i && Math.hypot(hero[0] - stand(here)[0], hero[1] - stand(here)[1]) < 2 || 'not there', r.top > 60 && r.bottom < c.top && r.left > -2 && r.right < innerWidth + 2 || 'house not in sight ' + [r.top, r.bottom, c.top].map(Math.round),
          c.left >= 0 && c.right <= innerWidth && c.bottom <= innerHeight || 'card not in the window', text.includes(F[W[tour].i].name) && text.includes(W[tour].say) || 'text', $('em', $$('.house')[W[tour].i]).textContent.startsWith('stop ') || 'number',
          F.every((_, i) => way.has(i) ? cur[i].a == 1 : cur[i].a < .35) || 'light', !$('.house.needs,.house.helps,.house.both') || 'colors', $('#where').textContent == `${tour + 1} of ${W.length}` || 'count'].filter(x => x !== true); }),
  });
  const follow = (w, h, file) => async tools => {  // one use, from house to house
    const { page, ok, shot, until, load } = tools, { arrived, fine } = walking(tools);
    await load(w, h, file); await page.locator('#follow').click(); const wrong = [], n = await page.evaluate(() => W.length);
    for (let k = 0; k < n; k++) { await arrived(); wrong.push(...(await fine()).map(x => `${k + 1}: ${x}`)); if (k == 1 || k == 4) await shot(`walk-${file}-${k + 1}`); if (k < n - 1) await page.locator('#next').click(); }
    ok(`${file} ${w}: all ${n} stops in order, in sight, above the card ${wrong.slice(0, 3)}`, n > 2 && !wrong.length);
    if (file != 'hub') return;
    ok('a stop says what it gets from earlier stops', await page.evaluate(() => { const told = W.map((w, k) => { stop(k); return [w.i, $('#stop').textContent, W.slice(0, k).map(x => x.i)]; }); return told.some(([i, text]) => text.includes(' gives it ')) && told.every(([i, text, past]) => !text.includes(' gives it ') || E.some(e => e.a == i && past.includes(e.b) && text.includes(`${F[e.b].name} gives it ${e.why}`))); }));
    ok('the last button ends it, and nothing stays lit', (await page.locator('#next').textContent()) === 'Done' && await page.locator('#next').click().then(() => until(() => tour < 0 && $('#tour').hidden && !$('#follow').hidden && cur.every(p => p.a == 1))).then(() => true, () => false));
  };
  const USED = { now: [1234567, 1.3042, 5.1], all: [108240954, 62.956284, 324.232361], since: '2026-12-22', counting: false, more: false, currency: 'CHF', per_dollar: .8648, checked: '2026-12-24' };
  const at_work = list => list.map(([id, name, more = {}]) => ({ id, name, kind: 'Explore', job: 'Find ' + id, file: 'app/x.py', lab: false, does: 'look', at: Date.now() / 1000, ...more }));
  const purse = (w, h) => async ({ page, ok, shot, until, drawn, load, base, state }) => {  // the count of tokens never covers a house, a name or a sign that can't be dragged away
    for (const file of ['map', 'none', 'five', 'hub', 'long', 'thirty']) {
      state.live = { ...base, story: '', tokens: USED }; await load(w, h, file); await until(() => !$('#spent').hidden && !move);
      const look = () => page.evaluate(() => {
        const c = $('#spent').getBoundingClientRect(), hit = r => r.left < c.right - 1 && r.right > c.left + 1 && r.top < c.bottom - 1 && r.bottom > c.top + 1, [x, y] = room(), fits = scene.w * S <= x && scene.h * S <= y;
        const land = F.flatMap((f, i) => at(i) ? [{ n: f.name, left: cur[i].x - f.w / 2 * S, right: cur[i].x + f.w / 2 * S, top: cur[i].y - 20 * S, bottom: cur[i].y + 42 * S }] : []);
        const names = $$('.house').filter((b, i) => at(i)).map((b, i) => Object.assign(b.getBoundingClientRect(), { n: b.textContent })), signs = $$('.sign').map(b => b.getBoundingClientRect());
        const wrong = fits ? [...land, ...names, ...signs].filter(hit).map(r => r.n || 'a sign') : TOP + y > c.top + 6 ? ['the last row stays under it'] : [];
        return c.width ? [...wrong, ...(c.left < 0 || c.bottom > innerHeight || c.right > innerWidth ? ['outside'] : [])] : [];
      });
      const wrong = await look(), n = await page.evaluate(() => real.length); if (file == 'hub') await shot(`purse-${w}`);
      for (let i = 0; i < n; i += 3) { await page.evaluate(i => { if (!calm) pause(true); show(i, false, false); }, i); await drawn(); wrong.push(...await look()); }
      ok(`${file} ${w}x${h}: the count covers nothing ${wrong.slice(0, 3)}`, !wrong.length);
    }
  };
  const overlap = (w, h) => async ({ page, ok, shot, drawn, load }) => {  // nothing on top of anything else: every made-up project, whole map and all close-ups
    const look = () => page.evaluate(() => {
      const wrong = [], free = open !== null && !small() ? $('#panel').getBoundingClientRect().left : innerWidth, top = $('#top').getBoundingClientRect();
      const box = r => ({ l: r.left, r: r.right, t: r.top, b: r.bottom }), hit = (a, b) => a.l < b.r - 1 && a.r > b.l + 1 && a.t < b.b - 1 && a.b > b.t + 1;
      const seen = $$('.house').filter(b => b.style.visibility != 'hidden').map(b => { const i = +b.dataset.i, p = cur[i], w = F[i].w / 2 * S; return { n: F[i].name, name: box(b.getBoundingClientRect()), land: { l: p.x - w, r: p.x + w, t: p.y, b: p.y + 44 * S } }; });
      const signs = $$('.sign').map(s => ({ n: 'sign ' + s.textContent, ...box(s.getBoundingClientRect()) }));
      seen.forEach((a, k) => { seen.slice(k + 1).forEach(b => { if (hit(a.name, b.name) || hit(a.name, b.land) || hit(a.land, b.name) || hit(a.land, b.land)) wrong.push(a.n + ' on ' + b.n); }); signs.forEach(g => { if (hit(a.name, g) || hit(a.land, g)) wrong.push(a.n + ' on ' + g.n); }); });
      scene.trees.forEach(([x, y]) => { const tree = { l: x - 5, r: x + 6, t: y - 15, b: y + 2 }, near = (l, t, w, h) => hit(tree, { l, r: l + w, t, b: t + h });
        if (scene.boxes.some(b => near(b.x, b.y - 17 / S, b.w, b.h + 17 / S)) || F.some((f, i) => at(i) && near(at(i)[0] - f.w / 2 - 6, at(i)[1] - 20, f.w + 12, 61 + 70 / S)) || (scene.lanes || []).some(l => near(l.from[0], l.from[1] - 8, l.to[0] - l.from[0], 16))) wrong.push('a tree in the way'); });
      const fits = scene.w <= room()[0] / S && scene.h <= room()[1] / S;
      seen.forEach(a => { if (a.name.b - a.name.t > (near && near.why ? 104 : 88)) wrong.push(a.n + ' is too high'); });
      if (near && !fits) wrong.push(F[open].name + ' needs dragging');
      if (fits) seen.forEach(a => { if (a.name.l < 0 || a.name.r > free || a.name.b > innerHeight || hit(a.land, box(top))) wrong.push(a.n + ' outside'); });
      if (near) { const want = [...new Set([open, ...needs(open), ...helps(open)])].map(i => F[i].name).sort().join(), have = seen.map(a => a.n).sort().join(); if (want != have) wrong.push(F[open].name + ' shows ' + have); if (scene.lanes.length > 2) wrong.push('lanes'); }
      $$('.house').forEach((b, i) => { const s = $('span', b); if (at(i) && (s.scrollWidth > s.clientWidth || b.scrollWidth > b.clientWidth)) wrong.push(F[i].name + ' is cut off');
        const text = $('b', b).firstChild, room = (F[i].w + 10) * S - 20; let from = 0;  // a word may only be broken when small letters don't help
        for (const word of at(i) ? F[i].name.split(' ') : []) { const r = document.createRange(); r.setStart(text, from); r.setEnd(text, from += word.length); from++; if (new Set([...r.getClientRects()].map(q => q.top)).size > 1 && !word.includes('-') && wordWidth(word, 10) < room) wrong.push(word + ' is broken'); } });
      return { wrong, fits };
    });
    for (const file of ['map', 'none', 'one', 'five', 'hub', 'hub-old', 'long', 'thirty']) {
      await load(w, h, file); const wrong = [], n = await page.evaluate(() => real.length); let r = await look(), fits = 0; wrong.push(...r.wrong); const all = r.fits;
      if (SHOTS) await shot(`${file}-${w}`);
      for (let i = 0; i < n; i++) { await page.evaluate(i => { if (!calm) pause(true); show(i, false, false); }, i); await drawn(); r = await look(); wrong.push(...r.wrong); fits += await page.evaluate(() => !!near); }
      ok(`${file} ${w}x${h}: nothing overlaps; whole map ${all ? 'fits' : 'needs dragging'}, ${fits} of ${n} have a close-up ${wrong.slice(0, 4)}`, !wrong.length);
    }
  };
  const start = Date.now(), done = [], parts = [
    part('1440x900', overlap(1440, 900)), part('1280x720', overlap(1280, 720)), part('390x844', overlap(390, 844)),
    part('start and clicks', async ({ page, ok, out, shot, wait, until, load, index, opened, go, seen }) => {
    await load(); await shot('1-start');
    ok('works without live.js, and does not say Live', await page.locator('#live').isHidden());
    ok('counts', (await page.locator('#sum').textContent()) === '3 built, 1 cooking, 1 planned');
    out.push(...await page.evaluate(() => {
      const res = [], say = (n, list) => res.push((list.length ? 'FAIL ' : 'ok   ') + n + ' ' + list), wet = [], jump = [];
      const on = (x, y) => F.findIndex((f, i) => { const [u, v] = whole.spots[i]; return Math.abs(x - u) < f.w / 2 && y > v && y < v + 42; });
      F.forEach((_, a) => F.forEach((_, b) => { if (a == b) return; const r = route(a, b), l = r[r.length - 1], t = stand(b);
        if (r.some(q => { const k = on(q[0], q[1]); return k >= 0 && k != a && k != b; })) wet.push(a + '>' + b);
        if (Math.hypot(l[0] - t[0], l[1] - t[1]) > 2 || r.some((q, i) => i && Math.hypot(q[0] - r[i - 1][0], q[1] - r[i - 1][1]) > 9)) jump.push(a + '>' + b); }));
      say('nobody walks through another house', wet); say('every trip arrives without jumps', jump); return res;
    }));
    for (const file of ['hub', 'five', 'thirty', 'long']) {
      await load(1440, 900, file); const bad = await page.evaluate(() => {
        const wrong = [], n = F.length, on = (x, y) => F.findIndex((f, i) => { const [u, v] = whole.spots[i]; return Math.abs(x - u) < f.w / 2 && y > v && y < v + 42; });
        for (let k = 0; k < 60; k++) { const a = k * 7 % n, b = (k * 11 + 3) % n; if (a == b) continue; const r = route(a, b), l = r[r.length - 1], t = stand(b);
          if (r.some(q => { const h = on(...q); return h >= 0 && h != a && h != b; })) wrong.push('through a house ' + a + '>' + b);
          if (r.some(q => whole.trees.some(([x, y]) => Math.abs(q[0] - x) < 6 && q[1] > y - 8 && q[1] < y + 6))) wrong.push('through a tree ' + a + '>' + b);
          if (Math.hypot(l[0] - t[0], l[1] - t[1]) > 2 || r.some((q, i) => i && Math.hypot(q[0] - r[i - 1][0], q[1] - r[i - 1][1]) > 9)) wrong.push('jump ' + a + '>' + b); }
        return wrong; });
      ok(`walking through ${file} ${bad.slice(0, 3)}`, !bad.length);
    }
    await load(); await go('Tests'); ok('laboratory: ' + await seen('.looks'), (await seen('.looks')) === 'Laboratory: where things are tested'); await shot('2-laboratory');
    ok('no status mark on the laboratory', await page.locator('#mark').isHidden());
    ok('the laboratory has no close-up and stays in view', await page.evaluate(() => { const r = $(`.house[data-i="${LAB}"]`).getBoundingClientRect(); return !near && r.left >= 0 && r.right <= $('#panel').getBoundingClientRect().left; }));
    await go('Shopping list'); await page.getByRole('tab', { name: 'Still to cook' }).locator('visible=true').click(); ok('still to cook', (await page.locator('.ticket').locator('visible=true').textContent()).includes('amounts')); await shot('3-cooking');
    await page.getByRole('tab', { name: 'Step by step' }).locator('visible=true').click(); const w = page.locator('.walk').locator('visible=true');
    await w.getByText('Next').click(); ok('next step', (await w.locator('span').textContent()) === 'Step 2 of 2'); await w.getByText('Show all').click(); ok('all steps', await page.locator('.steps li').locator('visible=true').count() === 2);
    await page.locator('.house', { hasText: 'Recipe collection' }).click(); await opened(); ok('a click on a neighbor opens it', (await seen('h2')) === 'Recipe collection');
    await page.keyboard.press('Escape'); ok('Escape closes', await page.evaluate(() => open === null)); await wait(400);
    ok('after Escape nothing is lit', await until(() => cur.every(p => p.a == 1) && $('#line').hidden).then(() => true, () => false)); const was = await page.evaluate(() => document.activeElement.dataset.i);
    for (const k of ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']) if (was === await page.evaluate(() => document.activeElement.dataset.i)) await page.keyboard.press(k);
    await wait(500); const to = await page.evaluate(() => document.activeElement.dataset.i); ok('arrow keys go to another house and light it', to !== was && await page.evaluate(() => open === null && (over == document.activeElement.dataset.i || F[document.activeElement.dataset.i].place)));
    await page.keyboard.press('Enter'); await opened(); ok('Enter opens it', to == await page.evaluate(() => open));
    ok('the words: village square, cooking, and no islands', await page.evaluate(() => { const all = document.body.innerText + $('#say').textContent; return /village square/.test($('#names').textContent) && /1 cooking/.test($('#sum').textContent) && !/island|chef|\bsea\b/i.test(all); }));
    await go('Sharing'); await shot('4-planned'); await page.locator('#shut').click();
    await page.locator('#pause').click(); const t = await page.evaluate(() => T); await wait(250); ok('pause', t === await page.evaluate(() => T)); await page.locator('#pause').click();
    }),
    part('live', async ({ page, ok, shot, wait, until, load, go, seen, now, state, base }) => {
    state.live = base; await load(); await wait(1200); ok('says Live', await page.locator('#live').isVisible());
    state.live = { ...base, now: now('Recipe collection') }; await wait(4200);
    ok('the character walks to the house Claude works on', await page.evaluate(() => F[here].name == 'Recipe collection' && !walk && open === null && !near));
    ok('its ground stays green', await page.evaluate(() => F[here].st == 'built')); ok('the name says so', (await page.locator('.house', { hasText: 'Claude is working here' }).count()) === 1); await shot('5-working');
    await go('Search'); state.live = { ...base, now: now('Shopping list') }; await wait(2500);
    ok('an open panel is not disturbed', await page.evaluate(() => F[open].name == 'Search')); await page.keyboard.press('Escape'); await wait(3500);
    ok('after closing, the character goes back to work', await page.evaluate(() => F[here].name == 'Shopping list' && open === null));
    state.live = { ...base, started: { Search: ['recipes/search.py'] }, now: now('Search') }; await wait(4500);
    ok('a finished house stays green while it is changed', await page.evaluate(() => { const i = F.findIndex(f => f.name == 'Search'); return F[i].st == 'built' && busy(i) && $('#sum').textContent == '3 built, 1 cooking, 1 planned'; }));
    await go('Search'); ok('and says so: ' + await seen('.note'), (await seen('.note')) == 'Claude is changing this. Files so far: recipes/search.py.'); await shot('5-changing'); await page.keyboard.press('Escape');
    state.live = { ...base, now: now('Tests', { lab: true }) }; await wait(5000); ok('test files lead to the laboratory', await page.evaluate(() => here == LAB));
    state.live = { ...base, started: { Sharing: ['share/mail.py'] }, changed: { Search: ['recipes/search.py'] }, unknown: ['notes/<b>x</b>.py'], now: now('Sharing') }; await wait(5000);
    ok('a started feature is cooking', await page.evaluate(() => F.find(f => f.name == 'Sharing').st == 'cooking') && (await page.locator('#sum').textContent()) === '3 built, 2 cooking, 0 planned'); await shot('6-started');
    await go('Sharing'); ok('its files so far: ' + await seen('.note'), (await seen('.note')).includes('share/mail.py')); await shot('7-started-panel');
    await go('Search'); ok('changed: ' + await seen('.note'), (await seen('.note')).includes('Changed since this was written: recipes/search.py'));
    await go('recipe-box'); ok('unknown files in the town, as plain text', (await seen('.note')).includes('notes/<b>x</b>.py'));
    await page.keyboard.press('Escape'); state.live = { ...base, now: now('Search', { at: Date.now() / 1000 - 700 }) }; await wait(1500); ok('old news is no news', await page.evaluate(() => now === -1));
    state.live = { ...base, problem: 'The story could not be read: x' }; await wait(1500); ok('a problem is shown', await page.locator('#problem').isVisible());
    }),
    part('new story', async ({ page, ok, wait, load, go, state, base }) => {  // load once, come back to the same place, never in circles
      await page.addInitScript(() => { window.ghosts = 0; const look = () => { try { if (near) ghosts = Math.max(ghosts, cur.filter((p, i) => !near.spots[i] && p.a > 0).length); } catch (e) { /* not there yet */ } requestAnimationFrame(look); }; requestAnimationFrame(look); });
      state.live = base; await load();
    state.live = base; await wait(1200); await go('Shopping list'); await page.getByRole('tab', { name: 'Step by step' }).locator('visible=true').click();
    let loads = 0; page.on('load', () => loads++); state.live = { ...base, story: 'another ' + Math.random() }; await wait(4500);
    ok('a new story loads the page once, not in circles: ' + loads, loads === 1);
    const ghosts = await page.evaluate(() => window.ghosts); ok('the close-up comes back without other houses: ' + ghosts, ghosts === 0);
    ok('same house, panel and tab afterwards', await page.evaluate(() => F[here].name == 'Shopping list' && open === here && $(`#text>article[data-i="${open}"] [role=tab][aria-selected=true]`).textContent == 'Step by step'));
    }),
    part('pointing', async ({ page, ok, shot, wait, until, load, opened }) => {  // lights up what is linked, and only that
    await load(1440, 900, 'hub'); ok('the features that many others need are marked before anyone points', await page.evaluate(() => {
      const s = $$('.house.star').map(b => +b.dataset.i);
      return s.length == 3 && Math.min(...s.map(i => helps(i).length)) >= Math.max(3, ...real.map((_, i) => s.includes(i) ? 0 : helps(i).length)) && s.every(i => $('em', $$('.house')[i]).textContent == `★ helps ${helps(i).length} others`);
    }));
    await load(1440, 900, 'thirty'); ok('in a big project the top ones are marked', await page.evaluate(() => { const s = $$('.house.star').map(b => helps(+b.dataset.i).length), most = Math.max(...real.map((_, i) => helps(i).length)); return s.length == 3 && s.includes(most); })); await load(1440, 900, 'five'); ok('no star when nothing helps three others', await page.evaluate(() => real.every((_, i) => helps(i).length < 3) && !$('.house.star'))); await load(1440, 900, 'hub');
    const hubs = await page.evaluate(() => real.map((_, i) => i).sort((a, b) => Object.keys(linked(b)).length - Object.keys(linked(a)).length));
    const both = await page.evaluate(() => real.findIndex((_, i) => Object.values(linked(i)).includes('both')));
    for (const [i, name] of [[hubs[0], 'most links'], [hubs[13], 'fewest links'], [both, 'help each other']]) {
      await page.locator(`.house[data-i="${i}"]`).hover(); await wait(900); await shot('point-' + name.replace(/ /g, '-'));
      ok('pointing (' + name + '): colors, words, fading and the sentence', await page.evaluate(i => { if (!$('#say').hidden) return false; const how = linked(i), b = $$('.house'), n = needs(i).length, h = helps(i).length;
        return F.every((_, k) => k == i ? b[k].classList.contains('me') && cur[k].a == 1 : how[k] ? b[k].classList.contains(how[k]) && (b[k].classList.contains('weak') ? !/is |will /.test($('em', b[k]).textContent) : $('em', b[k]).textContent == (how[k] == 'both' ? 'needed and helped' : `${F[k].st == 'planned' || F[i].st == 'planned' ? 'will be' : 'is'} ${how[k] == 'needs' ? 'needed' : 'helped'}`)) && cur[k].a == 1 : !b[k].matches('.needs,.helps,.both') && cur[k].a < .35)
          && $('#line').textContent.replace(' (thick ring: the main ones)', '') == `${F[i].name} ${n ? 'needs ' + n : 'needs nothing'} and ${h ? 'helps ' + h : 'nothing needs it'}`; }, i));
    }
    await page.locator(`.house[data-i="${hubs[0]}"]`).hover(); await wait(900);
    ok('four links stand out, the first of each side among them; the others are thin', await page.evaluate(i => { const all = Object.keys(linked(i)).map(Number), thin = $$('.house.weak').map(b => +b.dataset.i), side = k => getComputedStyle($('span', $$('.house')[k])).backgroundColor;
      const main = all.filter(k => !thin.includes(k)), rich = m => { const d = ground(all.find(k => linked(i)[k] == 'helps'), 'helps', m).getContext('2d').getImageData(0, 0, 80, 64).data; let n = 0; for (let p = 0; p < d.length; p += 4) if (d[p] == 0xb5 && d[p + 1] == 0x26) n++; return n; };
      return all.length > 6 && main.length == 4 && [needs(i)[0], helps(i)[0]].every(k => k === undefined || main.includes(k)) && !thin.some(k => main.some(m => side(m) == side(k))) && rich(true) > 0 && rich(true) * 2 < rich(false) && $('#line').textContent.endsWith('(thick ring: the main ones)'); }, hubs[0]));
    await page.locator(`.house[data-i="${hubs[13]}"]`).hover(); await wait(500); ok('a house with few links: all of them stand out', await page.evaluate(i => Object.keys(linked(i)).length < 5 && !$('.house.weak') && !$('#line').textContent.includes('thick'), hubs[13]));
    const flash = await page.evaluate(async () => {
      const a = $$('.house'), rest = ms => new Promise(r => setTimeout(r, ms)), dark = [], eye = new MutationObserver(() => dark.push(!$('.house.me')));
      a[0].onmouseenter(); eye.observe(names, { subtree: true, attributes: true, attributeFilter: ['class'] });
      a[0].onmouseleave(); await rest(80); a[1].onmouseenter(); await rest(300); eye.disconnect(); a[1].onmouseleave(); return dark.some(Boolean);
    });
    ok('no flash between two houses', !flash);
    await page.mouse.move(700, 895); ok('pointing at the grass: all houses clear again', await until(() => cur.every(p => p.a == 1) && $('#line').hidden && !$('.house.needs,.house.helps')).then(() => true, () => false));
    await page.locator(`.house[data-i="${hubs[0]}"]`).hover(); await until(() => over >= 0); for (let i = 0; i < 12; i++) { await page.mouse.move(700 + i * 4, 893 + i % 2); await wait(40); }
    ok('the light also goes out while the mouse keeps moving over the grass', await page.evaluate(() => over === -1));
    await page.locator(`.house[data-i="${await page.evaluate(() => TOWN)}"]`).click(); await opened(); const free = await page.evaluate(() => real.findIndex((_, i) => helps(i).length && cur[i].x + 60 < $('#panel').getBoundingClientRect().left));
    await page.locator(`.house[data-i="${free}"]`).hover(); await wait(500); ok('with the panel of the town open, pointing still lights the links', await page.evaluate(i => $$('.house.me').length == 1 && $$('.house.helps,.house.both').length == helps(i).length, free)); await page.locator('#shut').click(); await wait(700);
    await page.locator(`.house[data-i="${hubs[0]}"]`).click(); await opened(); await shot('close-up-most-links');
    ok('close-up: signs with numbers', await page.evaluate(() => { const [a, b] = $$('.sign').map(s => s.textContent), n = needs(open).length, h = helps(open).length; return a == (n ? `It needs ${n}` : 'It needs nothing') && b.startsWith(h ? `It helps ${h}` : 'Nothing needs it'); }));
    ok('close-up: every linked house says what it gives or gets', await page.evaluate(() => { const later = k => F[k].st == 'planned' || F[open].st == 'planned', em = k => $('em', $$('.house')[k]).textContent;
      return near.why && needs(open).every(k => em(k).startsWith(later(k) ? 'will give ' : 'gives ')) && helps(open).filter(k => !needs(open).includes(k)).every(k => em(k).startsWith(later(k) ? 'will get ' : 'gets ')); }));
    ok('close-up: the panel says it too, the main links first', await page.evaluate(() => { const li = $$(`#text>article[data-i="${open}"] .why li`), box = $('#text').getBoundingClientRect(); return li.length == needs(open).length + helps(open).length && li.map(l => +$('button', l).dataset.i).join() == [...needs(open), ...helps(open)].join() && li.every(l => l.offsetHeight && l.getBoundingClientRect().right <= box.right); }));
    ok('the four tabs of a finished feature stand on one line', await page.evaluate(() => { const t = $$(`#text>article[data-i="${open}"] [role=tab]`); return t.length == 4 && new Set(t.map(b => b.offsetTop)).size == 1; }));
    const cut = await page.evaluate(async () => { const bad = [], was = E.map(e => e.why); E.forEach(e => e.why = 'permission to load terrain and buildings');
      for (let i = 0; i < real.length; i++) { show(i, false, false); await new Promise(requestAnimationFrame); if (near && near.why) $$('.house').forEach((b, k) => { const em = $('em', b); if (near.spots[k] && k != i && (em.scrollHeight > em.clientHeight + 1 && !em.textContent.includes(' and gets ') || b.offsetHeight > 104)) bad.push(`${F[i].name}: ${F[k].name}`); }); }
      E.forEach((e, k) => e.why = was[k]); return bad; });
    ok('close-up: a reason of six words is never cut off ' + cut.slice(0, 3), !cut.length);
    const mutual = await page.evaluate(i => { show(i); return Object.keys(linked(i)).find(k => linked(i)[k] == 'both'); }, both); await opened(); ok('close-up: a house that gives and gets says both', await page.evaluate(k => / and gets? /.test($('em', $$('.house')[k]).textContent), mutual)); await page.evaluate(i => show(i), hubs[0]); await opened();
    const next = await page.evaluate(() => helps(open)[0]); await page.locator(`.house[data-i="${next}"]`).click(); await opened(); ok('a neighbor becomes the middle one', await page.evaluate(n => open == n && here == n, next)); await shot('close-up-neighbor');
    await page.locator('#whole').click(); await wait(900); ok('Whole map goes back', await page.evaluate(() => open === null && !near && $('#whole').hidden));
    }),
    part('other windows', async ({ page, ok, shot, wait, until, load, index, seen }) => {
    await load(1280, 680); await shot('8-laptop'); await load(420, 800); await shot('9-phone');
    await page.locator('.house', { hasText: 'Shopping list' }).click(); await wait(700); await shot('9-phone-open');
    ok('phone: no close-up, links stay lit', await page.evaluate(() => !near && open !== null && Object.entries(linked(open)).every(([k, how]) => $(`.house[data-i="${k}"]`).classList.contains(how))));
    ok('an older story without reasons: plain names in the panel', await page.locator('.why').count() === 0 && await page.locator('.go').locator('visible=true').count() > 0);
    await page.locator('.go', { hasText: 'Recipe collection' }).locator('visible=true').click(); await wait(700); ok('phone: a button in the panel opens the linked house', (await seen('h2')) === 'Recipe collection');
    await load(420, 800, 'thirty'); const sign = () => page.evaluate(() => $('.sign').getBoundingClientRect().top); let top = await sign(); ok('a high map starts at the top', top > 40 && top < 90);
    await page.mouse.move(200, 400); await page.mouse.wheel(0, 500); for (let k = 0; k < 30 && !((top = await sign()) < -300); k++) await wait(200); ok('the wheel moves the map', top < -300); await page.mouse.wheel(0, -900); await wait(1500);
    const c0 = await page.evaluate(() => cam[1]); let moved = 0;
    for (const [from, to] of [[700, 300], [300, 700]]) { await page.mouse.move(8, from); await page.mouse.down(); await page.mouse.move(8, to, { steps: 8 }); await page.mouse.up(); await wait(300); moved = Math.max(moved, Math.abs(await page.evaluate(() => cam[1]) - c0)); }
    ok('dragging moves the map and opens nothing', moved > 50 && await page.evaluate(() => open === null && !walk));
    const lost = []; for (let i = 0; i < 12; i++) { await page.keyboard.press('Tab'); await until(() => { const b = document.activeElement.closest('.house'), r = b && b.getBoundingClientRect(); return !b || r.top > 50 && r.bottom < innerHeight + 1 && r.left > -20 && r.right < innerWidth + 20; }).catch(async () => lost.push(await page.evaluate(() => document.activeElement.textContent))); }
    ok('the Tab key brings each house into the window ' + lost, !lost.length);
    await load(900, 800, 'thirty'); const turns = [];
    for (let i = 0; i < 30; i += 3) {  // a name just under the bar, where the sentence makes the bar higher
      const spot = await page.evaluate(i => { over = -1; tell(); const low = $('#hud').getBoundingClientRect().bottom; pan = [at(i)[0] - 450 / S, at(i)[1] + 41 - (low + 4 - TOP) / S - TOP / S + TOP / S]; window.still = null; return low; }, i);
      await until(() => { if (window.still && still[0] == last) return false; const done = window.still && Math.abs(still[1] - cam[1]) < .02; window.still = [last, cam[1]]; return done; });  // the map stands still
      const p = await page.evaluate(i => { const r = $$('.house')[i].getBoundingClientRect(); return [r.left + r.width / 2, r.top + 8]; }, i); if (p[1] < 40 || p[1] > 140) continue;
      await page.mouse.move(...p); turns.push(await page.evaluate(async () => { let n = 0, was = over; for (const end = performance.now() + 900; performance.now() < end;) { await new Promise(requestAnimationFrame); if (over != was) { n++; was = over; } } return n; })); await page.mouse.move(890, 790); await wait(200);
    }
    ok('no flicker under the bar: ' + turns, turns.length > 1 && turns.every(n => n < 3));
    await load(390, 844, 'hub'); await page.evaluate(() => show(TOWN)); await wait(700); await page.locator('#shut').click(); await wait(1200);
    ok('phone: after closing, the house is still in the window', await page.evaluate(() => { const r = $$('.house')[TOWN].getBoundingClientRect(); return r.top > 40 && r.bottom < innerHeight; }));
    await page.emulateMedia({ reducedMotion: 'reduce' }); await load(); const still = await page.evaluate(() => T); await wait(300);
    ok('reduced motion: nothing moves by itself', still === await page.evaluate(() => T)); await page.locator(`.house[data-i="${await index('Tests')}"]`).click(); await wait(200); ok('reduced motion: opens at once', await page.evaluate(() => open == LAB));
    await page.emulateMedia({ reducedMotion: null });
    await load(); await page.evaluate(() => { const k = document.createElement('canvas'), n = Object.keys(PLACES); k.width = 660; k.height = 412; const c = k.getContext('2d'); c.fillStyle = '#b6ecae'; c.fillRect(0, 0, 660, 412); n.forEach((l, i) => { const x = 58 + i % 6 * 108, y = 58 + (i / 6 | 0) * 80; place(c, l, 'solid', x, y); alive(c, l, x, y, 3000); }); k.style.cssText = 'position:fixed;left:0;top:0;width:1440px;height:899px;z-index:99;image-rendering:pixelated'; document.body.append(k); });
    await shot('places'); ok('places: ' + await page.evaluate(() => Object.keys(PLACES).length), true);
    }),
    part('the top bar', async ({ page, ok, shot, wait, until, load }) => {  // in every width; nothing moves or wraps when someone points at a house
      const bar = () => page.evaluate(() => { const r = s => $(s).getBoundingClientRect(), t = $('#tools'); return { high: Math.max(r('#hud').height, t.offsetHeight), hud: r('#hud').right, tools: r('#tools').left, end: Math.max(...['#hud', '#tools', '#line'].map(s => r(s).right)), sign: r('.sign').top, low: r('#hud').bottom, text: $('#line').scrollWidth <= $('#line').clientWidth, title: r('h1').width }; });
      for (const w of [1440, 1366, 1280, 1024, 850, 780]) {
        await load(w, 800, 'hub'); const rest = await bar(); const long = await page.evaluate(() => real.map((f, i) => [f.name.length, i]).filter(([, i]) => cur[i].y < innerHeight - 150).sort((a, b) => b[0] - a[0])[0][1]); await page.locator(`.house[data-i="${long}"]`).hover(); await until(() => over >= 0); const lit = await bar(); if (w == 1280 || w == 850) await shot('bar-' + w);
        ok(`${w}: one line, the same height, inside the window ${JSON.stringify([rest, lit])}`, rest.high < 48 && lit.high == rest.high && lit.end <= w - 8 && rest.end <= w - 8 && lit.hud <= lit.tools && lit.text && rest.sign > rest.low - 1);
      }
      for (const w of [1366, 1024, 900, 780]) { await load(w, 800, 'thirty'); await page.evaluate(() => show(0)); await wait(700); if (w == 1024) await shot('bar-open'); ok(`${w}: buttons beside the open panel, title readable, all pieces of the bar`, await page.evaluate(() => { const b = $('#bar'), p = b.lastChild.getBoundingClientRect(); return $('#tools').getBoundingClientRect().right <= $('#panel').getBoundingClientRect().left && (!$('#hud').offsetWidth || $('h1').scrollWidth <= $('h1').clientWidth) && (!b.offsetWidth || p.width > .5 && p.right <= b.getBoundingClientRect().right + 1); })); }
      await load(390, 844, 'thirty'); ok('phone: all pieces of the bar', await page.evaluate(() => { const b = $('#bar'), p = b.lastChild.getBoundingClientRect(); return p.width > .5 && p.right <= b.getBoundingClientRect().right + 1; }));
      for (const [w, h, file] of [[1440, 900, 'thirty'], [1280, 800, 'hub'], [1280, 720, 'five'], [1100, 800, 'hub']]) { await load(w, h, file); if (w == 1280) await shot('hint-' + file); ok(`${file} ${w}: the first hint covers no name`, await page.evaluate(() => { const h = $('#say').getBoundingClientRect(); return !$('#say').hidden && $$('.house,.sign').every(b => { const r = b.getBoundingClientRect(); return r.right < h.left || r.left > h.right || r.bottom < h.top || r.top > h.bottom; }); })); }
    }),
    part('keys and place', async ({ page, ok, shot, wait, until, load, state, opened }) => {
      await load(1440, 900, 'hub'); const i = await page.evaluate(() => { const n = real.map((_, i) => needs(i).length && helps(i).length > 2 ? i : -1).filter(i => i >= 0)[0]; show(n); return n; }); await opened();
      await page.keyboard.press('Tab'); for (const k of ['ArrowRight', 'ArrowLeft']) { await page.evaluate(i => $$('.house')[i].focus(), i); await page.keyboard.press(k); await wait(200); if (k == 'ArrowRight') await shot('focus');
        ok(k + ': the house with the focus looks different from its neighbors', await page.evaluate(() => { const me = document.activeElement, look = b => getComputedStyle(b).backgroundColor + getComputedStyle($('span', b)).backgroundColor; return me.matches('.house') && +me.dataset.i != open && $$('.house').filter(b => b != me && at(+b.dataset.i) && b.className == me.className).every(b => look(b) != look(me)); })); }
      state.live = { live: true, now: null, started: {}, changed: {}, unknown: [], problem: '' }; await load(1280, 800, 'thirty'); await page.mouse.move(640, 500); await page.mouse.wheel(0, 200); await until(() => pan && !pan.start && Math.abs(cam[1] + TOP / S - pan[1]) < .2);
      const y = await page.evaluate(() => cam[1]); let loads = 0; page.on('load', () => loads++); state.live = { ...state.live, story: 'another' }; await wait(2600); const then = await page.evaluate(() => cam[1]);
      ok(`a new story leaves the map where it was: ${Math.round(y)} ${Math.round(then)} ${loads}`, loads == 1 && y > 20 && Math.abs(then - y) < 3);
    }),
    part('a real phone', async ({ ok }) => {  // touch, and a page that must not be wider than the screen
      const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }), page = await context.newPage();
      const shot = async name => { if (SHOTS) await page.screenshot({ path: SHOTS + name + '.png' }); };
      for (const file of ['hub', 'five', 'thirty']) {
        await page.goto(SITE + file + '.html'); await page.waitForTimeout(700); await shot('phone-' + file);
        ok(file + ': as wide as the screen', await page.evaluate(() => innerWidth == 390 && $$('.house,.sign').every(b => { const r = b.getBoundingClientRect(); return r.left >= -2 && r.right <= 392; })));
      }
      ok('the hint says tap', await page.evaluate(() => $('#say').textContent.trim().startsWith('Tap')));
      const spot = await page.evaluate(() => { const r = $$('.house').map(b => b.getBoundingClientRect()).find(r => r.top > 100 && r.bottom < 600); return [r.left + 20, r.top + 8]; });
      await page.touchscreen.tap(...spot); await page.waitForTimeout(700); await shot('phone-open');
      ok('a tap opens the panel and lights the links', await page.evaluate(() => open !== null && !near && $$('.house.me').length == 1)); await context.close();
    }),
    part('the walk', async tools => {
      const { page, ok, wait, until, load, state } = tools, { arrived } = walking(tools);
      await load(); ok('no walk in the story: no button', await page.locator('#follow').isHidden());
      await load(1440, 900, 'hub'); await page.locator('#follow').click(); await arrived(); await page.locator('#next').click(); await arrived();
      await page.keyboard.press('ArrowRight'); ok('arrow keys in the card: next', await page.evaluate(() => tour == 2)); await page.keyboard.press('ArrowLeft'); await arrived(); ok('and back', await page.evaluate(() => tour == 1));
      await page.locator('.house', { hasText: 'Calendar' }).hover(); await wait(500); ok('pointing still lights links', await page.evaluate(() => !!$('.house.needs,.house.helps'))); await page.mouse.move(5, 400); await wait(400);
      await page.locator('.house', { hasText: 'Calendar' }).click(); await until(() => open !== null && !move); ok('a click opens the house and hides the card', await page.locator('#tour').isHidden() && await page.locator('#follow').isHidden()); await page.locator('#shut').click(); await until(() => open === null); await arrived();
      ok('after closing, the walk goes on where it was', await page.evaluate(() => tour == 1 && here == W[1].i && !$('#tour').hidden)); ok('footsteps lie on the grass', await page.evaluate(() => !!track && track.length > 20));
      state.live = { live: true, now: { name: await page.evaluate(() => F[W[4].i].name), file: 'x', at: Date.now() / 1000 }, started: {}, changed: {}, unknown: [], problem: '' }; await wait(1800); ok('work of Claude does not pull the character away', await page.evaluate(() => now >= 0 && here == W[1].i));
      let loads = 0; page.on('load', () => loads++); state.live = { ...state.live, now: null, story: 'another' }; await wait(3200); ok('a new story: the walk is still at the same stop ' + loads, loads == 1 && await page.evaluate(() => tour == 1 && here == W[1].i && !$('#tour').hidden)); state.live = null;
      await page.keyboard.press('Escape'); ok('Escape ends it', await page.evaluate(() => tour < 0 && $('#tour').hidden));
      await page.emulateMedia({ reducedMotion: 'reduce' }); await load(1440, 900, 'hub'); await page.locator('#follow').click(); await wait(200); ok('reduced motion: there at once', await page.evaluate(() => !walk && here == W[0].i && cur.every(p => p.a == 1 || p.a < .35))); await page.emulateMedia({ reducedMotion: null });
    }),
    part('walk 1440', follow(1440, 900, 'hub')), part('walk 390', follow(390, 844, 'thirty')), part('walk 1280', follow(1280, 720, 'five')), part('walk 850', follow(850, 700, 'long')),
    part('new flags', async ({ page, ok, shot, wait, until, load, opened }) => {  // houses that changed since the reader last looked
      const flags = () => page.evaluate(() => F.flatMap((f, i) => f.fresh ? [i] : [])), store = f => page.evaluate(f => { const k = 'explain seen ' + location.pathname, s = JSON.parse(localStorage.getItem(k)); new Function('s', f)(s); localStorage.setItem(k, JSON.stringify(s)); }, f);
      await load(1440, 900, 'hub'); ok('the first visit: nothing is new', !(await flags()).length && !(await page.locator('#sum').textContent()).includes('new'));
      const [a, b] = await page.evaluate(() => [F[2].name, F[5].name]); await store(`s[${JSON.stringify(a)}] = 'old'; delete s[${JSON.stringify(b)}]`); await load(1440, 900, 'hub'); await shot('flags');
      ok('a changed and an added house have a flag', (await flags()).join() === '2,5' && (await page.locator('#sum').textContent()).endsWith(', 2 new') && await page.evaluate(() => [2, 5].every(i => $$('.house')[i].getAttribute('aria-label').includes('new since you last looked')) && !$$('.house')[1].getAttribute('aria-label').includes('new since')));
      ok('the flag is on the picture', await page.evaluate(() => { const red = i => { const d = cx.getImageData(Math.round(cur[i].x / S + F[i].w / 2) - 14, Math.round(cur[i].y / S) - 14, 24, 14).data; let n = 0; for (let p = 0; p < d.length; p += 4) if (d[p] == 0xe0 && d[p + 1] == 0x2f && d[p + 2] == 0x3a) n++; return n; }; return red(2) > 40 && red(5) > 40 && red(1) == 0; }));
      await page.locator('.house[data-i="2"]').click(); await opened(); ok('its panel says so', (await page.locator('.fresh').locator('visible=true').textContent()) === 'Changed since you last looked.'); await page.locator('#shut').click(); await wait(600);
      ok('once read, the flag is gone', (await flags()).join() === '5'); await load(1440, 900, 'hub'); ok('also after loading again', (await flags()).join() === '5');
      await page.locator('.house[data-i="5"]').click(); await opened(); ok('an added house is new', (await page.locator('.fresh').locator('visible=true').textContent()) === 'New since you last looked.'); await page.locator('#shut').click(); await wait(500);
      await store('for (const k in s) s[k] = 1'); await load(1440, 900, 'hub'); await page.locator(`.house[data-i="${await page.evaluate(() => TOWN)}"]`).click(); await wait(600); await page.getByRole('button', { name: 'Mark all as seen' }).click(); ok('all at once from the village square', !(await flags()).length && !(await page.locator('.fresh').locator('visible=true').count())); await load(1440, 900, 'hub'); ok('and they stay seen', !(await flags()).length);
      await page.addInitScript(() => Object.defineProperty(window, 'localStorage', { get() { throw new Error('refused'); } })); await load(1440, 900, 'hub'); ok('a browser that refuses to remember: no flags, no trouble', !(await flags()).length && await page.evaluate(() => $$('.house').length == F.length));
    }),
    part('workers', async ({ page, ok, shot, wait, until, load, now, state, base }) => {  // the agents that work for Claude
      const label = name => page.evaluate(n => $('em', $$('.house')[F.findIndex(f => f.name == n)]).textContent, name), send = (list, more = {}) => { state.live = { ...base, workers: at_work(list), ...more }; };
      send([['a1', 'Search'], ['a2', 'Search']]); await load(); await until(() => crew.size == 2);
      ok('who was at work before the page opened is there at once', await page.evaluate(() => [...crew.values()].every(m => !m.walk && F[m.i].name == 'Search')) && await label('Search') === '2 workers here' && (await page.locator('#live').textContent()) === 'Live, 2 workers');
      ok('two at one house don\'t stand on each other', await page.evaluate(() => { const [a, b] = [...crew.values()].map(m => around(m.t)); return Math.hypot(a.x - b.x, a.y - b.y) > 9; }));
      send([['a1', 'Search'], ['a2', 'Search'], ['a3', 'Shopping list']]); await until(() => crew.size == 3 && [...crew.values()][2].walk); await wait(700); await shot('workers-walk');
      ok('a new one comes from the village square', await page.evaluate(() => { const m = [...crew.values()][2]; return m.i == TOWN && F[m.walkTo].name == 'Shopping list'; }));
      await until(() => !crew.get('a3').walk && F[crew.get('a3').i].name == 'Shopping list'); ok('and stays at its house', await label('Shopping list') === '1 worker here');
      ok('its picture is there', await page.evaluate(() => new Promise(done => { const m = crew.get('a3'); m.t = since(2) + .1; setTimeout(() => { const [x, y] = [cur[m.i].x / S, cur[m.i].y / S], d = cx.getImageData(Math.round(x), Math.round(y) + 28, 26, 13).data, coat = P[COATS[m.coat]].slice(1).match(/../g).map(h => parseInt(h, 16)); let n = 0; for (let p = 0; p < d.length; p += 4) if (coat.every((v, k) => d[p + k] == v)) n++; done(n > 9); }, 150); })));
      ok('its round stays on the ground of the house', await page.evaluate(() => { for (let t = 0; t < ROUND; t += .05) { const p = around(t); if (Math.abs(p.x) > 31 || p.y < 6 || p.y > 41) return false; } return true; }));
      send([['a1', 'Search', { does: 'build', job: '<b>Fix</b> it' }], ['a2', 'Tests', { lab: true }], ['a3', 'Shopping list']]); await until(() => out[0].does == 'build');
      ok('one that changes a file: the builder is there too', await page.evaluate(() => busy(F.findIndex(f => f.name == 'Search'))));
      await page.evaluate(() => show(F.findIndex(f => f.name == 'Search'))); await until(() => !move && fade == 1); await shot('workers-near');
      ok('the panel says what it was asked, as plain text', (await page.locator('.note').locator('visible=true').textContent()) === 'A worker builds here: <b>Fix</b> it (app/x.py).');
      ok('in the close-up it is at its house at once', await page.evaluate(() => [...crew.values()].every(m => !m.walk && m.i == m.to)));
      await page.locator('#shut').click(); await until(() => !move && open === null); await page.evaluate(() => show(TOWN)); await wait(200);
      ok('the village square lists all of them', (await page.locator('.note').locator('visible=true').textContent()) === '3 workers are out: <b>Fix</b> it (at Search), Find a2 (at Tests), Find a3 (at Shopping list).');
      await page.locator('#shut').click(); await until(() => !move && open === null);
      send([['a3', 'Recipe collection']]); await until(() => crew.size == 1 && F[crew.get('a3').i].name == 'Recipe collection' && !crew.get('a3').walk); ok('who is done goes home and is gone', await label('Search') === '' && (await page.locator('#live').textContent()) === 'Live, 1 worker');
      send([['a3', 'No such house']]); await until(() => crew.get('a3').i == TOWN && !crew.get('a3').walk); ok('without a known place it waits at the village square', await label(await page.evaluate(() => F[TOWN].name)) === '1 worker here');
      send([['a3', 'Search', { at: Date.now() / 1000 - 700 }]]); await until(() => !crew.size); ok('one that went silent goes home too', (await page.locator('#live').textContent()) === 'Live');
      await page.locator('#pause').click(); send(Array.from({ length: 12 }, (_, k) => ['b' + k, 'Search'])); await until(() => crew.size == 12 && staying(F.findIndex(f => f.name == 'Search')).length == 12); await shot('workers-many');
      ok('paused: there at once, twelve at one house', await label('Search') === '12 workers here' && await page.evaluate(() => new Set([...crew.values()].slice(0, 8).map(m => { const p = around(m.t); return p.x + ' ' + p.y; })).size == 8));
      send([], { now: now('Search') }); await until(() => !crew.size); ok('Claude itself still has its own sentence', await label('Search') === 'Claude is working here');
      state.live = { ...base, workers: undefined, tokens: undefined }; await wait(1200); ok('news from an older version are fine', await page.evaluate(() => !crew.size && $('#spent').hidden));
      state.live = { ...base, story: '', workers: at_work(Array.from({ length: 20 }, (_, k) => ['c' + k, ''])) }; await load(1280, 720, 'thirty'); await until(() => crew.size == 20);
      const speed = await page.evaluate(async () => { const all = real.map((_, i) => i); let k = 0; for (const m of crew.values()) { m.to = all[k++ * 7 % all.length]; m.stay = 20; } const t0 = performance.now(); let most = 0; for (let n = 0; n < 40; n++) { const t = performance.now(); shift(45); most = Math.max(most, performance.now() - t); } return [Math.round(performance.now() - t0), Math.round(most)]; });
      ok(`twenty that set off together keep the picture moving (longest wait ${speed[1]} ms)`, speed[1] < 120);
    }),
    part('tokens', async ({ page, ok, shot, wait, until, load, state, base }) => {  // what Claude used, and what that would cost
      const cells = () => page.evaluate(() => [...$('#spent span').children].map(c => c.textContent).join('|'));
      await load(); ok('no count without live.js', await page.locator('#spent').isHidden());
      state.live = { ...base, tokens: USED }; await until(() => !$('#spent').hidden); await shot('tokens');
      ok('this session, the whole project, and what was saved', await cells() === 'This session|1.2M tokens|CHF 1.30|Whole project|108M tokens|CHF 62.96|Saved by reuse||CHF 324.23');
      await page.locator('#spent').click(); await until(() => open == TOWN && !move); const text = await page.locator('.paid').textContent();
      ok('a click explains it', await page.locator('.paid').isVisible() && ['since 22 December 2026', 'without a subscription', 'prices of 24 December 2026', '1 dollar = CHF 0.86', 'CHF 324.23 more'].every(s => text.includes(s))); await page.locator('#shut').click();
      state.live = { ...base, tokens: { ...USED, now: [950, .0001, 0], all: [999600, 1234.5, 0], counting: true, more: true } }; await until(() => $('#spent').textContent.includes('950'));
      ok('small and large numbers, still counting, a price that is too low', await cells() === 'This session|950 tokens|over CHF 0.01|Project (counting)|1.0M tokens|over CHF 1235' && (await page.locator('.paid').textContent()).includes('the real sum is higher'));
      state.live = { ...base, live: false, tokens: null }; await until(() => $('#spent').hidden); ok('gone when the map is no longer live', await page.evaluate(() => spare == 0 && $('.paid').hidden));
      state.live = { ...base, tokens: USED }; await load(390, 844); await until(() => !$('#spent').hidden); await page.locator('.house').first().click(); await until(() => open !== null && !move); ok('a phone: not over the open panel', !(await page.locator('#spent').isVisible()));
    }),
    part('note', async ({ page, ok, wait, until, load, state, base }) => {  // live news must not wipe out the note about what is new
      await load(1440, 900, 'hub'); await page.evaluate(() => { const k = 'explain seen ' + location.pathname, s = JSON.parse(localStorage.getItem(k)); s[F[2].name] = 'old'; s[F[3].name] = 'old'; localStorage.setItem(k, JSON.stringify(s)); }); await load(1440, 900, 'hub');
      await page.evaluate(() => show(TOWN)); await wait(500); state.live = { ...base, story: '', unknown: ['app/new.py'] }; await until(() => told && told.unknown.length);
      ok('both notes are there', await page.getByRole('button', { name: 'Mark all as seen' }).isVisible() && (await page.locator('.note:not(.fresh)').locator('visible=true').textContent()).includes('app/new.py'));
    }),
    part('rest', async ({ page, ok, shot, wait, until, drawn, load, now, state, base }) => {  // Claude sleeps when it is done or has nothing to do
      await page.addInitScript(() => { window.naps = 0; addEventListener('DOMContentLoaded', () => { const was = asleep; asleep = (...a) => { naps++; was(...a); }; }); });
      const label = () => page.evaluate(() => $('em', $$('.house')[here]).textContent), naps = async () => { await page.evaluate(() => naps = 0); await drawn(); await drawn(); return page.evaluate(() => naps); }, s = () => Date.now() / 1000;
      const send = async (more, sign) => { state.live = { ...base, ...more }; await until(sign); };
      const look = () => page.evaluate(() => { const d = cx.getImageData(Math.round(hero[0] - cam[0]) - 11, Math.round(hero[1] - cam[1]) - 38, 34, 38).data; let h = 0; for (const v of d) h = (h * 31 + v) | 0; return h; });
      await load(); ok('without a live map nobody sleeps', !await naps());
      await send({}, () => told); ok('an older version says nothing about it: awake', !await naps() && !await page.evaluate(() => rest));
      await send({ awake: 0 }, () => rest && !walk); ok('done: asleep, with a sentence', await naps() > 0 && await label() === 'Claude is resting here');
      const a = await look(); await wait(900); ok('the letters z rise and the blanket moves', a !== await look()); await shot('rest');
      await page.locator('#pause').click(); await drawn(); const b = await look(); await wait(900); ok('paused: asleep, and still', b === await look() && await naps() > 0); await page.locator('#pause').click();
      await send({ awake: s(), now: now('Search') }, () => !rest && F[here].name == 'Search' && !walk); ok('work wakes it, and it goes there', !await naps() && await label() === 'Claude is working here');
      await send({ awake: 0, now: now('Search'), started: { 'Shopping list': [] } }, () => rest); ok('done at that house: it sleeps there', await naps() > 0 && await label() === 'Claude is resting here');
      ok('and no hammer moves meanwhile', await page.evaluate(() => { const seen = new Set(), was = builder; builder = (c, x, y, t) => { seen.add(t); was(c, x, y, t); }; return new Promise(done => setTimeout(() => { builder = was; done(seen.size == 1); }, 500)); }));
      await send({ awake: s(), now: null }, () => !rest); await send({ awake: s() - 700, now: null }, () => rest); ok('ten quiet minutes are rest too', await naps() > 0);
      await send({ awake: 0, workers: at_work([['a1', 'Search']]) }, () => out.length && !rest); ok('not while its agents are out', !await naps() && await label() === '1 worker here');
      await send({ awake: 0, live: false }, () => !told.live && !rest); ok('not on a map that is not live', !await naps());
      await send({ awake: 0 }, () => rest && !crew.size); await page.evaluate(() => show(F.findIndex(f => f.name == 'Search'))); await until(() => !move && fade == 1); ok('it sleeps in a close-up too', await naps() > 0 && await label() === 'Claude is resting here'); await shot('rest-near');
      state.live = { ...base, story: '', awake: 0 }; await load(1440, 900, 'five'); await until(() => rest); await page.locator('#follow').click(); await wait(200); ok('it gets up to show the way', !await naps());
    }),
    part('done', async ({ page, ok, shot, wait, until, drawn, load, state, base }) => {  // each finished task is shown once, when somebody looks at the page
      const box = () => page.evaluate(() => $('#done').innerText.replace(/\s+/g, ' ').trim()), away = on => page.evaluate(on => { document.hasFocus = () => !on; }, on), list = (...names) => names.map((name, k) => ({ n: 1000 + k, name }));
      const gone = () => until(() => !party && !$('#done').children.length), tell = async (...names) => { state.live = { ...base, awake: 0, done: list(...names) }; await page.evaluate(n => page_told(n), names.length); };
      await page.addInitScript(() => { window.page_told = n => new Promise(done => { const look = () => told && told.done && told.done.length == n ? setTimeout(done, 60) : setTimeout(look, 40); look(); }); });
      state.live = { ...base, awake: 0, done: list('Old one') }; await load(); await page.evaluate(() => page_told(1)); ok('a first visit: what was done before is no news', await box() === '');
      await away(true); await tell('Old one', '<b>Search</b>'); await wait(1300); ok('nobody looks: it waits', await box() === '');
      await away(false); await page.evaluate(() => dispatchEvent(new Event('focus'))); await wait(700); ok('somebody looks: it is there, as plain text', await box() === '<b>Search</b> done'); await shot('done');
      ok('a check mark, a status for screen readers, and Claude is up and hops', await page.evaluate(() => !!$('#done svg path') && $('#done').getAttribute('role') == 'status' && rest && T - jump < 1600)); await gone();
      await wait(1300); ok('once', await box() === ''); await load(); await wait(1300); ok('also after loading the page again', await box() === '');
      await tell('Old one', '<b>Search</b>', 'A', 'B', 'C', 'D', 'E'); await wait(200); ok('many at once: the last three, and how many more', await box() === 'C done D done E done and 2 more done'); await gone();
      let loads = 0; page.on('load', () => loads++); state.live = { ...base, story: 'another ' + Math.random(), awake: 0, done: [...state.live.done, { n: 2000, name: 'Shopping list' }] };
      await page.waitForEvent('load'); await until(() => party); ok('a new story: the page loads again first, then says it', await box() === 'Shopping list done' && loads === 1);
      state.live = { ...state.live, story: 'a third ' + Math.random() }; await wait(1500); ok('the next new story waits until it was read', loads === 1 && await box() === 'Shopping list done'); await page.waitForEvent('load'); ok('and then comes', true);
      await page.locator('#pause').click(); state.live = { ...state.live, done: [{ n: 3000, name: 'Paused' }] }; await until(() => party); ok('paused: it is just there', await page.evaluate(() => getComputedStyle($('#done>div')).animationName == 'none' && getComputedStyle($('#done svg')).animationName == 'none')); await gone(); await page.locator('#pause').click();
      state.live = { ...state.live, live: false, done: [{ n: 4000, name: 'Not live' }] }; await wait(1500); ok('not on a map that is not live', await box() === '');
      const long = 'Internationalization_of_everything_that_is_written_on_the_page and more words so that'; const fits = [];
      for (const [w, h, n] of [[1440, 900, 5000], [820, 700, 6000], [390, 844, 7000]]) { state.live = { ...base, story: '', done: [] }; await load(w, h); await page.evaluate(() => show(1)); await until(() => !move); state.live = { ...base, story: '', awake: 0, done: [{ n, name: long }, { n: n + 1, name: 'B' }] }; await until(() => party); await wait(500);
        fits.push(await page.evaluate(() => { const r = $('#done').getBoundingClientRect(), p = $('#panel').getBoundingClientRect(), t = $('#top').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.top >= t.bottom && (r.right <= p.left || r.bottom <= p.top) || [r.left, r.right, r.top, r.bottom, p.left, p.top].map(Math.round).join(); })); await shot('done-' + w); }
      ok('a long name fits next to an open house, in every window ' + fits, fits.every(f => f === true));
    }),
    part('done, no storage', async ({ page, ok, wait, until, load, state, base }) => {  // a browser that remembers nothing
      await page.addInitScript(() => { for (const k of ['localStorage', 'sessionStorage']) Object.defineProperty(window, k, { get() { throw new Error('no'); } }); });
      const box = () => page.evaluate(() => $('#done').innerText.trim()); state.live = { ...base, awake: 0, done: [{ n: 1, name: 'Old one' }] }; await load(); await until(() => told); await wait(300); const first = await box();
      state.live = { ...base, story: 'another', awake: 0, done: [{ n: 1, name: 'Old one' }, { n: 2, name: 'Search' }] }; await until(() => party); const second = await box(); await until(() => !party); await wait(1500);
      ok('still each one once', first === '' && second.replace(/\s+/g, ' ') === 'Search done' && await box() === '');
    }),
    part('count 1440x900', purse(1440, 900)), part('count 1280x720', purse(1280, 720)), part('count 1024x700', purse(1024, 700)), part('count 390x844', purse(390, 844)),
  ];
  await Promise.all(Array.from({ length: 10 }, async () => { while (parts.length) done.push(await parts.shift()()); }));
  await browser.close();
  return { seconds: Math.round((Date.now() - start) / 1000), took: done.map(d => d.took).join(', '), out: done.flatMap(d => d.out), bad: done.flatMap(d => d.bad) };
}
