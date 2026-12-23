# 画像から作ったごんべぇの3Dモデルに骨を入れ、「首をかしげて→ため息」の3秒の動きを付けてGLBで書き出す。
# 使い方：python3 tools/studio3d/rig_anim.py 入力.glb 出力.glb
import bpy, sys, math
from mathutils import Vector
src, dst = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
mesh = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = mesh; mesh.select_set(True)
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o.type == 'EMPTY': bpy.data.objects.remove(o)
vs = mesh.data.vertices
zmin = min(v.co.z for v in vs); zmax = max(v.co.z for v in vs); H = zmax - zmin
cx = sum(v.co.x for v in vs) / len(vs); cy = sum(v.co.y for v in vs) / len(vs)
def Z(f): return zmin + H * f
# 骨（高さは全身に対する割合。三面図から目で測った位置）
J = {'hips': 0.30, 'spine': 0.42, 'chest': 0.50, 'neck': 0.56, 'head': 0.60, 'top': 1.0}
arm = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', arm)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
chain = [('root', 0.0, 'hips'), ('spine', 'hips', 'spine'), ('chest', 'spine', 'chest'), ('upper', 'chest', 'neck'), ('neck', 'neck', 'head'), ('head', 'head', 'top')]
prev = None
for name, a, b in chain:
    e = arm.edit_bones.new(name)
    e.head = Vector((cx, cy, Z(J[a] if isinstance(a, str) else a)))
    e.tail = Vector((cx, cy, Z(J[b])))
    if prev: e.parent = prev; e.use_connect = True
    prev = e
bpy.ops.object.mode_set(mode='OBJECT')
# 重み：高さでなめらかに配分（自動計算は穴のあるメッシュで失敗しやすいので自前）
names = [c[0] for c in chain]
centers = {'root': 0.15, 'spine': 0.36, 'chest': 0.46, 'upper': 0.53, 'neck': 0.58, 'head': 0.80}
groups = {n: mesh.vertex_groups.new(name=n) for n in names}
for v in vs:
    f = (v.co.z - zmin) / H
    if f >= 0.62: w = {'head': 1.0}
    else:
        w = {}
        for n, c in centers.items():
            d = abs(f - c); k = max(0.0, 1 - d / 0.075)
            if k > 0: w[n] = k
        if not w: w = {'root': 1.0}
    s = sum(w.values())
    for n, k in w.items(): groups[n].add([v.index], k / s, 'REPLACE')
mod = mesh.modifiers.new('rig', 'ARMATURE'); mod.object = rig
mesh.parent = rig
# 動き（24fps・3秒。描くときに1/12秒ごとに止める＝コマ撮り）
scn = bpy.context.scene; scn.render.fps = 24; scn.frame_start = 1; scn.frame_end = 72
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
P = rig.pose.bones
for b in P: b.rotation_mode = 'XYZ'
def key(f, **rots):
    for name, (x, y, z) in rots.items():
        b = P[name]; b.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
        b.keyframe_insert('rotation_euler', frame=f)
R = lambda x=0, y=0, z=0: (x, y, z)
# 骨の向きの軸：x=前後にうなずく、z=左右にかしげる、y=ねじる（振り向き）
key(1,  head=R(), neck=R(), upper=R(), chest=R(), spine=R())
key(12, head=R(), neck=R(), upper=R(x=-1), chest=R(), spine=R())                 # 少し息を吸う
key(20, head=R(z=10, y=-3), neck=R(z=3), upper=R(), chest=R(z=1), spine=R())    # 首をかしげる
key(36, head=R(z=9, y=-3), neck=R(z=3), upper=R(), chest=R(z=1), spine=R())     # かしげたまま止める
key(44, head=R(x=-4, z=4), neck=R(x=-2), upper=R(x=-3), chest=R(x=-2), spine=R())  # ため息の前に胸を持ち上げる
key(58, head=R(x=8, z=2), neck=R(x=3), upper=R(x=4), chest=R(x=3), spine=R(x=2))  # ふーっと落ちる
key(72, head=R(x=7, z=2), neck=R(x=3), upper=R(x=3), chest=R(x=3), spine=R(x=2))
for fc in rig.animation_data.action.fcurves if hasattr(rig.animation_data.action, 'fcurves') else []:
    for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animations=True, export_skins=True)
print('書き出し:', dst, 'H=', round(H, 3))
