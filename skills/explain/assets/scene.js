// Where everything stands, on the whole map and in the close-up. Only numbers, no drawing.
// All sizes are in map pixels. S is the zoom: something that is always 34 screen pixels high takes 34 / S.
const wide = f => f.look == 'town' ? 92 : 64;
const { wholeMap, closeUp } = (() => {
  const COL = 76, ROOF = 20, EDGE = 4, GAP = 10, LANE = 34;  // house with its plot, roof above the ground, length of a lane
  const sizes = (S, label = 70) => ({ row: ROOF + 41 + Math.ceil(label / S), sign: Math.ceil(17 / S) });  // house with name, half a sign
  const zooms = low => Array.from({ length: (3 - low) * 4 + 1 }, (_, k) => 3 - k / 4);
  const sum = list => list.reduce((a, b) => a + b, 0);

  function fill(spots, list, cols, box, size) {  // houses in rows inside a box, a shorter last row in the middle
    const high = Math.ceil(list.length / cols) * size.row, top = box.y + size.sign + (box.h - size.sign - EDGE - high >> 1) + ROOF;
    list.forEach((i, k) => {
      const row = k / cols | 0, inRow = Math.min(cols, list.length - row * cols);
      spots[i] = [box.x + (box.w - inRow * COL >> 1) + k % cols * COL + COL / 2, top + row * size.row];
    });
  }

  function wholeMap(feats, groups, view) {
    const home = ['town', 'laboratory'].map(look => feats.findIndex(f => f.look == look)).filter(i => i >= 0);
    const room = i => wide(feats[i]) + COL - 64, homeW = sum(home.map(room)) + 2 * (home.length - 1), phone = view.w < 500;
    groups = groups.filter(g => g.of.length);

    // the groups from..to-1 next to each other, each with at most `deep` houses under each other
    function line(from, to, deep, S, size) {
      const boxes = groups.slice(from, to).map(({ name, of }) => {
        const cols = Math.ceil(of.length / deep), text = Math.min(name.length, 24) * 9 + 30;
        return { name, of, cols, w: Math.max(cols * COL + 2 * EDGE, Math.ceil(text / S) + 2 * GAP) };
      });
      const cells = sum(boxes.map(b => b.cols)) * deep, empty = 1 - sum(boxes.map(b => b.of.length)) / cells;
      return { boxes, empty, w: sum(boxes.map(b => b.w)) + GAP * (to - from - 1), h: 2 * size.sign + deep * size.row + EDGE };
    }

    // all groups in lines that fit into w × h, in the most even way; null if there is none
    function lines(S, size, w, h) {
      const known = {}, best = (from, left) => {
        const key = from + ' ' + left;
        if (from == groups.length) return { cost: 0, list: [] };
        if (key in known) return known[key];
        let win = null;
        for (let to = from + 1; to <= (phone ? from + 1 : groups.length); to++) {
          const most = Math.max(...groups.slice(from, to).map(g => g.of.length));
          if (to > from + 1 && line(from, to, most, S, size).w > w) break;
          for (let deep = 1; deep <= most; deep++) {
            const l = line(from, to, deep, S, size), high = l.h + EDGE;
            if (high > left) break;
            const rest = l.w <= w || deep == most ? best(to, left - high) : null;
            if (!rest) continue;
            const cost = rest.cost + (1 - l.w / w) ** 2 + l.empty / 2 + deep ** 2 / 30 + (left == Infinity ? high * 99 : 0);
            if (!win || cost < win.cost) win = { cost, list: [l, ...rest.list] };
          }
        }
        return known[key] = win;
      };
      return best(0, h);
    }

    function build(S, size, list, beside) {
      const spots = [], boxes = [], widest = Math.max(0, ...list.map(l => l.w)), high = part => sum(part.map(l => l.h + EDGE));
      const w = (beside ? widest + GAP + homeW : Math.max(widest, homeW)) + 2 * EDGE;
      let after = list.length, y = EDGE;  // the town comes after this many lines
      const uneven = k => Math.abs(high(list.slice(0, k)) - high(list.slice(k)));
      for (let k = 1; k < list.length; k++) if (uneven(k) < uneven(after)) after = k;
      const all = beside ? list : [...list.slice(0, after), { w: homeW, h: size.row }, ...list.slice(after)];
      const spare = Math.floor(view.h / S) - EDGE - high(all), air = spare < 0 ? GAP : Math.min(GAP, spare / (all.length + 1) | 0);
      const settle = (x, y) => home.forEach(i => { spots[i] = [x + room(i) / 2, y + ROOF]; x += room(i) + 2; });
      all.forEach(l => {
        const more = l.boxes ? (widest - l.w) / l.boxes.length | 0 : 0, grow = phone || more <= COL / 2 ? more : 0;
        let x = w - l.w - grow * (l.boxes || []).length - (beside ? GAP + homeW : 0) >> 1;
        if (!l.boxes) settle(x, y);
        else for (const b of l.boxes) {
          const box = { x, y: y + size.sign, w: b.w + grow, h: l.h - size.sign, name: b.name };
          boxes.push(box); fill(spots, b.of, b.cols, box, size); x += box.w + GAP;
        }
        if (beside) settle(x, y + size.sign + (l.h - size.sign - size.row >> 1));
        y += l.h + EDGE + air;
      });
      return { S, w, h: y - air, spots, boxes };
    }

    for (const S of zooms(1.75)) {
      const size = sizes(S), w = Math.floor(view.w / S) - 2 * EDGE, h = Math.floor(view.h / S) - EDGE;
      const found = homeW <= w && lines(S, size, w, h - size.row - EDGE);
      if (found) return build(S, size, found.list);
      for (let deep = 1; groups.length && deep < 9; deep++) {
        const l = line(0, groups.length, deep, S, size);
        if (l.w + GAP + homeW <= w && l.h + EDGE <= h) return build(S, size, [l], true);
      }
      if (S == 1.75) return build(S, size, lines(S, size, w, Infinity).list);
    }
  }

  function closeUp(i, needs, helps, view, why) {  // why: the names have a reason under them, if there is room for it
    const roomy = why && around(i, needs, helps, view, 104);
    return roomy && roomy.fit >= 1 ? { ...roomy, why: true } : { ...around(i, needs, helps, view, 70), why: false };
  }
  function around(i, needs, helps, view, label) {
    const sides = [needs, helps.filter(k => !needs.includes(k))];
    let win;
    for (const S of zooms(1.5)) {
      const size = sizes(S, label), [left, right] = sides.map(list => list.length ? list.map((_, k) => ({
        cols: k + 1, w: Math.max((k + 1) * COL + 2 * EDGE, 96), h: size.sign + Math.ceil(list.length / (k + 1)) * size.row + EDGE,
      })) : [{ w: 64, h: 60 }]);
      win = null;
      for (const a of left) for (const b of right) {
        const half = Math.max(a.h, b.h) + 1 >> 1, up = EDGE + Math.max(26 + ROOF, half + size.sign);  // above the lanes
        const w = a.w + b.w + 64 + 2 * LANE + 2 * EDGE, h = up + Math.max(size.row - ROOF - 26, half) + EDGE;
        const fit = Math.min(view.w / w, view.h / h) / S;
        if (!win || fit > win.fit) win = { S, size, both: [a, b], w, h, up, fit };
      }
      if (win.fit >= 1) break;
    }
    const { S, size, both, w, h, up, fit } = win, x = EDGE + both[0].w + LANE + 32, spots = { [i]: [x, up - 26] };
    const boxes = both.map((b, k) => ({ x: k ? w - EDGE - b.w : EDGE, y: up - (b.h >> 1), w: b.w, h: b.h, kind: k ? 'helps' : 'needs', count: k ? helps.length : needs.length }));
    boxes.forEach((box, k) => fill(spots, sides[k], both[k].cols, box, size));
    const lanes = [{ kind: 'needs', from: [EDGE + boxes[0].w - 5, up], to: [x - 26, up] }, { kind: 'helps', from: [x + 26, up], to: [boxes[1].x + 5, up] }];
    return { S, w, h, fit, spots, boxes, lanes: lanes.filter((_, k) => sides[k].length) };
  }
  return { wholeMap, closeUp };
})();
