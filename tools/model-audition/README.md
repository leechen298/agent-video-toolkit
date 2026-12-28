# Model audition

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

**1.0.0** · [Blender script](audition.py) · [Tests](../../tests/test_model_audition.py)

Which details survive at the size your audience will see? Render the same model at three distances, then isolate the effects of materials and lighting. Use Blender 5.2.2 LTS with Cycles, its bundled NumPy and the glTF importer. The script runs in a fresh background process and renders on the CPU.

## Try the equipment case

Run from the repository root with `blender` on PATH. The script builds the geometry, materials, ground, lights and camera locally. No model download is needed.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/model-audition/audition.py -- --demo --out case-preview
```

Open `case-preview/report.json` and the nine PNGs. Compare each row at actual pixel size. The default 320×180 render uses four samples without denoising. If noise hides a detail, try more samples in a new directory.

| Framing | Original materials | Neutral gray | Side light |
| --- | --- | --- | --- |
| Far | `far-original.png` | `far-gray.png` | `far-side.png` |
| Medium | `mid-original.png` | `mid-gray.png` | `mid-side.png` |
| Near | `near-original.png` | `near-gray.png` | `near-side.png` |

1. Find the first distance where the handle opening and latches read clearly. Use gray to check contact with the ground, rounded edges and the gap below the grip.
2. Compare side light with the original. The key moves while its power, size and distance stay fixed. Look for a change in highlight width across enamel, steel and rubber.
3. Check `projected_width_px` and `width_fraction` before using the model in a shot. A part visible only in the near view may need a stronger silhouette in a wider shot.

## Try a local GLB

Replace `model.glb` with a trusted regular GLB 2.0 file. Keep [the offline dependency reader](../gltf-inspector/dependencies.py) in its original location. The tool rejects linked input files and any buffer or image URI, including data URIs. Use binary chunks. Run [glTF Inspector](../gltf-inspector/README.md) separately to check format support. Never supply a scene file to this command.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/model-audition/audition.py -- --glb model.glb --out model-preview --width 640 --samples 16 --frames 24
```

| Option | Meaning |
| --- | --- |
| `--demo` or `--glb FILE` | Choose exactly one source. The GLB report includes a SHA-256 digest. |
| `--out DIR` | Required new directory under an existing parent. A failed run may leave partial files. Use a fresh name on retry. |
| `--width N` | 96–3840 pixels in multiples of 16. Height follows 16:9. Default 320. |
| `--samples N` | 1–256 Cycles samples per pixel. Default 4. |
| `--frames N` | 0 by default. Add 2–240 frames of a 30° camera orbit at the medium distance. |

For the second command, play `motion/0000.png` through `motion/0023.png` at 24 fps. Check the edge of a thin part, reflections and texture stability. Compare a higher-sample run before attributing flicker to geometry.

## Interpret the report

- `stills` and `motion` list each file, camera position, key position, framing and render plus save time in seconds. The 50 mm camera aims at the center of the subject bounds. The tool fits the projected vertices against both image axes, so the measured fraction of image width varies by shape.
- `inside_frame` checks projected mesh vertices. Occlusion, transparency, shader displacement and motion blur are excluded. Gray overrides transparent materials too. Check real silhouettes by eye.
- The tool uses frame 1 and its own lighting. Imported lights and cameras are disabled for the preview. Check units if the largest extent falls outside 0.0001–100000 scene units. A ground plane sits just below the lowest vertex.
- `review` separates format, appearance and motion. A successful render provides no approval for materials, rigging, collisions, license terms or use in production. The orbit moves the camera around a static pose. Test the actual action and lens separately.
