"""Keeps the map of a project up to date. Claude Code tells it about changes by itself, through hook.py; Claude types these:

answer yes ["what it is for"]|no  remember whether the map is live in this project
add NAME PLACE SENTENCE [NEEDS] [GROUP]   a planned feature; NEEDS is "A (what it gets from A), B" or "nothing"
start NAME                        work on this feature begins
write                             new text for features ("### Name ...") or sections ("## Name ..."), from standard input
same NAME...                      these features changed, but their text is still true
looks NAME=PLACE...               what features look like on the map
groups "GROUP: NAME, NAME"...     which group of the map features are in
links "NAME: A (what it gets from A), B (...)"...   why features are linked, the most important first
walk "NAME: what you do or see there"...   one common use of the project, stop by stop
tests SENTENCE                    what the tests check, in general terms
remove NAME                       this feature is gone
changed                           what changed since the text was written
show [NAME...]                    the text of these features; without names, an overview
guide                             how to keep the map up to date, and the features on it
begin                             for /explain: is there a map already, and what changed since
done [--open]                     the whole story is up to date: sign it and draw
draw [--open]                     draw the map again
"""
import fcntl
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

from hook import answers_file

HERE = Path(os.path.abspath(__file__)).parent
SKILL, GUIDE = HERE.parent / "SKILL.md", HERE.parent / "references/live.md"
SKIP = {"node_modules", "venv", "env", "dist", "build", "target", "out", "vendor", "coverage", "__pycache__"}
SECRET = re.compile(r"(^|/)\.env(?!\.example$)[^/]*$")
TEST = re.compile(r"(^|/)(tests?|__tests__|specs?|e2e)/|[._-](test|spec)\.\w+$|(^|/)test_[^/]*$", re.I)
OTHER = re.compile(r"(^|/)\.|\.(md|txt|rst|lock|log|toml|ya?ml|ini|cfg|csv|svg|png|jpe?g|webp|ico)$"
                   r"|(^|/)(LICENSE|Makefile|Dockerfile|[^/]*lock[^/]*\.json|package\.json|tsconfig[^/]*\.json)$", re.I)
# What is remembered between two calls. started: {feature: {at, by: session, files}}; changed: {feature: {file: [first, last]}};
# unknown: {file: [first, last]}; paths: {feature: its files}; copies: {working copy: what was seen there};
# asked: which questions for older maps were asked; nudged: how many features there were when Claude was last asked for a walk;
# workers: {agent: where on the map it is and what it does}; left: {agent: when it said goodbye}; tokens: the last count (tokens.py);
# awake: {session: [when Claude last worked there, when it was last done]}; done: the last tasks that were finished, for an open page to say so once;
# lines and own: which lines of the story are known, and which of them the owner added by hand; begun: /explain is busy since;
# drawn: the story on the map; made: with which look.
EMPTY = {"format": 2, "now": None, "started": {}, "changed": {}, "unknown": {}, "paths": {}, "told": {}, "copies": {}, "lines": [], "own": [],
         "workers": {}, "left": {}, "awake": {}, "done": [], "tokens": None, "asked": 0, "nudged": 1, "seen": "", "begun": 0, "written": 0, "drawn": "", "made": "", "problem": ""}
COPY = {"looked": 0, "head": None, "known": {}, "gone": []}

LOOK = ("Read", "Grep", "Glob")
ASKED = 1  # goes up when there is something new to ask about older maps
NO_MAP = "There is no map here yet. Type /explain to make one."


class Problem(Exception):
    """Something Claude can put right; its text is printed."""


# ---------- where things are

def git(folder, *args):
    """What git says, or None if it refuses or isn't there."""
    try:
        done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, encoding="utf-8", errors="surrogateescape")
    except FileNotFoundError:
        return None
    return done.stdout if done.returncode == 0 else None


def head_of(folder, *short):
    return (git(folder, "rev-parse", "-q", "--verify", *short, "HEAD") or "").strip() or None


def walk(folder):
    """The files of a project that is not under git."""
    for at, inside, names in os.walk(folder):
        inside[:] = [d for d in inside if d not in SKIP and not d.startswith(".")]
        yield from (os.path.relpath(os.path.join(at, name), folder) for name in names)


def nearest(folder):
    while not folder.is_dir() and folder != folder.parent:
        folder = folder.parent
    return folder


def folders(folder):
    """(main folder of the project, top of this working copy, under git or not)"""
    folder = nearest(Path(folder).resolve())
    found = git(folder, "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir")
    if found:
        top, common = (Path(line) for line in found.splitlines())
        return (common.parent if common.name == ".git" else top), top, True
    for parent in (folder, *folder.parents):
        if parent != Path.home() and (parent / ".explain").is_dir():
            return parent, parent, False
    return folder, folder, False


def answers():
    try:
        known = json.loads(Path(answers_file()).read_text(encoding="utf-8"))
        return known if isinstance(known, dict) else {}
    except (OSError, ValueError):
        return {}


def short(text):
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()[:12]


def replace(path, text):
    aside = path.with_name(f".{path.name}.{os.getpid()}")
    aside.write_text(text, encoding="utf-8")
    os.replace(aside, path)


@contextmanager
def locked(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def old_text(main):
    """The file /explain 1.0 wrote, or None; a file of someone else can have the same name."""
    file = main / f"context_for_user_{main.name}.md"
    try:
        return file if "\nWritten by /explain on " in file.read_text(encoding="utf-8") else None
    except (OSError, ValueError):
        return None


# ---------- one project

class Map:
    """The files in `.explain/`. Open it with `with Map(folder) as m`: nobody else writes meanwhile."""

    def __init__(self, folder):
        self.main, self.top, self.git = folders(folder)
        self.dir = self.main / ".explain"
        self.story_file = self.dir / "story.md"
        self.page = self.dir / f"map_{self.main.name}.html"

    def __enter__(self):
        self._lock = locked(self.dir)
        self._lock.__enter__()
        if not (self.dir / ".gitignore").exists():
            (self.dir / ".gitignore").write_text("*\n")
        try:
            state = json.loads((self.dir / "state.json").read_text(encoding="utf-8"))
            if state["format"] != EMPTY["format"]:
                raise ValueError
            self.state = {**EMPTY, **state}
        except (OSError, ValueError, TypeError, KeyError):
            self.state = json.loads(json.dumps(EMPTY))
        copies, here = self.state["copies"], "." if self.top == self.main else str(self.top)  # the main folder may move
        # a working copy nobody looked at yet: what changed there since the story was written is news
        self.copy = copies.setdefault(here, {**json.loads(json.dumps(COPY)), "looked": self.state["written"]})
        self._story = None
        self.agent = None  # whose work this is: None for Claude itself, else the worker of that agent ({} if it left already)
        return self

    def __exit__(self, kind, *_):
        try:
            if kind is None:
                self.save()
        finally:
            self._lock.__exit__(None, None, None)

    def save(self):
        s = self.state
        s["copies"] = {copy: seen for copy, seen in s["copies"].items() if (self.main / copy).is_dir()}
        s["unknown"] = {p: when for p, when in s["unknown"].items() if any((self.main / c / p).exists() for c in s["copies"])}
        replace(self.dir / "state.json", json.dumps(s))
        live = answers().get(str(self.main)) == "yes"
        said = {"story": s["drawn"], "live": live, "problem": s["problem"], "now": s["now"] if live else None,
                "workers": [{"id": who, **worker} for who, worker in s["workers"].items()] if live else [], "tokens": s["tokens"] if live else None,
                "awake": round(awake_since(s["awake"])) if live else 0, "done": s["done"] if live else [],
                "started": {name: work["files"] for name, work in s["started"].items()},
                "changed": {name: list(files) for name, files in s["changed"].items()}, "unknown": list(s["unknown"])}
        replace(self.dir / "live.js", f"globalThis.explainLive({json.dumps(said)});\n")  # so that a project's own checks accept it

    def text(self):
        try:
            return self.story_file.read_text(encoding="utf-8")
        except OSError:
            raise Problem(NO_MAP) from None
        except UnicodeDecodeError:
            raise Problem(f"{self.story_file} can't be read: save it as UTF-8 text.") from None

    @property
    def features(self):
        if self._story is None:
            import story
            self._story = story.parse(self.text())["features"] if self.story_file.exists() else []
        return self._story

    def known_name(self, name):
        names = [f["name"] for f in self.features]
        if name not in names:
            raise Problem(f"No such feature: {name}. There are: {', '.join(names) or 'none'}.")
        return name

    def needed(self, text):
        """'Search (the books), Basket' -> {'Search': 'the books', 'Basket': ''}"""
        import story
        found, _ = story.parse_links(f"needs {text}" if text.strip() else "nothing", [f["name"] for f in self.features]) or ({}, {})
        return {self.known_name(name): why for name, why in found.items() if name.lower() not in ("-", "none", "nothing")}

    # ----- which files changed

    def owners(self, path):
        """The features that name this file, or the most exact folder it is in."""
        best, found = 0, []
        for name, paths in self.state["paths"].items():
            for named in paths:
                folder = named.rstrip("/") + "/"
                fits = path == named or path.startswith(folder) or "*" in named and Path(path).match(named)
                size = len(named) + 1000 * (path == named) if fits else 0
                if size > best:
                    best, found = size, []
                if size and size == best and name not in found:
                    found.append(name)
        return found if best >= 1000 or not TEST.search(path) else []

    def touch(self, path, move=False, work=True):
        """This file changed. `move`: the character goes there. `work`: it may be part of what this session builds."""
        if SECRET.search(path) or path.startswith((".explain/", "context_for_user_")):
            return
        s, at, me = self.state, time.time(), os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        owners, test = self.owners(path), bool(TEST.search(path))
        started = [name for name, w in s["started"].items() if work and (not me or w["by"] in ("", me))]

        def mark(files):
            files[path] = [files.get(path, [at])[0], at]
            while len(files) > 200:
                del files[next(iter(files))]

        def book(name):
            files = s["started"][name]["files"]
            if path not in files:
                files.append(path)
                del files[:-200]

        for name in owners:
            book(name) if name in started else mark(s["changed"].setdefault(name, {}))
        if not owners and not test and (OTHER.search(path) or len(started) != 1):
            if not OTHER.search(path):
                mark(s["unknown"])
            return
        if len(started) == 1 and not test:
            book(started[0])
        if move and work:
            where = "Tests" if test else started[0] if len(started) == 1 else owners[0]
            if self.agent is None:
                s["now"] = {"name": where, "file": path, "at": round(at), "lab": test}
            elif self.agent:
                self.agent.update(name=where, file=path, lab=test, does="build")

    def commits(self, before, after, since):
        """(files that differ between two commits, those of them that were committed here just now)"""
        differ = (git(self.top, "diff", "--name-only", "-z", before, after) or "").split("\0")
        log = git(self.top, "-c", "core.quotePath=false", "log", "--no-merges", "--format=%x01%ct", "--name-only", f"{before}..{after}")
        here, ours = set(), False
        for line in (log or "").splitlines():
            if line.startswith("\x01"):
                ours = int(line[1:]) >= int(since)
            elif ours:
                here.add(line)
        return [path for path in differ if path], here

    def scan(self, move=False):
        """Find files changed in this working copy since the last look, whoever changed them."""
        copy, start = self.copy, time.time() - .02
        since, changed, gone, arrived = copy["looked"], [], [], set()
        if self.git:
            listed = [path for path in (git(self.top, "ls-files", "-mo", "--exclude-standard", "-z") or "").split("\0") if path]
            before, copy["head"] = copy["head"], head_of(self.top)
            differ = []
            if since and before and copy["head"] not in (before, None):
                differ, here = self.commits(before, copy["head"], since)
                arrived = set(differ) - here - set(listed)
            for path in dict.fromkeys(listed + differ):
                (changed if os.path.lexists(self.top / path) else gone).append(path)
        else:
            changed = list(walk(self.top))
        known, copy["known"] = copy["known"], {}
        for path in changed:
            try:
                changed_at = os.stat(self.top / path).st_mtime
            except OSError:
                continue
            if changed_at >= start - 5:
                copy["known"][path] = changed_at
            if since and changed_at >= since and known.get(path) != changed_at:
                self.touch(path, move, path not in arrived)
        for path in gone:
            if since and path not in copy["gone"]:
                self.touch(path, move, path not in arrived)
        copy["gone"], copy["looked"] = gone, start

    def edited(self, file):
        """One file changed by Claude's own editing tools."""
        path = Path(os.path.realpath(file))
        if not path.is_relative_to(self.top):
            return
        path = path.relative_to(self.top).as_posix()
        if path == ".explain/story.md":
            return self.draw()
        try:
            changed_at = os.stat(file).st_mtime
        except OSError:
            changed_at = None
        if changed_at and self.copy["known"].get(path) == changed_at:
            return  # a command already told about it
        if not self.git or git(self.top, "check-ignore", "-q", "--", path) is None:
            self.touch(path, True)
            if changed_at:
                self.copy["known"][path] = changed_at

    # ----- the agents that work for Claude: each one is a small worker on the map

    def worker(self, event):
        """The worker of the agent that did this. A new one starts at the village square."""
        s, at, who = self.state, time.time(), str(event["agent_id"])
        for kind in ("workers", "left"):  # some never say goodbye
            s[kind] = {k: v for k, v in s[kind].items() if at - (v["at"] if kind == "workers" else v) < 3600}
        if event["hook_event_name"] == "SubagentStart":
            s["left"].pop(who, None)
        elif event["hook_event_name"] == "SubagentStop":
            worker = s["workers"].pop(who, None)
            s["left"][who] = at
            if worker:
                self.finish(worker["job"] or errand(event, who))
        if who in s["left"]:
            return {}
        worker = s["workers"].setdefault(who, {"name": "", "file": "", "lab": False, "does": "look", "kind": str(event.get("agent_type") or ""), "job": ""})
        worker.update(at=round(at), job=worker["job"] or errand(event, who))
        return worker

    def looks_at(self, path):
        """The agent reads this file or folder: its worker goes to that house. False if it is no one's, or the owner's secret."""
        path = Path(os.path.realpath(path))
        if not self.agent or not path.is_relative_to(self.top):
            return False
        path, paths = path.relative_to(self.top).as_posix(), self.state["paths"]
        if SECRET.search(path) or path.startswith(".explain") or not os.path.lexists(self.top / path):
            return False
        test, owners = bool(TEST.search(path + "/" * (self.top / path).is_dir())), self.owners(path)
        if not owners and not test:  # a folder counts if all that is known of it belongs to one feature
            inside = [name for name, named in paths.items() if any(p.startswith(path + "/") for p in named)]
            owners = inside if len(inside) == 1 else []
        if not owners and not test:
            return False
        here = self.agent["name"]
        self.agent.update(name="Tests" if test else here if here in owners else owners[0], file=path, lab=test, does="look")
        return True

    def finish(self, name):
        """This task is done: an open page says so, once. The same name within ten minutes is the same task."""
        name, done, at = clip(name), self.state["done"], round(time.time() * 1000)
        if name and not any(task["name"].lower() == name.lower() and at - task["n"] < 600_000 for task in done):
            self.state["done"] = [*done, {"n": max(at, done[-1]["n"] + 1 if done else 0), "name": name}][-30:]

    # ----- the story and its map

    def busy(self):
        """/explain is writing the story now; after three hours it surely isn't any more."""
        return self.state["begun"] > time.time() - 3 * 3600

    def sync(self):
        """Did somebody change the story by hand? Then remember which lines are theirs, and draw it."""
        s = self.state
        try:
            text = self.text()
        except Problem as problem:
            s["problem"] = str(problem) if self.story_file.exists() else ""
            return
        if short(text) == s["seen"]:
            return
        if s["seen"] and not self.busy():
            import story
            lines, known = story.free_lines(text), set(s["lines"])
            s["own"] = list(dict.fromkeys([line for line in s["own"] if line in lines] + [line for line in lines if short(line) not in known]))
        self.draw()

    def lost(self, text):
        """Lines of the owner that are no longer in the story."""
        lines = {line.strip() for line in text.splitlines()}
        return [line for line in self.state["own"] if line not in lines]

    def wrong(self, text):
        """What is wrong with the story. A file may also be in another working copy of the project."""
        import story
        return [p for p in story.problems(text, self.top) if story.MISSING not in p
                or not any(story.exists(self.main / copy, p.split(story.MISSING, 1)[1]) for copy in self.state["copies"])]

    def draw(self, new_text=None):
        """Draw the map; a story that can't be read keeps the last good one. Returns what is wrong with it."""
        import page
        import story
        s = self.state
        if new_text is not None:
            replace(self.story_file, new_text)
        try:
            text = self.text()
        except Problem as problem:
            s["problem"] = str(problem)
            return [s["problem"]]
        wrong, lost = self.wrong(text), self.lost(text)
        s["seen"], s["lines"] = short(text), [short(line) for line in story.free_lines(text)]
        blocking = [p for p in wrong if story.MISSING not in p]
        s["problem"] = f"A line that the owner wrote is gone from the story: {lost[0]}" if lost else ""
        wrong += [f"the owner wrote this line, put it back, word for word: {line}" for line in lost]
        if blocking and self.page.exists():
            more = f" (and {len(blocking) - 1} more)" if len(blocking) > 1 else ""
            s["problem"] = f"The last changes to the story can't be shown. {blocking[0]}{more}"
            return wrong
        self._story = story.parse(text)["features"]
        s["paths"] = {feature["name"]: feature["paths"] for feature in self.features}
        texts = {}
        for feature in self.features:  # another link, group or place doesn't make a text up to date
            texts[feature["name"]] = short(json.dumps(story.own_text(feature)))
            if texts[feature["name"]] != s["told"].get(feature["name"], texts[feature["name"]]):
                self.settled(feature["name"])
        for kind in ("started", "changed"):
            s[kind] = {name: files for name, files in s[kind].items() if name in texts}
        s["told"] = texts
        s.pop("texts", None)  # of version 2.2 and older
        s["unknown"] = {p: when for p, when in s["unknown"].items() if not self.owners(p)}
        if s["now"] and not s["now"].get("lab") and s["now"]["name"] not in texts:
            s["now"] = None
        replace(self.page, page.render(text, self.main))
        s.update(drawn=page.stamp(text), made=page.look())
        return wrong

    def built(self, name):
        return any(f["name"] == name and f["status"] != "planned" for f in self.features)

    def settled(self, name):
        """The text of this feature is up to date again. What its work changed in the files of others needs no second look."""
        s = self.state
        s["changed"].pop(name, None)
        if self.built(name) and name in s["started"]:
            work = s["started"].pop(name)
            if any(f["name"] == name and f["status"] == "built" for f in self.features):
                self.finish(name)
            for other, files in list(s["changed"].items()):
                s["changed"][other] = {p: when for p, when in files.items() if p not in work["files"] or when[0] < work["at"]}
                if not s["changed"][other]:
                    del s["changed"][other]

    def change(self, new_text):
        """Store a changed story, unless it is worse than the old one."""
        before, lost = self.wrong(self.text()), self.lost(new_text)
        worse = [p for p in self.wrong(new_text) if p not in before]
        if lost:
            worse.append("The owner wrote these lines by hand. Send them too, word for word:\n" + "\n".join(lost))
        if worse:
            raise Problem("Nothing was changed:\n" + "\n".join(worse))
        self.draw(new_text)

    def fresh(self):
        """The whole story is true as of now, or as of the moment /explain began to read."""
        self.scan()
        s = self.state
        until = s["begun"] if self.busy() else time.time()
        for name, files in list(s["changed"].items()):
            s["changed"][name] = {p: when for p, when in files.items() if when[1] > until}
        s["changed"] = {name: files for name, files in s["changed"].items() if files}
        s["unknown"] = {p: when for p, when in s["unknown"].items() if when[1] > until}
        s["started"] = {name: work for name, work in s["started"].items() if work["at"] > until or not self.built(name)}
        s.update(written=until, begun=0, asked=ASKED)

    def take_over(self):
        """The explanation of /explain 1.0 becomes the first story; that file itself stays as it is."""
        import story
        old = old_text(self.main)
        if self.story_file.exists() or not old:
            return False
        text = old.read_text(encoding="utf-8")
        parsed = story.parse(text)
        self.draw(story.from_v1(text))
        if parsed["commit"] and self.git:
            for path in (git(self.top, "diff", "--name-only", "-z", parsed["commit"], "HEAD") or "").split("\0"):
                if path:
                    self.touch(path)
        self.copy["looked"] = self.state["written"] = old.stat().st_mtime
        self.scan()
        return True


def changed(m):
    m.scan()
    s = m.state
    told = [*((name, work["files"]) for name, work in s["started"].items()), *s["changed"].items()]
    lines = [f"{name}: {', '.join(files)}" for name, files in told if files]
    return lines + ([f"no feature yet: {', '.join(m.state['unknown'])}"] if m.state["unknown"] else [])


def places(m):
    """What to do when features have no place on the map yet."""
    import story
    without = [f["name"] for f in m.features if f["looks"] not in story.PLACES]
    return [f"Give each feature the place that fits what it does: {command('looks')} \"Name=place\" ...",
            f"Features: {', '.join(without)}", f"Places: {' '.join(story.PLACES)}"] if without else []


def ungrouped(m):
    """What to do when features are in no group; it can be answered from the names alone."""
    import story
    without = [f["name"] for f in m.features if not f["group"]]
    there = list(story.written_groups(m.features).values())
    return [f'Put each feature into a group: {command("groups")} "<Group>: <Name>, <Name>" "<Group>: ..."',
            "Two to six groups for the whole project, named by what the owner does or gets there, in everyday words "
            '("Plan the garden", not "Core"). No need to open code.',
            f"Features without a group: {', '.join(without)}",
            *([f"Groups there are (use one if it fits): {', '.join(there)}"] if there else [])] if without else []


def unexplained(m):
    """What to do when the links of an older story don't say why; its own text is enough to answer."""
    import story
    parsed = story.parse(m.text())
    links, why = story.edges(parsed), story.reasons(parsed)
    if len(why) * 2 >= len(links):  # it was asked before, or done from the start
        return []
    lines = [f'Say why features are linked: {command("links")} "<Name>: <Needed name> (<what it gets from it>), <Needed name> (...)" "<Name>: ..."',
             'Most important first. A reason is 2 to 6 everyday words that fit after "gets" ("the books to choose from"), in the '
             "language of the story. Take it from the steps below, without opening code; leave out a link that they don't explain."]
    for feature in parsed["features"]:
        needs = [b for a, b in links if a == feature["name"] and (a, b) not in why]
        if needs:
            lines += [f"{feature['name']} needs {', '.join(needs)}", *(feature["parts"].get("What happens") or feature["parts"].get("What is planned", []))]
    return lines


def walk_words():
    return (f'{command("walk")} "<Name>: <what you do or see there>" "<Name>: ..."', "three to seven stops in the order they really happen, only built "
            "or cooking features, each with one short everyday sentence in the language of the story. Leave it out if no use passes through two features.")


def newer(m):
    """What an older map can get from a newer version. It is asked once; the text of the story is enough to answer."""
    import story
    if m.state["asked"] >= ASKED:
        return []
    lines, parsed = [], story.parse(m.text())
    usable = [f for f in parsed["features"] if f["status"] != "planned"]
    if len(usable) > 1 and not story.walk(parsed):
        how, rules = walk_words()
        lines += [f"Show one common use as a walk over the map: {how}", f"Take {rules}", "What there is, no need to open code:",
                  *(f"{f['name']}: {' '.join(f['parts'].get('What you see', []))}" for f in usable)]
    if parsed["features"]:
        lines += [f'There are new places. Only where one fits clearly better than what a feature has: {command("looks")} "Name=place" ...',
                  "Now: " + ", ".join(f"{f['name']}={f['looks']}" for f in parsed["features"]),
                  re.search(r"^Places: .*?(?=\n\n|\Z)", GUIDE.read_text(encoding="utf-8"), re.S | re.M)[0]]
    return lines


def begin(folder):
    main, top, _ = folders(folder)
    if main in (Path.home(), Path(main.anchor)):
        raise Problem("This is not a project folder.")
    import story
    with Map(folder) as m:
        story_file = m.story_file
        if not m.take_over() and not story_file.exists():
            m.scan()
            m.state["begun"] = time.time()
            return f"First run. Write the story to {story_file}"
        m.sync()
        commit, lines = story.parse(m.text())["commit"], changed(m)
        plans = [p for p in walk(top) if p.endswith(".md") and not p.startswith("context_for_user_")
                 and os.lstat(top / p).st_mtime > m.state["written"]] if m.state["written"] else []
        lines += [f"documents changed: {', '.join(plans)}"] if plans else []
        lines += [m.state["problem"]] if m.state["problem"] else []
        asked = [lines for lines in (places(m), ungrouped(m), unexplained(m), newer(m)) if lines]
        together = ["Run these commands as one, joined with &&."] if len(asked) > 1 or asked and asked[0][0].startswith("Show one") else []
        m.state.update(begun=time.time(), asked=ASKED)
    return "\n".join([f"Later run. The story is {story_file}, written {f'from commit {commit}' if commit else 'without git'}.",
                      *(lines or ["Nothing changed since."]), *together, *sum(asked, [])])


def show(path):
    if os.environ.get("EXPLAIN_NO_OPEN"):
        return
    try:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


# ---------- what Claude Code runs by itself

def command(*args):
    return " ".join(["python3", shlex.quote(str(HERE / "live.py")), *args])


def has_code(main, top, under_git):
    files = (git(top, "ls-files", "-co", "--exclude-standard") or "").splitlines() if under_git else walk(main)
    return any(not OTHER.search(f) for f in files)


def session_start(folder, new=False):
    main, top, under_git = folders(folder)
    if main in (Path.home(), Path(main.anchor)):
        return ""
    answer = answers().get(str(main))
    if answer == "yes":
        with Map(folder) as m:
            if m.story_file.exists():
                import page
                m.sync()
                if m.state["made"] != page.look():
                    m.draw()
                m.scan()
            if new and m.state["tokens"]:
                m.state["tokens"]["now"] = [0, 0, 0]
            problem = f" The map has a problem, tell the user: {m.state['problem']}" if m.state["problem"] else ""
        return (f"The live map is on for {main.name}. When a plan is agreed, when you start a feature and when you "
                f"finish one, tell the map. How: {command('guide')} (run it once, when you first need it).{problem}")
    if answer == "no":
        return ""
    old = old_text(main) or (main / ".explain/story.md").exists()
    warn = "" if old or not has_code(main, top, under_git) else \
        "Say that the first map means reading the whole project, which uses many tokens. "
    return (f"This project has no live map yet. When the user starts building or changing something here (not for a quick "
            f"question), ask once, before the work: \"Should I make it live on map {main.name}?\" {warn}Then run "
            f"{command('answer yes')} \"<one sentence: what the project is for>\", or {command('answer no')}, and do what "
            f"it prints. If you can't ask questions here, skip this.")


def clip(text):
    text = " ".join(str(text or "").split())
    return text if len(text) < 81 else text[:78].rstrip() + "..."


def note_awake(sessions, who, at, up):
    """Claude began to work in this session at that moment, or was done. The events may arrive in the wrong order."""
    for old in [w for w, times in sessions.items() if at - max(times) > 3600]:
        del sessions[old]
    times = sessions.setdefault(who, [0, 0])
    times[not up] = max(times[not up], at)


def awake_since(sessions):
    """When Claude last did something, in the sessions where it is not done yet; 0 if there are none."""
    return max([woke for woke, done in sessions.values() if woke > done], default=0)


def errand(event, who):
    """What Claude asked this agent to do, in the few words Claude Code notes next to the agent's log; "" if they can't be found."""
    try:
        notes = Path(event["transcript_path"]).with_suffix("") / "subagents"
        note = next(notes.rglob(f"{who if who.startswith('agent-') else 'agent-' + who}.meta.json"))
        return clip(json.loads(note.read_text(encoding="utf-8")).get("description"))
    except (KeyError, TypeError, OSError, ValueError, StopIteration):
        return ""


def named_in(command, folder):
    """The files and folders that a command names."""
    try:
        words = shlex.split(command)
    except ValueError:
        words = command.split()
    return [os.path.join(folder, word) for word in (w.strip(";,|&()<>'\"") for w in words[:200]) if "/" in word or "." in word]


def after_tool(event, at):
    tool, given, agent = event.get("tool_name"), event.get("tool_input") or {}, event.get("agent_id")
    file = given.get("file_path") or given.get("notebook_path")
    if tool in LOOK and not agent or tool != "Bash" and tool not in LOOK and not file:
        return
    where = Path(file).parent if file else Path(event["cwd"])
    main, _, _ = folders(where)
    if answers().get(str(main)) != "yes" or not (main / ".explain/story.md").exists():
        return
    with Map(where) as m:
        if agent:
            m.agent = m.worker(event)
        else:
            note_awake(m.state["awake"], event.get("session_id") or "", at, True)
        if tool in LOOK:
            m.looks_at(file or os.path.join(event["cwd"], given.get("path") or ""))
            return
        if not file or Path(os.path.realpath(file)) != m.story_file:
            m.sync()
        if m.agent:
            m.agent["does"] = "look"
        m.edited(file) if file else m.scan(move=True)
        if m.agent and tool == "Bash" and m.agent["does"] == "look":
            any(m.looks_at(path) for path in named_in(given.get("command") or "", event["cwd"]))


def live_map(event):
    """The project of this session, if its map is live."""
    main = folders(event["cwd"])[0]
    return main if answers().get(str(main)) == "yes" and (main / ".explain/story.md").exists() else None


def tally(event):
    """Count the tokens again: now and then while Claude works, and whenever Claude or an agent is done."""
    main, log, done = live_map(event), Path(event.get("transcript_path") or ""), event["hook_event_name"] != "PostToolUse"
    if not main or log.suffix != ".jsonl" or not log.exists():
        return
    if done:
        time.sleep(.5)  # the last words reach the log a little later
    import tokens
    count = tokens.count(main / ".explain", main, log, always=done)
    if count:
        with Map(event["cwd"]) as m:
            m.state["tokens"] = count


def hook(text):
    """An event of Claude Code; at the start of a session, print one short note.

    It never stands in Claude's way: whatever goes wrong, it says nothing and leaves a line in errors.log.
    """
    event, at = {}, time.time()
    try:
        sys.stdout.reconfigure(errors="replace")
        event = json.loads(text)
        kind = event.get("hook_event_name")
        if kind == "SessionStart":
            note = session_start(event["cwd"], event.get("source") in ("startup", "clear"))
            if note:
                print(note)
        elif kind == "PostToolUse":
            after_tool(event, at)
        elif live_map(event):
            with Map(event["cwd"]) as m:
                if kind in ("SubagentStart", "SubagentStop"):
                    m.worker(event)
                elif kind == "TaskCompleted":
                    m.finish(event.get("task_subject"))
                elif kind in ("UserPromptSubmit", "Interrupt", "Stop"):
                    note_awake(m.state["awake"], event.get("session_id") or "", at, kind == "UserPromptSubmit")
        if kind in ("PostToolUse", "SubagentStop", "Stop"):
            tally(event)
    except Exception as error:
        try:
            log = folders(event["cwd"])[0] / ".explain"
            if log.is_dir():
                with open(log / "errors.log", "a", encoding="utf-8") as file:
                    file.write(f"{time.strftime('%F %T')} {type(error).__name__}: {error}\n")
        except Exception:
            pass


# ---------- what Claude types

def answer(m_folder, said, sentence=""):
    if said not in ("yes", "no"):
        raise Problem("Answer yes or no.")
    main, top, under_git = folders(m_folder)
    if main in (Path.home(), Path(main.anchor)):
        raise Problem("This is not a project folder.")
    if said == "yes":
        (main / ".explain").mkdir(exist_ok=True)  # if that is not allowed, nothing is promised either
    with locked(Path(answers_file()).parent):
        known = answers()
        known[str(main)] = said
        replace(Path(answers_file()), json.dumps(known, indent=1))
    if said == "no":
        if (main / ".explain").is_dir():
            with Map(m_folder):
                pass  # tells an open page that it is no longer live
        return "Noted. Claude won't ask again here. /explain still makes a map when the user wants one."
    import story
    with Map(m_folder) as m:
        then = ""
        if m.story_file.exists():
            m.sync()
            m.draw()
            if not m.state["written"]:
                m.fresh()
        elif m.take_over():
            then = "\n".join(["It uses the text you wrote before.", *places(m), ""])
        elif has_code(main, top, under_git):
            return (f"There is code to read first. Start one general-purpose agent with this prompt: \"Read {SKILL} and "
                    f"follow it for the project in {main}.\" It opens the map when it is done, and names its features. "
                    f"From then on:\n{guide(m)}")
        else:
            m.draw(story.sign(story.skeleton(main.name, sentence or "Nothing is built yet."), head_of(top, "--short")))
            m.fresh()
        rules = guide(m)
    show(m.page)
    return f"The map is open and live: {m.page}\n{then}\n{rules}"


def guide(m):
    """The rules, and what is on the map, in one go: a second look would cost more than the text."""
    import story
    rules = re.sub(r"python3 <[^>]*>/scripts/live.py", lambda _: command(), GUIDE.read_text(encoding="utf-8"))
    if not m.story_file.exists():
        return rules
    tests = [line for line in story.parse(m.text())["sections"].get("Everything else", []) if story.TEST_LINE.match(line)]
    stops = [name for name, _ in story.walk(story.parse(m.text()))]
    if stops:
        tests.append(f"The walk on the map: {' > '.join(stops)}. When a feature you finish belongs in it, send all stops again: {walk_words()[0]}")
    return "\n".join([rules, "On the map now:", story.show(m.text(), []).split("## Features\n")[1].split("\n\n")[0] or "no features", *tests])


def write(m, text):
    """New text for whole features and sections."""
    import story
    pieces, new = [""], m.text()
    code = False
    for line in text.splitlines(keepends=True):
        code ^= line.startswith("```")
        if not code and line.startswith(("## ", "### ")):
            pieces.append("")
        pieces[-1] += line
    pieces = [p for p in pieces if p.strip()]
    if not pieces or not all(p.startswith(("## ", "### ")) for p in pieces):
        raise Problem("Start with '### <feature name>' or '## <section name>'.")
    names = []
    for piece in pieces:
        if piece.startswith("### "):
            new = story.set_feature(new, piece)
            names.append(piece[4:].splitlines()[0].strip())
        else:
            new = story.set_section(new, piece)
    m.change(new)
    for name in names:
        m.settled(name)
    usable = sum(f["status"] != "planned" for f in m.features)
    if names and usable >= 2 * m.state["nudged"] and not story.walk(story.parse(new)):
        m.state["nudged"] = usable
        how, rules = walk_words()
        return f"Written. If there is a common use now that passes through several features, show it as a walk over the map: {how} Take {rules}"
    return ""


def run(name, args):
    import story
    folder = os.getcwd()
    if name == "answer":
        return answer(folder, *args)
    if name == "begin":
        return begin(folder)
    at = folders(folder)[0] / ".explain"
    if not ((at / "story.md").exists() or name == "guide" and at.is_dir()):
        raise Problem(NO_MAP)
    with Map(folder) as m:
        m.sync()
        if name in ("start", "write", "same"):
            m.scan(move=True)  # what was changed just before, in the same shell command
        if name == "add":
            needs = m.needed(args[3] if len(args) > 3 else "")
            m.change(story.add_planned(m.text(), *args[:3], needs, *args[4:5]))
        elif name == "start":
            m.state["started"].setdefault(m.known_name(*args), {"at": time.time(), "by": os.environ.get("CLAUDE_CODE_SESSION_ID", ""), "files": []})
            m.state["now"] = {"name": args[0], "file": "", "at": round(time.time()), "lab": False}
        elif name == "write":
            return "\n".join(filter(None, [write(m, sys.stdin.read()), m.state["problem"]]))
        elif name == "same":
            for feature in [m.known_name(a) for a in args]:
                m.state["changed"].pop(feature, None)
                if m.state["started"].pop(feature, None):
                    m.finish(feature)
        elif name == "looks":
            m.draw(story.set_looks(m.text(), dict(a.rsplit("=", 1) for a in args)))
        elif name == "groups":
            wanted = {}
            for word in args or [""]:
                group, colon, names = word.partition(":")
                names = [n.strip() for n in names.split(",") if n.strip()]
                if not colon or not names:
                    raise Problem(f'Nothing was changed. Write each group as "<Group>: <Name>, <Name>", not {word!r}.')
                wanted.update({m.known_name(n): group for n in names})
            m.draw(story.set_groups(m.text(), wanted))
        elif name == "links":
            wanted = {}
            for word in args or [""]:
                feature, rest = story.lead(word, [f["name"] for f in m.features])
                why = m.needed(rest) if feature else {}
                if not why or not all(why.values()):
                    raise Problem(f'Nothing was changed. Write each feature as "<Name>: <Needed name> (<what it gets from it>), ...", not {word!r}.')
                wanted[feature] = why
            m.draw(story.set_reasons(m.text(), wanted))
        elif name == "walk":
            steps = [story.lead(word, [f["name"] for f in m.features]) for word in args]
            if not all(feature for feature, _ in steps):
                raise Problem(f'Nothing was changed. Write each stop as "<Name>: <what you do or see there>". Features: {", ".join(f["name"] for f in m.features)}.')
            m.draw(story.set_walk(m.text(), steps))
        elif name == "tests":
            m.change(story.set_tests(m.text(), " ".join(args)))
        elif name == "remove":
            m.change(story.remove_feature(m.text(), m.known_name(*args)))
        elif name == "changed":
            return "\n".join(changed(m)) or "Nothing changed since the text was written."
        elif name == "guide":
            return guide(m)
        elif name == "show":
            return story.show(m.text(), [m.known_name(a) for a in args])
        elif name in ("done", "draw"):
            if name == "done":
                replace(m.story_file, story.sign(m.text(), head_of(m.top, "--short")))
            wrong = m.draw()
            if name == "done" and not wrong:
                m.fresh()
            if name == "draw":
                m.state["begun"] = 0
            if "--open" in args:
                show(m.page)
            if wrong:
                m.save()
                raise Problem("\n".join(wrong))
            return str(m.page)
        else:
            raise Problem(__doc__)
        return m.state["problem"]


def main(args):
    sys.stdout.reconfigure(errors="replace")  # a file name can have letters that can't be printed
    try:
        said = run(args[0] if args else "", args[1:])
        if said:
            print(said)
    except (Problem, ValueError, OSError) as error:
        print(error)
        sys.exit(1)
    except TypeError:  # too few or too many words
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
