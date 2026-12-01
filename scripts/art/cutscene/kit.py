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


def flat(name, dark, mid, light, noise=0.0, scale=0.2, gain=1.0, stretch=None, sink=None, distort=0.0):
    """沒有貼圖的卡通材質：三階明暗，可以加一點雜訊讓大片的面不會太平。
    gain：收到的光先乘這個倍數再分階（小於 1 就是比較不吃光，隧道的牆用，補光才不會把整面牆打亮）；
    stretch：雜訊在物件三個軸上各拉多長（冰壁上一條一條的紋路）；
    sink=(z0, z1)：越低越暗，高度 z1 以上是原本的顏色，到 z0 只剩兩成（裂谷的崖壁往下沉進黑暗裡）"""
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
    amp = nt.nodes.new('ShaderNodeMath')
    amp.operation = 'MULTIPLY'
    amp.inputs[1].default_value = gain
    nt.links.new(lum.outputs[0], amp.inputs[0])
    if noise:
        co = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = scale
        nz.inputs['Detail'].default_value = 5
        nz.inputs['Distortion'].default_value = distort  # 扭一扭：拉長的雜訊分階之後不會變成一塊一塊方的
        if stretch:
            mp = nt.nodes.new('ShaderNodeMapping')
            mp.inputs['Scale'].default_value = stretch
            nt.links.new(co.outputs['Object'], mp.inputs['Vector'])
            nt.links.new(mp.outputs[0], nz.inputs['Vector'])
        else:
            nt.links.new(co.outputs['Object'], nz.inputs['Vector'])
        mid0 = nt.nodes.new('ShaderNodeMath')  # 雜訊以 0 為中心，才不會把整片往亮的那一階推
        mid0.operation = 'SUBTRACT'
        mid0.inputs[1].default_value = 0.5
        nt.links.new(nz.outputs['Fac'], mid0.inputs[0])
        add = nt.nodes.new('ShaderNodeMath')
        add.operation = 'MULTIPLY_ADD'
        add.inputs[1].default_value = noise
        nt.links.new(mid0.outputs[0], add.inputs[0])
        nt.links.new(amp.outputs[0], add.inputs[2])
        nt.links.new(add.outputs[0], ramp.inputs['Fac'])
    else:
        nt.links.new(amp.outputs[0], ramp.inputs['Fac'])
    norm = nt.nodes.new('ShaderNodeVectorMath')
    norm.operation = 'NORMALIZE'
    nt.links.new(s2r.outputs['Color'], norm.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.5
    nt.links.new(out, mix.inputs[6])
    nt.links.new(norm.outputs[0], mix.inputs[7])
    final = mix.outputs[2]
    if sink:
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        xyz = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(geo.outputs['Position'], xyz.inputs[0])
        deep = nt.nodes.new('ShaderNodeMapRange')
        deep.inputs['From Min'].default_value = sink[0]
        deep.inputs['From Max'].default_value = sink[1]
        deep.inputs['To Min'].default_value = 0.2
        deep.inputs['To Max'].default_value = 1.0
        nt.links.new(xyz.outputs['Z'], deep.inputs['Value'])
        fall = nt.nodes.new('ShaderNodeVectorMath')
        fall.operation = 'SCALE'
        nt.links.new(final, fall.inputs[0])
        nt.links.new(deep.outputs['Result'], fall.inputs['Scale'])
        final = fall.outputs[0]
    e = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(final, e.inputs['Color'])
    nt.links.new(e.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return m


def halo(col, loc, size=1.2, color=(1.0, 0.72, 0.38), alpha=0.5):
    """燈外面的一圈光暈：一顆半透明的球，越靠邊越透"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=size, location=loc)
    o = bpy.context.object
    lib.move_to([o], col)
    bpy.ops.object.shade_smooth()
    o.visible_shadow = False
    key = 'halo_%.2f_%.2f_%.2f_%.2f' % (*color, alpha)
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        m.surface_render_method = 'BLENDED'
        nt = m.node_tree
        nt.nodes.clear()
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*color, 1)
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.3
        inv = nt.nodes.new('ShaderNodeMath')
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        nt.links.new(lw.outputs['Facing'], inv.inputs[1])
        sq = nt.nodes.new('ShaderNodeMath')
        sq.operation = 'POWER'
        sq.inputs[1].default_value = 2.0
        nt.links.new(inv.outputs[0], sq.inputs[0])
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = alpha
        nt.links.new(sq.outputs[0], mul.inputs[0])
        mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(mul.outputs[0], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    o.data.materials.append(m)
    return o


def bubble(col, loc, size=10.0, color=(1.0, 0.62, 0.16), rim=0.6, core=0.03):
    """護盾的罩子：一顆半透明的球，邊緣亮（rim）、中間幾乎是透的（core），看得出是一層殼。
    halo() 是反過來的（中間亮、邊緣透），拿來當護盾會像一團霧"""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=size, segments=40, ring_count=20, location=loc)
    o = bpy.context.object
    lib.move_to([o], col)
    bpy.ops.object.shade_smooth()
    o.visible_shadow = False
    m = bpy.data.materials.new('bubble')
    m.use_nodes = True
    m.surface_render_method = 'BLENDED'
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = 2.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    sq = nt.nodes.new('ShaderNodeMath')
    sq.operation = 'POWER'
    sq.inputs[1].default_value = 3.0
    nt.links.new(lw.outputs['Facing'], sq.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY_ADD'
    mul.inputs[1].default_value = rim - core
    mul.inputs[2].default_value = core
    nt.links.new(sq.outputs[0], mul.inputs[0])
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    o.data.materials.append(m)
    return o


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


def rails(col, x0, x1, y=0.0, z=0.0, gauge=3.4, cut=None):
    """一條沿著 X 軸的軌道：兩根鋼軌加枕木。cut=(xa, xb)：這一段被切掉，切口是燒紅的"""
    if cut:
        rails(col, x0, cut[0], y, z, gauge)
        rails(col, cut[1], x1, y, z, gauge)
        hot = emit('cut', (1.0, 0.20, 0.025), 1.5)
        dark = flat('scorch', (0.005, 0.006, 0.01), (0.02, 0.022, 0.03), (0.05, 0.05, 0.06))
        steel = flat('rail_loose', (0.05, 0.06, 0.09), (0.16, 0.18, 0.24), (0.42, 0.46, 0.55))
        # 缺口的地面是一道燒黑的溝，兩頭的切口整條燒紅，斷下來的鋼軌歪在旁邊
        box(col, ((cut[0] + cut[1]) / 2, y, z + 0.02), (cut[1] - cut[0], gauge + 2.2, 0.06), dark)
        for x, face in ((cut[0], 1), (cut[1], -1)):
            box(col, (x, y, z + 0.2), (0.14, gauge + 1.6, 0.4), hot)
            for side in (-1, 1):
                box(col, (x, y + side * gauge / 2, z + 0.34), (0.3, 0.5, 0.6), hot)
            glow = bpy.data.lights.new('cut', 'POINT')
            glow.energy = 2400
            glow.color = (1.0, 0.4, 0.12)
            glow.use_shadow = False
            ob = bpy.data.objects.new('cut', glow)
            ob.location = (x + face * 0.8, y, z + 1.4)
            col.objects.link(ob)
        mid = (cut[0] + cut[1]) / 2
        box(col, (mid - 0.6, y + gauge / 2 + 1.5, z + 0.22), ((cut[1] - cut[0]) * 0.55, 0.28, 0.36), steel, rot=(0, 0.05, 0.32))
        box(col, (mid + 0.8, y - gauge / 2 - 0.9, z + 0.2), ((cut[1] - cut[0]) * 0.4, 0.28, 0.36), steel, rot=(0, -0.04, -0.22))
        return
    steel = flat('rail', (0.05, 0.06, 0.09), (0.16, 0.18, 0.24), (0.42, 0.46, 0.55))
    wood = flat('sleeper', (0.05, 0.05, 0.07), (0.13, 0.12, 0.13), (0.24, 0.22, 0.22))
    length = x1 - x0
    for side in (-1, 1):
        box(col, ((x0 + x1) / 2, y + side * gauge / 2, z + 0.3), (length, 0.28, 0.36), steel)
    n = int(length / 2.2)
    for i in range(n + 1):
        box(col, (x0 + i * length / max(1, n), y, z + 0.08), (0.7, gauge + 1.4, 0.2), wood)


def tunnel(col, x0, x1, y=0.0, radius=13.0, rib_gap=10.0, lamps=True, power=2500, wall_gain=0.3, floor_gain=0.6, icicles=4):
    """冰下的圓隧道，沿著 X 軸：一根朝內的圓筒（冰壁）、一圈一圈的鋼肋、平的地面、肋上的燈。
    圓心在地面上方 0.42 個半徑的地方，所以地面寬大約是半徑的 1.8 倍。Meshy 做不出這種中空的東西"""
    length = x1 - x0
    cz = radius * 0.42
    bpy.ops.mesh.primitive_cylinder_add(vertices=56, radius=radius, depth=length, end_fill_type='NOTHING', location=((x0 + x1) / 2, y, cz), rotation=(0, math.pi / 2, 0))
    tube = bpy.context.object
    lib.move_to([tube], col)
    bpy.ops.object.shade_smooth()
    tube.data.flip_normals()
    tube.visible_shadow = False  # 牆和肋都不投影：上面的補光要照得到地面，機體的影子才會落在地上
    tube.data.materials.append(flat('ice_wall', (0.012, 0.035, 0.09), (0.035, 0.10, 0.22), (0.13, 0.30, 0.50), noise=0.14, scale=0.12, gain=wall_gain, stretch=(0.3, 0.3, 3.0)))
    half = math.sqrt(radius ** 2 - cz ** 2)
    floor = box(col, ((x0 + x1) / 2, y, -0.05), (length, half * 2, 0.1), flat('ice_floor', (0.02, 0.045, 0.10), (0.07, 0.14, 0.27), (0.26, 0.40, 0.60), noise=0.10, scale=0.3, gain=floor_gain))
    rib = flat('rib', (0.012, 0.016, 0.03), (0.04, 0.055, 0.10), (0.16, 0.20, 0.30), gain=wall_gain * 1.5)
    glass = emit('lamp', (1.0, 0.74, 0.40), 1.6)
    n = int(length / rib_gap)
    for i in range(n + 1):
        x = x0 + i * length / max(1, n)
        bpy.ops.mesh.primitive_torus_add(major_radius=radius - 0.35, minor_radius=0.55, major_segments=56, minor_segments=8, location=(x, y, cz), rotation=(0, math.pi / 2, 0))
        ring = bpy.context.object
        lib.move_to([ring], col)
        ring.data.materials.append(rib)
        ring.visible_shadow = False
        if lamps:
            for side in (-1, 1):
                a = math.radians(38)
                p = Vector((x, y + side * math.cos(a) * (radius - 1.4), cz + math.sin(a) * (radius - 1.4)))
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.38, segments=12, ring_count=8, location=p)
                bulb = bpy.context.object
                lib.move_to([bulb], col)
                bulb.data.materials.append(glass)
                bulb.visible_shadow = False
                halo(col, p, size=1.3)
                if i % 2 == 0:
                    data = bpy.data.lights.new('lamp', 'POINT')
                    data.energy = power
                    data.color = (1.0, 0.70, 0.40)
                    data.shadow_soft_size = 1.0
                    data.use_shadow = False
                    ob = bpy.data.objects.new('lamp', data)
                    ob.location = p - Vector((0, side * 1.2, 0.8))
                    col.objects.link(ob)
    if lamps:  # 把燈串起來的電纜
        wire = flat('wire', (0.004, 0.005, 0.008), (0.012, 0.014, 0.02), (0.03, 0.035, 0.05))
        a = math.radians(38)
        for side in (-1, 1):
            for up in (0.0, 0.9):
                wy = y + side * math.cos(a) * (radius - 1.0 - up * 0.3)
                wz = cz + math.sin(a) * (radius - 1.0) + up
                cable(col, (x0, wy, wz), (x1, wy, wz), wire, width=0.09)
    if icicles:  # 肋上掛下來的冰柱
        ice = flat('icicle', (0.10, 0.20, 0.36), (0.30, 0.48, 0.68), (0.70, 0.86, 0.96), gain=2.5)
        rnd = random.Random(11)
        for i in range(n + 1):
            x = x0 + i * length / max(1, n)
            for _ in range(icicles):
                ang = math.radians(rnd.uniform(-62, 62))
                long = rnd.uniform(1.2, 4.2)
                r = radius - 0.9
                bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=long * 0.11, radius2=0.0, depth=long, location=(x + rnd.uniform(-0.5, 0.5), y + math.sin(ang) * r, cz + math.cos(ang) * r - long / 2), rotation=(math.pi, 0, 0))
                o = bpy.context.object
                lib.move_to([o], col)
                o.data.materials.append(ice)
                o.visible_shadow = False
    return tube, floor


def ground(actor, f0, f1, keep=0.08, lift_up=True):
    """把一段動作壓回地面：Meshy 動作庫裡有些動作（急停）整個人會越飄越高。
    整段的第 f0 到 f1 格，一格一格量模型最低的點，高過 keep 公尺的部分從根部的高度扣掉。要在走位和動作都排好之後才呼叫"""
    scene = bpy.context.scene
    lows = []
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        lo = 1e9
        for o in actor.meshes:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            mw = e.matrix_world
            for i in range(0, len(me.vertices), 4):
                lo = min(lo, (mw @ me.vertices[i].co).z)
            e.to_mesh_clear()
        lows.append((f, lo, actor.root.location.copy()))
    worst = 0.0
    for f, lo, at in lows:
        lift = lo - keep if lo > keep else (min(lo, 0.0) if lift_up else 0.0)  # 飄起來的壓下去；陷進地裡的抬上來（lift_up=False：不抬，雪地上跪下去的膝蓋就讓它陷進雪裡）
        worst = max(worst, abs(lift))
        actor.root.location = (at.x, at.y, at.z - lift)
        actor.root.keyframe_insert('location', frame=f)
    return worst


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


def puff(col, loc, f0, life=40, size=3.0, rise=2.5, color=(0.80, 0.92, 1.0), peak=0.45, drift=(0, 0, 0), squash=0.7):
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
        o.scale = (size * s, size * s, size * s * squash)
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


def lowest(actor, frame=None):
    """這台機體在某一格（預設是目前這一格）最低的點有多高。擺好姿勢之後量一下，才知道腳或膝蓋有沒有陷進地板"""
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    lo = 1e9
    for o in actor.meshes:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = e.matrix_world
        for v in me.vertices:
            lo = min(lo, (mw @ v.co).z)
        e.to_mesh_clear()
    return lo


def only_bones(action, keep):
    """動作只留某幾根骨頭（例如只留右手那一串：身體照原本的姿勢站著，只有手舉起來）。回傳一份新的 action，原本的不動。
    Meshy 動作庫的「揮手」整個人會跟著歪過去、腳也會換位置，站著道別的時候太誇張"""
    a = action.copy()
    for layer in a.layers:
        for strip in layer.strips:
            for slot in a.slots:
                bag = strip.channelbag(slot)
                if not bag:
                    continue
                for fc in list(bag.fcurves):
                    bone = fc.data_path.split('"')[1] if fc.data_path.startswith('pose.bones["') else ''
                    if bone not in keep:
                        bag.fcurves.remove(fc)
    return a


def surface(holder, x, y, top=400.0):
    """holder（lib.prop 回傳的那個空物件）在 (x, y) 這一點最上面的面有多高：從上往下打射線，打到別的東西（隧道的頂）就穿過去再打。
    機體要站在 Meshy 做的東西上面（平板車、月台）一定用這個量：模型的高度包含欄柱、輪子，用猜的會把腳埋進去"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    z = top
    for _ in range(200):
        hit, loc, _nor, _idx, ob, _mat = bpy.context.scene.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)))
        if not hit:
            break
        o = ob.original
        while o is not None and o != holder:
            o = o.parent
        if o == holder:
            return loc.z
        z = loc.z - 0.01
    raise ValueError('surface: (%s, %s) 底下沒有 %s' % (x, y, holder.name))


def see_through(name, color, alpha, noise_scale=0.0, strength=1.0):
    """半透明、自己發光的材質（霧、光幕）。noise_scale 不是 0 的時候透明度照雜訊一塊濃一塊淡"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = 'BLENDED'
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = alpha
    if noise_scale:
        co = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = noise_scale
        nz.inputs['Detail'].default_value = 3
        nt.links.new(co.outputs['Object'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.35
        mr.inputs['From Max'].default_value = 0.7
        mr.inputs['To Max'].default_value = alpha
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return m


def bank(col, edge, side, x0=-320.0, x1=320.0, back=420.0, depth=110.0, step=6.0, seed=1.0, straight=None, jag=9.0, hills=5.0, snow_gain=1.15, ice_gain=1.8, relief=6.0):
    """裂谷的一岸：上面是雪地，邊上是往下的冰崖。裂谷沿著 X 軸，edge 是崖邊的 Y；
    side=-1 是靠 -Y 的這一岸（雪地往 -Y 延伸），+1 是對岸。崖邊用雜訊挪成不規則的；
    straight=(x, 寬)：這一段崖邊是直的、雪地是平的（橋頭）。回傳 (雪地, 冰崖) 兩個材質"""
    from mathutils import noise

    # 強度 2.2 的月光加上天空的環境光，平的雪地量到的亮度大約 0.4：倍數 1.15 讓它落在中間那一階、迎光的坡和雜訊高的地方才到最亮那一階
    snow = flat('bank_snow', (0.05, 0.09, 0.19), (0.15, 0.24, 0.43), (0.40, 0.52, 0.73), noise=0.35, scale=0.03, gain=snow_gain)
    ice = flat('bank_ice', (0.012, 0.035, 0.08), (0.04, 0.10, 0.21), (0.15, 0.30, 0.48), noise=0.05, scale=0.06, gain=ice_gain, sink=(-depth * 0.6, -4.0))
    tops = (0.0, 5.0, 14.0, 32.0, 70.0, 150.0, back)
    drops = (3.0, 9.0, 18.0, 30.0, 46.0, 66.0, 88.0, depth)
    n = int((x1 - x0) / step) + 1
    verts, faces, mats = [], [], []

    def calm(x):  # 橋頭附近是 0，離遠了才是 1
        if not straight:
            return 1.0
        d = abs(x - straight[0]) - straight[1] / 2
        return min(1.0, max(0.0, d / 18.0))

    for i in range(n):
        x = x0 + i * step
        k = calm(x)
        e = edge + side * k * jag * (0.5 + 0.5 * noise.noise(Vector((x * 0.035, seed * 7.3, 0)))) * 1.6
        for t in tops:
            h = hills * k * min(1.0, t / 40.0) * noise.noise(Vector((x * 0.012, (e + side * t) * 0.012, seed)))
            h += 0.5 * min(1.0, t / 10.0) * noise.noise(Vector((x * 0.07, t * 0.07, seed + 3)))
            verts.append((x, e + side * t, h))
        verts.append(verts[-len(tops)])  # 崖邊那一排再放一次給崖壁用：雪地和崖壁各自平滑，交界是一道硬的稜線
        for d in drops:
            lean = d * 0.10 + relief * noise.noise(Vector((x * 0.045, d * 0.03, seed + 9))) + relief * 0.35 * noise.noise(Vector((x * 0.16, d * 0.12, seed + 5)))
            verts.append((x, e - side * lean, -d))
    rows = len(tops) + 1 + len(drops)
    order = list(range(len(tops) - 1, -1, -1)) + list(range(len(tops), rows))  # 從最遠的雪地一路排到崖底
    for i in range(n - 1):
        for j in range(rows - 1):
            if j == len(tops) - 1:
                continue  # 崖邊重複的那兩排之間沒有面
            a, b = order[j], order[j + 1]
            faces.append((i * rows + a, i * rows + b, (i + 1) * rows + b, (i + 1) * rows + a))
            mats.append(0 if j < len(tops) - 1 else 1)
    assert len(verts) == n * rows
    me = bpy.data.meshes.new('bank')
    me.from_pydata(verts, [], faces)
    me.materials.append(snow)
    me.materials.append(ice)
    for p, mi in zip(me.polygons, mats):
        p.material_index = mi
        p.use_smooth = True  # 崖壁也要平滑：一面一面平著打光的話，分階之後整面掉到暗的那一階，看起來是一塊一塊黑的方塊
    me.update()
    ob = bpy.data.objects.new('bank', me)
    col.objects.link(ob)
    ob.visible_shadow = False  # 這麼大一片地形投影的話影子的緩衝區會不夠用；崖壁的明暗靠面的方向就夠了
    return snow, ice


def mist(col, z, size=900.0, color=(0.16, 0.26, 0.40), alpha=0.9, noise_scale=0.012, strength=1.0, loc=(0, 0)):
    """鋪在某個高度的一層霧（裂谷底下看不到底）"""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(loc[0], loc[1], z))
    o = bpy.context.object
    lib.move_to([o], col)
    o.visible_shadow = False
    o.data.materials.append(see_through('mist', color, alpha, noise_scale, strength))
    return o


def aurora(col, direction=(0.2, 1.0, 0.0), dist=5200.0, width=7000.0, low=500.0, high=2600.0, color=(0.10, 0.95, 0.70), strength=1.0, seed=2.0):
    """極光：天邊一道彎彎曲曲的光幕，底下亮、往上淡掉，橫向一條一條的"""
    from mathutils import noise

    d = Vector(direction).normalized()
    across = Vector((-d.y, d.x, 0))
    n = 90
    verts, faces = [], []
    for i in range(n + 1):
        u = i / n - 0.5
        wob = 520 * noise.noise(Vector((u * 3.2, seed, 0))) + 260 * math.sin(u * 17 + seed)
        p = d * (dist + wob) + across * u * width
        verts.append((p.x, p.y, low))
        verts.append((p.x, p.y, high + 300 * noise.noise(Vector((u * 5, seed + 4, 0)))))
    for i in range(n):
        faces.append((i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1))
    me = bpy.data.meshes.new('aurora')
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name='uv')
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.loops[li].vertex_index
            uv.data[li].uv = ((v // 2) / n, v % 2)
    ob = bpy.data.objects.new('aurora', me)
    col.objects.link(ob)
    ob.visible_shadow = False
    m = bpy.data.materials.new('aurora')
    m.use_nodes = True
    m.surface_render_method = 'BLENDED'
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['UV'], sep.inputs[0])
    fade = nt.nodes.new('ShaderNodeValToRGB')  # 高度：最底下一點點淡入，往上慢慢淡掉
    els = fade.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0, 0, 0, 1)
    els[1].position, els[1].color = 1.0, (0, 0, 0, 1)
    peak = els.new(0.12)
    peak.color = (1, 1, 1, 1)
    tail = els.new(0.5)
    tail.color = (0.28, 0.28, 0.28, 1)
    nt.links.new(sep.outputs['Y'], fade.inputs['Fac'])
    mp = nt.nodes.new('ShaderNodeMapping')  # 橫向拉得很密、直向拉得很長：一條一條直的光
    mp.inputs['Scale'].default_value = (24.0, 0.5, 1.0)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 2.0
    nz.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    band = nt.nodes.new('ShaderNodeMapRange')
    band.inputs['From Min'].default_value = 0.38
    band.inputs['From Max'].default_value = 0.8
    nt.links.new(nz.outputs['Fac'], band.inputs['Value'])
    mp2 = nt.nodes.new('ShaderNodeMapping')  # 整道光幕有的地方濃、有的地方幾乎沒有
    mp2.inputs['Scale'].default_value = (3.2, 0.0, 1.0)
    nt.links.new(tc.outputs['UV'], mp2.inputs['Vector'])
    nz2 = nt.nodes.new('ShaderNodeTexNoise')
    nz2.inputs['Scale'].default_value = 1.0
    nz2.inputs['Detail'].default_value = 1
    nt.links.new(mp2.outputs[0], nz2.inputs['Vector'])
    patch = nt.nodes.new('ShaderNodeMapRange')
    patch.inputs['From Min'].default_value = 0.34
    patch.inputs['From Max'].default_value = 0.66
    nt.links.new(nz2.outputs['Fac'], patch.inputs['Value'])
    part = nt.nodes.new('ShaderNodeMath')
    part.operation = 'MULTIPLY'
    nt.links.new(band.outputs['Result'], part.inputs[0])
    nt.links.new(patch.outputs['Result'], part.inputs[1])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(fade.outputs['Color'], mul.inputs[0])
    nt.links.new(part.outputs[0], mul.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    me.materials.append(m)
    return ob


def span(col, y0, y1, x=0.0, width=13.0, deep=9.0, post_gap=8.0, lamp=(0.25, 0.95, 1.0), gain=2.6, drifts=False):
    """橫在裂谷上的龍骨：一根沿著 Y 軸的鋼樑，上面是橋面（z=0），兩邊有欄杆，隔一根柱子一盞青色的燈"""
    length = y1 - y0
    cy = (y0 + y1) / 2
    hull = flat('keel', (0.012, 0.018, 0.035), (0.045, 0.065, 0.11), (0.16, 0.21, 0.31), noise=0.10, scale=0.05, stretch=(1.0, 0.25, 1.0), gain=gain)
    deck = flat('deck', (0.03, 0.04, 0.07), (0.09, 0.12, 0.19), (0.26, 0.33, 0.46), noise=0.06, scale=0.15, gain=gain * 0.7)
    rail = flat('railing', (0.01, 0.015, 0.03), (0.04, 0.055, 0.09), (0.14, 0.18, 0.27), gain=gain)
    snow = flat('deck_snow', (0.04, 0.07, 0.16), (0.12, 0.20, 0.38), (0.31, 0.43, 0.65), gain=gain * 1.3)
    bulb = emit('span_lamp', lamp, 2.4)
    box(col, (x, cy, -0.3 - deep / 2), (width - 1.0, length, deep), hull)
    box(col, (x, cy, -0.15), (width, length, 0.3), deck)
    for i in range(int(length / 11) + 1):  # 樑的側面一格一格凸出來的肋
        y = y0 + i * 11.0
        for side in (-1, 1):
            box(col, (x + side * (width / 2 - 0.45), y, -0.3 - deep / 2), (0.5, 0.9, deep), rail)
    rnd = random.Random(4)
    for i in range(int(length / 5.5) + 1):  # 橋面上一道一道的接縫（船殼的板子）
        box(col, (x, y0 + i * 5.5, 0.005), (width - 0.8, 0.16, 0.03), rail)
    for off in (-2.4, 2.4):  # 兩條縱向的接縫
        box(col, (x + off, cy, 0.005), (0.14, length, 0.03), rail)
    for i in range(int(length / 9) if drifts else 0):  # 橋面上的積雪
        y = y0 + 6 + i * 9.0 + rnd.uniform(-2, 2)
        w = rnd.uniform(2.5, 6.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=14, ring_count=6, location=(x + rnd.uniform(-1, 1) * (width / 2 - w / 2 - 0.5), y, 0.0), rotation=(0, 0, rnd.uniform(0, 3.1)))
        drift = bpy.context.object
        drift.scale = (w, rnd.uniform(2.5, 6.5), 0.22)
        lib.move_to([drift], col)
        drift.data.materials.append(snow)
        drift.visible_shadow = False
    n = int(length / post_gap)
    for side in (-1, 1):
        px = x + side * (width / 2 - 0.3)
        box(col, (px, cy, 2.1), (0.14, length, 0.14), rail)
        box(col, (px, cy, 1.1), (0.10, length, 0.10), rail)
        for i in range(n + 1):
            y = y0 + i * length / n
            box(col, (px, y, 1.05), (0.2, 0.2, 2.1), rail)
            if i % 2 == 0:
                p = (px, y, 2.45)
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.24, segments=10, ring_count=6, location=p)
                b = bpy.context.object
                lib.move_to([b], col)
                b.data.materials.append(bulb)
                b.visible_shadow = False
                halo(col, p, size=0.55, color=lamp, alpha=0.5)
            if i % 4 == 0 and 0 < i < n:  # 兩頭架在岸上的那兩根不打燈：燈光會在雪地上照出一圈硬邊的亮斑
                data = bpy.data.lights.new('span_lamp', 'POINT')
                data.energy = 110
                data.color = lamp
                data.use_shadow = False
                ob = bpy.data.objects.new('span_lamp', data)
                ob.location = (px - side * 0.8, y, 2.0)
                col.objects.link(ob)
    return hull


def drone(shot, glb, loc, bob=0.12, drift=None, scale=1.25, glow=(0.16, 3.0)):
    """艾可：沒有骨架，自己上下飄。drift 是整個鏡頭裡慢慢飄過去的位移"""
    a = lib.Actor(shot, glb, scale=scale, outline=0.01, glow=glow)
    a.root.rotation_euler = (0, 0, 0)
    n = shot.f1 - shot.f0
    for f in range(0, n + 1, 4):
        t = f / max(1, n)
        p = Vector(loc) + (Vector(drift) * t if drift else Vector((0, 0, 0)))
        a.root.location = p + Vector((0, 0, bob * math.sin(f / lib.FPS * 2 * math.pi * 0.45)))
        a.root.keyframe_insert('location', frame=shot.f0 + f)
    return a


def walk_to(actor, walk, idle, start, stop, loc, facing, slow=1.5):
    """走過來、停下：第 start 到 stop 格用走的，之後換成待機的第一格站著。回傳停下來的位置"""
    end = actor.walk(walk, start, stop, loc, facing, slow=slow)
    # 待機只取頭兩格、放得很慢：片段要夠長，淡入才做得完（只有一格長的片段淡不進來，會停在走到一半的姿勢）
    st = actor.play(idle, start=stop - 6, speed=0.02, blend=12, end=2)
    st.extrapolation = 'HOLD_FORWARD'
    return end


def rotunda(col, radius=34.0, height=30.0, tiers=4, per=28, first=6.5, window=(1.5, 2.8), glow=(0.35, 0.95, 1.0), wall_gain=1.0):
    """圓形的大廳（冬眠艙、爐心）：一圈牆、一層一層的走道、每一層一圈發光的小窗、圓頂上一圈天窗、平的地板。
    中心在原點，地板 z=0。回傳 (每一層窗的發光材質, 天窗的發光材質)：材質裡 Emission 的 Strength 可以打關鍵格（一層一層亮起來）"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=radius, depth=height, end_fill_type='NOTHING', location=(0, 0, height / 2))
    wall = bpy.context.object
    lib.move_to([wall], col)
    bpy.ops.object.shade_smooth()
    wall.data.flip_normals()
    wall.visible_shadow = False
    wall.data.materials.append(flat('hall_wall', (0.012, 0.02, 0.04), (0.04, 0.065, 0.11), (0.13, 0.19, 0.29), noise=0.06, scale=0.08, gain=wall_gain))
    bpy.ops.mesh.primitive_circle_add(vertices=72, radius=radius, fill_type='NGON', location=(0, 0, 0))
    floor = bpy.context.object
    lib.move_to([floor], col)
    floor.data.materials.append(flat('hall_floor', (0.02, 0.035, 0.07), (0.07, 0.11, 0.18), (0.22, 0.31, 0.44), noise=0.2, scale=0.12, gain=wall_gain))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=72, ring_count=18, radius=radius, location=(0, 0, height))
    dome = bpy.context.object
    lib.move_to([dome], col)
    dome.scale = (1, 1, 0.32)
    dome.data.flip_normals()
    dome.visible_shadow = False
    dome.data.materials.append(flat('hall_dome', (0.008, 0.014, 0.03), (0.03, 0.05, 0.09), (0.10, 0.15, 0.24), gain=wall_gain))
    steel = flat('hall_rib', (0.01, 0.016, 0.03), (0.035, 0.05, 0.09), (0.12, 0.17, 0.26), gain=wall_gain)
    gap = (height - first - 2.0) / tiers
    glass = []
    for t in range(tiers):
        z = first + t * gap
        bpy.ops.mesh.primitive_torus_add(major_radius=radius - 1.1, minor_radius=0.55, major_segments=72, minor_segments=6, location=(0, 0, z - 0.9))
        ring = bpy.context.object
        lib.move_to([ring], col)
        ring.scale = (1, 1, 0.5)
        ring.data.materials.append(steel)
        ring.visible_shadow = False
        m = emit('hall_window_%d' % t, glow, 1.0)
        glass.append(m)
        pane = None
        for i in range(per):
            a = (i + 0.5 * (t % 2)) / per * 2 * math.pi
            p = (math.cos(a) * (radius - 0.85), math.sin(a) * (radius - 0.85), z + window[1] / 2)
            if pane is None:
                bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.5, location=p)
                pane = bpy.context.object
                lib.move_to([pane], col)
                pane.data.materials.append(m)
                ob = pane
            else:
                ob = pane.copy()
                col.objects.link(ob)
                ob.location = p
            ob.scale = (0.3, window[0], window[1])
            ob.rotation_euler = (0, 0, a)
            ob.visible_shadow = False
            box(col, (math.cos(a) * (radius - 0.5), math.sin(a) * (radius - 0.5), z + window[1] / 2), (0.5, window[0] + 0.5, window[1] + 0.5), steel, rot=(0, 0, a)).visible_shadow = False
    for i in range(per // 2):  # 從地板一路到圓頂的直肋
        a = (i + 0.25) / (per // 2) * 2 * math.pi
        box(col, (math.cos(a) * (radius - 0.6), math.sin(a) * (radius - 0.6), height / 2), (0.9, 0.7, height), steel, rot=(0, 0, a)).visible_shadow = False
    sky = emit('hall_skylight', glow, 1.0)
    for i in range(8):
        a = (i + 0.5) / 8 * 2 * math.pi
        r = radius * 0.42
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=6, radius=0.5, location=(math.cos(a) * r, math.sin(a) * r, height + radius * 0.32 * 0.88))
        ob = bpy.context.object
        lib.move_to([ob], col)
        ob.scale = (radius * 0.2, radius * 0.11, 0.4)
        ob.rotation_euler = (0, 0, a + math.pi / 2)
        ob.data.materials.append(sky)
        ob.visible_shadow = False
    return glass, sky


def canyon(col, y0=-60.0, length=960.0, walk=24.0, rows=11, seed=31, haze=0.032, low=0.35, dark_part=0.2):
    """C-7 冬眠艙段的峽谷，沿著 +Y：兩面高牆，牆上一格一格發青光的冬眠艙（dark_part 的比例沒亮），中間一條走道（頂面 z=0.4），
    兩邊一排地燈，整條泡在薄霧裡，盡頭沒進霧裡。回傳 {'steel', 'dark', 'lit'}：前兩個是牆和地板的材質，lit 是亮著的艙的材質
    （要讓整面牆一起變亮變暗就對它打 strength()）。m5_canyon.py 和 dlc_gate.py 是同一個地方，寫得比較早，各自有一份一樣的佈景"""
    steel = flat('bay_steel', (0.012, 0.014, 0.02), (0.045, 0.045, 0.055), (0.15, 0.14, 0.15), noise=0.1, scale=0.08, gain=0.45)
    dark = flat('bay_dark', (0.006, 0.008, 0.012), (0.02, 0.024, 0.032), (0.07, 0.08, 0.10), gain=0.4)
    deck = flat('bay_walk', (0.02, 0.03, 0.045), (0.06, 0.085, 0.12), (0.18, 0.24, 0.32), gain=1.4)
    mid = y0 + length / 2
    box(col, (0, mid, -0.25), (70, length, 0.5), dark)
    box(col, (0, mid, 0.2), (walk, length, 0.4), deck)
    floor_lamp = emit('bay_floor_lamp', (0.35, 0.9, 1.0), 2.0)
    for i in range(int(length / 12.0) - 1):
        for sx in (-1, 1):
            box(col, (sx * (walk / 2 - 0.6), y0 + 6 + i * 12.0, 0.45), (0.3, 1.6, 0.12), floor_lamp)
    rnd = random.Random(seed)
    lit = emit('pod_lit', (0.40, 0.92, 1.0), 1.8)
    off = emit('pod_off', (0.02, 0.05, 0.07), 1.0)
    pod = None
    for side in (-1, 1):
        box(col, (side * 36, mid, 45), (8, length, 90), dark)
        for row in range(rows):
            z = 3.2 + row * 7.0
            box(col, (side * 31.2, mid, z - 2.6), (2.2, length, 0.5), steel)
            for i in range(int(length / 8.0) - 8):
                y = y0 + 8 + i * 8.0 + (row % 2) * 4
                at = (side * 30.9, y, z)  # 要凸出牆面一點：斜著看過去才看得到一顆一顆亮著的艙
                if pod is None:
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=10, ring_count=6, location=at)
                    pod = bpy.context.object
                    lib.move_to([pod], col)
                    pod.data.materials.append(lit)
                    on_mesh = pod.data
                    off_mesh = pod.data.copy()
                    off_mesh.materials[0] = off
                    rim_mesh = pod.data.copy()
                    rim_mesh.materials[0] = steel
                    ob = pod
                else:
                    ob = pod.copy()
                    col.objects.link(ob)
                    ob.location = at
                ob.scale = (1.6, 2.6, 4.6)
                ob.visible_shadow = False
                ob.data = off_mesh if rnd.random() < dark_part else on_mesh
                rim = pod.copy()
                col.objects.link(rim)
                rim.data = rim_mesh
                rim.location = (side * 31.5, y, z)
                rim.scale = (1.0, 3.5, 5.6)
                rim.visible_shadow = False
    far = fog(col, (0, mid, 0), radius=length / 2, height=80, color=(0.45, 0.9, 1.0), glow=0.012, noise_scale=0.3, falloff=False, thickness=0.03)
    far.outputs[0].default_value = haze
    near = fog(col, (0, mid, 0), radius=length / 2, height=5.0, color=(0.55, 0.92, 1.0), glow=0.08, noise_scale=0.6, falloff=False, thickness=0.06)
    near.outputs[0].default_value = low
    deep = fog(col, (0, y0 + 560, 0), radius=150, height=95, color=(0.50, 0.92, 1.0), glow=0.10, noise_scale=0.25, seed=3.0, thickness=0.10)
    deep.outputs[0].default_value = 1.0
    box(col, (0, y0 + 650, 45), (90, 1.0, 100), emit('canyon_end', (0.13, 0.30, 0.34), 1.0))
    return {'steel': steel, 'dark': dark, 'lit': lit}


def strength(material, keys):
    """發光材質的亮度打關鍵格。keys：[(整段的第幾格, 亮度)]"""
    node = next(n for n in material.node_tree.nodes if n.type == 'EMISSION')
    for f, v in keys:
        node.inputs['Strength'].default_value = v
        node.inputs['Strength'].keyframe_insert('default_value', frame=f)


def fog(col, loc, radius, height, color=(0.75, 0.90, 1.0), glow=0.5, noise_scale=1.2, falloff=True, seed=0.0, thickness=0.09):
    """一團真的霧（體積，不是半透明的片）：扁的圓柱，裡面的濃度是雜訊，越高越稀；falloff 是越靠邊越稀（看不到圓柱的邊）。
    回傳濃度的數值節點（預設 0，打關鍵格讓霧漫出來）。用了這個，算圖設定要開體積（呼叫 volumetrics()）"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1.0, depth=1.0, location=(loc[0], loc[1], loc[2] + height / 2))
    o = bpy.context.object
    lib.move_to([o], col)
    o.scale = (radius, radius, height)
    o.visible_shadow = False
    m = bpy.data.materials.new('fog')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    co = nt.nodes.new('ShaderNodeTexCoord')
    xyz = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(co.outputs['Object'], xyz.inputs[0])
    low = nt.nodes.new('ShaderNodeMapRange')  # 圓柱自己的座標：z 從 -0.5（地面）到 0.5（頂）
    low.inputs['From Min'].default_value = -0.5
    low.inputs['From Max'].default_value = 0.5
    low.inputs['To Min'].default_value = 1.0
    low.inputs['To Max'].default_value = 0.0
    nt.links.new(xyz.outputs['Z'], low.inputs['Value'])
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (seed * 3.1, seed * 1.7, 0)
    mp.inputs['Scale'].default_value = (radius, radius, height)  # 換回公尺，雜訊的大小才不會跟著圓柱的大小變
    nt.links.new(co.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = noise_scale * 0.25
    nz.inputs['Detail'].default_value = 3
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    thick = nt.nodes.new('ShaderNodeMapRange')
    thick.inputs['From Min'].default_value = 0.30
    thick.inputs['From Max'].default_value = 0.72
    nt.links.new(nz.outputs['Fac'], thick.inputs['Value'])
    val = nt.nodes.new('ShaderNodeValue')
    val.name = 'density'
    val.outputs[0].default_value = 0.0
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(low.outputs['Result'], mul.inputs[0])
    nt.links.new(thick.outputs['Result'], mul.inputs[1])
    last = mul.outputs[0]
    if falloff:
        grad = nt.nodes.new('ShaderNodeTexGradient')
        grad.gradient_type = 'SPHERICAL'
        flat2 = nt.nodes.new('ShaderNodeMapping')
        flat2.inputs['Scale'].default_value = (1.0, 1.0, 0.0)
        nt.links.new(co.outputs['Object'], flat2.inputs['Vector'])
        nt.links.new(flat2.outputs[0], grad.inputs['Vector'])
        edge = nt.nodes.new('ShaderNodeMath')
        edge.operation = 'MULTIPLY'
        nt.links.new(last, edge.inputs[0])
        nt.links.new(grad.outputs['Fac'], edge.inputs[1])
        last = edge.outputs[0]
    dens = nt.nodes.new('ShaderNodeMath')
    dens.operation = 'MULTIPLY'
    nt.links.new(last, dens.inputs[0])
    nt.links.new(val.outputs[0], dens.inputs[1])
    thin = nt.nodes.new('ShaderNodeMath')  # 數值 1 大約是「隔著十幾公尺還看得到後面」的薄霧
    thin.operation = 'MULTIPLY'
    thin.inputs[1].default_value = thickness
    nt.links.new(dens.outputs[0], thin.inputs[0])
    shine = nt.nodes.new('ShaderNodeMath')  # 自己發的光要跟著濃度走，不然沒有霧的地方也是一整塊白的
    shine.operation = 'MULTIPLY'
    shine.inputs[1].default_value = glow
    nt.links.new(thin.outputs[0], shine.inputs[0])
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (*color, 1)
    vol.inputs['Emission Color'].default_value = (*color, 1)
    nt.links.new(thin.outputs[0], vol.inputs['Density'])
    nt.links.new(shine.outputs[0], vol.inputs['Emission Strength'])
    nt.links.new(vol.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Volume'])
    o.data.materials.append(m)
    FOG_OF[nt.as_pointer()] = o
    return val


# fog() 做出來的那團霧的物件（要把霧掛在會動的東西上的時候用）：FOG_OF[回傳的節點.id_data.as_pointer()]
FOG_OF = {}


def volumetrics(far=140.0, samples=64):
    """有用到 fog() 的段落要呼叫：把 Eevee 的體積設定調到夠細"""
    ee = bpy.context.scene.eevee
    for name, value in (('volumetric_tile_size', '4'), ('volumetric_samples', samples), ('volumetric_end', far), ('volumetric_start', 1.0), ('use_volumetric_shadows', False), ('volumetric_sample_distribution', 0.7)):
        try:
            setattr(ee, name, value)
        except (AttributeError, TypeError) as err:
            print('VOLUME setting %s skipped: %s' % (name, err))


def rope(col, a, b, mat, width=0.12):
    """兩個物件之間拉一條會跟著動的纜繩（a、b 是物件，誰移動纜繩都跟著伸縮）"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=width, depth=1.0, location=(0, 0, 0))
    o = bpy.context.object
    lib.move_to([o], col)
    for v in o.data.vertices:  # 圓柱原本沿著 Z、中心在原點；改成沿著 +Y、從 0 到 1（Stretch To 是拉 Y 軸）
        v.co = (v.co.x, v.co.z + 0.5, -v.co.y)
    o.data.materials.append(mat)
    o.visible_shadow = False
    at = o.constraints.new('COPY_LOCATION')
    at.target = a
    to = o.constraints.new('STRETCH_TO')
    to.target = b
    to.rest_length = 1.0
    to.volume = 'NO_VOLUME'
    return o


def sag_rope(col, a, b, mat, width=0.12, sag=2.0, parts=5):
    """兩個物件之間一條中間垂下來的纜繩（一節一節接起來的；兩頭誰移動都跟著）。sag 是中間垂多少公尺"""
    joints = [a]
    for i in range(1, parts):
        t = i / parts
        mid = bpy.data.objects.new('rope_mid', None)
        col.objects.link(mid)
        first = mid.constraints.new('COPY_LOCATION')
        first.target = a
        second = mid.constraints.new('COPY_LOCATION')  # 影響力 t：停在兩頭連線上 t 的位置
        second.target = b
        second.influence = t
        low = bpy.data.objects.new('rope_low', None)
        col.objects.link(low)
        low.parent = mid
        low.location = (0, 0, -sag * 4 * t * (1 - t))
        joints.append(low)
    joints.append(b)
    return [rope(col, p, q, mat, width) for p, q in zip(joints, joints[1:])]


def sparks(col, loc, f0, f1, count=7, reach=2.2, color=(1.0, 0.62, 0.18), power=9000, seed=1, size=1.0):
    """一處一直在噴的火花（纜繩絞進船身的地方）：幾顆發光的小球每兩格換一次位置和大小，加一盞忽明忽暗的燈。
    size 是小球大小的倍數：鏡頭離得近的時候調小，不然看得出是一顆一顆六角形的球"""
    rnd = random.Random(seed)
    hot = emit('spark', color, 5.0)
    for _ in range(count):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.22 * reach / 2.2 * size, location=loc)
        o = bpy.context.object
        lib.move_to([o], col)
        o.data.materials.append(hot)
        o.visible_shadow = False
        for f in range(f0, f1 + 1, 2):
            on = rnd.random() < 0.6
            k = rnd.uniform(0.5, 1.6) if on else 0.0
            o.location = Vector(loc) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.4, 1.2))) * reach * rnd.random()
            o.scale = (k, k, k)
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('scale', frame=f)
    data = bpy.data.lights.new('spark', 'POINT')
    data.color = color
    data.use_shadow = False
    ob = bpy.data.objects.new('spark', data)
    ob.location = Vector(loc) + Vector((0, 0, 1.0))
    col.objects.link(ob)
    flash = halo(col, loc, size=reach * 0.55, color=color, alpha=0.8)  # 火花中心一團忽大忽小的光
    for f in range(f0, f1 + 1, 2):
        k = rnd.uniform(0.15, 1.0)
        data.energy = power * k
        data.keyframe_insert('energy', frame=f)
        flash.scale = (k, k, k)
        flash.keyframe_insert('scale', frame=f)
    return ob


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


def fill(col, direction, energy=1.0, color=(0.6, 0.72, 1.0), shadow=False):
    """補光（隧道、室內用）。預設不投影；牆本身不投影的佈景（tunnel）可以開 shadow，機體的影子才會落在地上"""
    ob = lib.sun(col, direction, energy=energy, color=color)
    ob.data.use_shadow = shadow
    return ob


def pace(actor, action, start, end, loc, facing, speed, slow=1.6, phase=0.0, lift=0.0):
    """原地的走路／跑步循環配上往前移動（四足的機體用；Actor.walk 是照人形機體的步幅算速度的）。
    start、end 是鏡頭裡的格數，speed 是公尺／秒，slow 是循環放慢的倍數，lift 是把根部抬高多少（綁好骨架的四足原點在身體中間）"""
    ad = actor.arm.animation_data
    a0, a1 = action.frame_range
    st = ad.nla_tracks.new().strips.new(action.name, int(actor.shot.f0 + start), action)
    st.action_slot = action.slots[0]
    st.scale = slow
    st.repeat = (end - start) / ((a1 - a0) * slow) + 2
    st.frame_start = actor.shot.f0 + start - phase * (a1 - a0) * slow
    st.extrapolation = 'HOLD_FORWARD' if len(ad.nla_tracks) > 1 else 'HOLD'
    at = Vector(loc) + Vector((0, 0, lift))
    d = Vector(facing).normalized()
    actor.place(at, facing, frame=start)
    actor.place(at + d * speed * (end - start) / lib.FPS, facing, frame=end)
    return actor
