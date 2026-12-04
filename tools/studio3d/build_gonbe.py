"""Blender（bpy）でごんべぇの3Dモデルを組み立て、assets/3d/gonbe.glb に書き出す（v2）。
v2：部品をつないで1つのなめらかな体にする（ボクセルで溶かしてならす）。
    イラストの描き線（帽子の編み目・ポケット・足の指・口）を、表面にそった細い線として足す。
形は sit_source.png（座りポーズ）を正面に向けて作り直したもの。正面＝-Y、単位は約1m＝画像1000px。
使い方：python3 tools/studio3d/build_gonbe.py
"""
import math
import os

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "3d", "gonbe.glb")

COL = {
    "fur": "#a65a1c", "fur_dark": "#6a3311", "hat": "#4a3627", "hood": "#8f2812",
    "hood_dark": "#5e180a", "pants": "#26374a", "nose": "#2e2219", "eye": "#f3dcb2",
    "pupil": "#1e140b", "ink": "#1e140b", "tongue": "#e07a6a",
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
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(mat(m))
    bpy.ops.object.shade_smooth()
    if sub:
        o.modifiers.new("sub", "SUBSURF").levels = sub
    return o


def tube(name, a, b, r1, r2, m, caps=True):
    d = math.dist(a, b)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=d,
                                    location=tuple((x + y) / 2 for x, y in zip(a, b)))
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(b) - Vector(a))
    o.data.materials.append(mat(m))
    bpy.ops.object.shade_smooth()
    parts = [o]
    if caps:
        for p, r in ((a, r1), (b, r2)):
            if r > 0.02:
                parts.append(blob(name + "_cap", p, (r, r, r), m))
    return parts


def apply_all(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def fuse(name, objs, m, voxel=0.006, smooth=6, faces=24000):
    """いくつかの部品を溶かして1つのなめらかな形にする"""
    for o in objs:
        apply_all(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    r = o.modifiers.new("remesh", "REMESH")
    r.mode = "VOXEL"
    r.voxel_size = voxel
    s = o.modifiers.new("smooth", "LAPLACIANSMOOTH")
    s.iterations = smooth
    s.lambda_factor = 0.8
    apply_all(o)
    n = len(o.data.polygons)
    if n > faces:
        d = o.modifiers.new("dec", "DECIMATE")
        d.ratio = faces / n
        apply_all(o)
    o.data.materials.clear()
    o.data.materials.append(mat(m))
    bpy.ops.object.shade_smooth()
    return o


def ink_line(name, pts, r=0.0045, m="ink"):
    """表面の上に乗せる描き線（細い筒）"""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat(m))
    apply_all(o)
    return o


def surface(o):
    dg = bpy.context.evaluated_depsgraph_get()
    return BVHTree.FromObject(o, dg)


def hit(bvh, origin, direction, lift=0.0025):
    d = Vector(direction).normalized()
    loc, nor, _, _ = bvh.ray_cast(Vector(origin), d)
    if loc is None:
        return None
    return tuple(loc + nor * lift)


def project(bvh, pts2d, axis_origin, toward):
    """(x, z) の点を、toward の向きに撃って表面に乗せる"""
    out = []
    for x, z in pts2d:
        p = hit(bvh, (x, axis_origin, z), toward)
        if p:
            out.append(p)
    return out


bpy.ops.wm.read_factory_settings(use_empty=True)

# ===== 頭（帽子の下の顔）=====
head = fuse("head", [
    blob("h", (0, 0, 0.85), (0.26, 0.235, 0.23), "fur"),
    blob("cheek", (0, -0.09, 0.77), (0.215, 0.165, 0.135), "fur"),
    blob("muzzle", (0, -0.215, 0.79), (0.118, 0.135, 0.088), "fur"),
    blob("chin", (0, -0.17, 0.70), (0.12, 0.09, 0.05), "fur"),
], "fur", voxel=0.005)
blob("nose", (0, -0.35, 0.828), (0.074, 0.05, 0.047), "nose", sub=2)
for s in (-1, 1):
    x = 0.1 * s
    k = "lr"[s > 0]
    blob(f"eye_{k}", (x, -0.188, 0.905), (0.08, 0.042, 0.064), "eye", rot=(0, 0, -10 * s), sub=2)
    blob(f"pupil_{k}", (x * 0.9, -0.228, 0.886), (0.016, 0.008, 0.016), "pupil")
    blob(f"lid_{k}", (x, -0.191, 0.934), (0.082, 0.045, 0.052), "fur", rot=(0, 0, -10 * s), sub=2)
    blob(f"ear_{k}", (0.272 * s, 0.015, 0.80), (0.055, 0.105, 0.165), "fur_dark", rot=(4, -14 * s, 0), sub=2)
bh = surface(head)
# 眉：まぶたの上にしかめた線
for s in (-1, 1):
    k = "lr"[s > 0]
    pts = [(s * 0.05, 0.968), (s * 0.1, 0.975), (s * 0.15, 0.962)]
    ink_line(f"ink_brow_{k}", project(bh, pts, -1, (0, 1, 0)), r=0.006)
# 口：むすっとした への字
mouth = [(-0.045, 0.712), (-0.02, 0.719), (0.0, 0.72), (0.02, 0.719), (0.045, 0.712)]
ink_line("ink_mouth", project(bh, mouth, -1, (0, 1, 0)), r=0.004)

# ===== ニット帽（編み目つき）=====
hat = fuse("hat", [
    blob("dome", (0, 0.02, 1.0), (0.265, 0.255, 0.20), "hat"),
], "hat", voxel=0.006, smooth=2)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=0.10, location=(0, 0.01, 0.995))
cuff = bpy.context.object
cuff.name = "hat_cuff"
cuff.scale = (0.28, 0.27, 1)
cuff.rotation_euler = (math.radians(-8), 0, 0)
cuff.data.materials.append(mat("hat"))
bv = cuff.modifiers.new("bevel", "BEVEL"); bv.width = 0.022; bv.segments = 5
apply_all(cuff)
bpy.ops.object.shade_smooth()
bd, bc = surface(hat), surface(cuff)
C = Vector((0, 0.02, 1.0))
for i in range(20):  # 帽子の山の縦の編み目
    a = math.radians(i * 18)
    pts = []
    for e in range(30, 79, 6):
        er = math.radians(e)
        o = C + Vector((math.cos(er) * math.cos(a), math.cos(er) * math.sin(a), math.sin(er))) * 1.0
        p = hit(bd, o, C - o, lift=0.002)
        if p and p[2] > 1.04:
            pts.append(p)
    if len(pts) > 2:
        ink_line(f"ink_hat_{i}", pts, r=0.0035)
for i in range(36):  # 折り返しの縦の編み目
    a = math.radians(i * 10)
    pts = []
    for z in (0.958, 0.975, 0.995, 1.015, 1.032):
        o = Vector((math.cos(a) * 1.0, 0.01 + math.sin(a) * 1.0, z))
        p = hit(bc, o, Vector((0, 0.01, z)) - o, lift=0.002)
        if p:
            pts.append(p)
    if len(pts) > 2:
        ink_line(f"ink_cuff_{i}", pts, r=0.003)

# ===== パーカー =====
hood_parts = [
    blob("body", (0, 0.03, 0.52), (0.33, 0.27, 0.22), "hood"),
    blob("belly", (0, -0.07, 0.45), (0.30, 0.21, 0.155), "hood"),
    blob("hood_back", (0, 0.19, 0.67), (0.22, 0.12, 0.13), "hood"),
]
bpy.ops.mesh.primitive_torus_add(major_radius=0.175, minor_radius=0.07, location=(0, 0.01, 0.685))
t = bpy.context.object
t.scale = (1.18, 1.08, 0.85)
t.rotation_euler = (math.radians(-12), 0, 0)
t.data.materials.append(mat("hood"))
hood_parts.append(t)
for s in (-1, 1):
    hood_parts.append(blob(f"arm_{'lr'[s > 0]}", (0.285 * s, -0.05, 0.50), (0.09, 0.115, 0.155), "hood", rot=(0, 16 * s, 0)))
hood = fuse("hoodie", hood_parts, "hood", voxel=0.006, smooth=8)
bhd = surface(hood)
# ポケット（腹の前の横線と左右の口）
ink_line("ink_pocket_top", project(bhd, [(x / 100, 0.495) for x in range(-17, 18, 2)], -1, (0, 1, 0)))
for s in (-1, 1):
    ink_line(f"ink_pocket_side_{'lr'[s > 0]}", project(bhd, [(s * 0.17, 0.495), (s * 0.2, 0.46), (s * 0.215, 0.42), (s * 0.22, 0.385)], -1, (0, 1, 0)))
    # 腕の付け根のしわ（手をポケットに入れている感じ）
    ink_line(f"ink_arm_{'lr'[s > 0]}", project(bhd, [(s * 0.2, 0.58), (s * 0.225, 0.53), (s * 0.235, 0.48)], -1, (0, 1, 0)))
    # ひも（先に金具）
    top = hit(bhd, (s * 0.06, -1, 0.63), (0, 1, 0), lift=0.006)
    bot = hit(bhd, (s * 0.066, -1, 0.535), (0, 1, 0), lift=0.008)
    if top and bot:
        ink_line(f"string_{'lr'[s > 0]}", [top, bot], r=0.009, m="hood_dark")
        blob(f"aglet_{'lr'[s > 0]}", bot, (0.012, 0.01, 0.02), "hood_dark")

# ===== ズボン（座って脚を前、すねは下へ）=====
pants = [blob("hips", (0, 0.02, 0.32), (0.27, 0.22, 0.11), "pants")]
for s in (-1, 1):
    x = 0.13 * s
    pants += tube(f"thigh_{'lr'[s > 0]}", (x, -0.02, 0.32), (x * 1.08, -0.30, 0.30), 0.105, 0.1, "pants")
    pants += tube(f"shin_{'lr'[s > 0]}", (x * 1.08, -0.30, 0.30), (x * 1.1, -0.31, 0.12), 0.095, 0.092, "pants")
fuse("pants", pants, "pants", voxel=0.006, smooth=8)

# ===== 足（指の線つき）=====
for s in (-1, 1):
    k = "lr"[s > 0]
    x = 0.143 * s
    foot = fuse(f"foot_{k}", [blob("f", (x, -0.37, 0.065), (0.10, 0.135, 0.068), "fur"),
                              blob("toe", (x, -0.45, 0.055), (0.085, 0.07, 0.05), "fur")], "fur", voxel=0.004, smooth=4)
    bf = surface(foot)
    for dx in (-0.03, 0.03):
        pts = [hit(bf, (x + dx, -0.56 + j * 0.015, 0.2), (0, 0.25, -1), lift=0.002) for j in range(4)]
        pts = [p for p in pts if p]
        if len(pts) > 1:
            ink_line(f"ink_toe_{k}_{dx > 0}", pts, r=0.0035)

# ===== しっぽ（先が細い）=====
tail = []
pts = [(-0.10, 0.20, 0.30), (-0.18, 0.30, 0.33), (-0.26, 0.38, 0.38), (-0.32, 0.42, 0.44)]
rs = [0.045, 0.036, 0.024, 0.008]
for i in range(3):
    tail += tube(f"tail_{i}", pts[i], pts[i + 1], rs[i], rs[i + 1], "fur", caps=False)
    if rs[i] > 0.02:
        tail.append(blob("tj", pts[i], (rs[i],) * 3, "fur"))
fuse("tail", tail, "fur", voxel=0.004, smooth=4, faces=4000)

for o in bpy.data.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_apply=True, export_yup=True)
print("書き出し:", OUT, len(bpy.data.objects), "部品")
