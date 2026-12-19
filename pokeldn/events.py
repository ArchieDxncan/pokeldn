"""One JSON line per thing a program driving pokeldn needs to follow, for PKForge (github.com/ArchieDxncan/PKForge),
which runs the launchers as child processes: `[event] {"event": KIND, ...}`. Printed only with POKELDN_EVENTS=1, so
a run's usual output is unchanged.

Kinds: `joined` and `left` (a console took or left its seat; `ip` where known), `offer`, `withdraw` and `confirm`
(the local console, in an online trade; `round` is the online round), `done` (a trade completed; `count`)."""

import json
import os

PREFIX = "[event] "


def enabled() -> bool:
    return os.environ.get("POKELDN_EVENTS") == "1"


def emit(kind: str, /, **fields) -> None:
    if not enabled():
        return
    print(PREFIX + json.dumps({"event": kind, **fields}, ensure_ascii=False), flush=True)


def parse(line: str) -> dict | None:
    """-> the event an `[event]` line carries, or None for any other line."""
    if not line.startswith(PREFIX):
        return None
    try:
        message = json.loads(line[len(PREFIX):])
    except ValueError:
        return None
    return message if isinstance(message, dict) and isinstance(message.get("event"), str) else None
