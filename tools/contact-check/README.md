# Occlusion and contact probes

English · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

Use Python 3.10+ from the toolkit root. Inspect an opaque overlap, a planned reveal or a support that should stay in contact. The script reads local samples and prints JSON. It never estimates depth from color.

## Try the sample

```sh
python3 -B tools/contact-check/check.py examples/contact-check/probes.csv --depth-epsilon 0.001 --gap-epsilon 0.01
```

At (20,35) frame 1 shows B despite A being closer. A separate gap of −0.03 reports penetration. Frame 2 has a depth tie and a positive gap. Frame 4 still shows B where the opening should be clear. See [the six rows](../../examples/contact-check/probes.csv).

## Prepare a CSV

```csv
frame,x,y,z_a,z_b,visible,expected,gap
0,20,35,1,2,A,A,0
1,20,35,1,2,B,A,-0.03
```

- Use the exact header. Use a unique nonnegative integer frame and pixel tuple per row. Match time, camera, resolution and pixel origin across passes. Avoid filtered edges.
- Render A and B separately. Enter positive linear depths in a common unit, increasing away from the camera. Leave a depth blank outside its mask. In the combined ID pass record A, B, empty, other (third surface) or unknown (ambiguous or translucent). Use unfiltered IDs.
- Optionally specify the planned ID in expected (A, B or empty). For example, follow a moving opening by sampling a new pixel each frame. Leave expected blank to check depth alone.
- Only at intended contacts, record a signed gap along the support normal in world units. Positive means clearance. Negative means penetration. Do not subtract camera depths to estimate this value. Omit gap for deliberate immersion or a missing geometry probe.

## Read the findings

Depths within the absolute depth tolerance, other and unknown produce unresolved. A visible ID inconsistent with the nearer layer yields depth_mismatch. A known ID that differs from the planned one yields unexpected_id. The independent gap tolerance controls floating and penetrating. Both tolerances default to zero. Calibrate each from repeated measurements in its own units.

Exit 0 means processed. Read counts and findings even then. Several flags may share a row. Exit 2 indicates bad input. Check frames and gap_samples for missing coverage. This cannot certify unsampled geometry, motion between samples or transparent occlusion. For water and smoke, compare transmittance and isolated passes at playback speed as well.
