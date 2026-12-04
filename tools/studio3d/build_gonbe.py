"""Blender（bpy）でごんべぇの3Dモデルを組み立て、assets/3d/gonbe.glb に書き出す。
形は sit_source.png（座りポーズ）を正面に向けて作り直したもの。単位は約1m＝画像1000px。
使い方：python3 tools/studio3d/build_gonbe.py
"""
import math
import os

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "3d", "gonbe.glb")

COL = {  # イラストの色（明るい面の色）。影はスタジオ側で段をつける
    "fur": "#a65a1c", "fur_dark": "#6e3510", "hat": "#4a3627", "hood": "#8f2812",
    "hood_dark": "#6e1e0c", "pants": "#26374a", "nose": "#2e2219", "eye": "#f3dcb2",
    "pupil": "#1e140b", "ink": "#1e140b", "mouth": "#3a1a10",
}


def hex2lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


MATS = {}


def mat(name):
    if name not in MATS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = hex2lin(COL[name])
        b.inputs["Roughness"].default_value = 1.0
        MATS[name] = m
    return MATS[name]


def blob(name, loc, scale, m, rot=(0, 0, 0), sub=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(mat(m))
    bpy.ops.object.shade_smooth()
    if sub:
        o.modifiers.new("sub", "SUBSURF").levels = sub
    return o


def tube(name, a, b, r1, r2, m):
    """a から b へ伸びる、端の丸い筒（腕・脚・しっぽ）"""
    ax, ay, az = a
    bx, by, bz = b
    d = math.dist(a, b)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=r2, depth=d,
                                    location=((ax + bx) / 2, (ay + by) / 2, (az + bz) / 2))
    o = bpy.context.object
    o.name = name
    v = (bx - ax, by - ay, bz - az)
    o.rotation_mode = "QUATERNION"
    from mathutils import Vector
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(v))
    o.data.materials.append(mat(m))
    bpy.ops.object.shade_smooth()
    o.modifiers.new("sub", "SUBSURF").levels = 2
    for p, r in ((a, r1), (b, r2)):  # 端を丸く（細い先は丸めない）
        if r > 0.02:
            blob(name + "_cap", p, (r, r, r), m, sub=1)
    return o


bpy.ops.wm.read_factory_settings(use_empty=True)

# --- 頭（正面＝-Y） ---
blob("head", (0, 0, 0.85), (0.26, 0.24, 0.23), "fur")
blob("cheek", (0, -0.10, 0.76), (0.21, 0.16, 0.13), "fur")
blob("muzzle", (0, -0.22, 0.79), (0.115, 0.13, 0.085), "fur")
blob("nose", (0, -0.345, 0.825), (0.072, 0.048, 0.046), "nose")
blob("mouth", (0, -0.28, 0.715), (0.035, 0.012, 0.008), "mouth", rot=(0, 0, 0), sub=1)
for s in (-1, 1):
    x = 0.098 * s
    k = 'lr'[s > 0]
    blob(f"eye_{k}", (x, -0.19, 0.905), (0.075, 0.045, 0.062), "eye", rot=(0, 0, -10 * s))
    blob(f"pupil_{k}", (x * 0.9, -0.232, 0.888), (0.017, 0.008, 0.017), "pupil", sub=1)
    # まぶた（眠そうな目）：目と同じ形を少し上・手前にずらして上半分をおおう
    blob(f"lid_{k}", (x, -0.193, 0.932), (0.077, 0.046, 0.05), "fur", rot=(0, 0, -10 * s))
    # 眉（しかめた感じ）
    blob(f"brow_{k}", (x * 1.02, -0.226, 0.962), (0.055, 0.01, 0.01), "ink", rot=(0, -12 * s, -10 * s), sub=1)
    # たれ耳（帽子の下から垂れる）
    blob(f"ear_{k}", (0.27 * s, 0.01, 0.80), (0.06, 0.10, 0.16), "fur_dark", rot=(0, -12 * s, 0))

# --- ニット帽 ---
blob("hat", (0, 0.02, 1.0), (0.265, 0.255, 0.20), "hat")
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=0.10, location=(0, 0.01, 0.995))
c = bpy.context.object
c.name = "hat_cuff"
c.scale = (0.278, 0.268, 1)
c.rotation_euler = (math.radians(-8), 0, 0)
c.data.materials.append(mat("hat"))
bpy.ops.object.shade_smooth()
b = c.modifiers.new("bevel", "BEVEL"); b.width = 0.02; b.segments = 4

# --- パーカー ---
blob("body", (0, 0.03, 0.52), (0.33, 0.27, 0.22), "hood")
blob("belly", (0, -0.06, 0.45), (0.30, 0.22, 0.16), "hood")
bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.065, location=(0, 0.02, 0.68))
t = bpy.context.object
t.name = "hood_collar"
t.scale = (1.15, 1.05, 0.9)
t.rotation_euler = (math.radians(-10), 0, 0)
t.data.materials.append(mat("hood"))
bpy.ops.object.shade_smooth()
blob("hood_back", (0, 0.20, 0.66), (0.20, 0.10, 0.12), "hood")
for s in (-1, 1):
    blob(f"arm_{'lr'[s > 0]}", (0.29 * s, -0.04, 0.50), (0.085, 0.11, 0.15), "hood", rot=(0, 18 * s, 0))
    tube(f"string_{'lr'[s > 0]}", (0.06 * s, -0.245, 0.63), (0.065 * s, -0.285, 0.53), 0.01, 0.01, "hood_dark")
blob("pocket", (0, -0.235, 0.43), (0.19, 0.03, 0.07), "hood")

# --- ズボン・足（座って脚を前に出し、すねは下へ） ---
blob("hips", (0, 0.02, 0.32), (0.27, 0.22, 0.11), "pants")
for s in (-1, 1):
    x = 0.13 * s
    tube(f"thigh_{'lr'[s > 0]}", (x, -0.02, 0.32), (x * 1.08, -0.30, 0.30), 0.105, 0.098, "pants")
    tube(f"shin_{'lr'[s > 0]}", (x * 1.08, -0.30, 0.30), (x * 1.1, -0.31, 0.11), 0.092, 0.09, "pants")
    blob(f"foot_{'lr'[s > 0]}", (x * 1.12, -0.37, 0.065), (0.10, 0.135, 0.068), "fur")

# --- しっぽ ---
tube("tail", (-0.12, 0.22, 0.30), (-0.30, 0.40, 0.42), 0.045, 0.012, "fur")

for o in bpy.data.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_apply=True, export_yup=True)
print("書き出し:", OUT, len(bpy.data.objects), "部品")
