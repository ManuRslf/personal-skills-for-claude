"""Place the islands in rows and draw the bridges between them, with as few crossings as possible."""
import math
import random

W, H = 84, 48                # an island
TOWN_W = 112
GAP, ROW = 12, 33            # sea between two islands side by side, and between two rows
SPACER = 10                  # room for a bridge that passes a row
STEP = H + ROW
TOP, LEFT = 12, 10


def _downhill(names, edges):
    """Every link as (top, bottom), without going round in circles. A feature stands above what it needs."""
    wanted = {n: sum(b == n for _, b in edges) for n in names}
    below = {n: set() for n in names}

    def reaches(a, b):
        seen, todo = set(), [a]
        while todo:
            n = todo.pop()
            if n == b:
                return True
            if n not in seen:
                seen.add(n)
                todo += below[n]
        return False

    pairs = []
    for a, b in edges:
        if (b, a) in edges and (wanted[a], names.index(a)) > (wanted[b], names.index(b)):
            continue  # a link in both directions is one bridge
        pair = (b, a) if reaches(b, a) else (a, b)
        below[pair[0]].add(pair[1])
        pairs.append(pair)
    return pairs


def _rows(linked, pairs):
    depth = {}

    def deep(n):
        if n not in depth:
            depth[n] = max((1 + deep(b) for a, b in pairs if a == n), default=0)
        return depth[n]

    top = max((deep(n) for n in linked), default=-1)
    row = {n: top - depth[n] for n in linked}
    for n in linked:  # what needs nothing comes up as far as it can
        above = [row[a] for a, b in pairs if b == n]
        if depth[n] == 0 and above:
            row[n] = max(above) + 1
    return row, top + 1


def _untangle(row, count, steps, rounds):
    """Order each row so that few bridges cross: try many starts, and sort by the neighbours' places."""
    up, down = {n: [] for n in row}, {n: [] for n in row}
    for a, b in steps:
        down[a].append(b)
        up[b].append(a)
    rows = [[n for n in row if row[n] == i] for i in range(count)]
    between = [[s for s in steps if row[s[0]] == i] for i in range(count)]
    dice, best = random.Random(1), None
    for _ in range(rounds):
        order = [dice.sample(r, len(r)) for r in rows]
        spot = {n: i for r in order for i, n in enumerate(r)}
        for sweep in range(8):
            near = down if sweep % 2 else up
            for i in range(count - 2, -1, -1) if sweep % 2 else range(1, count):
                order[i].sort(key=lambda n: sum(spot[m] for m in near[n]) / len(near[n]) if near[n] else spot[n])
                spot.update({n: k for k, n in enumerate(order[i])})
        crossed = 0
        for level in between:
            ends = [(spot[a], spot[b]) for a, b in level]
            crossed += sum((p[0] - q[0]) * (p[1] - q[1]) < 0 for k, p in enumerate(ends) for q in ends[:k])
        score = crossed, sum(abs(spot[a] - spot[b]) for a, b in steps)
        if best is None or score < best[0]:
            best = score, order
        if best[0][0] == 0 and _ > rounds // 4:
            break
    return best[1] if best else []


def _straighten(rows, steps, width):
    """Move every island towards its neighbours, keeping the order and the gaps."""
    x = {}
    for r in rows:
        at = 0
        for n in r:
            x[n] = at + width[n] / 2
            at += width[n] + GAP
    near = {n: [] for n in x}
    for a, b in steps:
        near[a].append(b)
        near[b].append(a)
    for turn in range(60):
        for r in rows if turn % 2 == 0 else rows[::-1]:
            offset, blocks = [0], []
            for left, right in zip(r, r[1:]):
                offset.append(offset[-1] + width[left] / 2 + GAP + width[right] / 2)
            for i, n in enumerate(r):
                want = sum(x[m] for m in near[n]) / len(near[n]) if near[n] else x[n]
                blocks.append([want - offset[i], 1])
                while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
                    value, size = blocks.pop()
                    blocks[-1] = [(blocks[-1][0] * blocks[-1][1] + value * size) / (blocks[-1][1] + size), blocks[-1][1] + size]
            values = [v for v, size in blocks for _ in range(size)]
            x.update({n: values[i] + offset[i] for i, n in enumerate(r)})
    return x


def place(names, edges, others, town):
    """Spots of all islands as {name: [middle, top, width]}, and one path per bridge."""
    edges = [e for e in edges if e[0] != e[1]]
    pairs = _downhill(names, edges)
    linked = [n for n in names if any(n in pair for pair in pairs)]
    lonely = [n for n in names if n not in linked] + list(others)
    row, count = _rows(linked, pairs)
    width, chains = {n: W for n in linked}, {}
    for a, b in pairs:
        chain = [a]
        for level in range(row[a] + 1, row[b]):
            spacer = (a, b, level)
            row[spacer], width[spacer] = level, SPACER
            chain.append(spacer)
        chains[a, b] = [*chain, b]
    steps = [step for chain in chains.values() for step in zip(chain, chain[1:])]
    rounds = max(20, min(300, 12000 // (len(steps) + 1)))
    x = _straighten(_untangle(row, count, steps, rounds), steps, width)
    shift = LEFT - min((x[n] - width[n] / 2 for n in x), default=0)
    x = {n: v + shift for n, v in x.items()}
    y = {n: TOP + row[n] * STEP for n in x}
    right = max((x[n] + width[n] / 2 for n in x), default=0)
    lonely_rows = max(count, math.ceil(math.sqrt(len(lonely)))) or 1
    rows = max(count, min(lonely_rows, len(lonely)), 1)
    start = right + 2 * GAP if linked else LEFT + TOWN_W + GAP
    spots = {n: [round(x[n]), y[n], W] for n in linked}
    for i, n in enumerate(lonely):
        spots[n] = [round(start + W / 2 + i // lonely_rows * (W + GAP)), TOP + i % lonely_rows * STEP, W]
    right = max([right] + [s[0] + W / 2 for s in spots.values()])

    # the home town: the first free place in the lowest row, else a row of its own
    low = TOP + (rows - 1) * STEP
    taken = [s[0] for s in spots.values() if s[1] == low]
    free = [m for m in range(LEFT + TOWN_W // 2, max(LEFT + TOWN_W // 2 + 1, int(right) - TOWN_W // 2 + 1), 2)
            if all(abs(m - t) >= (W + TOWN_W) / 2 + GAP for t in taken)]
    if not free:
        low, free = low + STEP, [LEFT + TOWN_W // 2]
    spots[town] = [free[0], low, TOWN_W]
    right = max(right, free[0] + TOWN_W / 2)

    leave = {n: sorted((p for p in pairs if p[0] == n), key=lambda p: x[chains[p][1]]) for n in linked}
    enter = {n: sorted((p for p in pairs if p[1] == n), key=lambda p: x[chains[p][-2]]) for n in linked}

    def door(n, side, pair):
        return spots[n][0] + (side.index(pair) - (len(side) - 1) / 2) * min(18, (W - 26) / len(side))

    paths = []
    for pair, chain in chains.items():
        a, b = pair
        px, py = door(a, leave[a], pair), y[a] + H - 6
        d = f"M{px:.0f} {py:.0f}"
        for n in chain[1:]:
            qx, qy = (door(b, enter[b], pair), y[b] + 6) if n == b else (x[n], y[n])
            middle = (py + qy) / 2
            d += f" C{px:.0f} {middle:.0f} {qx:.0f} {middle:.0f} {qx:.0f} {qy:.0f}"
            px, py = qx, qy
            if n != b:
                py = y[n] + H
                d += f" V{py:.0f}"
        both = (a, b) in edges and (b, a) in edges
        up = pair not in edges  # the needing side stands below
        paths.append({"a": b if up else a, "b": a if up else b, "both": both, "up": up, "d": d})
    return {"w": round(right + LEFT), "h": low + H + 24, "spots": spots, "paths": paths}
