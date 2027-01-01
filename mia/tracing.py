"""Small structured journal. Write only allowlisted operation metadata."""
from collections import deque
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import fcntl
import json
import os
import re
import secrets
import sys
import time

TRACE = ContextVar("trace", default=None)
LIMIT = 2 * 1024 * 1024
KEEP = 4
LEVELS = ("debug", "info", "warning", "error")
FIELDS = {"node", "role", "issue", "count", "target", "code", "error", "ms", "run", "tool", "step"}
_warned = False


def folder():
    from .config import HOME
    return HOME / "logs"


def log_path(i=0):
    return folder() / ("factory.jsonl" + (f".{i}" if i else ""))


def write(line):
    root = folder()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(root / ".lock", flags, 0o600), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if log_path().exists() and log_path().stat().st_size + len(line) > LIMIT:
            for i in reversed(range(KEEP)):
                if log_path(i).exists():
                    log_path(i).replace(log_path(i + 1))
        with os.fdopen(os.open(log_path(), flags, 0o600), "a", encoding="utf-8") as file:
            file.write(line)


def show(row):
    rest = " ".join(f"{k}={v}" for k, v in row.items() if k in FIELDS)
    return f"{row['ts']}  {row['level'].upper():7} {row['trace']}  {row['event']}  {rest}".rstrip()


def emit(event, level="info", **fields):
    global _warned
    state = TRACE.get()
    if not state:
        return
    identity, verbose = state
    if level == "debug" and not verbose:
        return
    row = dict(ts=datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
               trace=identity, level=level, event=event)
    for k, value in fields.items():
        if k in FIELDS and (type(value) is int or re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", str(value))):
            row[k] = value
    if verbose:
        print(show(row), file=sys.stderr)
    try:
        write(json.dumps(row, separators=(",", ":")) + "\n")
    except OSError:
        if not _warned:
            print("MIA: log locale non scrivibile. Verifica spazio e permessi.", file=sys.stderr)
            _warned = True


@contextmanager
def operation(name, verbose=False, **fields):
    mark = TRACE.set((secrets.token_hex(8), verbose))
    try:
        with span(name, **fields):
            yield
    finally:
        TRACE.reset(mark)


@contextmanager
def span(name, **fields):
    start = time.monotonic()
    emit(name + ".start", **fields)
    try:
        yield
    except BaseException as exc:
        emit(name + ".failed", "error", error=type(exc).__name__,
             ms=int((time.monotonic() - start) * 1000), **fields)
        raise
    else:
        emit(name + ".ok", ms=int((time.monotonic() - start) * 1000), **fields)


def rows(stream, level="debug", trace_id=None):
    for line in stream:
        try:
            row = json.loads(line)
            if trace_id and row["trace"] != trace_id:
                continue
            if LEVELS.index(row["level"]) >= LEVELS.index(level):
                show(row)
                yield row
        except (ValueError, KeyError, TypeError, AttributeError):
            continue


def tail(limit, level, trace_id, follow):
    recent = deque(maxlen=limit)
    current = None
    for i in reversed(range(KEEP + 1)):
        try:
            with log_path(i).open(encoding="utf-8", errors="replace") as stream:
                recent.extend(rows(stream, level, trace_id))
                if not i:
                    current = os.fstat(stream.fileno()).st_ino, stream.tell()
        except FileNotFoundError:
            continue
    yield from recent
    while follow:
        time.sleep(0.5)
        try:
            with log_path().open(encoding="utf-8", errors="replace") as stream:
                stat = os.fstat(stream.fileno())
                if current and current[0] == stat.st_ino and current[1] <= stat.st_size:
                    stream.seek(current[1])
                yield from rows(stream, level, trace_id)
                current = stat.st_ino, stream.tell()
        except FileNotFoundError:
            continue
