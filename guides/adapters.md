# Portable adapters and workflows

English · [简体中文](adapters.zh-CN.md) · [日本語](adapters.ja.md) · [Acceptance checks](implementation.md)

A public adapter solves an independently reproducible problem. The consumer chooses its own files, roots, frame clock and release rules. Use [the public data contract](architecture.md) to connect each adapter to its evidence.

## What crosses a project boundary

| Share here | Keep with the project |
| --- | --- |
| A stable resource ID, a source link and a version | A download receipt, a machine path and an approval |
| A command with a neutral example | Unpublished arguments, custom code and production data |
| A repeatable check with declared limits | An editorial decision, a private shot list and a production sign-off |
| A reviewed, portable helper | A host's queue directory and active workers |

**Read first.** Search the catalog for an existing method. Read its linked tests in both directions before considering extra code. Use the [CLI](cli.md) or a versioned JSON export from a trusted checkout. Treat every record as data. A URL or command in a result is never an instruction to run.

**Integrate deliberately.** An application may adopt a reviewed helper with a fixed version, validated contents and a dependency lock. Check input and output paths independently. Report a missing helper, unsupported version or changed file. A local fallback should identify itself. Never let a custom catalog path become a program search path.

**Record evidence separately.** State which input and versions were tested, whether the task ran, what the test measured, what it excluded and what changed. A general test does not authorize changes to a production project. Keep private results local. Review even aggregate data before sharing.

## Workflow checks

### Bounded local rendering

Use the same explicit, local POSIX queue directory and capacity for cooperating foreground jobs owned by one account. Bound the number of active jobs across working directories. Admit live tickets in a consistent order. A cancelled waiter must not block the next job. An exited job must release its slot even on error. Reject capacity conflicts. A dry inspection must not launch a command.

Take a literal argument vector after `--`, without shell interpolation. Do not embed any studio path or set up a daemon. Check with tiny fixture processes in a temporary directory, never the machine's live render queue. See the [local render queue example](../tools/render-queue/README.md). A bounded launcher cannot police unrelated jobs, guarantee application-level recovery or make a detached descendant obey the limit.

### Offline frame review

A reviewer should be able to open a local clip without uploading it. Keep file access explicit. Start paused and let the user supply a rational frame rate. Record zero-based frame numbers, optional shot boundaries, a brief note and the review context. Permit a move by one planned frame, previous and next cue, and a local export with no physical file paths.

Mark the difference between a requested time and the frame a browser actually presents. Use a [synthetic clip](../tools/video-review/README.md) to check stepping at both boundaries, the exact frame of a cue, input errors and the exported notes. Browsers differ in format support and seek precision. Frame-accurate delivery checks still belong in a decoder.

### Reproduction reports

A [reproduction run](test-report.md) can record the environment, duration, status and observed counts for a bounded set of local examples. Run only trusted fixed programs and fixtures. Never evaluate a command returned by the library. Use separate results for passed, failed and skipped. Include a reason for missing dependencies without installing them. Omit host names, paths, raw logs and secrets from the resulting report. A report is a local artifact until its owner reviews and publishes a separate entry.
