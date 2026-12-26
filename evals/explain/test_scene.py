"""Tests for skills/explain/assets/scene.js: where everything stands. Run: python3 -m unittest test_scene"""
import json
import random
import re
import shutil
import subprocess
import sys
import unittest
from collections import Counter
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/explain/scripts"))
import made_up  # noqa: E402
import story  # noqa: E402

SCENE = Path(__file__).resolve().parents[2] / "skills/explain/assets/scene.js"
WHOLE = [(1440, 826), (1280, 646), (1920, 1000), (390, 760)]
CLOSE = [(964, 826), (804, 646)]
SIGNS = ["Start", "Plan the garden", "See the answer", "Look things up", "Everything around the house",
         "At home", "Plan the whole next season", "Extras"]
# runs every case twice, and five times more for the clock; the inputs must come out unchanged
RUN = """
const [file, cases] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const run = new Function(require('fs').readFileSync(file, 'utf8') + ';return { wholeMap, closeUp };')();
console.log(JSON.stringify(cases.map(([name, ...args]) => {
  const before = JSON.stringify(args), out = run[name](...args), same = JSON.stringify(run[name](...args)) == JSON.stringify(out);
  let ms = 1e9;
  for (let i = 0; i < 5; i++) { const t = performance.now(); run[name](...args); ms = Math.min(ms, performance.now() - t); }
  return { out, ms, same: same && JSON.stringify(args) == before };
})));
"""


def node(cases):
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed, so scene.js can't be tested")
    done = subprocess.run(["node", "-e", RUN], input=json.dumps([str(SCENE), cases]), capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def project(sizes, lab=True, signs=SIGNS):
    """(feats, groups) with groups of these sizes; the members of a group are not next to each other in the list."""
    feats = [{"name": f"Feature {i}", "st": "built", "look": "house"} for i in range(sum(sizes))]
    order, groups = random.Random(sum(sizes)).sample(range(len(feats)), len(feats)), []
    for k, size in enumerate(sizes):
        groups.append({"name": signs[k % len(signs)], "of": order[:size]})
        order = order[size:]
    feats += [{"name": "Tests", "st": "built", "look": "laboratory", "place": True}] * lab
    return feats + [{"name": "Garden", "st": "built", "look": "town", "place": True}], groups


def uneven(total, parts):
    """`total` in `parts` groups of very different sizes, each at least 1."""
    rest, sizes = total - parts, [1] * parts
    for k in range(parts):
        sizes[k * 3 % parts if parts % 3 else k] += rest if k == parts - 1 else rest // 2
        rest -= rest if k == parts - 1 else rest // 2
    return sizes


def even(total, parts):
    return [total // parts + (k < total % parts) for k in range(parts)]


def plot(spot, s, wide=64):
    """(left, top, right, bottom) of ground, building and name together."""
    x, y = spot
    return x - wide / 2 - 6, y - 20, x + wide / 2 + 6, y + 41 + 70 / s


def rect(box):
    return box["x"], box["y"], box["x"] + box["w"], box["y"] + box["h"]


def sign(box, s, letters):
    half, middle = (min(letters, 24) * 9 + 30) / s / 2, box["x"] + box["w"] / 2
    return middle - half, box["y"] - 17 / s, middle + half, box["y"] + 17 / s


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > .01 and min(a[3], b[3]) - max(a[1], b[1]) > .01


def inside(a, b):
    return a[0] >= b[0] - .01 and a[1] >= b[1] - .01 and a[2] <= b[2] + .01 and a[3] <= b[3] + .01


class Checks(unittest.TestCase):
    about = ""  # the case that is being checked, for the message

    def _formatMessage(self, msg, standard):
        return f"{self.about}: " * bool(self.about) + super()._formatMessage(msg, standard)

    def apart(self, things):
        for (one, a), (other, b) in combinations(things, 2):
            self.assertFalse(overlap(a, b), f"{one} {a} covers {other} {b}")

    def grid(self, spots, box):
        """Houses in reading order, in full rows; a shorter last row stands in the middle."""
        self.assertEqual(spots, sorted(spots, key=lambda p: (p[1], p[0])))
        rows = [[x for x, y in spots if y == top] for top in sorted({y for _, y in spots})]
        self.assertTrue(all(len(row) == len(rows[0]) for row in rows[:-1]) and len(rows[-1]) <= len(rows[0]), rows)
        for row in rows:
            self.assertAlmostEqual((row[0] + row[-1]) / 2, box["x"] + box["w"] / 2, delta=1)

    def zoom(self, s, low):
        self.assertTrue(low <= s <= 3 and s * 4 == int(s * 4), s)


class FileTest(unittest.TestCase):
    def test_only_three_names_are_visible_to_the_page(self):
        text = SCENE.read_text()
        found = re.findall(r"^(?:const|let|var|function) (\w+|\{[^}]*\})", text, re.M)
        self.assertEqual(sorted(re.findall(r"\w+", " ".join(found))), ["closeUp", "wholeMap", "wide"])
        self.assertNotRegex(text, r"\b(import|export|document|window|require)\b|</script")


class WholeMapTest(Checks):
    @classmethod
    def setUpClass(cls):
        shapes = [[]] + [make(n, g) for n in (1, 2, 5, 14, 30, 40) for g in range(1, 9) if g <= n for make in (even, uneven)]
        shapes += [[1] * 14, [1] * 40, [3, 12, 2], [1, 13], [5, 1, 3, 2, 2, 1]]
        cls.cases = [("wholeMap", *project(sizes, lab), {"w": w, "h": h})
                     for sizes in shapes for lab in (True, False) for w, h in WHOLE]
        cls.fit = [("wholeMap", *project(make(n, 4)), {"w": 1440, "h": 826}) for n in range(4, 21) for make in (even, uneven)]
        cls.grow = [("wholeMap", *project(sizes), {"w": w, "h": w * 9 // 16})
                    for sizes in ([1], [2, 3], [4, 4, 3, 3], [14], [6, 5, 1, 9, 9]) for w in range(400, 3200, 100)]
        cls.flat = [("wholeMap", *project([2]), {"w": 1440, "h": 400}), ("wholeMap", *project([2]), {"w": 1440, "h": 826})]
        cls.tiny = [("wholeMap", *project([3, 1]), {"w": w, "h": h}) for w, h in ((200, 150), (320, 480))]
        every = cls.cases + cls.fit + cls.grow + cls.flat + cls.tiny
        cls.made = list(zip(every, node(every)))

    def each(self):
        for (_, feats, groups, view), made in self.made:
            self.about = f"groups of {[len(g['of']) for g in groups]}, {sum('place' in f for f in feats)} places, {view}"
            yield feats, groups, view, made["out"]

    def outs(self, cases):
        return [made["out"] for case, made in self.made if any(case is c for c in cases)]

    def test_nothing_covers_anything_and_all_is_on_the_map(self):
        for feats, groups, view, o in self.each():
            s, all_ = o["S"], (0, 0, o["w"], o["h"])
            self.assertEqual(len(o["spots"]), len(feats))
            plots = [plot(spot, s, 92 if f["look"] == "town" else 64) for f, spot in zip(feats, o["spots"])]
            self.apart([(f["name"], r) for f, r in zip(feats, plots)])
            places = [(f["name"], r) for f, r in zip(feats, plots) if "place" in f]
            self.apart(places + [(b["name"], rect(b)) for b in o["boxes"]])
            signs = [sign(b, s, len(b["name"])) for b in o["boxes"]]
            for k, one in enumerate(signs):
                self.apart([("sign", one), *places])
                self.assertFalse([b for i, b in enumerate(o["boxes"]) if i != k and overlap(one, rect(b))])
            for thing in plots + signs + [rect(b) for b in o["boxes"]]:
                self.assertTrue(inside(thing, all_), (thing, all_))

    def test_every_feature_stands_in_the_box_of_its_group(self):
        for feats, groups, view, o in self.each():
            s = o["S"]
            self.assertEqual([b["name"] for b in o["boxes"]], [g["name"] for g in groups])
            for group, box in zip(groups, o["boxes"]):
                free = (box["x"], box["y"] + 17 / s, box["x"] + box["w"], box["y"] + box["h"])
                for i in group["of"]:
                    self.assertTrue(inside(plot(o["spots"][i], s), free), (o["spots"][i], box))
                self.grid([o["spots"][i] for i in group["of"]], box)
                self.assertGreaterEqual(box["w"] * s, min(len(group["name"]), 24) * 9 + 30)

    def test_rows_of_boxes_are_centered_and_in_order(self):
        for feats, groups, view, o in self.each():
            places = [(plot(p, o["S"], 92 if f["look"] == "town" else 64)) for f, p in zip(feats, o["spots"]) if "place" in f]
            tops = sorted({b["y"] for b in o["boxes"]})
            self.assertEqual([(b["y"], b["x"]) for b in o["boxes"]], sorted((b["y"], b["x"]) for b in o["boxes"]))
            beside = any(p[1] < b["y"] + b["h"] and p[3] > b["y"] for p in places for b in o["boxes"])
            self.assertTrue(not beside or len(tops) == 1)
            for top in tops:
                row = [rect(b) for b in o["boxes"] if b["y"] == top] + places * beside
                self.assertAlmostEqual(min(r[0] for r in row) + max(r[2] for r in row), o["w"], delta=2)
                self.assertLessEqual(len(row), 1 if view["w"] < 500 else 99)
            if len(tops) > 1:
                self.assertTrue(tops[0] < places[-1][1] < tops[-1], "the town is not between the boxes")

    def test_the_laboratory_is_right_of_the_town(self):
        for feats, groups, view, o in self.each():
            if feats[-2:-1] and feats[-2]["look"] == "laboratory":
                (x, y), (town, top) = o["spots"][-2:]
                self.assertEqual(y, top)
                self.assertTrue(78 <= x - town <= 100, x - town)

    def test_zoom(self):
        for feats, groups, view, o in self.each():
            self.zoom(o["S"], 1.75)
            if view["w"] >= 390:
                self.assertLessEqual(o["w"] * o["S"], view["w"])
            if o["S"] > 1.75:
                self.assertLessEqual(o["h"] * o["S"], view["h"])

    def test_twenty_features_fit_on_a_normal_screen(self):
        for o in self.outs(self.fit):
            self.assertLessEqual(o["h"] * o["S"], 826)

    def test_a_bigger_window_never_makes_it_smaller(self):
        zooms = [o["S"] for o in self.outs(self.grow)]
        for k in range(0, len(zooms), 28):
            self.assertEqual(zooms[k:k + 28], sorted(zooms[k:k + 28]))
            self.assertEqual(zooms[k + 27], 3)

    def test_the_town_stands_beside_the_boxes_when_that_is_bigger(self):
        flat, normal = self.outs(self.flat)
        self.assertGreater(flat["spots"][-1][0], rect(flat["boxes"][0])[2])
        self.assertGreater(normal["spots"][-1][1], rect(normal["boxes"][0])[3])
        self.assertEqual((flat["S"], normal["S"]), (3, 3))

    def test_without_features_there_is_only_the_town(self):
        found = [o for feats, groups, view, o in self.each() if not groups]
        self.assertEqual(len(found), 8)
        self.assertFalse([o for o in found if o["boxes"]])

    def test_same_input_same_result_and_fast(self):
        for case, made in self.made:
            self.assertTrue(made["same"])
            self.assertLess(made["ms"], 30, case[2])


class CloseUpTest(Checks):
    @classmethod
    def setUpClass(cls):
        counts = [(0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (0, 5), (3, 6), (6, 10), (12, 1), (1, 13), (7, 7), (20, 19), (0, 39), (39, 0)]
        cls.cases = []
        for (left, right), both, (w, h) in [(c, b, v) for c in counts for b in (0, 1, 3) for v in CLOSE]:
            if both > min(left, right):
                continue
            others = random.Random(left).sample([k for k in range(45) if k != 7], left + right - both)
            needs, helps = others[:left], others[left:] + others[:both]
            cls.cases.append(("closeUp", 7, needs, sorted(helps), {"w": w, "h": h}))
        cls.cases.append(("closeUp", 7, [3], [3], {"w": 964, "h": 826}))
        cls.made = list(zip(cls.cases, node(cls.cases)))

    def each(self):
        for (_, i, needs, helps, view), made in self.made:
            self.about = f"needs {len(needs)}, helps {len(helps)}, {len(set(needs) & set(helps))} on both sides, {view}"
            yield i, needs, helps, view, made["out"], {int(k): p for k, p in made["out"]["spots"].items()}

    def test_every_linked_feature_stands_on_its_side_once(self):
        for i, needs, helps, view, o, spots in self.each():
            self.assertEqual(set(spots), {i, *needs, *helps})
            self.assertEqual([(b["kind"], b["count"]) for b in o["boxes"]], [("needs", len(needs)), ("helps", len(helps))])
            for box, here in zip(o["boxes"], (needs, [k for k in helps if k not in needs])):
                free = (box["x"], box["y"] + 17 / o["S"], box["x"] + box["w"], box["y"] + box["h"])
                for k in here:
                    self.assertTrue(inside(plot(spots[k], o["S"]), free), (spots[k], box))
                if here:
                    self.grid([spots[k] for k in here], box)
                else:
                    self.assertEqual((box["w"], box["h"]), (64, 60))

    def test_nothing_covers_anything_and_all_is_on_the_map(self):
        for i, needs, helps, view, o, spots in self.each():
            s = o["S"]
            self.apart([(k, plot(p, s)) for k, p in spots.items()])
            self.apart([("middle", plot(spots[i], s))] + [(b["kind"], rect(b)) for b in o["boxes"]])
            things = [plot(p, s) for p in spots.values()] + [rect(b) for b in o["boxes"]]
            joined = [b["kind"] for b in o["lanes"]]
            for b in o["boxes"]:  # an empty side has a sign of 100 screen pixels in its middle
                mid = b["x"] + b["w"] / 2
                things.append(sign(b, s, 12) if b["kind"] in joined else (mid - 50 / s, b["y"], mid + 50 / s, b["y"] + b["h"]))
            for thing in things:
                self.assertTrue(inside(thing, (0, 0, o["w"], o["h"])), (thing, o["w"], o["h"]))

    def test_all_stand_on_one_line_with_a_lane_to_each_side(self):
        for i, needs, helps, view, o, spots in self.each():
            (x, y), (left, right) = spots[i], o["boxes"]
            for box in o["boxes"]:
                self.assertAlmostEqual(box["y"] + box["h"] / 2, y + 26, delta=1)
            wanted = []
            if needs:
                wanted.append({"kind": "needs", "from": [left["x"] + left["w"] - 5, y + 26], "to": [x - 26, y + 26]})
            if set(helps) - set(needs):
                wanted.append({"kind": "helps", "from": [x + 26, y + 26], "to": [right["x"] + 5, y + 26]})
            self.assertEqual(o["lanes"], wanted)
            self.assertGreaterEqual(x - 32 - left["x"] - left["w"], 24)
            self.assertGreaterEqual(right["x"] - x - 32, 24)

    def test_room_for_reasons_under_the_names(self):
        """With reasons each house keeps 104 screen pixels free for its label; if that doesn't fit, 70 as before."""
        cases = [("closeUp", 7, needs, helps, {"w": w, "h": h}, True) for w, h in CLOSE
                 for needs, helps in (([1], [2]), ([1, 2], [3, 4, 5, 6]), ([1, 2], list(range(8, 18))), (list(range(8, 28)), list(range(30, 45))))]
        made = [m["out"] for m in node(cases)]
        plain = [m["out"] for m in node([c[:-1] for c in cases])]
        self.assertEqual([m["why"] for m in made], [True, True, True, False, True, True, False, False])
        for case, o, old in zip(cases, made, plain):
            if not o["why"]:
                self.assertEqual({**o, "why": 0}, {**old, "why": 0})
                continue
            spots, s = list(o["spots"].values()), o["S"]
            self.assertTrue(o["w"] * s <= case[4]["w"] and o["h"] * s <= case[4]["h"])
            for (x, y), (u, v) in combinations(spots, 2):
                self.assertTrue(abs(x - u) >= 76 or abs(y - v) >= 61 + 104 / s, (spots, s))
            self.assertTrue(all((o["h"] - y - 41) * s >= 104 for _, y in spots))

    def test_zoom(self):
        for i, needs, helps, view, o, spots in self.each():
            self.zoom(o["S"], 1.5)
            if o["S"] > 1.5 or len(needs) <= 6 and len(helps) <= 10 and view["w"] == 964:
                self.assertTrue(o["w"] * o["S"] <= view["w"] and o["h"] * o["S"] <= view["h"], (o["w"], o["h"], o["S"]))

    def test_same_input_same_result_and_fast(self):
        for case, made in self.made:
            self.assertTrue(made["same"])
            self.assertLess(made["ms"], 30)


class MadeUpTest(unittest.TestCase):
    """The projects of made_up.py, which people look at in a browser."""

    def test_stories_fit_the_format(self):
        for name, make in made_up.SHAPES.items():
            with self.subTest(name):
                self.assertEqual([p for p in story.problems(make(), "/nowhere") if story.MISSING not in p], [])
                self.assertEqual(make(), make())

    def test_sizes(self):
        parsed = {name: story.parse(make()) for name, make in made_up.SHAPES.items()}
        self.assertEqual({name: (len(s["features"]), len(story.edges(s))) for name, s in parsed.items()},
                         {"map": (5, 4), "none": (0, 0), "one": (1, 0), "five": (5, 5), "hub": (14, 45), "hub-old": (14, 45), "long": (14, 45), "thirty": (30, 70)})
        for name in ("five", "hub", "thirty"):
            self.assertEqual({f["status"] for f in parsed[name]["features"]}, {"built", "cooking", "planned"})

    def test_hub_is_a_tangle(self):
        links = story.edges(story.parse(made_up.SHAPES["hub"]()))
        used = Counter(b for _, b in links)
        self.assertTrue(3 <= sum(n >= 9 for n in used.values()) <= 5, used)
        self.assertTrue([1 for a, b in links if (b, a) in links])
        self.assertIn("**Group:**", made_up.SHAPES["hub"]())
        self.assertNotIn("**Group:**", made_up.SHAPES["hub-old"]())


if __name__ == "__main__":
    unittest.main()
