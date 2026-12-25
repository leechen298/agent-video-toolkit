# Local render queue

English · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · Python 3.9+ standard library · POSIX directory descriptors, no-follow opens and local advisory locks. Tested on macOS with Python 3.14.7.

Use one queue to share a fixed number of foreground jobs across working directories. Run the example from the repository root first. It creates a temporary queue and short Python processes, reports the order of admission, then removes its own fixtures.

```sh
python3 -B examples/render-queue/demo.py
python3 -B examples/render-queue/test_queue.py -v
```

## Inspect and run

Pick a **dedicated** physical directory under a trusted, existing parent. Share its absolute path and capacity with every client. The first run creates the last directory if needed and fixes the capacity. Inspection leaves a missing directory untouched. The third command illustrates a job. Replace the placeholder with your own reviewed foreground command.

```sh
queue="$(pwd -P)/.local-jobs"
python3 -B tools/render-queue/render_queue.py --queue "$queue" --capacity 2 status --json
python3 -B tools/render-queue/render_queue.py --queue "$queue" --capacity 2 run --timeout 60 -- python3 -B my_job.py "Part A"
```

- `status` is the default. It accepts neither a command nor `--timeout`. Add `--json` for compact JSON. `active` lists occupied slots, `waiting` lists live tickets in serial order, and `stale_tickets` counts unlocked remnants. `free` reports the current number of free slots without reserving one.
- `run -- PROGRAM ARG ...` passes the argument vector directly. Quote arguments in your calling shell. Use trusted programs. The executable replaces the launcher, retaining its PID, working directory and standard streams.
- `--timeout` sets a finite, nonnegative wait in seconds for admission. Use 0 for an immediate attempt or omit the flag to wait indefinitely. It does not limit the job’s runtime. Cancel your own waiting process with Ctrl+C or SIGTERM. Once admitted, the program handles signals.
- Both `status` and `run` require `--queue` and a positive integer `--capacity`. To change capacity, drain the old queue and coordinate a switch to a new directory. Keep all queue files intact while clients use them.

| Exit | Meaning |
| --- | --- |
| 0 | Status read or command succeeded |
| 1 / 2 | Invalid queue or state / usage error |
| 124 | Admission timed out |
| 126 / 127 | Cannot execute / program missing |
| 130 / 143 | Interrupted / terminated while waiting |

After admission the program supplies its own exit code, which can overlap with these codes. Queue state and launch errors use JSON on standard error. Argument parse errors use the normal Python usage message.

## Python API

Add this reviewed tool directory to the module search path of your calling program. The example assumes the current directory is the repository root. Keep the context open until all foreground work finishes.

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd() / "tools/render-queue"))
from render_queue import slot, status

directory = Path.cwd() / ".local-jobs"
print(status(directory, 2))
with slot(directory, 2, timeout=10) as number:
    print("Working in slot", number)
```

`status(directory, capacity)` returns a dictionary. `slot(directory, capacity, *, timeout=None)` yields a one-based slot number, released on normal return or exception. `exec_command(directory, capacity, argv, *, timeout=None)` **replaces the calling process** on success. Handle `QueueError`, `TimeoutError` and operating system errors. Use one foreground process per job.

## Boundaries

One trusted user on a local filesystem. The directory must belong to the account and deny group and other writes. An existing directory must be empty or a compatible queue. The tool rejects path symlinks, unknown entries and control files that are linked, nonempty, not private or owned by another user. It stores empty marker, slot and ticket files. A waiter removes only its own ticket after an identity check. An abrupt kill may leave an unlocked ticket. It stays visible and cannot block the next job.

Ticket order starts at registration under the directory lock. Application startup order can differ when multiple slots free together. Each launched process must keep its inherited lock descriptor open until exit. Early descriptor closure can release a slot too soon. Descendants that inherit the descriptor can prolong a lease. No daemon, renderer detection, retry logic, protection against a hostile same-account process, network filesystem support or enforcement for unrelated programs. Do not rename, replace or edit the queue while in use.
