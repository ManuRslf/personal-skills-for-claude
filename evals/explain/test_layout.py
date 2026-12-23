"""Tests for skills/explain/scripts/layout.py. Run: python3 -m unittest discover -s evals/explain"""
import itertools
import random
import re
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/explain/scripts"))
import layout  # noqa: E402

TOWN = "The town"


def curve(d, steps=40):
    """Points along an SVG path made of M, C and V."""
    numbers = {k: [float(n) for n in v.split()] for k, v in re.findall(r"^(M)([^CV]+)", d)}
    x, y = numbers["M"]
    points = [(x, y)]
    for kind, rest in re.findall(r"([CV])([^CV]+)", d):
        n = [float(v) for v in rest.split()]
        if kind == "V":
            points += [(x, y + (n[0] - y) * i / steps) for i in range(1, steps + 1)]
            y = n[0]
            continue
        for i in range(1, steps + 1):
            t, u = i / steps, 1 - i / steps
            points.append(tuple(u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * e
                                for a, b, c, e in zip((x, y), n[0:2], n[2:4], n[4:6])))
        x, y = n[4:6]
    return points


class LayoutTest(unittest.TestCase):
    def sound(self, names, edges, others=("Tests",)):
        made = layout.place(list(names), list(edges), list(others), TOWN)
        spots = made["spots"]
        self.assertEqual(set(spots), {*names, *others, TOWN})
        for (a, (ax, ay, aw)), (b, (bx, by, bw)) in itertools.combinations(spots.items(), 2):
            self.assertTrue(abs(ax - bx) >= (aw + bw) / 2 + 10 or abs(ay - by) >= layout.H + 25, (a, b))
        for name, (x, y, w) in spots.items():
            self.assertTrue(x - w / 2 >= 0 and x + w / 2 <= made["w"] and y >= 0 and y + layout.H <= made["h"], name)
        joined = {frozenset(e) for e in edges}
        self.assertEqual({frozenset((p["a"], p["b"])) for p in made["paths"]}, joined)
        self.assertEqual(len(made["paths"]), len(joined))
        for path in made["paths"]:
            both = (path["a"], path["b"]) in edges and (path["b"], path["a"]) in edges
            self.assertEqual(path["both"], both)
            for px, py in curve(path["d"]):
                self.assertTrue(-5 <= px <= made["w"] + 5 and 0 <= py <= made["h"], path)
                for name, (x, y, w) in spots.items():
                    if name not in (path["a"], path["b"]):
                        self.assertFalse(abs(px - x) < w / 2 and y < py < y + layout.H, (path, name))
        return made

    def test_no_features_at_all(self):
        self.sound([], [])
        self.sound([], [], others=[])

    def test_one_feature(self):
        self.sound(["A"], [])

    def test_three_without_links(self):
        self.sound("ABC", [])

    def test_a_chain(self):
        made = self.sound("ABCDEF", list(zip("ABCDE", "BCDEF")))
        rows = [made["spots"][n][1] for n in "ABCDEF"]
        self.assertEqual(rows, sorted(rows))  # what a feature needs is below it

    def test_a_loop(self):
        self.sound("ABC", [("A", "B"), ("B", "C"), ("C", "A")])

    def test_a_bridge_knows_which_end_needs_the_other(self):
        for edges in ([("A", "B"), ("B", "C"), ("C", "A")], [("B", "A")], [("A", "B"), ("B", "A")]):
            made = self.sound("ABC", edges)
            for path in made["paths"]:
                self.assertIn((path["a"], path["b"]), edges)
                top = made["spots"][path["b" if path["up"] else "a"]]
                x, y = curve(path["d"])[0]
                self.assertTrue(abs(x - top[0]) < top[2] / 2 and y == top[1] + layout.H - 6, path)

    def test_links_in_both_directions(self):
        self.sound("ABC", [("A", "B"), ("B", "A"), ("B", "C")])

    def test_everything_needs_everything(self):
        self.sound("ABCDE", [(a, b) for a in "ABCDE" for b in "ABCDE" if a != b])

    def test_one_feature_with_twelve_links(self):
        self.sound("ABCDEFGHIJKLM", [(n, "M") for n in "ABCDEFGHIJKL"])
        self.sound("ABCDEFGHIJKLM", [("M", n) for n in "ABCDEFGHIJKL"])

    def test_many_shapes(self):
        for seed in range(60):
            rnd = random.Random(seed)
            names = [f"F{i}" for i in range(rnd.randint(2, 14))]
            pairs = [(a, b) for a in names for b in names if a != b]
            with self.subTest(seed=seed):
                self.sound(names, rnd.sample(pairs, min(len(pairs), rnd.randint(0, 18))))

    def test_forty_features_under_one_second(self):
        rnd = random.Random(5)
        names = [f"F{i}" for i in range(40)]
        edges = {(names[a], names[rnd.randrange(a)]) for a in range(1, 40)} | {(names[a], names[rnd.randrange(a)]) for a in range(18, 40)}
        start = time.perf_counter()
        layout.place(names, sorted(edges), ["Tests"], TOWN)
        self.assertLess(time.perf_counter() - start, 1)
        self.sound(names, sorted(edges))

    def test_same_story_same_map(self):
        edges = [("A", "B"), ("A", "C"), ("C", "D"), ("B", "D")]
        self.assertEqual(layout.place(list("ABCDE"), edges, [], TOWN), layout.place(list("ABCDE"), edges, [], TOWN))

    def test_islands_without_links_wrap(self):
        made = self.sound([f"F{i}" for i in range(9)], [])
        self.assertLessEqual(len({y for _, y, _ in made["spots"].values()}), 4)


if __name__ == "__main__":
    unittest.main()
