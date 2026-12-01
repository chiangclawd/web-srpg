# 各段過場動畫共用的佈景零件（Blender 5.1），疊在 lib.py 上面：
# 用程式做的東西（Meshy 做不出中空、要看內側的東西）、黎明的天空、一群機體、霧、鏡頭的晃動。
import math
import random

import bpy
from mathutils import Vector

import lib


def emit(name, color, strength=1.0):
    """自己發光的單色材質"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*color, 1)
    e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return m


def flat(name, dark, mid, light, noise=0.0, scale=0.2):
    """沒有貼圖的卡通材質：三階明暗，可以加一點雜訊讓大片的面不會太平"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
    s2r = nt.nodes.new('ShaderNodeShaderToRGB')
    lum = nt.nodes.new('ShaderNodeRGBToBW')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (*dark, 1)
    els[1].position, els[1].color = 0.14, (*mid, 1)
    e3 = els.new(0.5)
    e3.color = (*light, 1)
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs['Color'], lum.inputs[0])
    out = ramp.outputs['Color']
    if noise:
        co = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = scale
        nz.inputs['Detail'].default_value = 5
        nt.links.new(co.outputs['Object'], nz.inputs['Vector'])
        add = nt.nodes.new('ShaderNodeMath')
        add.operation = 'MULTIPLY_ADD'
        add.inputs[1].default_value = noise
        nt.links.new(nz.outputs['Fac'], add.inputs[0])
        nt.links.new(lum.outputs[0], add.inputs[2])
        nt.links.new(add.outputs[0], ramp.inputs['Fac'])
    else:
        nt.links.new(lum.outputs[0], ramp.inputs['Fac'])
    norm = nt.nodes.new('ShaderNodeVectorMath')
    norm.operation = 'NORMALIZE'
    nt.links.new(s2r.outputs['Color'], norm.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.5
    nt.links.new(out, mix.inputs[6])
    nt.links.new(norm.outputs[0], mix.inputs[7])
    e = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(mix.outputs[2], e.inputs['Color'])
    nt.links.new(e.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return m


def box(col, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    lib.move_to([o], col)
    o.data.materials.append(mat)
    return o


def dawn_world(horizon=(0.95, 0.52, 0.30), band=(0.36, 0.52, 0.60), zenith=(0.05, 0.10, 0.22), stars=0.35):
    """黎明的天空：地平線是橘的，往上轉青再轉深藍，星星快看不見了"""
    scene = bpy.context.scene
    world = bpy.data.worlds.new('dawn')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (*horizon, 1)
    els[1].position, els[1].color = 0.6, (*zenith, 1)
    mid = els.new(0.16)
    mid.color = (*band, 1)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 520
    noise.inputs['Detail'].default_value = 0
    nt.links.new(tc.outputs['Generated'], noise.inputs['Vector'])
    star = nt.nodes.new('ShaderNodeMapRange')
    star.inputs['From Min'].default_value = 0.82
    star.inputs['From Max'].default_value = 0.88
    star.inputs['To Max'].default_value = stars
    nt.links.new(noise.outputs['Fac'], star.inputs['Value'])
    high = nt.nodes.new('ShaderNodeMath')  # 星星只在天頂那一半
    high.operation = 'MULTIPLY'
    nt.links.new(star.outputs['Result'], high.inputs[0])
    nt.links.new(sep.outputs['Z'], high.inputs[1])
    add = nt.nodes.new('ShaderNodeMix')
    add.data_type = 'RGBA'
    add.blend_type = 'ADD'
    add.inputs[0].default_value = 1
    nt.links.new(ramp.outputs['Color'], add.inputs[6])
    nt.links.new(high.outputs[0], add.inputs[7])
    bg = nt.nodes.new('ShaderNodeBackground')
    nt.links.new(add.outputs[2], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], nt.nodes.new('ShaderNodeOutputWorld').inputs['Surface'])
    return world


DAWN_SNOW = dict(tones=((0.16, 0.18, 0.32), (0.42, 0.44, 0.60), (0.86, 0.80, 0.82)), haze=(0.80, 0.52, 0.40))


def rails(col, x0, x1, y=0.0, z=0.0, gauge=3.4):
    """一條沿著 X 軸的軌道：兩根鋼軌加枕木"""
    steel = flat('rail', (0.05, 0.06, 0.09), (0.16, 0.18, 0.24), (0.42, 0.46, 0.55))
    wood = flat('sleeper', (0.05, 0.05, 0.07), (0.13, 0.12, 0.13), (0.24, 0.22, 0.22))
    length = x1 - x0
    for side in (-1, 1):
        box(col, ((x0 + x1) / 2, y + side * gauge / 2, z + 0.3), (length, 0.28, 0.36), steel)
    n = int(length / 2.2)
    for i in range(n + 1):
        box(col, (x0 + i * length / max(1, n), y, z + 0.08), (0.7, gauge + 1.4, 0.2), wood)


def tunnel(col, x0, x1, y=0.0, radius=13.0, rib_gap=10.0, lamps=True):
    """冰下的圓隧道，沿著 X 軸：一根朝內的圓筒（冰壁）、一圈一圈的鋼肋、平的地面、肋上的燈。
    圓心在地面上方 0.42 個半徑的地方，所以地面寬大約是半徑的 1.8 倍。Meshy 做不出這種中空的東西"""
    length = x1 - x0
    cz = radius * 0.42
    bpy.ops.mesh.primitive_cylinder_add(vertices=56, radius=radius, depth=length, end_fill_type='NOTHING', location=((x0 + x1) / 2, y, cz), rotation=(0, math.pi / 2, 0))
    tube = bpy.context.object
    lib.move_to([tube], col)
    bpy.ops.object.shade_smooth()
    tube.data.flip_normals()
    tube.data.materials.append(flat('ice_wall', (0.03, 0.08, 0.17), (0.10, 0.24, 0.42), (0.34, 0.56, 0.74), noise=0.5, scale=0.12))
    half = math.sqrt(radius ** 2 - cz ** 2)
    floor = box(col, ((x0 + x1) / 2, y, -0.05), (length, half * 2, 0.1), flat('ice_floor', (0.06, 0.10, 0.20), (0.20, 0.30, 0.48), (0.52, 0.64, 0.80), noise=0.35, scale=0.3))
    rib = flat('rib', (0.03, 0.04, 0.07), (0.10, 0.13, 0.20), (0.30, 0.36, 0.48))
    glass = emit('lamp', (1.0, 0.72, 0.36), 6.0)
    n = int(length / rib_gap)
    for i in range(n + 1):
        x = x0 + i * length / max(1, n)
        bpy.ops.mesh.primitive_torus_add(major_radius=radius - 0.35, minor_radius=0.55, major_segments=56, minor_segments=8, location=(x, y, cz), rotation=(0, math.pi / 2, 0))
        ring = bpy.context.object
        lib.move_to([ring], col)
        ring.data.materials.append(rib)
        if lamps:
            for side in (-1, 1):
                a = math.radians(38)
                p = Vector((x, y + side * math.cos(a) * (radius - 1.4), cz + math.sin(a) * (radius - 1.4)))
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=12, ring_count=8, location=p)
                bulb = bpy.context.object
                lib.move_to([bulb], col)
                bulb.data.materials.append(glass)
                bulb.visible_shadow = False
                if i % 2 == 0:
                    data = bpy.data.lights.new('lamp', 'POINT')
                    data.energy = 9000
                    data.color = (1.0, 0.70, 0.40)
                    data.shadow_soft_size = 1.0
                    data.use_shadow = False
                    ob = bpy.data.objects.new('lamp', data)
                    ob.location = p - Vector((0, side * 1.2, 0.8))
                    col.objects.link(ob)
    return tube, floor


def crowd(col, glb, spots, size, facing=(0, -1, 0), outline=0.012, **look):
    """同一個模型擺很多台（機群）。spots：[(x, y, z)] 或 [(x, y, z, 面朝的角度)]。回傳每一台的空物件（轉它就是整台轉）"""
    new = lib.import_glb(glb, col)
    meshes = [o for o in new if o.type == 'MESH']
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    k = size / max(hi - lo)
    fx = lib.toon(meshes, outline=outline / k * 0.02 if outline else 0, **look)
    roots = []
    base_yaw = lib.yaw_to(Vector(facing))
    for i, spot in enumerate(spots):
        root = bpy.data.objects.new('unit', None)
        col.objects.link(root)
        root.location = spot[:3]
        root.rotation_euler = (0, 0, spot[3] if len(spot) > 3 else base_yaw)
        for o in meshes:
            c = o if i == 0 else o.copy()
            if i:
                col.objects.link(c)
            c.parent = root
            c.matrix_parent_inverse.identity()
            c.location = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)) * k
            c.rotation_euler = (math.pi / 2, 0, 0) if o.rotation_mode != 'QUATERNION' else c.rotation_euler
            c.scale = (k, k, k)
        roots.append(root)
    for o in new:
        if o.type != 'MESH':
            bpy.data.objects.remove(o)
    return roots, fx


def turn(obj, f0, f1, yaw0, yaw1):
    """第 f0 到 f1 格把物件從 yaw0 轉到 yaw1（先快後慢）"""
    for i in range(f1 - f0 + 1):
        u = i / max(1, f1 - f0)
        e = 1 - (1 - u) ** 3
        obj.rotation_euler = (obj.rotation_euler.x, obj.rotation_euler.y, yaw0 + (yaw1 - yaw0) * e)
        obj.keyframe_insert('rotation_euler', frame=f0 + i)


def shake(cam, f0, f1, amp=0.4, seed=1):
    """鏡頭在第 f0 到 f1 格晃動（地面在震）。amp 是公尺"""
    rnd = random.Random(seed)
    for f in range(f0, f1 + 1):
        cam.delta_location = (rnd.uniform(-amp, amp) * 0.5, rnd.uniform(-amp, amp) * 0.5, rnd.uniform(-amp, amp))
        cam.keyframe_insert('delta_location', frame=f)
    cam.delta_location = (0, 0, 0)
    cam.keyframe_insert('delta_location', frame=f1 + 1)


def puff(col, loc, f0, life=40, size=3.0, rise=2.5, color=(0.80, 0.92, 1.0), peak=0.45, drift=(0, 0, 0)):
    """一團霧：一顆半透明的球，慢慢變大、往上飄、淡掉。幾團疊在一起就是一陣白霧"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=loc)
    o = bpy.context.object
    lib.move_to([o], col)
    bpy.ops.object.shade_smooth()
    o.visible_shadow = False
    m = bpy.data.materials.new('puff')
    m.use_nodes = True
    m.surface_render_method = 'BLENDED'
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    lw = nt.nodes.new('ShaderNodeLayerWeight')  # 邊緣比較透，才不會像一顆球
    lw.inputs['Blend'].default_value = 0.35
    val = nt.nodes.new('ShaderNodeValue')
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    nt.links.new(inv.outputs[0], mul.inputs[0])
    nt.links.new(val.outputs[0], mul.inputs[1])
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    o.data.materials.append(m)
    for f, a, s, up in ((f0 - 1, 0.0, 0.2, 0.0), (f0 + life * 0.25, peak, 0.7, 0.3), (f0 + life, 0.0, 1.3, 1.0)):
        val.outputs[0].default_value = a
        val.outputs[0].keyframe_insert('default_value', frame=f)
        o.scale = (size * s, size * s, size * s * 0.7)
        o.keyframe_insert('scale', frame=f)
        o.location = Vector(loc) + Vector((0, 0, rise * up)) + Vector(drift) * up
        o.keyframe_insert('location', frame=f)
    return o


def cable(col, a, b, mat, width=0.12):
    """兩點之間拉一條纜繩（一根細圓柱）"""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=width, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    lib.move_to([o], col)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(mat)
    o.visible_shadow = False
    return o


def args():
    """每一段的腳本都用同一種參數：-- <模型資料夾> <輸出資料夾> [--only=a,b] [--step=N] [--res=1280x720] [--samples=N]"""
    import os
    import sys

    a = sys.argv[sys.argv.index('--') + 1:]
    pos = [x for x in a if not x.startswith('--')]
    opt = dict((x[2:].split('=', 1) + ['1'])[:2] for x in a if x.startswith('--'))
    res = tuple(int(x) for x in opt.get('res', '1280x720').split('x'))
    return os.path.abspath(pos[0]), pos[1], opt, res


def finish(shots, out, opt):
    lib.render(shots, out, engine=opt.get('engine', 'eevee'), samples=int(opt.get('samples', 24)), only=opt['only'].split(',') if 'only' in opt else None, step=int(opt.get('step', 1)))


class Models:
    """模型資料夾裡的檔案在哪：units/<機體>/ 是 kingdom-bastion-art 的 starfall/meshy/<機體>/，其餘是 starfall/cutscene/ 底下的"""

    def __init__(self, root):
        import os

        self.root = root
        self.join = os.path.join

    def rig(self, unit):
        return self.join(self.root, 'units', unit, 'rig_result_rigged_character_glb_url.glb')

    def walk(self, unit):
        return next(iter(lib.clips(self.join(self.root, 'units', unit, 'rig_result_basic_animations_walking_glb_url.glb')).values()))

    def run(self, unit):
        return next(iter(lib.clips(self.join(self.root, 'units', unit, 'rig_result_basic_animations_running_glb_url.glb')).values()))

    def idle(self, unit):
        return next(a for k, a in lib.clips(self.join(self.root, 'units', unit, 'anim_result_animation_glb_url.glb')).items() if k.startswith('Idle'))

    def model(self, unit):
        return self.join(self.root, 'units', unit, 'image_model_urls_glb.glb')

    def set(self, name):
        return self.join(self.root, name, 'text_model_urls_glb.glb')

    def motion(self, pack, name):
        return next(a for k, a in lib.clips(self.join(self.root, pack, 'anim_result_animation_glb_url.glb')).items() if k.startswith(name))

    def file(self, *p):
        return self.join(self.root, *p)


def fill(col, direction, energy=1.0, color=(0.6, 0.72, 1.0)):
    """不投影的補光（隧道、室內用：有影子的話整個場景都在牆的影子裡）"""
    ob = lib.sun(col, direction, energy=energy, color=color)
    ob.data.use_shadow = False
    return ob
