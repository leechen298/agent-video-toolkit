[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# Frame review

Open [index.html](index.html) in a browser or copy that single file to another machine. Choose a local video. The clip starts paused. No server, account or install is required. English is the default. Use the language menu or append `?lang=zh` or `?lang=ja`.

## Try a review

From the repository root, use FFmpeg with libvpx-vp9 to make a silent three-second clip. The command refuses to overwrite an existing clip.

```sh
mkdir -p output/review
ffmpeg -nostdin -n -v error -f lavfi -i testsrc2=size=640x360:rate=24000/1001 -frames:v 72 -an -c:v libvpx-vp9 -threads 2 -speed 4 -g 24 -pix_fmt yuv420p output/review/preview.webm
```

1. Open `output/review/preview.webm`. Import the [sample review](../../examples/video-review/review.json). It restores 24000/1001 fps and jumps to the first note at frame 24.
2. Step back to 23. Use the next shot twice to visit 24 and 48. Enter 71 and press Go to check the last frame.
3. Add a note, save it and export JSON. Reopen the same edit and import your file. You should see three notes and three shots. Export replaces no media. Import replaces the current review, so save prior work first.

## Send a time or point

Click the moving clock or focus it and press Enter to copy the displayed frame start. For a location, pause, choose Copy point and click the picture. Paste the time, frame, pixel and dimensions into a note. The origin is the top left at (0,0). The player excludes its own black bars. Encoded bars count as picture. If clipboard access fails, copy the text from the dialog.

At frame 24 of the test clip expect `00:00:01.001`. The clock follows the target frame, even if a seek displays a different frame. Wait for a stable picture and check Presented time. Choosing a point leaves playback paused and your draft untouched. Press Esc to cancel. When sharing, include the edit version separately.

For feedback on a screenshot, first measure the displayed picture rectangle `(left, top, width, height)` excluding player controls and padding. Use screenshot pixels for both the rectangle and the click `(u,v)`. Reject clicks outside the rectangle. Apply the formula below only to a fully visible, centered picture with no crop. W and H are the display dimensions reported by the browser. Source samples can differ for rotated or non-square-pixel video.

```text
x = floor((u - left) * W / width)
y = floor((v - top) * H / height)
```

## Reviewing your own cut

Apply the constant frame rate before adding records. The default is 24 fps. Give the review a short cut identifier. Select an existing note or shot to jump to it. To change a saved entry, remove and re-add it. The page keeps changes in memory until you export. The export omits video, file name and path. Check your own text before sharing.

| Shortcut | Action |
| --- | --- |
| ← / → | Step one frame |
| Shift + ← / → | Previous or next shot start |
| Space | Play or pause away from buttons |
| N / M | Write a note or mark a shot |
| Ctrl or ⌘ + Enter | Save the current entry |

Leave input fields before using playback shortcuts. Frame numbers start at 0. Total frames are estimated from duration and rate. The target is the frame start in seconds. Presented time is the browser-reported media timestamp, or unavailable. The difference measures timing, not display latency. A browser may skip frames or lack codec support. Use a decoder for variable frame rates or exact acceptance checks.

## Review format and checks

The UTF-8 `avt-review/1` file is limited to 2 MiB. It stores context, dimensions, estimated frame count, rational fps, up to 4,096 distinct ascending shot starts and 4,096 notes ordered by frame. Notes store a target and a presented time in seconds, with `null` for missing measurements. Import checks dimensions and estimated count. Matching values cannot establish clip identity. Verify the cut manually.

Python 3.10+ can validate a file without opening media. The first command below prints per-shot counts and timing statistics without returning the note text. Invalid input exits with code 2. The second runs the parser tests.

```sh
python3 -B tools/video-review/review_notes.py examples/video-review/review.json --json
python3 -B examples/video-review/test_review.py -v
```
