"""Highland Drive, a self-contained Blender scene for Agent Video Toolkit.

Run with a new directory, with highland.mp4 next to this script:
blender -b --factory-startup --python-exit-code 1 -P highland.py -- --out MyDrive --color teal
No network, installers or extra Python packages. The preview supplies the soundtrack only.
"""
import argparse
from math import cos, pi, sin
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

COLORS = {"red": "EC3722", "teal": "008A98", "yellow": "FFB417"}
FPS, COUNT = 24, 96
rng = random.Random(339)
rand = rng.uniform
args = argparse.ArgumentParser(description=__doc__)
args.add_argument("--out", required=True, type=Path, help="A new folder")
args.add_argument("--color", choices=COLORS, default="red")
args.add_argument("--still", type=int, choices=range(1, COUNT + 1), metavar="FRAME")
args.add_argument("--audio", type=Path, default=Path(__file__).resolve().with_suffix(".mp4"))
args.add_argument("--ffmpeg", default="ffmpeg")
opt = args.parse_args(sys.argv[sys.argv.index("--") + 1:])
out = opt.out.resolve()
if not opt.still and (not opt.audio.is_file() or not shutil.which(opt.ffmpeg)):
    raise SystemExit("Check the soundtrack file and FFmpeg before rendering.")
out.mkdir(exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 12 if opt.still else 5
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.cycles.seed = 245
scene.cycles.use_adaptive_sampling = False
scene.render.use_persistent_data = True
scene.render.threads_mode, scene.render.threads = "FIXED", 4
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, COUNT
scene.render.resolution_x, scene.render.resolution_y = (1440, 900) if opt.still else (864, 540)
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Open air")
if bpy.app.version < (5, 0, 0):
    scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.50, 0.78, 1.0, 1)
bg.inputs[1].default_value = .80


def mat(label, color, rough=.58, metal=0, glow=0):
    m = bpy.data.materials.new(label)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    node = m.node_tree.nodes.get("Principled BSDF")
    rgb = [((int(color[i:i+2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)]
    m.diffuse_color = (*rgb, 1)
    node.inputs["Base Color"].default_value = m.diffuse_color
    node.inputs["Roughness"].default_value = rough
    node.inputs["Metallic"].default_value = metal
    if glow:
        node.inputs["Emission Color"].default_value = m.diffuse_color
        node.inputs["Emission Strength"].default_value = glow
    return m


def group(name, pos=(0, 0, 0), owner=None):
    ob = bpy.data.objects.new(name, None)
    scene.collection.objects.link(ob)
    ob.location, ob.parent = pos, owner
    return ob


def finish(pos, m, owner, bevel=0):
    ob = bpy.context.object
    ob.name = m.name
    ob.location, ob.parent = pos, owner
    ob.data.materials.append(m)
    if bevel:
        edge = ob.modifiers.new("Soft edge", "BEVEL")
        edge.width, edge.segments, edge.harden_normals = bevel, 4, True
        ob.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return ob


def box(pos, dims, m, edge=0, owner=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    ob.data.transform(Matrix.Diagonal((*dims, 1)))
    return finish(pos, m, owner, edge)


def oval(pos, radii, m, owner=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14)
    ob = finish(pos, m, owner)
    ob.scale = radii
    for face in ob.data.polygons:
        face.use_smooth = True
    return ob


def cone(pos, radius, tip, height, m, owner=None, axis="z", edge=.018, count=32):
    bpy.ops.mesh.primitive_cone_add(vertices=count, radius1=radius, radius2=tip, depth=height)
    ob = finish(pos, m, owner, edge)
    if axis == "y":
        ob.rotation_euler.x = pi / 2
    elif axis == "x":
        ob.rotation_euler.y = pi / 2
    return ob


# The animated car is a hierarchy. Axles stay at tire height even as the coach rocks.
paint = mat("Enamel", COLORS[opt.color], .26, .1)
trim = mat("Vanilla", "FFF0CF", .33)
pane = mat("Deep blue glass", "204055", .15, .42)
metal = mat("Nickel", "D5E2DF", .23, .78)
tire = mat("Rubber", "202431", .68)
lamp = mat("Light", "FFE0A0", .2, 0, 2.0)
leather = mat("Straps", "853D29", .44)
case = mat("Mustard", "FFA521", .47)
bag = mat("Turquoise", "31B7AA", .52)
root = group("Drive")
car = group("Suspension", owner=root)
box((0, 0, .68), (3.31, 1.53, .79), paint, .25, car)
box((-.22, 0, 1.26), (2.56, 1.44, 1.04), trim, .26, car)
box((-.22, 0, 1.34), (2.604, 1.47, .666), pane, .174, car)
box((1.083, 0, 1.348), (.024, .056, .514), trim, .011, car)
box((-.22, 0, 1.68), (2.57, 1.53, .22), trim, .107, car)
for side in (-1, 1):
    for x in (-1.31, -.28, .90):
        box((x, .717*side, 1.36), (.087, .068, .54), trim, .029, car)
    box((-.02, side*.77, .81), (2.95, .035, .038), trim, .014, car)
    # Twin painted peaks on the door.
    for px, pz, angle, length in [(-.36, .61, -.98, .219), (-.252, .64, 1.01, .148),
                                  (-.191, .59, -.96, .17), (-.094, .59, .96, .17)]:
        badge = box((px, side*.77, pz), (length, .014, .044), trim, .006, car)
        badge.rotation_euler.y = angle
    box((.05, side*.785, .945), (.19, .047, .04), metal, .015, car)
    box((.78, side*.785, 1.14), (.058, .22, .047), metal, .014, car)
    box((.78, side*.896, 1.16), (.117, .21, .155), paint, .055, car)
    box((side*1.595, 0, .425), (.21, 1.51, .146), metal, .067, car)
    cone((1.627, .493*side, .78), .178, .178, .105, trim, car, "x")
    oval((1.681, .493*side, .78), (.056, .141, .141), lamp, car)
    box((-.35, side*.535, 1.827), (1.81, .064, .08), metal, .028, car)
for z in (.62, .694, .768):
    box((1.656, 0, z), (.038, .48, .036), pane, .016, car)
for x in (-1.09, .31):
    box((x, 0, 1.844), (.084, 1.163, .06), metal, .022, car)
box((-.40, 0, 2.03), (1.33, .98, .337), case, .09, car)
for x in (-.81, .01):
    box((x, 0, 2.03), (.081, .995, .348), leather, .026, car)
box((-.40, -.516, 2.025), (.25, .069, .068), leather, .03, car)
cone((-.38, .06, 2.333), .145, .145, .944, bag, car, "x", .045)
for x in (-.66, -.09):
    cone((x, .06, 2.333), .15, .15, .05, trim, car, "x", .01)
wheels = []
radius = .372
for x in (-1.035, 1.03):
    for sign in (-1, 1):
        hub = group("Axle", (x, .72*sign, radius), root)
        wheels.append(hub)
        cone((0, 0, 0), radius, radius, .273, tire, hub, "y", .066, 48)
        for r, y, m in [(.255, .131, trim), (.193, .15, paint), (.087, .17, metal)]:
            cone((0, y*sign, 0), r, r, .054, m, hub, "y")
        for i in range(4):
            a = pi*i/2
            cone((.138*cos(a), .18*sign, .138*sin(a)), .026, .026, .019, pane, hub, "y", .005, 12)

# Hand-built landscape with several depths for parallax.
meadow = mat("Meadow", "A5C85F")
road = mat("Asphalt", "5B6878")
sand = mat("Shoulder", "EDC479")
bark = mat("Cedar", "864C2D")
green = [mat("Needles", c) for c in ("116352", "167B63", "219467", "479953", "87B845")]
moss = [mat("Moss", c) for c in ("83B745", "95C959", "488E52", "F1B737")]
box((0, 5, -.155), (96, 50, .2), meadow)
box((0, 0, -.071), (68, 4.84, .087), sand)
box((0, 0, -.041), (68, 4.19, .082), road, .018)
for side in (-1, 1):
    box((0, 1.94*side, .004), (64, .059, .006), trim)
for i in range(-14, 15):
    box((1.75*i, -1.35, .006), (.86, .068, .008), case, .003)
for x in range(-24, 15, 3):
    box((x, 2.425, .30), (.14, .125, .71), trim, .025)
    box((x, 2.425, .49), (.146, .13, .16), paint, .018)
for i in range(38):
    x = i*1.1 - 27
    y = rand(4.1, 10.5)
    gap = abs(x+5) < 5.4
    h = rand(1.18, 2.42) if gap else rand(2.25, 4.1)
    cone((x, y, .28*h), .063*h, .037*h, h*.62, bark, edge=0)
    leaf = rng.choice(green)
    for j in range(3):
        cone((x, y, (.39+j*.192)*h), (.235-j*.038)*h, .024*h, .515*h, leaf, edge=.045)
for i in range(98):
    x, y = rand(-23, 12), rand(2.82, 4.6) if i<70 else rand(-3.96, -3.13)
    size = rand(.134, .562)
    oval((x, y, -.005), (size*1.14, size*.97, size), rng.choice(moss))
for i in range(16):
    x, y = rand(-24, 14), rand(11.2, 18.4)
    oval((x, y, -.86), (rand(4, 7), 4, rand(1.95, 3.18)), rng.choice(green))
snow = mat("Snow", "FFF8EC", .71, 0, .16)
peaks = [mat("Mountain", c, .9, 0, .18) for c in ("688CA5", "6EABB2", "7FB1BA")]
for i in range(9):
    x, y, h = i*6.8-39, rand(21, 28), rand(4.3, 6.9)
    cone((x, y, .44*h), h*.865, .1, 1.12*h, rng.choice(peaks), edge=.29, count=7)
    cone((x, y, .864*h), h*.23+.11, .111, .296*h, snow, edge=.126, count=7)
for i in range(5):
    x, y, z = -35+9*i+rand(-1,1), 24, rand(6.0, 7.3)
    for j in range(4):
        oval((x+1.02*j,y,z), (1.34,1.2,rand(.39,.9)),snow)
sky = mat("Sky", "53B3EF", .76, 0, .24)
box((-12, 42, 7), (200, 1, 80), sky)


def light(name, kind, pos, power, color, size):
    data = bpy.data.lights.new(name, kind)
    data.energy, data.color = power, color
    if kind == "SUN":
        data.angle = size
    else:
        data.shape, data.size = "DISK", size
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()


light("Afternoon", "SUN", (3, -5, 7), 3.49, (1, .788, .541), .14)
light("Sunroof", "AREA", (-2, 3, 7), 730, (1, .78, .47), 5)
light("Bounce", "AREA", (4, -4, 4), 245, (1, .94, .91), 4)
cam = bpy.data.objects.new("Tracking", bpy.data.cameras.new("Tracking"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 47
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = .6
cam.data.dof.focus_object = group("Focus", (0, -.25, .87), root)
for i in range(COUNT):
    t = i/(COUNT-1)
    x = -6.15 + 12.3*t
    root.location.x = x
    root.keyframe_insert("location", frame=i+1)
    car.location.z = .013*sin(8*pi*t)
    car.rotation_euler.y = .008*cos(8*pi*t)
    car.keyframe_insert("location", frame=i+1)
    car.keyframe_insert("rotation_euler", frame=i+1)
    for hub in wheels:
        hub.rotation_euler.y = (x+6.15)/radius
        hub.keyframe_insert("rotation_euler", frame=i+1)
    eye = Vector((x + 6.29 - 3.04*t, -6.91-.78*t, 1.92-.46*sin(pi*t)))
    target = Vector((x+.49-.62*t, 0, 1.26))
    cam.location = eye
    cam.rotation_euler = (target-eye).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=i+1)
    cam.keyframe_insert("rotation_euler", frame=i+1)
scene.render.filepath = "//frames/"
scene.frame_set(opt.still or 1)
if opt.still:
    scene.render.filepath = str(out / "cover.png")
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "highland.blend"), compress=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        scene.render.filepath = str(Path(tmp) / "frame")
        bpy.ops.render.render(animation=True)
        subprocess.run([opt.ffmpeg, "-nostdin", "-n", "-v", "error", "-framerate", str(FPS),
                        "-i", str(Path(tmp) / "frame%04d.png"), "-i", str(opt.audio.resolve()),
                        "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "-1",
                        "-c:v", "libx264", "-threads", "2", "-preset", "slow", "-crf", "23",
                        "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
                        "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
                        "-c:a", "copy", "-movflags", "+faststart", str(out / "highland.mp4")], check=True)
