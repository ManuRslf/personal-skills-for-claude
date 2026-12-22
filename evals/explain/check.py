"""Check a file written by /explain against its fixed format and the project's real files.

Usage: python3 check.py FILE PROJECT [--expect NAME=STATUS]... [--no-feature TEXT]...
Prints one line per problem; exits 1 if there are any.
"""
import argparse
import re
import sys
from pathlib import Path

CHANGED = "What changed since last time"
SECTIONS = ["In short", "Map", "Features", "Shared pieces", "Everything else", "Not sure"]
STORY = ["Status", "What you see", "Where it lives", "What happens", "Choices made in the code"]
LABELS = {
    "built": [*STORY, "Linked to"],
    "cooking": [*STORY, "Still to come", "Linked to"],
    "planned": ["Status", "What is planned", "Linked to"],
}
KNOWN = {label for labels in LABELS.values() for label in labels}
LAST_LINE = re.compile(
    r"^Written by /explain on \d{4}-\d{2}-\d{2} (?:from commit ([0-9a-f]{7,40})|without git)\.\s*$", re.M)


def parse_links(text):
    """'needs A, B; used by C' -> ['A', 'B', 'C']; None when the wording is another one."""
    text, names = text.strip().rstrip("."), []
    if text == "nothing":
        return names
    for part in text.split(";"):
        match = re.fullmatch(r"\s*(?:needs|used by) (.+)", part)
        if not match:
            return None
        names += [n.strip() for n in match[1].split(",") if n.strip() != "nothing"]
    return names


def parse_feature(name, lines):
    labels, status, paths, links, current = [], None, [], [], None
    for line in lines:
        label = re.match(r"\*\*(.+?):\*\*\s*(.*)", line)
        if label and label[1] in KNOWN:
            current = label[1]
            labels.append(current)
            if current == "Status":
                status = label[2].strip()
            elif current == "Linked to":
                links = parse_links(label[2])
        elif current == "Where it lives" and line.lstrip().startswith("- "):
            paths += re.findall(r"`([^`]+)`", re.split(r":\s", line, maxsplit=1)[0])
    return {"name": name, "status": status, "labels": labels, "paths": paths, "links": links}


def parse(text):
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)  # a diagram may hold any character
    sections, features = [], []
    for line in text.splitlines():
        if line.startswith("## "):
            sections.append(line[3:].strip())
        elif line.startswith("### ") and sections[-1:] == ["Features"]:
            features.append((line[4:].strip(), []))
        elif features and sections[-1] == "Features":
            features[-1][1].append(line)
    signed = list(LAST_LINE.finditer(text))  # the owner may have added notes after it
    return {
        "sections": sections,
        "features": [parse_feature(name, lines) for name, lines in features],
        "commit": signed[-1][1] if signed else None,
        "signed": bool(signed),
    }


def order_problems(found, wanted, what):
    missing = [f"{what} missing: {name}" for name in wanted if name not in found]
    extra = [f"{what} not expected: {name}" for name in found if name not in wanted]
    if missing or extra:
        return missing + extra
    return [f"{what} out of order: {w}" for f, w in zip(found, wanted) if f != w][:1]


def exists(project, path):
    if path.startswith("/") or ".." in Path(path).parts:
        return False
    return any(project.glob(path)) if "*" in path else (project / path).exists()


def feature_problems(feature, project, names):
    name, status = feature["name"], feature["status"]
    if status not in LABELS:
        return [f"{name}: unknown status: {status}"]
    problems = order_problems(feature["labels"], LABELS[status], f"{name}: label")
    if status != "planned" and "Where it lives" in feature["labels"] and not feature["paths"]:
        problems.append(f"{name}: no file under Where it lives")
    if status != "planned":
        problems += [f"{name}: not in the project: {p}" for p in feature["paths"] if not exists(project, p)]
    if feature["links"] is None:
        problems.append(f"{name}: Linked to is not 'needs ...; used by ...'")
    problems += [f"{name}: linked to an unknown feature: {n}" for n in feature["links"] or [] if n not in names]
    if re.search(r"\btests?\b", name, re.I):
        problems.append(f"{name}: tests are not a feature")
    return problems


def check(file, project, expect, no_feature):
    parsed, problems = parse(file.read_text(encoding="utf-8")), []
    wanted_name = f"context_for_user_{project.resolve().name}.md"
    if file.name != wanted_name:
        problems.append(f"file name should be {wanted_name}")
    sections = parsed["sections"]
    problems += order_problems(sections[1:] if sections[:1] == [CHANGED] else sections, SECTIONS, "section")
    names = {f["name"] for f in parsed["features"]}
    for feature in parsed["features"]:
        problems += feature_problems(feature, project, names)
    for wanted, status in expect.items():
        matches = [f for f in parsed["features"] if wanted.lower() in f["name"].lower()]
        if not matches:
            problems.append(f"no feature named like: {wanted}")
        problems += [f"{f['name']}: status is {f['status']}, expected {status}"
                     for f in matches if f["status"] != status]
    problems += [f"should not be a feature: {f['name']}" for f in parsed["features"]
                 for text in no_feature if text.lower() in f["name"].lower()]
    if not parsed["signed"]:
        problems.append("no last line 'Written by /explain on <date> from commit <hash>.'")
    return problems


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
