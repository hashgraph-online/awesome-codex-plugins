"""Inside Blender: blender -b scene.blend --python-exit-code 1 -P shot_probe.py -- Object 1 24 48
Project evaluated object bounds at the supplied frames. Does not save or render the scene.
"""
import json
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def inspect(scene, obj, frame):
    scene.frame_set(frame)
    deps = bpy.context.evaluated_depsgraph_get()
    subject = obj.evaluated_get(deps)
    if not scene.camera:
        raise ValueError("No active camera")
    camera = scene.camera.evaluated_get(deps)
    if camera.data.type not in {"PERSP", "ORTHO"}:
        raise ValueError("Use a perspective or orthographic camera")
    if not subject.bound_box or all(tuple(p) == (-1, -1, -1) for p in subject.bound_box):
        raise ValueError("Object has no spatial bounds")
    points = [world_to_camera_view(scene, camera, subject.matrix_world @ Vector(p))
              for p in subject.bound_box]
    x, y, depth = zip(*points)
    edges = [min(x), min(y), max(x), max(y)]
    flags = []
    if subject.hide_render:
        flags.append("hidden")
    if min(depth) < camera.data.clip_start or max(depth) > camera.data.clip_end:
        flags.append("depth clipping")
    if max(x) < 0 or max(y) < 0 or min(x) > 1 or min(y) > 1:
        flags.append("outside frame")
    elif min(x) < 0 or min(y) < 0 or max(x) > 1 or max(y) > 1:
        flags.append("edge crop")
    return {"frame": frame, "camera": camera.name, "subject": obj.name,
            "bounds_xyxy": [round(v, 4) for v in edges],
            "height_fraction": round(max(y) - min(y), 4), "flags": flags}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) < 2:
        raise ValueError("Supply -- object-name frame [frame ...]")
    scene = bpy.context.scene
    current, sub = scene.frame_current, scene.frame_subframe
    try:
        for frame in args[1:]:
            print("SHOT", json.dumps(inspect(scene, scene.objects[args[0]], int(frame)), ensure_ascii=False))
    finally:
        scene.frame_set(current, subframe=sub)


if __name__ == "__main__":
    main()
