"""Three reproducible counterexamples to using one number for visual approval.

Run with Python 3.10+ from the library root. Only stdout is used.
Each scalar is a synthetic grey level. No transfer function is assumed.
"""

from fractions import Fraction
import json
from statistics import median


def percentile(samples, p):
    """Interpolate exactly at zero-based index (n - 1) * p / 100."""
    ordered = sorted(samples)
    i, r = divmod((len(ordered) - 1) * p, 100)
    if not r:
        return Fraction(ordered[i])
    return ordered[i] + Fraction(r, 100) * (ordered[i + 1] - ordered[i])


def contrast(samples):
    low, high = percentile(samples, 10), percentile(samples, 90)
    # The examples have exact whole or half-unit results, also in binary floats.
    return [float(Fraction(sum(samples), len(samples))), float(low),
            float(high), float(high - low)]


def cases():
    wide = [10, 25, 40, 45, 55, 60, 75, 90]
    narrow = [30, 35, 45, 48, 52, 55, 65, 70]

    # Three fixed masks, left roof, centre building and right roof.
    masks = [range(0, 2), range(2, 5), range(5, 7)]
    reference = [31, 33, 40, 40, 40, 60, 61]
    candidate = [31, 33, 22, 40, 58, 60, 61]
    diffs = [abs(a - b) for a, b in zip(reference, candidate, strict=True)]
    maxima = [max(diffs[i] for i in mask) for mask in masks]

    # Follow a fixed highlight in a static scene. Frames are numbered from 0.
    stable = [80] * 9
    flash = stable.copy()
    flash[5] = 225
    steps = [abs(b - a) for a, b in zip(flash, flash[1:])]
    return {
        "mean_p10_p90_spread": [contrast(wide), contrast(narrow)],
        "max_abs_diff_left_centre_right": maxima,
        "uncovered_changed_indices": [
            i for i, d in enumerate(diffs) if d and i not in masks[0] and i not in masks[2]
        ],
        "highlight_medians": [median(stable), median(flash)],
        "sampled_abs_diff_at_0_4_8": [abs(flash[i] - stable[i]) for i in (0, 4, 8)],
        "highlight_steps": steps,
        "max_highlight_step": max(steps),
    }


def main():
    actual = cases()
    expected = {
        "mean_p10_p90_spread": [[50, 20.5, 79.5, 59], [50, 33.5, 66.5, 33]],
        "max_abs_diff_left_centre_right": [0, 18, 0],
        "uncovered_changed_indices": [2, 4],
        "highlight_medians": [80, 80],
        "sampled_abs_diff_at_0_4_8": [0, 0, 0],
        "highlight_steps": [0, 0, 0, 0, 145, 145, 0, 0],
        "max_highlight_step": 145,
    }
    if actual != expected:
        raise SystemExit(f"Unexpected control results: {actual!r}")
    print(json.dumps({"self_check": "pass", "approval_rules": "fail", **actual}))


if __name__ == "__main__":
    main()
