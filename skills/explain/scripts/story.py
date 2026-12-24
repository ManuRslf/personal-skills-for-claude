"""The story file behind the map: read it, check it, change one feature at a time."""
import datetime
import re
from pathlib import Path

CHANGED = "What changed since last time"
SECTIONS = ["In short", "Features", "Shared pieces", "Everything else", "Not sure"]
STATUS = ["Status", "Looks like"]
STORY = [*STATUS, "What you see", "Where it lives", "What happens", "Choices made in the code"]
LABELS = {
    "built": [*STORY, "Linked to"],
    "cooking": [*STORY, "Still to come", "Linked to"],
    "planned": [*STATUS, "What is planned", "Linked to"],
}
# "Group" may be left out; when it is there, it comes right after "Looks like"
GROUPED = {status: [*labels[:2], "Group", *labels[2:]] for status, labels in LABELS.items()}
KNOWN = {label for labels in GROUPED.values() for label in labels}
PLACES = ["library", "training", "school", "studio", "tower", "camp", "lighthouse", "storehouse", "courthouse",
          "launchpad", "stage", "bank", "postoffice", "gate", "factory", "house"]
TEST_LINE = re.compile(r"- \*\*[^*]*\btests?\b", re.I)
MISSING = ": not in the project: "
LAST_LINE = re.compile(
    r"^Written by /explain on \d{4}-\d{2}-\d{2} (?:from commit ([0-9a-f]{7,40})|without git)\.[ \t]*$", re.M)


# ---------- reading

def _split(text):
    """(story, last line and the owner's notes after it, commit or None, signed or not)"""
    found = list(LAST_LINE.finditer(text))
    if not found:
        return text, "", None, False
    start = found[-1].start()
    rule = re.search(r"\n---\s*\n\s*\Z", text[:start])
    return text[:rule.start() + 1 if rule else start], text[rule.start() + 1 if rule else start:], found[-1][1], True


def _headings(lines):
    """(line number, level, title) of the ## and ### headings, except inside a code block."""
    fence = False
    for number, line in enumerate(lines):
        if line.startswith("```"):
            fence = not fence
        match = None if fence else re.match(r"(##|###) (.*)", line)
        if match:
            yield number, len(match[1]), match[2].strip()


def _spans(lines):
    """[(title, level, first line, line after the last)]; sections, and features inside 'Features'."""
    heads, spans = list(_headings(lines)), []
    inside = None
    for i, (number, level, title) in enumerate(heads):
        if level == 2:
            inside = title
            end = next((n for n, l, _ in heads[i + 1:] if l == 2), len(lines))
        elif inside == "Features":
            end = heads[i + 1][0] if i + 1 < len(heads) else len(lines)
        else:
            continue
        spans.append((title, level, number, end))
    return spans


def parse_links(text):
    """'needs A, B; used by C' -> (['A', 'B'], ['C']); None when the wording is another one."""
    text, sides = text.strip().rstrip("."), {"needs": [], "used by": []}
    if text == "nothing":
        return [], []
    for part in text.split(";"):
        match = re.fullmatch(r"\s*(needs|used by) (.+)", part)
        if not match:
            return None
        sides[match[1]] += [n.strip() for n in match[2].split(",") if n.strip() not in ("", "nothing")]
    return sides["needs"], sides["used by"]


def _trim(lines):
    while lines and not lines[0].strip():
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    return lines


def _labels(lines):
    """[(line number, label, rest of the line)]. "Group" counts only next to the first labels; elsewhere it is the owner's own line."""
    found = []
    for number, line in enumerate(lines):
        label = re.match(r"\s*\*\*(.+?):\*\*\s*(.*)", line)  # a formatter may have moved it to the right
        if label and label[1] in KNOWN and (label[1] != "Group" or found and found[-1][1] in (*STATUS, "Group")):
            found.append((number, label[1], label[2]))
    return found


def parse_feature(name, lines):
    found, parts = _labels(lines), {}
    labels = [label for _, label, _ in found]
    for (number, label, rest), end in zip(found, [n for n, _, _ in found[1:]] + [len(lines)]):
        parts[label] = _trim([rest] * bool(rest) + lines[number + 1:end])
    first = {label: (parts.get(label) or [""])[0].strip() for label in ("Status", "Looks like", "Group", "Linked to")}
    links = parse_links(first["Linked to"]) if "Linked to" in parts else ([], [])
    paths = [path for line in parts.get("Where it lives", []) if line.lstrip().startswith("- ")
             for path in re.findall(r"`([^`]+)`", re.split(r":\s", line, maxsplit=1)[0])]
    return {"name": name, "status": first["Status"], "looks": first["Looks like"], "group": first["Group"],
            "labels": labels, "parts": parts,
            "paths": paths, "needs": links[0] if links else [], "used_by": links[1] if links else [],
            "links_ok": links is not None}


def parse(text):
    body, _, commit, signed = _split(text)
    lines = body.splitlines()
    title = re.search(r"^# (.+?)(?:, explained)?\s*$", body, re.M)
    sections, features = {}, []
    for name, level, start, end in _spans(lines):
        if level == 2:
            sections[name] = _trim(lines[start + 1:end])
        else:
            features.append(parse_feature(name, lines[start + 1:end]))
    return {"project": title[1] if title else "", "sections": sections, "features": features,
            "commit": commit, "signed": signed}


def edges(story):
    """(a, b) for every 'a needs b', whichever side says it."""
    names, found = [f["name"] for f in story["features"]], []
    for feature in story["features"]:
        me = feature["name"]
        found += [(me, other) for other in feature["needs"]] + [(other, me) for other in feature["used_by"]]
    known = [(a, b) for a, b in dict.fromkeys(found) if a in names and b in names and a != b]
    return sorted(known, key=lambda e: (names.index(e[0]), names.index(e[1])))


def _same(group):
    return " ".join(group.split()).casefold()


def written_groups(features):
    """{key: group name as first written} for the groups that the story names."""
    found = {}
    for feature in features:
        if feature["group"]:
            found.setdefault(_same(feature["group"]), feature["group"])
    return found


def groups(story):
    """[(group, [feature names])], every feature once: written groups first, then the others by how much they are needed."""
    features = story["features"]
    names, members = written_groups(features), {}
    needed = [b for _, b in edges(story)]
    fallback = ["Needed by many", "Needed by a few", "Needed by nothing else"]
    for key in [*names, *map(_same, fallback)]:
        members.setdefault(key, [])
    for feature in features:
        key = _same(feature["group"])
        if not key:
            count = needed.count(feature["name"])
            key = _same(fallback[0 if count >= 3 and count * 3 >= len(features) else 1 if count else 2])
        members[key].append(feature["name"])
    names = {**{_same(name): name for name in fallback}, **names}
    return [(names[key], inside) for key, inside in members.items() if inside]


def show(text, names):
    """The text of these features; without names, one line per feature and the other sections."""
    lines = _split(text)[0].splitlines()
    if names:
        found = {title: "\n".join(lines[start:end]).strip() for title, level, start, end in _spans(lines) if level == 3}
        return "\n\n".join(found[name] for name in names)
    out = []
    for title, level, start, end in _spans(lines):
        if level == 3:
            feature = parse_feature(title, lines[start + 1:end])
            about = ", ".join([feature["status"], feature["looks"], *filter(None, [feature["group"]])])
            out.append(f"{title} ({about}): {(feature['parts'].get('Linked to') or ['?'])[0]}")
        else:
            out += ["", f"## {title}"] + ([] if title == "Features" else _trim(lines[start + 1:end]))
    return "\n".join(out).strip()


# ---------- checking

def _order_problems(found, wanted, what):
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
    wanted = (GROUPED if "Group" in feature["labels"] else LABELS)[status]
    problems = _order_problems(feature["labels"], wanted, f"{name}: label")
    if "Group" in feature["labels"] and not feature["group"]:
        problems.append(f"{name}: Group is empty")
    if "Looks like" in feature["labels"] and feature["looks"] not in PLACES:
        problems.append(f"{name}: unknown place: {feature['looks']}")
    if status != "planned":
        if "Where it lives" in feature["labels"] and not feature["paths"]:
            problems.append(f"{name}: no file under Where it lives")
        problems += [f"{name}{MISSING}{p}" for p in feature["paths"] if not exists(project, p)]
    if not feature["links_ok"]:
        problems.append(f"{name}: Linked to is not 'needs ...; used by ...'")
    problems += [f"{name}: linked to an unknown feature: {n}"
                 for n in feature["needs"] + feature["used_by"] if n not in names]
    if re.search(r"\btests?\b", name, re.I):
        problems.append(f"{name}: tests are not a feature")
    return problems


def problems(text, project):
    """One line per thing that doesn't fit the format; empty when all is well. Sections of the owner are welcome."""
    story = parse(text)
    sections = [s for s in story["sections"] if s in (CHANGED, *SECTIONS)]
    names = [f["name"] for f in story["features"]]
    found = _order_problems(sections[1:] if sections[:1] == [CHANGED] else sections, SECTIONS, "section")
    found += [f"the same feature twice: {n}" for n in dict.fromkeys(names) if names.count(n) > 1]
    for feature in story["features"]:
        found += feature_problems(feature, Path(project), names)
    if not story["signed"]:
        found.append("no last line 'Written by /explain on <date> from commit <hash>.'")
    return found


def free_lines(text):
    """The lines a person could have added: no headings, no labels, not the last line and what follows it."""
    lines = _split(text)[0].splitlines()
    labels = {number for number, _, _ in _labels(lines)}
    free = [line.strip() for number, line in enumerate(lines) if number not in labels]
    return [line for line in free if line and not line.startswith(("#", "```")) and line != "---"]


# ---------- changing

def check_name(name):
    if not name.strip() or re.search(r"[,;`\n]", name) or name.strip().lower() == "nothing":
        raise ValueError(f"a feature name can't be empty or 'nothing', and has no comma, semicolon or backtick: {name!r}")
    return name.strip()


def _links(needs, used_by):
    sides = [f"needs {', '.join(needs)}"] * bool(needs) + [f"used by {', '.join(used_by)}"] * bool(used_by)
    return "; ".join(sides) or "nothing"


def _feature_spans(lines):
    return {title: (start, end) for title, level, start, end in _spans(lines) if level == 3}


def _set_label(lines, name, label, value, *after):
    """Change the one-line label of a feature, or add it after the first of these other labels that it has."""
    start, end = _feature_spans(lines)[name]
    for number, found, rest in _labels(lines[start:end]):
        if found == label:
            number += start
            lines[number] = f"**{label}:** {value}"
            old = next((n for n in range(number + 1, end) if lines[n].strip()), end)
            if not rest and old < end and old - start not in [n for n, _, _ in _labels(lines[start:end])]:
                del lines[old]  # the old value was on a later line
            return
    _add_label(lines, start, end, f"**{label}:** {value}", after)


def _add_label(lines, start, end, line, after):
    for other in after:
        for number, label, rest in _labels(lines[start:end]):
            if label == other:
                number += start + 1
                while not rest and number < end:  # its value is on a later line
                    rest, number = lines[number].strip(), number + 1
                lines.insert(number, line)
                return


def _agree(lines, me, needs, used_by):
    """Make the 'Linked to' lines of all other features say the same as this one."""
    for other in parse("\n".join(lines))["features"]:
        if other["name"] == me or not other["links_ok"]:
            continue
        sides = {}
        for side, listed in (("needs", other["name"] in used_by), ("used_by", other["name"] in needs)):
            names = [n for n in other[side] if n != me or listed]
            sides[side] = names + [me] * (listed and me not in names)
        if (sides["needs"], sides["used_by"]) != (other["needs"], other["used_by"]):
            _set_label(lines, other["name"], "Linked to", _links(sides["needs"], sides["used_by"]), "What is planned")


def _join(lines, tail):
    return "\n".join(lines) + "\n" + tail


def set_feature(text, section):
    """Replace or add the feature in `section` ('### Name' and its labels)."""
    new = section.strip("\n").splitlines()
    head = re.match(r"### (.+)", new[0]) if new else None
    if not head:
        raise ValueError("the first line must be '### <feature name>'")
    feature = parse_feature(check_name(head[1]), new[1:])
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    spans = _feature_spans(lines)
    if feature["name"] in spans:
        start, end = spans[feature["name"]]
        group = parse_feature(feature["name"], lines[start + 1:end])["group"]
        if group and "Group" not in feature["labels"]:  # a changed text keeps the group it had
            _add_label(new, 0, len(new), f"**Group:** {group}", ("Looks like", "Status"))
    else:
        whole = [(s, e) for title, level, s, e in _spans(lines) if (title, level) == ("Features", 2)]
        if not whole:
            raise ValueError("the story has no '## Features'")
        start = end = whole[0][1]
        while not lines[start - 1].strip():
            start -= 1
        new = ["", *new]
    lines[start:end] = [*new, ""]
    if feature["links_ok"]:
        _agree(lines, feature["name"], feature["needs"], feature["used_by"])
    return _join(lines, tail)


def set_section(text, section):
    """Replace the text of one '## ' section; the features have their own way in."""
    title, *new = section.strip("\n").splitlines()
    title = title.removeprefix("## ").strip()
    if title == "Features" or title not in [CHANGED, *SECTIONS]:
        raise ValueError(f"'## {title}' can't be written as a whole. Use '### <feature name>', or one of: "
                         + ", ".join(s for s in [CHANGED, *SECTIONS] if s != "Features"))
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    spans = {name: (start, end) for name, level, start, end in _spans(lines) if level == 2}
    order = [CHANGED, *SECTIONS]
    later = [spans[s][0] for s in order[order.index(title) + 1:] if s in spans]
    start, end = spans.get(title) or (min(later, default=len(lines)),) * 2
    lines[start:end] = [f"## {title}", *_trim(new), ""]
    return _join(lines, tail)


def set_tests(text, sentence):
    """One line about the tests, under 'Everything else'."""
    lines = parse(text)["sections"].get("Everything else", [])
    line = f"- **Tests:** {' '.join(sentence.split())}"
    if not sentence.strip():
        raise ValueError("say in one sentence what the tests check")
    lines = [l for l in lines if l.strip() not in ("Nothing yet.", "None.", "Nothing.")]
    mine = [i for i, l in enumerate(lines) if TEST_LINE.match(l)]
    lines[mine[0] if mine else 0:mine[0] + 1 if mine else 0] = [line]
    return set_section(text, "\n".join(["## Everything else", *lines]))


def remove_feature(text, name):
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    spans = _feature_spans(lines)
    if name not in spans:
        raise ValueError(f"no such feature: {name}. There are: {', '.join(spans) or 'none'}")
    _agree(lines, name, [], [])
    start, end = _feature_spans(lines)[name]
    del lines[start:end]
    return _join(lines, tail)


def add_planned(text, name, looks, sentence, needs, group=""):
    name = check_name(name)
    if name in [f["name"] for f in parse(text)["features"]]:
        return text
    if looks not in PLACES:
        raise ValueError(f"unknown place: {looks}. Choose from: {', '.join(PLACES)}")
    group = " ".join(group.split())
    return set_feature(text, f"### {name}\n**Status:** planned\n**Looks like:** {looks}\n"
                             + (f"**Group:** {group}\n" if group else "") +
                             f"**What is planned:** {' '.join(sentence.split())}\n**Linked to:** {_links(needs, [])}")


def set_looks(text, places):
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    for name, looks in places.items():
        if looks not in PLACES:
            raise ValueError(f"unknown place: {looks}. Choose from: {', '.join(PLACES)}")
        if name not in _feature_spans(lines):
            raise ValueError(f"no such feature: {name}. There are: {', '.join(_feature_spans(lines)) or 'none'}")
        _set_label(lines, name, "Looks like", looks, "Status")
    return _join(lines, tail)


def set_groups(text, wanted):
    """{feature name: group}; all of them, or a ValueError and none."""
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    for name, group in wanted.items():
        if not group.strip():
            raise ValueError(f"a group needs a name: {name}")
        if name not in _feature_spans(lines):
            raise ValueError(f"no such feature: {name}. There are: {', '.join(_feature_spans(lines)) or 'none'}")
        _set_label(lines, name, "Group", " ".join(group.split()), "Looks like", "Status")
    return _join(lines, tail)


def from_v1(text):
    """An explanation written by /explain 1.0, without its drawing."""
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    for title, level, start, end in _spans(lines):
        if (title, level) == ("Map", 2):
            del lines[start:end]
            break
    return _join(lines, tail)


def skeleton(project, sentence):
    return "\n".join([f"# {project}, explained", "", "## In short", sentence, "", "## Features", "",
                      "## Shared pieces", "None yet.", "", "## Everything else", "Nothing yet.", "",
                      "## Not sure", "Nothing yet.", ""])


def sign(text, commit, date=None):
    body, tail, _, signed = _split(text)
    line = f"Written by /explain on {date or datetime.date.today()} " + (f"from commit {commit}." if commit else "without git.")
    if signed:
        return body + LAST_LINE.sub(line, tail, count=1)
    return body.rstrip("\n") + f"\n\n---\n{line}\n"
