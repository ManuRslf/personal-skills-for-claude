"""What Claude Code runs at the start of a session, when the user asks something, after every change, and when a task, an agent or
Claude itself is done, in every project.

Most projects have no live map. So after a change this first looks if there is one at all, before it
loads anything big, and stays silent whatever happens.
"""
import os
import sys


def answers_file():
    """Where the answers to "Should I make it live on map ...?" are kept."""
    folder = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(os.environ.get("EXPLAIN_HOME") or os.path.join(folder, "explain"), "answers.json")


def main():
    event = sys.stdin.read()
    if sys.argv[1:] == ["look"] and '"agent_id"' not in event:
        return  # Claude itself only read something
    if '"SessionStart"' not in event:
        with open(answers_file(), encoding="utf-8") as file:
            if '"yes"' not in file.read():
                return
    import live
    live.hook(event)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
