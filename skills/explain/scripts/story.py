"""The story file behind the map: read it, check it, change one feature at a time."""
import datetime
import re
from pathlib import Path

CHANGED = "What changed since last time"
WALK = "Follow one use"  # may be left out; when it is there, it comes right after "In short"
SECTIONS = ["In short", "Features", "Shared pieces", "Everything else", "Not sure"]
ORDER = [CHANGED, SECTIONS[0], WALK, *SECTIONS[1:]]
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
          "launchpad", "stage", "bank", "postoffice", "gate", "factory", "observatory", "signpost", "clocktower",
          "workshop", "bridge", "guardhouse", "market", "gallery", "belfry", "house"]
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


def _cut(text, mark):
    """Split at this mark, but not inside parentheses."""
    parts, depth = [""], 0
    for letter in text:
        depth = max(0, depth + (letter == "(") - (letter == ")"))
        if letter == mark and not depth:
            parts.append("")
        else:
            parts[-1] += letter
    return text.split(mark) if depth else parts


def _with_reason(item, names):
    """'Search (the books to choose from)' -> ('Search', 'the books to choose from'); a name may end in parentheses itself."""
    item, depth = item.strip(), 0
    if item not in names and item.endswith(")"):
        for at in range(len(item) - 1, 0, -1):
            depth += (item[at] == ")") - (item[at] == "(")
            if not depth:
                return item[:at].strip(), item[at + 1:-1].strip()
    return item, ""


def parse_links(text, names=()):
    """'needs A (what it gets), B; used by C' -> ({'A': 'what it gets', 'B': ''}, {'C': ''}); None when the wording is another one."""
    text, sides = text.strip().rstrip("."), {"needs": {}, "used by": {}}
    for part in _cut(text, ";") if text != "nothing" else []:
        match = re.fullmatch(r"\s*(needs|used by) (.+)", part)
        if not match:
            return None
        found = [_with_reason(item, names) for item in _cut(match[2], ",")]
        sides[match[1]].update((name, why) for name, why in found if name not in ("", "nothing"))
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


def parse_feature(name, lines, names=()):
    found, parts = _labels(lines), {}
    labels = [label for _, label, _ in found]
    for (number, label, rest), end in zip(found, [n for n, _, _ in found[1:]] + [len(lines)]):
        parts[label] = _trim([rest] * bool(rest) + lines[number + 1:end])
    first = {label: (parts.get(label) or [""])[0].strip() for label in ("Status", "Looks like", "Group", "Linked to")}
    links, below = parse_links(first["Linked to"], names) if "Linked to" in parts else ({}, {}), parts.get("Linked to", [])[1:2]
    if below and below[0].strip() and (first["Linked to"].endswith((",", ";")) or first["Linked to"].count("(") > first["Linked to"].count(")")):
        links = None  # it goes on below, and what stands there would be lost
    needs, used_by = links or ({}, {})
    paths = [path for line in parts.get("Where it lives", []) if line.lstrip().startswith("- ")
             for path in re.findall(r"`([^`]+)`", re.split(r":\s", line, maxsplit=1)[0])]
    return {"name": name, "status": first["Status"], "looks": first["Looks like"], "group": first["Group"],
            "labels": labels, "parts": parts,
            "paths": paths, "needs": list(needs), "used_by": list(used_by), "why": {"needs": needs, "used_by": used_by},
            "links_ok": links is not None}


def parse(text):
    body, _, commit, signed = _split(text)
    lines = body.splitlines()
    title = re.search(r"^# (.+?)(?:, explained)?\s*$", body, re.M)
    sections, features, names = {}, [], _feature_spans(lines)
    for name, level, start, end in _spans(lines):
        if level == 2:
            sections[name] = _trim(lines[start + 1:end])
        else:
            features.append(parse_feature(name, lines[start + 1:end], names))
    return {"project": title[1] if title else "", "sections": sections, "features": features,
            "commit": commit, "signed": signed}


def edges(story):
    """(a, b) for every 'a needs b', whichever side says it. The strongest first: 'needs' lists the most important one
    first, and a feature that needs few others depends more on each of them."""
    names, own = [f["name"] for f in story["features"]], {f["name"]: f["needs"] for f in story["features"]}
    found = [(a, b) for a in names for b in own[a]] + [(a, f["name"]) for f in story["features"] for a in f["used_by"]]
    known = [(a, b) for a, b in dict.fromkeys(found) if a in names and b in names and a != b]
    needed = [a for a, _ in known]
    return sorted(known, key=lambda e: (own[e[0]].index(e[1]) if e[1] in own[e[0]] else len(own[e[0]]), needed.count(e[0]),
                                        names.index(e[0]), names.index(e[1])))


def reasons(story):
    """{(a, b): what a gets from b}, for the links that say so."""
    why = {f["name"]: f["why"] for f in story["features"]}
    found = {(a, b): why[a]["needs"].get(b) or why[b]["used_by"].get(a) for a, b in edges(story)}
    return {link: reason for link, reason in found.items() if reason}


def lead(text, names):
    """'Search: you type a word' -> ('Search', 'you type a word'); ('', text) if it starts with none of these names."""
    name = max((n for n in names if text.startswith(n + ":")), key=len, default="")
    return (name, text[len(name) + 1:].strip()) if name else ("", text)


def _stops(story):
    """[(feature or '', what happens there)] of 'Follow one use'."""
    found = []
    for line in story["sections"].get(WALK, []):
        step = re.match(r"\s*\d+\. (.*)", line)
        if step or not found:
            found.append(step[1] if step else line.strip())
        elif line.strip():
            found[-1] += " " + line.strip()
    return [lead(step, [f["name"] for f in story["features"]]) for step in found]


def walk(story):
    """[(feature, what you do or see there)]: one common use of the project, in order."""
    return [(name, what) for name, what in _stops(story) if name and what]


def own_text(feature):
    """What a person reads about this feature itself: another link, group or place doesn't change it."""
    return {label: lines for label, lines in feature["parts"].items() if label not in ("Linked to", "Group", "Looks like")}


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
        problems.append(f"{name}: Linked to is not 'needs ...; used by ...' on one line")
    problems += [f"{name}: linked to an unknown feature: {n}"
                 for n in feature["needs"] + feature["used_by"] if n not in names]
    if re.search(r"\btests?\b", name, re.I):
        problems.append(f"{name}: tests are not a feature")
    return problems


def problems(text, project):
    """One line per thing that doesn't fit the format; empty when all is well. Sections of the owner are welcome."""
    story = parse(text)
    sections = [s for s in story["sections"] if s in ORDER]
    names = [f["name"] for f in story["features"]]
    found = _order_problems(sections[1:] if sections[:1] == [CHANGED] else sections, [s for s in ORDER[1:] if s != WALK or s in sections], "section")
    found += [f"{WALK}: a stop does not start with the name of a feature and a colon: {what}" for name, what in _stops(story) if not name or not what]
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
    """The 'Linked to' line of two {name: reason or ''}."""
    needs, used_by = [", ".join(f"{name} ({why})" if why else name for name, why in side.items()) for side in (needs, used_by)]
    sides = [f"needs {needs}"] * bool(needs) + [f"used by {used_by}"] * bool(used_by)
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
            sides[side] = {n: why for n, why in other["why"][side].items() if n != me or listed}
            if listed:
                sides[side].setdefault(me, "")
        if sides != other["why"]:
            _set_label(lines, other["name"], "Linked to", _links(sides["needs"], sides["used_by"]), "What is planned")


def _join(lines, tail):
    return "\n".join(lines) + "\n" + tail


def set_feature(text, section):
    """Replace or add the feature in `section` ('### Name' and its labels)."""
    new = section.strip("\n").splitlines()
    head = re.match(r"### (.+)", new[0]) if new else None
    if not head:
        raise ValueError("the first line must be '### <feature name>'")
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    spans = _feature_spans(lines)
    feature, had = parse_feature(check_name(head[1]), new[1:], spans), {}
    if feature["name"] in spans:
        start, end = spans[feature["name"]]
        old = parse_feature(feature["name"], lines[start + 1:end], spans)
        group, had = old["group"], old["why"]["needs"]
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
        needs = {name: why or had.get(name, "") for name, why in feature["why"]["needs"].items()}
        if needs != feature["why"]["needs"]:  # and the reasons of the links it still has
            _set_label(lines, feature["name"], "Linked to", _links(needs, feature["why"]["used_by"]))
        _agree(lines, feature["name"], feature["needs"], feature["used_by"])
    return _join(lines, tail)


def set_section(text, section):
    """Replace the text of one '## ' section; the features have their own way in."""
    title, *new = section.strip("\n").splitlines()
    title = title.removeprefix("## ").strip()
    if title == "Features" or title not in ORDER:
        raise ValueError(f"'## {title}' can't be written as a whole. Use '### <feature name>', or one of: "
                         + ", ".join(s for s in ORDER if s != "Features"))
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    spans = {name: (start, end) for name, level, start, end in _spans(lines) if level == 2}
    later = [spans[s][0] for s in ORDER[ORDER.index(title) + 1:] if s in spans]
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


def set_walk(text, steps):
    """One common use as [(feature, what you do or see there)]."""
    status = {f["name"]: f["status"] for f in parse(text)["features"]}
    if len(steps) < 2:
        raise ValueError("a walk needs two stops or more")
    for name, what in steps:
        if name not in status:
            raise ValueError(f"no such feature: {name}. There are: {', '.join(status) or 'none'}")
        if status[name] == "planned" or not what.strip():
            raise ValueError(f"{name} is only planned, nobody can use it yet" if what.strip() else f"say what you do or see there: {name}")
    return set_section(text, "\n".join([f"## {WALK}", *(f"{k}. {name}: {' '.join(what.split())}" for k, (name, what) in enumerate(steps, 1))]))


def _leave_walk(text, name):
    """The walk without this feature; without any stop there is no such section."""
    story = parse(text)
    if name not in [n for n, _ in _stops(story)]:
        return text
    left = [f"{n}: {what}" if n else what for n, what in _stops(story) if n != name]
    if left:
        return set_section(text, "\n".join([f"## {WALK}", *(f"{k}. {step}" for k, step in enumerate(left, 1))]))
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    start, end = next((start, end) for title, level, start, end in _spans(lines) if (title, level) == (WALK, 2))
    return _join(lines[:start] + lines[end:], tail)


def remove_feature(text, name):
    text = _leave_walk(text, name)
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
    """`needs`: {name: what it gets from it, or ''}"""
    name = check_name(name)
    if name in [f["name"] for f in parse(text)["features"]]:
        return text
    if looks not in PLACES:
        raise ValueError(f"unknown place: {looks}. Choose from: {', '.join(PLACES)}")
    group = " ".join(group.split())
    return set_feature(text, f"### {name}\n**Status:** planned\n**Looks like:** {looks}\n"
                             + (f"**Group:** {group}\n" if group else "") +
                             f"**What is planned:** {' '.join(sentence.split())}\n**Linked to:** {_links(needs, {})}")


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


def set_reasons(text, wanted):
    """{feature: {feature it needs: what it gets from it}}, the most important first; all of them, or a ValueError and none."""
    body, tail, _, _ = _split(text)
    lines = body.splitlines()
    parsed = parse(text)
    features, links, known = {f["name"]: f for f in parsed["features"]}, edges(parsed), reasons(parsed)
    for name, why in wanted.items():
        needs = {b: known.get((name, b), "") for a, b in links if a == name}
        for other in why:
            if other not in needs:
                raise ValueError(f"{name} doesn't need {other}. It needs: {', '.join(needs) or 'nothing'}")
        _set_label(lines, name, "Linked to", _links({**why, **{b: r for b, r in needs.items() if b not in why}}, features[name]["why"]["used_by"]),
                   "What is planned")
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
