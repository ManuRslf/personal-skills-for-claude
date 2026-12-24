"""Turn a story into the map: one HTML page that needs nothing but itself and the small live.js next to it."""
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

import story as stories

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def stamp(text):
    """Changes when the story changes, so that an open page knows it must load again."""
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def look():
    """Changes when a new version of this skill draws the map in another way."""
    return stamp("".join(file.read_text(encoding="utf-8") for file in sorted(ASSETS.iterdir())))


# ---------- the little Markdown a story uses

def _inline(text, project):
    def code(match):
        path = html.unescape(match[1])
        if ("/" in path or "." in path) and not path.startswith("/") and ".." not in Path(path).parts \
                and (project / path).exists():
            return f'<a class="file" href="vscode://file{quote(str(project / path))}">{match[1]}</a>'
        return f"<code>{match[1]}</code>"

    text = re.sub(r"`([^`]+)`", code, html.escape(text))
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\s*To change this: (.+)$", r'<span class="change">Change it in \1</span>', text)


def _blocks(lines, project, steps=False):
    """Paragraphs, lists and code blocks as HTML."""
    done, words, items, kind, code = [], [], [], None, None

    def close():
        nonlocal words, items
        if words:
            done.append(f"<p>{_inline(' '.join(words), project)}</p>")
        if items:
            opening = '<ol class="steps">' if kind == "ol" and steps else f"<{kind}>"
            done.append(opening + "".join(f"<li>{_inline(i, project)}</li>" for i in items) + f"</{kind}>")
        words, items = [], []

    for line in lines:
        if line.startswith("```"):
            if code is None:
                close()
                code = []
            else:
                done.append(f"<pre>{html.escape(chr(10).join(code))}</pre>")
                code = None
            continue
        if code is not None:
            code.append(line)
            continue
        item = re.match(r"\s*(-|\d+\.) (.*)", line)
        if item:
            new = "ul" if item[1] == "-" else "ol"
            if words or new != kind:
                close()
            kind = new
            items.append(item[2])
        elif not line.strip():
            close()
        elif items:
            items[-1] += " " + line.strip()
        else:
            words.append(line.strip())
    close()
    return "".join(done)


def _bullets(lines):
    """Each bullet as one line; other lines stay as they are."""
    out = []
    for line in lines:
        if out and line.startswith("  ") and out[-1].startswith("- ") and not line.lstrip().startswith("- "):
            out[-1] += " " + line.strip()
        else:
            out.append(line)
    return out


# ---------- the panels

def _tabs(feature, project):
    parts, status = feature["parts"], feature["status"]

    def text(label, steps=False):
        return _blocks(parts.get(label, []), project, steps)

    if status == "planned":
        return [("What is planned", text("What is planned"))]
    tabs = [("What it does", text("What you see"))]
    if status == "cooking":
        tabs.append(("Still to cook", f'<div class="ticket">{text("Still to come")}</div>'))
    return tabs + [("Step by step", text("What happens", steps=True)),
                   ("Hidden choices", text("Choices made in the code")),
                   ("Files", f'<div class="lives">{text("Where it lives")}</div>')]


def _article(number, title, tabs, links=""):
    heads = "".join(f'<button role="tab" aria-selected="{str(k == 0).lower()}" data-t="{k}">{name}</button>'
                    for k, (name, _) in enumerate(tabs))
    panes = "".join(f'<div class="pane" data-t="{k}"{" hidden" * (k > 0)}>{body}{links * (k == 0)}</div>'
                    for k, (_, body) in enumerate(tabs))
    return (f'<article data-i="{number}" hidden><h2 tabindex="-1">{html.escape(title)}</h2><p class="looks"></p>'
            f'<p class="note" hidden></p>' + f'<div class="tabs" role="tablist">{heads}</div>' * (len(tabs) > 1)
            + panes + "</article>")


def _linked(me, others, feats):
    """The features on one side of this one. `others`: [(number, what goes from one to the other, or '')]"""
    def button(i):
        return f'<button class="go {feats[i]["st"]}" data-i="{i}">{html.escape(feats[i]["name"])}</button>'

    def words(i, verb):
        return f"will {verb}" if "planned" in (feats[me]["st"], feats[i]["st"]) else f"{verb}s"

    told = "".join(f"<li>{button(i)}<span>{words(i, verb)} {html.escape(why)}</span></li>" for i, verb, why in others if why)
    return f'<ul class="why">{told}</ul>' * bool(told) + " ".join(button(i) for i, _, why in others if not why) or "<span>nothing</span>"


def render(text, project):
    project = Path(project).resolve()
    story = stories.parse(text)
    sections, links, why = story["sections"], stories.edges(story), stories.reasons(story)
    features = list({f["name"]: f for f in story["features"]}.values())
    names = [f["name"] for f in features]
    rest = _bullets(sections.get("Everything else", []))
    tests = [line for line in rest if stories.TEST_LINE.match(line)]
    title = story["project"] or project.name

    feats = [{"name": f["name"], "st": f["status"] if f["status"] in stories.LABELS else "built",
              "look": f["looks"] if f["looks"] in stories.PLACES else "house",
              "mark": stamp(json.dumps(stories.own_text(f)))} for f in features]
    if tests:
        feats.append({"name": "Tests", "st": "built", "look": "laboratory", "place": True})
    feats.append({"name": title, "st": "built", "look": "town", "place": True})

    panels = []
    for i, feature in enumerate(features):
        needs = [(names.index(b), "give", why.get((a, b))) for a, b in links if a == feature["name"]]
        helps = [(names.index(a), "get", why.get((a, b))) for a, b in links if b == feature["name"]]
        panels.append(_article(i, feature["name"], _tabs(feature, project),
                               f'<dl><dt class="needs">It needs</dt><dd>{_linked(i, needs, feats)}</dd>'
                               f'<dt class="helps">It helps</dt><dd>{_linked(i, helps, feats)}</dd></dl>'))
    if tests:
        panels.append(_article(len(panels), "Tests", [("", "<p>This place checks that the other places work.</p>"
                                                       + _blocks(tests, project))]))
    changed = sections.get(stories.CHANGED)
    about = _blocks(sections.get("In short", []), project) + '<p class="paid" hidden></p>'
    if changed:
        about += f"<details open><summary>{stories.CHANGED}</summary>{_blocks(changed, project)}</details>"
    for name in ("Shared pieces", "Everything else", "Not sure"):
        lines = sections.get(name, []) if name != "Everything else" else [r for r in rest if r not in tests]
        if any(line.strip() for line in lines):
            about += f"<details><summary>{name}</summary>{_blocks(lines, project)}</details>"
    for name, lines in sections.items():
        if name not in stories.ORDER:
            about += f"<details><summary>{html.escape(name)}</summary>{_blocks(lines, project)}</details>"
    panels.append(_article(len(panels), f"About {title}", [("", about)]))

    data = {"stamp": stamp(text), "feats": feats,
            "walk": [{"i": names.index(name), "say": what[:1].upper() + what[1:] + "." * what[-1:].isalnum()}
                     for name, what in ((n, re.sub(r"[`*]", "", w)) for n, w in stories.walk(story))
                     if feats[names.index(name)]["st"] != "planned"],
            "groups": [{"name": name, "of": [names.index(n) for n in members]} for name, members in stories.groups(story)],
            "edges": [{"a": names.index(a), "b": names.index(b), **({"why": why[a, b]} if (a, b) in why else {})} for a, b in links]}
    fill = {"TITLE": html.escape(title), "PANELS": "".join(panels),
            "DATA": json.dumps(data).replace("<", "\\u003c"),
            **{name.upper(): (ASSETS / f"{name}.js").read_text(encoding="utf-8") for name in ("sprites", "places", "scene", "world")}}
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda m: fill[m[1]], (ASSETS / "page.html").read_text(encoding="utf-8"))
