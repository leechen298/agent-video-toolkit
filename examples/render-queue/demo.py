"""Exercise a private two-slot queue with short Python fixtures in separate directories."""
from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

TOOL = Path(__file__).resolve().parents[2] / "tools/render-queue"
sys.path.insert(0, str(TOOL))
import render_queue as queue

# Each fixture blocks only until the parent creates its own release marker, or eight seconds.
WORKER = """
import json
import os
from pathlib import Path
import sys
import time

def event(kind):
    with Path("../events").open("a", encoding="utf-8") as events:
        events.write(kind + " " + Path.cwd().name + "\\n")

event("start")
Path("entry.json").write_text(json.dumps([os.getpid(), sys.argv[2:]]), encoding="utf-8")
Path("ready").touch()
limit = time.monotonic() + 8
while not Path("release").exists():
    if time.monotonic() >= limit:
        event("timeout")
        sys.exit(99)
    time.sleep(0.01)
event("end")
sys.exit(int(sys.argv[1]))
"""


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def wait_for(condition):
    limit = time.monotonic() + 4
    while not condition():
        if time.monotonic() > limit:
            raise RuntimeError("Timed out waiting for a temporary test fixture")
        time.sleep(0.01)


class Jobs:
    def __init__(self, root, capacity):
        self.root = root
        self.directory = root / "queue"
        self.capacity = capacity
        self.tasks = {}
        (root / "worker.py").write_text(WORKER, encoding="utf-8")

    def command(self, *args, capacity=None):
        return [sys.executable, "-B", TOOL / "render_queue.py", "--queue", self.directory,
                "--capacity", str(self.capacity if capacity is None else capacity), *args]

    def status(self):
        return queue.status(self.directory, self.capacity)

    def start(self, name, code=0, *, extra=(), capacity=None, timeout=6):
        where = self.root / name
        where.mkdir()
        args = self.command("run", "--timeout", str(timeout), "--", sys.executable, "-B",
                            "../worker.py", str(code), *extra, capacity=capacity)
        child = subprocess.Popen(args, cwd=where, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.tasks[name] = child
        return child

    def entered(self, name):
        return (self.root / name / "ready").exists()

    def started(self, name):
        wait_for(lambda: self.entered(name))
        pid, args = json.loads((self.root / name / "entry.json").read_text(encoding="utf-8"))
        require(pid == self.tasks[name].pid, "The launched command changed PID")
        return args

    def waiting(self, *names):
        expected = [self.tasks[name].pid for name in names]
        wait_for(lambda: [x["pid"] for x in self.status()["waiting"]] == expected)

    def stopped(self, name, expected=0):
        proc = self.tasks[name]
        _, err = proc.communicate(timeout=4)
        require(proc.returncode == expected, f"Unexpected exit for {name}: {proc.returncode}")
        return err

    def release(self, name, expected=0):
        (self.root / name / "release").touch()
        self.stopped(name, expected)

    def close(self):
        for proc in self.tasks.values():
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.communicate(timeout=1)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate(timeout=1)


@contextmanager
def fixtures(capacity=2):
    with TemporaryDirectory() as td:
        jobs = Jobs(Path(td).resolve(), capacity)
        try:
            yield jobs
        finally:
            jobs.close()


def demo():
    with fixtures() as jobs:
        require(not jobs.status()["initialized"] and not jobs.directory.exists(), "Status wrote an entry")
        for name, code in (("first", 0), ("second", 7)):
            jobs.start(name, code)
            jobs.started(name)
        pending = []
        for name in ("cancel", "third", "fourth"):
            jobs.start(name)
            pending.append(name)
            jobs.waiting(*pending)
        full = jobs.status()
        require(len(full["active"]) == 2 and full["free"] == 0, "Unexpected slot count")

        jobs.start("conflict", capacity=3)
        message = jobs.stopped("conflict", 1)
        require("Capacity conflict" in message and not jobs.entered("conflict"), "Conflict started a task")
        jobs.tasks["cancel"].terminate()
        jobs.stopped("cancel", 143)
        jobs.waiting("third", "fourth")
        require(not jobs.entered("cancel"), "Cancelled ticket was admitted")

        jobs.release("second", expected=7)
        jobs.started("third")
        jobs.waiting("fourth")
        jobs.release("third")
        jobs.started("fourth")
        jobs.release("fourth")
        jobs.release("first")

        current, peak, starts = set(), 0, []
        for line in (jobs.root / "events").read_text(encoding="utf-8").splitlines():
            kind, name = line.split()
            if kind == "start":
                current.add(name)
                starts.append(name)
                peak = max(peak, len(current))
            else:
                require(kind == "end", "Task ended unexpectedly")
                current.remove(name)
        require(starts == ["first", "second", "third", "fourth"], "Unexpected admission order")
        done = jobs.status()
        require(peak == 2 and not current and not done["waiting"] and done["free"] == 2
                and not done["stale_tickets"], "Queue did not release all slots")
        return {"ok": True, "capacity": 2, "peak": peak, "starts": starts, "waiters_at_peak": len(full["waiting"]),
                "cancelled_before_start": True, "conflict_rejected": True, "failure_exit": 7,
                "free_after": done["free"], "stale_tickets": done["stale_tickets"]}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
