# Plan a render from sparse approvals

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · [CLI](pilot_plan.py) · [Example](example.json) · [Measured results](../../benchmarks/pilot-plan.json)

An editor can keep a handful of approved test frames and render only the gaps. Adjacent frames in a test reel may be far apart in the cut. This planner tells you which frames can play together on the cut timeline, which are isolated and which still need work.

## Run the built-in example

Use Python 3.10+ from the repository root. Only the standard library is needed.

```sh
python3 -B tools/pilot-plan/pilot_plan.py tools/pilot-plan/example.json
python3 -B tools/pilot-plan/pilot_plan.py tools/pilot-plan/example.json --json
python3 -B -m unittest discover -s tests -p test_pilot_plan.py
```

Of 12 frames, 6 are approved. The last two selected frames of alpha join the first two of beta. Only that four-frame window is continuous. Review frames 0 and 11 as stills. Cutting all six together at the nominal frame rate would create two false jumps.

```text
preview [4,8) samples [6406,12813) from alpha[1,3) + beta[0,2)
stills [0,1) samples [0,1602) from alpha[0,1)
stills [11,12) samples [17618,19219) from beta[2,3)
missing [1,4) samples [1602,6406)
missing [8,11) samples [12813,17618)
```

## Write a selection

Copy the example and use the exact keys. Supply a local UTF-8 JSON file up to 4 MiB. All frame and sample indices start at zero. Every interval includes its start and excludes its end.

- Set version to 1. Give the cut an edit ID and the approved render setup a method ID. Repeat both on every reel. Use neutral aliases or digest strings, 1–96 characters, starting with an ASCII letter or digit and followed by ASCII letters, digits, hyphens or underscores.
- Set clip to the absolute destination range, fps to a positive numerator and denominator, and sample_rate to an integer in Hz. Numeric inputs are integers from 0 to 2147483647. Require at least one sample per frame.
- Provide one or more reels. Use a different id for each. Set frames to the full local frame count. Under approved give pairs [destination frame, local frame] in any order. Include at least one approved pair per reel. Include handles in local numbering. Never repeat a destination or reuse a local frame of a reel.

## Read the plan

preview lists consecutive destination runs of at least two frames. Within a run, concatenate the local ranges under pieces in order. A reel switch or local index jump starts a new piece. stills lists isolated selections and missing gives the exact complement in clip. Including unapproved drafts in the selection would hide missing work.

For synchronized audio with a shared zero, compute each boundary from the absolute frame number. Multiply by sample rate and the fps denominator, then divide by the fps numerator. Round once to the nearest sample, with ties going up. At 30000/1001 fps and 48000 Hz, frames [4,8) use 6407 samples. Rounding the samples per frame first would give 6408.

Exit 0 means the plan was computed, including when frames are missing. Exit 1 means invalid input and 2 means CLI syntax error. This tool reads only the selection and writes to stdout. No media or digest verification, scheduling or deletion. Independently confirm the source files, settings, original rate, audio offsets, codec priming and actual playback.

## History

1.0.0 · First release with local frame mapping and sample boundaries.
