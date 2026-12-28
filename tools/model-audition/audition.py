"""Render a controlled model comparison in a fresh background Blender process."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import runpy
import sys
from time import perf_counter


def options(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="build a small synthetic equipment case")
    source.add_argument("--glb", type=Path, help="trusted local GLB v2 with embedded chunks only")
    parser.add_argument("--out", type=Path, required=True, help="new directory under an existing parent")
    parser.add_argument("--width", type=int, default=320, help="16:9 width, multiple of 16 (96–3840)")
    parser.add_argument("--samples", type=int, default=4, help="Cycles CPU samples (1–256)")
    parser.add_argument("--frames", type=int, default=0, help="optional 30 degree orbit, 2–240 frames at 24 fps")
    args = parser.parse_args(argv)
    if args.width % 16 or not 96 <= args.width <= 3840:
        parser.error("width must be a multiple of 16 in 96–3840")
    if not 1 <= args.samples <= 256 or (args.frames and not 2 <= args.frames <= 240):
        parser.error("expected 1–256 samples and either 0 or 2–240 frames")
    return args


def preflight(path):
    if path.suffix.lower() != ".glb" or path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular local .glb file, not a link")
    # Use the toolkit's offline JSON/chunk reader; no Node packages are needed.
    reader = Path(__file__).resolve().parents[1] / "gltf-inspector/dependencies.py"
    doc = runpy.run_path(str(reader))["check_gltf"](path, {}, embedded_only=True)
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"kind": "glb", "sha256": digest.hexdigest(), "animations": len(doc.get("animations", [])),
            "extensions_used": doc.get("extensionsUsed", [])}


def new_output(path):
    if not path.name or path.name == "..":
        raise ValueError("Expected a new output directory")
    dest = path.parent.resolve(strict=True) / path.name
    dest.mkdir(exist_ok=False)
    return dest


def material(name, color, roughness, metallic=0):
    mat = bpy.data.materials.new(name)
    params = mat.node_tree.nodes.get("Principled BSDF").inputs
    params["Base Color"].default_value = (*color, 1)
    params["Roughness"].default_value = roughness
    params["Metallic"].default_value = metallic
    return mat


def demo():
    """A case with a gasket, recessed handle opening, catch plates and metal rivets."""
    enamel = material("Enamel", (0.78, 0.16, 0.035), 0.29)
    rubber = material("Rubber", (0.024, 0.035, 0.045), 0.65)
    steel = material("Steel", (0.62, 0.68, 0.71), 0.32, 0.9)

    def part(location, size, bevel, mat):
        bpy.ops.mesh.primitive_cube_add(size=1, location=location)
        obj = bpy.context.object
        obj.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.data.materials.append(mat)
        edge = obj.modifiers.new("Rounded edges", "BEVEL")
        edge.width, edge.segments = bevel, 4

    part((0, 0, .36), (2, 1, .72), .075, enamel)
    part((0, 0, .735), (1.98, .98, .05), .014, rubber)
    part((0, 0, .9), (2, 1, .30), .065, enamel)
    for sign in (-1, 1):
        part((sign * .34, 0, 1.16), (.10, .14, .24), .018, steel)
        part((sign * .62, -.51, .73), (.21, .055, .36), .02, steel)
        part((sign * .62, -.55, .74), (.15, .045, .13), .012, rubber)
        for z in (.60, .86):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.022, depth=.016,
                                               rotation=(math.pi/2, 0, 0), location=(sign * .62, -.54, z))
            bpy.context.object.data.materials.append(steel)
    part((0, 0, 1.3), (.81, .19, .13), .05, rubber)


def vertices(scene):
    """World-space vertices of evaluated subject meshes, before adding the ground."""
    graph = bpy.context.evaluated_depsgraph_get()
    parts = []
    for item in scene.objects:
        if item.type != "MESH" or item.hide_render:
            continue
        obj = item.evaluated_get(graph)
        mesh = obj.data
        if not mesh.polygons:
            continue
        xyz = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", xyz.ravel())
        matrix = np.array(obj.matrix_world)
        parts.append(xyz @ matrix[:3, :3].T + matrix[:3, 3])
    if not parts:
        raise ValueError("No renderable mesh faces in this scene")
    points = np.concatenate(parts)
    if not np.isfinite(points).all():
        raise ValueError("Non-finite mesh coordinates")
    return points


def rig(scene, center, span, base):
    scene.world = bpy.data.worlds.new("Soft fill")
    scene.world.color = (.24, .27, .32)
    gray = material("Neutral clay", (.23, .23, .23), .78)
    bpy.ops.mesh.primitive_plane_add(size=100 * span, location=(*center[:2], base - span * .0001))
    bpy.context.object.data.materials.append(gray)
    bpy.ops.object.light_add(type="AREA")
    light = bpy.context.object
    light.data.energy = 130 * span**2
    light.data.size = 1.7 * span
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.lens = 50
    camera.data.sensor_fit = "HORIZONTAL"
    camera.data.sensor_width = 36
    camera.data.clip_start = span * .001
    camera.data.clip_end = span * 140
    return camera, light, gray


def audition(args):
    source = preflight(args.glb) if args.glb else {"kind": "demo"}
    if not bpy.app.background or bpy.data.filepath:
        raise ValueError("Start background Blender without a .blend file")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if args.glb:
        status = bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve(strict=True)), import_scene_extras=False)
        if "FINISHED" not in status:
            raise ValueError("Blender could not import this GLB")
        for obj in scene.objects:
            if obj.type in {"LIGHT", "CAMERA"}:
                obj.hide_render = True
    else:
        demo()
    scene.frame_set(1)
    points = vertices(scene)
    low, high = points.min(axis=0), points.max(axis=0)
    center = Vector((high + low) / 2)
    span = float(max(high - low))
    if not 1e-4 <= span <= 1e5:
        raise ValueError("Check units: largest mesh extent must be within 0.0001–100000 scene units")
    points = (points - center) / span
    radius = float(np.linalg.norm(points, axis=1).max())
    camera, key, gray = rig(scene, center, span, float(low[2]))
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width * 9 // 16
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    out = new_output(args.out)
    report = {
        "version": 1, "source": source, "blender": bpy.app.version_string,
        "engine": "Cycles CPU", "samples": args.samples, "view_transform": scene.view_settings.view_transform,
        "width": args.width, "height": scene.render.resolution_y, "fps": scene.render.fps,
        "denoising": scene.cycles.use_denoising, "exposure": scene.view_settings.exposure,
        "key_size": key.data.size, "key_power": key.data.energy,
        "subject_bounds": [low.tolist(), high.tolist()], "camera_target": list(center),
        "lens_mm": camera.data.lens, "sensor_width_mm": camera.data.sensor_width,
        "stills": [], "motion": [],
        "review": {"format": "not_validated" if args.glb else "not_applicable",
                   "appearance": "manual_review", "motion": "manual_review" if args.frames else "not_rendered"},
        "limits": [
            "The Blender import is not a format or licensing check. Inspect unsupported materials separately.",
            "Projection covers mesh vertices, ignoring opacity, occlusion, shader displacement and motion blur.",
            "Frame 1 only. Motion orbits a static subject. No rig, action, collision or production approval.",
        ],
    }

    def view(degrees):
        az = math.radians(degrees)
        direction = Vector((math.sin(az), -math.cos(az), .38)).normalized()
        rotation = (-direction).to_track_quat("-Z", "Y")
        camera.rotation_euler = rotation.to_euler()
        x, y, z = (points @ np.array(rotation.to_matrix())).T
        # Local +Z points toward the camera. Frame spans are in image-width/height units.
        scale = camera.data.lens / camera.data.sensor_width
        return direction, x * scale, y * scale * (16 / 9), z

    def render(name, framing, variant, angle, coords, distance):
        direction, x, y, z = coords
        camera.location = center + direction * (distance * span)
        light_dir = Vector((-1, -.08, .27) if variant == "side" else (-.7, -1, 1.55)).normalized()
        key.location = center + light_dir * (2.6 * span)
        key.rotation_euler = (-light_dir).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.material_override = gray if variant == "gray" else None
        depth = distance - z
        if depth.min() <= 0:
            raise ValueError("Subject extends behind the camera")
        u, v = x / depth, y / depth
        width = float(np.ptp(u))
        start = perf_counter()
        if "FINISHED" not in bpy.ops.render.render():
            raise RuntimeError(f"Render interrupted at {name}")
        result = next(image for image in bpy.data.images if image.type == "RENDER_RESULT")
        result.save_render(filepath=str(out / name), scene=scene)
        return {"file": name, "framing": framing, "variant": variant,
                "camera": {"location": list(camera.location), "azimuth_deg": angle,
                           "distance": float(distance * span)},
                "key_location": list(key.location), "seconds": round(perf_counter() - start, 4),
                "projected_width_px": round(width * args.width, 3), "width_fraction": round(width, 6),
                "projected_height_px": round(float(np.ptp(v)) * report["height"], 3),
                "inside_frame": bool(max(abs(u).max(), abs(v).max()) <= .5)}

    angle = 32
    coords = view(angle)
    _, x, y, z = coords
    # Solve |projected position| <= half the target fraction on both axes.
    for framing, fraction in (("far", .22), ("mid", .53), ("near", .86)):
        # Keep even nearly end-on meshes in front of the orbiting camera.
        distance = max(radius + .01, float(np.max(z + 2 * np.maximum(abs(x), abs(y)) / fraction)))
        if framing == "mid":
            mid = distance
        for variant in ("original", "gray", "side"):
            name = f"{framing}-{variant}.png"
            report["stills"].append(render(name, framing, variant, angle, coords, distance))
    if args.frames:
        (out / "motion").mkdir()
        for n in range(args.frames):
            degrees = angle - 15 + 30 * n / (args.frames - 1)
            report["motion"].append(render(f"motion/{n:04d}.png", "mid", "original", degrees, view(degrees), mid))
    with (out / "report.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    import bpy
    import numpy as np
    from mathutils import Vector

    audition(options(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
