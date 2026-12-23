"""Check a story written by /explain against its fixed format and the project's real files.

Usage: python3 check.py STORY PROJECT [--expect NAME=STATUS]... [--no-feature TEXT]...
Prints one line per problem; exits 1 if there are any.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/explain/scripts"))
from story import parse, problems  # noqa: E402


def check(file, project, expect, no_feature):
    text = file.read_text(encoding="utf-8")
    features, found = parse(text)["features"], problems(text, project)
    if file.name != "story.md":
        found.append("file name should be story.md")
    for wanted, status in expect.items():
        matches = [f for f in features if wanted.lower() in f["name"].lower()]
        if not matches:
            found.append(f"no feature named like: {wanted}")
        found += [f"{f['name']}: status is {f['status']}, expected {status}" for f in matches if f["status"] != status]
    return found + [f"should not be a feature: {f['name']}" for f in features
                    for text in no_feature if text.lower() in f["name"].lower()]


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("file", type=Path)
    args.add_argument("project", type=Path)
    args.add_argument("--expect", action="append", default=[], metavar="NAME=STATUS")
    args.add_argument("--no-feature", action="append", default=[], metavar="TEXT")
    args = args.parse_args()
    found = check(args.file, args.project, dict(e.split("=", 1) for e in args.expect), args.no_feature)
    print("\n".join(found) or "OK")
    sys.exit(bool(found))
