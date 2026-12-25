"""Tests use only private temporary fixture directories and short foreground Python jobs."""
import json
import os
from pathlib import Path
import signal
import subprocess
import unittest
from unittest import mock

from demo import demo, fixtures, queue


def invoke(jobs, *args, capacity=None):
    return subprocess.run(jobs.command(*args, capacity=capacity), cwd=jobs.root,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=4)


def snapshot(path):
    return {p.name: (p.lstat().st_ino, p.lstat().st_mtime_ns, p.read_bytes())
            for p in path.iterdir()}


@unittest.skipUnless(os.name == "posix", "Local POSIX locks required")
class QueueTests(unittest.TestCase):
    def test_two_slots_fifo_cancel_conflict_and_exit(self):
        result = demo()
        self.assertEqual(result["waiters_at_peak"], 3)
        self.assertEqual(result["peak"], 2)
        self.assertEqual(result["starts"], ["first", "second", "third", "fourth"])
        self.assertEqual(result["stale_tickets"], 0)

    def test_explicit_command_only(self):
        with fixtures() as jobs:
            result = invoke(jobs)
            self.assertEqual(result.returncode, 0)
            self.assertFalse(json.loads(result.stdout)["initialized"])
            for args in (("run",), ("run", "--"), ("status", "--", "unused"),
                         ("--", "unused"), ("--timeout", "2"), ("run", "unused")):
                self.assertEqual(invoke(jobs, *args).returncode, 2)
            self.assertFalse(jobs.directory.exists())

    def test_inspection_does_not_initialize_or_change_state(self):
        with fixtures() as jobs:
            jobs.directory.mkdir()
            self.assertFalse(jobs.status()["initialized"])
            self.assertEqual(snapshot(jobs.directory), {})
            with queue.slot(jobs.directory, 2):
                before = snapshot(jobs.directory)
                result = invoke(jobs, "status", "--json")
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout), jobs.status())
                self.assertEqual(snapshot(jobs.directory), before)
                self.assertEqual(invoke(jobs, capacity=3).returncode, 1)
                self.assertEqual(snapshot(jobs.directory), before)
            self.assertEqual(jobs.status()["free"], 2)

    def test_slot_context_and_exception_release(self):
        with fixtures() as jobs:
            with self.assertRaisesRegex(RuntimeError, "fixture"):
                with queue.slot(jobs.directory, 2, timeout=0) as first:
                    with queue.slot(jobs.directory, 2, timeout=0) as second:
                        self.assertEqual([first, second], [1, 2])
                        self.assertEqual(jobs.status()["active"], [1, 2])
                        with self.assertRaises(TimeoutError), queue.slot(jobs.directory, 2, timeout=0):
                            self.fail("admitted over capacity")
                        raise RuntimeError("fixture")
            self.assertEqual(jobs.status()["free"], 2)
            self.assertEqual(jobs.status()["waiting"], [])

    def test_literal_argv_and_preserved_pid_and_exit(self):
        with fixtures(1) as jobs:
            arguments = ["--flag", "a b", "*", "$HOME", "--", ";", "", "镜头"]
            jobs.start("job", 23, extra=arguments)
            self.assertEqual(jobs.started("job"), arguments)
            self.assertEqual(jobs.status()["active"], [1])
            jobs.release("job", 23)
            self.assertEqual(jobs.status()["free"], 1)

    def test_launch_errors_release(self):
        with fixtures(1) as jobs:
            for name, code in (("missing-python", 127), ("worker.py", 126)):
                result = invoke(jobs, "run", "--", jobs.root / name)
                self.assertEqual(result.returncode, code)
                self.assertFalse(json.loads(result.stderr)["ok"])
                self.assertEqual(jobs.status()["free"], 1)
            self.assertFalse((jobs.root / "events").exists())

    def test_wait_timeout_no_slot_leak(self):
        with fixtures(1) as jobs, queue.slot(jobs.directory, 1):
            jobs.start("timed-out", timeout=.15)
            self.assertFalse(json.loads(jobs.stopped("timed-out", 124))["ok"])
            self.assertFalse(jobs.entered("timed-out"))
            self.assertEqual(jobs.status()["waiting"], [])
            self.assertEqual(jobs.status()["stale_tickets"], 0)
            self.assertEqual(jobs.status()["active"], [1])

    def test_gate_timeout_before_initialization(self):
        with fixtures() as jobs:
            jobs.directory.mkdir()
            fd = os.open(jobs.directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                queue.fcntl.flock(fd, queue.fcntl.LOCK_EX)
                with self.assertRaises(TimeoutError), queue.slot(jobs.directory, 2, timeout=.08):
                    self.fail("admitted through locked directory")
            finally:
                os.close(fd)
            self.assertEqual(snapshot(jobs.directory), {})

    def test_killed_waiter_is_inert(self):
        with fixtures(1) as jobs:
            jobs.start("first")
            jobs.started("first")
            jobs.start("abrupt")
            jobs.waiting("abrupt")
            jobs.start("next")
            jobs.waiting("abrupt", "next")
            jobs.tasks["abrupt"].kill()
            jobs.stopped("abrupt", -signal.SIGKILL)
            jobs.waiting("next")
            jobs.release("first")
            jobs.started("next")
            jobs.release("next")
            before = snapshot(jobs.directory)
            self.assertEqual(jobs.status()["stale_tickets"], 1)
            self.assertEqual(jobs.status()["free"], 1)
            self.assertEqual(snapshot(jobs.directory), before)

    def test_killed_worker_releases_slot(self):
        with fixtures(1) as jobs:
            jobs.start("active")
            jobs.started("active")
            jobs.start("next")
            jobs.waiting("next")
            jobs.tasks["active"].kill()
            jobs.stopped("active", -signal.SIGKILL)
            jobs.started("next")
            jobs.release("next")
            self.assertEqual(jobs.status()["free"], 1)

    def test_reject_bad_configuration(self):
        with fixtures() as jobs:
            for value in (0, -1, True, 1.5):
                with self.assertRaises(queue.QueueError):
                    queue.status(jobs.directory, value)
            for timeout in (-1, float("nan"), float("inf"), True):
                with self.assertRaises(queue.QueueError), queue.slot(jobs.directory, 2, timeout=timeout):
                    self.fail("invalid timeout")
            for name in (Path("relative"), jobs.root / ".." / "back", jobs.root / "missing" / "queue"):
                with self.assertRaises(queue.QueueError), queue.slot(name, 2):
                    self.fail("invalid path")
            self.assertFalse(jobs.directory.exists())

    def test_foreign_files_permissions_and_owner(self):
        with fixtures() as jobs:
            jobs.directory.mkdir()
            jobs.directory.chmod(0o777)
            with self.assertRaises(queue.QueueError):
                jobs.status()
            jobs.directory.chmod(0o700)
            with mock.patch.object(os, "geteuid", return_value=os.geteuid()+1):
                with self.assertRaises(queue.QueueError):
                    jobs.status()
            keep = jobs.directory / "keep"
            keep.write_bytes(b"file owned by another task")
            before = snapshot(jobs.directory)
            with self.assertRaises(queue.QueueError), queue.slot(jobs.directory, 2):
                self.fail("unexpected queue initialization")
            self.assertEqual(snapshot(jobs.directory), before)

    def test_symlink_in_directory_path(self):
        with fixtures() as jobs:
            real = jobs.root / "real"
            real.mkdir()
            jobs.directory.symlink_to(real, target_is_directory=True)
            for path in (jobs.directory, jobs.directory / "subdir"):
                with self.assertRaises((queue.QueueError, OSError)), queue.slot(path, 2, timeout=0):
                    self.fail("entered through symlink")
            self.assertEqual(snapshot(real), {})

    def test_replaced_waiter_is_never_unlinked(self):
        with fixtures(1) as jobs, queue.slot(jobs.directory, 1):
            jobs.start("pending")
            jobs.waiting("pending")
            ticket = next(jobs.directory.glob("wait.*"))
            replacement = jobs.root / "replacement"
            replacement.touch(mode=0o600)
            expected = replacement.stat()
            os.replace(replacement, ticket)
            message = jobs.stopped("pending", 1)
            self.assertIn("changed", message)
            self.assertFalse(jobs.entered("pending"))
            self.assertTrue(os.path.samestat(ticket.lstat(), expected))
            self.assertEqual(jobs.status()["stale_tickets"], 1)

    def test_unexpected_slot_kind_preserves_target(self):
        for kind in ("symlink", "hardlink", "content", "fifo"):
            with self.subTest(kind=kind), fixtures() as jobs:
                with queue.slot(jobs.directory, 2):
                    pass
                path = next(jobs.directory.glob("slot.*"))
                path.unlink()
                target = jobs.root / "preserve"
                target.touch(mode=0o600)
                if kind == "symlink":
                    path.symlink_to(target)
                elif kind == "hardlink":
                    os.link(target, path)
                elif kind == "content":
                    path.write_bytes(b"keep")
                    path.chmod(0o600)
                else:
                    os.mkfifo(path, 0o600)
                original = path.lstat()
                with self.assertRaises(queue.QueueError), queue.slot(jobs.directory, 2, timeout=0):
                    self.fail("unsafe slot")
                self.assertTrue(os.path.samestat(path.lstat(), original))
                self.assertEqual(target.read_bytes(), b"")
                if kind == "content":
                    self.assertEqual(path.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
