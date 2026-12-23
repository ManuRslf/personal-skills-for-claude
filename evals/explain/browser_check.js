// Checks the map in a real browser. Draw the toy project's map, serve its folder, then run this with Playwright:
//   python3 -m http.server 8932 --bind 127.0.0.1 --directory <folder with map.html>
// SHOTS: an existing folder for pictures, or '' for none.
async (page) => {
  const URL = 'http://127.0.0.1:8932/map.html', SHOTS = '';
  const out = [], bad = [];
  const ok = (name, value) => out.push((value ? 'ok   ' : 'FAIL ') + name);
  const shot = async name => { if (SHOTS) await page.screenshot({ path: SHOTS + name + '.png' }); };
  const wait = ms => page.waitForTimeout(ms);
  page.setDefaultTimeout(6000);
  page.on('pageerror', e => bad.push('error: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') bad.push('console: ' + m.text()); });
  let live = null;  // what live.js says; null: there is no such file
  await page.route('**/live.js*', r => live ? r.fulfill({ contentType: 'text/javascript', body: `explainLive(${JSON.stringify(live)})` }) : r.fulfill({ status: 200, contentType: 'text/javascript', body: '' }));
  const load = async (w = 1440, h = 900) => { await page.setViewportSize({ width: w, height: h }); await page.goto(URL + '?' + Math.random()); await wait(400); };
  const index = name => page.evaluate(n => F.findIndex(f => f.name == n), name);
  const opened = async () => { await wait(150); await page.waitForFunction(() => open !== null && !walk); await wait(500); };
  const go = async name => { await page.locator(`.isle[data-i="${await index(name)}"]`).click(); await opened(); };
  const seen = sel => page.evaluate(s => $(`#text>article[data-i="${open}"] ${s}`)?.textContent, sel);
  const now = (name, extra = {}) => ({ name, file: 'x', at: Date.now() / 1000, ...extra });
  try {
    await page.goto(URL); const base = await page.evaluate(() => ({ story: D.stamp, live: true, now: null, started: {}, changed: {}, unknown: [], problem: '' }));
    await load(); await shot('1-start');
    ok('works without live.js, and does not say Live', await page.locator('#live').isHidden());
    ok('counts', (await page.locator('#sum').textContent()) === '3 built, 1 cooking, 1 planned');
    out.push(...await page.evaluate(() => {
      const res = [], say = (n, list) => res.push((list.length ? 'FAIL ' : 'ok   ') + n + ' ' + list), strip = $('#top').getBoundingClientRect(), s = $('#say').getBoundingClientRect();
      say('bridges cross no other island', E.filter(e => e.pts.some(p => { const k = onLand(p[0], p[1], 2); return k >= 0 && k != e.a && k != e.b; })).map(e => F[e.a].name));
      const box = f => ({ l: (f.x - f.w / 2 - cam[0]) * S, r: (f.x + f.w / 2 - cam[0]) * S, t: (f.y - 6 - cam[1]) * S, b: (f.y + 60 - cam[1]) * S });
      say('the top strip covers no island', F.filter(f => box(f).t < strip.bottom).map(f => f.name));
      say('the bubble covers no island', F.filter(f => { const b = box(f); return s.left < b.r && s.right > b.l && s.top < b.b && s.bottom > b.t; }).map(f => f.name));
      const wet = [], jump = [];
      F.forEach((_, a) => F.forEach((_, b) => { if (a == b) return; const r = route(a, b), l = r[r.length - 1], t = stand(b);
        if (r.some(q => q[2]) && r.some(q => { const k = onLand(q[0], q[1]); return k >= 0 && k != a && k != b; })) wet.push(a + '>' + b);
        if (Math.hypot(l[0] - t[0], l[1] - t[1]) > 2 || r.some((q, i) => i && Math.hypot(q[0] - r[i - 1][0], q[1] - r[i - 1][1]) > 9)) jump.push(a + '>' + b); }));
      say('the boat stays on the sea', wet); say('every trip arrives without jumps', jump); return res;
    }));
    // clicks, panel, tabs, steps, keys
    await go('Tests'); ok('laboratory: ' + await seen('.looks'), (await seen('.looks')) === 'Laboratory: where things are tested'); await shot('2-laboratory');
    ok('no status mark on the laboratory', await page.locator('#mark').isHidden());
    ok('all islands visible beside the panel', await page.evaluate(() => { const p = $('#panel').getBoundingClientRect(); return $$('.isle').every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= p.left && r.bottom <= innerHeight; }); }));
    await go('Shopping list'); await page.getByRole('tab', { name: 'Still to cook' }).locator('visible=true').click(); ok('still to cook', (await page.locator('.ticket').locator('visible=true').textContent()).includes('amounts')); await shot('3-cooking');
    await page.getByRole('tab', { name: 'Step by step' }).locator('visible=true').click(); const w = page.locator('.walk').locator('visible=true');
    await w.getByText('Next').click(); ok('next step', (await w.locator('span').textContent()) === 'Step 2 of 2'); await w.getByText('Show all').click(); ok('all steps', await page.locator('.steps li').locator('visible=true').count() === 2);
    await page.locator('.go', { hasText: 'Recipe collection' }).first(); await page.getByRole('tab', { name: 'What it does' }).locator('visible=true').click();
    await page.locator('.go', { hasText: 'Recipe collection' }).locator('visible=true').click(); await opened(); ok('button in the panel goes to the linked island', (await seen('h2')) === 'Recipe collection');
    await page.keyboard.press('Escape'); ok('Escape closes', await page.evaluate(() => open === null)); await wait(400);
    const was = await page.evaluate(() => here); await page.keyboard.press('ArrowUp'); await opened(); ok('arrow keys walk', (await page.evaluate(() => here)) !== was);
    await go('Sharing'); await shot('4-planned'); await page.locator('#shut').click();
    await page.locator('#pause').click(); const t = await page.evaluate(() => T); await wait(250); ok('pause', t === await page.evaluate(() => T)); await page.locator('#pause').click();
    // live: what the page does when live.js changes
    live = base; await load(); await wait(1200); ok('says Live', await page.locator('#live').isVisible());
    live = { ...base, now: now('Recipe collection') }; await wait(4200);
    ok('the character walks to the island Claude works on', await page.evaluate(() => F[here].name == 'Recipe collection' && !walk && open === null));
    ok('its ground stays green', await page.evaluate(() => F[here].st == 'built')); ok('the name says so', (await page.locator('.isle', { hasText: 'Claude is working here' }).count()) === 1); await shot('5-working');
    await go('Search'); live = { ...base, now: now('Shopping list') }; await wait(2500);
    ok('an open panel is not disturbed', await page.evaluate(() => F[open].name == 'Search')); await page.keyboard.press('Escape'); await wait(3500);
    ok('after closing, the character goes back to work', await page.evaluate(() => F[here].name == 'Shopping list' && open === null));
    live = { ...base, started: { Search: ['recipes/search.py'] }, now: now('Search') }; await wait(4500);
    ok('a finished island stays green while it is changed', await page.evaluate(() => { const i = F.findIndex(f => f.name == 'Search'); return F[i].st == 'built' && busy(i) && $('#sum').textContent == '3 built, 1 cooking, 1 planned'; }));
    await go('Search'); ok('and says so: ' + await seen('.note'), (await seen('.note')) == 'Claude is changing this. Files so far: recipes/search.py.'); await shot('5-changing'); await page.keyboard.press('Escape');
    live = { ...base, now: now('Tests', { lab: true }) }; await wait(5000); ok('test files lead to the laboratory', await page.evaluate(() => here == LAB));
    live = { ...base, started: { Sharing: ['share/mail.py'] }, changed: { Search: ['recipes/search.py'] }, unknown: ['notes/<b>x</b>.py'], now: now('Sharing') }; await wait(5000);
    ok('a started feature is cooking', await page.evaluate(() => F.find(f => f.name == 'Sharing').st == 'cooking') && (await page.locator('#sum').textContent()) === '3 built, 2 cooking, 0 planned'); await shot('6-started');
    await go('Sharing'); ok('its files so far: ' + await seen('.note'), (await seen('.note')).includes('share/mail.py')); await shot('7-started-panel');
    await go('Search'); ok('changed: ' + await seen('.note'), (await seen('.note')).includes('Changed since this was written: recipes/search.py'));
    await go('recipe-box'); ok('unknown files in the town, as plain text', (await seen('.note')).includes('notes/<b>x</b>.py'));
    await page.keyboard.press('Escape'); live = { ...base, now: now('Search', { at: Date.now() / 1000 - 700 }) }; await wait(1500); ok('old news is no news', await page.evaluate(() => now === -1));
    live = { ...base, problem: 'The story could not be read: x' }; await wait(1500); ok('a problem is shown', await page.locator('#problem').isVisible());
    // a new story: load once, come back to the same place, never in circles
    live = base; await wait(1200); await go('Shopping list'); await page.getByRole('tab', { name: 'Step by step' }).locator('visible=true').click();
    let loads = 0; page.on('load', () => loads++); live = { ...base, story: 'another ' + Math.random() }; await wait(4500);
    ok('a new story loads the page once, not in circles: ' + loads, loads === 1);
    ok('same island, panel and tab afterwards', await page.evaluate(() => F[here].name == 'Shopping list' && open === here && $(`#text>article[data-i="${open}"] [role=tab][aria-selected=true]`).textContent == 'Step by step'));
    // other windows
    live = null; await load(1280, 680); await shot('8-laptop'); await load(420, 800); await shot('9-phone');
    const c0 = await page.evaluate(() => cam[0]); let moved = 0;
    for (const [from, to] of [[120, 300], [300, 120]]) { await page.mouse.move(from, 660); await page.mouse.down(); await page.mouse.move(to, 660, { steps: 8 }); await page.mouse.up(); await wait(300); moved = Math.max(moved, Math.abs(await page.evaluate(() => cam[0]) - c0)); }
    ok('dragging moves the map and opens nothing', moved > 50 && await page.evaluate(() => open === null && !walk));
    await page.emulateMedia({ reducedMotion: 'reduce' }); await load(); const still = await page.evaluate(() => T); await wait(300);
    ok('reduced motion: nothing moves by itself', still === await page.evaluate(() => T)); await page.locator(`.isle[data-i="${await index('Tests')}"]`).click(); await wait(200); ok('reduced motion: opens at once', await page.evaluate(() => open == LAB));
    await page.emulateMedia({ reducedMotion: null });
    // every place on one sheet
    await load(); await page.evaluate(() => { const k = document.createElement('canvas'), n = Object.keys(PLACES); k.width = 540; k.height = 340; const c = k.getContext('2d'); c.fillStyle = '#b6ecae'; c.fillRect(0, 0, 540, 340); n.forEach((l, i) => { const x = 62 + i % 5 * 106, y = 58 + (i / 5 | 0) * 80; place(c, l, 'solid', x, y); alive(c, l, x, y, 3000); }); k.style.cssText = 'position:fixed;left:0;top:0;width:1440px;height:907px;z-index:99;image-rendering:pixelated'; document.body.append(k); });
    await shot('places'); ok('places: ' + await page.evaluate(() => Object.keys(PLACES).length), true);
  } catch (e) { bad.push(e.message.slice(0, 600)); }
  return { out, bad };
}
