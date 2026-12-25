#!/usr/bin/env python3
"""A foreground, FIFO queue for cooperating jobs on one local POSIX filesystem."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import re
import secrets
import signal
import stat
import sys
import time

try:
    import fcntl
except ImportError:
    fcntl = None

VERSION = "1.0.0"
MARKER = re.compile(r"avt-queue-v1\.([1-9][0-9]*)\.([0-9a-f]{24})")
POLL = 0.04


class QueueError(ValueError):
    """A queue configuration, ownership or state error."""


class LaunchError(QueueError):
    def __init__(self, cause):
        self.code = 127 if isinstance(cause, FileNotFoundError) else 126
        super().__init__("Program not found" if self.code == 127 else "Program cannot execute")


def _require(ok, reason):
    if not ok:
        raise QueueError(reason)


@contextmanager
def _directory(path, *, create):
    """Use a directory fd for every operation, never a default or a resolved symlink."""
    _require(fcntl is not None and os.open in os.supports_dir_fd
             and hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW"),
             "POSIX directory descriptors and advisory locks are required")
    path = Path(path)
    _require(path.is_absolute() and len(path.parts) > 1 and ".." not in path.parts,
             "Use an absolute, dedicated local directory without parent references")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor, flags)
    try:
        for i, part in enumerate(path.parts[1:], 1):
            try:
                next_fd = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    yield None
                    return
                _require(i == len(path.parts) - 1, "Create the queue parent directory first")
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
                next_fd = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        info = os.fstat(fd)
        _require(info.st_uid == os.geteuid() and not info.st_mode & 0o022,
                 "Queue must belong to this account and deny group and other writes")
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _gate(fd, deadline=None):
    # Serializing observations too prevents readers' transient test locks racing admissions.
    while True:
        try:
            flags = fcntl.LOCK_EX | (fcntl.LOCK_NB if deadline is not None else 0)
            fcntl.flock(fd, flags)
            break
        except BlockingIOError:
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("Queue wait timed out")
            time.sleep(POLL if deadline is None else min(POLL, max(0, deadline - time.monotonic())))
    try:
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)


def _verify_file(fd, name, handle=None):
    item = os.stat(name, dir_fd=fd, follow_symlinks=False)
    _require(stat.S_ISREG(item.st_mode) and item.st_nlink == 1 and item.st_uid == os.geteuid()
             and item.st_size == 0 and not item.st_mode & 0o077,
             "Unsafe queue entry. Expected a private, empty, single-link file")
    if handle is not None:
        _require(os.path.samestat(item, os.fstat(handle)), "Queue file changed while in use")


def _open(fd, name, *, create=False):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    if create:
        flags |= os.O_CREAT | os.O_EXCL
    else:
        _verify_file(fd, name)
    handle = os.open(name, flags, 0o600, dir_fd=fd)
    try:
        _verify_file(fd, name, handle)
        return handle
    except BaseException:
        os.close(handle)
        raise


def _locked(fd, name, *, create=False):
    handle = _open(fd, name, create=create)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(handle)
        return None
    except BaseException:
        os.close(handle)
        raise
    return handle


def _busy(fd, name):
    probe = _locked(fd, name)
    if probe is None:
        return True
    os.close(probe)
    return False


def _empty(capacity):
    return {"ok": True, "initialized": False, "capacity": capacity, "free": capacity,
            "active": [], "waiting": [], "stale_tickets": 0}


def _snapshot(fd, capacity, *, initialize=False):
    """Called with exclusive directory lock. Stale tickets are observed, never reaped."""
    names = sorted(os.listdir(fd))
    if not names:
        if not initialize:
            return None, _empty(capacity), 0
        name = f"avt-queue-v1.{capacity}.{secrets.token_hex(12)}"
        os.close(_open(fd, name, create=True))
        names.append(name)
    markers = [name for name in names if MARKER.fullmatch(name)]
    _require(len(markers) == 1, "Use an empty dedicated directory or an existing v1 queue")
    name = markers[0]
    os.close(_open(fd, name))
    configured, identity = MARKER.fullmatch(name).groups()
    _require(configured == str(capacity), f"Capacity conflict. Queue uses {configured} slots")
    report = _empty(capacity)
    report["initialized"] = True
    last = 0
    for entry in names:
        if entry == name:
            continue
        slot = re.fullmatch(rf"slot\.{identity}\.([1-9][0-9]*)", entry)
        ticket = re.fullmatch(rf"wait\.{identity}\.([1-9][0-9]*)\.([1-9][0-9]*)", entry)
        if slot:
            number = int(slot[1])
            _require(number <= capacity, "Slot exceeds configured capacity")
            if _busy(fd, entry):
                report["active"].append(number)
        elif ticket:
            serial, pid = map(int, ticket.groups())
            last = max(last, serial)
            if _busy(fd, entry):
                report["waiting"].append({"serial": serial, "pid": pid})
            else:
                report["stale_tickets"] += 1
        else:
            raise QueueError("Unrecognized file in queue directory. No cleanup performed")
    report["active"].sort()
    report["waiting"].sort(key=lambda entry: entry["serial"])
    report["free"] -= len(report["active"])
    return identity, report, last


def _capacity(capacity):
    _require(type(capacity) is int and capacity > 0, "Capacity must be a positive integer")


def status(directory, capacity):
    """Take a read-only snapshot. A missing directory stays missing."""
    _capacity(capacity)
    with _directory(directory, create=False) as fd:
        if fd is None:
            return _empty(capacity)
        with _gate(fd):
            return _snapshot(fd, capacity)[1]


def _remove_own_ticket(fd, ticket):
    name, handle, _ = ticket
    try:
        _verify_file(fd, name, handle)
        os.unlink(name, dir_fd=fd)
    finally:
        os.close(handle)


@contextmanager
def slot(directory, capacity, *, timeout=None):
    """Wait for one slot. Hold it until the context exits. Yields a one-based slot number."""
    with _lease(directory, capacity, timeout) as (number, _):
        yield number


@contextmanager
def _lease(directory, capacity, timeout):
    _capacity(capacity)
    _require(timeout is None or (type(timeout) in (int, float) and math.isfinite(timeout)
                                  and timeout >= 0), "Timeout must be finite and nonnegative")
    deadline = None if timeout is None else time.monotonic() + timeout
    holder, ticket = None, None
    try:
        with _directory(directory, create=True) as fd:
            try:
                while holder is None:
                    with _gate(fd, deadline):
                        if ticket is not None and deadline is not None and time.monotonic() >= deadline:
                            raise TimeoutError("Queue wait timed out")
                        identity, view, last = _snapshot(fd, capacity, initialize=True)
                        waiting = view["waiting"]
                        if ticket is not None:
                            _verify_file(fd, ticket[0], ticket[1])
                            _require(ticket[2] in waiting, "Lost ownership of the current ticket")
                        head = not waiting or (ticket is not None and waiting[0] == ticket[2])
                        if head and view["free"]:
                            busy = set(view["active"])
                            number = next(i for i in range(1, capacity+1) if i not in busy)
                            name = f"slot.{identity}.{number}"
                            try:
                                holder = _locked(fd, name)
                            except FileNotFoundError:
                                holder = _locked(fd, name, create=True)
                            _require(holder is not None, "Slot changed during admission")
                            break
                        if deadline is not None and time.monotonic() >= deadline:
                            raise TimeoutError("Queue wait timed out")
                        if ticket is None:
                            mine = {"serial": last + 1, "pid": os.getpid()}
                            name = f"wait.{identity}.{mine['serial']}.{mine['pid']}"
                            handle = _locked(fd, name, create=True)
                            _require(handle is not None, "New ticket could not be locked")
                            ticket = (name, handle, mine)
                    delay = POLL if deadline is None else max(0, min(POLL, deadline-time.monotonic()))
                    time.sleep(delay)
            finally:
                if ticket is not None:
                    with _gate(fd):
                        _remove_own_ticket(fd, ticket)
        yield number, holder
    finally:
        if holder is not None:
            os.close(holder)


def exec_command(directory, capacity, argv, *, timeout=None):
    """On admission replace this process with an explicit, literal foreground command."""
    _require(isinstance(argv, (list, tuple)) and argv
             and all(isinstance(x, str) and "\x00" not in x for x in argv)
             and argv[0], "Expected a non-empty argument vector")
    with _lease(directory, capacity, timeout) as (_, holder):
        # Retain the same PID and exit code. Kernel closes this lock when the job exits.
        os.set_inheritable(holder, True)
        try:
            os.execvp(argv[0], list(argv))
        except OSError as exc:
            raise LaunchError(exc) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("action", choices=("status", "run"), nargs="?", default="status")
    parser.add_argument("--queue", type=Path, required=True, help="Absolute private queue directory")
    parser.add_argument("--capacity", required=True, type=int, help="Shared positive slot count")
    parser.add_argument("--timeout", type=float, help="Seconds to wait for admission")
    parser.add_argument("--json", action="store_true", help="Compact status or error JSON")
    argv = sys.argv[1:]
    split = argv.index("--") if "--" in argv else len(argv)
    opts = parser.parse_args(argv[:split])
    command = argv[split+1:]
    if opts.action == "status" and (split != len(argv) or opts.timeout is not None):
        parser.error("The status action accepts no command or wait timeout")
    if opts.action == "run" and not command:
        parser.error("Use run -- PROGRAM ARG ...")
    code = 1
    try:
        if opts.action == "status":
            result = status(opts.queue, opts.capacity)
            print(json.dumps(result, sort_keys=True, indent=None if opts.json else 2))
            return 0

        # Use normal unwinding to drop a queued ticket on a graceful termination.
        def terminate(signum, frame):
            raise SystemExit(128 + signum)

        signal.signal(signal.SIGTERM, terminate)
        exec_command(opts.queue, opts.capacity, command, timeout=opts.timeout)
    except TimeoutError:
        code, reason = 124, "Queue wait timed out"
    except KeyboardInterrupt:
        code, reason = 130, "Cancelled while waiting"
    except LaunchError as exc:
        code, reason = exc.code, str(exc)
    except QueueError as exc:
        reason = str(exc)
    except OSError:
        reason = "Cannot use queue directory or file. Check ownership, links and permissions"
    print(json.dumps({"ok": False, "error": reason}), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
