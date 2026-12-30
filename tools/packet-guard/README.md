# Packet guard for picture revisions

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · [CLI](packet_guard.py) · [Video QC](../video-qc/README.md) · [Offline example](demo.py) · [Measured results](../../benchmarks/packet-guard.json)

After replacing one part of a shot, check whether the untouched video packets and the complete audio survived. Run from the toolkit root with Python 3.10+ and ffprobe on PATH. No pip packages. The demo also needs ffmpeg with libx264, AAC, lavfi and drawbox.

```sh
python3 -B tools/packet-guard/demo.py
python3 -B -m unittest discover -s tests -p test_packet_guard.py
```

The demo creates three temporary 36-frame clips. It checks a middle color change, the same change without permission, a different tone and a declared patch with no changed bytes. It verifies B-picture reordering and negative AAC timestamps. Temporary files are removed on exit.

## Compare two local copies

Replace both filenames. With no patch, every packet is protected. The second command permits changes at display frames 12 through 23. Repeat --patch for additional intervals in ascending order. Merge adjacent intervals first. Always leave at least one frame protected.

```sh
python3 -B tools/packet-guard/packet_guard.py before.mp4 after.mp4 --json
python3 -B tools/packet-guard/packet_guard.py before.mp4 after.mp4 --patch 12:24 --json
```

Use zero-based display order by PTS. The start is included, the stop is excluded. Both boundaries must carry a keyframe flag unless the stop is the end of the file. At least one compressed payload must change in every declared interval. A re-encode may change bytes without changing the visible edit.

Exit 0 indicates a match. Exit 1 means a mismatch or insufficient evidence. Check the first error and preserve the earlier files. Exit 2 indicates a CLI syntax error. JSON reports count all AAC packets including preroll. negative_audio_pts counts packets with negative PTS. Audio error indices start at packet 0, even if that packet plays before the first picture.

## What the result covers

- Use finalized, trusted MOV/MP4 files with one constant-rate H.264 or HEVC track starting at PTS 0 and one AAC track. Require one video packet per frame. Subtitles, extra tracks, variable cadence, missing packet counts and discontinuous decode clocks fall outside this profile.
- The check requires matching selected stream fields, codec configuration hashes, time bases, packet PTS, DTS, duration, flags and reported side data. Only video payload SHA-256 values inside a patch may differ. Even there, changes to B-picture timing or keyframe placement fail.
- Each file has a 30-minute probe timeout. Memory grows with packet count. Close writers before probing. The tool checks file identity, size and timestamps at start and finish. It never writes media.

A keyframe flag alone cannot prove closed prediction dependencies. Check encoder settings, decode both cuts with Video QC, compare decoded frames immediately outside the edit, and play through both joins with sound. Other container metadata, display behavior and artistic continuity need separate review.

## History

1.0.0 · First release with protected frame ranges and AAC packet checks.
