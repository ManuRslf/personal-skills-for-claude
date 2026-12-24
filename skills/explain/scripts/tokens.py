"""What Claude used in a project, added up from the logs that Claude Code keeps on this computer anyway.

Only the numbers of each answer are taken over, never a word of it. Nothing is sent, and Claude is not
asked, so counting uses no tokens itself. The prices are in assets/prices.json.
"""
import fcntl
import hashlib
import json
import os
import re
import time
from pathlib import Path

PRICES = json.loads((Path(__file__).resolve().parent.parent / "assets/prices.json").read_text(encoding="utf-8"))
PAUSE = 5  # seconds between two counts while Claude works
# files: {log: [bytes read, tokens, dollars, dollars saved, {last answers: the same three numbers}]}; seen: every answer counted;
# folders: {folder of logs: does it belong to this project}; more: there were tokens without a known price
EMPTY = {"format": 1, "files": {}, "seen": [], "folders": {}, "since": "", "more": False}


def rates(model):
    """The five prices of a model; one that came after the price list costs what the newest of its family does."""
    model = re.sub(r"\[.*\]$|-\d{8}$", "", re.sub(r"\[.*\]$", "", model))
    family = re.match(r"claude-[a-z]+-", model)
    known = PRICES["models"]
    return model, known.get(model) or next((price for name, price in known.items() if family and name.startswith(family[0])), None)


def price(model, usage):
    """(tokens, dollars, dollars saved because Claude read its own earlier text again at a low price); dollars: None if unknown"""
    def n(name, of=usage):
        value = (of or {}).get(name)
        return value if isinstance(value, (int, float)) else 0

    new, out, again, kept = (n(name) for name in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    hour = min(kept, n("ephemeral_1h_input_tokens", usage.get("cache_creation")))
    count = new + out + again + kept
    model, rate = rates(model)
    if not rate:
        return count, None, 0
    plain, minutes, long, low, written = rate
    limit, times = PRICES["long"].get(model, (0, 1))
    factor = (times if limit and new + again + kept > limit else 1) * (PRICES["fast"] if usage.get("speed") == "fast" else 1) \
        * (PRICES["us"] if usage.get("inference_geo") == "us" else 1) / 1e6
    dollars = (new * plain + (kept - hour) * minutes + hour * long + again * low + out * written) * factor
    saved = (again * (plain - low) - (kept - hour) * (minutes - plain) - hour * (long - plain)) * factor
    return count, dollars + n("web_search_requests", usage.get("server_tool_use")) * PRICES["search"], saved


def begins_in(folder):
    """The project folder that the logs in this folder are about."""
    for log in folder.glob("*.jsonl"):
        with open(log, "rb") as file:
            for _, line in zip(range(200), file):
                found = re.search(rb'"cwd":\s*("(?:[^"\\]|\\.)*")', line)
                if found:
                    return Path(json.loads(found[1]))
    return None


def logs(book, main, session):
    """All logs of this project: {name: path}, those of this session first, then the newest."""
    root, folders = session.parent.parent, book["folders"]
    folders[session.parent.name] = True
    start = re.sub(r"[^A-Za-z0-9]", "-", str(main))
    for folder in root.iterdir():
        if folder.name not in folders and (folder.name == start or folder.name.startswith(start + "-")) and folder.is_dir():
            about = begins_in(folder)
            if about:
                folders[folder.name] = about.is_relative_to(main)
    found = {str(path.relative_to(root)): path for name, ours in folders.items() if ours for path in (root / name).glob("**/*.jsonl")}
    return dict(sorted(found.items(), key=lambda item: (not mine(item[0], session), -item[1].stat().st_mtime)))


def mine(name, session):
    own = str(Path(session.parent.name, session.stem))
    return name == own + ".jsonl" or name.startswith(own + os.sep)


def read(book, seen, record, path, until):
    """Go on where the last count stopped in this log. False if the time was up before its end."""
    if path.stat().st_size < record[0]:  # written anew; what was counted already is in `seen`
        record[0] = 0
    with open(path, "rb") as file:
        file.seek(record[0])
        for line in file:
            if not line.endswith(b"\n"):
                break  # this line is still being written
            if time.monotonic() > until:
                return False
            record[0] += len(line)
            if b'"usage"' not in line or b'"assistant"' not in line:
                continue
            try:
                entry = json.loads(line)
                if entry["type"] != "assistant":
                    continue
                message = entry["message"]
                key = hashlib.sha256(str(message["id"]).encode()).hexdigest()[:10]
                count, dollars, saved = price(message["model"], message["usage"])
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            last = record[4]
            if key in seen and key not in last:
                continue  # a copy of a conversation begins with its old answers
            if count and dollars is None:
                book["more"] = True
            before, numbers = last.pop(key, [0, 0, 0]), [count, dollars or 0, saved]  # an answer has several lines; the last one counts
            for i in range(3):
                record[i + 1] += numbers[i] - before[i]
            last[key] = numbers
            if len(last) > 12:
                del last[next(iter(last))]
            seen.add(key)
            day = str(entry.get("timestamp", ""))[:10]
            if day and (not book["since"] or day < book["since"]):
                book["since"] = day
    return True


def count(folder, main, session, seconds=2.5, always=True):
    """Bring the count in `folder` up to date and return what the map shows, or None if it isn't time yet."""
    file = folder / "tokens.json"
    with open(folder / "tokens.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX if always else fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return None  # somebody is counting already
        if not always and file.exists() and 0 <= time.time() - file.stat().st_mtime < PAUSE:
            return None
        try:
            book = json.loads(file.read_text(encoding="utf-8"))
            if set(book) != set(EMPTY) or book["format"] != EMPTY["format"]:
                raise ValueError
        except (OSError, ValueError, TypeError):
            book = json.loads(json.dumps(EMPTY))
        until, seen, done, files = time.monotonic() + seconds, set(book["seen"]), True, book["files"]
        for name, path in logs(book, main, session).items():
            done = read(book, seen, files.setdefault(name, [0, 0, 0, 0, {}]), path, until) and done
        book["seen"] = sorted(seen)
        aside = file.with_name(f".tokens.{os.getpid()}")
        aside.write_text(json.dumps(book, separators=(",", ":")), encoding="utf-8")
        os.replace(aside, file)

    def total(records):
        sums = [sum(record[i] for record in records) for i in (1, 2, 3)]
        return [sums[0], *(round(dollars * PRICES["per_dollar"], 6) for dollars in sums[1:])]
    return {"now": total([r for name, r in files.items() if mine(name, session)]), "all": total(files.values()), "since": book["since"],
            "counting": not done, "more": book["more"], **{name: PRICES[name] for name in ("currency", "per_dollar", "checked")}}
