"""LatchLore Blender library: materials, primitives, Rivet (host), Latch Lab (home base), props, render setup.
Pure bpy/bmesh, no bpy.ops, so it runs headless on Kaggle (GPU) and in the cloud workspace (CPU preview).
Units are meters, Z is up, the camera looks toward +Y and Rivet faces -Y."""
import bpy, bmesh, math, os, glob
from mathutils import Vector, Matrix, Euler

R = math.radians


def lin(hexstr, a=1.0):
    """sRGB hex -> linear RGBA."""
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (a,)


NAVY, DEEP, AMBER, STEEL, WHITE, CYAN = "#061E46", "#000B1B", "#F59E0B", "#B8BEC7", "#F0F3F7", "#3FD0FF"

# ---------------------------------------------------------------- scene / render

def reset():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights,
                 bpy.data.cameras, bpy.data.images, bpy.data.worlds):
        for b in list(coll):
            coll.remove(b)
    return bpy.context.scene


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def setup_render(scene, w=1080, h=1920, samples=24, gpu=False, exposure=0.0):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.05
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = 4
    c.diffuse_bounces = 2
    c.glossy_bounces = 3
    c.transmission_bounces = 3
    c.transparent_max_bounces = 6
    if gpu:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = t
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                c.device = "GPU"
                break
            except Exception:
                pass
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = exposure


def world_hdri(scene, name="interior", strength=0.5, rot=0.0, path=None):
    """Bundled Blender studio-light HDRIs for previews; pass `path` to a CC0 Poly Haven .hdr on Kaggle."""
    if path is None:
        hits = glob.glob(os.path.join(os.path.dirname(bpy.__file__), "..", "..", "..", "datafiles", "studiolights", "world", name + ".exr"))
        hits = hits or glob.glob(f"/usr/**/datafiles/studiolights/world/{name}.exr", recursive=True)
        path = hits[0]
    w = bpy.data.worlds.new("world")
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(path)
    mp = nt.nodes.new("ShaderNodeMapping")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value = (0, 0, rot)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = w


def camera(scene, loc, target, lens=50, fstop=None, focus=None):
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    o = link(bpy.data.objects.new("cam", cam))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if fstop:
        cam.dof.use_dof = True
        cam.dof.aperture_fstop = fstop
        cam.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    scene.camera = o
    return o


def area(name, loc, target, size, power, color=(1, 1, 1), size_y=None):
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.color, l.size = power, color, size
    if size_y:
        l.shape, l.size_y = "RECTANGLE", size_y
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o

# ---------------------------------------------------------------- materials

def _mat(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return m, nt, b


def _noise_bump(nt, b, scale, strength, stretch=(1, 1, 1), rough=None, detail=6):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = 0.01
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if rough:
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rough
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return nz


_cache = {}


def mat(kind):
    if kind in _cache and _cache[kind].name in bpy.data.materials:
        return _cache[kind]
    m, nt, b = _mat("LL_" + kind)
    I = b.inputs
    if kind == "steel":            # brushed steel: stretched noise drives roughness + fine bump
        I["Base Color"].default_value = lin("#C4C9D1"); I["Metallic"].default_value = 1
        I["Anisotropic"].default_value = 0.5
        _noise_bump(nt, b, 60, 0.06, stretch=(1, 1, 40), rough=(0.22, 0.42))
    elif kind == "dark":           # dark anodized joints / frames
        I["Base Color"].default_value = lin("#1B1F26"); I["Metallic"].default_value = 1
        _noise_bump(nt, b, 90, 0.05, rough=(0.35, 0.5))
    elif kind == "rubber":
        I["Base Color"].default_value = lin("#050506"); I["Specular IOR Level"].default_value = 0.25
        _noise_bump(nt, b, 220, 0.25, rough=(0.78, 0.95))
    elif kind == "navy":           # painted panel with clear coat
        I["Base Color"].default_value = lin(NAVY); I["Roughness"].default_value = 0.35
        I["Coat Weight"].default_value = 0.6; I["Coat Roughness"].default_value = 0.1
        _noise_bump(nt, b, 400, 0.02)
    elif kind == "wall":
        I["Base Color"].default_value = lin("#06235A"); I["Roughness"].default_value = 0.55
        _noise_bump(nt, b, 30, 0.08, rough=(0.45, 0.7))
    elif kind == "amber_paint":
        I["Base Color"].default_value = lin(AMBER); I["Roughness"].default_value = 0.4
        I["Coat Weight"].default_value = 0.4
    elif kind == "white":
        I["Base Color"].default_value = lin(WHITE); I["Roughness"].default_value = 0.45
    elif kind == "glass_dark":     # Rivet's face plate
        I["Base Color"].default_value = lin("#04070D"); I["Roughness"].default_value = 0.08
        I["Coat Weight"].default_value = 1.0
    elif kind == "concrete":       # sealed shop floor
        nz = _noise_bump(nt, b, 3.5, 0.12, rough=(0.25, 0.6), detail=10)
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = lin("#1E2228"); cr.color_ramp.elements[1].color = lin("#3E444D")
        nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], I["Base Color"])
    elif kind == "plate":          # dark steel floor plate
        I["Base Color"].default_value = lin("#2A2E35"); I["Metallic"].default_value = 1
        _noise_bump(nt, b, 14, 0.5, rough=(0.3, 0.6))
    elif kind in ("amber_glow", "amber_soft", "cyan_glow", "white_glow"):
        col = {"amber_glow": AMBER, "amber_soft": AMBER, "cyan_glow": CYAN, "white_glow": WHITE}[kind]
        I["Base Color"].default_value = lin(col); I["Emission Color"].default_value = lin(col)
        I["Emission Strength"].default_value = {"amber_glow": 10, "amber_soft": 6, "cyan_glow": 4, "white_glow": 5}[kind]
    elif kind == "air":            # pressurised air in a cutaway
        I["Base Color"].default_value = lin("#1D7FB3"); I["Emission Color"].default_value = lin(CYAN)
        I["Emission Strength"].default_value = 0.6; I["Roughness"].default_value = 0.6
    elif kind in ("xray", "xray_dim"):           # hologram: bright fresnel rim, see-through body
        nt.nodes.remove(b)
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.22
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin(CYAN); em.inputs["Strength"].default_value = 1.8 if kind == "xray" else 0.35
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lw.outputs["Facing"], mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    _cache[kind] = m
    return m

# ---------------------------------------------------------------- primitives

def _finish(bm, name, material, smooth_angle=40, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0) < R(smooth_angle)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    if material:
        me.materials.append(mat(material) if isinstance(material, str) else material)
    o.parent, o.location, o.rotation_euler = parent, loc, rot
    return o


def box(name, size, material, bevel=0.0, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    o = _finish(bm, name, material, **kw)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 4; md.limit_method = "ANGLE"
    return o


def cyl(name, r, length, material, r2=None, segs=40, along="z", origin="center", bevel=0.0, **kw):
    """Cylinder/cone. origin='top' hangs it below the origin (for limbs)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=length)
    if origin == "top":
        bmesh.ops.translate(bm, vec=(0, 0, -length / 2), verts=bm.verts)
    if along == "x":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(R(90), 3, "Y"), verts=bm.verts)
    elif along == "y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(R(90), 3, "X"), verts=bm.verts)
    o = _finish(bm, name, material, **kw)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 3; md.limit_method = "ANGLE"
    return o


def ball(name, r, material, scale=(1, 1, 1), **kw):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=r)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    return _finish(bm, name, material, smooth_angle=180, **kw)


def torus(name, R_, r, material, segs=64, rs=14, along="z", **kw):
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        rings.append([bm.verts.new(((R_ + r * math.cos(b)) * math.cos(a), (R_ + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
                      for b in (2 * math.pi * j / rs for j in range(rs))])
    for i in range(segs):
        for j in range(rs):
            bm.faces.new((rings[i][j], rings[(i + 1) % segs][j], rings[(i + 1) % segs][(j + 1) % rs], rings[i][(j + 1) % rs]))
    if along == "x":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(R(90), 3, "Y"), verts=bm.verts)
    elif along == "y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(R(90), 3, "X"), verts=bm.verts)
    return _finish(bm, name, material, smooth_angle=180, **kw)


def lathe(name, profile, material, a0=0.0, sweep=360.0, steps=120, **kw):
    """Revolve a closed (radius, z) profile around Z. With sweep < 360 the two cut faces are capped (cutaways)."""
    bm = bmesh.new()
    full = sweep >= 359.9
    n = steps if full else steps + 1
    rings = []
    for i in range(n):
        a = R(a0 + sweep * i / steps)
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in profile])
    m = len(profile)
    for i in range(n - 1 if not full else n):
        nx = (i + 1) % n
        for j in range(m):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % m], rings[nx][(j + 1) % m], rings[nx][j]))
    if not full:
        f0 = bm.faces.new(rings[0][::-1]); f1 = bm.faces.new(rings[-1])
        bmesh.ops.triangulate(bm, faces=[f0, f1], ngon_method="EAR_CLIP")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(bm, name, material, smooth_angle=35, **kw)


def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None))
    o.empty_display_size = 0.05
    o.parent, o.location, o.rotation_euler = parent, loc, tuple(R(a) for a in rot)
    return o


def text(name, body, size, material, font_path=None, extrude=0.01, align="CENTER", **kw):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = body, size, extrude, align, "CENTER"
    if font_path and os.path.exists(font_path):
        cu.font = bpy.data.fonts.load(font_path, check_existing=True)
    o = link(bpy.data.objects.new(name, cu))
    cu.materials.append(mat(material) if isinstance(material, str) else material)
    o.parent = kw.get("parent"); o.location = kw.get("loc", (0, 0, 0)); o.rotation_euler = kw.get("rot", (0, 0, 0))
    return o


def arrow(name, start, end, material="white_glow", r=0.006, head=0.03, parent=None):
    s, e = Vector(start), Vector(end)
    d = e - s
    L = d.length
    root = link(bpy.data.objects.new(name, None))
    root.parent, root.location = parent, s
    root.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    cyl(name + "_s", r, L - head, material, segs=12, parent=root, loc=(0, 0, (L - head) / 2))
    cyl(name + "_h", r * 2.8, head, material, r2=0.0, segs=16, parent=root, loc=(0, 0, L - head / 2))
    return root

# ---------------------------------------------------------------- Rivet, the host

RIVET_POSES = {
    "stand": {},
    "wave": {"shoulder_R": (0, -125, 0), "elbow_R": (0, -45, 0), "shoulder_L": (-12, 14, 0), "elbow_L": (-25, 0, 0), "head": (0, -8, 8)},
    "present": {"shoulder_R": (-35, -62, 0), "elbow_R": (-30, -10, 0), "shoulder_L": (-8, 12, 0), "elbow_L": (-70, 0, 0), "head": (4, 0, -22)},
    "pedal": {"hip_R": (-62, 0, 0), "knee_R": (70, 0, 0), "ankle_R": (-22, 0, 0), "shoulder_L": (-10, 10, 0), "shoulder_R": (-10, -10, 0), "head": (20, 0, 0)},
    "shrug": {"shoulder_R": (0, -40, 0), "elbow_R": (-110, 0, 30), "shoulder_L": (0, 40, 0), "elbow_L": (-110, 0, -30), "head": (0, 10, 0)},
}


def build_rivet(pose="stand", loc=(0, 0, 0), rot_z=0.0, font_path=None):
    """Brushed-steel crash-test robot, ~1.63 m. Returns (root, joints). R = screen-right arm (+X)."""
    P = dict(RIVET_POSES.get(pose, {})) if isinstance(pose, str) else dict(pose)
    root = empty("rivet", loc=loc, rot=(0, 0, rot_z))
    J = {}

    def joint(n, parent, at):
        J[n] = empty("j_" + n, parent, at, P.get(n, (0, 0, 0)))
        return J[n]

    def ring(parent, r, along="z", at=(0, 0, 0)):
        torus("ring", r, 0.011, "amber_glow", along=along, parent=parent, loc=at)

    # pelvis, waist, torso
    box("pelvis", (0.30, 0.19, 0.15), "dark", bevel=0.04, parent=root, loc=(0, 0, 0.86))
    cyl("waist", 0.075, 0.08, "dark", parent=root, loc=(0, 0, 0.965))
    torus("waist_ring", 0.078, 0.009, "amber_glow", parent=root, loc=(0, 0, 0.965))
    chest = joint("chest", root, (0, 0, 1.0))
    box("torso", (0.42, 0.24, 0.38), "steel", bevel=0.07, parent=chest, loc=(0, 0, 0.19))
    box("panel", (0.24, 0.02, 0.20), "navy", bevel=0.02, parent=chest, loc=(0, -0.118, 0.21))
    text("L", "L", 0.17, "amber_glow", font_path, extrude=0.004, parent=chest, loc=(0.004, -0.131, 0.21), rot=(R(90), 0, 0))
    for sx in (-1, 1):
        cyl("bolt", 0.012, 0.012, "dark", along="y", parent=chest, loc=(sx * 0.165, -0.118, 0.34))
    # head
    cyl("neck", 0.042, 0.07, "dark", parent=chest, loc=(0, 0, 0.405))
    head = joint("head", chest, (0, 0, 0.44))
    box("skull", (0.27, 0.23, 0.22), "steel", bevel=0.085, parent=head, loc=(0, 0, 0.12))
    box("face", (0.215, 0.03, 0.15), "glass_dark", bevel=0.045, parent=head, loc=(0, -0.106, 0.122))
    cyl("eye", 0.043, 0.012, "amber_glow", along="y", parent=head, loc=(0, -0.122, 0.125))
    torus("eye_ring", 0.055, 0.008, "steel", along="y", parent=head, loc=(0, -0.124, 0.125))
    for sx in (-1, 1):
        cyl("ear", 0.045, 0.03, "dark", along="x", parent=head, loc=(sx * 0.14, 0, 0.12), bevel=0.006)
        torus("ear_ring", 0.03, 0.007, "amber_glow", along="x", parent=head, loc=(sx * 0.157, 0, 0.12))
    cyl("antenna", 0.006, 0.09, "dark", parent=head, loc=(0.07, 0.02, 0.27))
    ball("antenna_tip", 0.014, "amber_glow", parent=head, loc=(0.07, 0.02, 0.32))
    # arms
    for side, sx in (("R", 1), ("L", -1)):
        sh = joint("shoulder_" + side, chest, (sx * 0.262, 0, 0.30))
        ball("shoulder", 0.072, "dark", parent=sh)
        ring(sh, 0.066, along="x", at=(sx * 0.03, 0, 0))
        cyl("upper", 0.04, 0.27, "steel", origin="top", parent=sh, loc=(0, 0, -0.03), bevel=0.008)
        el = joint("elbow_" + side, sh, (0, 0, -0.31))
        ball("elbow", 0.05, "dark", parent=el)
        cyl("fore", 0.036, 0.25, "steel", r2=0.046, origin="top", parent=el, loc=(0, 0, -0.03), bevel=0.008)
        torus("wrist_ring", 0.047, 0.008, "amber_glow", parent=el, loc=(0, 0, -0.285))
        wr = joint("wrist_" + side, el, (0, 0, -0.30))
        box("palm", (0.075, 0.045, 0.085), "dark", bevel=0.018, parent=wr, loc=(0, 0, -0.045))
        for k in range(3):
            box("finger", (0.02, 0.03, 0.06), "dark", bevel=0.008, parent=wr, loc=((k - 1) * 0.026, 0, -0.11))
        box("thumb", (0.022, 0.03, 0.05), "dark", bevel=0.008, parent=wr, loc=(-sx * 0.05, -0.005, -0.05), rot=(0, sx * R(30), 0))
    # legs
    for side, sx in (("R", 1), ("L", -1)):
        hip = joint("hip_" + side, root, (sx * 0.105, 0, 0.80))
        ball("hip", 0.065, "dark", parent=hip)
        cyl("thigh", 0.055, 0.31, "steel", r2=0.062, origin="top", parent=hip, loc=(0, 0, -0.035), bevel=0.01)
        kn = joint("knee_" + side, hip, (0, 0, -0.37))
        ball("knee", 0.058, "dark", parent=kn)
        ring(kn, 0.052, along="x", at=(0, 0, 0))
        cyl("shin", 0.044, 0.29, "steel", r2=0.054, origin="top", parent=kn, loc=(0, 0, -0.035), bevel=0.01)
        an = joint("ankle_" + side, kn, (0, 0, -0.35))
        ball("ankle", 0.045, "dark", parent=an)
        box("foot_top", (0.12, 0.25, 0.055), "steel", bevel=0.025, parent=an, loc=(0, -0.045, -0.035))
        box("sole", (0.128, 0.265, 0.03), "rubber", bevel=0.012, parent=an, loc=(0, -0.045, -0.068))
    return root, J

# ---------------------------------------------------------------- Latch Lab (home base)

def build_latch_lab(font_path=None, sign=True):
    """Navy workshop-lab with steel trim, amber light strips and the ring emblem. ~9 m wide, back wall at y=3.4."""
    root = empty("latch_lab")
    box("floor", (16, 16, 0.1), "concrete", parent=root, loc=(0, 0, -0.05))
    box("back", (16, 0.2, 5), "wall", parent=root, loc=(0, 3.5, 2.5))
    box("left", (0.2, 16, 5), "wall", parent=root, loc=(-4.6, 0, 2.5))
    box("right", (0.2, 16, 5), "wall", parent=root, loc=(4.6, 0, 2.5))
    for i in range(-3, 4):                                        # steel pilasters
        box("pil", (0.10, 0.08, 5), "steel", bevel=0.01, parent=root, loc=(i * 1.3, 3.37, 2.5))
    box("skirt", (16, 0.06, 0.5), "dark", parent=root, loc=(0, 3.38, 0.25))
    box("led_low", (9.2, 0.03, 0.035), "amber_glow", parent=root, loc=(0, 3.34, 0.52))
    box("led_high", (9.2, 0.03, 0.035), "amber_glow", parent=root, loc=(0, 3.34, 3.2))
    # ring emblem on the wall (echoes the logo)
    torus("emblem", 0.62, 0.07, "steel", along="y", parent=root, loc=(0, 3.3, 1.75))
    torus("emblem_glow", 0.60, 0.03, "amber_glow", along="y", parent=root, loc=(0, 3.37, 1.75))
    if sign:
        text("sign", "LATCH LAB", 0.46, "amber_soft", font_path, extrude=0.02, parent=root, loc=(0, 3.29, 2.78), rot=(R(90), 0, 0))
    # workbench (screen right) and shelf (screen left)
    bench = empty("bench", root, (2.6, 2.7, 0))
    box("top", (1.9, 0.7, 0.06), "steel", bevel=0.01, parent=bench, loc=(0, 0, 0.92))
    box("drawers", (1.8, 0.62, 0.5), "navy", bevel=0.015, parent=bench, loc=(0, 0, 0.62))
    for x in (-0.6, 0, 0.6):
        box("handle", (0.3, 0.02, 0.025), "steel", parent=bench, loc=(x, -0.33, 0.7))
    for x in (-0.88, 0.88):
        for y in (-0.3, 0.3):
            box("leg", (0.06, 0.06, 0.9), "dark", parent=bench, loc=(x, y, 0.45))
    cyl("can", 0.07, 0.2, "amber_paint", parent=bench, loc=(-0.6, 0.1, 1.05), bevel=0.01)
    box("case", (0.4, 0.28, 0.16), "dark", bevel=0.02, parent=bench, loc=(0.35, 0.05, 1.03))
    torus("spare_ring", 0.16, 0.025, "steel", parent=bench, loc=(-0.15, -0.1, 0.975))
    shelf = empty("shelf", root, (-3.2, 3.0, 0))
    for z in (0.5, 1.2, 1.9):
        box("board", (1.6, 0.5, 0.04), "steel", parent=shelf, loc=(0, 0, z))
    for x in (-0.78, 0.78):
        for y in (-0.22, 0.22):
            box("post", (0.05, 0.05, 2.3), "dark", parent=shelf, loc=(x, y, 1.15))
    for i, (x, z, m) in enumerate([(-0.45, 0.68, "navy"), (0.3, 0.66, "dark"), (-0.2, 1.38, "dark"), (0.45, 1.4, "navy"), (-0.4, 2.08, "amber_paint")]):
        box("crate", (0.5, 0.38, 0.3 if i % 2 else 0.26), m, bevel=0.02, parent=shelf, loc=(x, 0, z))
    return root


def lab_lights(key_target=(0, 0, 1.1), key_power=420):
    area("key", (-2.6, -3.4, 3.4), key_target, 2.2, key_power, (1.0, 0.95, 0.88))
    area("fill", (3.2, -3.0, 1.8), key_target, 3.0, key_power * 0.3, (0.75, 0.85, 1.0))
    area("rim", (2.2, 2.6, 3.2), key_target, 1.2, key_power * 0.9, (1.0, 0.72, 0.35))
    area("top", (0, 0.5, 4.6), (0, 0.5, 0), 5.0, key_power * 0.3, (0.9, 0.95, 1.0))

# ---------------------------------------------------------------- props

TIRE_PROFILE = [(0.290, -0.110), (0.330, -0.135), (0.400, -0.150), (0.465, -0.143), (0.505, -0.128), (0.520, -0.105),
                (0.524, 0.0), (0.520, 0.105), (0.505, 0.128), (0.465, 0.143), (0.400, 0.150), (0.330, 0.135), (0.290, 0.110),
                (0.300, 0.086), (0.335, 0.108), (0.400, 0.124), (0.460, 0.116), (0.488, 0.100), (0.497, 0.075),
                (0.497, -0.075), (0.488, -0.100), (0.460, -0.116), (0.400, -0.124), (0.335, -0.108), (0.300, -0.086)]
RIM_PROFILE = [(0.318, -0.128), (0.318, -0.114), (0.292, -0.110), (0.287, -0.062), (0.262, -0.042), (0.262, 0.022),
               (0.287, 0.052), (0.292, 0.110), (0.318, 0.114), (0.318, 0.128), (0.276, 0.128), (0.276, 0.072),
               (0.100, 0.072), (0.100, 0.044), (0.247, 0.044), (0.247, -0.052), (0.272, -0.078), (0.276, -0.128)]
AIR_PROFILE = [(0.292, -0.084), (0.335, -0.106), (0.400, -0.122), (0.460, -0.114), (0.486, -0.099), (0.495, -0.075),
               (0.495, 0.075), (0.486, 0.099), (0.460, 0.114), (0.400, 0.122), (0.335, 0.106), (0.292, 0.084),
               (0.289, 0.050), (0.264, 0.022), (0.264, -0.042), (0.289, -0.062)]


def build_wheel(cutaway=True, xray=False, loc=(0, 0, 0.95), wedge=180.0, arrows=True):
    """Truck wheel, axis along world X. With cutaway the wedge facing the camera (-Y, up) is removed
    and the air cavity shows pressure arrows. Returns (root, anchors) with world-space callout anchors."""
    root = empty("wheel", loc=loc, rot=(0, 90, 0))          # local Z -> world X
    a0, sweep = (270 + wedge / 2, 360 - wedge) if cutaway else (0, 360)   # wedge opens toward the camera (-Y)
    tm, rm = ("xray_dim", "xray") if xray else ("rubber", "steel")
    lathe("tire", TIRE_PROFILE, tm, a0, sweep, parent=root)
    lathe("rim", RIM_PROFILE, rm, a0, sweep, parent=root)
    ringp = [(0.322 + 0.013 * math.cos(2 * math.pi * k / 12), -0.131 + 0.013 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    lathe("lock_ring", ringp, "amber_glow" if xray else "amber_paint", a0, sweep, parent=root)
    cyl("hub", 0.10, 0.12, "xray" if xray else "dark", parent=root, loc=(0, 0, 0.04), bevel=0.01)
    for i in range(8):
        a = 2 * math.pi * i / 8
        cyl("lug", 0.014, 0.03, "xray" if xray else "steel", segs=6, parent=root, loc=(0.17 * math.cos(a), 0.17 * math.sin(a), 0.085))
    anchors = {}
    if cutaway and not xray:
        lathe("air", AIR_PROFILE, "air", a0 + 0.15, sweep - 0.3, parent=root)
        if arrows:
            for th, sgn in ((a0 + sweep, 1), (a0, -1)):       # the two cut faces
                t = R(th)
                er = Vector((math.cos(t), math.sin(t), 0)); ez = Vector((0, 0, 1))
                n = Vector((-math.sin(t), math.cos(t), 0)) * sgn
                c = er * 0.395
                for k in range(6):
                    b = 2 * math.pi * (k + 0.5) / 6
                    d = er * math.cos(b) + ez * math.sin(b)
                    reach = 0.072 if abs(math.sin(b)) > 0.6 else 0.088
                    arrow("press", c + d * 0.02 + n * 0.008, c + d * reach + n * 0.008, parent=root, r=0.006, head=0.03)
        t = R(a0 + sweep)
        er = Vector((math.cos(t), math.sin(t), 0))
        bpy.context.view_layer.update()
        mw = root.matrix_world
        anchors = {"air": mw @ (er * 0.395), "tire": mw @ (er * 0.515 + Vector((0, 0, 0.06))),
                   "rim": mw @ (er * 0.27), "lock_ring": mw @ (er * 0.322 + Vector((0, 0, -0.131)))}
    return root, anchors


def build_wheel_stand(loc=(0, 0, 0)):
    root = empty("stand", loc=loc)
    cyl("axle", 0.035, 0.9, "dark", along="x", parent=root, loc=(0, 0, 0.95))
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = cyl("leg", 0.022, 1.02, "steel", parent=root, loc=(sx * 0.40, sy * 0.17, 0.48))
            o.rotation_euler = (R(-20) * sy, 0, 0)
        box("foot", (0.08, 0.75, 0.03), "dark", bevel=0.008, parent=root, loc=(sx * 0.40, 0, 0.015))
    return root


def build_gauge(dial_png, loc, value=0.62, scale=1.0, face=(0, 0, 0)):
    """Round pressure gauge facing -Y. `value` 0..1 sweeps the needle over 270 degrees."""
    root = empty("gauge", loc=loc, rot=face)
    root.scale = (scale,) * 3
    cyl("body", 0.105, 0.05, "steel", along="y", parent=root, loc=(0, 0.02, 0), bevel=0.008)
    torus("bezel", 0.10, 0.012, "steel", along="y", parent=root, loc=(0, -0.006, 0))
    m, nt, b = _mat("LL_dial")
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(dial_png)
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.7; b.inputs["Specular IOR Level"].default_value = 0.15
    bm = bmesh.new()
    vs = [bm.verts.new((0.094 * math.cos(t), 0, 0.094 * math.sin(t))) for t in (2 * math.pi * i / 48 for i in range(48))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new()
    for l in f.loops:
        l[uv].uv = (0.5 + l.vert.co.x / 0.188, 0.5 + l.vert.co.z / 0.188)
    bm.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
    d = _finish(bm, "dial", m, parent=root, loc=(0, -0.006, 0))
    piv = empty("needle_pivot", root, (0, -0.012, 0), (0, -135 + 270 * value, 0))
    box("needle", (0.008, 0.004, 0.085), "amber_glow", parent=piv, loc=(0, 0, 0.032))
    cyl("cap", 0.012, 0.008, "dark", along="y", parent=root, loc=(0, -0.014, 0))
    cyl("stem", 0.016, 0.16, "steel", parent=root, loc=(0, 0.02, -0.18))
    return root


def build_pedal(loc=(0, 0, 0), press=0.0):
    """Floor pedal hinged at the heel (dead-man / brake style). press 0..1."""
    root = empty("pedal", loc=loc)
    box("base", (0.22, 0.40, 0.02), "dark", bevel=0.005, parent=root, loc=(0, 0, 0.01))
    cyl("hinge", 0.018, 0.2, "steel", along="x", parent=root, loc=(0, 0.16, 0.035))
    piv = empty("pedal_pivot", root, (0, 0.16, 0.035), (-(24 - 20 * press), 0, 0))
    box("plate", (0.17, 0.34, 0.014), "steel", bevel=0.004, parent=piv, loc=(0, -0.17, 0.012))
    for i in range(7):
        box("rib", (0.15, 0.016, 0.008), "rubber", bevel=0.003, parent=piv, loc=(0, -0.05 - i * 0.04, 0.023))
    cyl("spring", 0.02, 0.09 - 0.05 * press, "amber_paint", parent=root, loc=(0, -0.08, 0.06 - 0.02 * press))
    return root


def project(scene, points):
    """World points -> pixel coordinates in the render (for 2D callouts and captions)."""
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    w, h = scene.render.resolution_x, scene.render.resolution_y
    out = {}
    for k, p in points.items():
        v = world_to_camera_view(scene, scene.camera, Vector(p))
        out[k] = [round(v.x * w), round((1 - v.y) * h)]
    return out


def leg_ik(J, side, ankle_world, foot_pitch=0.0, L1=0.37, L2=0.35):
    """Pose one leg (sagittal plane) so the ankle lands on a world point; foot_pitch in degrees."""
    bpy.context.view_layer.update()
    hip = J["hip_" + side].matrix_world.translation
    dy, dz = ankle_world[1] - hip.y, ankle_world[2] - hip.z
    d = min(math.hypot(dy, dz), L1 + L2 - 1e-4)
    phi_t = math.atan2(dy, -dz)
    alpha = math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))
    knee = math.pi - math.acos((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2))
    hipr = phi_t - alpha
    J["hip_" + side].rotation_euler = (hipr, 0, 0)
    J["knee_" + side].rotation_euler = (knee, 0, 0)
    J["ankle_" + side].rotation_euler = (R(foot_pitch) - hipr - knee, 0, 0)


def show(root, visible):
    """Show/hide an object tree in renders (for cuts between set-ups)."""
    for o in [root] + list(root.children_recursive):
        o.hide_render = not visible
        o.hide_viewport = not visible


def set_pose(J, pose, extra=None):
    """Apply a pose dict (degrees) to Rivet's joints; unspecified joints go to rest. `extra` adds offsets."""
    P = RIVET_POSES.get(pose, {}) if isinstance(pose, str) else pose
    for n, j in J.items():
        r = list(P.get(n, (0, 0, 0)))
        if extra and n in extra:
            r = [a + b for a, b in zip(r, extra[n])]
        j.rotation_euler = tuple(R(a) for a in r)


RIVET_POSES.update({
    "peek": {"chest": (22, 0, -18), "head": (10, 0, -25), "shoulder_R": (-20, -12, 0), "shoulder_L": (-25, 12, 0), "elbow_L": (-60, 0, 0)},
    "duck": {"chest": (38, 0, 20), "head": (25, 0, 30), "shoulder_R": (-150, -25, 0), "elbow_R": (-115, 0, 0), "shoulder_L": (-150, 25, 0),
             "elbow_L": (-115, 0, 0), "hip_R": (-35, 0, 0), "knee_R": (60, 0, 0), "hip_L": (-35, 0, 0), "knee_L": (60, 0, 0)},
    "thumbs": {"shoulder_R": (-70, -20, 0), "elbow_R": (-75, 0, 0), "shoulder_L": (-8, 12, 0), "head": (0, 0, -10)},
    "side": {"shoulder_R": (-10, -14, 0), "shoulder_L": (-10, 14, 0), "elbow_R": (-20, 0, 0), "elbow_L": (-20, 0, 0), "head": (0, 0, 35)},
})


def build_tire_cage(loc=(0, 0, 0), half_x=0.36, half_y=0.62, height=1.3):
    """Steel inflation cage (restraining device). The wheel stands inside with its axis along X."""
    root = empty("cage", loc=loc)
    box("base", (half_x * 2 + 0.16, half_y * 2 + 0.16, 0.03), "dark", bevel=0.008, parent=root, loc=(0, 0, 0.015))
    n = 6
    for i in range(n):
        y = -half_y + 2 * half_y * i / (n - 1)
        for sx in (-1, 1):
            cyl("bar", 0.02, height, "amber_paint", segs=16, parent=root, loc=(sx * half_x, y, height / 2 + 0.03))
        cyl("top", 0.02, half_x * 2, "amber_paint", segs=16, along="x", parent=root, loc=(0, y, height + 0.03))
    for sx in (-1, 1):
        for z in (0.45, 0.9):
            cyl("rail", 0.016, half_y * 2, "steel", segs=16, along="y", parent=root, loc=(sx * half_x, 0, z))
    return root


def build_hose(points, radius=0.012, material="dark"):
    """Air hose through world points (bezier), e.g. from a wall regulator to the valve stem."""
    cu = bpy.data.curves.new("hose", "CURVE")
    cu.dimensions = "3D"; cu.bevel_depth = radius; cu.bevel_resolution = 4
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = link(bpy.data.objects.new("hose", cu)); cu.materials.append(mat(material))
    return o


def danger_strip(loc, length=4.0, width=0.9):
    """Translucent amber floor strip marking the trajectory (the path a rim part would take)."""
    m = bpy.data.materials.get("LL_strip")
    if m is None:
        m, nt, b = _mat("LL_strip")
        b.inputs["Base Color"].default_value = lin(AMBER); b.inputs["Emission Color"].default_value = lin(AMBER)
        b.inputs["Emission Strength"].default_value = 1.5; b.inputs["Alpha"].default_value = 0.45
    return box("trajectory", (length, width, 0.004), m, loc=loc)

# ---------------------------------------------------------------- park lock (002)

def build_park_lock(loc=(0, 0, 1.15), teeth=12, R_out=0.30, R_root=0.245, chipped=False):
    """Parking lock on a display plate, facing -Y. Gear turns about Y ('gear_spin'), pawl pivots about Y ('pawl_pivot').
    Pawl 0 deg = tooth resting in a notch; positive = lifted. Cam slides along X ('cam'). Returns (root, parts)."""
    root = empty("park_lock", loc=loc)
    box("plate", (1.25, 0.04, 1.05), "navy", bevel=0.02, parent=root, loc=(-0.05, 0.16, 0.12))
    box("plate_trim", (1.27, 0.03, 0.02), "amber_glow", parent=root, loc=(-0.05, 0.135, 0.645))
    cyl("post", 0.05, loc[2] - 0.35, "dark", parent=root, loc=(-0.05, 0.16, -(loc[2] - 0.35) / 2 - 0.4))
    box("foot", (0.6, 0.45, 0.04), "dark", bevel=0.01, parent=root, loc=(-0.05, 0.16, -loc[2] + 0.02))
    cyl("shaft", 0.055, 0.5, "steel", along="y", parent=root, loc=(0, 0.0, 0), bevel=0.004)
    torus("shaft_ring", 0.058, 0.008, "amber_glow", along="y", parent=root, loc=(0, -0.2, 0))
    spin = empty("gear_spin", root, (0, 0, 0))
    cyl("hub", R_root, 0.08, "steel", along="y", segs=72, parent=spin, bevel=0.006)
    cyl("hub_face", 0.12, 0.085, "dark", along="y", parent=spin)
    pitch = 2 * math.pi / teeth
    for i in range(teeth):
        a = pitch * i                      # tooth centred at angle a (0 = straight up)
        r = (R_out + R_root) / 2
        box("tooth", (0.06, 0.08, R_out - R_root + 0.01), "steel", bevel=0.006, parent=spin,
            loc=(r * math.sin(a), 0, r * math.cos(a)), rot=(0, a, 0))
    for i in range(6):
        a = math.pi / 3 * i
        cyl("bolt", 0.014, 0.09, "dark", along="y", parent=spin, loc=(0.075 * math.sin(a), 0, 0.075 * math.cos(a)))
    # pawl: pivot left of the gear; arm runs right over the gear; tooth hangs down into the notch at angle -pitch/2
    na = -pitch / 2
    tip = Vector((0.252 * math.sin(na), 0, 0.252 * math.cos(na)))       # just above the notch root
    piv_at = Vector((-0.46, -0.075, 0.34))
    piv = empty("pawl_pivot", root, tuple(piv_at))
    cyl("pivot_pin", 0.03, 0.14, "dark", along="y", parent=root, loc=(piv_at.x, 0.03, piv_at.z))
    arm_len = 0.62
    box("pawl_arm", (arm_len, 0.05, 0.075), "amber_paint", bevel=0.012, parent=piv, loc=(arm_len / 2 - 0.03, 0, 0))
    tx = tip.x - piv_at.x
    tooth_h = piv_at.z - tip.z
    box("pawl_tooth", (0.058, 0.044, tooth_h if not chipped else tooth_h * 0.55), "amber_paint", bevel=0.01, parent=piv,
        loc=(tx, 0, -(tooth_h / 2 if not chipped else tooth_h * 0.275)))
    if chipped:
        box("chip_edge", (0.06, 0.052, 0.012), "steel", parent=piv, loc=(tx, 0, -tooth_h * 0.55))
    cyl("pawl_pin", 0.02, 0.07, "steel", along="y", parent=piv, loc=(0, 0, 0))
    # return spring from pawl arm up to the plate
    for k in range(9):
        torus("spring", 0.022, 0.005, "amber_glow", rs=8, segs=24, parent=root, loc=(-0.1, -0.075, 0.42 + k * 0.018))
    box("spring_tab", (0.06, 0.03, 0.02), "dark", parent=root, loc=(-0.1, -0.075, 0.6))
    # cam: cone on a rod, slides along X above the pawl tail
    cam = empty("cam", root, (0.45, -0.075, 0.43))
    cyl("cam_cone", 0.075, 0.16, "steel", r2=0.02, along="x", parent=cam, loc=(-0.08, 0, 0))
    cyl("cam_rod", 0.016, 0.5, "dark", along="x", parent=cam, loc=(0.25, 0, 0))
    torus("cam_ring", 0.03, 0.006, "amber_glow", along="x", parent=cam, loc=(0.02, 0, 0))
    parts = {"spin": spin, "pawl": piv, "cam": cam, "pitch": pitch, "tip": tip, "piv": piv_at}
    return root, parts


def build_shifter(loc=(0, 0, 0), font_path=None):
    """Console with a P-R-N-D gate and a lever (pivot 'shift_pivot', rot X: P=-22, R=-8, N=6, D=20 deg)."""
    root = empty("shifter", loc=loc)
    box("console", (0.36, 0.62, 0.86), "navy", bevel=0.04, parent=root, loc=(0, 0, 0.43))
    box("top", (0.38, 0.64, 0.04), "dark", bevel=0.012, parent=root, loc=(0, 0, 0.88))
    box("slot", (0.03, 0.42, 0.01), "glass_dark", parent=root, loc=(0, 0, 0.902))
    box("led", (0.37, 0.02, 0.02), "amber_glow", parent=root, loc=(0, -0.32, 0.8))
    for k, (ch, y) in enumerate((("P", 0.16), ("R", 0.055), ("N", -0.05), ("D", -0.155))):
        text("gate_" + ch, ch, 0.085, "white_glow", font_path, extrude=0.003, parent=root, loc=(0.11, y, 0.93), rot=(R(55), 0, 0))
    piv = empty("shift_pivot", root, (0, 0, 0.9))
    cyl("stalk", 0.016, 0.26, "steel", parent=piv, loc=(0, 0, 0.13))
    ball("knob", 0.045, "dark", scale=(1, 1, 1.25), parent=piv, loc=(0, 0, 0.29))
    torus("knob_ring", 0.044, 0.006, "amber_glow", parent=piv, loc=(0, 0, 0.27))
    box("boot", (0.07, 0.07, 0.03), "rubber", bevel=0.01, parent=piv, loc=(0, 0, 0.01))
    return root, piv


SHIFT_ANGLE = {"P": -22, "R": -8, "N": 6, "D": 20}


def build_display(loc=(0, 0, 1.5), font_path=None, lines=()):
    """Dash display panel facing -Y with named text objects that can be shown/hidden: lines = [(key, body, size, mat, (x, z))]."""
    root = empty("display", loc=loc)
    box("frame", (0.86, 0.06, 0.5), "dark", bevel=0.03, parent=root)
    box("screen", (0.8, 0.02, 0.44), "glass_dark", bevel=0.01, parent=root, loc=(0, -0.025, 0))
    box("led", (0.8, 0.01, 0.012), "amber_glow", parent=root, loc=(0, -0.036, -0.215))
    cyl("stand", 0.025, loc[2] - 0.25, "dark", parent=root, loc=(0, 0.02, -(loc[2] - 0.25) / 2 - 0.25))
    box("base", (0.4, 0.3, 0.03), "dark", parent=root, loc=(0, 0.02, -loc[2] + 0.015))
    out = {}
    for key, body, size, m, (x, z) in lines:
        out[key] = text("disp_" + key, body, size, m, font_path, extrude=0.002, parent=root, loc=(x, -0.04, z), rot=(R(90), 0, 0))
    return root, out

# ---------------------------------------------------------------- train (003)

def build_track(length=72.0, y0=-12.0, period=12.0):
    """Rails along +Y at x=+-0.72 (standard gauge), ties every 0.6 m and lineside posts every 12 m.
    Move the returned 'scroll' empty by -(distance % period) on Y to show motion. Returns (root, scroll)."""
    root = empty("track")
    box("ground", (80, 140, 0.1), "concrete", parent=root, loc=(0, 30, -0.25))
    box("ballast", (3.6, 140, 0.2), "dark", bevel=0.05, parent=root, loc=(0, 30, -0.12))
    for sx in (-1, 1):
        box("rail", (0.07, 140, 0.15), "steel", bevel=0.01, parent=root, loc=(sx * 0.72, 30, 0.075))
    scroll = empty("track_scroll", root)
    n = int(length / 0.6)
    for i in range(n):
        box("tie", (2.6, 0.22, 0.14), "dark", bevel=0.01, parent=scroll, loc=(0, y0 + i * 0.6, 0.0))
    k = int(length / period)
    for i in range(k):
        y = y0 + i * period
        for sx in (-1, 1):
            cyl("post", 0.06, 3.2, "steel", segs=12, parent=scroll, loc=(sx * 3.4, y, 1.6))
            box("post_cap", (0.3, 0.12, 0.12), "amber_paint", parent=scroll, loc=(sx * 3.4, y, 3.2))
        box("mile", (0.4, 0.06, 0.5), "white", parent=scroll, loc=(-2.6, y + 6, 0.55))
    return root, scroll


def build_locomotive(front_y=1.8, floor_z=1.2, font_path=None):
    """Generic road locomotive shell (no real livery). Nose at +Y = front_y, cab floor at floor_z. Returns (root, parts)."""
    root = empty("loco")
    L = 16.0; yb = front_y - L
    box("frame", (3.0, L, 0.35), "dark", bevel=0.03, parent=root, loc=(0, yb + L / 2, floor_z - 0.2))
    box("hood", (2.5, L - 4.2, 2.9), "navy", bevel=0.08, parent=root, loc=(0, yb + (L - 4.2) / 2, floor_z + 1.45))
    box("cab", (3.0, 3.0, 2.9), "navy", bevel=0.1, parent=root, loc=(0, front_y - 2.2, floor_z + 1.45))
    box("nose", (2.8, 1.2, 1.25), "navy", bevel=0.12, parent=root, loc=(0, front_y - 0.6, floor_z + 0.6))
    box("stripe", (3.04, L, 0.12), "amber_paint", parent=root, loc=(0, yb + L / 2, floor_z + 0.25))
    box("nose_stripe", (2.84, 1.22, 0.12), "amber_paint", parent=root, loc=(0, front_y - 0.6, floor_z + 0.9))
    for sx in (-1, 1):
        box("windshield", (1.15, 0.05, 0.85), "glass_dark", bevel=0.03, parent=root, loc=(sx * 0.66, front_y - 0.72, floor_z + 2.0))
        box("side_win", (0.05, 1.0, 0.8), "glass_dark", bevel=0.02, parent=root, loc=(sx * 1.51, front_y - 1.9, floor_z + 2.0))
        cyl("headlight", 0.11, 0.06, "white_glow", along="y", parent=root, loc=(sx * 0.42, front_y + 0.005, floor_z + 0.62))
        cyl("ditch", 0.08, 0.06, "amber_glow", along="y", parent=root, loc=(sx * 1.15, front_y + 0.005, floor_z - 0.05))
    box("pilot", (3.0, 0.4, 0.55), "dark", bevel=0.04, parent=root, loc=(0, front_y - 0.1, floor_z - 0.55))
    parts = {"wheels": []}
    for by in (front_y - 3.6, yb + 3.4):
        for sx in (-1, 1):
            box("sideframe", (0.12, 3.4, 0.25), "dark", bevel=0.03, parent=root, loc=(sx * 0.95, by, 0.92))
        box("bolster", (1.7, 0.6, 0.3), "dark", bevel=0.03, parent=root, loc=(0, by, 0.95))
        for dy in (-1.1, 0, 1.1):
            for sx in (-1, 1):
                w = empty("wheel_spin", root, (sx * 0.72, by + dy, 0.52))
                cyl("wheel", 0.5, 0.14, "steel", along="x", segs=48, parent=w, bevel=0.01)
                cyl("hub", 0.18, 0.17, "dark", along="x", parent=w)
                box("spoke", (0.16, 0.08, 0.7), "dark", parent=w)
                parts["wheels"].append(w)
    # one detailed brake shoe on the front-right wheel (for the close-up)
    wx, wy = 0.72 + 0.0, front_y - 3.6 + 1.1
    shoe = empty("brake_shoe", root, (wx, wy + 0.56, 0.52))
    box("shoe", (0.16, 0.08, 0.42), "dark", bevel=0.01, parent=shoe)
    box("shoe_hot", (0.14, 0.02, 0.36), "amber_glow", parent=shoe, loc=(0, -0.045, 0))
    cyl("shoe_rod", 0.025, 0.5, "steel", along="y", parent=shoe, loc=(0, 0.28, 0))
    parts["shoe"] = shoe
    parts["shoe_hot"] = next(o for o in shoe.children if o.name.startswith("shoe_hot"))
    return root, parts


def build_cab_interior(origin=(0, 0, 1.2), font_path=None, dial_png=None):
    """Locomotive cab interior facing +Y: desk with throttle, automatic brake handle, horn handle,
    alerter light + reset button, speed readout, brake gauge, seat and a floor pedal. Returns (root, parts)."""
    root = empty("cab_in", loc=origin)
    box("floor", (2.9, 2.9, 0.04), "plate", parent=root, loc=(0, -0.2, -0.02))
    box("wall_L", (0.05, 2.9, 2.6), "wall", parent=root, loc=(-1.45, -0.2, 1.3))
    box("wall_R", (0.05, 2.9, 2.6), "wall", parent=root, loc=(1.45, -0.2, 1.3))
    box("ceiling", (2.9, 2.9, 0.05), "dark", parent=root, loc=(0, -0.2, 2.6))
    box("front_low", (2.9, 0.08, 0.9), "navy", parent=root, loc=(0, 1.3, 0.45))
    box("front_mid", (0.2, 0.08, 1.0), "navy", parent=root, loc=(0, 1.3, 1.65))
    box("front_top", (2.9, 0.08, 0.5), "navy", parent=root, loc=(0, 1.3, 2.4))
    box("ceil_led", (2.4, 0.03, 0.03), "amber_glow", parent=root, loc=(0, 1.2, 2.5))
    # desk
    box("desk", (1.5, 0.55, 0.12), "dark", bevel=0.02, parent=root, loc=(0, 0.95, 0.86))
    box("desk_body", (1.5, 0.5, 0.8), "navy", bevel=0.02, parent=root, loc=(0, 1.0, 0.4))
    box("desk_led", (1.5, 0.02, 0.02), "amber_glow", parent=root, loc=(0, 0.67, 0.8))
    box("panel", (1.1, 0.06, 0.34), "dark", bevel=0.02, parent=root, loc=(0, 1.2, 1.08), rot=(R(-12), 0, 0))
    P = {}
    # throttle (world -X side = engineer's right hand when facing +Y)
    P["throttle"] = empty("throttle_pivot", root, (-0.42, 0.9, 0.93))
    box("thr_quad", (0.12, 0.3, 0.05), "steel", bevel=0.01, parent=root, loc=(-0.42, 0.9, 0.92))
    cyl("thr_stalk", 0.014, 0.18, "steel", parent=P["throttle"], loc=(0, 0, 0.09))
    box("thr_grip", (0.12, 0.04, 0.04), "amber_paint", bevel=0.012, parent=P["throttle"], loc=(0, 0, 0.19))
    P["brake"] = empty("brake_pivot", root, (0.42, 0.9, 0.93))
    cyl("brk_base", 0.07, 0.04, "steel", parent=root, loc=(0.42, 0.9, 0.93))
    cyl("brk_arm", 0.014, 0.2, "steel", along="y", parent=P["brake"], loc=(0, -0.1, 0.05))
    ball("brk_knob", 0.03, "dark", parent=P["brake"], loc=(0, -0.2, 0.05))
    P["horn"] = empty("horn_pivot", root, (-0.15, 0.85, 0.93))
    box("horn_lever", (0.03, 0.12, 0.02), "white", bevel=0.005, parent=P["horn"], loc=(0, -0.06, 0.02))
    # alerter light, reset button, readouts on the panel
    cyl("al_bezel", 0.06, 0.03, "steel", along="y", parent=root, loc=(0.0, 1.16, 1.14))
    P["al_on"] = cyl("al_on", 0.048, 0.035, "amber_glow", along="y", parent=root, loc=(0.0, 1.15, 1.14))
    P["al_off"] = cyl("al_off", 0.048, 0.033, "glass_dark", along="y", parent=root, loc=(0.0, 1.152, 1.14))
    text("al_label", "ALERTER", 0.04, "white_glow", font_path, extrude=0.001, parent=root, loc=(0, 1.15, 1.06), rot=(R(78), 0, 0))
    P["reset"] = cyl("reset_btn", 0.03, 0.03, "cyan_glow", along="y", parent=root, loc=(0.2, 1.15, 1.1))
    box("screen", (0.4, 0.02, 0.2), "glass_dark", parent=root, loc=(-0.32, 1.165, 1.12), rot=(R(-12), 0, 0))
    P["spd"] = text("spd", "60 MPH", 0.07, "amber_glow", font_path, extrude=0.001, parent=root, loc=(-0.32, 1.15, 1.15), rot=(R(78), 0, 0))
    P["kmh"] = text("kmh", "(97 KM/H)", 0.035, "white_glow", font_path, extrude=0.001, parent=root, loc=(-0.32, 1.15, 1.09), rot=(R(78), 0, 0))
    P["timer"] = text("timer", "", 0.06, "white_glow", font_path, extrude=0.001, parent=root, loc=(0.36, 1.15, 1.13), rot=(R(78), 0, 0))
    if dial_png:
        P["gauge"] = build_gauge(dial_png, (0.62, 1.12, 1.33), value=0.56, scale=0.7)
        P["gauge"].parent = root
        P["needle"] = next(o for o in P["gauge"].children if o.name.startswith("needle_pivot"))
    # seat and pedal
    box("seat", (0.5, 0.5, 0.08), "rubber", bevel=0.03, parent=root, loc=(0, 0.0, 0.42))
    box("seat_back", (0.5, 0.08, 0.6), "rubber", bevel=0.03, parent=root, loc=(0, -0.26, 0.75))
    cyl("seat_post", 0.04, 0.38, "dark", parent=root, loc=(0, 0, 0.2))
    P["pedal"] = build_pedal((-0.105, 0.55, 0.0))
    P["pedal"].parent = root
    P["pedal_piv"] = next(o for o in P["pedal"].children if o.name.startswith("pedal_pivot"))
    return root, P


RIVET_POSES.update({
    "seated": {"hip_R": (-88, 0, 0), "knee_R": (88, 0, 0), "hip_L": (-88, 0, 0), "knee_L": (88, 0, 0),
               "shoulder_R": (-55, -8, 0), "elbow_R": (-40, 0, 0), "shoulder_L": (-55, 8, 0), "elbow_L": (-40, 0, 0)},
    "slumped": {"hip_R": (-88, 0, 0), "knee_R": (88, 0, 0), "hip_L": (-88, 0, 0), "knee_L": (88, 0, 0),
                "chest": (28, 0, 12), "head": (38, 0, 18), "shoulder_R": (8, -4, 0), "elbow_R": (-10, 0, 0),
                "shoulder_L": (8, 4, 0), "elbow_L": (-10, 0, 0)},
})

# ---------------------------------------------------------------- elevator (004)

def build_elevator_shaft(top=22.0, font_path=None):
    """Open-front hoistway (camera at -Y): concrete walls x=+-1.8, back y=+1.4, T guide rails at x=+-0.95,
    governor sheave (axis Y) at (1.4, 0, top-0.6) with flyweights, tension sheave in the pit, overspeed switch, pit buffer."""
    root = empty("shaft")
    box("back", (3.8, 0.2, top + 2), "concrete", parent=root, loc=(0, 1.5, top / 2))
    for sx in (-1, 1):
        box("side", (0.2, 3.0, top + 2), "concrete", parent=root, loc=(sx * 1.9, 0, top / 2))
    box("pit", (3.8, 3.0, 0.2), "concrete", parent=root, loc=(0, 0, -0.1))
    box("ceiling", (3.8, 3.0, 0.3), "concrete", parent=root, loc=(0, 0, top + 0.6))
    for k in range(int(top / 3.5) + 1):                 # landing sills and floor marks on the back wall
        z = 1.0 + k * 3.5
        box("sill", (1.7, 0.12, 0.06), "steel", parent=root, loc=(0, 1.36, z))
        box("mark", (0.5, 0.03, 0.05), "amber_glow", parent=root, loc=(-1.3, 1.39, z + 1.6))
        text("floor_no", str(k + 1), 0.28, "white", font_path, extrude=0.005, parent=root, loc=(-1.3, 1.38, z + 1.25), rot=(R(90), 0, 0))
    for sx in (-1, 1):
        box("rail_blade", (0.14, 0.022, top + 1), "steel", parent=root, loc=(sx * 0.96, 0, top / 2))
        box("rail_flange", (0.025, 0.16, top + 1), "steel", parent=root, loc=(sx * 1.04, 0, top / 2))
        for k in range(int(top / 2.5)):
            box("bracket", (0.8, 0.08, 0.1), "dark", parent=root, loc=(sx * 1.45, 0, 1.0 + k * 2.5))
    P = {}
    GX, GZ, GR = 1.4, top - 0.6, 0.3
    box("gov_stand", (0.16, 0.5, 0.9), "navy", bevel=0.02, parent=root, loc=(GX, 0.3, GZ - 0.2))
    gs = empty("gov_spin", root, (GX, -0.05, GZ))
    torus("gov_rim", GR, 0.03, "steel", along="y", parent=gs)
    cyl("gov_disc", GR - 0.02, 0.04, "dark", along="y", segs=48, parent=gs)
    cyl("gov_hub", 0.05, 0.08, "steel", along="y", parent=gs)
    for k in range(6):
        a = math.pi / 3 * k
        box("gov_mark", (0.03, 0.045, 0.06), "amber_glow", parent=gs, loc=(0.22 * math.sin(a), -0.03, 0.22 * math.cos(a)), rot=(0, a, 0))
    P["fly"] = []
    for sx in (-1, 1):                                   # flyweights pivot on the disc face, swing outward
        piv = empty("fly_pivot", gs, (sx * 0.06, -0.05, 0.0))
        box("fly_arm", (0.025, 0.02, 0.17), "steel", parent=piv, loc=(0, 0, sx * 0.085))
        ball("fly_w", 0.04, "amber_paint", parent=piv, loc=(0, 0, sx * 0.17))
        P["fly"].append((piv, sx))
    box("gov_spring", (0.012, 0.01, 0.12), "amber_glow", parent=gs, loc=(0, -0.055, 0))
    # rope jaw (latch) at the car-side strand, x = GX - GR
    for sy in (-1, 1):
        j = empty("jaw", root, (GX - GR, sy * 0.09, GZ - 0.55))
        box("jaw_block", (0.06, 0.06, 0.16), "amber_paint", bevel=0.01, parent=j)
        P.setdefault("jaws", []).append((j, sy))
    box("switch_box", (0.2, 0.12, 0.24), "dark", bevel=0.02, parent=root, loc=(GX + 0.05, 0.2, GZ + 0.55))
    P["switch_on"] = cyl("switch_lamp", 0.035, 0.03, "amber_glow", along="y", parent=root, loc=(GX + 0.05, 0.13, GZ + 0.6))
    P["switch_off"] = cyl("switch_lamp_off", 0.035, 0.028, "glass_dark", along="y", parent=root, loc=(GX + 0.05, 0.131, GZ + 0.6))
    # main machine sheave above the car with brake arms
    box("machine", (1.0, 0.6, 0.5), "navy", bevel=0.03, parent=root, loc=(0, 0.6, top + 0.15))
    cyl("main_sheave", 0.32, 0.2, "steel", along="y", parent=root, loc=(0, 0.0, top))
    P["brake_arms"] = []
    for sx in (-1, 1):
        b = empty("brake_arm", root, (sx * 0.42, 0.0, top))
        box("brake_pad", (0.06, 0.16, 0.3), "amber_paint", bevel=0.01, parent=b)
        P["brake_arms"].append((b, sx))
    # tension sheave + buffer in the pit
    cyl("tension_sheave", GR, 0.05, "steel", along="y", parent=root, loc=(GX, -0.05, 0.6))
    box("tension_weight", (0.2, 0.12, 0.3), "dark", parent=root, loc=(GX, -0.05, 0.2))
    for k in range(7):
        torus("buffer_coil", 0.16, 0.025, "amber_paint", rs=10, segs=32, parent=root, loc=(0, 0, 0.15 + k * 0.07))
    P["GX"], P["GZ"], P["GR"] = GX, GZ, GR
    return root, P


def build_elevator_car(font_path=None):
    """Open-front car (inside visible from -Y), 1.6 x 1.6 x 2.3, safeties under both rails, safety lever on top.
    Origin at the platform top. Returns (root, parts)."""
    root = empty("car")
    box("platform", (1.7, 1.7, 0.14), "dark", bevel=0.02, parent=root, loc=(0, 0, -0.07))
    box("floor", (1.6, 1.6, 0.02), "plate", parent=root, loc=(0, 0, 0.01))
    box("wall_back", (1.6, 0.06, 2.3), "navy", parent=root, loc=(0, 0.8, 1.15))
    for sx in (-1, 1):
        box("wall_side", (0.06, 1.6, 2.3), "navy", parent=root, loc=(sx * 0.8, 0, 1.15))
        box("rail_h", (0.03, 1.4, 0.04), "steel", parent=root, loc=(sx * 0.76, 0, 0.95))
        box("trim", (0.08, 0.06, 2.3), "amber_paint", parent=root, loc=(sx * 0.8, -0.8, 1.15))
        box("shoe_guide", (0.18, 0.18, 0.16), "dark", parent=root, loc=(sx * 0.87, 0, 2.2))
    box("ceiling", (1.7, 1.7, 0.08), "dark", parent=root, loc=(0, 0, 2.34))
    box("light", (1.0, 1.0, 0.01), "white_glow", parent=root, loc=(0, 0, 2.295))
    box("crosshead", (1.9, 0.22, 0.2), "dark", bevel=0.02, parent=root, loc=(0, 0, 2.6))
    for sx in (-1, 1):
        box("stile", (0.1, 0.18, 2.9), "dark", parent=root, loc=(sx * 0.9, 0, 1.25))
    box("hitch", (0.5, 0.2, 0.12), "steel", parent=root, loc=(0, 0, 2.76))
    P = {"wedges": []}
    for sx in (-1, 1):                                   # safety housings straddling each rail, wedges slide up
        box("safety", (0.22, 0.3, 0.18), "dark", bevel=0.02, parent=root, loc=(sx * 0.95, 0.0, -0.25))
        for sy in (-1, 1):
            w = empty("wedge", root, (sx * 0.95, sy * 0.045, -0.48))
            box("wedge_block", (0.14, 0.03, 0.16), "amber_paint", bevel=0.005, parent=w)
            P["wedges"].append((w, sx, sy))
    lev = empty("safety_lever", root, (1.0, 0, 2.6))
    box("lever_arm", (0.34, 0.05, 0.05), "amber_paint", bevel=0.01, parent=lev, loc=(0.17, 0, 0))
    cyl("lever_pin", 0.025, 0.08, "steel", along="y", parent=lev)
    cyl("lift_rod", 0.012, 2.9, "steel", parent=root, loc=(0.95, -0.1, 1.15))
    P["lever"] = lev
    return root, P

# ---------------------------------------------------------------- airplane cabin + plug door (005)

def _flatmat(kind, color, rough, metal=0.0, coat=0.0, bump=None):
    """Simple cached Principled material for set dressing."""
    if kind in _cache and _cache[kind].name in bpy.data.materials:
        return _cache[kind]
    m, nt, b = _mat("LL_" + kind)
    b.inputs["Base Color"].default_value = lin(color); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if bump:
        _noise_bump(nt, b, bump[0], bump[1])
    _cache[kind] = m
    return m


FUS_CZ, FUS_RI, FUS_RO = 1.25, 1.95, 2.05     # fuselage axis height (axis along X), inner/outer skin radius
DOOR_H, DOOR_A = 0.55, (54.0, 110.0)          # door opening: half width along X; lathe angle range (a = 90 + elevation)


def fus_piece(name, r0, r1, h0, h1, a0, sweep, material, parent=None, steps=None, in_frame=False):
    """Curved skin piece of the fuselage: radius r0..r1, along-axis h0..h1 (world X), lathe angle a0..a0+sweep.
    Lathe angle a maps to the point at elevation (a - 90) degrees on the +Y side. in_frame: parent already holds the
    fuselage frame (rotation (0, 90, 0) at the axis); otherwise the piece is placed in world space."""
    prof = [(r0, h0), (r1, h0), (r1, h1), (r0, h1)]
    st = steps or max(4, int(sweep / 3))
    if in_frame:
        return lathe(name, prof, material, a0=a0, sweep=sweep, steps=st, parent=parent)
    return lathe(name, prof, material, a0=a0, sweep=sweep, steps=st, parent=parent, loc=(0, 0, FUS_CZ), rot=(0, R(90), 0))


def fus_point(r, h, a):
    """World point on the fuselage frame (h along X, a lathe angle in degrees)."""
    e = R(a - 90)
    return Vector((h, r * math.cos(e), FUS_CZ + r * math.sin(e)))


def build_airplane_cabin(font_path=None, length=7.0, wing=True):
    """Narrow-body cabin section, axis along X, floor at z=0, door opening in the +Y wall at x=0 (camera inside at -Y
    looks at it; outside camera at +Y sees the skin, windows and wing). Returns (root, parts)."""
    root = empty("cabin")
    P = {"skin": []}
    lining = _flatmat("lining", "#CFCAC0", 0.55, bump=(120, 0.03))
    paint = _flatmat("fus_paint", "#EEF1F5", 0.42, coat=0.2)
    carpet = _flatmat("carpet", "#18233D", 0.95, bump=(300, 0.4))
    fabric = _flatmat("fabric", "#0E2A5C", 0.85, bump=(260, 0.25))
    a0, a1 = DOOR_A
    L = length
    # skin: outer paint + inner lining (separate shells so the outside reads glossy and the inside matte)
    for nm, r0, r1, m in (("skin_out", 2.0, FUS_RO, paint), ("skin_in", FUS_RI, 2.0, lining)):
        P["skin"].append(fus_piece(nm + "_aft", r0, r1, -L, -DOOR_H, 0, 360, m, root, steps=120))
        P["skin"].append(fus_piece(nm + "_fwd", r0, r1, DOOR_H, L, 0, 360, m, root, steps=120))
        P["skin"].append(fus_piece(nm + "_ring", r0, r1, -DOOR_H, DOOR_H, a1, 360 - (a1 - a0), m, root, steps=110))
    # amber cheat-line stripe on the outside, below the windows (skipping the door)
    for h0, h1 in ((-L, -DOOR_H - 0.06), (DOOR_H + 0.06, L)):
        fus_piece("stripe", FUS_RO, FUS_RO + 0.004, h0, h1, 88.5, 2.2, "amber_paint", root, steps=4)
    # door surround on the outside (thin steel frame band)
    fus_piece("surround_t", FUS_RO, FUS_RO + 0.006, -DOOR_H - 0.05, DOOR_H + 0.05, a1, 1.6, "steel", root, steps=4)
    fus_piece("surround_b", FUS_RO, FUS_RO + 0.006, -DOOR_H - 0.05, DOOR_H + 0.05, a0 - 1.6, 1.6, "steel", root, steps=4)
    for hx in (-1, 1):
        h0 = DOOR_H if hx > 0 else -DOOR_H - 0.05
        fus_piece("surround_s", FUS_RO, FUS_RO + 0.006, h0, h0 + 0.05, a0 - 1.6, a1 - a0 + 3.2, "steel", root, steps=20)
    # floor
    box("floor", (2 * L, 3.0, 0.12), carpet, parent=root, loc=(0, 0, -0.06))
    box("aisle", (2 * L, 0.5, 0.005), _flatmat("aisle", "#24314F", 0.9), parent=root, loc=(0, -0.2, 0.003))
    # windows (+Y side), skipping the door zone
    win = _flatmat("window", "#9FB8D6", 0.05, coat=1.0)
    P["windows"] = []
    for i in range(-8, 9):
        x = i * 0.53
        if abs(x) < 1.0:
            continue
        p = fus_point(1.935, x, 102)
        box("win_frame", (0.27, 0.02, 0.37), lining, bevel=0.1, parent=root, loc=p, rot=(R(12), 0, 0))
        q = fus_point(1.925, x, 102)
        box("win_shade", (0.2, 0.012, 0.29), "glass_dark", bevel=0.08, parent=root, loc=q, rot=(R(12), 0, 0))
        o = fus_point(FUS_RO + 0.003, x, 102)
        P["windows"].append(box("win_out", (0.2, 0.012, 0.29), win, bevel=0.08, parent=root, loc=o, rot=(R(12), 0, 0)))
    # overhead bins both sides, not above the door
    for sy in (-1, 1):
        for x0, x1 in ((-L, -1.15), (1.15, L)):
            cx, ln = (x0 + x1) / 2, (x1 - x0)
            box("bin", (ln, 0.55, 0.42), lining, bevel=0.03, parent=root, loc=(cx, sy * 1.28, 2.2), rot=(sy * R(-8), 0, 0))
            box("bin_edge", (ln, 0.02, 0.02), "white_glow", parent=root, loc=(cx, sy * 1.0, 1.98))
    box("ceiling_light", (2 * L, 0.5, 0.01), "white_glow", parent=root, loc=(0, 0, 3.12))
    # seats: 3-abreast blocks on both sides, facing +X, none in the door zone
    for sy in (-1, 1):
        for i in range(-7, 8):
            x = i * 0.8
            if abs(x) < 1.3:
                continue
            for k in range(3):
                y = sy * (0.42 + k * 0.48)
                s = empty("seat", root, (x, y, 0))
                box("cushion", (0.48, 0.44, 0.12), fabric, bevel=0.04, parent=s, loc=(0, 0, 0.45))
                box("back", (0.1, 0.44, 0.66), fabric, bevel=0.04, parent=s, loc=(-0.24, 0, 0.8), rot=(0, R(-8), 0))
                box("head", (0.11, 0.36, 0.14), lining, bevel=0.03, parent=s, loc=(-0.27, 0, 1.08), rot=(0, R(-8), 0))
                box("leg", (0.04, 0.3, 0.38), "dark", parent=s, loc=(0, 0, 0.2))
    if wing:
        bm = bmesh.new()                                 # swept, tapered wing on the +Y side, low on the fuselage
        pts = [(-1.6, 1.7, 0.05), (1.4, 1.7, 0.05), (-1.2, 9.0, 0.55), (-2.4, 9.0, 0.55)]
        th = [0.16, 0.16, 0.05, 0.05]
        vt = [bm.verts.new((x, y, z + t / 2)) for (x, y, z), t in zip(pts, th)]
        vb = [bm.verts.new((x, y, z - t / 2)) for (x, y, z), t in zip(pts, th)]
        bm.faces.new(vt); bm.faces.new(vb[::-1])
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vt[i], vb[i], vb[j], vt[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        P["wing"] = _finish(bm, "wing", paint, smooth_angle=20, parent=root, loc=(-1.8, 0, 0))
        cyl("engine", 0.48, 1.9, paint, along="x", parent=root, loc=(-2.9, 4.2, -0.35), bevel=0.02)
        cyl("intake", 0.4, 0.05, "dark", along="x", parent=root, loc=(-1.93, 4.2, -0.35))
    return root, P


def wall_y(z, r=FUS_RI):
    """Y of the +Y cabin wall at height z for radius r."""
    return math.sqrt(max(r * r - (z - FUS_CZ) ** 2, 0.0))


def build_bolt_receivers(parent=None):
    """Fixed receivers on the door frame that the lock bolts slide into (world, not part of the door)."""
    for hx in (-1, 1):
        for z in (0.5, 1.45):
            box("bolt_recv", (0.09, 0.075, 0.1), "dark", bevel=0.01, parent=parent, loc=(hx * 0.69, wall_y(z, 1.90) - 0.035, z))


def build_plug_door(font_path=None):
    """Plug door that fills the cabin opening from inside. Bigger than the opening: amber stop lips on the side edges and
    folding gates at top and bottom. Hierarchy: hinge (world, at the opening's +X edge, rotates about Z) -> move
    (translation in world axes) -> door. Returns parts dict."""
    a0, a1 = DOOR_A
    P = {}
    hinge = empty("door_hinge", loc=(DOOR_H, 2.0, 0))
    move = empty("door_move", hinge)
    world = empty("door_world", move, (-DOOR_H, -2.0, 0))             # world-aligned frame for props
    frame = empty("door_frame", world, (0, 0, FUS_CZ), (0, 90, 0))   # fuselage (lathe) frame
    P.update(hinge=hinge, move=move, world=world, frame=frame)
    paint = _flatmat("fus_paint", "#EEF1F5", 0.42, coat=0.2)
    lining = _flatmat("lining", "#CFCAC0", 0.55, bump=(120, 0.03))
    g = 0.012                                                          # gap to the frame
    P["plug_out"] = fus_piece("plug_out", 2.0, FUS_RO - 0.002, -DOOR_H + g, DOOR_H - g, a0 + 0.4, a1 - a0 - 0.8, paint, frame, in_frame=True)
    P["plug_in"] = fus_piece("plug_in", 1.90, 2.0, -DOOR_H + g, DOOR_H - g, a0 + 0.4, a1 - a0 - 0.8, lining, frame, in_frame=True)
    P["lips"] = []
    for hx in (-1, 1):                                                  # side stops: wider than the opening
        h0, h1 = (DOOR_H - g, DOOR_H + 0.09) if hx > 0 else (-DOOR_H - 0.09, -DOOR_H + g)
        P["lips"].append(fus_piece("stop_lip", 1.905, FUS_RI - 0.004, h0, h1, a0 + 3, a1 - a0 - 6, "amber_paint", frame, in_frame=True))
    P["gates"] = []
    for k, (ga, sweep, sgn) in enumerate(((a0 - 4.0, 4.4, 1), (a1 - 0.4, 4.4, -1))):
        edge = a0 + 0.4 if k == 0 else a1 - 0.4                        # hinge line along X at the plug edge
        e = R(edge)
        pv = empty("gate_pivot", frame, (1.925 * math.cos(e), 1.925 * math.sin(e), 0))
        gm = fus_piece("gate", 1.905, FUS_RI - 0.004, -DOOR_H + g + 0.02, DOOR_H - g - 0.02, ga, sweep, "amber_paint", pv, in_frame=True)
        gm.location = (-1.925 * math.cos(e), -1.925 * math.sin(e), 0)
        P["gates"].append((pv, sgn, edge))
    # handle on the lining, world frame; pivot rotates about the wall normal (Y)
    hp = empty("handle_pivot", world, (0.18, 1.86, 1.12))
    box("handle_base", (0.16, 0.03, 0.12), "dark", bevel=0.01, parent=world, loc=(0.18, 1.875, 1.12))
    box("handle_bar", (0.42, 0.045, 0.06), "amber_paint", bevel=0.015, parent=hp, loc=(-0.2, -0.02, 0))
    box("handle_grip", (0.12, 0.06, 0.075), "rubber", bevel=0.02, parent=hp, loc=(-0.38, -0.03, 0))
    P["handle"] = hp
    box("assist_bar", (0.05, 0.05, 0.6), "steel", bevel=0.01, parent=world, loc=(-0.38, 1.84, 1.2))
    box("viewport", (0.16, 0.02, 0.16), "glass_dark", bevel=0.06, parent=world, loc=(0.0, 1.835, 1.55), rot=(R(-12), 0, 0))
    text("door_label", "EXIT", 0.11, "amber_soft", font_path, extrude=0.002, parent=world, loc=(0.0, 1.81, 1.78), rot=(R(78), 0, 0))
    # lock bolts (slide along X into the frame); housings on the lining
    P["bolts"] = []
    for hx in (-1, 1):
        for z in (0.5, 1.45):
            y = wall_y(z, 1.90) - 0.045
            box("bolt_house", (0.16, 0.06, 0.09), "dark", bevel=0.01, parent=world, loc=(hx * 0.42, y + 0.01, z))
            b = cyl("lock_bolt", 0.022, 0.2, "steel", along="x", segs=16, parent=world, loc=(hx * 0.48, y, z))
            P["bolts"].append((b, hx))
    return P


def set_plug_door(P, inward=0.0, gates=0.0, swing=0.0, handle=0.0, bolts=1.0):
    """Door state: inward (m toward the cabin), gates 0..1 folded, swing (deg outward about the hinge), handle 0..1 lifted,
    bolts 0..1 extended into the frame."""
    P["move"].location = (0, -inward, 0)
    P["hinge"].rotation_euler = (0, 0, R(swing))
    for pv, sgn, edge in P["gates"]:
        pv.rotation_euler = (0, 0, R(sgn * 95 * gates))
    P["handle"].rotation_euler = (0, R(-38 * handle), 0)
    for b, hx in P["bolts"]:
        b.location.x = hx * (0.44 + 0.13 * bolts)

# ---------------------------------------------------------------- garage + sectional door + springs (006)

def helix(name, R_, r, x0, x1, turns, material, segs=14, rs=8, parent=None, loc=(0, 0, 0)):
    """Coil spring along X from x0 to x1 (local), coil radius R_, wire radius r. Close-wound when pitch ~ 2r."""
    bm = bmesh.new()
    n = max(int(turns * segs), 2)
    rings = []
    for i in range(n + 1):
        u = i / n; a = 2 * math.pi * turns * u
        c = Vector((x0 + (x1 - x0) * u, R_ * math.cos(a), R_ * math.sin(a)))
        tng = Vector(((x1 - x0) / (2 * math.pi * turns), -R_ * math.sin(a), R_ * math.cos(a))).normalized()
        nrm = Vector((0, math.cos(a), math.sin(a)))
        bn = tng.cross(nrm).normalized()
        rings.append([bm.verts.new(c + r * (math.cos(b) * nrm + math.sin(b) * bn)) for b in (2 * math.pi * j / rs for j in range(rs))])
    for i in range(n):
        for j in range(rs):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % rs], rings[i + 1][(j + 1) % rs], rings[i + 1][j]))
    for ring in (rings[0], rings[-1][::-1]):
        bm.faces.new(ring[::-1] if ring is rings[0] else ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(bm, name, material, smooth_angle=180, parent=parent, loc=loc)


GD_Y0, GD_HV, GD_R, GD_W = 2.0, 2.15, 0.38, 2.8       # door plane y, opening height, track radius, opening width
GD_TB = (GD_Y0 - 0.10, 2.66)                          # torsion bar (y, z)


def gd_path(s):
    """Door track centreline (y, z) at arc length s from the floor."""
    y0 = GD_Y0 - 0.05
    if s <= GD_HV:
        return y0, s
    q = math.pi * GD_R / 2
    if s <= GD_HV + q:
        a = (s - GD_HV) / GD_R
        return y0 - GD_R + GD_R * math.cos(a), GD_HV + GD_R * math.sin(a)
    return y0 - GD_R - (s - GD_HV - q), GD_HV + GD_R


def build_garage(font_path=None):
    """One-car garage seen from inside (camera at -Y looking +Y at the door). Door opening x=+-1.4, z 0..2.15 in the
    front wall at y=2.0; ceiling 3.0; side walls x=+-3; driveway outside. Returns root."""
    root = empty("garage")
    drywall = _flatmat("drywall", "#2E3748", 0.8, bump=(40, 0.05))
    ceil = _flatmat("ceiling_paint", "#47505F", 0.85, bump=(40, 0.04))
    trim = _flatmat("trim_wood", "#8A6A48", 0.6, bump=(25, 0.1))
    box("floor", (6.2, 8.0, 0.1), "concrete", parent=root, loc=(0, -1.0, -0.05))
    box("drive", (6.0, 10.0, 0.1), "concrete", parent=root, loc=(0, 7.1, -0.06))
    box("lawn_l", (20, 12, 0.1), _flatmat("lawn", "#3E5A2A", 0.9, bump=(80, 0.3)), parent=root, loc=(-13, 8, -0.07))
    box("lawn_r", (20, 12, 0.1), _flatmat("lawn", "#3E5A2A", 0.9, bump=(80, 0.3)), parent=root, loc=(13, 8, -0.07))
    hw = GD_W / 2
    box("front_l", (3.0 - hw, 0.2, 3.0), drywall, parent=root, loc=(-(3.0 + hw) / 2, GD_Y0 + 0.1, 1.5))
    box("front_r", (3.0 - hw, 0.2, 3.0), drywall, parent=root, loc=((3.0 + hw) / 2, GD_Y0 + 0.1, 1.5))
    box("header", (GD_W, 0.2, 3.0 - GD_HV), drywall, parent=root, loc=(0, GD_Y0 + 0.1, (3.0 + GD_HV) / 2))
    for sx in (-1, 1):
        box("jamb", (0.05, 0.06, GD_HV + 0.05), trim, parent=root, loc=(sx * (hw + 0.025), GD_Y0 - 0.02, (GD_HV + 0.05) / 2))
        box("side", (0.2, 8.0, 3.0), drywall, parent=root, loc=(sx * 3.1, -1.0, 1.5))
    box("head_trim", (GD_W + 0.1, 0.06, 0.05), trim, parent=root, loc=(0, GD_Y0 - 0.02, GD_HV + 0.025))
    box("back", (6.2, 0.2, 3.0), drywall, parent=root, loc=(0, -5.0, 1.5))
    for sx in (-1, 1):
        box("led", (0.03, 6.5, 0.035), "amber_glow", parent=root, loc=(sx * 2.98, -1.6, 2.9))
    box("ceiling", (6.2, 8.0, 0.1), ceil, parent=root, loc=(0, -1.0, 3.05))
    # tracks: vertical, curve, horizontal (angle steel), plus hangers to the ceiling
    for sx in (-1, 1):
        x = sx * (hw + 0.06)
        box("vtrack", (0.05, 0.035, GD_HV), "steel", parent=root, loc=(x, GD_Y0 - 0.05, GD_HV / 2))
        for k in range(8):
            s0 = GD_HV + math.pi * GD_R / 2 * k / 8; s1 = GD_HV + math.pi * GD_R / 2 * (k + 1) / 8
            (ya, za), (yb, zb) = gd_path(s0), gd_path(s1)
            ln = math.hypot(yb - ya, zb - za)
            box("ctrack", (0.05, 0.035, ln * 1.08), "steel", parent=root, loc=(x, (ya + yb) / 2, (za + zb) / 2),
                rot=(math.atan2(-(yb - ya), zb - za), 0, 0))
        yh0 = GD_Y0 - 0.05 - GD_R
        box("htrack", (0.05, 2.6, 0.035), "steel", parent=root, loc=(x, yh0 - 1.3, GD_HV + GD_R))
        box("hanger", (0.04, 0.04, 3.0 - GD_HV - GD_R), "dark", parent=root, loc=(x, yh0 - 2.55, (3.0 + GD_HV + GD_R) / 2))
    # set dressing: workbench + pegboard (left wall), shelf with bins (right), ceiling light, wall button
    bench = empty("g_bench", root, (-2.6, -0.8, 0))
    box("top", (0.7, 1.8, 0.05), trim, parent=bench, loc=(0, 0, 0.9))
    box("cab", (0.62, 1.7, 0.6), "navy", bevel=0.01, parent=bench, loc=(0, 0, 0.55))
    box("peg", (0.02, 1.8, 1.0), _flatmat("pegboard", "#A88B63", 0.8, bump=(120, 0.2)), parent=bench, loc=(-0.38, 0, 1.6))
    for k, (y, z) in enumerate([(-0.6, 1.8), (-0.2, 1.5), (0.3, 1.9), (0.6, 1.45)]):
        box("tool", (0.03, 0.05, 0.28), "dark" if k % 2 else "steel", parent=bench, loc=(-0.35, y, z))
    shelf = empty("g_shelf", root, (2.7, -1.5, 0))
    for z in (0.4, 1.1, 1.8):
        box("board", (0.5, 1.6, 0.04), "steel", parent=shelf, loc=(0, 0, z))
    for y in (-0.78, 0.78):
        box("post", (0.04, 0.04, 2.0), "dark", parent=shelf, loc=(-0.23, y, 1.0)); box("post", (0.04, 0.04, 2.0), "dark", parent=shelf, loc=(0.23, y, 1.0))
    for k, (y, z, m) in enumerate([(-0.4, 0.57, "amber_paint"), (0.35, 0.57, "navy"), (-0.3, 1.27, "dark"), (0.4, 1.27, "amber_paint"), (0.0, 1.97, "navy")]):
        box("bin", (0.42, 0.5, 0.3), m, bevel=0.02, parent=shelf, loc=(0, y, z))
    box("light", (0.9, 0.25, 0.04), "white_glow", parent=root, loc=(0, -1.2, 2.98))
    box("button", (0.08, 0.03, 0.12), "white", bevel=0.005, parent=root, loc=(-2.0, GD_Y0 - 0.01, 1.4))
    return root


def build_sectional_door(font_path=None, panels=4):
    """Four-panel sectional door riding the garage tracks, torsion spring assembly above the header (bar, drums,
    centre bracket, one spring in two halves for the snap), lift cables, bottom brackets.
    Returns parts dict; drive with set_sectional_door()."""
    P = {"panels": [], "h": GD_HV / panels}
    door = _flatmat("door_paint", "#D8D4CC", 0.42, coat=0.3, bump=(300, 0.02))
    h = P["h"]
    for i in range(panels):
        pv = empty("panel_%d" % i)
        box("skin", (GD_W, 0.04, h * 0.985), door, parent=pv, loc=(0, 0, h / 2))
        for z in (0.25, 0.75):
            box("rib", (GD_W - 0.1, 0.012, 0.03), door, parent=pv, loc=(0, -0.026, h * z))
        for x in (-1.35, -0.45, 0.45, 1.35):
            box("hinge", (0.06, 0.02, 0.1), "steel", parent=pv, loc=(x, -0.03, 0.02))
        for sx in (-1, 1):
            cyl("roller", 0.025, 0.03, "dark", along="x", parent=pv, loc=(sx * (GD_W / 2 + 0.03), 0, 0.06))
        if i == 0:
            box("handle", (0.16, 0.035, 0.03), "dark", bevel=0.005, parent=pv, loc=(-0.45, -0.05, 0.3))
            box("seal", (GD_W, 0.05, 0.02), "rubber", parent=pv, loc=(0, 0, 0.0))
            for sx in (-1, 1):
                box("bbracket", (0.06, 0.04, 0.12), "amber_paint", parent=pv, loc=(sx * (GD_W / 2 - 0.03), -0.035, 0.07))
        P["panels"].append(pv)
    ty, tz = GD_TB
    P["torsion"] = tor = empty("torsion", loc=(0, ty, tz))
    cyl("bar", 0.0127, GD_W + 0.2, "steel", along="x", parent=tor)
    box("center_bracket", (0.06, 0.12, 0.2), "dark", parent=tor, loc=(0, 0.06, 0.0))
    for sx in (-1, 1):
        box("end_bracket", (0.05, 0.12, 0.2), "dark", parent=tor, loc=(sx * (GD_W / 2 + 0.1), 0.06, 0.0))
    P["drums"] = []
    for sx in (-1, 1):
        d = empty("drum", tor, (sx * (GD_W / 2 + 0.02), 0, 0))
        cyl("drum_body", 0.055, 0.06, "dark", along="x", parent=d, segs=32)
        box("drum_mark", (0.062, 0.01, 0.02), "amber_glow", parent=d, loc=(0, 0, 0.052))
        P["drums"].append(d)
    # spring: right of the centre bracket, stationary cone at x=0.05, winding cone at x=0.95; two halves for the snap
    cyl("stat_cone", 0.04, 0.06, "dark", along="x", parent=tor, loc=(0.06, 0, 0))
    P["spring_a"] = helix("spring_a", 0.046, 0.0068, 0.09, 0.52, 31, "dark", parent=tor)
    P["spring_b_piv"] = sb = empty("spring_b_piv", tor, (0.52, 0, 0))
    P["spring_b"] = helix("spring_b", 0.046, 0.0068, 0.0, 0.43, 31, "dark", parent=sb)
    P["wcone"] = wc = empty("wcone", tor, (0.97, 0, 0))
    cyl("wind_cone", 0.042, 0.07, "amber_paint", along="x", parent=wc, segs=24)
    for k in range(4):
        a = math.pi / 2 * k
        cyl("wind_hole", 0.008, 0.02, "rubber", along="y", parent=wc, loc=(0, 0.037 * math.cos(a), 0.037 * math.sin(a)),
            rot=(a, 0, 0))
    # winding bars (shown only in the "pros" shot)
    P["bars"] = []
    for k, a in enumerate((R(-20), R(70))):
        b = empty("wbar", wc, (0, 0, 0), (math.degrees(a), 0, 0))
        cyl("wbar_rod", 0.0065, 0.45, "steel", parent=b, loc=(0, 0, -0.26))
        P["bars"].append(b)
    P["clamp"] = clamp = empty("clamp", loc=(GD_W / 2 + 0.06, GD_Y0 - 0.09, 0.95))
    box("clamp_jaw", (0.08, 0.05, 0.06), "dark", parent=clamp)
    box("clamp_grip", (0.03, 0.18, 0.03), "amber_paint", parent=clamp, loc=(0, -0.1, -0.01))
    # cables (unit cylinders, oriented per frame)
    P["cables"] = [cyl("cable", 0.0035, 1.0, "steel", segs=8) for _ in (0, 1)]
    return P


def _place_seg(o, a, b):
    a, b = Vector(a), Vector(b); d = b - a
    o.location = (a + b) / 2
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.scale = (1, 1, max(d.length, 1e-4))


def set_sectional_door(P, u=0.0, wind=0.0, snap=0.0, ttime=0.0):
    """u: 0 closed .. 1 open. wind: drum/winding-cone spin (degrees). snap: 0..1 spring break (gap + spin)."""
    h = P["h"]; travel = GD_HV + 0.45
    sb0 = None
    for i, pv in enumerate(P["panels"]):
        s0 = i * h + u * travel
        (ya, za), (yb, zb) = gd_path(s0), gd_path(s0 + h)
        pv.location = (0, ya, za)
        pv.rotation_euler = (math.atan2(-(yb - ya), zb - za), 0, 0)
        if i == 0:
            sb0 = (ya, za)
    ty, tz = GD_TB
    for k, sx in enumerate((-1, 1)):
        x = sx * (GD_W / 2 - 0.02)
        _place_seg(P["cables"][k], (x, GD_Y0 - 0.045, tz), (x, GD_Y0 - 0.045 if u < 0.02 else sb0[0] + 0.005, sb0[1] + 0.12))
    spin = R(wind)
    for d in P["drums"]:
        d.rotation_euler = (spin, 0, 0)
    P["wcone"].rotation_euler = (spin * 0.5, 0, 0)
    P["spring_b_piv"].location = (0.52 + 0.035 * snap, 0, 0)
    P["spring_b_piv"].rotation_euler = (R(-540) * snap, 0, 0)


def build_extension_spring_set(font_path=None, x=GD_W / 2 + 0.2):
    """Extension spring above the right horizontal track (y from front pulley to rear hanger), with a safety cable
    through its centre anchored at both ends. Two halves for the snap demo. Returns parts dict."""
    P = {}
    z = GD_HV + GD_R + 0.09
    yf, yr = GD_Y0 - 0.55, GD_Y0 - 2.6
    P["root"] = root = empty("ext_set", loc=(x, 0, z))
    box("rear_hanger", (0.05, 0.05, 0.25), "dark", parent=root, loc=(0, yr, 0.1))
    box("front_bracket", (0.05, 0.05, 0.2), "dark", parent=root, loc=(0, GD_Y0 - 0.12, 0.08))
    cyl("pulley", 0.05, 0.02, "steel", along="x", parent=root, loc=(0, yf + 0.12, 0), segs=28)
    P["safety"] = cyl("safety_cable", 0.0035, (GD_Y0 - 0.12) - yr, "steel", along="y", segs=8, parent=root, loc=(0, (GD_Y0 - 0.12 + yr) / 2, 0))
    mid = (yf + yr + 0.05) / 2
    P["ha"] = ha = empty("ext_a", root, (0, mid, 0))
    P["hb"] = hb = empty("ext_b", root, (0, mid, 0))
    sa = helix("ext_spring_a", 0.03, 0.005, 0.0, (yf - mid), 22, "dark", parent=ha)
    sbp = helix("ext_spring_b", 0.03, 0.005, 0.0, (yr + 0.05 - mid), 22, "dark", parent=hb)
    for o in (sa, sbp):
        o.rotation_euler = (0, 0, R(90))   # helix runs along local X; turn it to run along Y
    P["springs"] = [sa, sbp]
    return P

# ---------------------------------------------------------------- mountain highway + runaway truck ramp (007)
# Local frame of the highway root: road runs along +Y (downhill direction), road surface z=0, lanes at x=+-1.8.
# The scene tilts the root by the grade (rotation about X) so the road really goes downhill toward +Y.
# Escape ramp: approach lane bends off to the right from y=RMP_Y0-40, gravel arrester bed centred at x=RMP_X from
# y=RMP_Y0, climbing RMP_SLOPE (local) and RMP_DEPTH deep; the left side of the bed is a cutaway (gravel visible).
RMP_X, RMP_Y0, RMP_LEN, RMP_W, RMP_SLOPE, RMP_DEPTH = 10.0, 60.0, 120.0, 8.0, 0.10, 0.9


def ramp_z(y):
    """Local height of the gravel bed surface at y (0 before the bed starts)."""
    return max(0.0, y - RMP_Y0) * RMP_SLOPE


def _road_mats():
    asphalt = _flatmat("asphalt", "#2A2C30", 0.8, bump=(160, 0.25))
    gravel = _flatmat("gravel", "#8F8676", 0.85, bump=(260, 0.9))
    rock = _flatmat("rock", "#5E5F63", 0.9, bump=(4, 0.6))
    grass = _flatmat("dry_grass", "#6E6A3A", 0.95, bump=(90, 0.4))
    pine = _flatmat("pine", "#1E3A26", 0.9, bump=(30, 0.5))
    bark = _flatmat("bark", "#3B2A1E", 0.9)
    paint_w = _flatmat("line_white", "#E8E8E2", 0.6)
    paint_y = _flatmat("line_yellow", "#E0A21A", 0.6)
    sign_y = _flatmat("sign_yellow", "#F2B21B", 0.45)
    sign_k = _flatmat("sign_black", "#0B0B0C", 0.6)
    snow = _flatmat("snow", "#DDE3EA", 0.7, bump=(6, 0.3))
    return dict(asphalt=asphalt, gravel=gravel, rock=rock, grass=grass, pine=pine, bark=bark, paint_w=paint_w,
                paint_y=paint_y, sign_y=sign_y, sign_k=sign_k, snow=snow)


def build_pine(loc, h=8.0, parent=None):
    M = _road_mats()
    t = empty("pine", parent, loc)
    cyl("trunk", 0.18, h * 0.3, M["bark"], segs=8, parent=t, loc=(0, 0, h * 0.15))
    for k in range(3):
        cyl("crown", h * (0.26 - 0.06 * k), h * 0.42, M["pine"], r2=0.0, segs=10, parent=t, loc=(0, 0, h * (0.36 + 0.2 * k)))
    return t


def build_road_sign(lines, loc, parent=None, font_path=None, w=2.6, h=1.6, rot_z=0.0, post_h=2.2):
    """Yellow rectangular warning sign facing -Y (toward traffic coming along +Y) on two posts."""
    M = _road_mats()
    s = empty("sign", parent, loc, (0, 0, rot_z))
    for sx in (-1, 1):
        box("post", (0.08, 0.08, post_h + h), "steel", parent=s, loc=(sx * w * 0.35, 0.05, (post_h + h) / 2))
    box("panel", (w, 0.04, h), M["sign_y"], bevel=0.03, parent=s, loc=(0, 0, post_h + h / 2))
    box("border", (w - 0.12, 0.045, h - 0.12), M["sign_k"], parent=s, loc=(0, 0.002, post_h + h / 2))
    box("inner", (w - 0.2, 0.05, h - 0.2), M["sign_y"], parent=s, loc=(0, 0.0, post_h + h / 2))
    n = len(lines); lh = (h - 0.3) / n
    for i, ln in enumerate(lines):
        text("sign_txt", ln, min(lh * 0.85, 0.5), "white", font_path, extrude=0.005, parent=s,
             loc=(0, -0.03, post_h + h - 0.15 - lh * (i + 0.5)), rot=(R(90), 0, 0)).data.materials[0] = M["sign_k"]
    return s


def build_mountain_highway(font_path=None, y0=-120.0, y1=320.0):
    """Two-lane mountain highway with shoulders, guardrail, pines, mountains and the runaway truck ramp. Returns parts."""
    M = _road_mats()
    P = {}
    P["root"] = root = empty("highway")
    L = y1 - y0; yc = (y0 + y1) / 2
    box("terrain", (400, L + 200, 0.2), M["grass"], parent=root, loc=(0, yc, -0.45))
    box("road", (8.6, L, 0.1), M["asphalt"], parent=root, loc=(0, yc, -0.05))
    for sx in (-1, 1):
        box("edge", (0.15, L, 0.012), M["paint_w"], parent=root, loc=(sx * 3.75, yc, 0.004))
        box("shoulder", (2.0, L, 0.08), M["gravel"], parent=root, loc=(sx * 5.3, yc, -0.08))
    for k in range(int(L / 12)):
        y = y0 + k * 12 + 3
        box("dash", (0.13, 3.0, 0.012), M["paint_y"], parent=root, loc=(-0.08, y, 0.004))
        box("dash", (0.13, 3.0, 0.012), M["paint_y"], parent=root, loc=(0.08, y, 0.004))
    # guardrail on the left (drop-off side) with posts
    box("rail", (0.06, L, 0.32), "steel", parent=root, loc=(-6.2, yc, 0.62))
    for k in range(int(L / 4)):
        box("rail_post", (0.1, 0.1, 0.8), "dark", parent=root, loc=(-6.25, y0 + k * 4, 0.4))
    # rock cut on the right before the ramp, slope on the left
    box("cut", (6.0, RMP_Y0 - 30 - y0, 9.0), M["rock"], parent=root, loc=(9.5, (y0 + RMP_Y0 - 30) / 2, 3.6), rot=(0, R(-18), 0))
    # approach lane (asphalt wedge) from the right lane to the bed
    ya, yb = RMP_Y0 - 40, RMP_Y0
    for k in range(10):
        u0, u1 = k / 10, (k + 1) / 10
        xa = 1.8 + (RMP_X - 1.8) * (u0 * u0 * (3 - 2 * u0)); xb = 1.8 + (RMP_X - 1.8) * (u1 * u1 * (3 - 2 * u1))
        box("approach", (abs(xb - xa) + 6.0, (yb - ya) / 10 + 0.2, 0.1), M["asphalt"], parent=root,
            loc=((xa + xb) / 2, ya + (yb - ya) * (u0 + u1) / 2, -0.049))
    box("approach_pad", (RMP_W + 2, 8, 0.1), M["asphalt"], parent=root, loc=(RMP_X, RMP_Y0 - 4, -0.048))
    # gravel arrester bed: tilted slab, top surface z = ramp_z(y)
    ang = math.atan(RMP_SLOPE); Lb = RMP_LEN / math.cos(ang)
    bed = empty("bed", root, (RMP_X, RMP_Y0, 0), (math.degrees(ang), 0, 0))
    P["bed"] = bed
    box("gravel_bed", (RMP_W, Lb, RMP_DEPTH), M["gravel"], parent=bed, loc=(0, Lb / 2, -RMP_DEPTH / 2))
    box("bed_floor", (RMP_W + 0.6, Lb, 0.25), "concrete", parent=bed, loc=(0, Lb / 2, -RMP_DEPTH - 0.12))
    box("curb_r", (0.6, Lb, RMP_DEPTH + 0.5), "concrete", parent=bed, loc=(RMP_W / 2 + 0.3, Lb / 2, -RMP_DEPTH / 2 + 0.2))
    for k in range(int(Lb / 20)):                                   # amber delineator posts along the right curb
        cyl("delin", 0.05, 1.2, "white", segs=8, parent=bed, loc=(RMP_W / 2 + 0.3, 10 + k * 20, 0.95))
        box("delin_r", (0.06, 0.02, 0.18), "amber_glow", parent=bed, loc=(RMP_W / 2 + 0.3, 10 + k * 20 - 0.05, 1.4))
    box("berm", (14, Lb, 2.0), M["grass"], parent=bed, loc=(RMP_W / 2 + 7.6, Lb / 2, -0.6))
    box("hill", (RMP_W + 30, Lb, 14.0), M["grass"], parent=bed, loc=(9.0, Lb / 2, -RMP_DEPTH - 0.25 - 7.0 - 0.01))
    # left fill with a removable window (fill_gap) where the gravel cross-section shows in the depth shot
    g0, g1 = 26.0, 40.0
    for a, b in ((0.0, g0), (g1, Lb)):
        box("fill_l", (6.0, b - a, 14.0), M["grass"], parent=bed, loc=(-RMP_W / 2 - 3.0, (a + b) / 2, 0.05 - 7.0))
    P["fill_gap"] = box("fill_gap", (6.0, g1 - g0, 14.0), M["grass"], parent=bed, loc=(-RMP_W / 2 - 3.0, (g0 + g1) / 2, 0.05 - 7.0))
    box("gap_ground", (6.0, g1 - g0, 12.0), M["grass"], parent=bed, loc=(-RMP_W / 2 - 3.0, (g0 + g1) / 2, -RMP_DEPTH - 0.6 - 6.0))
    P["gap"] = (g0, g1)
    # signs
    P["sign_grade"] = build_road_sign(["6% GRADE", "NEXT 5 MILES"], (5.2, -60, 0), root, font_path, w=2.6, h=1.6)
    P["sign_ramp"] = build_road_sign(["RUNAWAY", "TRUCK RAMP"], (5.4, RMP_Y0 - 70, 0), root, font_path, w=2.8, h=1.7)
    P["sign_ramp2"] = build_road_sign(["RUNAWAY", "TRUCK RAMP"], (RMP_X - 6.6, RMP_Y0 - 6, 0), root, font_path, w=2.2, h=1.4, rot_z=0)
    # pines, mountains
    import random
    rnd = random.Random(7)
    for k in range(70):
        side = -1 if k % 2 else 1
        x = side * rnd.uniform(9, 45) + (12 if side > 0 else 0)
        y = rnd.uniform(y0 + 20, y1 - 20)
        if side > 0 and abs(x - RMP_X) < 16 and y > RMP_Y0 - 45:
            x += 22
        build_pine((x, y, -0.35), rnd.uniform(7, 13), root)
    tex = bpy.data.textures.get("mtn_noise") or bpy.data.textures.new("mtn_noise", "CLOUDS")
    tex.noise_scale = 60.0; tex.noise_depth = 4
    for k, (x, y, r, h) in enumerate([(-160, 260, 140, 120), (40, 420, 180, 150), (220, 300, 150, 110), (-60, 520, 220, 170),
                                      (-260, 120, 120, 90), (260, 80, 120, 80)]):
        m = ball("mtn", 1.0, M["rock"], scale=(r, r * 0.8, h), parent=root, loc=(x, y, -h * 0.15))
        md = m.modifiers.new("disp", "DISPLACE"); md.texture = tex; md.strength = h * 0.35; md.mid_level = 0.5
        md.texture_coords = "LOCAL"
    return P


def build_truck_wheel(name, parent, loc, dual=False, side=1):
    """Truck wheel (radius 0.51) spinning about local X. Returns the spin empty."""
    w = empty(name, parent, loc)
    offs = (0.0,) if not dual else (-0.16, 0.16)
    for dx in offs:
        cyl("tire", 0.51, 0.28, "rubber", along="x", segs=40, parent=w, loc=(dx, 0, 0), bevel=0.04)
        cyl("rim", 0.3, 0.29, "steel", along="x", segs=32, parent=w, loc=(dx, 0, 0))
    cyl("hub", 0.12, 0.33 if not dual else 0.62, "dark", along="x", segs=16, parent=w)
    for k in range(4):
        box("lug", (0.31 if not dual else 0.64, 0.05, 0.05), "dark", parent=w, loc=(0, 0.19 * math.cos(k * 1.571), 0.19 * math.sin(k * 1.571)))
    return w


def build_semi_truck(font_path=None, rivet_seat=True):
    """Generic conventional semi (no brand): long hood, sleeper cab, 53-ft-class box trailer. Faces +Y, ground z=0,
    steer axle at y=0. The cab is a hollow shell (camera can sit inside). Returns parts dict."""
    P = {"wheels": [], "drums": []}
    P["root"] = root = empty("semi")
    paint = _flatmat("truck_red", "#7E1A16", 0.3, coat=0.8)
    chrome = _flatmat("chrome", "#E8EAEE", 0.08, metal=1.0)
    trailer_m = _flatmat("trailer", "#D9DCE0", 0.45, bump=(20, 0.02))
    glass = _flatmat("cab_glass", "#0E141C", 0.05, coat=1.0)
    seat = _flatmat("seat", "#1A1C22", 0.8, bump=(120, 0.1))
    fl, rf = 1.25, 3.15                                            # cab floor, roof
    # chassis
    box("frame", (1.0, 12.0, 0.3), "dark", parent=root, loc=(0, -4.2, 0.95))
    # hood + grille + bumper
    box("hood", (2.1, 2.3, 1.0), paint, bevel=0.15, parent=root, loc=(0, 1.15, 1.55))
    box("grille", (1.2, 0.08, 0.95), chrome, bevel=0.03, parent=root, loc=(0, 2.32, 1.5))
    for k in range(8):
        box("grille_bar", (1.1, 0.1, 0.03), "dark", parent=root, loc=(0, 2.35, 1.12 + k * 0.11))
    box("bumper", (2.5, 0.3, 0.35), chrome, bevel=0.05, parent=root, loc=(0, 2.45, 0.75))
    for sx in (-1, 1):
        box("fender", (0.45, 1.6, 0.25), paint, bevel=0.1, parent=root, loc=(sx * 1.08, 0.2, 1.05))
        cyl("headlamp", 0.11, 0.06, "white_glow", along="y", parent=root, loc=(sx * 0.85, 2.33, 1.35))
        cyl("stack", 0.09, 2.6, chrome, segs=16, parent=root, loc=(sx * 1.2, -2.0, 2.7))
        cyl("tank", 0.33, 1.4, chrome, along="y", segs=28, parent=root, loc=(sx * 0.95, -1.4, 0.78))
    # cab shell: floor, back, roof, sides with windows, open windshield frame, dash
    cab = empty("cab", root, (0, 0, 0)); P["cab"] = cab
    box("cab_floor", (2.4, 1.9, 0.08), "dark", parent=cab, loc=(0, -0.95, fl))
    box("cab_back", (2.4, 0.08, rf - fl), paint, parent=cab, loc=(0, -1.9, (fl + rf) / 2))
    box("cab_roof", (2.4, 1.95, 0.1), paint, bevel=0.04, parent=cab, loc=(0, -0.95, rf))
    box("cab_lower_front", (2.4, 0.08, 2.05 - fl), paint, parent=cab, loc=(0, 0.0, (fl + 2.05) / 2))
    for sx in (-1, 1):
        box("cab_side_low", (0.08, 1.9, 2.1 - fl), paint, parent=cab, loc=(sx * 1.2, -0.95, (fl + 2.1) / 2))
        box("cab_side_back", (0.08, 0.5, rf - 2.1), paint, parent=cab, loc=(sx * 1.2, -1.65, (2.1 + rf) / 2))
        box("cab_pillar", (0.08, 0.12, rf - 2.05), paint, parent=cab, loc=(sx * 1.16, 0.0, (2.05 + rf) / 2))
        box("cab_side_glass", (0.02, 1.3, rf - 2.2), glass, parent=cab, loc=(sx * 1.2, -0.75, (2.1 + rf) / 2 - 0.02))
        box("mirror", (0.08, 0.15, 0.45), chrome, parent=cab, loc=(sx * 1.45, 0.05, 2.4))
    box("cab_center_post", (0.08, 0.08, rf - 2.05), paint, parent=cab, loc=(0, 0.0, (2.05 + rf) / 2))
    box("dash", (2.3, 0.45, 0.25), "dark", bevel=0.04, parent=cab, loc=(0, -0.28, 1.95))
    box("dash_glow", (0.5, 0.02, 0.1), "amber_soft", parent=cab, loc=(-0.55, -0.51, 1.98))
    P["speedo"] = text("speedo", "55", 0.07, "amber_glow", font_path, extrude=0.002, parent=cab, loc=(-0.55, -0.525, 1.98), rot=(R(80), 0, 0))
    col = empty("steer_col", cab, (-0.55, -0.45, 2.15), (-55, 0, 0))
    cyl("column", 0.03, 0.4, "dark", parent=col, loc=(0, 0, -0.1))
    P["wheel_root"] = sw = empty("steer_wheel", col, (0, 0, -0.32))
    torus("steer", 0.22, 0.018, "dark", parent=sw)
    box("spoke", (0.42, 0.03, 0.02), "dark", parent=sw)
    box("seat_base", (0.55, 0.55, 0.45), seat, bevel=0.04, parent=cab, loc=(-0.55, -1.35, fl + 0.225))
    box("seat_back", (0.55, 0.12, 0.75), seat, bevel=0.04, parent=cab, loc=(-0.55, -1.68, fl + 0.8))
    box("seat_base2", (0.55, 0.55, 0.45), seat, bevel=0.04, parent=cab, loc=(0.55, -1.35, fl + 0.225))
    P["gear"] = g = empty("gear_lever", cab, (-0.1, -1.0, fl + 0.05))
    cyl("lever", 0.014, 0.75, "steel", parent=g, loc=(0, 0, 0.37))
    ball("knob", 0.045, "dark", parent=g, loc=(0, 0, 0.76))
    P["pedal"] = build_pedal(loc=(-0.655, -0.62, fl + 0.04))
    P["pedal"].parent = cab
    # sleeper
    box("sleeper", (2.4, 1.8, 2.8), paint, bevel=0.1, parent=root, loc=(0, -2.85, 2.4))
    box("fairing", (2.3, 1.2, 0.7), paint, bevel=0.2, parent=root, loc=(0, -1.6, 3.5))
    # wheels (steer single, two drive axles dual) + brake drum glow discs behind the drive rims
    for sx in (-1, 1):
        P["wheels"].append(build_truck_wheel("w_steer", root, (sx * 1.0, 0.0, 0.51)))
        for ay in (-3.6, -4.9):
            w = build_truck_wheel("w_drive", root, (sx * 0.92, ay, 0.51), dual=True)
            P["wheels"].append(w)
            d = cyl("drum_glow", 0.27, 0.03, "dark", along="x", segs=24, parent=root, loc=(sx * 1.24, ay, 0.51))
            P["drums"].append(d)
    # trailer
    tr = empty("trailer", root, (0, 0, 0)); P["trailer"] = tr
    box("box", (2.6, 13.6, 2.9), trailer_m, bevel=0.03, parent=tr, loc=(0, -10.2, 2.75))
    box("stripe", (2.62, 13.6, 0.12), "amber_paint", parent=tr, loc=(0, -10.2, 1.45))
    box("skirt", (2.5, 13.0, 0.3), "dark", parent=tr, loc=(0, -10.2, 1.2))
    for sx in (-1, 1):
        for ay in (-14.6, -15.9):
            w = build_truck_wheel("w_trl", tr, (sx * 0.92, ay, 0.51), dual=True)
            P["wheels"].append(w)
            d = cyl("drum_glow", 0.27, 0.03, "dark", along="x", segs=24, parent=tr, loc=(sx * 1.24, ay, 0.51))
            P["drums"].append(d)
    for sx in (-1, 1):
        box("tail", (0.2, 0.05, 0.1), "amber_glow", parent=tr, loc=(sx * 1.0, -17.01, 1.5))
    return P


def build_brake_drum(font_path=None):
    """Cutaway truck drum brake facing -Y (open side toward the camera): drum, two shoes with linings, S-cam,
    anchor pin, return spring, hub. Drum radius ~0.21 m. Returns parts dict (drum is scaled for 'expansion')."""
    P = {}
    P["root"] = root = empty("drum_brake", rot=(-90, 0, 0))      # lathe axis Z -> world Y (open side at -Y)
    P["drum"] = drum = empty("drum", root)
    prof = [(0.206, -0.11), (0.235, -0.11), (0.24, -0.09), (0.24, 0.1), (0.235, 0.12), (0.06, 0.12), (0.06, 0.1), (0.206, 0.1)]
    P["drum_mesh"] = lathe("drum_shell", prof, "steel", a0=-30, sweep=300, steps=100, parent=drum)
    for k in range(8):
        a = R(k * 45)
        cyl("fin", 0.008, 0.2, "dark", segs=8, parent=drum, loc=(0.245 * math.cos(a), 0.245 * math.sin(a), 0.0))
    lathe("hub", [(0.02, -0.02), (0.07, -0.02), (0.07, 0.16), (0.02, 0.16)], "dark", parent=root)
    P["shoes"] = []; P["linings"] = []
    for k, a0 in enumerate((15, 195)):
        sh = lathe("shoe", [(0.15, -0.055), (0.17, -0.055), (0.17, 0.055), (0.15, 0.055)], "dark", a0=a0, sweep=150, steps=40, parent=root)
        ln = lathe("lining", [(0.17, -0.05), (0.205, -0.05), (0.205, 0.05), (0.17, 0.05)], _flatmat("lining", "#4A3B30", 0.95, bump=(200, 0.4)),
                   a0=a0 + 4, sweep=142, steps=40, parent=root)
        lathe("web", [(0.08, -0.008), (0.15, -0.008), (0.15, 0.008), (0.08, 0.008)], "dark", a0=a0 + 10, sweep=130, steps=30, parent=root)
        P["shoes"].append(sh); P["linings"].append(ln)
    cyl("anchor", 0.022, 0.13, "steel", parent=root, loc=(-0.16, 0, 0))
    P["cam"] = cam = empty("s_cam", root, (0.165, 0, 0))
    box("cam_lobe", (0.07, 0.03, 0.11), "amber_paint", bevel=0.01, parent=cam)
    cyl("camshaft", 0.018, 0.4, "steel", parent=cam, loc=(0, 0, 0.2))
    cyl("spring", 0.012, 0.26, "amber_paint", along="y", parent=root, loc=(0.0, 0.0, -0.045))
    return P


def build_gravel_patch(loc=(0, 0, 0), size=(0.9, 0.7), r=0.011, parent=None, seed=3, hi=0):
    """Macro patch of rounded, near-single-size pea gravel: linked-mesh spheres (cheap instances) on a gravel slab.
    Returns (root, stones list, highlighted stones list)."""
    import random
    rnd = random.Random(seed)
    root = empty("gravel_patch", parent, loc)
    box("patch_base", (size[0] + 0.2, size[1] + 0.2, 0.04), _road_mats()["gravel"], parent=root, loc=(0, 0, -0.02))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=7, radius=1.0)
    me = bpy.data.meshes.new("stone"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    cols = [_flatmat("stone_a", "#9A9184", 0.55, bump=(30, 0.2)), _flatmat("stone_b", "#7C746A", 0.6, bump=(30, 0.2)),
            _flatmat("stone_c", "#B2A897", 0.5, bump=(30, 0.2))]
    stones, hl = [], []
    n = int(size[0] / (2 * r)); m = int(size[1] / (2 * r))
    for i in range(n):
        for j in range(m):
            for layer in (0, 1):
                if layer and rnd.random() < 0.35:
                    continue
                o = link(bpy.data.objects.new("stone", me))
                o.parent = root
                x = -size[0] / 2 + (i + 0.5 + (0.5 if layer else 0)) * 2 * r + rnd.uniform(-0.2, 0.2) * r
                y = -size[1] / 2 + (j + 0.5 + (0.5 if layer else 0)) * 2 * r + rnd.uniform(-0.2, 0.2) * r
                s = r * rnd.uniform(0.85, 1.1)
                o.location = (x, y, s * (0.9 + 1.35 * layer)); o.scale = (s, s * rnd.uniform(0.9, 1.05), s * rnd.uniform(0.85, 1.0))
                o.rotation_euler = (rnd.random() * 6, rnd.random() * 6, rnd.random() * 6)
                o.data = me
                stones.append(o)
                o["mat"] = rnd.randrange(3)
    # per-object material via object-linked slot
    me.materials.append(cols[0])
    for o in stones:
        o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = cols[o["mat"]]
    return root, stones


# ---------------------------------------------------------------- 008: kitchen + stovetop pressure cooker

KT_Z = 0.92                     # countertop height
PC_LOC = (0.0, 0.55, KT_Z + 0.012)   # cooker base on the front-centre burner
PC_R, PC_H = 0.114, 0.17        # pot inner radius (9 in lid), pot height


def steam_mat():
    if "steam" in _cache and _cache["steam"].name in bpy.data.materials:
        return _cache["steam"]
    m, nt, b = _mat("LL_steam")
    b.inputs["Base Color"].default_value = lin(WHITE); b.inputs["Roughness"].default_value = 0.9
    b.inputs["Alpha"].default_value = 0.25
    b.inputs["Emission Color"].default_value = lin(WHITE); b.inputs["Emission Strength"].default_value = 0.4
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    _cache["steam"] = m
    return m


def build_kitchen(font_path=None):
    """US kitchen seen from the front (camera at -Y looking +Y). Counter run along X at y 0.3..0.95, top KT_Z,
    electric smooth-top range in the middle (burner under PC_LOC), backsplash wall at y=1.0, upper cabinets,
    window over the sink on the left, fridge on the right. Floor z=0. Returns root."""
    root = empty("kitchen")
    wallp = _flatmat("k_wall", "#1E2B44", 0.75, bump=(30, 0.04))
    tile = _flatmat("k_tile", "#56657C", 0.3, coat=0.3, bump=(6, 0.03))
    stone = _flatmat("k_stone", "#262A31", 0.3, coat=0.5, bump=(18, 0.05))
    cab = _flatmat("k_cab", "#0B2A5C", 0.45, coat=0.3)
    wood = _flatmat("k_floor", "#6E5238", 0.55, bump=(12, 0.12))
    glass = _flatmat("k_cooktop", "#07080A", 0.06, coat=1.0)
    box("floor", (7, 6, 0.1), wood, parent=root, loc=(0, -1.0, -0.05))
    box("backwall", (7, 0.1, 3.0), wallp, parent=root, loc=(0, 1.05, 1.5))
    box("splash", (4.2, 0.02, 0.55), tile, parent=root, loc=(0, 0.99, KT_Z + 0.29))
    for k in range(-10, 11):                                 # grout lines
        box("grout", (0.003, 0.004, 0.55), _flatmat("k_grout", "#3A4556", 0.8), parent=root, loc=(k * 0.2, 0.978, KT_Z + 0.29))
    for k in range(3):
        box("grout_h", (4.2, 0.004, 0.003), _flatmat("k_grout", "#3A4556", 0.8), parent=root, loc=(0, 0.978, KT_Z + 0.1 + k * 0.18))
    box("side_l", (0.1, 6, 3.0), wallp, parent=root, loc=(-3.0, -1.0, 1.5))
    # base cabinets + countertop (gap for the range at x -0.38..0.38)
    for x0, x1 in ((-2.1, -0.39), (0.39, 1.4)):
        w = x1 - x0; cx = (x0 + x1) / 2
        box("base", (w, 0.6, KT_Z - 0.1), cab, bevel=0.01, parent=root, loc=(cx, 0.68, (KT_Z - 0.1) / 2 + 0.08))
        box("toe", (w, 0.55, 0.08), "dark", parent=root, loc=(cx, 0.7, 0.04))
        box("top", (w + 0.02, 0.66, 0.04), stone, bevel=0.006, parent=root, loc=(cx, 0.65, KT_Z - 0.02))
        n = max(1, round(w / 0.55))
        for k in range(n):
            dx = x0 + w * (k + 0.5) / n
            box("door", (w / n - 0.02, 0.02, KT_Z - 0.2), cab, bevel=0.008, parent=root, loc=(dx, 0.37, (KT_Z - 0.2) / 2 + 0.12))
            box("pull", (0.12, 0.02, 0.015), "steel", parent=root, loc=(dx, 0.355, KT_Z - 0.18))
    # range: steel body, black glass top, oven door, knobs on the back guard
    box("range", (0.76, 0.64, KT_Z - 0.02), "steel", bevel=0.01, parent=root, loc=(0, 0.67, (KT_Z - 0.02) / 2))
    box("cooktop", (0.76, 0.64, 0.012), glass, bevel=0.004, parent=root, loc=(0, 0.66, KT_Z + 0.006 - 0.012))
    box("oven_door", (0.68, 0.02, 0.5), glass, bevel=0.01, parent=root, loc=(0, 0.345, 0.45))
    box("oven_bar", (0.6, 0.03, 0.025), "steel", parent=root, loc=(0, 0.32, 0.74))
    box("guard", (0.76, 0.08, 0.12), "steel", bevel=0.01, parent=root, loc=(0, 0.95, KT_Z + 0.06))
    for k in range(4):
        cyl("knob", 0.02, 0.03, "dark", along="y", parent=root, loc=(-0.27 + k * 0.18, 0.905, KT_Z + 0.06))
    burners = {}
    for name, (bx, by) in {"fc": (PC_LOC[0], PC_LOC[1]), "bl": (-0.19, 0.82), "br": (0.19, 0.82)}.items():
        burners[name] = torus("burner_" + name, 0.09 if name == "fc" else 0.07, 0.003, "dark", segs=48, rs=6,
                              parent=root, loc=(bx, by, KT_Z + 0.001))
    root["burner_fc"] = burners["fc"].name
    # upper cabinets, range hood, window
    for x0, x1 in ((-2.1, -1.3), (0.45, 1.4)):
        w = x1 - x0
        box("upper", (w, 0.34, 0.75), cab, bevel=0.01, parent=root, loc=((x0 + x1) / 2, 0.85, 1.95))
    box("hood", (0.78, 0.5, 0.14), "steel", bevel=0.01, parent=root, loc=(0, 0.76, 1.72))
    box("hood_flue", (0.3, 0.25, 0.6), "steel", parent=root, loc=(0, 0.88, 2.1))
    box("hood_light", (0.5, 0.06, 0.006), "white_glow", parent=root, loc=(0, 0.62, 1.647))
    box("window", (0.9, 0.02, 0.8), _flatmat("k_sky", "#9FC3E6", 0.2), parent=root, loc=(-0.85, 1.0, 1.75))
    box("win_frame", (0.98, 0.03, 0.06), "white", parent=root, loc=(-0.85, 0.99, 1.33))
    box("win_frame2", (0.98, 0.03, 0.06), "white", parent=root, loc=(-0.85, 0.99, 2.17))
    box("win_mull", (0.04, 0.03, 0.8), "white", parent=root, loc=(-0.85, 0.99, 1.75))
    box("sink", (0.6, 0.42, 0.02), "steel", parent=root, loc=(-0.85, 0.62, KT_Z + 0.002))
    cyl("faucet", 0.015, 0.3, "steel", parent=root, loc=(-0.85, 0.88, KT_Z + 0.15))
    cyl("spout", 0.012, 0.2, "steel", along="y", parent=root, loc=(-0.85, 0.79, KT_Z + 0.29))
    # fridge
    box("fridge", (0.9, 0.75, 1.8), "steel", bevel=0.02, parent=root, loc=(1.9, 0.62, 0.9))
    box("fridge_gap", (0.004, 0.02, 1.7), "dark", parent=root, loc=(1.9, 0.245, 0.92))
    for sx in (-1, 1):
        box("fridge_h", (0.025, 0.04, 0.6), "dark", parent=root, loc=(1.9 + sx * 0.05, 0.22, 1.1))
    # counter props: cutting board, jar, utensil crock
    box("board", (0.38, 0.25, 0.02), _flatmat("k_board", "#9A7449", 0.6, bump=(30, 0.1)), bevel=0.01, parent=root, loc=(0.85, 0.6, KT_Z + 0.01))
    cyl("crock", 0.06, 0.14, "white", parent=root, loc=(-0.6, 0.82, KT_Z + 0.07))
    for k in range(3):
        cyl("utensil", 0.008, 0.3, "dark", parent=root, loc=(-0.6 + 0.02 * (k - 1), 0.82, KT_Z + 0.2), rot=(R(6 * (k - 1)), R(5), 0))
    return root


def build_pressure_cooker(font_path=None, loc=PC_LOC):
    """Stovetop pressure cooker (no brand). Pot r=PC_R, height PC_H, long pot handle toward -X, lid with bayonet
    tabs under pot-rim lugs, lid handle, centre vent pipe + weighted regulator, pressure lock pin, backup relief
    valve and black rubber overpressure plug. Front quadrant of the pot shell can be swapped for a cutaway with
    water + steam inside. Returns parts dict; use set_pressure_cooker()."""
    P = {}
    P["root"] = root = empty("pcooker", loc=loc)
    r, h = PC_R, PC_H
    shell = [(r, 0.012), (r + 0.004, 0.0), (r + 0.006, 0.0), (r + 0.006, h - 0.012), (r + 0.016, h - 0.004),
             (r + 0.016, h), (r, h), (r, 0.012)]
    P["pot_full"] = lathe("pot", shell + [], "steel", parent=root)
    P["pot_cut"] = lathe("pot_cut", shell, "steel", a0=-45, sweep=270, steps=90, parent=root)   # gap faces -Y (camera)
    cyl("pot_floor", r + 0.006, 0.012, "dark", parent=root, loc=(0, 0, 0.006))
    # long pot handle (screen-left) + helper handle (right)
    box("pot_handle_bracket", (0.05, 0.03, 0.025), "dark", parent=root, loc=(-(r + 0.03), 0, h - 0.03))
    box("pot_handle", (0.17, 0.034, 0.03), "rubber", bevel=0.01, parent=root, loc=(-(r + 0.13), 0, h - 0.028))
    box("helper", (0.05, 0.05, 0.02), "rubber", bevel=0.008, parent=root, loc=(r + 0.04, 0, h - 0.03))
    # rim lugs (4, inward, just under the rim top)
    P["lugs"] = []
    for k in range(4):
        a = R(45 + 90 * k)
        o = box("rim_lug", (0.03, 0.018, 0.008), "steel", parent=root,
                loc=((r + 0.004) * math.cos(a), (r + 0.004) * math.sin(a), h - 0.008), rot=(0, 0, a + R(90)))
        P["lugs"].append(o)
    # water + steam inside (seen through the cutaway)
    P["water"] = lathe("water", [(0.0, 0.012), (r - 0.002, 0.012), (r - 0.002, 0.07), (0.0, 0.07)], "air", parent=root)
    P["food"] = []
    for k, (x, y) in enumerate([(-0.04, -0.02), (0.03, 0.03), (0.0, -0.05), (0.05, -0.03)]):
        P["food"].append(ball("food", 0.022, _flatmat("k_food", "#B5642E", 0.6), scale=(1.2, 1, 0.8), parent=root, loc=(x, y, 0.07)))
    P["steam_in"] = [ball("steam_in", 0.018 + 0.006 * (k % 3), steam_mat(), parent=root,
                          loc=(0.07 * math.cos(k * 2.1), 0.07 * math.sin(k * 2.1), 0.09 + 0.012 * (k % 4))) for k in range(9)]
    P["up_arrows"] = [arrow("p_arrow", (x, y, 0.1), (x, y, h - 0.012), "cyan_glow", r=0.0035, head=0.016, parent=root)
                      for x, y in ((-0.06, 0.0), (0.0, 0.0), (0.06, 0.0), (-0.03, -0.05), (0.03, -0.05))]
    # lid (rotates about Z for the bayonet twist)
    P["lid"] = lid = empty("lid", root, (0, 0, h))
    P["lid_mesh"] = lathe("lid_dome", [(0.0, 0.035), (0.04, 0.034), (0.08, 0.026), (r - 0.002, 0.008), (r - 0.002, -0.006),
                                       (r - 0.008, -0.006), (r - 0.012, 0.004), (0.0, 0.026)], "steel", parent=lid)
    torus("gasket", r - 0.006, 0.004, "rubber", segs=64, rs=8, parent=lid, loc=(0, 0, -0.002))
    P["tabs"] = []
    for k in range(4):
        a = R(45 + 90 * k)
        P["tabs"].append(box("lid_tab", (0.032, 0.016, 0.006), "steel", parent=lid,
                             loc=((r + 0.002) * math.cos(a), (r + 0.002) * math.sin(a), -0.014), rot=(0, 0, a + R(90))))
    box("lid_handle_bracket", (0.05, 0.03, 0.02), "dark", parent=lid, loc=(-(r + 0.025), 0, 0.006))
    P["lid_handle"] = box("lid_handle", (0.16, 0.03, 0.026), "rubber", bevel=0.01, parent=lid, loc=(-(r + 0.12), 0, 0.012))
    # centre vent pipe + weighted regulator
    cyl("vent_pipe", 0.006, 0.03, "steel", parent=lid, loc=(0, 0, 0.05))
    P["reg"] = reg = empty("regulator", lid, (0, 0, 0.066))
    cyl("reg_body", 0.018, 0.028, "dark", parent=reg, loc=(0, 0, 0.0))
    cyl("reg_cap", 0.012, 0.014, "dark", parent=reg, loc=(0, 0, 0.02))
    ball("reg_knob", 0.009, "amber_paint", parent=reg, loc=(0, 0, 0.032))
    # pressure lock pin (near the handle), backup relief valve, rubber overpressure plug
    cyl("lock_boss", 0.009, 0.012, "steel", parent=lid, loc=(-0.07, 0.0, 0.022))
    P["lock"] = cyl("lock_pin", 0.0045, 0.02, "amber_paint", parent=lid, loc=(-0.07, 0.0, 0.022))
    cyl("relief_boss", 0.01, 0.012, "steel", parent=lid, loc=(0.035, -0.05, 0.026))
    P["relief"] = rv = empty("relief", lid, (0.035, -0.05, 0.034))
    cyl("relief_cap", 0.009, 0.01, "steel", parent=rv)
    P["plug"] = pl = empty("plug", lid, (0.03, 0.055, 0.03))
    cyl("plug_body", 0.008, 0.016, "rubber", parent=pl)
    cyl("plug_rim", 0.011, 0.004, "rubber", parent=pl, loc=(0, 0, 0.008))
    # steam jets (regulator, relief, plug): small puffs scaled by set_pressure_cooker
    P["jets"] = {}
    for key, (x, y, z) in {"reg": (0, 0, 0.11), "relief": (0.035, -0.05, 0.05), "plug": (0.03, 0.055, 0.05)}.items():
        P["jets"][key] = [ball("jet_" + key, 0.009, steam_mat(), parent=lid, loc=(x, y, z + 0.02 * k)) for k in range(6)]
    P["xray_targets"] = [P["pot_full"], P["pot_cut"], P["lid_mesh"]]
    return P


def set_pressure_cooker(P, t=0.0, twist=0.0, lock=0.0, reg_lift=0.0, reg_steam=0.0, relief=0.0, relief_steam=0.0,
                        plug=0.0, plug_steam=0.0, cutaway=False, inside=0.0, arrows=0.0, lid_up=0.0, xray=False, glow=()):
    """twist: lid rotation (0 = locked under the lugs, 1 = turned 40 deg open); lid_up lifts the lid (m).
    lock/reg_lift/relief: 0..1 travel; plug: 0..1 pops the plug up and away; *_steam 0..1 jet strength.
    inside: steam bubbles in the pot; arrows: pressure arrow scale; glow: part names to light amber."""
    P["lid"].rotation_euler = (0, 0, R(-40 * twist))
    P["lid"].location = (0, 0, PC_H + lid_up)
    P["lock"].location = (-0.07, 0.0, 0.022 + 0.012 * lock)
    P["reg"].location = (0, 0, 0.066 + 0.008 * reg_lift + 0.0015 * reg_lift * math.sin(t * 40))
    P["relief"].location = (0.035, -0.05, 0.034 + 0.008 * relief)
    P["plug"].location = (0.03 + 0.05 * plug, 0.055 + 0.02 * plug, 0.03 + 0.16 * plug)
    P["plug"].rotation_euler = (R(250 * plug), R(90 * plug), 0)
    show(P["pot_full"], not cutaway); show(P["pot_cut"], cutaway)
    for o in [P["water"]] + P["food"]:
        o.hide_render = not cutaway
    for k, o in enumerate(P["steam_in"]):
        o.hide_render = not (cutaway and inside > 0.02)
        s = max(inside, 1e-3) * (0.8 + 0.3 * math.sin(t * 3 + k))
        o.scale = (s, s, s)
        o.location.z = 0.085 + 0.06 * ((t * 0.35 + k * 0.13) % 1.0)
    for a in P["up_arrows"]:
        a.scale = (1, 1, max(arrows, 1e-3)); show(a, arrows > 0.02)
    for key, amt in (("reg", reg_steam), ("relief", relief_steam), ("plug", plug_steam)):
        for k, o in enumerate(P["jets"][key]):
            ph = (t * 2.2 + k / 6.0) % 1.0
            s = max(amt * (0.6 + 1.6 * ph), 1e-3)
            o.scale = (s, s, s * 1.3)
            base = {"reg": 0.1, "relief": 0.045, "plug": 0.045}[key]
            o.location.z = base + 0.12 * ph * amt
            o.hide_render = amt < 0.02
    m = mat("xray") if xray else mat("steel")
    for o in P["xray_targets"]:
        o.material_slots[0].material = m
    lit = {"lugs": P["lugs"] + P["tabs"], "lock": [P["lock"]], "reg": list(P["reg"].children),
           "relief": list(P["relief"].children), "plug": list(P["plug"].children)}
    base = {"lugs": "steel", "lock": "amber_paint", "reg": None, "relief": "steel", "plug": "rubber"}
    for key, objs in lit.items():
        for o in objs:
            if key == "reg":
                o.material_slots[0].material = mat("amber_glow") if key in glow else mat("amber_paint" if o.name.startswith("reg_knob") else "dark")
            else:
                o.material_slots[0].material = mat("amber_glow" if key in glow else base[key])


def tag_plate(o, pad=0.35):
    """Navy backing plate behind a text tag (child of the text, local -Z) so tags read on bright sets."""
    bpy.context.view_layer.update()
    sz = o.data.size
    dx, dy = o.dimensions.x + pad * sz, o.dimensions.y + pad * sz
    pl = box(o.name + "_plate", (dx, dy, 0.0005), _flatmat("tag_plate", "#061E46", 0.7), parent=o, loc=(0, 0, -0.0015))
    ed = box(o.name + "_edge", (dx + 0.12 * sz, dy + 0.12 * sz, 0.0004), "amber_soft", parent=o, loc=(0, 0, -0.002))
    return pl

# ---------------------------------------------------------------- gas station + fuel nozzle (009)

GS_LOC = (40.0, 0.0, 0.0)          # gas station set origin (far from the Latch Lab)
NZ_TIP = (0.264, 0.0, -0.077)      # fuel nozzle spout tip (local, scale 1)
NZ_HOLE = (0.253, 0.0, -0.072)     # sensing hole near the tip (local)
NZ_DIA = (-0.01, 0.0, 0.037)       # diaphragm (local)
NZ_VEN = (0.02, 0.0, 0.0)          # venturi throat (local)
NZ_VALVE = (-0.09, 0.0, 0.0)       # main valve + spring (local)


def fuel_mat():
    if "fuel" in _cache and _cache["fuel"].name in bpy.data.materials:
        return _cache["fuel"]
    m, nt, b = _mat("LL_fuel")
    b.inputs["Base Color"].default_value = lin("#F0A00C"); b.inputs["Roughness"].default_value = 0.05
    b.inputs["Alpha"].default_value = 0.5
    b.inputs["Emission Color"].default_value = lin(AMBER); b.inputs["Emission Strength"].default_value = 1.5
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    _cache["fuel"] = m
    return m


def build_sedan(loc=(0, 0, 0), paint="#3A4A63", parent=None):
    """Generic four-door sedan (no brand), long axis along Y, front toward +Y, fuel door on the right rear (+X side).
    Returns parts dict with "neck" = world-ish local point of the filler neck mouth (relative to loc)."""
    P = {}
    root = P["root"] = empty("sedan", parent=parent, loc=loc)
    pm = _flatmat("car_paint_" + paint.strip("#"), paint, 0.3, metal=0.6, coat=1.0)
    box("lower", (1.8, 4.6, 0.56), pm, bevel=0.14, parent=root, loc=(0, 0, 0.62))
    box("hood_slope", (1.74, 1.2, 0.16), pm, bevel=0.07, parent=root, loc=(0, 1.55, 0.88), rot=(R(-4), 0, 0))
    box("cabin", (1.56, 2.3, 0.5), "glass_dark", bevel=0.16, parent=root, loc=(0, -0.25, 1.12))
    box("roof", (1.5, 1.6, 0.06), pm, bevel=0.03, parent=root, loc=(0, -0.3, 1.38))
    for sx in (-1, 1):
        box("pillar", (0.05, 0.12, 0.48), pm, parent=root, loc=(sx * 0.77, -0.25, 1.12))
        box("sill", (0.04, 2.9, 0.08), "dark", parent=root, loc=(sx * 0.9, 0, 0.38))
    for sx in (-1, 1):
        for sy in (-1, 1):
            w = empty("wheel", root, (sx * 0.82, sy * 1.42, 0.33))
            cyl("tire", 0.33, 0.22, "rubber", along="x", parent=w, bevel=0.04)
            cyl("hub", 0.2, 0.226, "steel", along="x", parent=w)
            cyl("hub_c", 0.06, 0.232, "dark", along="x", parent=w)
    box("tail_l", (1.5, 0.04, 0.09), _flatmat("tail_red", "#8E1414", 0.3, coat=0.8), parent=root, loc=(0, -2.31, 0.78))
    box("head_l", (1.4, 0.04, 0.07), "white_glow", parent=root, loc=(0, 2.31, 0.76))
    box("bumper_r", (1.7, 0.1, 0.16), "dark", bevel=0.04, parent=root, loc=(0, -2.3, 0.48))
    # fuel door (open, hinged toward the front) + filler neck
    cyl("fuel_recess", 0.085, 0.02, "dark", along="x", parent=root, loc=(0.9, -1.25, 0.8))
    cyl("fuel_neck", 0.032, 0.04, "steel", along="x", parent=root, loc=(0.895, -1.25, 0.8))
    cyl("fuel_neck_in", 0.022, 0.045, _flatmat("deep_black", "#020203", 0.9), along="x", parent=root, loc=(0.892, -1.25, 0.8))
    hinge = empty("fuel_door_hinge", root, (0.91, -1.17, 0.8), (0, 0, 70))
    cyl("fuel_door", 0.085, 0.012, pm, along="x", parent=hinge, loc=(0.0, -0.085, 0.0))
    P["neck"] = (0.885, -1.25, 0.8)
    return P


def build_dispenser(font_path=None, loc=(0, 0, 0), parent=None):
    """Generic fuel dispenser (no brand), faces -X. Display shows a gallon counter (text body set each frame)."""
    P = {}
    root = P["root"] = empty("dispenser", parent=parent, loc=loc)
    box("base", (0.62, 1.0, 0.25), "dark", bevel=0.02, parent=root, loc=(0, 0, 0.125))
    box("body", (0.55, 0.92, 1.35), "navy", bevel=0.03, parent=root, loc=(0, 0, 0.9))
    box("header", (0.58, 0.96, 0.32), "steel", bevel=0.03, parent=root, loc=(0, 0, 1.75))
    box("stripe", (0.585, 0.97, 0.05), "amber_glow", parent=root, loc=(0, 0, 1.62))
    glass = _flatmat("disp_glass", "#05070B", 0.05, coat=1.0)
    box("display", (0.02, 0.62, 0.34), glass, bevel=0.01, parent=root, loc=(-0.28, 0, 1.3))
    box("display_bezel", (0.015, 0.68, 0.4), "steel", parent=root, loc=(-0.276, 0, 1.3))
    P["lbl"] = text("disp_lbl", "GALLONS", 0.055, "white_glow", font_path, extrude=0.001, parent=root,
                    loc=(-0.292, 0, 1.4), rot=(R(90), 0, R(-90)))
    P["count"] = text("disp_count", "0.000", 0.12, "amber_soft", font_path, extrude=0.001, parent=root,
                      loc=(-0.292, 0, 1.27), rot=(R(90), 0, R(-90)))
    for k, z in enumerate((0.95, 0.85)):
        box("keypad_row", (0.012, 0.26, 0.06), "dark", parent=root, loc=(-0.281, -0.12, z))
    box("card_slot", (0.012, 0.14, 0.05), "dark", parent=root, loc=(-0.281, 0.2, 0.92))
    box("holster", (0.12, 0.14, 0.22), "dark", bevel=0.02, parent=root, loc=(-0.3, 0.36, 0.7))
    P["hose_out"] = (-0.3, -0.38, 1.12)
    cyl("hose_boot", 0.035, 0.08, "dark", along="x", parent=root, loc=(-0.29, -0.38, 1.12))
    return P


def build_gas_station(font_path=None, loc=GS_LOC):
    """US gas station under a canopy: concrete pad, pump island along Y at x=+2.0 with one dispenser, sedan at x=0
    (nose +Y) with the fuel door facing the island, store in the background. Returns parts dict (world coords via loc)."""
    P = {}
    root = P["root"] = empty("gas_station", loc=loc)
    conc = _flatmat("gs_conc", "#4A4F57", 0.7, bump=(9, 0.12))
    asph = _flatmat("gs_asph", "#1A1C20", 0.85, bump=(40, 0.1))
    box("pad", (16, 14, 0.1), conc, parent=root, loc=(1, 0, -0.05))
    box("lot", (80, 80, 0.1), asph, parent=root, loc=(0, 10, -0.06))
    for k in range(-6, 7):
        box("joint", (16, 0.012, 0.004), "dark", parent=root, loc=(1, k * 1.1, 0.001))
    for sx in (-1.2, 1.2):
        box("lane_line", (0.08, 6.0, 0.006), "white", parent=root, loc=(sx - 0.0, 0.0, 0.003))
    # island + dispenser + bollards + columns
    box("island", (0.9, 3.2, 0.16), conc, bevel=0.02, parent=root, loc=(2.0, -0.2, 0.08))
    box("island_edge", (0.92, 3.22, 0.03), "amber_paint", parent=root, loc=(2.0, -0.2, 0.15))
    P["disp"] = build_dispenser(font_path, loc=(2.0, -0.6, 0.16), parent=root)
    for y in (-1.65, 1.25):
        cyl("bollard", 0.07, 0.9, "amber_paint", parent=root, loc=(1.75, y, 0.6))
    for y in (1.0,):
        box("column", (0.35, 0.35, 4.3), "steel", bevel=0.02, parent=root, loc=(2.0, y, 2.3))
    # canopy
    box("canopy", (9, 9, 0.5), "white", parent=root, loc=(1.5, 0.5, 4.6))
    box("fascia", (9.1, 9.1, 0.36), "navy", parent=root, loc=(1.5, 0.5, 4.6))
    box("fascia_led", (9.12, 9.12, 0.05), "amber_glow", parent=root, loc=(1.5, 0.5, 4.38))
    for x in (-1.0, 1.0, 3.0):
        for y in (-2.5, 0.0, 2.5):
            box("downlight", (0.6, 0.6, 0.02), "white_glow", parent=root, loc=(x, y, 4.34))
    # store in the background
    box("store", (12, 6, 4), "wall", parent=root, loc=(2, 16, 2))
    box("store_glass", (8, 0.05, 2.2), _flatmat("store_glass", "#9FC3E6", 0.1, coat=1.0), parent=root, loc=(2, 12.97, 1.3))
    box("store_band", (12.1, 0.1, 0.5), "amber_paint", parent=root, loc=(2, 12.95, 3.4))
    box("curb_store", (14, 1.2, 0.14), conc, parent=root, loc=(2, 12.3, 0.07))
    P["car"] = build_sedan(loc=(0.0, 0.0, 0.0), parent=root)
    return P


def build_fuel_nozzle(name="nozzle", loc=(0, 0, 0), rot_z=0.0, scale=1.0, tank=False):
    """Automatic shut-off fuel nozzle, spout along local +X bending down 25 deg. Internals (main valve + spring,
    venturi, sensing tube from the tip hole to the diaphragm, latch) sit inside the housing and show in x-ray.
    tank=True adds a glass test tank around the tip with a fuel level. Use set_fuel_nozzle()."""
    N = {}
    root = N["root"] = empty(name, loc=loc, rot=(0, 0, rot_z))
    root.scale = (scale,) * 3
    N["body"] = box(name + "_body", (0.18, 0.05, 0.07), "steel", bevel=0.016, parent=root, loc=(-0.04, 0, 0))
    N["cap"] = cyl(name + "_cap", 0.026, 0.012, "dark", parent=root, loc=(-0.01, 0, 0.039), bevel=0.003)
    N["boot"] = cyl(name + "_boot", 0.02, 0.05, "dark", along="x", parent=root, loc=(0.06, 0, -0.004))
    cyl(name + "_swivel", 0.018, 0.05, "dark", along="x", parent=root, loc=(-0.155, 0, 0), bevel=0.004)
    seg1 = cyl(name + "_spout1", 0.0105, 0.07, "steel", along="x", parent=root, loc=(0.075, 0, -0.005))
    a = R(25)
    mid = Vector((0.11 + 0.085 * math.cos(a), 0, -0.005 - 0.085 * math.sin(a)))
    N["spout"] = cyl(name + "_spout2", 0.0105, 0.17, "steel", along="x", parent=root, loc=tuple(mid), rot=(0, a, 0))
    ball(name + "_bend", 0.0105, "steel", parent=root, loc=(0.11, 0, -0.005))
    sp = empty(name + "_spring_frame", root, (0.11, 0, -0.005), (0, 25, 0))
    helix(name + "_spout_spring", 0.0125, 0.0013, 0.02, 0.07, 10, "steel", segs=10, rs=6, parent=sp)
    N["hole"] = cyl(name + "_hole", 0.0028, 0.004, _flatmat("deep_black", "#020203", 0.9), parent=root,
                    loc=(NZ_HOLE[0], 0, NZ_HOLE[2] - 0.0085), rot=(0, a, 0))
    # lever + guard
    N["lever_piv"] = piv = empty(name + "_lever_piv", root, (0.03, 0, -0.04))
    N["lever"] = box(name + "_lever", (0.15, 0.022, 0.012), "steel", bevel=0.004, parent=piv, loc=(-0.075, 0, -0.012))
    box(name + "_guard", (0.18, 0.02, 0.01), "dark", bevel=0.003, parent=root, loc=(-0.04, 0, -0.11))
    for x in (-0.125, 0.045):
        box(name + "_guard_post", (0.012, 0.02, 0.075), "dark", parent=root, loc=(x, 0, -0.075))
    # internals
    N["seat"] = torus(name + "_seat", 0.014, 0.0025, "dark", along="x", parent=root, loc=(-0.08, 0, 0))
    N["poppet"] = cyl(name + "_poppet", 0.013, 0.006, "amber_paint", along="x", parent=root, loc=(-0.075, 0, 0))
    N["spring_frame"] = sf = empty(name + "_vspring", root, (-0.125, 0, 0))
    N["spring"] = helix(name + "_valve_spring", 0.009, 0.0015, 0.0, 0.035, 6, "steel", parent=sf)
    vf = empty(name + "_ven_frame", root, NZ_VEN, (0, 90, 0))
    N["venturi"] = lathe(name + "_venturi", [(0.014, -0.025), (0.017, -0.025), (0.017, 0.025), (0.014, 0.025), (0.006, 0.0)],
                         "steel", steps=48, parent=vf)
    cu = bpy.data.curves.new(name + "_tube", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0019; cu.bevel_resolution = 3
    pts = [NZ_HOLE, (0.2, 0, -0.045), (0.11, 0, 0.002), (0.05, 0, 0.006), (0.022, 0, 0.007), (0.0, 0, 0.02), (-0.01, 0, 0.033)]
    spl = cu.splines.new("POLY"); spl.points.add(len(pts) - 1)
    for p_, c in zip(spl.points, pts):
        p_.co = (c[0], c[1] + 0.004, c[2] + 0.004, 1)
    N["tube"] = link(bpy.data.objects.new(name + "_tube", cu)); N["tube"].parent = root
    cu.materials.append(mat("cyan_glow"))
    N["tube_pts"] = [Vector((c[0], 0.004, c[2] + 0.004)) for c in pts]
    N["dia"] = cyl(name + "_diaphragm", 0.021, 0.0025, "rubber", parent=root, loc=NZ_DIA)
    N["latch_piv"] = lp = empty(name + "_latch_piv", root, (-0.01, 0, -0.028))
    box(name + "_latch_stem", (0.005, 0.005, 0.058), "amber_paint", parent=lp, loc=(0, 0, 0.033))
    N["latch"] = box(name + "_latch", (0.03, 0.008, 0.006), "amber_paint", parent=lp, loc=(0.012, 0, 0.0))
    N["suck"] = [arrow(name + "_suck", (0.012, 0.012, 0.02 + 0.0), (-0.004, 0.012, 0.03), "cyan_glow", r=0.0013, head=0.006, parent=root),
                 arrow(name + "_suck2", (0.035, 0.012, 0.006), (0.024, 0.012, 0.006), "cyan_glow", r=0.0013, head=0.006, parent=root)]
    # flow particles (fuel) along the bore, air bubbles along the sensing tube, splash drops at the tip
    N["fuel_path"] = [Vector(p) for p in ((-0.175, 0, 0), (-0.08, 0, 0), (0.02, 0, 0), (0.11, 0, -0.005), NZ_TIP)]
    N["fuel"] = [ball(name + "_fuel", 0.0042, "amber_soft", parent=root) for _ in range(26)]
    N["air"] = [ball(name + "_air", 0.003, "white_glow", parent=root) for _ in range(10)]
    N["xray_targets"] = [N["body"], N["cap"], N["boot"], seg1, N["spout"]]
    if tank:
        tc = Vector(NZ_TIP) + Vector((0.01, 0, -0.035))
        N["tank_c"] = tc
        N["tank"] = box(name + "_tank", (0.11, 0.07, 0.11), "xray_dim", parent=root, loc=tuple(tc))
        N["liquid"] = box(name + "_liquid", (0.104, 0.064, 1.0), fuel_mat(), parent=root, loc=tuple(tc))
        N["splash"] = [ball(name + "_splash", 0.004, fuel_mat(), parent=root) for _ in range(8)]
    return N


def _path_point(pts, u):
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    s = u * sum(seg)
    for i, L in enumerate(seg):
        if s <= L or i == len(seg) - 1:
            return pts[i].lerp(pts[i + 1], min(1.0, s / max(L, 1e-9)))
        s -= L


def set_fuel_nozzle(N, t=0.0, lever=1.0, valve=1.0, flow=0.0, air=0.0, level=0.0, dia=0.0, latch=0.0, suck=0.0,
                    splash=0.0, xray=False, glow=()):
    """lever 1 = squeezed, 0 = dropped (clicked off); valve 1 = open; flow/air 0..1 particle visibility;
    level 0..1 fuel in the test tank (0.62 = touches the sensing hole); dia/latch 0..1 travel; suck: arrow scale;
    splash 0..1 drop burst; glow: subset of hole, tube, venturi, dia, latch, spring, valve."""
    N["lever_piv"].rotation_euler = (0, R(-14 * (1 - lever)), 0)
    N["poppet"].location = (-0.087 + 0.012 * valve, 0, 0)
    N["spring_frame"].scale = ((N["poppet"].location.x - 0.004 + 0.125) / 0.035, 1, 1)
    N["dia"].location = (NZ_DIA[0], 0, NZ_DIA[2] + 0.004 * dia)
    N["dia"].scale = (1, 1, 1 + 0.6 * dia)
    N["latch_piv"].rotation_euler = (0, R(28 * latch), 0)
    for a in N["suck"]:
        a.scale = (1, 1, max(suck, 1e-3)); show(a, suck > 0.02 and xray)
    for k, o in enumerate(N["fuel"]):
        u = (t * 1.1 + k / len(N["fuel"])) % 1.0
        o.location = _path_point(N["fuel_path"], u) + Vector((0, 0, 0.004 * math.sin(k * 2.3)))
        o.hide_render = not (xray and flow > 0.02 and u > 0.03)
        o.scale = (max(flow, 1e-3),) * 3
    for k, o in enumerate(N["air"]):
        u = (t * 0.7 + k / len(N["air"])) % 1.0
        o.location = _path_point(N["tube_pts"], u)
        o.hide_render = not (xray and air > 0.02)
        o.scale = (max(air, 1e-3),) * 3
    if "tank" in N:
        z0 = N["tank_c"].z - 0.054; H = 0.108 * max(level, 0.01)
        N["liquid"].scale = (1, 1, H); N["liquid"].location = (N["tank_c"].x, 0, z0 + H / 2)
        for k, o in enumerate(N["splash"]):
            ph = (k * 0.37) % 1.0
            ang = R(360 * k / len(N["splash"]))
            o.location = Vector(NZ_TIP) + Vector((0.025 * math.cos(ang) * splash, 0.02 * math.sin(ang) * splash,
                                                  -0.02 + 0.05 * splash * (1 - splash) * 4 * (0.6 + ph * 0.4)))
            o.hide_render = splash < 0.02 or splash > 0.98
    m = mat("xray") if xray else None
    for o in N["xray_targets"]:
        o.material_slots[0].material = m or mat("dark" if o in (N["cap"], N["boot"]) else "steel")
    looks = {"hole": [N["hole"]], "dia": [N["dia"]], "latch": list(N["latch_piv"].children), "spring": [N["spring"]],
             "valve": [N["poppet"]], "venturi": [N["venturi"]]}
    base = {"hole": None, "dia": "rubber", "latch": "amber_paint", "spring": "steel", "valve": "amber_paint", "venturi": "steel"}
    for key, objs in looks.items():
        for o in objs:
            if key == "hole":
                o.material_slots[0].material = mat("amber_glow") if key in glow else _cache["deep_black"]
            else:
                o.material_slots[0].material = mat("amber_glow" if key in glow else base[key])
    N["tube"].data.materials[0] = mat("amber_glow" if "tube" in glow else "cyan_glow")
    for o in (N["seat"], N["poppet"], N["spring"], N["venturi"], N["tube"], N["dia"]) + tuple(N["latch_piv"].children):
        o.hide_render = not xray

# ---------------------------------------------------------------- bathroom + GFCI outlet + hair dryer (010)

BT_LOC = (-40.0, 0.0, 0.0)         # bathroom set origin (far from the Latch Lab and the gas station)
BT_WALL_Y = 1.2                    # back wall face (bathroom local)
BT_TUB = (0.0, 1.6, 0.45, 1.2, 0.55)   # tub x0, x1, y0, y1, height (local)
BT_WATER_Z = 0.40                  # water surface (local)
BT_CTR_Z = 0.86                    # vanity counter top (local)
BT_OUTLET = (-0.30, BT_WALL_Y - 0.004, 1.08)   # GFCI outlet plate centre (local), faces -Y
GF_UP = (0.0, 0.0, 0.028)          # upper receptacle (outlet local)
GF_LO = (0.0, 0.0, -0.028)         # lower receptacle (outlet local)


def water_mat():
    if "water" in _cache and _cache["water"].name in bpy.data.materials:
        return _cache["water"]
    m, nt, b = _mat("LL_water")
    b.inputs["Base Color"].default_value = lin("#7FC0DC"); b.inputs["Roughness"].default_value = 0.04
    b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Alpha"].default_value = 0.28
    _noise_bump(nt, b, 9, 0.04)
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    _cache["water"] = m
    return m


def build_bathroom(font_path=None, loc=BT_LOC):
    """US bathroom seen from the front (camera at -Y looking +Y): white built-in tub on the right against the back
    wall (filled with water), vanity with sink and mirror on the left, GFCI outlet on the wall between them,
    tiled floor and wainscot, towel bar, window light. Returns dict with root and handy points (local)."""
    B = {}
    root = B["root"] = empty("bathroom", loc=loc)
    wallp = _flatmat("b_wall", "#8C9BAD", 0.7, bump=(30, 0.03))
    tile = _flatmat("b_tile", "#C4CDD7", 0.18, coat=0.5, bump=(4, 0.02))
    grout = _flatmat("b_grout", "#9AA3AE", 0.8)
    floor = _flatmat("b_floor", "#3B4656", 0.35, coat=0.3, bump=(5, 0.05))
    enamel = _flatmat("b_enamel", "#F4F6F8", 0.12, coat=0.8)
    cab = _flatmat("b_cab", "#0B2A5C", 0.45, coat=0.3)
    stone = _flatmat("b_stone", "#DADDE2", 0.25, coat=0.5, bump=(14, 0.03))
    mirror = _flatmat("b_mirror", "#DDE3EA", 0.02, metal=1.0)
    W_ = BT_WALL_Y
    box("floor", (6, 6, 0.1), floor, parent=root, loc=(0, -1.5, -0.05))
    for k in range(-15, 16):
        box("fgrout", (0.004, 6, 0.002), grout, parent=root, loc=(k * 0.3, -1.5, 0.001))
    for k in range(20):
        box("fgrout2", (6, 0.004, 0.002), grout, parent=root, loc=(0, W_ - k * 0.3, 0.001))
    box("backwall", (6, 0.1, 2.8), wallp, parent=root, loc=(0, W_ + 0.05, 1.4))
    box("sidewall", (0.1, 6, 2.8), wallp, parent=root, loc=(1.65, -1.5, 1.4))
    # tile surround above the tub (to 1.9 m) and a low wainscot band elsewhere
    x0, x1, y0, y1, h = BT_TUB
    box("tub_tile", (x1 - x0 + 0.02, 0.012, 1.9 - h), tile, parent=root, loc=((x0 + x1) / 2, W_ - 0.006, h + (1.9 - h) / 2))
    for k in range(1, 12):
        box("tgrout", (0.003, 0.004, 1.9 - h), grout, parent=root, loc=(x0 + k * 0.15, W_ - 0.013, h + (1.9 - h) / 2))
    for k in range(1, 10):
        box("tgrout_h", (x1 - x0, 0.004, 0.003), grout, parent=root, loc=((x0 + x1) / 2, W_ - 0.013, h + k * 0.15))
    box("side_tile", (0.012, y1 - y0, 1.9 - h), tile, parent=root, loc=(x1 + 0.04, (y0 + y1) / 2, h + (1.9 - h) / 2))
    # tub: rim walls + floor (hollow), apron in front
    t = 0.08
    box("tub_front", (x1 - x0, t, h), enamel, bevel=0.02, parent=root, loc=((x0 + x1) / 2, y0 + t / 2, h / 2))
    box("tub_back", (x1 - x0, t, h), enamel, bevel=0.02, parent=root, loc=((x0 + x1) / 2, y1 - t / 2, h / 2))
    box("tub_l", (t, y1 - y0, h), enamel, bevel=0.02, parent=root, loc=(x0 + t / 2, (y0 + y1) / 2, h / 2))
    box("tub_r", (t, y1 - y0, h), enamel, bevel=0.02, parent=root, loc=(x1 - t / 2, (y0 + y1) / 2, h / 2))
    box("tub_floor", (x1 - x0, y1 - y0, 0.08), enamel, parent=root, loc=((x0 + x1) / 2, (y0 + y1) / 2, 0.04))
    B["water"] = box("tub_water", (x1 - x0 - 2 * t - 0.004, y1 - y0 - 2 * t - 0.004, BT_WATER_Z - 0.08), water_mat(),
                     parent=root, loc=((x0 + x1) / 2, (y0 + y1) / 2, 0.08 + (BT_WATER_Z - 0.08) / 2))
    # faucet + spout on the back wall over the tub, drain
    cyl("tub_spout", 0.018, 0.16, "steel", along="y", parent=root, loc=(x1 - 0.3, W_ - 0.08, h + 0.2))
    for dx in (-0.12, 0.12):
        cyl("tub_knob", 0.025, 0.04, "steel", along="y", parent=root, loc=(x1 - 0.3 + dx, W_ - 0.02, h + 0.38))
    cyl("tub_drain", 0.03, 0.004, "steel", parent=root, loc=(x1 - 0.3, (y0 + y1) / 2, 0.081))
    # bath mat, towel bar + towel on the side wall
    box("bathmat", (0.8, 0.5, 0.012), _flatmat("b_mat", "#F59E0B", 0.9, bump=(80, 0.3)), bevel=0.01, parent=root, loc=(0.8, 0.05, 0.006))
    cyl("towel_bar", 0.012, 0.7, "steel", along="y", parent=root, loc=(1.56, -0.3, 1.2))
    box("towel", (0.03, 0.5, 0.55), _flatmat("b_towel", "#F0F3F7", 0.95, bump=(60, 0.2)), bevel=0.015, parent=root, loc=(1.56, -0.3, 0.95))
    # vanity, counter, sink, faucet, mirror, light bar
    vx0, vx1, vy0 = -1.2, -0.12, W_ - 0.56
    box("vanity", (vx1 - vx0, W_ - vy0, BT_CTR_Z - 0.12), cab, bevel=0.01, parent=root, loc=((vx0 + vx1) / 2, (vy0 + W_) / 2, (BT_CTR_Z - 0.12) / 2 + 0.08))
    box("van_toe", (vx1 - vx0 - 0.04, W_ - vy0 - 0.05, 0.08), "dark", parent=root, loc=((vx0 + vx1) / 2, (vy0 + W_) / 2 + 0.03, 0.04))
    for k in range(2):
        dx = vx0 + (vx1 - vx0) * (k + 0.5) / 2
        box("van_door", ((vx1 - vx0) / 2 - 0.025, 0.02, BT_CTR_Z - 0.22), cab, bevel=0.008, parent=root, loc=(dx, vy0 - 0.005, (BT_CTR_Z - 0.22) / 2 + 0.12))
        box("van_pull", (0.015, 0.02, 0.12), "steel", parent=root, loc=(dx + (0.2 if k == 0 else -0.2), vy0 - 0.02, BT_CTR_Z - 0.25))
    box("counter", (vx1 - vx0 + 0.04, W_ - vy0 + 0.03, 0.04), stone, bevel=0.006, parent=root, loc=((vx0 + vx1) / 2, (vy0 + W_) / 2 - 0.015, BT_CTR_Z - 0.02))
    ball("basin", 0.2, enamel, scale=(1.0, 0.75, 0.3), parent=root, loc=(-0.78, W_ - 0.28, BT_CTR_Z - 0.005))
    cyl("basin_drain", 0.02, 0.004, "steel", parent=root, loc=(-0.78, W_ - 0.28, BT_CTR_Z + 0.002))
    cyl("van_faucet", 0.016, 0.22, "steel", parent=root, loc=(-0.78, W_ - 0.06, BT_CTR_Z + 0.11))
    cyl("van_spout", 0.012, 0.14, "steel", along="y", parent=root, loc=(-0.78, W_ - 0.12, BT_CTR_Z + 0.21))
    box("mirror", (0.72, 0.02, 0.82), mirror, parent=root, loc=(-0.78, W_ - 0.012, 1.55))
    box("mirror_frame", (0.78, 0.015, 0.88), "dark", parent=root, loc=(-0.78, W_ - 0.004, 1.55))
    box("light_bar", (0.6, 0.06, 0.06), "steel", bevel=0.01, parent=root, loc=(-0.78, W_ - 0.06, 2.05))
    box("light_glow", (0.56, 0.02, 0.03), "white_glow", parent=root, loc=(-0.78, W_ - 0.09, 2.05))
    # props: soap dispenser, cup, toothbrush
    cyl("soap", 0.03, 0.12, "white", parent=root, loc=(-1.05, W_ - 0.12, BT_CTR_Z + 0.06))
    cyl("cup", 0.03, 0.09, _flatmat("b_cup", "#3FD0FF", 0.3), parent=root, loc=(-0.5, W_ - 0.1, BT_CTR_Z + 0.045))
    # window on the side of the room (soft daylight source)
    box("window", (0.02, 0.7, 0.8), _flatmat("b_sky", "#BFD9F2", 0.2), parent=root, loc=(1.6, -1.2, 1.6))
    B["outlet"] = build_gfci("gf_bath", loc=tuple(Vector(loc) + Vector(BT_OUTLET)), scale=1.0, parent=None, font_path=font_path)
    B["outlet_w"] = Vector(loc) + Vector(BT_OUTLET)
    return B


def build_gfci(name="gfci", loc=(0, 0, 0), scale=1.0, parent=None, font_path=None, internals=False):
    """Wall GFCI receptacle, faceplate in the local XZ plane facing -Y (real size ~70 x 115 mm at scale 1), two
    receptacles, TEST + RESET buttons and a status LED. internals=True adds the x-ray view: hot (brass) and neutral
    (silver) wires through the sensing coil (ring), circuit board, trip coil + plunger, contact bars, current
    particles. Use set_gfci()."""
    G = {}
    root = G["root"] = empty(name, parent=parent, loc=loc)
    root.scale = (scale,) * 3
    G["plate"] = box(name + "_plate", (0.07, 0.006, 0.115), "white", bevel=0.003, parent=root, loc=(0, 0, 0))
    G["face"] = box(name + "_face", (0.042, 0.006, 0.085), "white", bevel=0.002, parent=root, loc=(0, -0.004, 0))
    slotm = _flatmat("deep_black", "#020203", 0.9)
    for z in (GF_UP[2], GF_LO[2]):
        for dx, hgt in ((-0.0063, 0.0095), (0.0063, 0.0075)):
            box(name + "_slot", (0.0022, 0.004, hgt), slotm, parent=root, loc=(dx, -0.0062, z + 0.002))
        cyl(name + "_gnd", 0.0024, 0.004, slotm, along="y", segs=16, parent=root, loc=(0, -0.0062, z - 0.0075))
    G["test"] = box(name + "_test", (0.016, 0.004, 0.007), _flatmat("gf_btn", "#2A2E35", 0.5), bevel=0.001, parent=root, loc=(-0.0095, -0.0075, 0.0))
    G["reset"] = box(name + "_reset", (0.016, 0.004, 0.007), _flatmat("gf_btn_w", "#D9DDE2", 0.4), bevel=0.001, parent=root, loc=(0.0095, -0.0075, 0.0))
    G["reset_y"] = -0.0075
    lbl = _flatmat("gf_lbl", "#8A929C", 0.5)
    text(name + "_tl", "TEST", 0.0034, "white", font_path, extrude=0.0002, parent=G["test"], loc=(0, -0.0021, -0.0003), rot=(R(90), 0, 0))
    text(name + "_rl", "RESET", 0.0034, lbl, font_path, extrude=0.0002, parent=G["reset"], loc=(0, -0.0021, -0.0003), rot=(R(90), 0, 0))
    G["led"] = cyl(name + "_led", 0.0013, 0.002, "white_glow", along="y", segs=12, parent=root, loc=(0.0, -0.0072, 0.0068))
    for z in (0.045, -0.045):
        cyl(name + "_screw", 0.0028, 0.002, "steel", along="y", segs=16, parent=root, loc=(0, -0.0035, z))
    G["xray_targets"] = [G["plate"], G["face"]]
    if internals:
        G["body"] = box(name + "_body", (0.044, 0.03, 0.1), "white", bevel=0.003, parent=root, loc=(0, 0.017, 0))
        G["xray_targets"].append(G["body"])
        hot = _flatmat("gf_hot", "#C88A2C", 0.3, metal=1.0)
        neu = _flatmat("gf_neu", "#C9CED6", 0.3, metal=1.0)
        copper = _flatmat("gf_copper", "#B8652E", 0.35, metal=1.0)
        board = _flatmat("gf_board", "#0F3A2C", 0.5)
        G["inner"] = []
        # wires enter from the back top, run down through the ring to the contacts, then to the receptacles
        X_H, X_N, Y_W = -0.007, 0.007, 0.016
        G["hot_path"] = [Vector(p) for p in ((X_H, 0.06, 0.07), (X_H, Y_W, 0.05), (X_H, Y_W, 0.012), (X_H, Y_W, -0.004),
                                             (X_H, Y_W, -0.02), (-0.0063, 0.004, GF_LO[2] + 0.002))]
        G["neu_path"] = [Vector((p.x * -1, p.y, p.z)) for p in reversed(G["hot_path"])]
        for key, xx, m in (("w_hot", X_H, hot), ("w_neu", X_N, neu)):
            pts = [(xx, 0.06, 0.07), (xx, Y_W, 0.05), (xx, Y_W, 0.0)]
            cu = bpy.data.curves.new(name + key, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0016; cu.bevel_resolution = 3
            spl = cu.splines.new("POLY"); spl.points.add(len(pts) - 1)
            for p_, c in zip(spl.points, pts):
                p_.co = (c[0], c[1], c[2], 1)
            o = link(bpy.data.objects.new(name + key, cu)); o.parent = root; cu.materials.append(m)
            G[key] = o; G["inner"].append(o)
            low = cyl(name + key + "_lo", 0.0016, 0.016, m, parent=root, loc=(xx, Y_W, -0.022))
            G["inner"].append(low)
            G["inner"].append(box(name + key + "_strap", (0.0025, Y_W - 0.004, 0.002), m, parent=root, loc=(xx * 0.9, Y_W / 2 + 0.002, -0.03)))
        # sensing coil: ring around both wires (axis Z)
        G["coil"] = torus(name + "_coil", 0.0125, 0.0042, copper, segs=48, rs=12, parent=root, loc=(0, Y_W, 0.03))
        G["core"] = torus(name + "_core", 0.0125, 0.0028, "dark", segs=48, rs=10, parent=root, loc=(0, Y_W, 0.03))
        G["inner"] += [G["coil"], G["core"]]
        # circuit board behind, with a chip; lead from coil to board
        G["board"] = box(name + "_board", (0.038, 0.0016, 0.07), board, parent=root, loc=(0, 0.029, 0.005))
        G["chip"] = box(name + "_chip", (0.01, 0.002, 0.01), "dark", parent=root, loc=(0.008, 0.0275, 0.018))
        G["lead"] = cyl(name + "_lead", 0.0008, 0.012, copper, along="y", parent=root, loc=(0.012, 0.022, 0.03))
        G["inner"] += [G["board"], G["chip"], G["lead"]]
        # trip coil (solenoid) + plunger along X, contact bars bridging the wire gaps at z=-0.012
        G["sol"] = cyl(name + "_sol", 0.0055, 0.014, copper, along="x", parent=root, loc=(0.0, 0.024, -0.042))
        G["plunger"] = cyl(name + "_plunger", 0.0022, 0.02, "steel", along="x", parent=root, loc=(0.0, 0.024, -0.042))
        G["inner"] += [G["sol"], G["plunger"]]
        G["bars"] = []
        for xx, m in ((X_H, hot), (X_N, neu)):
            for zz in (0.0, -0.014):
                G["inner"].append(box(name + "_term", (0.0045, 0.0045, 0.0025), m, parent=root, loc=(xx, Y_W, zz)))
            b = box(name + "_bar", (0.0035, 0.0025, 0.018), "amber_paint", parent=root, loc=(xx, Y_W - 0.0035, -0.007))
            G["bars"].append(b); G["inner"].append(b)
        G["Y_W"] = Y_W
        # current particles: hot (amber) going in, neutral (cyan) coming back, leak (amber) leaving the face
        G["p_hot"] = [ball(name + "_ph", 0.0017, "amber_glow", parent=root) for _ in range(14)]
        G["p_neu"] = [ball(name + "_pn", 0.0017, "cyan_glow", parent=root) for _ in range(14)]
        G["p_leak"] = [ball(name + "_pl", 0.0019, "amber_glow", parent=root) for _ in range(8)]
        G["leak_path"] = [Vector(p) for p in ((-0.0063, 0.004, GF_LO[2] + 0.002), (-0.0063, -0.02, GF_LO[2] - 0.004),
                                               (-0.004, -0.05, -0.08), (0.0, -0.07, -0.16))]
        G["field"] = [torus(name + "_fh", 0.0045, 0.0006, "amber_soft", segs=32, rs=6, parent=root, loc=(X_H, Y_W, 0.03)),
                      torus(name + "_fn", 0.0045, 0.0006, "cyan_glow", segs=32, rs=6, parent=root, loc=(X_N, Y_W, 0.03))]
    return G


def set_gfci(G, t=0.0, tripped=0.0, led=True, test_press=0.0, xray=False, flow=0.0, leak=0.0, coil_glow=0.0,
             trip_glow=0.0, field=0.0, glow=()):
    """tripped 0..1: RESET pops out (and contacts open, plunger moves); led: status light; test_press 0..1;
    flow 0..1 current particles; leak 0..1 share of current leaving through the face instead of coming back;
    coil_glow / trip_glow 0..1 highlight; field 0..1 magnetic rings around the wires; glow: subset of test, reset."""
    G["reset"].location = (0.0095, G["reset_y"] - 0.003 * tripped, 0.0)
    G["test"].location = (-0.0095, -0.0075 + 0.0018 * test_press, 0.0)
    G["led"].hide_render = not led
    G["test"].material_slots[0].material = mat("amber_glow") if "test" in glow else _cache["gf_btn"]
    G["reset"].material_slots[0].material = mat("amber_glow") if "reset" in glow else _cache["gf_btn_w"]
    for o in G["xray_targets"]:
        o.material_slots[0].material = mat("xray") if xray else mat("white")
    if "inner" not in G:
        return
    for o in G["inner"]:
        o.hide_render = not xray
    for b in G["bars"]:
        b.location = (b.location.x, G["Y_W"] - 0.0035 - 0.007 * tripped, b.location.z)
    G["plunger"].location = (0.006 * tripped, 0.024, -0.042)
    G["coil"].material_slots[0].material = mat("amber_glow") if coil_glow > 0.5 else _cache["gf_copper"]
    G["sol"].material_slots[0].material = mat("amber_glow") if trip_glow > 0.5 else _cache["gf_copper"]
    G["lead"].material_slots[0].material = mat("amber_glow") if coil_glow > 0.5 else _cache["gf_copper"]
    on_ = xray and flow > 0.02 and tripped < 0.5
    n = len(G["p_neu"])
    for k, o in enumerate(G["p_hot"]):
        u = (t * 0.45 + k / len(G["p_hot"])) % 1.0
        o.location = _path_point(G["hot_path"], u); o.hide_render = not on_; o.scale = (max(flow, 1e-3),) * 3
    for k, o in enumerate(G["p_neu"]):
        u = (t * 0.45 + k / n) % 1.0
        o.location = _path_point(G["neu_path"], u)
        o.hide_render = not on_ or (k % 3 == 0 and leak > 0.3) or (k % 3 == 1 and leak > 0.75)
        o.scale = (max(flow, 1e-3),) * 3
    for k, o in enumerate(G["p_leak"]):
        u = (t * 0.6 + k / len(G["p_leak"])) % 1.0
        o.location = _path_point(G["leak_path"], u); o.hide_render = not (on_ and leak > 0.02)
    for f, s in zip(G["field"], (1.0, 1.0 - min(1.0, leak))):
        f.hide_render = not (xray and field > 0.02 and tripped < 0.5)
        sc_ = 0.6 + 0.8 * field * (s if f is G["field"][1] else 1.0)
        f.scale = (sc_, sc_, 1)


def build_hair_dryer(name="dryer", loc=(0, 0, 0), font_path=None):
    """Generic hand-held hair dryer (no brand): barrel along local +X (nozzle at +X), handle down, slide switch,
    glowing heater inside the nozzle. Origin at the barrel centre."""
    D = {}
    root = D["root"] = empty(name, loc=loc)
    body = _flatmat("dr_body", "#1F4E8C", 0.35, coat=0.6)
    D["barrel"] = cyl(name + "_barrel", 0.042, 0.17, body, along="x", parent=root, loc=(0, 0, 0), bevel=0.01)
    cyl(name + "_back", 0.044, 0.02, "dark", along="x", parent=root, loc=(-0.092, 0, 0))
    for k in range(5):
        cyl(name + "_grill", 0.044 - k * 0.008, 0.004, "steel", along="x", parent=root, loc=(-0.103, 0, 0))
    cyl(name + "_nozzle", 0.036, 0.06, "dark", r2=0.03, along="x", parent=root, loc=(0.112, 0, 0))
    D["heat"] = cyl(name + "_heat", 0.026, 0.004, "dark", along="x", parent=root, loc=(0.141, 0, 0))
    box(name + "_handle", (0.045, 0.04, 0.15), body, bevel=0.015, parent=root, loc=(-0.03, 0, -0.1), rot=(0, R(-12), 0))
    D["switch"] = box(name + "_switch", (0.012, 0.01, 0.022), "amber_paint", bevel=0.002, parent=root, loc=(-0.012, -0.021, -0.07))
    cyl(name + "_boot", 0.008, 0.03, "dark", parent=root, loc=(-0.045, 0, -0.185), rot=(0, R(-12), 0))
    D["cord_at"] = Vector((-0.048, 0, -0.2))
    return D


def build_block_plug(name="bplug", loc=(0, 0, 0), font_path=None):
    """Large block-shaped hair dryer plug with its own TEST / RESET buttons (immersion protection), faces -Y."""
    P = {}
    root = P["root"] = empty(name, loc=loc)
    P["body"] = box(name + "_body", (0.04, 0.03, 0.05), "white", bevel=0.005, parent=root, loc=(0, -0.016, 0))
    P["test"] = box(name + "_test", (0.012, 0.004, 0.007), _flatmat("gf_btn", "#2A2E35", 0.5), bevel=0.001, parent=root, loc=(0, -0.032, 0.01))
    P["reset"] = box(name + "_reset", (0.012, 0.004, 0.007), _flatmat("bp_red", "#B83A2E", 0.45), bevel=0.001, parent=root, loc=(0, -0.032, -0.004))
    cyl(name + "_strain", 0.006, 0.02, "dark", parent=root, loc=(0, -0.016, -0.034))
    return P


def build_cord(points, name="cord", radius=0.0035, material="dark"):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    o = link(bpy.data.objects.new(name, cu)); cu.materials.append(mat(material))
    set_cord(o, points)
    return o


def set_cord(o, points):
    sp = o.data.splines[0]
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"

# ---------------------------------------------------------------- crash track, car interior, airbag (011)

TR_LOC = (80.0, 0.0, 0.0)          # crash-test track set origin; barrier face at local y = TR_WALL_Y
TR_WALL_Y = 8.0
CI_LOC = (120.0, 0.0, 0.0)         # car interior set origin (driver hip area); car front toward -Y
CI_HUB = (0.0, -0.50, 0.92)        # steering wheel hub (local)
CI_WHEEL_ROT = (-62.0, 0.0, 0.0)   # wheel pivot rotation (deg): local +Z points at the driver's chest


def bag_mat():
    if "bag" in _cache and _cache["bag"].name in bpy.data.materials:
        return _cache["bag"]
    m, nt, b = _mat("LL_bag")
    b.inputs["Base Color"].default_value = lin("#ECEFF3"); b.inputs["Roughness"].default_value = 0.75
    b.inputs["Sheen Weight"].default_value = 0.4
    try:
        b.inputs["Subsurface Weight"].default_value = 0.15
    except Exception:
        pass
    _noise_bump(nt, b, 40, 0.06)
    _cache["bag"] = m
    return m


def bag_xray_mat():
    if "bag_x" in _cache and _cache["bag_x"].name in bpy.data.materials:
        return _cache["bag_x"]
    m, nt, b = _mat("LL_bag_x")
    b.inputs["Base Color"].default_value = lin("#F0F3F7"); b.inputs["Roughness"].default_value = 0.6
    b.inputs["Alpha"].default_value = 0.32
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    _cache["bag_x"] = m
    return m


def build_barrier(name="barrier", loc=(0, 0, 0), parent=None, font_path=None):
    """Concrete crash barrier block, front face toward -Y at local y=0, with a steel face plate and amber/black stripes."""
    root = empty(name, parent=parent, loc=loc)
    conc = _flatmat("tr_conc", "#8E949C", 0.85, bump=(6, 0.15))
    box("blk", (4.2, 2.0, 1.8), conc, bevel=0.03, parent=root, loc=(0, 1.0, 0.9))
    box("face", (3.0, 0.08, 1.2), "steel", bevel=0.01, parent=root, loc=(0, -0.04, 0.75))
    blk = _flatmat("tr_black", "#111317", 0.6)
    for k in range(9):
        box("stripe", (0.22, 0.02, 0.24), "amber_paint" if k % 2 == 0 else blk, parent=root, loc=(-1.76 + k * 0.44, -0.005, 1.62), rot=(0, R(35), 0))
    box("stripe_band", (4.2, 0.012, 0.28), blk, parent=root, loc=(0, 0.004, 1.62))
    return root


def build_crash_track(font_path=None, loc=TR_LOC):
    """Outdoor crash-test pad: light concrete apron, painted approach lane, barrier block at local y=TR_WALL_Y,
    light towers and camera posts (generic, no lab name). Returns dict with root."""
    T = {}
    root = T["root"] = empty("crash_track", loc=loc)
    pad = _flatmat("tr_pad", "#9AA0A8", 0.7, bump=(2.5, 0.12))
    grass = _flatmat("tr_grass", "#5B6B3E", 0.95, bump=(30, 0.3))
    box("pad", (16, 40, 0.1), pad, parent=root, loc=(0, -6, -0.05))
    box("grass", (120, 120, 0.1), grass, parent=root, loc=(0, 0, -0.07))
    for k in range(-14, 8):
        box("seam", (16, 0.02, 0.004), "dark", parent=root, loc=(0, k * 2.0, 0.001))
    for sx in (-1, 1):
        box("lane", (0.14, 26, 0.004), "amber_paint", parent=root, loc=(sx * 1.4, -6, 0.003))
    for k in range(6):
        box("chev", (2.6, 0.18, 0.004), "white", parent=root, loc=(0, TR_WALL_Y - 2.2 - k * 1.2, 0.003))
    T["barrier"] = build_barrier("tr_barrier", loc=(0, TR_WALL_Y, 0), parent=root, font_path=font_path)
    for sx in (-1, 1):                                  # light towers
        for y in (-14.0, 14.0):
            cyl("pole", 0.07, 7.0, "steel", parent=root, loc=(sx * 7.5, y, 3.5))
            box("lamp", (0.9, 0.35, 0.3), "dark", bevel=0.03, parent=root, loc=(sx * 7.3, y, 7.0))
            box("lamp_glow", (0.8, 0.02, 0.22), "white_glow", parent=root, loc=(sx * 7.3, y - 0.18, 6.95))
        cyl("campost", 0.05, 1.6, "dark", parent=root, loc=(sx * 4.6, TR_WALL_Y - 1.5, 0.8))
        box("cam_body", (0.22, 0.3, 0.16), "dark", bevel=0.02, parent=root, loc=(sx * 4.6, TR_WALL_Y - 1.5, 1.68))
        cyl("cam_lens", 0.05, 0.06, "glass_dark", along="y", parent=root, loc=(sx * 4.6, TR_WALL_Y - 1.68, 1.68))
        box("tick", (0.3, 0.02, 0.02), "amber_glow", parent=root, loc=(sx * 4.6, TR_WALL_Y - 1.36, 1.78))
    box("building", (14, 6, 4.5), "wall", parent=root, loc=(0, TR_WALL_Y + 12, 2.25))
    box("bldg_led", (14, 0.03, 0.05), "amber_glow", parent=root, loc=(0, TR_WALL_Y + 8.98, 3.8))
    return T


def build_steering_wheel(name="wheel", parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Generic 3-spoke steering wheel in the local XY plane, airbag cover on the hub, local +Z toward the driver.
    Returns (pivot, parts) with parts["cover"] (split hub cover pieces) and parts["hub"] (point, local 0,0,0)."""
    piv = empty(name, parent=parent, loc=loc, rot=rot)
    P = {}
    torus(name + "_rim", 0.185, 0.018, "rubber", segs=72, rs=12, parent=piv)
    for a in (0, 180, 270):
        aa = R(a)
        box(name + "_spoke", (0.15, 0.04, 0.016), "dark", bevel=0.006, parent=piv,
            loc=(0.1 * math.cos(aa), 0.1 * math.sin(aa), 0.0), rot=(0, 0, aa))
    cyl(name + "_hubbase", 0.085, 0.03, "dark", parent=piv, loc=(0, 0, -0.01), bevel=0.006)
    cov = _flatmat("wheel_cover", "#1B1F26", 0.55, coat=0.2, bump=(120, 0.05))
    P["cover_u"] = empty(name + "_cov_u", piv, (0, 0.075, 0.012))          # top flap hinged at the top edge
    box(name + "_cov_u_m", (0.15, 0.075, 0.018), cov, bevel=0.008, parent=P["cover_u"], loc=(0, -0.0375, 0.0))
    P["cover_d"] = empty(name + "_cov_d", piv, (0, -0.075, 0.012))
    box(name + "_cov_d_m", (0.15, 0.075, 0.018), cov, bevel=0.008, parent=P["cover_d"], loc=(0, 0.0375, 0.0))
    box(name + "_emblem", (0.03, 0.008, 0.004), "steel", parent=P["cover_d"], loc=(0, 0.045, 0.011))
    cyl(name + "_column", 0.035, 0.32, "dark", parent=piv, loc=(0, 0, -0.17))
    return piv, P


def build_bag(name="bag", parent=None, material=None):
    """Driver airbag: a unit-ish ellipsoid (ball r=1, 48x24) scaled by set_bag. Two dark vent rings on the sides."""
    o = ball(name, 1.0, material or bag_mat(), parent=parent)
    for sx in (-1, 1):
        torus(name + "_vent", 0.16, 0.035, "dark", along="x", parent=o, loc=(sx * 0.985, 0.25, -0.1), segs=24, rs=8)
    return o


def set_bag(o, f, wobble=0.0, deflate=0.0, full=(0.3, 0.28, 0.17), z0=0.03):
    """f 0..1 inflation (folded -> full), deflate 0..1 (full -> soft/flattened). Bag local Z out of the hub."""
    f = max(0.0, min(1.0, f)); d = max(0.0, min(1.0, deflate))
    if f <= 0.001:
        o.hide_render = True
        for c in o.children:
            c.hide_render = True
        return
    o.hide_render = False
    for c in o.children:
        c.hide_render = False
    sx = 0.06 + (full[0] - 0.06) * f
    sz = 0.01 + (full[2] - 0.01) * f
    sx *= 1.0 + 0.06 * d + wobble; sy = sx * full[1] / full[0]
    sz *= 1.0 - 0.45 * d
    o.scale = (sx, sy, sz)
    o.location = (0, 0, z0 + sz)


def build_child_seat(name="booster", parent=None, loc=(0, 0, 0)):
    """Generic high-back booster seat (no brand), facing -Y."""
    root = empty(name, parent=parent, loc=loc)
    sh = _flatmat("cs_shell", "#0B2A5C", 0.5, coat=0.3)
    pad = _flatmat("cs_pad", "#1E2533", 0.9, bump=(90, 0.15))
    box(name + "_base", (0.42, 0.42, 0.12), sh, bevel=0.03, parent=root, loc=(0, 0, 0.06))
    box(name + "_cush", (0.36, 0.38, 0.05), pad, bevel=0.02, parent=root, loc=(0, -0.01, 0.14))
    box(name + "_back", (0.4, 0.1, 0.62), sh, bevel=0.03, parent=root, loc=(0, 0.2, 0.43), rot=(R(-8), 0, 0))
    box(name + "_backpad", (0.32, 0.04, 0.5), pad, bevel=0.015, parent=root, loc=(0, 0.14, 0.43), rot=(R(-8), 0, 0))
    for sx in (-1, 1):
        box(name + "_wing", (0.05, 0.2, 0.22), sh, bevel=0.02, parent=root, loc=(sx * 0.2, 0.1, 0.7), rot=(R(-8), 0, 0))
        box(name + "_arm", (0.05, 0.3, 0.12), sh, bevel=0.02, parent=root, loc=(sx * 0.21, 0.0, 0.22))
        box(name + "_guide", (0.06, 0.03, 0.03), "amber_paint", parent=root, loc=(sx * 0.2, -0.02, 0.29))
    return root


def build_car_interior(font_path=None, loc=CI_LOC):
    """Front cabin of a generic sedan, driver (Rivet) at local x=0 facing -Y (US left-hand drive: driver door on +X).
    Open on the passenger side and above the beltline so cameras can look in. Dash, steering wheel with airbag
    module, seats, center console, rear bench with a booster seat, roof, A-pillars, no glass.
    Returns dict: root, wheel (pivot), wparts, bag, hub (world point)."""
    C = {}
    root = C["root"] = empty("car_in", loc=loc)
    trim = _flatmat("ci_trim", "#23272E", 0.6, bump=(150, 0.05))
    seat = _flatmat("ci_seat", "#1A1C22", 0.85, bump=(120, 0.12))
    paint = _flatmat("ci_paint", "#3A4A63", 0.3, metal=0.6, coat=1.0)
    xc = -0.38                                              # cabin center line (driver x=0, passenger x=-0.76)
    box("floor", (1.6, 2.6, 0.04), "rubber", parent=root, loc=(xc, 0.25, -0.02))
    box("tunnel", (0.22, 1.2, 0.12), trim, bevel=0.03, parent=root, loc=(xc, -0.3, 0.06))
    box("ground", (40, 40, 0.1), _flatmat("tr_pad", "#9AA0A8", 0.7, bump=(2.5, 0.12)), parent=root, loc=(0, 0, -0.36))
    # dash + instrument hood + center stack
    box("dash", (1.6, 0.5, 0.32), trim, bevel=0.04, parent=root, loc=(xc, -0.98, 0.76))
    box("dash_top", (1.6, 0.38, 0.06), trim, bevel=0.03, parent=root, loc=(xc, -0.92, 0.93), rot=(R(-6), 0, 0))
    box("hood", (0.42, 0.18, 0.08), trim, bevel=0.03, parent=root, loc=(0, -0.8, 0.95))
    box("cluster", (0.34, 0.02, 0.1), "glass_dark", parent=root, loc=(0, -0.72, 0.9), rot=(R(-15), 0, 0))
    box("cluster_g", (0.12, 0.01, 0.012), "amber_glow", parent=root, loc=(-0.06, -0.712, 0.89), rot=(R(-15), 0, 0))
    box("cluster_c", (0.06, 0.01, 0.012), "cyan_glow", parent=root, loc=(0.09, -0.712, 0.89), rot=(R(-15), 0, 0))
    box("stack", (0.26, 0.3, 0.3), trim, bevel=0.03, parent=root, loc=(xc, -0.8, 0.6))
    box("screen", (0.22, 0.02, 0.13), "glass_dark", parent=root, loc=(xc, -0.66, 0.75), rot=(R(-10), 0, 0))
    box("screen_g", (0.18, 0.01, 0.02), "cyan_glow", parent=root, loc=(xc, -0.652, 0.77), rot=(R(-10), 0, 0))
    box("pass_bag_line", (0.4, 0.01, 0.006), "dark", parent=root, loc=(-0.76, -0.735, 0.9))
    box("console", (0.24, 0.7, 0.22), trim, bevel=0.03, parent=root, loc=(xc, 0.0, 0.2))
    box("shifter", (0.04, 0.06, 0.1), "steel", bevel=0.01, parent=root, loc=(xc, -0.2, 0.36))
    # seats (driver + passenger), headrests
    for x in (0.0, -0.76):
        box("seat_c", (0.52, 0.52, 0.1), seat, bevel=0.04, parent=root, loc=(x, 0.02, 0.41))
        box("seat_b", (0.52, 0.12, 0.7), seat, bevel=0.04, parent=root, loc=(x, 0.32, 0.8), rot=(R(-12), 0, 0))
        box("seat_h", (0.26, 0.1, 0.18), seat, bevel=0.04, parent=root, loc=(x, 0.42, 1.28), rot=(R(-12), 0, 0))
        box("seat_base", (0.4, 0.4, 0.34), "dark", parent=root, loc=(x, 0.02, 0.18))
    # rear bench + booster seat behind the passenger
    box("rear_c", (1.5, 0.52, 0.12), seat, bevel=0.04, parent=root, loc=(xc, 1.02, 0.42))
    box("rear_base", (1.5, 0.5, 0.36), "dark", parent=root, loc=(xc, 1.02, 0.18))
    box("rear_b", (1.5, 0.12, 0.66), seat, bevel=0.04, parent=root, loc=(xc, 1.36, 0.8), rot=(R(-12), 0, 0))
    C["booster"] = build_child_seat("booster", parent=root, loc=(-0.72, 1.0, 0.48))
    # driver door (+X), beltline, armrest, B-pillar
    box("door", (0.07, 1.3, 0.62), paint, bevel=0.02, parent=root, loc=(0.46, -0.1, 0.52))
    box("door_trim", (0.03, 1.2, 0.5), trim, bevel=0.01, parent=root, loc=(0.42, -0.1, 0.55))
    box("armrest", (0.07, 0.4, 0.05), seat, bevel=0.015, parent=root, loc=(0.39, 0.05, 0.62))
    box("door_led", (0.01, 1.0, 0.01), "amber_glow", parent=root, loc=(0.405, -0.1, 0.78))
    box("rear_door", (0.07, 1.0, 0.62), paint, bevel=0.02, parent=root, loc=(0.46, 1.08, 0.52))
    box("b_pillar", (0.07, 0.1, 0.62), paint, parent=root, loc=(0.46, 0.58, 1.13))
    box("rear_panel", (1.6, 0.08, 0.6), paint, parent=root, loc=(xc, 1.62, 0.6))
    # windshield frame: cowl, A-pillars, header, roof
    box("cowl", (1.6, 0.12, 0.05), paint, parent=root, loc=(xc, -1.2, 0.97))
    for x in (0.44, -1.2):
        box("a_pillar", (0.07, 0.08, 0.78), paint, parent=root, loc=(x, -0.95, 1.2), rot=(R(-48), 0, 0))
    box("header", (1.6, 0.14, 0.06), paint, parent=root, loc=(xc, -0.66, 1.45))
    box("roof", (1.6, 2.2, 0.05), paint, parent=root, loc=(xc, 0.48, 1.48))
    box("headliner", (1.5, 2.1, 0.02), _flatmat("ci_liner", "#6A707A", 0.9), parent=root, loc=(xc, 0.48, 1.45))
    box("mirror", (0.2, 0.03, 0.06), "dark", bevel=0.01, parent=root, loc=(xc, -0.62, 1.38))
    # wheel + airbag
    C["wheel"], C["wparts"] = build_steering_wheel("ci_wheel", parent=root, loc=CI_HUB, rot=CI_WHEEL_ROT)
    C["bag"] = build_bag("ci_bag", parent=C["wheel"])
    set_bag(C["bag"], 0.0)
    C["hub"] = Vector(loc) + Vector(CI_HUB)
    return C


AB_INF = 0.035                      # inflator radius (module local, scale 1)


def build_airbag_module(name="abm", loc=(0, 0, 0), scale=1.0, font_path=None):
    """Lab cutaway of a driver airbag module, real size ~0.17 m at scale 1, standing so local +Z points up and the
    cut faces -Y: housing cup, disc inflator (steel can, igniter, propellant pellets, filter ring, gas ports), folded
    bag above it, wire from below. Returns dict of parts; particles are created by the scene."""
    M = {}
    root = M["root"] = empty(name, loc=loc)
    root.scale = (scale,) * 3
    a0, sw = -40.0, 260.0                                    # gap 220..320 deg faces -Y
    cup = [(0.03, 0.0), (0.085, 0.0), (0.09, 0.05), (0.084, 0.05), (0.079, 0.006), (0.03, 0.006)]
    lathe(name + "_cup", cup, "dark", a0=a0, sweep=sw, steps=60, parent=root)
    can = [(0.0, 0.006), (AB_INF, 0.006), (AB_INF, 0.04), (0.0, 0.04), (0.0, 0.037), (AB_INF - 0.003, 0.037),
           (AB_INF - 0.003, 0.009), (0.0, 0.009)]
    lathe(name + "_can", can, "steel", a0=a0, sweep=sw, steps=60, parent=root)
    flange = [(AB_INF, 0.016), (0.05, 0.016), (0.05, 0.02), (AB_INF, 0.02)]
    lathe(name + "_flange", flange, "steel", a0=a0, sweep=sw, steps=60, parent=root)
    M["ports"] = []
    for k in range(12):
        a = R(k * 30)
        if 205 < k * 30 < 335:
            continue
        M["ports"].append(cyl(name + "_port", 0.0035, 0.006, "dark", along="x", parent=root,
                              loc=(AB_INF * math.cos(a), AB_INF * math.sin(a), 0.031), rot=(0, 0, a)))
    M["filter"] = lathe(name + "_filter", [(0.026, 0.01), (0.029, 0.01), (0.029, 0.036), (0.026, 0.036)],
                        _flatmat("ab_filter", "#5A606A", 0.5, metal=1.0, bump=(400, 0.4)), a0=a0, sweep=sw, steps=48, parent=root)
    M["igniter"] = cyl(name + "_ign", 0.006, 0.016, "dark", parent=root, loc=(0, 0, 0.017))
    M["ign_tip"] = ball(name + "_igtip", 0.0055, "dark", parent=root, loc=(0, 0, 0.026))
    M["pellets"] = []
    for k in range(26):
        a = R(k * 360 / 26 * 2.3 % 360)
        if 215 < math.degrees(a) % 360 < 325:
            continue
        r = 0.012 + 0.011 * ((k * 7) % 5) / 4
        z = 0.013 + 0.02 * ((k * 3) % 4) / 3
        M["pellets"].append(cyl(name + "_pel", 0.0034, 0.0025, _flatmat("ab_pel", "#6E5A3C", 0.6), parent=root,
                                loc=(r * math.cos(a), r * math.sin(a), z), rot=(R(20 * k), R(13 * k), 0)))
    M["wire"] = cyl(name + "_wire", 0.0022, 0.12, "dark", parent=root, loc=(0, 0, -0.054))
    M["bag"] = build_bag(name + "_bag", parent=root, material=bag_xray_mat())
    return M

# ---------------------------------------------------------------- basement + breaker panel, giant breaker (012)

BS_LOC = (-80.0, 0.0, 0.0)         # basement set origin (far from the other sets)
BS_WALL_Y = 1.5                    # concrete block wall face (basement local)
BS_PANEL = (-0.30, BS_WALL_Y, 1.45)   # panel back centre (local); front face at y = BS_WALL_Y - 0.10
BS_CABLE_Z = 1.20                  # branch cable height through the stud wall
BS_HERO = (0, 2)                   # hero breaker: column 0 (left), row 2


def _curve(name, pts, radius, material, parent=None, kind="POLY"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new(kind)
    if kind == "POLY":
        sp.points.add(len(pts) - 1)
        for p_, c in zip(sp.points, pts):
            p_.co = (c[0], c[1], c[2], 1)
    else:
        sp.bezier_points.add(len(pts) - 1)
        for bp, c in zip(sp.bezier_points, pts):
            bp.co = c; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = link(bpy.data.objects.new(name, cu)); o.parent = parent
    cu.materials.append(mat(material) if isinstance(material, str) else material)
    return o


def build_breaker_panel(font_path=None, parent=None, loc=(0, 0, 0)):
    """Residential load center, ~0.36 x 0.76 m, door hinged on the left and swung open. Two columns of 8 breakers;
    each handle pivots about Z (ON = toward the centre, OFF = outward, tripped = middle). Faces -Y.
    Returns dict: root, handles[(col,row)] (pivot empties), faces, labels; use set_panel_breaker()."""
    P = {"handles": {}, "faces": {}}
    root = P["root"] = empty("panel", parent=parent, loc=loc)
    gray = _flatmat("pn_gray", "#9AA1AA", 0.35, metal=0.6, bump=(120, 0.02))
    dead = _flatmat("pn_dead", "#B4BAC2", 0.4, metal=0.5)
    blk = _flatmat("pn_brk", "#16181C", 0.45, coat=0.3)
    W_, H_, D_ = 0.36, 0.76, 0.10
    box("pn_back", (W_, 0.01, H_), gray, parent=root, loc=(0, -0.005, 0))
    for sx in (-1, 1):
        box("pn_side", (0.01, D_, H_), gray, parent=root, loc=(sx * (W_ / 2 - 0.005), -D_ / 2, 0))
    for sz in (-1, 1):
        box("pn_tb", (W_, D_, 0.01), gray, parent=root, loc=(0, -D_ / 2, sz * (H_ / 2 - 0.005)))
    box("pn_dead", (W_ - 0.03, 0.006, H_ - 0.04), dead, bevel=0.003, parent=root, loc=(0, -D_ + 0.012, 0))
    # door: hinge at left front edge, swung open ~115 deg
    hinge = P["hinge"] = empty("pn_hinge", parent=root, loc=(-W_ / 2, -D_, 0), rot=(0, 0, -115))
    box("pn_door", (W_ + 0.01, 0.012, H_ + 0.01), gray, bevel=0.004, parent=hinge, loc=(W_ / 2, -0.006, 0))
    box("pn_latch", (0.02, 0.01, 0.05), "dark", parent=hinge, loc=(W_ - 0.03, -0.014, 0))
    box("pn_sticker", (0.22, 0.002, 0.3), "white", parent=hinge, loc=(W_ / 2, 0.001, 0.05))
    # main breaker at the top, two columns below
    box("pn_main", (0.14, 0.02, 0.07), blk, bevel=0.003, parent=root, loc=(0, -D_ + 0.002, H_ / 2 - 0.1))
    box("pn_main_h", (0.08, 0.025, 0.02), blk, bevel=0.003, parent=root, loc=(0, -D_ - 0.012, H_ / 2 - 0.1))
    text("pn_main_t", "MAIN", 0.014, "white", font_path, extrude=0.0003, parent=root, loc=(0.0, -D_ - 0.0005, H_ / 2 - 0.135), rot=(R(90), 0, 0))
    for col, cx in ((0, -0.068), (1, 0.068)):
        for row in range(8):
            z = H_ / 2 - 0.2 - row * 0.052
            f = box(f"pn_bf{col}{row}", (0.11, 0.02, 0.046), blk, bevel=0.002, parent=root, loc=(cx, -D_ + 0.002, z))
            P["faces"][(col, row)] = f
            pv = empty(f"pn_pv{col}{row}", parent=root, loc=(cx + (0.012 if col == 0 else -0.012), -D_ - 0.008, z))
            box(f"pn_h{col}{row}", (0.016, 0.026, 0.018), blk, bevel=0.003, parent=pv, loc=(0, -0.012, 0))
            P["handles"][(col, row)] = pv
            amp = "15" if (row + col) % 3 else "20"
            if (col, row) == BS_HERO:
                amp = "15"
            text(f"pn_a{col}{row}", amp, 0.011, "white", font_path, extrude=0.0002, parent=root,
                 loc=(cx + (-0.036 if col == 0 else 0.036), -D_ - 0.0085, z), rot=(R(90), 0, 0))
            set_panel_breaker(P, (col, row), "on")
    return P


def set_panel_breaker(P, key, state="on", u=1.0):
    """state on / trip / off; u 0..1 blends from ON to the state (for snaps)."""
    col = key[0]
    sgn = 1 if col == 0 else -1
    a = {"on": 32.0, "trip": 0.0, "off": -32.0}[state] if isinstance(state, str) else state
    a = 32.0 + (a - 32.0) * u
    P["handles"][key].rotation_euler = (0, 0, R(sgn * a))


def build_space_heater(name="heater", loc=(0, 0, 0), rot_z=0.0, parent=None):
    """Generic portable heater (no brand): rounded box, front grille with glowing coils (H['coils'])."""
    H = {}
    root = H["root"] = empty(name, parent=parent, loc=loc, rot=(0, 0, rot_z))
    shell = _flatmat("sh_shell", "#D9DDE2", 0.35, coat=0.4)
    box(name + "_body", (0.26, 0.13, 0.34), shell, bevel=0.03, parent=root, loc=(0, 0, 0.19))
    box(name + "_foot", (0.3, 0.17, 0.025), "dark", bevel=0.008, parent=root, loc=(0, 0, 0.0125))
    box(name + "_grille_bg", (0.2, 0.01, 0.2), _flatmat("deep_black", "#020203", 0.9), parent=root, loc=(0, -0.062, 0.2))
    H["coils"] = []
    for k in range(5):
        H["coils"].append(cyl(name + "_coil", 0.006, 0.18, "dark", along="x", segs=12, parent=root, loc=(0, -0.064, 0.13 + k * 0.035)))
    for k in range(7):
        cyl(name + "_bar", 0.0025, 0.2, "steel", segs=8, parent=root, loc=(-0.09 + k * 0.03, -0.07, 0.2))
    cyl(name + "_knob", 0.018, 0.02, "dark", along="y", parent=root, loc=(0.085, -0.066, 0.33))
    return H


def build_basement(font_path=None, loc=BS_LOC):
    """Unfinished US basement seen from the front (camera at -Y): concrete block back wall with the breaker panel,
    an open stud wall to its right with a white branch cable running through the studs to an outlet box,
    two space heaters on a power strip, water heater on the left, floor joists and a bare bulb overhead.
    Returns dict with root, panel, cable, heaters, handy local points."""
    B = {}
    root = B["root"] = empty("basement", loc=loc)
    o = Vector(loc)
    block = _flatmat("bs_block", "#5E646B", 0.85, bump=(9, 0.12))
    mortar = _flatmat("bs_mortar", "#4A4F56", 0.95)
    wood = _flatmat("bs_wood", "#C49A6C", 0.7, bump=(25, 0.08))
    W_ = BS_WALL_Y
    box("bs_floor", (8, 8, 0.1), "concrete", parent=root, loc=(0, -2.0, -0.05))
    box("bs_wall", (8, 0.2, 2.5), block, parent=root, loc=(0, W_ + 0.1, 1.25))
    for k in range(13):                                       # mortar courses (8 in blocks)
        box("bs_mc", (8, 0.004, 0.008), mortar, parent=root, loc=(0, W_ - 0.001, 0.2 * k))
    for k in range(-10, 11):
        for r in range(12):
            box("bs_mv", (0.008, 0.004, 0.2), mortar, parent=root, loc=(0.4 * k + (0.2 if r % 2 else 0), W_ - 0.001, 0.1 + 0.2 * r))
    box("bs_side", (0.2, 8, 2.5), block, parent=root, loc=(-2.2, -2.0, 1.25))
    # joists + subfloor overhead
    box("bs_subfloor", (8, 8, 0.02), wood, parent=root, loc=(0, -2.0, 2.52))
    for k in range(-6, 7):
        box("bs_joist", (0.04, 8, 0.24), wood, parent=root, loc=(k * 0.406, -2.0, 2.39))
    # stud wall: bottom/top plates + studs 16 in on centre, in front of the block wall
    sy = W_ - 0.045
    box("bs_plate_b", (2.1, 0.089, 0.038), wood, parent=root, loc=(1.15, sy, 0.019))
    box("bs_plate_t", (2.1, 0.089, 0.038), wood, parent=root, loc=(1.15, sy, 2.25))
    for k in range(6):
        box("bs_stud", (0.038, 0.089, 2.2), wood, parent=root, loc=(0.15 + k * 0.406, sy, 1.13))
    # branch cable: out of the panel side, through the studs, down to an outlet box
    px, pz = BS_PANEL[0], BS_PANEL[2]
    sheath = _flatmat("bs_sheath", "#E6D9B0", 0.5)
    cz = BS_CABLE_Z
    B["cable_pts"] = [(px + 0.18, sy, cz), (1.6, sy, cz), (1.66, sy, cz - 0.06), (1.66, sy, 0.55)]
    B["cable"] = _curve("bs_cable", B["cable_pts"], 0.011, sheath, parent=root)
    for k in range(4):                                       # staples
        box("bs_staple", (0.012, 0.004, 0.02), "steel", parent=root, loc=(1.66 + 0.02, sy, 1.0 - k * 0.15))
    ob = B["outlet"] = Vector((1.66, W_ - 0.1, 0.45))
    box("bs_obox", (0.06, 0.05, 0.1), _flatmat("bs_obox", "#3C4048", 0.4, metal=0.8), parent=root, loc=tuple(ob))
    box("bs_orcpt", (0.045, 0.01, 0.08), "white", bevel=0.003, parent=root, loc=tuple(ob + Vector((0, -0.028, 0))))
    # heaters + power strip + cords
    B["heaters"] = [build_space_heater("heater_a", loc=(0.85, 0.75, 0.0), rot_z=R(12), parent=root),
                    build_space_heater("heater_b", loc=(1.35, 0.7, 0.0), rot_z=R(-10), parent=root)]
    strip = Vector((1.2, 1.15, 0.02))
    box("bs_strip", (0.32, 0.06, 0.035), _flatmat("bs_strip", "#E1E4E8", 0.4), bevel=0.008, parent=root, loc=tuple(strip))
    B["strip_led"] = box("bs_strip_led", (0.012, 0.004, 0.008), "amber_glow", parent=root, loc=tuple(strip + Vector((-0.13, -0.031, 0.006))))
    _curve("bs_cord_s", [tuple(strip + Vector((0.16, 0, 0))), (1.55, 1.3, 0.02), (1.64, W_ - 0.14, 0.2), tuple(ob + Vector((0, -0.04, -0.02)))], 0.005, "dark", parent=root, kind="BEZIER")
    _curve("bs_cord_a", [(0.85, 0.83, 0.05), (0.95, 1.05, 0.01), tuple(strip + Vector((-0.08, -0.02, 0.01)))], 0.004, "dark", parent=root, kind="BEZIER")
    _curve("bs_cord_b", [(1.35, 0.78, 0.05), (1.3, 1.0, 0.01), tuple(strip + Vector((0.04, -0.02, 0.01)))], 0.004, "dark", parent=root, kind="BEZIER")
    # water heater + gas-free electric look, shelf with boxes on the left
    cyl("bs_wh", 0.28, 1.45, _flatmat("bs_wh", "#E9ECEF", 0.3, coat=0.5), parent=root, loc=(-1.45, 1.05, 0.75), bevel=0.02)
    cyl("bs_wh_top", 0.24, 0.04, "steel", parent=root, loc=(-1.45, 1.05, 1.49))
    for dx in (-0.08, 0.08):
        cyl("bs_wh_pipe", 0.015, 0.9, "steel", parent=root, loc=(-1.45 + dx, 1.05, 1.95))
    box("bs_wh_label", (0.12, 0.002, 0.18), _flatmat("bs_lbl", "#F59E0B", 0.6), parent=root, loc=(-1.45, 0.77, 0.9), rot=(0, 0, 0))
    for k, (x, z, c) in enumerate([(-0.95, 0.16, "#7A5B3A"), (-0.7, 0.13, "#8B6A45"), (-0.82, 0.42, "#6E5233")]):
        box("bs_box", (0.32, 0.3, 0.26), _flatmat(f"bs_cb{k}", c, 0.9, bump=(40, 0.05)), bevel=0.01, parent=root, loc=(x, 1.25, z))
    # panel on the block wall, conduit up to the joists
    B["panel"] = build_breaker_panel(font_path, parent=root, loc=BS_PANEL)
    cyl("bs_conduit", 0.02, 0.62, "steel", parent=root, loc=(px - 0.08, W_ - 0.05, pz + 0.38 + 0.31))
    # bare bulb on a porcelain socket
    box("bs_socket", (0.08, 0.08, 0.04), "white", parent=root, loc=(0.2, 0.4, 2.25))
    B["bulb"] = ball("bs_bulb", 0.04, "white_glow", scale=(1, 1, 1.3), parent=root, loc=(0.2, 0.4, 2.18))
    return B


GB_W, GB_H = 0.8, 1.1               # giant breaker housing (lab), local XZ plane, faces -Y
GB_PIVOT = (-0.05, 0.0, 0.33)       # moving contact arm pivot
GB_TIP = (-0.27, 0.0, -0.07)        # moving contact tip (closed)
GB_STRIP = (0.18, 0.0, 0.30)        # bimetal strip top mount
GB_STRIP_L = 0.42
GB_TRIPBAR = (0.31, 0.0, 0.10)      # trip bar pivot (top)
GB_COIL = (0.11, 0.0, -0.36)        # electromagnet centre (axis X)
GB_SEG = 8


def build_giant_breaker(name="gb", loc=(0, 0, 0), font_path=None):
    """Oversized cutaway of a residential thermal-magnetic breaker for the Latch Lab (~0.8 x 1.1 m), mechanism in
    the local XZ plane, viewer at -Y: handle, moving contact arm + spring, fixed contact + line strap, arc chute,
    braid, bimetal strip (brass left layer, steel right layer, 8 hinged segments), trip bar + latch link,
    electromagnet (coil + plunger), load lug, current particles, front cover (solid) for the closed look.
    Use set_giant_breaker()."""
    G = {}
    root = G["root"] = empty(name, loc=loc)
    case = _flatmat("gb_case", "#23272E", 0.5, coat=0.2)
    copper = _flatmat("gb_copper", "#B8652E", 0.3, metal=1.0)
    brass = _flatmat("gb_brass", "#C99A3A", 0.3, metal=1.0)
    silver = _flatmat("gb_silver", "#D8DCE2", 0.2, metal=1.0)
    G["mats"] = {"copper": copper, "brass": brass, "steel": mat("steel")}
    w, h = GB_W, GB_H
    box(name + "_back", (w, 0.03, h), case, bevel=0.02, parent=root, loc=(0, 0.1, 0))
    for sx in (-1, 1):
        box(name + "_side", (0.03, 0.2, h), case, bevel=0.01, parent=root, loc=(sx * (w / 2 - 0.015), 0.0, 0))
    for sz in (-1, 1):
        box(name + "_tb", (w, 0.2, 0.03), case, bevel=0.01, parent=root, loc=(0, 0.0, sz * (h / 2 - 0.015)))
    G["cover"] = box(name + "_cover", (w, 0.03, h), case, bevel=0.02, parent=root, loc=(0, -0.11, 0))
    G["cover_lbl"] = text(name + "_cover_t", "15", 0.12, "white", font_path, extrude=0.002, parent=root, loc=(0.2, -0.127, 0.33), rot=(R(90), 0, 0))
    # handle (sticks out the top)
    hp = G["handle"] = empty(name + "_hpv", parent=root, loc=(0, 0, 0.47))
    cyl(name + "_hbase", 0.07, 0.12, case, along="y", parent=hp)
    box(name + "_handle", (0.07, 0.09, 0.24), _flatmat("gb_handle", "#111317", 0.4, coat=0.3), bevel=0.01, parent=hp, loc=(0, 0, 0.13))
    # moving contact arm on its pivot
    pv = G["arm"] = empty(name + "_armpv", parent=root, loc=GB_PIVOT)
    d = Vector(GB_TIP) - Vector(GB_PIVOT)
    arm = box(name + "_arm", (0.035, 0.03, d.length), copper, bevel=0.005, parent=pv, loc=tuple(d / 2),
              rot=(0, math.atan2(d.x, d.z), 0))
    G["tip"] = cyl(name + "_tipc", 0.03, 0.035, silver, along="y", parent=pv, loc=tuple(d))
    cyl(name + "_pin", 0.025, 0.08, "steel", along="y", parent=root, loc=GB_PIVOT)
    # fixed contact + line strap + stab clip
    fx, fz = GB_TIP[0] - 0.035, GB_TIP[2] - 0.03
    G["fixed"] = cyl(name + "_fixc", 0.03, 0.035, silver, along="y", parent=root, loc=(fx, 0, fz))
    box(name + "_strap_h", (0.09, 0.03, 0.025), copper, parent=root, loc=(fx - 0.03, 0, fz - 0.03))
    box(name + "_strap_v", (0.025, 0.03, 0.46), copper, parent=root, loc=(-0.335, 0, fz - 0.26))
    box(name + "_stab", (0.06, 0.06, 0.05), silver, bevel=0.005, parent=root, loc=(-0.335, 0, -0.52))
    # arc chute (stack of steel plates under the contacts)
    G["chute"] = []
    for k in range(6):
        G["chute"].append(box(name + "_arc", (0.13, 0.05, 0.008), "steel", parent=root, loc=(-0.2, 0, -0.16 - k * 0.026)))
    # main spring from the left wall to the arm
    G["spring_rt"] = empty(name + "_sprt", parent=root, loc=(-0.37, 0, 0.17))
    G["spring"] = helix(name + "_spring", 0.022, 0.0045, 0.0, 1.0, 9, "steel", parent=G["spring_rt"])
    G["spring_at"] = Vector((0.0, 0.0, 0.0)) + d * 0.45       # attach point on the arm (pivot local)
    # braid from the arm pivot to the bimetal top
    _curve(name + "_braid", [GB_PIVOT, (0.05, -0.01, 0.42), (0.14, -0.01, 0.38), (GB_STRIP[0], 0, GB_STRIP[2] + 0.03)], 0.012,
           _flatmat("gb_braid", "#9C5A2E", 0.6, metal=0.8, bump=(300, 0.4)), parent=root, kind="BEZIER")
    box(name + "_smount", (0.09, 0.07, 0.06), case, bevel=0.005, parent=root, loc=(GB_STRIP[0], 0, GB_STRIP[2] + 0.03))
    # bimetal strip: chain of hinged segments; brass layer (-X side) and steel layer (+X side)
    G["seg"] = []; G["brass"] = []; G["steel_l"] = []
    sl = GB_STRIP_L / GB_SEG
    par = root; p0 = GB_STRIP
    for k in range(GB_SEG):
        e = empty(name + f"_seg{k}", parent=par, loc=p0 if k == 0 else (0, 0, -sl))
        G["seg"].append(e)
        G["brass"].append(box(name + "_br", (0.018, 0.045, sl * 1.02), brass, parent=e, loc=(-0.009, 0, -sl / 2)))
        G["steel_l"].append(box(name + "_st", (0.018, 0.045, sl * 1.02), "steel", parent=e, loc=(0.009, 0, -sl / 2)))
        par = e
    G["strip_tip"] = empty(name + "_stip", parent=par, loc=(0, 0, -sl))
    # trip bar (pivot at top) + latch link to the handle
    tb = G["tripbar"] = empty(name + "_tbpv", parent=root, loc=GB_TRIPBAR)
    G["tripbar_m"] = box(name + "_tbar", (0.03, 0.05, 0.52), _flatmat("gb_tbar", "#3A4250", 0.4, metal=0.5), bevel=0.005, parent=tb, loc=(0, 0, -0.26))
    cyl(name + "_tbpin", 0.02, 0.07, "steel", along="y", parent=root, loc=GB_TRIPBAR)
    lk = Vector((0.04, 0, 0.42)) - Vector(GB_TRIPBAR)
    G["latch"] = box(name + "_latch", (0.025, 0.04, lk.length), _flatmat("gb_latch", "#5A6372", 0.4, metal=0.6), parent=root,
                     loc=tuple(Vector(GB_TRIPBAR) + lk / 2), rot=(0, math.atan2(lk.x, lk.z), 0))
    # electromagnet: copper coil (windings) around a steel plunger, axis X
    cx, cz = GB_COIL[0], GB_COIL[2]
    G["coil"] = cyl(name + "_coil", 0.055, 0.2, copper, along="x", parent=root, loc=GB_COIL, bevel=0.005)
    G["wind"] = []
    for k in range(9):
        G["wind"].append(torus(name + "_wind", 0.056, 0.006, copper, segs=32, rs=8, along="x", parent=root, loc=(cx - 0.09 + k * 0.0225, 0, cz)))
    G["plunger"] = cyl(name + "_plg", 0.024, 0.2, "steel", along="x", parent=root, loc=(cx + 0.07, 0, cz))
    G["plunger_x0"] = cx + 0.07
    # lead from strip tip to coil, coil to load lug
    G["lead"] = _curve(name + "_lead", [(GB_STRIP[0], 0, GB_STRIP[2] - GB_STRIP_L), (0.12, -0.02, -0.2), (cx - 0.1, 0, cz)], 0.009,
                       _flatmat("gb_lead", "#9C5A2E", 0.6, metal=0.8, bump=(300, 0.4)), parent=root, kind="BEZIER")
    box(name + "_lstrap", (0.025, 0.03, 0.12), copper, parent=root, loc=(cx + 0.11, 0, cz - 0.07))
    box(name + "_load", (0.09, 0.07, 0.07), silver, bevel=0.005, parent=root, loc=(0.3, 0, -0.5))
    cyl(name + "_screw", 0.025, 0.02, "steel", along="y", parent=root, loc=(0.3, -0.045, -0.5))
    box(name + "_lstrap2", (0.2, 0.03, 0.025), copper, parent=root, loc=(0.22, 0, cz - 0.13))
    # current particles
    G["parts"] = [ball(name + "_p", 0.009, "amber_glow", parent=root) for _ in range(26)]
    G["spark"] = ball(name + "_spark", 0.05, "amber_glow", parent=root, loc=(GB_TIP[0] - 0.02, -0.03, GB_TIP[2] - 0.01))
    G["sparks"] = [ball(name + "_sp", 0.008, "amber_glow", parent=root) for _ in range(10)]
    return G


def giant_breaker_path(G):
    """Current path (breaker local) through the mechanism, using the strip's live shape."""
    bpy.context.view_layer.update()
    inv = G["root"].matrix_world.inverted()
    strip = [inv @ s.matrix_world.translation for s in G["seg"]] + [inv @ G["strip_tip"].matrix_world.translation]
    tip = inv @ (G["arm"].matrix_world @ (Vector(GB_TIP) - Vector(GB_PIVOT)))
    cx, cz = GB_COIL[0], GB_COIL[2]
    return ([Vector(p) for p in ((-0.335, -0.04, -0.52), (-0.335, -0.04, GB_TIP[2] - 0.06), (GB_TIP[0] - 0.035, -0.04, GB_TIP[2] - 0.03))]
            + [tip, Vector(GB_PIVOT), Vector((0.05, -0.04, 0.42)), Vector((GB_STRIP[0], -0.04, GB_STRIP[2] + 0.03))]
            + [p + Vector((0, -0.04, 0)) for p in strip]
            + [Vector(p) for p in ((0.12, -0.05, -0.2), (cx - 0.1, -0.07, cz), (cx + 0.1, -0.07, cz), (cx + 0.11, -0.05, cz - 0.13), (0.3, -0.05, -0.5), (0.3, -0.05, -0.62))])


def set_giant_breaker(G, t=0.0, cover=False, handle=0.0, open_=0.0, bend=0.0, heat=0.0, tripbar=0.0, latch_glow=False,
                      coil_glow=False, plunger=0.0, flow=0.0, surge=0.0, spark=0.0, glow=()):
    """handle: -1 ON .. 0 tripped .. +1 OFF; open_ 0..1 contacts apart; bend 0..1 bimetal curl (1 = touches the trip
    bar); heat 0..1 glow of the strip; tripbar 0..1 kicked; plunger 0..1 yanked; flow 0..1 current particles,
    surge 0..1 fast and bright; spark 0..1 arc flash at the contacts; glow subset of brass, steel, spring, coil."""
    show(G["cover"], cover); G["cover_lbl"].hide_render = not cover
    G["handle"].rotation_euler = (0, R(-30 * handle), 0)
    G["arm"].rotation_euler = (0, R(-24 * open_), 0)
    # spring: from its anchor to the attach point on the arm (shorter when open)
    bpy.context.view_layer.update()
    inv = G["root"].matrix_world.inverted()
    at = inv @ (G["arm"].matrix_world @ G["spring_at"])
    a0 = G["spring_rt"].location
    v = at - a0
    G["spring_rt"].rotation_euler = v.to_track_quat("X", "Z").to_euler()
    G["spring_rt"].scale = (v.length, 1, 1)
    G["spring"].material_slots[0].material = mat("amber_glow") if "spring" in glow else mat("steel")
    ang = R(33.0) * bend / GB_SEG
    for k, s in enumerate(G["seg"]):
        s.rotation_euler = (0, ang if k else ang * 0.5, 0)
    hot = heat > 0.5
    for o in G["brass"]:
        o.material_slots[0].material = mat("amber_glow") if (hot or "brass" in glow) else G["mats"]["brass"]
    for o in G["steel_l"]:
        o.material_slots[0].material = mat("amber_soft") if hot else (mat("cyan_glow") if "steel" in glow else G["mats"]["steel"])
    G["tripbar"].rotation_euler = (0, R(-9 * tripbar), 0)
    G["latch"].material_slots[0].material = mat("amber_glow") if latch_glow else _cache["gb_latch"]
    G["tripbar_m"].material_slots[0].material = mat("amber_glow") if latch_glow else _cache["gb_tbar"]
    cm = mat("amber_glow") if coil_glow else G["mats"]["copper"]
    G["coil"].material_slots[0].material = cm
    for o in G["wind"]:
        o.material_slots[0].material = cm
    G["plunger"].location = (G["plunger_x0"] + 0.06 * plunger, 0, GB_COIL[2])
    path = giant_breaker_path(G)
    on_ = flow > 0.02 and open_ < 0.3
    sp = 0.35 + 1.6 * surge
    for k, o in enumerate(G["parts"]):
        u = (t * sp * 0.4 + k / len(G["parts"])) % 1.0
        o.location = _path_point(path, u); o.hide_render = not on_
        s_ = max(flow, 1e-3) * (1 + 0.8 * surge); o.scale = (s_,) * 3
    G["spark"].hide_render = spark < 0.02
    G["spark"].scale = (0.3 + 1.4 * spark,) * 3
    for k, o in enumerate(G["sparks"]):
        a = 2 * math.pi * k / len(G["sparks"]) + 0.7
        r_ = 0.04 + 0.22 * (1 - spark)
        o.location = (GB_TIP[0] - 0.02 + r_ * math.cos(a), -0.03, GB_TIP[2] - 0.02 + r_ * math.sin(a) * 0.8)
        o.hide_render = not (0.02 < spark < 0.98)

# ---------------------------------------------------------------- suburban street, seat belt, giant retractor (013)

SB_LOC = (160.0, 0.0, 0.0)         # suburban street origin; road along Y, cars drive toward +Y in the lane at x=+1.6
SB_LANE = 1.6


def ribbon(name, pts, width, normal, material, parent=None, thick=0.003):
    """Flat strip (seat-belt webbing, spiral springs) through local points. The strip faces `normal` (a vector, or a
    list with one vector per point); width runs across. Update the shape later with set_ribbon (same point count)."""
    bm = bmesh.new()
    vs = []
    for p, s in _ribbon_edges(pts, width, normal):
        vs.append((bm.verts.new(p - s), bm.verts.new(p + s)))
    for i in range(len(vs) - 1):
        bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]))
    o = _finish(bm, name, material, smooth_angle=60, parent=parent)
    if thick:
        md = o.modifiers.new("solid", "SOLIDIFY"); md.thickness = thick; md.offset = 0.0
    return o


def _ribbon_edges(pts, width, normal):
    P = [Vector(p) for p in pts]
    out = []
    for i, p in enumerate(P):
        a = P[max(i - 1, 0)]; b = P[min(i + 1, len(P) - 1)]
        t = (b - a); t = t.normalized() if t.length > 1e-9 else Vector((0, 0, 1))
        n = Vector(normal[i]) if isinstance(normal, (list, tuple)) and len(normal) == len(P) and not isinstance(normal[0], (int, float)) else Vector(normal)
        s = t.cross(n)
        if s.length < 1e-6:
            s = t.cross(Vector((0, 0, 1))) if abs(t.z) < 0.9 else t.cross(Vector((1, 0, 0)))
        out.append((p, s.normalized() * width / 2))
    return out


def set_ribbon(o, pts, width, normal):
    co = []
    for p, s in _ribbon_edges(pts, width, normal):
        co += [p - s, p + s]
    for v, c in zip(o.data.vertices, co):
        v.co = c
    o.data.update()


def path_point(pts, s):
    """Point and unit tangent at arc length s along a polyline (clamped)."""
    P = [Vector(p) for p in pts]
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        if s <= L or b is P[-1]:
            u = max(0.0, min(1.0, s / L if L else 0.0)); return a.lerp(b, u), (b - a).normalized()
        s -= L
    return P[-1], (P[-1] - P[-2]).normalized()


def webbing_mat():
    return _flatmat("webbing", "#6B7280", 0.75, bump=(900, 0.35))


def build_house(name, loc, rot_z=0.0, body="#D9D2C3", roof="#3A3F47", trim="#F0F3F7", parent=None, w=8.0, d=9.0, h=3.0):
    """Generic one-story US house with a gable roof and an attached garage, front facing local -Y."""
    r = empty(name, parent, loc, (0, 0, rot_z))
    bm = _flatmat("house_" + body.strip("#"), body, 0.85, bump=(40, 0.15))
    rm = _flatmat("roof_" + roof.strip("#"), roof, 0.9, bump=(70, 0.4))
    tm = _flatmat("trim_" + trim.strip("#"), trim, 0.5)
    box(name + "_body", (w, d, h), bm, parent=r, loc=(0, 0, h / 2))
    pitch = R(28); half = d / 2 + 0.4; slope = half / math.cos(pitch)
    for sy in (-1, 1):
        box(name + "_roof", (w + 0.8, slope, 0.14), rm, parent=r,
            loc=(0, sy * half / 2, h + math.tan(pitch) * half / 2), rot=(sy * pitch, 0, 0))
    for sx in (-1, 1):                                       # gable end walls (triangles) as thin wedges
        tri = bmesh.new()
        hh = math.tan(pitch) * (d / 2)
        v = [tri.verts.new((sx * w / 2, -d / 2, h)), tri.verts.new((sx * w / 2, d / 2, h)), tri.verts.new((sx * w / 2, 0, h + hh))]
        tri.faces.new(v if sx > 0 else v[::-1])
        _finish(tri, name + "_gend", bm, parent=r)
    box(name + "_door", (1.0, 0.06, 2.1), _flatmat("door_navy", "#0B2A5C", 0.4, coat=0.5), parent=r, loc=(-1.2, -d / 2 - 0.02, 1.05))
    box(name + "_garage", (2.8, 0.06, 2.2), tm, parent=r, loc=(w / 2 - 1.8, -d / 2 - 0.02, 1.1))
    for k in range(4):
        box(name + "_gline", (2.8, 0.07, 0.02), _flatmat("trim_line", "#C9CDD3", 0.6), parent=r, loc=(w / 2 - 1.8, -d / 2 - 0.03, 0.5 + k * 0.5))
    for x in (-3.0, 0.3):
        box(name + "_win", (1.2, 0.05, 1.1), "glass_dark", parent=r, loc=(x, -d / 2 - 0.03, 1.6))
        box(name + "_wtrim", (1.36, 0.04, 1.26), tm, parent=r, loc=(x, -d / 2 - 0.015, 1.6))
    box(name + "_drive", (3.0, 6.0, 0.03), _flatmat("sb_conc", "#9A9EA4", 0.75, bump=(8, 0.1)), parent=r, loc=(w / 2 - 1.8, -d / 2 - 3.0, 0.015))
    return r


def build_tree(loc, h=6.0, parent=None, seed=0):
    t = empty("tree", parent, loc)
    leaf = _flatmat("leaf", "#2F4A2A", 0.9, bump=(25, 0.6))
    bark = _flatmat("bark2", "#4A3A2C", 0.9, bump=(50, 0.3))
    cyl("trunk", 0.16, h * 0.5, bark, segs=10, parent=t, loc=(0, 0, h * 0.25))
    for k, (dx, dy, dz, rr) in enumerate([(0, 0, 0.72, 0.32), (0.18, 0.1, 0.62, 0.24), (-0.17, -0.08, 0.64, 0.25), (0.05, -0.15, 0.85, 0.2)]):
        ball("crown", h * rr, leaf, scale=(1, 1, 0.85), parent=t, loc=(h * dx, h * dy, h * dz))
    return t


def build_suburb_street(font_path=None, loc=SB_LOC):
    """US residential street: two-lane asphalt road along Y (no center line), curbs, sidewalks, lawns, houses both
    sides, trees, mailboxes. Returns parts dict."""
    P = {}
    root = P["root"] = empty("suburb", loc=loc)
    asph = _flatmat("sb_asph", "#2B2D31", 0.85, bump=(60, 0.2))
    conc = _flatmat("sb_conc", "#9A9EA4", 0.75, bump=(8, 0.1))
    lawn = _flatmat("sb_lawn", "#4E6B34", 0.95, bump=(120, 0.5))
    box("sb_ground", (70, 300, 0.1), lawn, parent=root, loc=(0, 60, -0.06))
    box("sb_road", (7.0, 300, 0.04), asph, parent=root, loc=(0, 60, 0.0))
    for sx in (-1, 1):
        box("sb_curb", (0.18, 300, 0.15), conc, parent=root, loc=(sx * 3.59, 60, 0.06))
        box("sb_walk", (1.5, 300, 0.08), conc, parent=root, loc=(sx * 4.95, 60, 0.05))
        for k in range(-40, 160):
            box("sb_joint", (1.5, 0.02, 0.004), "dark", parent=root, loc=(sx * 4.95, k * 1.5, 0.092))
    cols = [("#D9D2C3", "#3A3F47"), ("#8FA3B5", "#2E3238"), ("#C8B49A", "#4A3E36"), ("#E6E2D8", "#33404F"), ("#A7B49A", "#3A3F47")]
    k = 0
    for sx in (-1, 1):
        for y in range(-30, 140, 15):
            body, roof = cols[k % len(cols)]; k += 1
            build_house("house", (sx * 13.5, y, 0.0), rot_z=(-90 if sx > 0 else 90), body=body, roof=roof, parent=root)
            build_tree((sx * 6.6, y + 6.0, 0.0), h=5.5 + (k % 3), parent=root)
            mb = empty("mailbox", root, (sx * 4.0, y - 2.0, 0.0))
            cyl("mb_post", 0.04, 1.0, "white", parent=mb, loc=(0, 0, 0.5))
            box("mb_box", (0.22, 0.45, 0.22), "dark", bevel=0.05, parent=mb, loc=(0, 0, 1.1))
    P["ball"] = ball("sb_ball", 0.11, _flatmat("kid_ball", "#D8402A", 0.4, coat=0.6), parent=root, loc=(5.0, 30.0, 0.11))
    box("sb_ball_band", (0.225, 0.02, 0.225), "white", parent=P["ball"])
    return P


def build_seatbelt(C, font_path=None):
    """3-point belt for the driver of build_car_interior (Rivet seated). Webbing ribbons are reshaped each frame
    with set_seatbelt. Returns dict: shoulder, lap, pillar (ribbons), bands (amber marks that ride the webbing),
    dring, buckle, anchor (local points), retractor root (small cutaway retractor low on the B-pillar)."""
    B = {}
    root = C["root"]
    wm = webbing_mat()
    B["dring"] = Vector((0.40, 0.50, 1.22)); B["buckle"] = Vector((-0.25, 0.02, 0.50)); B["anchor"] = Vector((0.37, 0.14, 0.40))
    B["ret_at"] = Vector((0.40, 0.55, 0.52))
    box("sb_dring_plate", (0.03, 0.07, 0.1), "dark", bevel=0.01, parent=root, loc=tuple(B["dring"] + Vector((0.025, 0.02, 0.02))))
    torus("sb_dring", 0.03, 0.006, "steel", along="x", parent=root, loc=tuple(B["dring"] + Vector((0.01, 0.0, 0.0))))
    box("sb_buckle", (0.05, 0.035, 0.11), "dark", bevel=0.012, parent=root, loc=tuple(B["buckle"] + Vector((0, 0, -0.04))), rot=(R(-20), 0, 0))
    box("sb_btn", (0.03, 0.01, 0.025), _flatmat("btn_red", "#B3261E", 0.4), parent=root, loc=tuple(B["buckle"] + Vector((0, -0.02, -0.02))))
    box("sb_tongue", (0.05, 0.012, 0.05), "steel", bevel=0.005, parent=root, loc=tuple(B["buckle"] + Vector((0, 0.0, 0.03))))
    box("sb_stalk", (0.03, 0.03, 0.18), "dark", parent=root, loc=tuple(B["buckle"] + Vector((0, 0.02, -0.15))))
    box("sb_anchor", (0.03, 0.06, 0.05), "dark", bevel=0.01, parent=root, loc=tuple(B["anchor"]))
    B["trim"] = box("sb_pillar_trim", (0.05, 0.12, 0.8), _flatmat("ci_trim", "#23272E", 0.6, bump=(150, 0.05)), bevel=0.015, parent=root, loc=(0.43, 0.56, 0.84))
    n = 12
    B["shoulder"] = ribbon("sb_shoulder", [B["dring"]] * n, 0.048, (0, -1, 0), wm, parent=root)
    B["lap"] = ribbon("sb_lap", [B["buckle"]] * 6, 0.048, (0, -1, 0), wm, parent=root)
    B["pillar"] = ribbon("sb_pillar", [B["ret_at"], B["dring"]], 0.046, (-1, 0, 0), wm, parent=root)
    B["bands"] = [box("sb_band", (0.052, 0.004, 0.012), "amber_soft", parent=root) for _ in range(3)]
    B["ret"] = build_giant_retractor("sb_ret", loc=(0, 0, 0), font_path=None, scale=0.16, parent=root)
    B["ret"]["root"].location = tuple(B["ret_at"]); B["ret"]["root"].rotation_euler = (0, 0, R(90))
    show(B["ret"]["root"], False)
    B["n"] = n
    return B


def set_seatbelt(B, chest, hand=None, payout=0.0, pull=0.0):
    """Shape the webbing around Rivet's chest joint (object `chest`), optionally pulled away by `hand` (world point,
    weight `pull` 0..1). payout (m) slides the amber marks out of the D-ring."""
    root = B["shoulder"].parent
    inv = root.matrix_world.inverted()
    cm = chest.matrix_world
    path_c = [(0.20, -0.02, 0.36), (0.205, -0.145, 0.32), (0.10, -0.135, 0.22), (0.0, -0.13, 0.15),
              (-0.10, -0.13, 0.07), (-0.20, -0.12, -0.03)]           # chest-local: over the shoulder, across the torso
    body = [inv @ (cm @ Vector(p)) for p in path_c]
    d, bk = B["dring"], B["buckle"]
    pts = [d, d.lerp(body[0], 0.5)] + body + [body[-1].lerp(bk, 0.5), bk]
    if hand is not None and pull > 0:
        h = inv @ Vector(hand)
        lifted = [d, d.lerp(h, 0.5), h, h.lerp(bk, 0.25), h.lerp(bk, 0.5), h.lerp(bk, 0.75), bk]
        # resample both to the same count then blend
        def res(P, m):
            L = sum((b - a).length for a, b in zip(P, P[1:])); return [path_point(P, L * i / (m - 1))[0] for i in range(m)]
        A = res(pts, B["n"]); Bp = res(lifted, B["n"])
        pts = [a.lerp(b, pull) for a, b in zip(A, Bp)]
    else:
        L = sum((b - a).length for a, b in zip(pts, pts[1:]))
        pts = [path_point(pts, L * i / (B["n"] - 1))[0] for i in range(B["n"])]
    fwd = [(0, -1, 0)] * len(pts)
    set_ribbon(B["shoulder"], pts, 0.048, fwd)
    lap_c = [bk, inv @ (cm @ Vector((-0.12, -0.16, -0.16))), inv @ (cm @ Vector((0.0, -0.17, -0.17))),
             inv @ (cm @ Vector((0.12, -0.16, -0.16))), inv @ (cm @ Vector((0.2, -0.12, -0.2))), B["anchor"]]
    set_ribbon(B["lap"], lap_c, 0.048, [(0, -1, 0)] * 6)
    for k, b in enumerate(B["bands"]):
        s = 0.05 + k * 0.11 + payout
        p, t = path_point(pts, s)
        b.location = p; b.rotation_euler = t.to_track_quat("Z", "Y").to_euler()
        b.hide_render = s > sum((bb - aa).length for aa, bb in zip(pts, pts[1:])) - 0.05
    return pts


GR_RW = 0.20                       # webbing roll radius on the giant retractor (local, scale 1)


def build_giant_retractor(name="gr", loc=(0, 0, 0), font_path=None, scale=1.0, parent=None):
    """Cutaway emergency-locking seat-belt retractor, ~1.2 m tall at scale 1. Spool axis along local X.
    -X end: ratchet gear on the spool, flyweight lever (web-sensitive) inside a fixed toothed lock ring, pawl, and the
    vehicle-sensitive pendulum below. +X end: spiral rewind spring behind a see-through cover. Webbing leaves the roll
    straight up at y=-GR_RW. Returns dict of parts; drive it with set_giant_retractor."""
    G = {}
    root = G["root"] = empty(name, parent=parent, loc=loc)
    root.scale = (scale,) * 3
    wm = webbing_mat()
    G["glow"] = {}
    # frame: two side plates + U base
    for sx in (-1, 1):
        box(name + "_plate", (0.02, 0.5, 1.05), "steel", bevel=0.01, parent=root, loc=(sx * 0.27, 0.02, -0.2))
    box(name + "_base", (0.56, 0.02, 1.05), "steel", bevel=0.01, parent=root, loc=(0, 0.27, -0.2))
    box(name + "_mount", (0.2, 0.04, 0.2), "dark", bevel=0.01, parent=root, loc=(0, 0.29, -0.55))
    cyl(name + "_bolt", 0.035, 0.06, "steel", along="y", parent=root, loc=(0, 0.31, -0.55))
    # spool (spins)
    spin = G["spin"] = empty(name + "_spin", root)
    cyl(name + "_shaft", 0.035, 0.86, "steel", along="x", parent=spin)
    cyl(name + "_drum", 0.1, 0.5, "dark", along="x", parent=spin)
    G["roll"] = cyl(name + "_roll", GR_RW, 0.44, wm, along="x", segs=64, parent=spin)
    for k in range(10):                                 # wound layers (thin rings on the roll ends)
        torus(name + "_layer", 0.11 + k * 0.0095, 0.0025, "dark", along="x", parent=spin, loc=(0.222, 0, 0), segs=48, rs=6)
    for sx in (-1, 1):
        cyl(name + "_flange", 0.235, 0.012, "steel", along="x", segs=64, parent=spin, loc=(sx * 0.235, 0, 0))
    # ratchet gear on the spool (-X end, outside the plate)
    gear = G["gear"] = empty(name + "_gear", spin, (-0.33, 0, 0))
    cyl(name + "_gdisc", 0.21, 0.04, "steel", along="x", segs=72, parent=gear, bevel=0.004)
    G["teeth"] = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        G["teeth"].append(box(name + "_tooth", (0.04, 0.035, 0.05), "steel", bevel=0.004, parent=gear,
                              loc=(0, 0.228 * math.sin(a), 0.228 * math.cos(a)), rot=(-a, 0, 0)))
    # fixed lock ring with internal teeth (-X, in front of the gear)
    ring = G["ring"] = empty(name + "_ring", root, (-0.40, 0, 0))
    G["ring_m"] = torus(name + "_lockring", 0.205, 0.016, "dark", along="x", parent=ring, segs=72, rs=10)
    for i in range(16):
        a = 2 * math.pi * i / 16
        box(name + "_itooth", (0.028, 0.02, 0.03), "dark", parent=ring, loc=(0, 0.18 * math.sin(a), 0.18 * math.cos(a)), rot=(-a, 0, 0))
    for a in (40, 140, 220, 320):
        box(name + "_rspoke", (0.012, 0.03, 0.08), "dark", parent=ring, loc=(0.03, 0.235 * math.sin(R(a)), 0.235 * math.cos(R(a))), rot=(-R(a), 0, 0))
    # flyweight lever, on the spool (spins with it), pivot near the hub
    lev = G["lever"] = empty(name + "_lever", spin, (-0.40, 0.0, 0.06))
    G["lever_m"] = box(name + "_lever_m", (0.026, 0.12, 0.034), "amber_paint", bevel=0.008, parent=lev, loc=(0, 0.055, 0.0))
    ball(name + "_weight", 0.03, "amber_paint", parent=lev, loc=(0, 0.11, 0.0))
    cyl(name + "_lpin", 0.012, 0.04, "steel", along="x", parent=lev)
    G["glow"]["lever"] = [G["lever_m"], lev.children[1]]
    cyl(name + "_hubcap", 0.05, 0.03, "steel", along="x", parent=spin, loc=(-0.42, 0, 0))
    # pawl (pivots about X at the frame, tip under the gear's bottom teeth)
    pawl = G["pawl"] = empty(name + "_pawl", root, (-0.33, 0.30, -0.33))
    G["pawl_m"] = box(name + "_pawl_m", (0.035, 0.30, 0.03), "amber_paint", bevel=0.008, parent=pawl, loc=(0, -0.14, 0.0))
    box(name + "_pawl_tip", (0.035, 0.03, 0.05), "amber_paint", bevel=0.006, parent=pawl, loc=(0, -0.28, 0.02))
    cyl(name + "_ppin", 0.016, 0.06, "steel", along="x", parent=pawl)
    box(name + "_pbracket", (0.06, 0.06, 0.12), "dark", parent=root, loc=(-0.31, 0.30, -0.36))
    G["glow"]["pawl"] = [G["pawl_m"], pawl.children[1]]
    # pendulum: cap under the pawl, stem down through a cup, heavy ball
    pend = G["pend"] = empty(name + "_pend", root, (-0.33, 0.12, -0.40))
    G["pend_cap"] = cyl(name + "_pcap", 0.05, 0.02, "steel", along="z", parent=pend, loc=(0, 0, 0.065))
    cyl(name + "_pstem", 0.012, 0.3, "steel", parent=pend, loc=(0, 0, -0.08))
    G["pend_ball"] = ball(name + "_pball", 0.07, "steel", parent=pend, loc=(0, 0, -0.26))
    torus(name + "_cup", 0.035, 0.01, "dark", parent=root, loc=(-0.33, 0.12, -0.40))
    box(name + "_cuparm", (0.06, 0.02, 0.02), "dark", parent=root, loc=(-0.30, 0.12, -0.40))
    G["glow"]["pend"] = [G["pend_cap"], G["pend_ball"]]
    # spiral rewind spring (+X end) behind a see-through cover
    pts, nrm = [], []
    for i in range(240):
        u = i / 239; a = 2 * math.pi * 5.0 * u; r = 0.045 + 0.15 * u
        pts.append((0.335, r * math.sin(a), r * math.cos(a))); nrm.append((0, math.sin(a), math.cos(a)))
    G["spring"] = empty(name + "_springroot", root)
    G["spring_m"] = ribbon(name + "_spring", pts, 0.035, nrm, "steel", parent=G["spring"], thick=0.004)
    cyl(name + "_cover", 0.215, 0.07, "xray_dim", along="x", segs=64, parent=root, loc=(0.34, 0, 0))
    torus(name + "_covring", 0.215, 0.006, "amber_soft", along="x", parent=root, loc=(0.375, 0, 0))
    G["glow"]["spring"] = [G["spring_m"]]
    G["glow"]["gear"] = list(G["teeth"]) + [gear.children[0]]
    # webbing leaving the roll straight up
    G["web"] = ribbon(name + "_web", [(0.0, -GR_RW - 0.004, 0.0), (0.0, -GR_RW - 0.004, 0.85)], 0.44, (0, -1, 0), wm, parent=root)
    box(name + "_slot", (0.5, 0.06, 0.04), "dark", bevel=0.01, parent=root, loc=(0, -GR_RW, 0.85))
    G["glow"]["web"] = [G["web"], G["roll"]]
    G["marks"] = [box(name + "_mark", (0.445, 0.004, 0.035), "amber_soft", parent=root) for _ in range(4)]
    G["base_mat"] = {o.name: o.material_slots[0].material for L in G["glow"].values() for o in L}
    return G


def set_giant_retractor(G, spin=0.0, lever=0.0, pend=0.0, glow=(), marks=True):
    """spin: spool angle (deg, positive pays webbing out); lever 0..1 flung out; pend: pendulum swing (deg).
    The pawl rides on the pendulum cap (lifts into the gear teeth as the pendulum swings)."""
    G["spin"].rotation_euler = (R(-spin), 0, 0)
    G["lever"].rotation_euler = (R(-70 * lever), 0, 0)
    G["pend"].rotation_euler = (R(pend), 0, 0)
    G["pawl"].rotation_euler = (R(-min(14.0, abs(pend) * 0.75)), 0, 0)
    for k, L in G["glow"].items():
        for o in L:
            hi = mat("amber_paint") if k == "web" else mat("amber_glow")
            o.material_slots[0].material = hi if k in glow else G["base_mat"][o.name]
    out = GR_RW * R(spin)
    for i, m in enumerate(G["marks"]):
        z = ((i * 0.22 + out) % 0.88) - 0.02
        m.location = (0.0, -GR_RW - 0.008, z)
        m.hide_render = not marks or z < 0.03 or z > 0.8

# ---------------------------------------------------------------- home hallway + smoke alarms (014)

HW_LOC = (-120.0, 0.0, 0.0)        # home hallway set origin (far from the other sets); hallway runs along +Y
HW_W, HW_H = 1.3, 2.44             # hallway width (x -0.65..0.65), ceiling height (8 ft)
HW_ALARMS = ((0.0, 1.6), (0.0, 3.4))   # ceiling smoke alarms (x, y), local
RIVET_POSES.update({
    "ears": {"shoulder_R": (-15, -78, 0), "elbow_R": (0, -118, 0), "shoulder_L": (-15, 78, 0), "elbow_L": (0, 118, 0), "head": (14, 0, 0)},
    "reach": {"shoulder_R": (-172, -6, 0), "elbow_R": (-8, 0, 0), "shoulder_L": (-10, 14, 0), "elbow_L": (-30, 0, 0), "head": (32, 0, 0)},
    "lookup": {"shoulder_R": (-8, -10, 0), "shoulder_L": (-8, 10, 0), "elbow_R": (-15, 0, 0), "elbow_L": (-15, 0, 0), "head": (28, 0, 0)},
    "point_up": {"shoulder_R": (-150, -20, 0), "elbow_R": (-10, 0, 0), "shoulder_L": (-8, 12, 0), "head": (24, 0, 8)},
})


def smoke_mat():
    if "smoke" in _cache and _cache["smoke"].name in bpy.data.materials:
        return _cache["smoke"]
    m, nt, b = _mat("LL_smoke")
    b.inputs["Base Color"].default_value = lin("#8A8F96"); b.inputs["Roughness"].default_value = 0.95
    b.inputs["Alpha"].default_value = 0.22
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    _cache["smoke"] = m
    return m


def build_smoke_alarm(name="alarm", loc=(0, 0, 0), parent=None, font_path=None, ceiling=True):
    """Generic round home smoke alarm (no brand), ~140 mm across. ceiling=True: face points down (-Z), base on the
    ceiling at loc. ceiling=False: face points -Y (for close-ups / hand-held). Vent slots, centre test button, LED.
    Returns dict; use set_smoke_alarm()."""
    A = {}
    root = A["root"] = empty(name, parent=parent, loc=loc, rot=(0, 0, 0) if ceiling else (-90, 0, 0))
    shell = _flatmat("sa_shell", "#EEF0F2", 0.35, coat=0.3)
    A["base"] = cyl(name + "_base", 0.07, 0.012, shell, segs=48, parent=root, loc=(0, 0, -0.006), bevel=0.003)
    A["body"] = cyl(name + "_body", 0.064, 0.026, shell, r2=0.058, segs=48, parent=root, loc=(0, 0, -0.025), bevel=0.004)
    slot = _flatmat("deep_black", "#020203", 0.9)
    for k in range(24):
        a = 2 * math.pi * k / 24
        box(name + "_vent", (0.004, 0.012, 0.014), slot, parent=root,
            loc=(0.0605 * math.cos(a), 0.0605 * math.sin(a), -0.025), rot=(0, 0, a))
    A["face"] = cyl(name + "_face", 0.05, 0.006, shell, segs=48, parent=root, loc=(0, 0, -0.04), bevel=0.002)
    for r in (0.036, 0.044):
        torus(name + "_groove", r, 0.0012, slot, segs=48, rs=6, parent=root, loc=(0, 0, -0.043))
    A["button"] = cyl(name + "_btn", 0.016, 0.006, _flatmat("sa_btn", "#D5D9DE", 0.4), segs=32, parent=root, loc=(0, 0, -0.045), bevel=0.002)
    A["led"] = cyl(name + "_led", 0.0028, 0.003, _flatmat("sa_led_off", "#3A1010", 0.3), segs=12, parent=root, loc=(0.026, 0, -0.044))
    A["door"] = box(name + "_door", (0.035, 0.022, 0.003), shell, parent=root, loc=(-0.03, 0, -0.0425))
    A["battery"] = box(name + "_batt", (0.026, 0.017, 0.045), _flatmat("sa_batt", "#2A2E35", 0.4), bevel=0.002, parent=root,
                       loc=(-0.03, 0.05, -0.08), rot=(R(20), 0, 0))
    A["battery"].hide_render = True
    A["rings"] = [torus(name + "_ring", 0.07, 0.003, "amber_soft", segs=48, rs=6, parent=root, loc=(0, 0, -0.05)) for _ in range(3)]
    return A


def set_smoke_alarm(A, t=0.0, led=0.0, sound=0.0, press=0.0, door_open=False, glow=False):
    """led 0..1 (1 = red, blinking handled by caller); sound 0..1 expanding amber sound rings; press 0..1 test
    button pushed; door_open shows the battery door swung open with the battery hanging out; glow lights the face."""
    A["led"].material_slots[0].material = _flatmat("sa_led_on", "#FF2A1A", 0.3) if led > 0.5 else _cache["sa_led_off"]
    if led > 0.5:
        m = _cache["sa_led_on"]; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Color"].default_value = lin("#FF2A1A"); b.inputs["Emission Strength"].default_value = 25
    A["button"].location = (0, 0, -0.045 + 0.003 * press)
    A["button"].material_slots[0].material = mat("amber_glow") if press > 0.5 else _cache["sa_btn"]
    A["door"].rotation_euler = (R(70) if door_open else 0, 0, 0)
    A["door"].location = (-0.03, 0.011 if door_open else 0, -0.0425 - (0.012 if door_open else 0))
    A["battery"].hide_render = not door_open
    A["face"].material_slots[0].material = mat("amber_soft") if glow else _cache["sa_shell"]
    for k, r in enumerate(A["rings"]):
        u = (t * 1.6 + k / 3.0) % 1.0
        r.hide_render = sound < 0.05
        s = 1.0 + 3.5 * u
        r.scale = (s, s, 1)
        r.location = (0, 0, -0.05 - 0.04 * u)


def build_hallway(font_path=None, loc=HW_LOC):
    """US home upstairs hallway in the evening: wood floor + runner rug, warm gray walls, white trim, bedroom doors,
    wall sconces, framed abstract print, two ceiling smoke alarms, doorway at the far end (y=5) with warm light,
    a step stool. Camera at -Y looking +Y. Returns dict with root, alarms, smoke puffs."""
    H = {}
    root = H["root"] = empty("hallway", loc=loc)
    w2 = HW_W / 2
    wallp = _flatmat("h_wall", "#B9B2A8", 0.75, bump=(30, 0.02))
    ceil = _flatmat("h_ceil", "#EDEBE6", 0.85)
    trim = _flatmat("h_trim", "#F2F1EE", 0.35, coat=0.3)
    wood = _flatmat("h_wood", "#7A5533", 0.4, coat=0.5, bump=(6, 0.03))
    seam = _flatmat("h_seam", "#3E2A18", 0.8)
    rug = _flatmat("h_rug", "#0B2A5C", 0.95, bump=(120, 0.25))
    rugb = _flatmat("h_rugb", "#F59E0B", 0.9, bump=(120, 0.25))
    doorm = _flatmat("h_door", "#E9E7E2", 0.4, coat=0.2)
    box("floor", (HW_W + 2, 9, 0.1), wood, parent=root, loc=(0, 1.5, -0.05))
    for k in range(-6, 7):
        box("seam", (0.003, 9, 0.002), seam, parent=root, loc=(k * 0.13, 1.5, 0.001))
    box("ceiling", (HW_W + 2, 9, 0.1), ceil, parent=root, loc=(0, 1.5, HW_H + 0.05))
    for sx in (-1, 1):
        box("wall", (0.1, 9, HW_H), wallp, parent=root, loc=(sx * (w2 + 0.05), 1.5, HW_H / 2))
        box("base", (0.02, 9, 0.11), trim, parent=root, loc=(sx * (w2 - 0.01), 1.5, 0.055))
        box("crown", (0.03, 9, 0.06), trim, parent=root, loc=(sx * (w2 - 0.015), 1.5, HW_H - 0.03))
    # far end wall with an open doorway (warm room light beyond)
    box("end_l", (0.35, 0.1, HW_H), wallp, parent=root, loc=(-w2 + 0.175, 5.05, HW_H / 2))
    box("end_r", (0.35, 0.1, HW_H), wallp, parent=root, loc=(w2 - 0.175, 5.05, HW_H / 2))
    box("end_t", (HW_W, 0.1, HW_H - 2.05), wallp, parent=root, loc=(0, 5.05, 2.05 + (HW_H - 2.05) / 2))
    for sx in (-1, 1):
        box("jamb", (0.04, 0.14, 2.05), trim, parent=root, loc=(sx * 0.3, 5.0, 1.025))
    box("head", (0.64, 0.14, 0.05), trim, parent=root, loc=(0, 5.0, 2.07))
    box("beyond_floor", (3, 3, 0.1), wood, parent=root, loc=(0, 6.6, -0.05))
    box("beyond_wall", (3, 0.1, HW_H), _flatmat("h_beyond", "#C9A27A", 0.7), parent=root, loc=(0, 7.0, HW_H / 2))
    box("beyond_ceil", (3, 3, 0.1), ceil, parent=root, loc=(0, 6.6, HW_H + 0.05))
    H["glow"] = area("hw_beyond", tuple(Vector(loc) + Vector((0, 6.2, 2.2))), tuple(Vector(loc) + Vector((0, 4.0, 1.0))), 1.2, 160, (1.0, 0.62, 0.32))
    # bedroom doors on the side walls
    for sx, y in ((-1, 1.0), (1, 2.6), (-1, 3.9)):
        x = sx * (w2 - 0.025)
        box("door", (0.04, 0.8, 2.03), doorm, bevel=0.005, parent=root, loc=(x, y, 1.015))
        for dz in (0.5, 1.5):
            box("panel", (0.012, 0.6, 0.7), trim, bevel=0.01, parent=root, loc=(x - sx * 0.022, y, dz + 0.05 if dz > 1 else dz))
        for dy in (-0.43, 0.43):
            box("casing", (0.03, 0.07, 2.1), trim, parent=root, loc=(x - sx * 0.01, y + dy, 1.05))
        box("casing_t", (0.03, 0.93, 0.07), trim, parent=root, loc=(x - sx * 0.01, y, 2.1))
        ball("knob", 0.028, "steel", parent=root, loc=(x - sx * 0.06, y - 0.3, 0.95))
    # runner rug
    box("rug", (0.8, 3.6, 0.01), rug, bevel=0.004, parent=root, loc=(0, 2.0, 0.005))
    for sx in (-1, 1):
        box("rug_band", (0.04, 3.4, 0.012), rugb, parent=root, loc=(sx * 0.33, 2.0, 0.006))
    # sconces (warm) on the walls, framed abstract print
    for sx, y in ((1, 1.2), (-1, 2.9)):
        x = sx * (w2 - 0.04)
        box("sconce_plate", (0.02, 0.1, 0.16), "steel", parent=root, loc=(x, y, 1.75))
        cyl("sconce_shade", 0.07, 0.14, _flatmat("h_shade", "#FFF3DE", 0.6), r2=0.05, parent=root, loc=(x - sx * 0.09, y, 1.8))
        cyl("sconce_bulb", 0.035, 0.08, "white_glow", parent=root, loc=(x - sx * 0.09, y, 1.8))
        l = bpy.data.lights.new("sconce", "POINT"); l.energy = 55; l.color = (1.0, 0.82, 0.6); l.shadow_soft_size = 0.12
        o = link(bpy.data.objects.new("sconce", l)); o.parent = root; o.location = (x - sx * 0.09, y, 1.8)
    pic = empty("print", root, (w2 - 0.012, 1.95, 1.45))
    box("frame", (0.02, 0.62, 0.46), "dark", parent=pic)
    box("mat", (0.022, 0.54, 0.38), trim, parent=pic)
    for dy, dz, w, h, c in ((-0.12, 0.05, 0.2, 0.22, NAVY), (0.08, -0.04, 0.24, 0.16, AMBER), (0.1, 0.1, 0.12, 0.1, CYAN)):
        box("blk", (0.024, w, h), _flatmat("h_blk" + c, c, 0.6), parent=pic, loc=(-0.001, dy, dz))
    # step stool (for pressing the test button)
    H["stool"] = stool = empty("stool", root, (0.0, 1.6 - 0.12, 0))
    box("stool_top", (0.42, 0.3, 0.035), _flatmat("h_stool", "#0B2A5C", 0.45, coat=0.4), bevel=0.008, parent=stool, loc=(0, 0, 0.32))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("stool_leg", (0.03, 0.03, 0.32), "steel", parent=stool, loc=(sx * 0.17, sy * 0.11, 0.16), rot=(sy * R(-6), sx * R(6), 0))
    # ceiling smoke alarms
    H["alarms"] = [build_smoke_alarm("hw_alarm%d" % k, loc=tuple(Vector(loc) + Vector((x, y, HW_H))), font_path=font_path)
                   for k, (x, y) in enumerate(HW_ALARMS)]
    # smoke puffs: they roll from the doorway along the ceiling toward the first alarm
    H["puffs"] = []
    for k in range(26):
        H["puffs"].append(ball("puff", 0.16, smoke_mat(), parent=root))
    return H


def set_hallway_smoke(H, t=0.0, amount=0.0, t0=0.0):
    """amount 0..1; puffs leave the doorway at t0 and drift along the ceiling toward y=1.2, spreading and fading."""
    import random
    for k, p in enumerate(H["puffs"]):
        rnd = random.Random(k * 7 + 3)
        start = t0 + k * 0.22 - 2.0
        u = (t - start) / 5.5
        if amount < 0.02 or u < 0 or u > 1:
            p.hide_render = True; continue
        p.hide_render = False
        y = 5.1 - 3.2 * (1 - (1 - u) ** 1.6)
        x = (rnd.random() - 0.5) * 0.8 * min(1, u * 2)
        z = HW_H - 0.12 - 0.25 * rnd.random() * u - 0.4 * max(0.0, 0.25 - u)
        s = (0.4 + 0.9 * u) * amount * (0.7 + 0.5 * rnd.random())
        p.location = (x, y, z)
        p.scale = (s * 1.3, s * 1.3, s * 0.6)


GS_ION = Vector((-0.25, 0.0, 0.02))     # giant smoke alarm: ionization chamber centre (local)
GS_PHO = Vector((0.25, 0.0, 0.02))      # photoelectric chamber centre (local)
GS_LED = Vector((0.13, -0.02, -0.04))   # LED (local); beam crosses the chamber, missing the sensor
GS_BEAM_END = Vector((0.37, -0.02, 0.10))
GS_SENSOR = Vector((0.27, -0.02, -0.105))
GS_HORN = Vector((0.0, 0.0, 0.37))


def beam(name, start, end, r, material, parent=None):
    """Thin glowing rod from start to end (light beams, scatter rays)."""
    s, e = Vector(start), Vector(end)
    root = empty(name, parent=parent, loc=tuple(s))
    root.rotation_euler = (e - s).to_track_quat("Z", "Y").to_euler()
    cyl(name + "_rod", r, (e - s).length, material, segs=12, parent=root, loc=(0, 0, (e - s).length / 2))
    return root


def build_giant_smoke_alarm(name="gsa", loc=(0, 0, 0), font_path=None):
    """Giant (~9x) see-through home smoke alarm facing -Y (diameter 1.2 m) for the Latch Lab. Inside: ionization
    chamber (cage, two plates, tiny source, moving ions, current meter) on the left, photoelectric chamber (black
    labyrinth fins, LED, light beam, sensor, scatter rays) on the right, piezo horn on top, battery at the bottom,
    circuit board behind. Use set_giant_smoke_alarm()."""
    G = {"glow": {}}
    root = G["root"] = empty(name, loc=loc)
    shell = _flatmat("sa_shell", "#EEF0F2", 0.35, coat=0.3)
    G["shell_mat"] = shell
    board = _flatmat("gf_board", "#0F3A2C", 0.5)
    black = _flatmat("gs_black", "#0A0B0D", 0.85)
    G["back"] = cyl(name + "_back", 0.6, 0.04, shell, segs=96, along="y", parent=root, loc=(0, 0.14, 0), bevel=0.01)
    G["side"] = cyl(name + "_side", 0.6, 0.24, shell, r2=0.58, segs=96, along="y", parent=root, loc=(0, 0.0, 0))
    G["cover"] = cyl(name + "_cover", 0.56, 0.03, shell, segs=96, along="y", parent=root, loc=(0, -0.135, 0), bevel=0.01)
    G["xray_targets"] = [G["side"], G["cover"]]
    G["button"] = cyl(name + "_btn", 0.1, 0.03, _flatmat("sa_btn", "#D5D9DE", 0.4), segs=64, along="y", parent=root, loc=(0, -0.155, -0.36), bevel=0.008)
    G["led"] = cyl(name + "_led", 0.02, 0.02, _flatmat("sa_led_off", "#3A1010", 0.3), segs=24, along="y", parent=root, loc=(0.2, -0.155, -0.36))
    G["vents"] = []
    for k in range(36):
        a = 2 * math.pi * k / 36
        G["vents"].append(box(name + "_vent", (0.03, 0.12, 0.05), _flatmat("deep_black", "#020203", 0.9), parent=root,
                              loc=(0.592 * math.cos(a), -0.01, 0.592 * math.sin(a)), rot=(0, -a, 0)))
    G["inner"] = []
    I = G["inner"]
    I.append(box(name + "_board", (0.95, 0.02, 0.7), board, bevel=0.01, parent=root, loc=(0, 0.11, -0.02)))
    for k, (x, z) in enumerate(((-0.05, -0.2), (0.06, -0.24), (0.0, 0.2), (0.42, -0.2), (-0.42, -0.22))):
        I.append(box(name + "_chip", (0.06, 0.02, 0.05), "dark", parent=root, loc=(x, 0.095, z)))
    # --- ionization chamber
    c = GS_ION
    G["cage"] = cyl(name + "_cage", 0.15, 0.16, mat("xray_dim"), segs=48, along="y", parent=root, loc=tuple(c))
    I.append(G["cage"])
    G["crings"] = [torus(name + "_cring", 0.15, 0.008, "steel", segs=48, rs=8, along="y", parent=root, loc=tuple(c + Vector((0, dy, 0))))
                   for dy in (-0.08, 0.08)]
    I += G["crings"]
    G["plates"] = [box(name + "_plate", (0.014, 0.13, 0.2), _flatmat("gs_plate", "#B8BEC7", 0.25, metal=1.0), bevel=0.003,
                       parent=root, loc=tuple(c + Vector((sx * 0.095, 0, 0)))) for sx in (-1, 1)]
    I += G["plates"]
    G["source"] = cyl(name + "_src", 0.022, 0.012, _flatmat("gs_src", "#C9A24A", 0.3, metal=1.0), segs=24, parent=root, loc=tuple(c + Vector((0, 0, -0.115))))
    G["src_holder"] = cyl(name + "_srch", 0.032, 0.016, "dark", segs=24, parent=root, loc=tuple(c + Vector((0, 0, -0.127))))
    I += [G["source"], G["src_holder"]]
    G["ions"] = [ball(name + "_ion", 0.011, "amber_glow" if k % 2 else "cyan_glow", parent=root) for k in range(18)]
    G["alpha"] = [ball(name + "_alpha", 0.007, "white_glow", parent=root) for k in range(6)]
    G["meter"] = [box(name + "_seg", (0.03, 0.02, 0.022), mat("cyan_glow"), parent=root,
                      loc=tuple(c + Vector((-0.1 + k * 0.04, -0.03, -0.2)))) for k in range(6)]
    I += G["meter"]
    # --- photoelectric chamber: black labyrinth fins around a dark disc
    c = GS_PHO
    I.append(cyl(name + "_pback", 0.155, 0.02, black, segs=48, along="y", parent=root, loc=tuple(c + Vector((0, 0.07, 0)))))
    for k in range(14):
        a = 2 * math.pi * (k + 0.5) / 14
        I.append(box(name + "_fin", (0.012, 0.14, 0.06), black, parent=root,
                     loc=tuple(c + Vector((0.15 * math.cos(a), 0.0, 0.15 * math.sin(a)))), rot=(0, -a + R(55), 0)))
    G["led_in"] = cyl(name + "_ledin", 0.018, 0.04, "dark", segs=20, parent=root, loc=tuple(GS_LED), rot=(0, R(-90 + 30), 0))
    G["sensor"] = box(name + "_sensor", (0.05, 0.05, 0.03), "dark", bevel=0.004, parent=root, loc=tuple(GS_SENSOR))
    G["lens"] = cyl(name + "_lens", 0.016, 0.008, _flatmat("gs_lens", "#1E6E8C", 0.1, coat=1.0), segs=20, parent=root, loc=tuple(GS_SENSOR + Vector((0, 0, 0.018))))
    I += [G["led_in"], G["sensor"], G["lens"]]
    G["beam"] = beam(name + "_beam", GS_LED, GS_BEAM_END, 0.012, "white_glow", parent=root)
    G["scatter_pts"] = [GS_LED.lerp(GS_BEAM_END, f) for f in (0.35, 0.5, 0.65, 0.8)]
    G["scatter"] = [beam(name + "_sc%d" % k, p, GS_SENSOR + Vector((0, 0, 0.02)), 0.005, "white_glow", parent=root) for k, p in enumerate(G["scatter_pts"])]
    soot = _flatmat("gs_soot", "#5A5F66", 0.9)
    G["smoke_ion"] = [ball(name + "_si", 0.017, soot, parent=root) for _ in range(14)]
    G["smoke_pho"] = [ball(name + "_sp", 0.017, soot, parent=root) for _ in range(14)]
    # --- piezo horn + battery
    G["horn"] = cyl(name + "_horn", 0.09, 0.02, _flatmat("gs_brass", "#C8A24E", 0.3, metal=1.0), segs=48, along="y", parent=root, loc=tuple(GS_HORN))
    I.append(G["horn"])
    I.append(cyl(name + "_piezo", 0.055, 0.025, "steel", segs=48, along="y", parent=root, loc=tuple(GS_HORN + Vector((0, -0.005, 0)))))
    G["rings"] = [torus(name + "_snd", 0.1, 0.006, "amber_soft", segs=48, rs=6, along="y", parent=root, loc=tuple(GS_HORN + Vector((0, -0.05, 0)))) for _ in range(3)]
    I.append(box(name + "_batt", (0.24, 0.07, 0.12), _flatmat("sa_batt", "#2A2E35", 0.4), bevel=0.01, parent=root, loc=(0, 0.04, -0.33)))
    I.append(box(name + "_battband", (0.06, 0.072, 0.122), "amber_paint", parent=root, loc=(0.07, 0.04, -0.33)))
    G["glow"] = {"source": [G["source"]], "plates": G["plates"], "sensor": [G["lens"]], "horn": [G["horn"]], "led": [G["led_in"]],
                 "cage": G["crings"]}
    G["base_mats"] = {o.name: o.material_slots[0].material for k in G["glow"] for o in G["glow"][k]}
    return G


def set_giant_smoke_alarm(G, t=0.0, xray=True, ions=0.0, ion_smoke=0.0, current=1.0, beam_on=False, pho_smoke=0.0,
                          scatter=0.0, sound=0.0, alpha=0.0, glow=(), press=0.0, led=False):
    """ions 0..1 visible ion flow; ion_smoke / pho_smoke 0..1 soot particles in each chamber; current 0..1 meter;
    beam_on LED + beam; scatter 0..1 scatter rays to the sensor; sound 0..1 horn rings; alpha 0..1 alpha sparks
    from the source; glow: subset of source, plates, sensor, horn, led, cage."""
    import random
    for o in G["xray_targets"]:
        o.material_slots[0].material = mat("xray") if xray else G["shell_mat"]
    for o in G["vents"]:
        o.hide_render = xray
    for o in G["inner"]:
        o.hide_render = not xray
    for k, objs in G["glow"].items():
        for o in objs:
            o.material_slots[0].material = mat("amber_glow") if k in glow else G["base_mats"][o.name]
    if xray and beam_on:
        G["led_in"].material_slots[0].material = mat("white_glow")
    G["button"].location = (0, -0.155 + 0.015 * press, -0.36)
    G["button"].material_slots[0].material = mat("amber_glow") if press > 0.5 else _cache["sa_btn"]
    G["led"].material_slots[0].material = _flatmat("sa_led_on", "#FF2A1A", 0.3) if led else _cache["sa_led_off"]
    if led:
        b = next(n for n in _cache["sa_led_on"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Color"].default_value = lin("#FF2A1A"); b.inputs["Emission Strength"].default_value = 25
    c = GS_ION
    nvis = round(len(G["ions"]) * max(0.0, min(1.0, ions)) * (1.0 - 0.85 * min(1.0, ion_smoke)))
    for k, o in enumerate(G["ions"]):
        rnd = random.Random(k * 13 + 1)
        sp = 0.6 + 0.6 * rnd.random()
        u = (t * sp * (1.0 - 0.8 * min(1.0, ion_smoke)) + rnd.random()) % 1.0
        dirn = 1 if k % 2 else -1
        x = (-0.075 + 0.15 * u) * dirn
        o.location = tuple(c + Vector((x, (rnd.random() - 0.5) * 0.08, (rnd.random() - 0.5) * 0.17)))
        o.hide_render = not (xray and k < nvis)
    for k, o in enumerate(G["alpha"]):
        rnd = random.Random(k * 5 + 2)
        u = (t * 1.3 + k / 6.0) % 1.0
        a = R(40 + 100 * rnd.random())
        o.location = tuple(c + Vector((0.12 * u * math.cos(a), (rnd.random() - 0.5) * 0.05, -0.105 + 0.16 * u * math.sin(a))))
        o.hide_render = not (xray and alpha > 0.05)
    lvl = round(6 * max(0.0, min(1.0, current)))
    for k, o in enumerate(G["meter"]):
        o.material_slots[0].material = mat("cyan_glow") if k < lvl else mat("dark")
    for key, cc, n in (("smoke_ion", GS_ION, ion_smoke), ("smoke_pho", GS_PHO, pho_smoke)):
        for k, o in enumerate(G[key]):
            rnd = random.Random(k * 31 + (0 if key == "smoke_ion" else 99))
            vis_ = xray and k < round(len(G[key]) * min(1.0, n))
            o.hide_render = not vis_
            if vis_:
                ph = rnd.random() * 6.28
                o.location = tuple(cc + Vector((0.11 * math.sin(t * 0.7 + ph) * rnd.random(), (rnd.random() - 0.5) * 0.08,
                                                0.11 - 0.2 * ((t * 0.12 + rnd.random()) % 1.0))))
    # put a few photo-chamber soot particles on the beam where the scatter rays start
    if scatter > 0.02:
        for o, p in zip(G["smoke_pho"], G["scatter_pts"]):
            o.location = tuple(p); o.hide_render = not xray
    show(G["beam"], xray and beam_on)
    for k, s in enumerate(G["scatter"]):
        show(s, xray and beam_on and scatter > (k + 0.5) / len(G["scatter"]))
    for k, r in enumerate(G["rings"]):
        u = (t * 1.6 + k / 3.0) % 1.0
        r.hide_render = sound < 0.05
        s = 1.0 + 1.4 * u
        r.scale = (s, 1, s)
        r.location = tuple(GS_HORN + Vector((0, -0.06 - 0.12 * u, 0)))

# ---------------------------------------------------------------- railroad grade crossing + track circuit (015)

RX_LOC = (200.0, 0.0, 0.0)         # grade crossing set origin; track along X (rails at y=+-0.72), road along Y
RX_RAIL_Z = 0.17                   # top of rail (local); trains sit RX_RAIL_Z - 0.02 higher than build_locomotive's base
RX_GATE = (4.3, -4.0)              # right-side signal mast for traffic driving +Y (lane x=+1.75), gate arm points -X


def red_mat(on=True):
    k = "rx_red_on" if on else "rx_red_off"
    if k in _cache and _cache[k].name in bpy.data.materials:
        return _cache[k]
    m, nt, b = _mat("LL_" + k)
    b.inputs["Base Color"].default_value = lin("#E01A12" if on else "#3A0A08"); b.inputs["Roughness"].default_value = 0.2
    b.inputs["Coat Weight"].default_value = 1.0
    if on:
        b.inputs["Emission Color"].default_value = lin("#FF2A14"); b.inputs["Emission Strength"].default_value = 14
    _cache[k] = m
    return m


def build_crossing_signal(name, loc, rot_z=0.0, parent=None, font_path=None, arm_len=4.0):
    """Generic US flashing-light signal with gate (no brand): mast, crossbuck (RAILROAD / CROSSING), two red lamp units
    facing local -Y, bell, gate mechanism box and a red/white striped gate arm pointing local -X when down.
    Returns dict: root, gate (pivot empty, rotate with set_crossing_signal), lamps [(on_obj, ...)], arm_lamps, brake."""
    Sg = {"lamps": [], "arm_lamps": []}
    root = Sg["root"] = empty(name, parent, loc, (0, 0, rot_z))
    blk = _flatmat("rx_black", "#0B0C0E", 0.55)
    wht = _flatmat("rx_white", "#EDEEEA", 0.45)
    cyl(name + "_base", 0.32, 0.25, "concrete", segs=24, parent=root, loc=(0, 0, 0.12))
    cyl(name + "_mast", 0.075, 4.6, "steel", segs=20, parent=root, loc=(0, 0, 2.5))
    cyl(name + "_bell", 0.16, 0.14, blk, r2=0.05, segs=24, parent=root, loc=(0, 0, 4.86))
    # crossbuck
    cb = empty(name + "_cb", root, (0, -0.1, 4.25))
    for k, (ang, word) in enumerate(((45, "RAILROAD"), (-45, "CROSSING"))):
        bl = empty(name + "_blade", cb, (0, -0.02 * k, 0), (0, ang, 0))
        box(name + "_bladebox", (1.22, 0.025, 0.23), wht, parent=bl)
        t = text(name + "_cbt", word, 0.15, blk, font_path, extrude=0.002, parent=bl, loc=(0, -0.016, 0), rot=(R(90), 0, 0))
    # crossarm + two lamp units facing -Y
    box(name + "_xarm", (1.25, 0.08, 0.08), "steel", parent=root, loc=(0, -0.12, 3.15))
    for sx in (-1, 1):
        u = empty(name + "_lamp", root, (sx * 0.5, -0.2, 3.15))
        cyl(name + "_back", 0.3, 0.03, blk, segs=40, along="y", parent=u)
        cyl(name + "_lens_off", 0.15, 0.06, red_mat(False), segs=32, along="y", parent=u, loc=(0, -0.03, 0))
        on_o = cyl(name + "_lens_on", 0.152, 0.065, red_mat(True), segs=32, along="y", parent=u, loc=(0, -0.035, 0))
        hood = lathe(name + "_hood", [(0.17, 0.0), (0.185, 0.0), (0.185, 0.22), (0.17, 0.22)], blk, a0=-10, sweep=200, steps=24,
                     parent=u, loc=(0, -0.05, 0), rot=(R(90), 0, 0))
        Sg["lamps"].append(on_o)
    # gate mechanism + arm
    box(name + "_mech", (0.42, 0.34, 0.75), _flatmat("rx_mech", "#C9CDD2", 0.5, metal=0.3), bevel=0.03, parent=root, loc=(0, -0.26, 1.05))
    Sg["brake"] = box(name + "_brake", (0.12, 0.02, 0.12), "amber_glow", parent=root, loc=(0.12, -0.44, 1.25))
    g = Sg["gate"] = empty(name + "_gate", root, (0, -0.48, 1.0))
    cyl(name + "_hub", 0.1, 0.1, "dark", along="y", parent=g)
    n = int(arm_len / 0.41)
    for i in range(n):
        x = -0.25 - 0.41 * i - 0.2
        box(name + "_stripe", (0.41, 0.07, 0.11), red_mat(False) if False else (_flatmat("rx_arm_red", "#C21810", 0.4, coat=0.6) if i % 2 == 0 else wht),
            parent=g, loc=(x, -0.05, 0))
    for k, x in enumerate((-1.3, -2.6, -arm_len + 0.05) if arm_len > 2.8 else ()):
        cyl(name + "_alamp_off", 0.05, 0.05, red_mat(False), segs=20, along="y", parent=g, loc=(x, -0.11, 0.08))
        Sg["arm_lamps"].append(cyl(name + "_alamp_on", 0.052, 0.055, red_mat(True), segs=20, along="y", parent=g, loc=(x, -0.115, 0.08)))
    if arm_len <= 0:
        return Sg
    box(name + "_cw_bar", (0.9, 0.05, 0.06), "dark", parent=g, loc=(0.45, -0.05, 0))
    box(name + "_cw", (0.3, 0.12, 0.3), "dark", bevel=0.02, parent=g, loc=(0.75, -0.05, 0))
    return Sg


def set_crossing_signal(Sg, t, flash=False, down=0.0, brake=None, phase=0.0):
    """flash: alternate the two lamps (~45 flashes/min each); down 0..1 (arm up -> horizontal); brake glow on/off."""
    on = int((t + phase) * 0.8 * 2) % 2  # each lamp ~48 flashes per minute, alternating
    for k, o in enumerate(Sg["lamps"]):
        o.hide_render = not (flash and k == on)
    for k, o in enumerate(Sg["arm_lamps"]):
        o.hide_render = not (flash and (k == 2 or k == on))
    Sg["gate"].rotation_euler = (0, R(88 * (1 - max(0.0, min(1.0, down)))), 0)
    if brake is not None:
        Sg["brake"].hide_render = not brake


def build_bungalow(name, loc, rot_z=0.0, parent=None, font_path=None):
    """Trackside signal house (relay/battery hut), door open on local -Y: relay shelf and a backup battery rack inside.
    Returns dict: root, batt_glow (list), relays."""
    B = {"batt_glow": []}
    root = B["root"] = empty(name, parent, loc, (0, 0, rot_z))
    sh = _flatmat("rx_hut", "#AEB3B8", 0.45, metal=0.5, bump=(30, 0.1))
    w, d, h = 2.4, 1.8, 2.4
    box(name + "_pad", (w + 0.4, d + 0.4, 0.15), "concrete", parent=root, loc=(0, 0, 0.075))
    box(name + "_backw", (w, 0.05, h), sh, parent=root, loc=(0, d / 2, 0.15 + h / 2))
    for sx in (-1, 1):
        box(name + "_side", (0.05, d, h), sh, parent=root, loc=(sx * w / 2, 0, 0.15 + h / 2))
        box(name + "_front", (w / 2 - 0.5, 0.05, h), sh, parent=root, loc=(sx * (w / 2 - (w / 2 - 0.5) / 2), -d / 2, 0.15 + h / 2))
    box(name + "_lintel", (1.0, 0.05, 0.35), sh, parent=root, loc=(0, -d / 2, 0.15 + h - 0.175))
    box(name + "_roof", (w + 0.3, d + 0.3, 0.08), sh, parent=root, loc=(0, 0, 0.15 + h + 0.04), rot=(R(3), 0, 0))
    box(name + "_floor", (w, d, 0.04), "plate", parent=root, loc=(0, 0, 0.17))
    hinge = empty(name + "_hinge", root, (0.5, -d / 2, 0.15))
    box(name + "_door", (1.0, 0.04, h - 0.35), sh, parent=hinge, loc=(0.0, -0.5, (h - 0.35) / 2), rot=(0, 0, R(90)))
    area(name + "_lamp", (0, -0.2, 0.15 + h - 0.15), (0, 0.3, 0.8), 0.9, 140, (1.0, 0.95, 0.85))
    # battery rack (bottom) and relay shelf (top) against the back wall
    box(name + "_rack", (1.8, 0.45, 0.06), "dark", parent=root, loc=(0, d / 2 - 0.3, 0.55))
    box(name + "_rack2", (1.8, 0.45, 0.06), "dark", parent=root, loc=(0, d / 2 - 0.3, 1.05))
    for z in (0.58, 1.08):
        for i in range(6):
            x = -0.75 + i * 0.3
            box(name + "_cell", (0.24, 0.3, 0.32), _flatmat("rx_cell", "#1D232B", 0.5), bevel=0.01, parent=root, loc=(x, d / 2 - 0.3, z + 0.19))
            for sx in (-1, 1):
                B["batt_glow"].append(cyl(name + "_term", 0.025, 0.04, "amber_glow", segs=12, parent=root, loc=(x + sx * 0.06, d / 2 - 0.38, z + 0.37)))
    box(name + "_shelf", (1.8, 0.35, 0.04), "steel", parent=root, loc=(0, d / 2 - 0.25, 1.75))
    for i in range(7):
        box(name + "_relay", (0.18, 0.25, 0.3), _flatmat("rx_relay", "#D8DADC", 0.2, coat=1.0), parent=root, loc=(-0.75 + i * 0.25, d / 2 - 0.25, 1.92))
    return B


def build_boxcar(loc, rot_z=0.0, parent=None, paint="#6B2E22"):
    """Generic freight boxcar, long axis local Y (14 m), trucks on rails x=+-0.72 (local), wheels like the locomotive."""
    root = empty("boxcar", parent, loc, (0, 0, rot_z))
    pm = _flatmat("car_" + paint.strip("#"), paint, 0.6, bump=(40, 0.2))
    box("bc_body", (3.0, 14.0, 3.4), pm, bevel=0.04, parent=root, loc=(0, 0, 2.95))
    box("bc_frame", (2.9, 14.2, 0.3), "dark", parent=root, loc=(0, 0, 1.1))
    for sx in (-1, 1):
        box("bc_door", (0.04, 2.6, 2.8), _flatmat("car_door", "#5A271D", 0.6), parent=root, loc=(sx * 1.52, 0, 2.7))
        for y in range(-6, 7, 1):
            box("bc_rib", (0.03, 0.06, 3.3), pm, parent=root, loc=(sx * 1.515, y * 1.0 + 0.5, 2.95))
    wheels = []
    for by in (-5.0, 5.0):
        for sx in (-1, 1):
            box("bc_side", (0.12, 2.6, 0.25), "dark", parent=root, loc=(sx * 0.95, by, 0.6))
        for dy in (-0.85, 0.85):
            for sx in (-1, 1):
                w = empty("bc_wheel", root, (sx * 0.72, by + dy, 0.45))
                cyl("bc_w", 0.43, 0.14, "steel", along="x", segs=40, parent=w, bevel=0.01)
                box("bc_spoke", (0.16, 0.07, 0.6), "dark", parent=w)
                wheels.append(w)
            cyl("bc_axle", 0.07, 1.44, "dark", along="x", parent=root, loc=(0, by + dy, 0.45))
    return root, wheels


def build_grade_crossing(font_path=None, loc=RX_LOC):
    """Rural US highway-rail grade crossing: single track along X, two-lane road along Y, gravel ballast, crossing panels,
    stop lines, grass, trees; two flashing-light signals with gates (traffic both ways) and a signal bungalow.
    Rail glow overlays (P['rail_glow']) light the rails cyan for the 'the rails tell it' shots. Returns parts dict."""
    P = {}
    root = P["root"] = empty("crossing", loc=loc)
    M = _road_mats()
    grass = _flatmat("rx_grass", "#5C6B36", 0.95, bump=(110, 0.5))
    asph = _flatmat("sb_asph", "#2B2D31", 0.85, bump=(60, 0.2))
    box("rx_ground", (300, 300, 0.1), grass, parent=root, loc=(0, 0, -0.08))
    box("rx_road", (7.2, 300, 0.04), asph, parent=root, loc=(0, 0, 0.0))
    for sx in (-1, 1):
        box("rx_edge", (0.12, 300, 0.005), M["paint_w"], parent=root, loc=(sx * 3.3, 0, 0.022))
        box("rx_shoulder", (1.6, 300, 0.03), M["gravel"], parent=root, loc=(sx * 4.4, 0, -0.01))
        box("rx_stop", (3.3, 0.45, 0.005), M["paint_w"], parent=root, loc=(sx * 1.7, -sx * 6.0, 0.022))
    for k in range(-40, 41):
        if abs(k) > 1:
            box("rx_center", (0.12, 3.0, 0.005), M["paint_y"], parent=root, loc=(0, k * 6.0, 0.022))
    box("rx_ballast", (300, 3.4, 0.22), M["gravel"], parent=root, loc=(0, 0, 0.0))
    ties = _flatmat("rx_tie", "#3A3026", 0.9, bump=(40, 0.6))
    for i in range(-250, 251):
        x = i * 0.6
        if abs(x) < 4.2:
            continue
        box("rx_tie", (0.22, 2.6, 0.12), ties, parent=root, loc=(x, 0, 0.12))
    box("rx_panel", (8.4, 2.9, 0.16), "concrete", parent=root, loc=(0, 0, 0.09))
    P["rails"], P["rail_glow"] = [], []
    for sy in (-1, 1):
        P["rails"].append(box("rx_rail", (300, 0.07, 0.15), "steel", bevel=0.01, parent=root, loc=(0, sy * 0.72, RX_RAIL_Z - 0.075)))
        g = box("rx_rail_glow", (300, 0.075, 0.03), "cyan_glow", parent=root, loc=(0, sy * 0.72, RX_RAIL_Z - 0.01))
        g.hide_render = True; P["rail_glow"].append(g)
    P["sig_r"] = build_crossing_signal("sigR", (RX_GATE[0], RX_GATE[1], 0.0), 0.0, root, font_path, arm_len=3.9)
    P["sig_l"] = build_crossing_signal("sigL", (-RX_GATE[0], -RX_GATE[1], 0.0), 180.0, root, font_path, arm_len=3.9)
    P["hut"] = build_bungalow("hut", (9.0, -5.2, 0.0), 0.0, root, font_path)
    for (x, y, h) in [(-14, -12, 7), (-22, -18, 9), (16, -16, 8), (24, -10, 6.5), (-18, 14, 8), (14, 18, 9), (30, 20, 7),
                      (-30, 22, 8.5), (-40, -30, 9), (38, -28, 8), (8, 40, 9), (-10, 45, 7), (45, 6, 8), (-46, -4, 8)]:
        build_tree((x, y, 0.0), h=h, parent=root)
    return P


TC_LOC = (0.25, 0.7, 0.0)          # Latch Lab track-circuit model base (world); rails along X at z=TC_Z, y=+-TC_G
TC_Z, TC_G, TC_L = 1.02, 0.26, 1.35  # rail-top height, half gauge, rail half length


def build_track_circuit(font_path=None, loc=TC_LOC):
    """Giant tabletop track-circuit model for the Latch Lab: two steel rails on ties, a battery at the left end
    (wired to both rails), a gravity relay at the right end (coil hanging from a bracket, armature that drops),
    a mini flashing-light signal wired to the relay's back contact, a rolling wheelset, current particles, a rail
    break and a battery 'power' glow. Use set_track_circuit()."""
    T = {}
    o = Vector(loc)
    root = T["root"] = empty("tc", loc=loc)
    box("tc_plinth", (3.9, 1.3, TC_Z - 0.2), "navy", bevel=0.03, parent=root, loc=(0, 0, (TC_Z - 0.2) / 2))
    box("tc_top", (3.95, 1.35, 0.04), "steel", bevel=0.01, parent=root, loc=(0, 0, TC_Z - 0.18))
    box("tc_ballast", (2 * TC_L + 0.2, 0.9, 0.06), _road_mats()["gravel"], parent=root, loc=(0, 0, TC_Z - 0.13))
    ties = _flatmat("rx_tie", "#3A3026", 0.9, bump=(40, 0.6))
    for i in range(-11, 12):
        box("tc_tie", (0.07, 0.78, 0.04), ties, parent=root, loc=(i * 0.12, 0, TC_Z - 0.08))
    T["rail"] = {}
    for sy, k in ((-1, "A"), (1, "B")):
        T["rail"][k] = box("tc_rail" + k, (2 * TC_L, 0.035, 0.06), "steel", bevel=0.005, parent=root, loc=(0, sy * TC_G, TC_Z - 0.03))
    # rail break piece on rail A (hidden until used): a dark gap + sparks
    T["break"] = empty("tc_break", root, (-0.55, -TC_G, TC_Z - 0.03))
    box("tc_gap", (0.035, 0.04, 0.065), _flatmat("deep_black", "#020203", 0.9), parent=T["break"])
    for k in range(5):
        a = k * 1.2
        box("tc_spark", (0.012, 0.012, 0.05), "amber_glow", parent=T["break"], loc=(0.02 * math.cos(a), 0.03 * math.sin(a) - 0.03, 0.05 + 0.02 * k),
            rot=(R(20 * k), R(35 * k), 0))
    # battery (left end)
    bx = -TC_L - 0.32
    T["batt"] = empty("tc_batt", root, (bx, 0, TC_Z - 0.16))
    box("tc_batt_box", (0.32, 0.46, 0.3), "dark", bevel=0.02, parent=T["batt"], loc=(0, 0, 0.15))
    box("tc_batt_band", (0.325, 0.465, 0.06), "amber_paint", parent=T["batt"], loc=(0, 0, 0.22))
    T["batt_glow"] = [cyl("tc_term", 0.03, 0.05, "amber_glow", segs=16, parent=T["batt"], loc=(0.0, sy * 0.13, 0.32)) for sy in (-1, 1)]
    text("tc_plus", "+", 0.09, "white", font_path, extrude=0.003, parent=T["batt"], loc=(0.0, -0.13, 0.36), rot=(0, 0, 0))
    # relay (right end): bracket, coil hanging down, armature below that is pulled up (energized) or drops
    rx = TC_L + 0.36
    T["relay"] = rl = empty("tc_relay", root, (rx, 0, TC_Z - 0.16))
    box("tc_rbase", (0.4, 0.5, 0.04), "dark", parent=rl, loc=(0, 0, 0.02))
    box("tc_rpost", (0.05, 0.05, 0.62), "dark", parent=rl, loc=(0.16, 0, 0.33))
    box("tc_rarm", (0.32, 0.06, 0.04), "dark", parent=rl, loc=(0.02, 0, 0.62))
    T["coil"] = cyl("tc_coil", 0.075, 0.16, _flatmat("copper", "#B8692E", 0.3, metal=1.0), segs=32, parent=rl, loc=(-0.04, 0, 0.52))
    T["coil_glow"] = cyl("tc_coil_glow", 0.079, 0.12, "cyan_glow", segs=32, parent=rl, loc=(-0.04, 0, 0.52))
    cyl("tc_core", 0.03, 0.03, "steel", segs=16, parent=rl, loc=(-0.04, 0, 0.43))
    T["arm"] = empty("tc_armature", rl, (0.13, 0, 0.41))
    box("tc_arm_bar", (0.26, 0.09, 0.025), "steel", parent=T["arm"], loc=(-0.14, 0, 0))
    box("tc_arm_tip", (0.03, 0.05, 0.05), "amber_paint", parent=T["arm"], loc=(-0.27, 0, -0.03))
    box("tc_front_c", (0.04, 0.04, 0.02), "steel", parent=rl, loc=(-0.15, 0.06, 0.45))
    box("tc_back_c", (0.06, 0.06, 0.02), "steel", parent=rl, loc=(-0.15, 0, 0.27))
    box("tc_back_post", (0.03, 0.03, 0.25), "dark", parent=rl, loc=(-0.15, 0, 0.145))
    # mini flashing-light signal (behind the relay)
    T["sig"] = build_crossing_signal("tcsig", (rx + 0.05, 0.42, TC_Z - 0.16), 0.0, root, font_path, arm_len=0.0)
    T["sig"]["root"].scale = (0.22, 0.22, 0.22)
    # wires: battery -> left rail ends; right rail ends -> coil
    W_ = _flatmat("rx_wire", "#14161A", 0.5)
    def wire(name, pts):
        for a, b in zip(pts[:-1], pts[1:]):
            beam(name, a, b, 0.008, W_, parent=root)
    wire("tc_wA", [(bx, -0.13, TC_Z + 0.17), (bx, -TC_G, TC_Z + 0.17), (-TC_L + 0.03, -TC_G, TC_Z + 0.17), (-TC_L + 0.03, -TC_G, TC_Z)])
    wire("tc_wB", [(bx, 0.13, TC_Z + 0.17), (bx, TC_G, TC_Z + 0.17), (-TC_L + 0.03, TC_G, TC_Z + 0.17), (-TC_L + 0.03, TC_G, TC_Z)])
    wire("tc_wC", [(TC_L - 0.03, -TC_G, TC_Z), (TC_L - 0.03, -TC_G, TC_Z + 0.36), (rx - 0.04, -TC_G, TC_Z + 0.36), (rx - 0.04, -0.07, TC_Z + 0.36)])
    wire("tc_wD", [(TC_L - 0.03, TC_G, TC_Z), (TC_L - 0.03, TC_G, TC_Z + 0.36), (rx - 0.04, TC_G, TC_Z + 0.36), (rx - 0.04, 0.07, TC_Z + 0.36)])
    # wheelset (axle along Y) and a small car body
    T["ws"] = ws = empty("tc_ws", root, (0, 0, TC_Z + 0.085))
    cyl("tc_axle", 0.022, 2 * TC_G + 0.1, "steel", along="y", parent=ws)
    T["axle_glow"] = cyl("tc_axle_glow", 0.026, 2 * TC_G - 0.02, "amber_glow", along="y", parent=ws)
    T["wheels"] = []
    for sy in (-1, 1):
        w = empty("tc_wheel", ws, (0, sy * TC_G, 0))
        cyl("tc_wheel_t", 0.085, 0.035, "steel", along="y", segs=40, parent=w, bevel=0.004)
        cyl("tc_flange", 0.1, 0.012, "steel", along="y", segs=40, parent=w, loc=(0, -sy * 0.022, 0))
        box("tc_wspoke", (0.1, 0.04, 0.02), "dark", parent=w, loc=(0, sy * 0.02, 0))
        T["wheels"].append(w)
    box("tc_truck", (0.32, 2 * TC_G + 0.12, 0.05), "dark", parent=ws, loc=(0, 0, 0.11))
    box("tc_body", (0.42, 2 * TC_G + 0.12, 0.15), "navy", bevel=0.02, parent=ws, loc=(0, 0, 0.21))
    box("tc_stripe", (0.425, 2 * TC_G + 0.125, 0.03), "amber_paint", parent=ws, loc=(0, 0, 0.17))
    # current particles
    T["dots"] = [ball("tc_dot", 0.022, "cyan_glow", parent=root) for _ in range(46)]
    T["bx"], T["rx"] = bx, rx
    return T


def _tc_path(T, axle_x=None, cut=False):
    """Current loop (local points). Without a train: battery -> rail A -> relay coil -> rail B -> battery.
    With the axle at axle_x: battery -> rail A to axle -> across the axle -> rail B back -> battery (relay bypassed)."""
    bx, rx = T["bx"], T["rx"]
    z1, z0 = TC_Z + 0.17, TC_Z + 0.005
    a0 = [(bx, -0.13, z1), (bx, -TC_G, z1), (-TC_L + 0.03, -TC_G, z1), (-TC_L + 0.03, -TC_G, z0)]
    b0 = [(-TC_L + 0.03, TC_G, z0), (-TC_L + 0.03, TC_G, z1), (bx, TC_G, z1), (bx, 0.13, z1)]
    if axle_x is not None:
        return a0 + [(axle_x, -TC_G, z0), (axle_x, TC_G, z0)] + b0
    zc = TC_Z + 0.36
    return a0 + [(TC_L - 0.03, -TC_G, z0), (TC_L - 0.03, -TC_G, zc), (rx - 0.04, -TC_G, zc), (rx - 0.04, 0, zc),
                 (rx - 0.04, TC_G, zc), (TC_L - 0.03, TC_G, zc), (TC_L - 0.03, TC_G, z0)] + b0


def set_track_circuit(T, t, current=1.0, axle_x=None, ws_x=None, relay_up=1.0, flash=False, batt=True, broken=False,
                      glow=(), speed=0.5):
    """current 0..1 shows the moving particles (fraction visible); axle_x: train shunt position (None = clear track);
    ws_x: wheelset position (None = hidden off the left end); relay_up 1 = armature held up, 0 = dropped;
    glow: ('axle', 'coil', 'batt')."""
    pts = [Vector(p) for p in _tc_path(T, axle_x)]
    segs = [(a, b, (b - a).length) for a, b in zip(pts[:-1], pts[1:])]
    L = sum(s[2] for s in segs)
    n = len(T["dots"])
    for i, d in enumerate(T["dots"]):
        vis = current > 0 and (i / n) < current
        d.hide_render = not vis
        if not vis:
            continue
        s = ((i / n) * L + t * speed) % L
        for a, b, l in segs:
            if s <= l:
                p = a.lerp(b, s / max(l, 1e-6)); break
            s -= l
        d.location = p
    show(T["ws"], ws_x is not None)
    if ws_x is not None:
        T["ws"].location = (ws_x, 0, TC_Z + 0.085)
        for w in T["wheels"]:
            w.rotation_euler = (0, -ws_x / 0.085, 0)
    T["axle_glow"].hide_render = not ("axle" in glow and ws_x is not None)
    T["coil_glow"].hide_render = not (relay_up > 0.5 and current > 0 and axle_x is None)
    T["arm"].rotation_euler = (0, R(-28 * (1 - relay_up)), 0)
    for g in T["batt_glow"]:
        g.hide_render = not batt
    show(T["break"], broken)
    set_crossing_signal(T["sig"], t, flash=flash, down=1.0)

# ---------------------------------------------------------------- office break room + microwave (016)

BR_LOC = (240.0, 0.0, 0.0)         # office break room set origin; back wall at local y = 1.0, counter top BR_Z
BR_Z = 0.91
BR_MW = (0.05, 0.64, BR_Z)         # countertop microwave base centre (local)
MW_W, MW_D, MW_H = 0.52, 0.40, 0.30   # microwave body (scale 1); cavity on the left, control strip on the right
MW_DW = 0.375                      # door width (hinge on the left edge)
GM_W, GM_D, GM_H = 1.6, 1.0, 0.95  # giant lab microwave (cutaway), cavity x -0.8..0.3, control section 0.3..0.8
GM_LOC = (-1.35, 0.95, 0.55)       # giant microwave base centre (world, Latch Lab), on a stand
MP_LOC = (1.55, 0.85, 1.25)        # giant door-screen panel centre (world, Latch Lab), panel in the local XZ plane
MP_PW, MP_PH, MP_HOLE = 1.1, 0.9, 0.075   # panel size and hole size


def glow_mat(kind, color, strength):
    if kind in _cache and _cache[kind].name in bpy.data.materials:
        return _cache[kind]
    m, nt, b = _mat("LL_" + kind)
    b.inputs["Base Color"].default_value = lin(color); b.inputs["Emission Color"].default_value = lin(color)
    b.inputs["Emission Strength"].default_value = strength
    _cache[kind] = m
    return m


def mesh_door_mat(kind="mw_mesh", density=180.0, r=0.36, metal="#0A0C10"):
    """Perforated metal door screen: round holes on a square grid in the object's local XZ plane (holes are
    see-through, the sheet is dark metal). density = holes per metre."""
    if kind in _cache and _cache[kind].name in bpy.data.materials:
        return _cache[kind]
    m, nt, b = _mat("LL_" + kind)
    b.inputs["Base Color"].default_value = lin(metal); b.inputs["Metallic"].default_value = 0.8
    b.inputs["Roughness"].default_value = 0.4
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])

    def M(op, a, b_=None, v=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        nt.links.new(a, n.inputs[0])
        if b_ is not None:
            nt.links.new(b_, n.inputs[1])
        elif v is not None:
            n.inputs[1].default_value = v
        return n.outputs[0]
    sq = []
    for ax in ("X", "Z"):
        f = M("FRACT", M("MULTIPLY", sep.outputs[ax], v=density))
        d = M("SUBTRACT", f, v=0.5)
        sq.append(M("MULTIPLY", d, d))
    hole = M("LESS_THAN", M("ADD", sq[0], sq[1]), v=r * r)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.82, 0.86, 0.9, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(hole, mx.inputs["Fac"]); nt.links.new(b.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    _cache[kind] = m
    return m


def _popcorn(name, parent, center, radius, n, z0, seed=7):
    import random
    rnd = random.Random(seed)
    pc = _flatmat("popcorn", "#F4E7C1", 0.7, bump=(120, 0.3))
    out = []
    for k in range(n):
        a = rnd.uniform(0, 2 * math.pi); rr = radius * math.sqrt(rnd.uniform(0, 1))
        z = z0 + rnd.uniform(0, radius * 0.5) * (1 - rr / radius) + rnd.uniform(0, 0.01)
        s = rnd.uniform(0.8, 1.25)
        out.append(ball(name, 0.011 * s, pc, scale=(1.0, 0.85, 0.9), parent=parent,
                        loc=(center[0] + rr * math.cos(a), center[1] + rr * math.sin(a), z)))
    return out


def build_microwave(name="mw", parent=None, loc=(0, 0, 0), rot_z=0.0):
    """Generic countertop microwave (no brand), viewer at -Y. Body MW_W x MW_D x MW_H, cavity on the left, control
    strip on the right, door hinged on the left edge with a see-through perforated screen. Inside: glass turntable,
    bowl of popcorn, waveguide cover, lamp. Returns dict (root, door pivot, lamp, popcorn, plate...)."""
    M = {}
    root = M["root"] = empty(name, parent=parent, loc=loc, rot=(0, 0, rot_z))
    shell = _flatmat("mw_shell", "#2A2E35", 0.3, metal=0.6, coat=0.4)
    cavm = _flatmat("mw_cavity", "#C9CDD2", 0.45, metal=0.3)
    gloss = _flatmat("mw_gloss", "#06080B", 0.08, coat=1.0)
    W_, D_, H_ = MW_W, MW_D, MW_H
    fy = -D_ / 2
    cx0, cx1 = -W_ / 2 + 0.025, -W_ / 2 + 0.025 + 0.33          # cavity x range
    # outer shell (open front over the cavity)
    box(name + "_top", (W_, D_, 0.012), shell, bevel=0.004, parent=root, loc=(0, 0, H_ - 0.006))
    box(name + "_bot", (W_, D_, 0.012), shell, parent=root, loc=(0, 0, 0.012))
    box(name + "_back", (W_, 0.012, H_), shell, parent=root, loc=(0, D_ / 2 - 0.006, H_ / 2))
    box(name + "_left", (0.012, D_, H_), shell, bevel=0.003, parent=root, loc=(-W_ / 2 + 0.006, 0, H_ / 2))
    box(name + "_right", (0.012, D_, H_), shell, bevel=0.003, parent=root, loc=(W_ / 2 - 0.006, 0, H_ / 2))
    for k in range(4):
        cyl(name + "_foot", 0.012, 0.012, "rubber", parent=root, loc=((-1) ** k * (W_ / 2 - 0.04), (1 if k < 2 else -1) * (D_ / 2 - 0.05), 0.006))
    # cavity liner
    cw, cd, ch = cx1 - cx0, D_ - 0.06, H_ - 0.06
    ccx = (cx0 + cx1) / 2
    box(name + "_cfloor", (cw, cd, 0.004), cavm, parent=root, loc=(ccx, 0.01, 0.03))
    box(name + "_cceil", (cw, cd, 0.004), cavm, parent=root, loc=(ccx, 0.01, H_ - 0.03))
    box(name + "_cback", (cw, 0.004, ch), cavm, parent=root, loc=(ccx, D_ / 2 - 0.02, H_ / 2))
    box(name + "_cleft", (0.004, cd, ch), cavm, parent=root, loc=(cx0, 0.01, H_ / 2))
    box(name + "_cright", (0.004, cd, ch), cavm, parent=root, loc=(cx1, 0.01, H_ / 2))
    box(name + "_wgcover", (0.002, 0.09, 0.07), _flatmat("mica", "#B9A27A", 0.6), parent=root, loc=(cx1 - 0.003, 0.05, H_ - 0.08))
    box(name + "_front_frame", (W_, 0.008, 0.02), shell, parent=root, loc=(0, fy + 0.004, 0.02))
    # control strip
    box(name + "_panel", (W_ - MW_DW - 0.01, 0.012, H_ - 0.02), gloss, bevel=0.003, parent=root, loc=(W_ / 2 - (W_ - MW_DW) / 2 + 0.005, fy - 0.002, H_ / 2))
    px = W_ / 2 - (W_ - MW_DW) / 2 + 0.005
    M["display"] = box(name + "_display", (0.08, 0.004, 0.026), "amber_soft", parent=root, loc=(px, fy - 0.009, H_ - 0.05))
    for r_ in range(4):
        for c_ in range(3):
            box(name + "_btn", (0.022, 0.004, 0.014), _flatmat("mw_btn", "#3A404A", 0.5), bevel=0.002, parent=root,
                loc=(px - 0.028 + c_ * 0.028, fy - 0.009, H_ - 0.1 - r_ * 0.024))
    box(name + "_start", (0.08, 0.004, 0.02), _flatmat("mw_start", "#1F6B3A", 0.4), bevel=0.003, parent=root, loc=(px, fy - 0.009, 0.05))
    # turntable + bowl + popcorn
    M["plate"] = cyl(name + "_plate", 0.13, 0.006, _flatmat("mw_plate", "#DDE6EA", 0.05, coat=1.0), parent=root, loc=(ccx, 0.01, 0.04))
    bowl = lathe(name + "_bowl", [(0.03, 0.0), (0.075, 0.0), (0.075, 0.003), (0.034, 0.003), (0.033, 0.006), (0.08, 0.06), (0.074, 0.06)],
                 _flatmat("mw_bowl", "#F0F3F7", 0.25, coat=0.6), parent=root, loc=(ccx, 0.01, 0.043), steps=48)
    M["bowl"] = bowl
    M["popcorn"] = _popcorn(name + "_pop", root, (ccx, 0.01), 0.06, 34, 0.075)
    M["cav_center"] = (ccx, 0.01, H_ / 2)
    # lamp
    lamp = bpy.data.lights.new(name + "_lamp", "POINT"); lamp.energy = 6.0; lamp.color = (1.0, 0.86, 0.6); lamp.shadow_soft_size = 0.05
    M["lamp"] = link(bpy.data.objects.new(name + "_lamp", lamp)); M["lamp"].parent = root; M["lamp"].location = (ccx, 0.0, H_ - 0.06)
    # door (pivot on the hinge, left front edge)
    dp = M["door"] = empty(name + "_door", root, (-W_ / 2, fy - 0.004, 0))
    dw, dh, bd = MW_DW, H_ - 0.012, 0.045
    box(name + "_d_top", (dw, 0.022, bd), gloss, bevel=0.004, parent=dp, loc=(dw / 2, -0.011, dh - bd / 2 + 0.006))
    box(name + "_d_bot", (dw, 0.022, bd), gloss, bevel=0.004, parent=dp, loc=(dw / 2, -0.011, bd / 2 + 0.006))
    box(name + "_d_l", (0.045, 0.022, dh), gloss, bevel=0.004, parent=dp, loc=(0.0225, -0.011, dh / 2 + 0.006))
    box(name + "_d_r", (0.06, 0.022, dh), gloss, bevel=0.004, parent=dp, loc=(dw - 0.03, -0.011, dh / 2 + 0.006))
    M["screen"] = box(name + "_d_screen", (dw - 0.1, 0.002, dh - 2 * bd + 0.004), mesh_door_mat("mw_mesh", 300.0, 0.36), parent=dp, loc=(dw / 2 - 0.0075, -0.004, dh / 2 + 0.006))
    box(name + "_d_glass", (dw - 0.1, 0.002, dh - 2 * bd + 0.004), _flatmat("mw_glass_tint", "#0C1016", 0.02, coat=1.0), parent=dp,
        loc=(dw / 2 - 0.0075, -0.02, dh / 2 + 0.006)).visible_camera = True
    M["glass"] = bpy.data.objects[name + "_d_glass"]
    _glass_alpha(M["glass"])
    box(name + "_d_handle", (0.018, 0.03, dh * 0.6), _flatmat("mw_handle", "#5A616C", 0.3, metal=0.9), bevel=0.006, parent=dp, loc=(dw - 0.03, -0.035, dh / 2))
    for z in (0.07, H_ - 0.07):                              # latch hooks into the frame
        box(name + "_hook", (0.008, 0.03, 0.02), "steel", parent=dp, loc=(dw - 0.025, 0.012, z))
    return M


def _glass_alpha(o, alpha=0.35):
    """Make a thin pane mostly see-through (tinted glass over the door screen)."""
    m, nt, b = _mat("LL_" + o.name + "_glass")
    b.inputs["Base Color"].default_value = lin("#0C1016"); b.inputs["Roughness"].default_value = 0.03
    b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Alpha"].default_value = alpha
    o.data.materials.clear(); o.data.materials.append(m)


def set_microwave(M, t, door=0.0, on=False, pop=0.0, bent=False):
    """door: opening angle in degrees; on: lamp + display lit; pop: 0..1 popcorn hop strength; bent: warped door."""
    M["door"].rotation_euler = (R(2.5) if bent else 0.0, R(-1.5) if bent else 0.0, R(-(door + (3.5 if bent else 0.0))))
    M["lamp"].data.energy = 14.0 if (on or door > 5) else 0.0
    M["display"].hide_render = not on
    M["plate"].rotation_euler = (0, 0, t * 0.6 if on else 0.0)
    for k, p in enumerate(M["popcorn"]):
        if "z0" not in p:
            p["z0"] = p.location.z
        hop = max(0.0, math.sin(t * 9.0 + k * 2.3)) ** 6 * 0.035 * pop if k % 3 == 0 else 0.0
        p.location.z = p["z0"] + hop


def build_break_room(font_path=None, loc=BR_LOC):
    """Office break room seen from the front (camera at -Y): counter along X with base and upper cabinets, the
    microwave on the counter (BR_MW), coffee maker, sink, fridge, water cooler, a bulletin board with blank notes,
    a small table with two chairs, vinyl tile floor, ceiling light panels. Returns dict (root, mw, ...)."""
    B = {}
    root = B["root"] = empty("break_room", loc=loc)
    wallp = _flatmat("br_wall", "#33445F", 0.8, bump=(25, 0.04))
    accent = _flatmat("br_accent", "#0E2C57", 0.6)
    floor = _flatmat("br_floor", "#8A8F96", 0.4, coat=0.3, bump=(8, 0.03))
    cab = _flatmat("br_cab", "#4A5260", 0.45, coat=0.2)
    top = _flatmat("br_top", "#CFC8B8", 0.35, coat=0.3, bump=(40, 0.03))
    white = _flatmat("br_white", "#E8EBEE", 0.35, coat=0.3)
    box("br_floor", (8, 7, 0.1), floor, parent=root, loc=(0, -2.0, -0.05))
    for k in range(-10, 11):                                    # tile seams
        box("br_seam", (0.004, 7, 0.002), _flatmat("br_seam", "#6E737A", 0.6), parent=root, loc=(k * 0.3, -2.0, 0.001))
        box("br_seam_h", (8, 0.004, 0.002), _flatmat("br_seam", "#6E737A", 0.6), parent=root, loc=(0, 1.0 - 0.3 * (k + 10) * 0.5 * 2 / 2, 0.001))
    box("br_back", (8, 0.1, 2.8), wallp, parent=root, loc=(0, 1.05, 1.4))
    box("br_stripe", (8, 0.02, 0.12), accent, parent=root, loc=(0, 0.995, 1.15))
    box("br_left", (0.1, 7, 2.8), wallp, parent=root, loc=(-3.0, -2.0, 1.4))
    box("br_ceiling", (8, 7, 0.05), _flatmat("br_ceil", "#D9DCE0", 0.9), parent=root, loc=(0, -2.0, 2.72))
    for x, y in ((-1.2, 0.2), (1.0, 0.2), (-1.2, -2.0), (1.0, -2.0)):
        box("br_panel_light", (0.6, 0.6, 0.01), "white_glow", parent=root, loc=(x, y, 2.69))
    # counter run x -1.8..1.2
    x0, x1 = -1.8, 1.2
    w = x1 - x0; cx = (x0 + x1) / 2
    box("br_base", (w, 0.6, BR_Z - 0.12), cab, bevel=0.01, parent=root, loc=(cx, 0.68, (BR_Z - 0.12) / 2 + 0.08))
    box("br_toe", (w, 0.55, 0.08), "dark", parent=root, loc=(cx, 0.7, 0.04))
    box("br_top", (w + 0.02, 0.66, 0.04), top, bevel=0.006, parent=root, loc=(cx, 0.65, BR_Z - 0.02))
    n = 6
    for k in range(n):
        dx = x0 + w * (k + 0.5) / n
        box("br_door", (w / n - 0.02, 0.02, BR_Z - 0.22), cab, bevel=0.008, parent=root, loc=(dx, 0.37, (BR_Z - 0.22) / 2 + 0.12))
        box("br_pull", (0.015, 0.02, 0.12), "steel", parent=root, loc=(dx + (0.16 if k % 2 else -0.16), 0.355, BR_Z - 0.2))
    for ux0, ux1 in ((-1.8, -0.55), (0.55, 1.2)):
        uw = ux1 - ux0
        box("br_upper", (uw, 0.34, 0.7), cab, bevel=0.01, parent=root, loc=((ux0 + ux1) / 2, 0.85, 1.95))
        for k in range(max(1, round(uw / 0.45))):
            m_ = max(1, round(uw / 0.45))
            box("br_upull", (0.015, 0.02, 0.1), "steel", parent=root, loc=(ux0 + uw * (k + 0.5) / m_, 0.67, 1.66))
    box("br_shelf", (1.1, 0.3, 0.03), cab, parent=root, loc=(0.0, 0.85, 1.75))
    for k, c in enumerate(("#E8EBEE", "#F59E0B", "#3FA7D6", "#E8EBEE")):
        cyl("br_mug", 0.04, 0.1, _flatmat(f"br_mug{k}", c, 0.35, coat=0.4), parent=root, loc=(-0.3 + k * 0.2, 0.85, 1.815))
    # sink
    box("br_sink", (0.55, 0.4, 0.02), "steel", parent=root, loc=(-1.2, 0.62, BR_Z + 0.002))
    cyl("br_faucet", 0.015, 0.3, "steel", parent=root, loc=(-1.2, 0.88, BR_Z + 0.15))
    cyl("br_spout", 0.012, 0.18, "steel", along="y", parent=root, loc=(-1.2, 0.8, BR_Z + 0.29))
    cyl("br_towel", 0.06, 0.26, white, along="x", parent=root, loc=(-0.62, 0.86, BR_Z + 0.09))
    # coffee maker (generic)
    cm = (0.78, 0.7, BR_Z)
    box("br_cm_base", (0.22, 0.26, 0.04), "dark", bevel=0.008, parent=root, loc=(cm[0], cm[1], cm[2] + 0.02))
    box("br_cm_body", (0.22, 0.12, 0.36), "dark", bevel=0.015, parent=root, loc=(cm[0], cm[1] + 0.07, cm[2] + 0.2))
    box("br_cm_head", (0.22, 0.26, 0.07), "dark", bevel=0.015, parent=root, loc=(cm[0], cm[1], cm[2] + 0.345))
    cyl("br_cm_pot", 0.07, 0.15, _flatmat("br_pot", "#1A1410", 0.05, coat=1.0), parent=root, loc=(cm[0], cm[1] - 0.04, cm[2] + 0.115))
    box("br_cm_led", (0.012, 0.004, 0.008), "amber_glow", parent=root, loc=(cm[0] + 0.07, cm[1] - 0.131, cm[2] + 0.345))
    # microwave
    B["mw"] = build_microwave("mw", parent=root, loc=BR_MW)
    # fridge (white)
    box("br_fridge", (0.85, 0.75, 1.8), white, bevel=0.02, parent=root, loc=(1.75, 0.62, 0.9))
    box("br_fridge_gap", (0.85, 0.02, 0.006), "dark", parent=root, loc=(1.75, 0.245, 1.25))
    for z in (1.5, 0.85):
        box("br_fridge_h", (0.03, 0.04, 0.3), "steel", parent=root, loc=(1.42, 0.22, z))
    # water cooler
    wc = (-2.45, 0.6)
    box("br_wc", (0.32, 0.32, 0.95), white, bevel=0.02, parent=root, loc=(wc[0], wc[1], 0.475))
    box("br_wc_tray", (0.2, 0.06, 0.02), "dark", parent=root, loc=(wc[0], wc[1] - 0.18, 0.55))
    for k, c in enumerate(("#3FA7D6", "#D0453A")):
        box("br_wc_tap", (0.03, 0.04, 0.03), _flatmat(f"br_tap{k}", c, 0.4), parent=root, loc=(wc[0] - 0.05 + k * 0.1, wc[1] - 0.17, 0.72))
    jug = _flatmat("br_jug", "#7FC4E8", 0.05, coat=1.0)
    cyl("br_wc_jug", 0.14, 0.42, jug, parent=root, loc=(wc[0], wc[1], 1.16), bevel=0.04)
    # bulletin board with blank notes
    box("br_board", (1.0, 0.03, 0.7), _flatmat("br_cork", "#A07E56", 0.9, bump=(60, 0.2)), parent=root, loc=(-2.93, -0.7, 1.5), rot=(0, 0, R(90)))
    box("br_board_fr", (1.06, 0.025, 0.76), "dark", parent=root, loc=(-2.945, -0.7, 1.5), rot=(0, 0, R(90)))
    for k, (dy, dz, c) in enumerate(((-0.3, 0.15, "#F2E27D"), (0.05, 0.2, "#F0F3F7"), (0.3, 0.05, "#9FD3A8"), (-0.15, -0.18, "#F0F3F7"), (0.2, -0.2, "#F5B5A0"))):
        box("br_note", (0.004, 0.14 if k % 2 else 0.2, 0.17), _flatmat(f"br_note{k}", c, 0.8), parent=root, loc=(-2.91, -0.7 + dy, 1.5 + dz))
    # table + chairs
    tb = (-1.4, -1.6)
    cyl("br_table", 0.45, 0.03, _flatmat("br_tabletop", "#E3DED4", 0.4, coat=0.3), parent=root, loc=(tb[0], tb[1], 0.74))
    cyl("br_table_post", 0.035, 0.72, "dark", parent=root, loc=(tb[0], tb[1], 0.37))
    cyl("br_table_foot", 0.25, 0.02, "dark", parent=root, loc=(tb[0], tb[1], 0.01))
    seat = _flatmat("br_seat", "#0E2C57", 0.55)
    for k, (dx, rz) in enumerate(((-0.62, 90), (0.62, -90))):
        ch = empty("br_chair", root, (tb[0] + dx, tb[1], 0), (0, 0, rz))
        box("br_chair_seat", (0.42, 0.42, 0.04), seat, bevel=0.01, parent=ch, loc=(0, 0, 0.46))
        box("br_chair_back", (0.42, 0.04, 0.38), seat, bevel=0.01, parent=ch, loc=(0, 0.2, 0.72))
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl("br_chair_leg", 0.012, 0.45, "steel", parent=ch, loc=(sx * 0.18, sy * 0.18, 0.225))
    # trash can
    cyl("br_trash", 0.17, 0.6, _flatmat("br_trash", "#2F3540", 0.5), parent=root, loc=(1.55, -0.2, 0.3))
    return B


def bounce_path(p0, d, lo, hi, length, step=0.02):
    """Polyline of a straight ray reflecting off the walls of an axis-aligned box (lo, hi corners)."""
    p, d = Vector(p0), Vector(d).normalized()
    pts, s = [p.copy()], 0.0
    while s < length:
        p = p + d * step; s += step
        for i in range(3):
            if p[i] < lo[i]:
                p[i] = 2 * lo[i] - p[i]; d[i] = -d[i]; pts.append(p.copy())
            elif p[i] > hi[i]:
                p[i] = 2 * hi[i] - p[i]; d[i] = -d[i]; pts.append(p.copy())
    pts.append(p.copy())
    return pts


def build_giant_microwave(font_path=None, loc=GM_LOC):
    """Lab teaching model of a microwave oven (~1.6 m wide), viewer at -Y. Left and top walls are see-through
    (x-ray) so the cavity shows; the control section (right) has its cover off: magnetron with cooling fins and
    an antenna into a waveguide that feeds the cavity, two door interlock switches by the latch, and a monitor
    board with an LED and a fuse. Door hinged on the left with a coarse screen. Wave packets bounce in the cavity.
    Returns dict."""
    G = {}
    root = G["root"] = empty("giant_mw", loc=loc)
    W_, D_, H_ = GM_W, GM_D, GM_H
    shell = _flatmat("gm_shell", "#2A2E35", 0.3, metal=0.6, coat=0.4)
    cavm = _flatmat("gm_cavity", "#AEB4BB", 0.35, metal=0.7)
    gloss = _flatmat("mw_gloss", "#06080B", 0.08, coat=1.0)
    xs = -W_ / 2; cxr = 0.3; fy = -D_ / 2
    # stand
    box("gm_stand", (W_ + 0.1, D_ + 0.1, 0.05), "steel", bevel=0.01, parent=root, loc=(0, 0, -0.025))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("gm_leg", (0.06, 0.06, loc[2]), "dark", parent=root, loc=(sx * (W_ / 2 - 0.05), sy * (D_ / 2 - 0.05), -loc[2] / 2 - 0.05))
    # cavity: solid floor/back/partition; x-ray left wall + top
    box("gm_floor", (W_, D_, 0.03), shell, parent=root, loc=(0, 0, 0.015))
    box("gm_cfloor", (cxr - xs, D_ - 0.02, 0.006), cavm, parent=root, loc=((xs + cxr) / 2, 0, 0.033))
    box("gm_back", (W_, 0.03, H_), cavm, parent=root, loc=(0, D_ / 2 - 0.015, H_ / 2))
    G["partition"] = box("gm_part", (0.03, D_, H_), cavm, parent=root, loc=(cxr, 0, H_ / 2))
    box("gm_right", (0.03, D_, H_), shell, parent=root, loc=(W_ / 2 - 0.015, 0, H_ / 2))
    box("gm_left_x", (0.01, D_, H_), "xray_dim", parent=root, loc=(xs + 0.005, 0, H_ / 2))
    box("gm_top_x", (W_, D_, 0.01), "xray_dim", parent=root, loc=(0, 0, H_ - 0.005))
    for e in ((0, fy, H_), (0, -fy, H_)):                     # steel edge rails along the top
        box("gm_rail", (W_, 0.03, 0.03), "steel", parent=root, loc=e)
    for sx in (xs, W_ / 2):
        box("gm_post", (0.03, 0.03, H_), "steel", parent=root, loc=(sx, fy, H_ / 2))
    G["walls_hi"] = [box("gm_hi_back", (cxr - xs - 0.04, 0.004, H_ - 0.06), "amber_soft", parent=root, loc=((xs + cxr) / 2, D_ / 2 - 0.032, H_ / 2)),
                     box("gm_hi_part", (0.004, D_ - 0.06, H_ - 0.06), "amber_soft", parent=root, loc=(cxr - 0.017, 0, H_ / 2)),
                     box("gm_hi_floor", (cxr - xs - 0.04, D_ - 0.06, 0.004), "amber_soft", parent=root, loc=((xs + cxr) / 2, 0, 0.038))]
    # turntable + bowl + popcorn
    ccx = (xs + cxr) / 2
    G["plate"] = cyl("gm_plate", 0.36, 0.015, _flatmat("mw_plate", "#DDE6EA", 0.05, coat=1.0), parent=root, loc=(ccx, 0.0, 0.05))
    lathe("gm_bowl", [(0.08, 0.0), (0.2, 0.0), (0.2, 0.008), (0.09, 0.008), (0.088, 0.016), (0.22, 0.17), (0.205, 0.17)],
          _flatmat("mw_bowl", "#F0F3F7", 0.25, coat=0.6), parent=root, loc=(ccx, 0.0, 0.058), steps=60)
    G["popcorn"] = []
    import random
    rnd = random.Random(3)
    pc = _flatmat("popcorn", "#F4E7C1", 0.7, bump=(120, 0.3))
    for k in range(40):
        a = rnd.uniform(0, 2 * math.pi); rr = 0.17 * math.sqrt(rnd.uniform(0, 1))
        G["popcorn"].append(ball("gm_pop", 0.03 * rnd.uniform(0.8, 1.2), pc, scale=(1, 0.85, 0.9), parent=root,
                                 loc=(ccx + rr * math.cos(a), rr * math.sin(a), 0.2 + rnd.uniform(0, 0.06) * (1 - rr / 0.17))))
    # control section: magnetron + waveguide
    mg = G["mag_pos"] = Vector((0.56, 0.18, 0.66))
    box("gm_mag_body", (0.2, 0.2, 0.2), "steel", bevel=0.01, parent=root, loc=tuple(mg))
    for k in range(6):
        box("gm_fin", (0.24, 0.24, 0.006), _flatmat("gm_fin", "#9AA2AD", 0.35, metal=1.0), parent=root, loc=(mg.x, mg.y, mg.z - 0.09 + k * 0.035))
    for sz in (-1, 1):
        cyl("gm_magnet", 0.075, 0.04, _flatmat("gm_magnet", "#3B3F46", 0.5, metal=0.4), parent=root, loc=(mg.x, mg.y, mg.z + sz * 0.13))
    G["mag_glow"] = cyl("gm_mag_core", 0.03, 0.26, "amber_glow", parent=root, loc=(mg.x, mg.y, mg.z))
    wg = G["wg_pos"] = Vector((0.39, 0.18, 0.78))
    box("gm_wg", (0.18, 0.16, 0.09), cavm, bevel=0.004, parent=root, loc=tuple(wg))
    cyl("gm_antenna", 0.018, 0.08, "steel", parent=root, loc=(mg.x - 0.02, mg.y, mg.z + 0.11))
    box("gm_wg_cover", (0.006, 0.16, 0.12), _flatmat("mica", "#B9A27A", 0.6), parent=root, loc=(cxr - 0.018, 0.18, 0.78))
    # interlock switches by the latch, monitor board, fuse
    G["switches"], G["plungers"], G["sw_on"], G["sw_off"] = [], [], [], []
    swm = _flatmat("gm_switch", "#1A1D22", 0.5)
    for k, z in enumerate((0.72, 0.24)):
        p = Vector((cxr + 0.09, fy + 0.13, z))
        G["switches"].append(box(f"gm_sw{k}", (0.1, 0.07, 0.08), swm, bevel=0.006, parent=root, loc=tuple(p)))
        G["plungers"].append(cyl(f"gm_plunger{k}", 0.014, 0.06, "steel", along="y", parent=root, loc=(p.x - 0.02, p.y - 0.05, p.z)))
        G["sw_on"].append(ball(f"gm_sw_on{k}", 0.014, glow_mat("green_glow", "#38E07B", 8), parent=root, loc=(p.x + 0.025, p.y - 0.036, p.z + 0.02)))
        G["sw_off"].append(ball(f"gm_sw_off{k}", 0.014, glow_mat("red_glow", "#FF3B30", 9), parent=root, loc=(p.x + 0.025, p.y - 0.036, p.z + 0.02)))
        _curve(f"gm_sw_wire{k}", [(p.x + 0.05, p.y, p.z), (0.62, p.y + 0.1, p.z), (0.62, 0.0, 0.45)], 0.006, "amber_paint", parent=root, kind="BEZIER")
    G["sw_pos"] = [Vector((cxr + 0.09, fy + 0.13, z)) for z in (0.72, 0.24)]
    mb = G["mon_pos"] = Vector((0.6, -0.08, 0.36))
    box("gm_board", (0.22, 0.012, 0.16), _flatmat("gm_pcb", "#155B3A", 0.5), parent=root, loc=tuple(mb), rot=(0, 0, 0))
    for k in range(4):
        box("gm_chip", (0.03, 0.012, 0.02), "dark", parent=root, loc=(mb.x - 0.06 + k * 0.035, mb.y - 0.012, mb.z - 0.03))
    G["mon_on"] = ball("gm_mon_on", 0.016, glow_mat("green_glow", "#38E07B", 8), parent=root, loc=(mb.x + 0.06, mb.y - 0.014, mb.z + 0.04))
    G["mon_off"] = ball("gm_mon_off", 0.016, glow_mat("red_glow", "#FF3B30", 9), parent=root, loc=(mb.x + 0.06, mb.y - 0.014, mb.z + 0.04))
    cyl("gm_fuse", 0.016, 0.09, _flatmat("gm_fuse_glass", "#DDE6EA", 0.05, coat=1.0), along="x", parent=root, loc=(mb.x - 0.03, mb.y - 0.02, mb.z + 0.05))
    G["fuse_wire"] = cyl("gm_fuse_wire", 0.004, 0.08, "amber_glow", along="x", parent=root, loc=(mb.x - 0.03, mb.y - 0.02, mb.z + 0.05))
    for sx in (-1, 1):
        cyl("gm_fuse_cap", 0.018, 0.015, "steel", along="x", parent=root, loc=(mb.x - 0.03 + sx * 0.045, mb.y - 0.02, mb.z + 0.05))
    # control strip cover (front, glossy) only on the lower part so the parts stay visible
    box("gm_ctrl_low", (W_ / 2 - cxr - 0.03, 0.02, 0.14), gloss, parent=root, loc=((cxr + W_ / 2) / 2, fy + 0.01, 0.07))
    # door: pivot on the hinge (left front)
    dp = G["door"] = empty("gm_door", root, (xs, fy - 0.01, 0))
    dw, dh = cxr - xs + 0.04, H_
    bd = 0.09
    for nm, sz, lc in (("t", (dw, 0.04, bd), (dw / 2, -0.02, dh - bd / 2)), ("b", (dw, 0.04, bd), (dw / 2, -0.02, bd / 2)),
                       ("l", (bd, 0.04, dh), (bd / 2, -0.02, dh / 2)), ("r", (0.12, 0.04, dh), (dw - 0.06, -0.02, dh / 2))):
        box("gm_d_" + nm, sz, gloss, bevel=0.008, parent=dp, loc=lc)
    G["door_screen"] = box("gm_d_screen", (dw - bd - 0.12, 0.004, dh - 2 * bd), mesh_door_mat("gm_mesh", 26.0, 0.34), parent=dp,
                           loc=(bd + (dw - bd - 0.12) / 2, -0.012, dh / 2))
    G["hooks"] = []
    for z in (0.72, 0.24):
        G["hooks"].append(box("gm_hook", (0.025, 0.1, 0.04), "steel", parent=dp, loc=(dw - 0.03, 0.06, z)))
    # wave packets (cavity)
    lo = (xs + 0.04, fy + 0.05, 0.06); hi = (cxr - 0.04, -fy - 0.05, H_ - 0.05)
    G["paths"], G["waves"] = [], []
    dirs = [(-1.0, 0.35, -0.2), (-1.0, -0.5, -0.45), (-0.8, 0.9, 0.3), (-1.0, -0.2, 0.6), (-0.6, -1.0, -0.15), (-0.9, 0.4, -0.7)]
    start = (cxr - 0.06, 0.18, 0.78)
    wmat = glow_mat("wave_glow", "#3FD0FF", 7)
    for k, d in enumerate(dirs):
        G["paths"].append([tuple(root.matrix_world @ p) if False else tuple(p) for p in bounce_path(start, d, lo, hi, 12.0)])
        G["waves"].append([ball(f"gm_wave{k}_{j}", 0.022 - 0.003 * j, wmat, parent=root) for j in range(5)])
    return G


def set_giant_microwave(G, t, power=1.0, door=0.0, waves=1.0, t0=0.0, fail=None, monitor=False, fuse=True, highlight=(),
                        pop=0.0, speed=1.6):
    """power: magnetron glow; door: opening angle (deg); waves 0..1 shows the wave packets started at t0;
    fail: index of a failed switch (red LED); monitor: board LED red; fuse: fuse wire intact; highlight: ('walls',)."""
    G["door"].rotation_euler = (0, 0, R(-door))
    closed = door < 2.0
    G["mag_glow"].hide_render = power < 0.5
    for k in range(2):
        out = 0.0 if closed else min(1.0, door / 6.0)
        p = G["sw_pos"][k]
        G["plungers"][k].location = (p.x - 0.02, p.y - 0.05 - 0.035 * out, p.z)
        ok = closed and fail != k
        G["sw_on"][k].hide_render = not ok
        G["sw_off"][k].hide_render = ok
    G["mon_on"].hide_render = monitor
    G["mon_off"].hide_render = not monitor
    G["fuse_wire"].hide_render = not fuse
    for h in G["walls_hi"]:
        h.hide_render = "walls" not in highlight
    G["plate"].rotation_euler = (0, 0, t * 0.5 if power > 0.5 else 0.0)
    for k, p in enumerate(G["popcorn"]):
        if "z0" not in p:
            p["z0"] = p.location.z
        p.location.z = p["z0"] + (max(0.0, math.sin(t * 8.0 + k * 1.7)) ** 6 * 0.08 * pop if k % 3 == 0 else 0.0)
    for path, group in zip(G["paths"], G["waves"]):
        for j, b in enumerate(group):
            s = (t - t0) * speed - j * 0.05
            vis = waves > 0 and s > 0
            b.hide_render = not vis
            if vis:
                b.location = path_point(path, s % 11.5)[0]


def build_mesh_panel(font_path=None, loc=MP_LOC):
    """Giant section of a microwave door screen for the Latch Lab: a steel sheet with a square grid of holes in the
    local XZ plane (built from bars), on a floor stand. Inside the oven is +Y, the viewer is at -Y. Also a wave
    ribbon (set with set_ribbon, normal X, WAVE_N points) and light rays through the holes. Returns dict."""
    P = {}
    root = P["root"] = empty("mesh_panel", loc=loc)
    sheet = _flatmat("mp_sheet", "#30353D", 0.35, metal=0.9)
    pw, ph, hs = MP_PW, MP_PH, MP_HOLE
    pitch = hs * 1.6
    nx, nz = int(pw / pitch), int(ph / pitch)
    gx, gz = nx * pitch, nz * pitch
    for i in range(nx + 1):
        box("mp_vbar", (pitch - hs, 0.02, gz), sheet, parent=root, loc=(-gx / 2 + i * pitch, 0, 0))
    for j in range(nz + 1):
        box("mp_hbar", (gx, 0.02, pitch - hs), sheet, parent=root, loc=(0, 0, -gz / 2 + j * pitch))
    box("mp_frame_t", (gx + 0.1, 0.04, 0.05), "steel", bevel=0.006, parent=root, loc=(0, 0, gz / 2 + 0.04))
    box("mp_frame_b", (gx + 0.1, 0.04, 0.05), "steel", bevel=0.006, parent=root, loc=(0, 0, -gz / 2 - 0.04))
    for sx in (-1, 1):
        box("mp_frame_s", (0.05, 0.04, gz + 0.13), "steel", bevel=0.006, parent=root, loc=(sx * (gx / 2 + 0.04), 0, 0))
        box("mp_leg", (0.05, 0.05, loc[2] - gz / 2 - 0.06), "dark", parent=root, loc=(sx * (gx / 2 + 0.04), 0, -(loc[2] + gz / 2 + 0.06) / 2))
        box("mp_foot", (0.06, 0.4, 0.03), "dark", parent=root, loc=(sx * (gx / 2 + 0.04), 0, -loc[2] + 0.015))
    P["pitch"], P["nx"], P["nz"], P["gx"], P["gz"] = pitch, nx, nz, gx, gz
    P["hole_hi"] = box("mp_hole_hi", (hs, 0.006, hs), "amber_soft", parent=root, loc=(-gx / 2 + pitch * (nx // 2) + pitch / 2 - pitch / 2 + pitch / 2, -0.012, -gz / 2 + pitch * (nz // 2) + pitch / 2))
    P["hole_hi"].scale = (1, 1, 1)
    # wave ribbon
    n = P["wave_n"] = 90
    P["wave"] = ribbon("mp_wave", [(0, 0.5 + k * 0.02, 0) for k in range(n)], 0.05, (1, 0, 0), glow_mat("wave_glow", "#3FD0FF", 7), parent=root, thick=0.01)
    # light rays (through hole centres)
    P["rays"] = []
    lm = glow_mat("light_ray", "#FFE9B0", 6)
    for i, j in ((2, 2), (5, 3), (8, 5), (3, 6), (10, 2), (6, 7), (1, 4), (9, 8)):
        if i >= nx or j >= nz:
            continue
        x = -gx / 2 + pitch * i + pitch / 2; z = -gz / 2 + pitch * j + pitch / 2
        P["rays"].append(cyl("mp_ray", 0.006, 2.4, lm, along="y", segs=8, parent=root, loc=(x, -0.2, z)))
    # ruler arrow (one wavelength) is built by the scene with arrow()
    return P


def set_mesh_wave(P, t, s, amp=0.22, lam=1.0, length=1.8, x=0.0, z=0.0):
    """Wave packet whose front is s metres along its path (starts at y=+length behind the panel, travels -Y, and
    reflects at the panel y=0). Points past the panel fold back (mirror) so the packet bounces."""
    n = P["wave_n"]
    pts = []
    for k in range(n):
        u = k / (n - 1) * length                     # distance behind the front
        d = s - u                                    # distance travelled by this point
        y = length - d
        if y < 0.03:
            y = 0.06 - y if y < 0.03 else y
        env = math.sin(math.pi * k / (n - 1)) ** 0.6
        zz = z + amp * env * math.sin(2 * math.pi * (u / lam) - t * 0.0)
        pts.append((x, y, zz))
    set_ribbon(P["wave"], pts, 0.05, (1, 0, 0))

# ---------------------------------------------------------------- basement laundry room + water heater + T&P valve (017)

LR_LOC = (280.0, 0.0, 0.0)          # basement laundry room set origin; back wall at local y = 1.0
LR_WH = (0.0, 0.5, 0.0)             # water heater base centre (local)
LR_WH_R, LR_WH_H = 0.28, 1.5        # water heater jacket radius / height
LR_TP_Z = 1.32                      # T&P valve height (local)
WH_LOC = (-1.35, 1.0, 0.0)          # giant cutaway water heater (world, Latch Lab)
WH_R, WH_H = 0.62, 2.25             # giant tank jacket radius / top height
TP_LOC = (1.45, 0.9, 0.0)           # giant T&P valve teaching model base (world, Latch Lab)
TP_SEAT = 1.02                      # valve seat height (model local z)
MH_LOC = (0.2, 1.7, 0.0)            # miniature house on a plinth (world, Latch Lab) for the "rocket" shot
MH_PLINTH = 0.42
MH_V0, MH_A = 0.35, 0.4             # model tank launch speed / acceleration (m/s, m/s2)


def var_mat(kind, color="#7FC0DC", emit=0.0, transmission=0.0, rough=0.2, alpha=1.0):
    """Material whose colour / emission is changed per frame (set_var_mat). Not shared through the cache."""
    m, nt, b = _mat("LL_" + kind)
    b.inputs["Base Color"].default_value = lin(color); b.inputs["Emission Color"].default_value = lin(color)
    b.inputs["Emission Strength"].default_value = emit; b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Transmission Weight"].default_value = transmission; b.inputs["IOR"].default_value = 1.33
    except Exception:
        pass
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
    return m


def set_var_mat(m, color, emit=None):
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = lin(color) if isinstance(color, str) else tuple(color) + ((1.0,) if len(color) == 3 else ())
    b.inputs["Base Color"].default_value = c; b.inputs["Emission Color"].default_value = c
    if emit is not None:
        b.inputs["Emission Strength"].default_value = emit


def mix_hex(a, b_, u):
    ca, cb = lin(a), lin(b_)
    u = max(0.0, min(1.0, u))
    return tuple(ca[i] + (cb[i] - ca[i]) * u for i in range(3))


def build_tp_valve_small(name, parent, loc):
    """Small brass T&P valve on the side of a water heater (+X side), outlet pointing down, lever on top. ~0.1 m."""
    brass = _flatmat("brass", "#B8893A", 0.3, metal=1.0)
    r = empty(name, parent, loc)
    cyl(name + "_nip", 0.016, 0.05, brass, along="x", parent=r, loc=(0.025, 0, 0))
    cyl(name + "_hex", 0.026, 0.02, brass, segs=6, along="x", parent=r, loc=(0.055, 0, 0))
    cyl(name + "_body", 0.03, 0.075, brass, parent=r, loc=(0.085, 0, 0.0), bevel=0.004)
    cyl(name + "_bonnet", 0.022, 0.06, brass, parent=r, loc=(0.085, 0, 0.065))
    cyl(name + "_cap", 0.026, 0.012, brass, parent=r, loc=(0.085, 0, 0.1))
    piv = empty(name + "_lever_piv", r, (0.085, 0, 0.11))
    box(name + "_lever", (0.008, 0.075, 0.006), "dark", parent=piv, loc=(0, -0.035, 0.004))
    cyl(name + "_out", 0.018, 0.04, brass, parent=r, loc=(0.085, 0, -0.055))
    box(name + "_tag", (0.03, 0.002, 0.022), _flatmat("tp_tag", "#E9E4D4", 0.6), parent=r, loc=(0.085, -0.031, 0.01))
    return r


def build_laundry_room(font_path=None, loc=LR_LOC):
    """Finished US basement laundry room, viewer at -Y. Painted block back wall (y=1.0) with a small hopper window,
    electric water heater in a drain pan (T&P valve on its right side, copper discharge pipe down to 0.12 m over the
    pan), front-load washer + dryer, shelf, utility sink, laundry basket, floor drain. Returns dict of parts/points."""
    L = {}
    root = L["root"] = empty("laundry", loc=loc)
    o = Vector(loc)
    paint = _flatmat("lr_paint", "#C9D3DA", 0.85, bump=(9, 0.1))
    mortar = _flatmat("lr_mortar", "#B3BDC5", 0.9)
    floor = _flatmat("lr_floor", "#6B7178", 0.55, bump=(4, 0.12))
    copper = _flatmat("copper", "#B87333", 0.28, metal=1.0)
    jacket = _flatmat("wh_jacket", "#E6E9EC", 0.32, coat=0.5)
    applw = _flatmat("lr_appl", "#EEF0F2", 0.3, coat=0.6)
    wood = _flatmat("lr_wood", "#B78B5C", 0.65, bump=(25, 0.08))
    box("lr_floor", (8, 8, 0.1), floor, parent=root, loc=(0, -2.0, -0.05))
    box("lr_wall", (8, 0.2, 2.5), paint, parent=root, loc=(0, 1.1, 1.25))
    for k in range(13):
        box("lr_mc", (8, 0.004, 0.008), mortar, parent=root, loc=(0, 0.999, 0.2 * k))
    for k in range(-10, 11):
        for rr in range(12):
            box("lr_mv", (0.008, 0.004, 0.2), mortar, parent=root, loc=(0.4 * k + (0.2 if rr % 2 else 0), 0.999, 0.1 + 0.2 * rr))
    box("lr_side", (0.2, 8, 2.5), paint, parent=root, loc=(-1.3, -2.0, 1.25))
    box("lr_ceil", (8, 8, 0.05), _flatmat("lr_ceil", "#E8ECEF", 0.9), parent=root, loc=(0, -2.0, 2.45))
    box("lr_base", (8, 0.03, 0.1), _flatmat("lr_baseb", "#F0F3F7", 0.5), parent=root, loc=(0, 0.985, 0.05))
    # hopper window high on the wall with daylight
    box("lr_win_frame", (0.9, 0.06, 0.42), "white", parent=root, loc=(-0.5, 0.99, 2.1))
    box("lr_win_glass", (0.8, 0.02, 0.32), glow_mat("lr_daylight", "#DCEBFA", 2.5), parent=root, loc=(-0.5, 0.97, 2.1))
    box("lr_win_mull", (0.02, 0.03, 0.32), "white", parent=root, loc=(-0.5, 0.96, 2.1))
    area("lr_sun", o + Vector((-0.5, 0.8, 2.1)), o + Vector((0.2, -0.5, 0.6)), 0.8, 60, (0.85, 0.92, 1.0))
    # water heater
    wx, wy = LR_WH[0], LR_WH[1]
    cyl("lr_pan", 0.36, 0.05, _flatmat("lr_pan", "#AEB3B9", 0.35, metal=0.7), parent=root, loc=(wx, wy, 0.025))
    cyl("lr_pan_in", 0.34, 0.01, _flatmat("lr_pan_in", "#8E949B", 0.4, metal=0.7), parent=root, loc=(wx, wy, 0.048))
    cyl("lr_wh", LR_WH_R, LR_WH_H - 0.1, jacket, parent=root, loc=(wx, wy, 0.1 + (LR_WH_H - 0.1) / 2), bevel=0.02)
    cyl("lr_wh_top", LR_WH_R - 0.005, 0.03, jacket, r2=LR_WH_R - 0.06, parent=root, loc=(wx, wy, LR_WH_H + 0.015))
    cyl("lr_wh_base", LR_WH_R + 0.005, 0.06, _flatmat("wh_base", "#9AA0A7", 0.4, metal=0.6), parent=root, loc=(wx, wy, 0.08))
    for k, z in enumerate((0.45, 1.1)):                    # element access covers
        box("lr_wh_cover%d" % k, (0.14, 0.012, 0.2), _flatmat("wh_cover", "#D9DDE1", 0.4), bevel=0.004, parent=root, loc=(wx - 0.08, wy - LR_WH_R + 0.012, z), rot=(0, 0, R(-16)))
    box("lr_wh_label", (0.13, 0.004, 0.17), _flatmat("wh_label", "#F2E6C9", 0.6), parent=root, loc=(wx + 0.09, wy - LR_WH_R + 0.03, 0.85), rot=(0, 0, R(18)))
    for dx, c in ((-0.09, "#2F6FD6"), (0.09, "#D64A2F")):  # cold / hot lines with coloured bands
        cyl("lr_wh_pipe", 0.014, 0.95, copper, parent=root, loc=(wx + dx, wy, LR_WH_H + 0.5))
        cyl("lr_wh_band", 0.017, 0.03, _flatmat("band" + c, c, 0.5), parent=root, loc=(wx + dx, wy, LR_WH_H + 0.18))
    cyl("lr_conduit", 0.012, 0.9, "steel", parent=root, loc=(wx - 0.02, wy + 0.18, LR_WH_H + 0.45))
    tv = Vector((wx + LR_WH_R - 0.01, wy, LR_TP_Z))
    L["valve"] = build_tp_valve_small("lr_tp", root, tuple(tv))
    L["valve_pt"] = o + tv + Vector((0.085, 0, 0))
    px = tv.x + 0.085
    L["pipe_top"] = o + Vector((px, wy, LR_TP_Z - 0.08))
    L["pipe_end"] = o + Vector((px, wy, 0.12))
    cyl("lr_dpipe", 0.014, LR_TP_Z - 0.075 - 0.12, copper, parent=root, loc=(px, wy, (LR_TP_Z - 0.075 + 0.12) / 2))
    for z in (0.4, 0.9):
        box("lr_strap", (0.02, 0.04, 0.012), "steel", parent=root, loc=(px - 0.012, wy, z))
    L["stream"] = cyl("lr_stream", 0.012, 0.1, var_mat("lr_hotwater", "#CFEAF5", emit=0.8, rough=0.1, alpha=0.7), parent=root, loc=(px, wy, 0.085))
    L["splash"] = ball("lr_splash", 0.05, steam_mat(), scale=(1.6, 1.6, 0.5), parent=root, loc=(px, wy, 0.06))
    L["steam"] = [ball("lr_steam%d" % k, 0.04 + 0.02 * k, steam_mat(), parent=root, loc=(px, wy, 0.15)) for k in range(4)]
    L["drip"] = ball("lr_drip", 0.008, water_mat(), scale=(1, 1, 1.4), parent=root, loc=(px, wy, 0.1))
    L["cap"] = cyl("lr_cap", 0.019, 0.04, _flatmat("cap_red", "#C8322A", 0.35, coat=0.6), parent=root, loc=(px, wy, 0.13))
    # floor drain
    cyl("lr_drain", 0.07, 0.006, "dark", parent=root, loc=(0.55, 0.1, 0.003))
    for k in range(5):
        box("lr_grate", (0.1, 0.008, 0.008), "steel", parent=root, loc=(0.55, 0.1 - 0.04 + 0.02 * k, 0.007))
    # washer + dryer (front loaders, no brand)
    for k, x in enumerate((1.2, 1.93)):
        box("lr_appl%d" % k, (0.68, 0.7, 0.9), applw, bevel=0.02, parent=root, loc=(x, 0.55, 0.45))
        box("lr_ctrl%d" % k, (0.66, 0.02, 0.1), _flatmat("lr_ctrl", "#2A2E35", 0.3, coat=0.5), parent=root, loc=(x, 0.19, 0.82))
        cyl("lr_knob%d" % k, 0.03, 0.03, "steel", along="y", parent=root, loc=(x + 0.2, 0.175, 0.82))
        torus("lr_ring%d" % k, 0.2, 0.025, "steel", along="y", parent=root, loc=(x, 0.19, 0.42))
        cyl("lr_door%d" % k, 0.19, 0.02, "glass_dark", along="y", parent=root, loc=(x, 0.195, 0.42))
    box("lr_shelf", (1.6, 0.3, 0.03), wood, parent=root, loc=(1.55, 0.85, 1.6))
    for k, (x, c, h) in enumerate([(1.0, "#3A86C8", 0.26), (1.25, "#F0F3F7", 0.2), (1.85, "#E0A030", 0.24), (2.1, "#3FA66B", 0.22)]):
        box("lr_jug%d" % k, (0.14, 0.12, h), _flatmat("lr_jug%d" % k, c, 0.4, coat=0.4), bevel=0.02, parent=root, loc=(x, 0.85, 1.615 + h / 2))
    cyl("lr_basket", 0.24, 0.32, _flatmat("lr_basket", "#5D7FA8", 0.6), r2=0.2, parent=root, loc=(1.6, -0.3, 0.16))
    for k in range(3):
        ball("lr_cloth%d" % k, 0.09, _flatmat("lr_cloth%d" % k, ("#E9E1D2", "#7C8FA6", "#B04A3E")[k], 0.95, bump=(60, 0.2)), scale=(1.3, 1, 0.6), parent=root, loc=(1.55 + 0.07 * k, -0.3 + 0.04 * (k - 1), 0.31))
    box("lr_light", (0.5, 0.5, 0.03), glow_mat("lr_lamp", "#FFF4E0", 3.0), parent=root, loc=(0.4, -0.3, 2.42))
    return L


def set_laundry(L, t, flow=0.0, drip=False, cap=False, t0=0.0):
    """flow 0..1 hot water out of the discharge pipe (steam above the pan); drip = slow drops; cap = red cap on."""
    e = L["pipe_end"]; base = L["root"].location
    L["stream"].hide_render = flow <= 0.01
    L["splash"].hide_render = flow <= 0.01
    if flow > 0.01:
        L["stream"].scale = (1.0, 1.0, max(flow, 0.05))
    for k, s in enumerate(L["steam"]):
        s.hide_render = flow <= 0.01
        u = ((t - t0) * 0.35 + k / 4) % 1.0
        s.location = (e.x - base.x + 0.05 * math.sin(k * 2.1 + t), e.y - base.y + 0.03 * k - 0.05, 0.08 + 0.45 * u)
        s.scale = (0.6 + 1.6 * u,) * 3
    L["drip"].hide_render = not drip
    if drip:
        u = ((t - t0) / 0.9) % 1.0
        z = 0.105 if u < 0.6 else 0.105 - 0.5 * 9.8 * ((u - 0.6) * 0.9) ** 2
        L["drip"].location = (e.x - base.x, e.y - base.y, max(z, 0.05))
    L["cap"].hide_render = not cap


def build_giant_water_heater(font_path=None, loc=WH_LOC):
    """Latch Lab cutaway of a tank water heater (front quarter removed, toward -Y): white jacket, foam, steel tank,
    hot water (colour per frame), two electric elements, dip tube, cold/hot pipes, thermostat box. Next to it a big
    thermometer (column per frame) and inward pressure arrows. Crack lines + steam cloud for the rupture beat."""
    G = {}
    root = G["root"] = empty("giant_wh", loc=loc)
    o = Vector(loc)
    a0, sw = -40.0, 260.0
    R0, H = WH_R, WH_H
    jacket = _flatmat("gwh_jacket", "#E6E9EC", 0.3, coat=0.5)
    foam = _flatmat("gwh_foam", "#E3B84F", 0.9, bump=(80, 0.3))
    tank = _flatmat("gwh_tank", "#3A4A63", 0.35, metal=0.6)
    copper = _flatmat("copper", "#B87333", 0.28, metal=1.0)
    lathe("gwh_jacket", [(R0 - 0.015, 0.06), (R0, 0.06), (R0, H), (R0 - 0.015, H)], jacket, a0=a0, sweep=sw, parent=root)
    lathe("gwh_foam", [(R0 - 0.09, 0.06), (R0 - 0.015, 0.06), (R0 - 0.015, H), (R0 - 0.09, H)], foam, a0=a0, sweep=sw, parent=root)
    lathe("gwh_tank", [(R0 - 0.12, 0.14), (R0 - 0.09, 0.14), (R0 - 0.09, H - 0.08), (R0 - 0.12, H - 0.08)], tank, a0=a0, sweep=sw, parent=root)
    lathe("gwh_tank_b", [(0.0, 0.14), (R0 - 0.12, 0.14), (R0 - 0.12, 0.17), (0.0, 0.17)], tank, a0=a0, sweep=sw, parent=root)
    lathe("gwh_tank_t", [(0.0, H - 0.11), (R0 - 0.12, H - 0.11), (R0 - 0.12, H - 0.08), (0.0, H - 0.08)], tank, a0=a0, sweep=sw, parent=root)
    lathe("gwh_lid", [(0.0, H), (R0, H), (R0 - 0.02, H + 0.03), (0.0, H + 0.03)], jacket, a0=a0, sweep=sw, parent=root)
    lathe("gwh_foam_top", [(0.0, H - 0.08), (R0 - 0.09, H - 0.08), (R0 - 0.09, H), (0.0, H)], foam, a0=a0, sweep=sw, parent=root)
    cyl("gwh_base", R0 + 0.01, 0.06, _flatmat("wh_base", "#9AA0A7", 0.4, metal=0.6), parent=root, loc=(0, 0, 0.03))
    G["water_mat"] = var_mat("gwh_water", "#3F8FC8", emit=0.35, transmission=0.0, rough=0.12)
    G["water"] = lathe("gwh_water", [(0.0, 0.175), (R0 - 0.125, 0.175), (R0 - 0.125, H - 0.115), (0.0, H - 0.115)],
                       G["water_mat"], a0=a0 + 0.5, sweep=sw - 1.0, parent=root)
    G["el_mat"] = var_mat("gwh_el", "#5A2A10", emit=0.0, rough=0.4)
    G["elements"] = []
    ca = R(a0 + sw - 0.5); nrm = Vector((-math.sin(ca), math.cos(ca), 0)) * 0.012
    for k, z in enumerate((0.55, 1.55)):                    # U-shaped elements, half out of the cut face (so they read)
        piv = empty("gwh_el%d" % k, root, (math.cos(ca) * (R0 - 0.1) + nrm.x, math.sin(ca) * (R0 - 0.1) + nrm.y, z), (0, 0, a0 + sw - 0.5 + 180))
        for dz in (-0.035, 0.035):
            cyl("gwh_el_rod", 0.014, 0.42, G["el_mat"], along="x", parent=piv, loc=(0.21, 0, dz))
        torus("gwh_el_u", 0.035, 0.014, G["el_mat"], along="y", parent=piv, loc=(0.42, 0, 0))
        cyl("gwh_el_head", 0.05, 0.05, "steel", along="x", segs=6, parent=piv, loc=(-0.02, 0, 0))
        G["elements"].append(piv)
    cyl("gwh_dip", 0.025, H - 0.45, _flatmat("gwh_dip", "#DADDE0", 0.5), parent=root, loc=(-0.18, 0.12, (H + 0.25) / 2))
    for dx, c in ((-0.18, "#2F6FD6"), (0.18, "#D64A2F")):
        cyl("gwh_pipe", 0.03, 0.8, copper, parent=root, loc=(dx, 0.12, H + 0.4))
        cyl("gwh_band", 0.036, 0.06, _flatmat("band" + c, c, 0.5), parent=root, loc=(dx, 0.12, H + 0.22))
    box("gwh_thermo", (0.2, 0.05, 0.3), _flatmat("wh_cover", "#D9DDE1", 0.4), bevel=0.01, parent=root, loc=(-0.35, -0.47, 1.1), rot=(0, 0, R(-35)))
    # thermometer on a stand (left of the tank)
    th = G["thermo"] = empty("gwh_thermometer", root, (-1.05, -0.35, 0.0))
    box("th_foot", (0.3, 0.3, 0.04), "dark", bevel=0.01, parent=th, loc=(0, 0, 0.02))
    box("th_back", (0.22, 0.04, 1.75), "navy", bevel=0.01, parent=th, loc=(0, 0.06, 1.0))
    glass = _flatmat("th_glass", "#DDE8F0", 0.05, coat=1.0)
    cyl("th_tube", 0.035, 1.45, var_mat("th_glass_a", "#DDE8F0", rough=0.05, alpha=0.18), parent=th, loc=(0, 0, 1.05))
    G["bulb_mat"] = var_mat("th_red", "#E0483A", emit=2.0)
    ball("th_bulb", 0.07, G["bulb_mat"], parent=th, loc=(0, 0, 0.3))
    G["column"] = cyl("th_col", 0.018, 1.0, G["bulb_mat"], parent=th, loc=(0, 0, 0.35), origin="center")
    G["column"].data.transform(Matrix.Translation((0, 0, 0.5)))   # origin at the bottom, scale z = height
    for k in range(11):
        box("th_tick", (0.06 if k % 2 == 0 else 0.035, 0.006, 0.006), "white_glow", parent=th, loc=(0.06, 0.03, 0.4 + k * 0.13))
    G["mark212"] = box("th_212", (0.16, 0.008, 0.012), "amber_glow", parent=th, loc=(0.0, 0.0, therm_z(212) ))
    G["arrows"] = []
    for k in range(6):                                      # inward pressure arrows around the open quarter
        a = R(-90 + (k % 3 - 1) * 28); z = 0.55 + (k // 3) * 1.0
        s_ = (math.cos(a) * (R0 + 0.45), math.sin(a) * (R0 + 0.45), z)
        e_ = (math.cos(a) * (R0 + 0.06), math.sin(a) * (R0 + 0.06), z)
        G["arrows"].append(arrow("gwh_p%d" % k, s_, e_, "amber_soft", r=0.012, head=0.07, parent=root))
    G["cracks"] = []
    for k, (z, ang) in enumerate(((1.35, 28), (1.5, -35), (1.62, 40), (1.78, -25))):  # zig-zag crack on the jacket (left of the cut)
        a = R(203 + (k % 2) * 4)
        G["cracks"].append(box("gwh_crack%d" % k, (0.012, 0.025, 0.2), "amber_glow", parent=root,
                               loc=(math.cos(a) * (R0 + 0.002), math.sin(a) * (R0 + 0.002), z), rot=(R(ang), 0, a)))
    G["steam"] = ball("gwh_steam", 1.0, steam_mat(), parent=root, loc=(0.0, -0.2, 1.4))
    G["steam2"] = ball("gwh_steam2", 1.0, steam_mat(), parent=root, loc=(-0.4, -0.5, 1.0))
    return G


def therm_z(temp_f):
    """Thermometer column top (local z) for a temperature: 60 F at the bulb, 260 F near the top."""
    return 0.38 + (max(60.0, min(270.0, temp_f)) - 60.0) / 200.0 * 1.3


def heat_color(temp_f):
    """Water colour by temperature: cool blue -> warm orange -> superheated red-orange."""
    if temp_f <= 140:
        return mix_hex("#3F8FC8", "#C88A4A", (temp_f - 70) / 70)
    return mix_hex("#C88A4A", "#FF5A1E", (temp_f - 140) / 100)


def set_giant_water_heater(G, t, temp=120.0, power=0.0, arrows=False, crack=0.0, steam=0.0, steam_t0=0.0):
    set_var_mat(G["water_mat"], heat_color(temp), 0.25 + 1.4 * max(0.0, (temp - 160) / 90))
    set_var_mat(G["el_mat"], mix_hex("#3A2A20", "#FF7A1A", power), 6.0 * power)
    G["column"].scale = (1.0, 1.0, max(0.02, therm_z(temp) - 0.35))
    for a in G["arrows"]:
        show(a, arrows)
        if arrows:
            k = G["arrows"].index(a)
            a.scale = (1.0, 1.0, 0.9 + 0.1 * math.sin(t * 6 + k))
    for k, c in enumerate(G["cracks"]):
        c.hide_render = crack <= k / len(G["cracks"])
    for s, f in ((G["steam"], 1.0), (G["steam2"], 0.7)):
        s.hide_render = steam <= 0.01
        s.scale = (0.2 + 1.0 * steam * f,) * 3


def build_giant_tp_valve(dial_png, loc=TP_LOC):
    """Latch Lab teaching model of a T&P relief valve on a cut-open section of the tank top (water slab below).
    Vertical axis: inlet + probe go down into the water, seat at TP_SEAT, disc + stem, spring up to the bonnet,
    test lever on top, side outlet at TP_SEAT+0.1 toward +X with the discharge pipe down to the floor.
    Front quarter of the body cut away (toward -Y). PSI gauge on the slab. Returns dict."""
    V = {}
    root = V["root"] = empty("giant_tp", loc=loc)
    brass = _flatmat("brass", "#B8893A", 0.3, metal=1.0)
    copper = _flatmat("copper", "#B87333", 0.28, metal=1.0)
    # stand + tank-top slab (steel lid over hot water)
    box("tp_stand", (1.0, 0.7, 0.3), "navy", bevel=0.02, parent=root, loc=(0, 0, 0.15))
    V["water_mat"] = var_mat("tp_water", "#3F8FC8", emit=0.35, transmission=0.0, rough=0.12)
    box("tp_water", (0.96, 0.33, 0.46), V["water_mat"], parent=root, loc=(0, 0.165, 0.53))      # back half: probe stands proud of the cut
    box("tp_wall_b", (0.98, 0.33, 0.04), _flatmat("gwh_tank", "#3A4A63", 0.35, metal=0.6), parent=root, loc=(0, -0.165, 0.32))
    box("tp_lid", (1.0, 0.7, 0.05), _flatmat("gwh_tank", "#3A4A63", 0.35, metal=0.6), parent=root, loc=(0, 0, 0.785))
    box("tp_jacket", (1.0, 0.7, 0.03), _flatmat("gwh_jacket", "#E6E9EC", 0.3, coat=0.5), parent=root, loc=(0, 0, 0.825))
    # probe into the hottest water
    V["probe_mat"] = var_mat("tp_probe", "#8C949E", emit=0.0, rough=0.3)
    V["probe"] = cyl("tp_probe", 0.022, 0.48, V["probe_mat"], parent=root, loc=(0, 0, 0.56))
    ball("tp_probe_tip", 0.022, V["probe_mat"], parent=root, loc=(0, 0, 0.32))
    # body: lathe cutaway (opening toward -Y)
    a0, sw = -45.0, 270.0
    lathe("tp_inlet", [(0.035, 0.8), (0.07, 0.8), (0.07, TP_SEAT - 0.04), (0.035, TP_SEAT - 0.04)], brass, a0=a0, sweep=sw, parent=root)
    lathe("tp_body", [(0.06, TP_SEAT - 0.06), (0.17, TP_SEAT - 0.06), (0.17, TP_SEAT + 0.25), (0.11, TP_SEAT + 0.25),
                      (0.11, TP_SEAT + 0.22), (0.145, TP_SEAT + 0.22), (0.145, TP_SEAT - 0.03), (0.06, TP_SEAT - 0.03)],
          brass, a0=a0, sweep=sw, parent=root)
    lathe("tp_bonnet", [(0.07, TP_SEAT + 0.25), (0.11, TP_SEAT + 0.25), (0.11, TP_SEAT + 0.55), (0.0, TP_SEAT + 0.55),
                        (0.0, TP_SEAT + 0.52), (0.085, TP_SEAT + 0.52), (0.085, TP_SEAT + 0.25)], brass, a0=a0, sweep=sw, parent=root)
    torus("tp_seat", 0.06, 0.008, "steel", parent=root, loc=(0, 0, TP_SEAT - 0.03))
    V["disc_root"] = empty("tp_disc_root", root, (0, 0, TP_SEAT))
    cyl("tp_disc", 0.09, 0.03, "rubber", parent=V["disc_root"], loc=(0, 0, -0.012))
    cyl("tp_disc_plate", 0.1, 0.012, "steel", parent=V["disc_root"], loc=(0, 0, 0.01))
    cyl("tp_stem", 0.014, 0.62, "steel", parent=V["disc_root"], loc=(0, 0, 0.31))
    V["spring_mat"] = var_mat("tp_spring", "#C4C9D1", emit=0.0, rough=0.3)
    V["spring_root"] = empty("tp_spring_root", root, (0, 0, TP_SEAT + 0.016), (0, -90, 0))   # helix X axis -> world +Z
    V["spring"] = helix("tp_spring", 0.055, 0.009, 0.0, 0.5, 9, V["spring_mat"], parent=V["spring_root"])
    lpiv = V["lever"] = empty("tp_lever_piv", root, (0, 0, TP_SEAT + 0.6))
    box("tp_lever", (0.03, 0.34, 0.025), "dark", bevel=0.006, parent=lpiv, loc=(0, -0.15, 0.0))
    cyl("tp_lever_pin", 0.014, 0.08, "steel", along="x", parent=lpiv, loc=(0, 0, 0))
    # outlet + discharge pipe
    oz = TP_SEAT + 0.1
    cyl("tp_out", 0.06, 0.18, brass, along="x", parent=root, loc=(0.25, 0, oz))
    cyl("tp_pipe_h", 0.05, 0.26, copper, along="x", parent=root, loc=(0.46, 0, oz))
    ball("tp_elbow", 0.05, copper, parent=root, loc=(0.59, 0, oz))
    cyl("tp_pipe_v", 0.05, oz - 0.16, copper, parent=root, loc=(0.59, 0, (oz + 0.16) / 2))
    cyl("tp_drain", 0.14, 0.01, "dark", parent=root, loc=(0.59, 0, 0.005))
    V["path"] = [Vector((0.0, -0.02, TP_SEAT + 0.02)), Vector((0.12, 0, oz)), Vector((0.59, 0, oz)), Vector((0.59, 0, 0.16)), Vector((0.59, 0, 0.02))]
    V["drops"] = [ball("tp_drop%d" % k, 0.03, var_mat("tp_drop", "#FF8A3A", emit=1.0), parent=root, loc=(0, 0, 0)) for k in range(16)]
    V["puffs"] = [ball("tp_puff%d" % k, 0.08, steam_mat(), parent=root, loc=(0.59, 0, 0.1)) for k in range(4)]
    V["gauge"] = build_gauge(dial_png, (loc[0] - 0.33, loc[1] - 0.1, 1.06), value=0.3, scale=1.3)
    return V



def _poly_at(pts, u):
    L_ = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]; tot = sum(L_); d = u * tot
    for i, l in enumerate(L_):
        if d <= l:
            return pts[i].lerp(pts[i + 1], d / max(l, 1e-6))
        d -= l
    return pts[-1]


def set_giant_tp_valve(V, t, temp=120.0, psi=60.0, lift=0.0, flow=0.0, spring_hi=False, probe_hi=False, t0=0.0):
    set_var_mat(V["water_mat"], heat_color(temp), 0.25 + 1.4 * max(0.0, (temp - 160) / 90))
    V["disc_root"].location = (0, 0, TP_SEAT + 0.07 * lift)
    V["spring_root"].location = (0, 0, TP_SEAT + 0.016 + 0.07 * lift)
    V["spring"].scale = ((0.5 - 0.07 * lift) / 0.5, 1.0, 1.0)
    V["lever"].rotation_euler = (R(-8 * lift), 0, 0)
    set_var_mat(V["spring_mat"], "#F59E0B" if spring_hi else "#C4C9D1", 3.0 if spring_hi else 0.0)
    set_var_mat(V["probe_mat"], "#F59E0B" if probe_hi else "#8C949E", 3.0 if probe_hi else 0.0)
    piv = next(c for c in V["gauge"].children if c.name.startswith("needle_pivot"))
    piv.rotation_euler = (0, R(-135 + 270 * max(0.0, min(1.0, psi / 160.0))), 0)
    for k, d in enumerate(V["drops"]):
        d.hide_render = flow <= 0.01
        if flow > 0.01:
            u = ((t - t0) * 0.9 + k / len(V["drops"])) % 1.0
            d.location = _poly_at(V["path"], u) + Vector((0.0, 0.0, 0.0))
    for k, p in enumerate(V["puffs"]):
        p.hide_render = flow <= 0.01
        u = ((t - t0) * 0.4 + k / 4) % 1.0
        p.location = (0.59 + 0.12 * math.sin(k * 1.7), -0.05 * k, 0.08 + 0.4 * u)
        p.scale = (0.6 + 1.8 * u,) * 3


def build_mini_house(font_path=None, loc=MH_LOC):
    """Model house (1:10) on a plinth with a tiny water heater inside, for the 'like a rocket, through a roof' beat."""
    Hm = {}
    root = Hm["root"] = empty("mini_house", loc=loc)
    box("mh_plinth", (1.2, 1.7, MH_PLINTH), "navy", bevel=0.02, parent=root, loc=(0, -0.25, MH_PLINTH / 2))
    box("mh_trim", (1.22, 1.72, 0.02), "steel", parent=root, loc=(0, -0.25, MH_PLINTH))
    hz = empty("mh_scale", root, (0, 0, MH_PLINTH + 0.01)); hz.scale = (0.1, 0.1, 0.1)
    build_house("mh", (0, 0, 0), parent=hz)
    box("mh_lawn", (1.15, 1.65, 0.005), _flatmat("mh_lawn", "#4E7A3A", 0.9, bump=(60, 0.2)), parent=root, loc=(0, -0.25, MH_PLINTH + 0.005))
    Hm["tank"] = empty("mh_tank", root, (-0.15, 0.1, MH_PLINTH + 0.03))
    cyl("mh_tank_body", 0.06, 0.22, _flatmat("wh_jacket", "#E6E9EC", 0.32, coat=0.5), parent=Hm["tank"], loc=(0, 0, 0.11))
    cyl("mh_tank_top", 0.05, 0.025, "steel", parent=Hm["tank"], loc=(0, 0, 0.23))
    cyl("mh_tank_band", 0.062, 0.03, "amber_paint", parent=Hm["tank"], loc=(0, 0, 0.16))
    Hm["trail"] = [ball("mh_trail%d" % k, 0.05, steam_mat(), parent=root, loc=(0, 0, 0)) for k in range(10)]
    Hm["shards"] = [box("mh_shard%d" % k, (0.06, 0.05, 0.012), _flatmat("roof_3A3F47", "#3A3F47", 0.9), parent=root, loc=(0, 0, 0)) for k in range(8)]
    return Hm


def set_mini_house(Hm, t, t_launch=None):
    tank = Hm["tank"]; base_z = MH_PLINTH + 0.03
    roof_z = MH_PLINTH + 0.01 + 0.3 + 0.24
    if t_launch is None or t < t_launch:
        tank.location = (-0.15, 0.1, base_z); tank.rotation_euler = (0, 0, 0)
        for o in Hm["trail"] + Hm["shards"]:
            o.hide_render = True
        return
    dt = t - t_launch
    z = base_z + MH_V0 * dt + MH_A * dt * dt
    tank.location = (-0.15 + 0.05 * dt, 0.1, z); tank.rotation_euler = (R(12 * dt), R(20 * dt), 0)
    for k, s in enumerate(Hm["trail"]):
        u = k / len(Hm["trail"])
        tz = base_z + max(0.0, z - 0.12 - base_z) * u
        s.hide_render = z - base_z < 0.15
        s.location = (-0.15 + 0.05 * dt * u + 0.02 * math.sin(k * 2.3), 0.1, tz)
        s.scale = (0.8 + 1.6 * (1 - u) * min(1.0, dt),) * 3
    t_roof = math.sqrt(max(0.0, (roof_z - base_z) / MH_A + (MH_V0 / (2 * MH_A)) ** 2)) - MH_V0 / (2 * MH_A)
    for k, sh in enumerate(Hm["shards"]):
        d = dt - t_roof
        sh.hide_render = d < 0
        if d >= 0:
            a = 2 * math.pi * k / len(Hm["shards"])
            sh.location = (-0.15 + math.cos(a) * 0.5 * d, 0.1 + math.sin(a) * 0.5 * d, roof_z + 0.8 * d - 2.0 * d * d)
            sh.rotation_euler = (R(300 * d + k * 40), R(200 * d), R(k * 45))


# ---------------------------------------------------------------- escalator (018)

ML_LOC = (320.0, 0.0, 0.0)          # mall atrium set origin; escalators run up toward +Y, lower comb at local y = 0
ML_RISE = 4.2                       # floor-to-floor rise in the mall (m)
EM_LOC = (-1.55, 1.25, 0.0)         # Latch Lab escalator teaching model root (world); runs up toward +X
EM_SCALE = 0.42
ESC_PITCH = 0.4                     # step pitch along the chain (m)


def esc_loop(rise, flat=1.0, ang=30.0, R1=1.0, R2=1.2, ext=0.55, rs=0.36, n=10):
    """Closed step-chain path in the local YZ plane (y forward/up the escalator). Top run: hidden flat under the
    lower landing (ext), flat run to the comb at y=0, landing flat, concave arc, incline, convex arc, upper flat,
    upper comb at y=Yhi, hidden flat (ext), turnaround around the drive sprocket (radius rs), return run 2*rs
    below, turnaround around the tension sprocket. Returns (pts, flips, info). flips: 0 top run, 1 return run."""
    a = math.radians(ang)
    top = [(-ext, 0.0), (0.0, 0.0)]
    top.append((flat, 0.0))
    for i in range(1, n + 1):
        u = a * i / n
        top.append((flat + R1 * math.sin(u), R1 * (1 - math.cos(u))))
    y1, z1 = top[-1]
    dz2, dy2 = R2 * (1 - math.cos(a)), R2 * math.sin(a)
    dz = rise - z1 - dz2
    dy = dz / math.tan(a)
    y2, z2 = y1 + dy, z1 + dz
    top.append((y2, z2))
    for i in range(1, n + 1):
        u = a * (1 - i / n)
        top.append((y2 + dy2 - R2 * math.sin(u), rise - R2 * (1 - math.cos(u))))
    ytop = top[-1][0]
    yhi = ytop + flat
    top += [(yhi, rise), (yhi + ext, rise)]
    pts, flips = [], []
    for p in top:
        pts.append(p); flips.append(0.0)
    # upper turnaround (clockwise seen from +X: forward then down and back)
    cy, cz = yhi + ext, rise - rs
    for i in range(1, 2 * n + 1):
        u = math.pi * i / (2 * n)
        pts.append((cy + rs * math.sin(u), cz + rs * math.cos(u))); flips.append(i / (2 * n))
    ret = [(y, z - 2 * rs) for y, z in reversed(top)]
    for p in ret[1:]:
        pts.append(p); flips.append(1.0)
    cy, cz = -ext, -rs
    for i in range(1, 2 * n):
        u = math.pi * i / (2 * n)
        pts.append((cy - rs * math.sin(u), cz - rs * math.cos(u))); flips.append(1 - i / (2 * n))
    info = {"yhi": yhi, "ytop": ytop, "rise": rise, "flat": flat, "ext": ext, "rs": rs, "y_inc0": y1, "y_inc1": y2 + dy2,
            "top_n": len(top), "ang": ang, "lo_c": (-ext, -rs), "hi_c": (yhi + ext, rise - rs)}
    return pts, flips, info


class _Loop:
    """Arc-length lookup on a closed polyline with a per-vertex scalar."""
    def __init__(self, pts, vals):
        self.P = [Vector((0.0, p[0], p[1])) for p in pts]
        self.V = list(vals)
        self.cum = [0.0]
        for i in range(len(self.P)):
            self.cum.append(self.cum[-1] + (self.P[(i + 1) % len(self.P)] - self.P[i]).length)
        self.L = self.cum[-1]

    def at(self, s):
        import bisect
        s %= self.L
        i = min(max(bisect.bisect_right(self.cum, s) - 1, 0), len(self.P) - 1)
        j = (i + 1) % len(self.P)
        seg = self.cum[i + 1] - self.cum[i]
        u = (s - self.cum[i]) / seg if seg else 0.0
        p = self.P[i].lerp(self.P[j], u)
        v = self.V[i] + (self.V[j] - self.V[i]) * u
        tng = (self.P[j] - self.P[i]).normalized() if seg else Vector((0, 1, 0))
        return p, v, tng


def _bm_box(bm, size, center, rx=0.0):
    m = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rx, 4, "X") @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0)))
    bmesh.ops.create_cube(bm, size=1, matrix=m)


def _step_meshes(width, depth=0.39, riser=0.21, ncleat=None):
    """One escalator step built once (cleated tread + riser + yellow edge strips), shared by linked copies.
    Origin = front (nose) edge centre at tread top; tread runs back toward -Y; riser hangs at the back edge."""
    alu = _flatmat("esc_alu", "#A9AFB7", 0.32, metal=0.9)
    yelm = _flatmat("esc_yellow", "#F2C230", 0.45, coat=0.3)
    bm = bmesh.new()
    _bm_box(bm, (width, depth, 0.03), (0, -depth / 2, -0.03))
    nc = ncleat or max(8, int(width / 0.045))
    for k in range(nc):
        x = -width / 2 + width * (k + 0.5) / nc
        _bm_box(bm, (width / nc * 0.45, depth - 0.02, 0.012), (x, -depth / 2, -0.008))
    _bm_box(bm, (width, 0.012, riser), (0, -depth + 0.006, -riser / 2))
    nr = max(6, nc // 2)
    for k in range(nr):
        x = -width / 2 + width * (k + 0.5) / nr
        _bm_box(bm, (width / nr * 0.4, 0.008, riser - 0.03), (x, -depth - 0.0005, -riser / 2))
    me_b = bpy.data.meshes.new("esc_step_body"); bm.to_mesh(me_b); bm.free(); me_b.materials.append(alu)
    bm = bmesh.new()
    _bm_box(bm, (width, 0.045, 0.004), (0, -0.0225, 0.0))
    _bm_box(bm, (0.04, depth, 0.004), (-width / 2 + 0.02, -depth / 2, 0.0))
    _bm_box(bm, (0.04, depth, 0.004), (width / 2 - 0.02, -depth / 2, 0.0))
    me_y = bpy.data.meshes.new("esc_step_yellow"); bm.to_mesh(me_y); bm.free(); me_y.materials.append(yelm)
    return me_b, me_y


def _comb(name, parent, loc, width, flip=False):
    """Comb plate: aluminium plate with teeth reaching over the step cleats. Faces +Y (teeth toward +Y) unless flip."""
    alu = _flatmat("esc_comb", "#B9BEC5", 0.3, metal=0.9)
    yel = _flatmat("esc_yellow", "#F2C230", 0.45, coat=0.3)
    root = empty(name, parent, loc, (0, 0, 180 if flip else 0))
    box(name + "_plate", (width, 0.16, 0.025), alu, parent=root, loc=(0, -0.08, 0.012))
    box(name + "_band", (width, 0.03, 0.004), yel, parent=root, loc=(0, -0.03, 0.026))
    nt = max(8, int(width / 0.045))
    for k in range(nt):
        x = -width / 2 + width * (k + 0.5) / nt
        box(name + "_t", (width / nt * 0.42, 0.075, 0.012), alu, parent=root, loc=(x, 0.035, 0.008), rot=(R(-8), 0, 0))
    return root


def build_escalator(name, parent=None, loc=(0, 0, 0), rot_z=0.0, rise=ML_RISE, width=1.0, flat=1.0, ext=0.55,
                    font_path=None, cutaway=False, truss=True, deck=True):
    """Escalator running up toward local +Y. Step chain loop with linked-copy steps (top run horizontal, return
    run inverted), comb plates at both landings (lower comb at y=0), landing plates, steel skirt panels, glass
    balustrades with black handrails, newels with red STOP buttons, stainless deck / truss cladding.
    cutaway=True leaves the +X side open (no skirt/glass/cladding there) for the Latch Lab model."""
    E = {"width": width}
    root = E["root"] = empty(name, parent, loc, (0, 0, rot_z))
    pts, flips, info = esc_loop(rise, flat=flat, ext=ext)
    E["info"] = info; E["loop"] = _Loop(pts, flips)
    E["top"] = _Loop(pts[:info["top_n"]] + pts[info["top_n"] - 1:info["top_n"]], [0] * (info["top_n"] + 1))
    body, yel = _step_meshes(width)
    alu_d = _flatmat("esc_alu_dark", "#5E646C", 0.45, metal=0.8)
    n = int(E["loop"].L / ESC_PITCH)
    E["pitch"] = E["loop"].L / n
    E["steps"] = []
    for k in range(n):
        st = empty("%s_step%02d" % (name, k), root)
        for me, nm in ((body, "b"), (yel, "y")):
            o = link(bpy.data.objects.new("%s_s%02d%s" % (name, k, nm), me)); o.parent = st
        for sx in (-1, 1):                                    # step wheels
            cyl("%s_sw%02d" % (name, k), 0.035, 0.025, "rubber", along="x", parent=st, loc=(sx * (width / 2 + 0.03), -0.36, -0.17), segs=16)
        E["steps"].append(st)
    yhi = info["yhi"]
    plate = _flatmat("esc_landing", "#7C838C", 0.35, metal=0.9, bump=(70, 0.25))
    for k, (y0, z0, sgn) in enumerate(((0.0, 0.0, -1), (yhi, rise, 1))):
        pl = box("%s_landing%d" % (name, k), (width + 0.36, 1.2, 0.03), plate, parent=root, loc=(0, y0 + sgn * 0.6 + (-0.16 if sgn < 0 else 0.16), z0 + 0.015))
        for j in range(5):
            box("%s_lgroove%d" % (name, k), (width + 0.34, 0.01, 0.002), alu_d, parent=root, loc=(0, y0 + sgn * (0.3 + 0.18 * j) + (-0.16 if sgn < 0 else 0.16), z0 + 0.031))
    E["comb_lo"] = _comb(name + "_comb_lo", root, (0, -0.01, 0.0), width)
    E["comb_hi"] = _comb(name + "_comb_hi", root, (0, yhi + 0.01, rise), width, flip=True)
    E["comb_lo_y"] = -0.01
    # skirt, balustrade, handrail along the top-run profile
    top = [p for p in pts[:info["top_n"]] if -0.3 <= p[0] <= yhi + 0.3]
    steel = _flatmat("esc_skirt", "#C4CAD2", 0.22, metal=1.0)
    glass = _flatmat("esc_glass", "#BFD8E6", 0.04, coat=1.0)
    m, nt_, b = _mat("LL_esc_glass_t")
    b.inputs["Base Color"].default_value = lin("#D7E8F0"); b.inputs["Roughness"].default_value = 0.02
    b.inputs["Alpha"].default_value = 0.18; b.inputs["Coat Weight"].default_value = 1.0
    glass = m
    sides = (-1,) if cutaway else (-1, 1)
    E["skirt_pts"] = top
    for sx in sides:
        x = sx * (width / 2 + 0.006)
        _ribbon_wall("%s_skirt%d" % (name, sx), top, x, 0.02, 0.28, steel, root)
        _ribbon_wall("%s_deck%d" % (name, sx), top, x + sx * 0.08, 0.27, 0.33, _flatmat("esc_deckcap", "#A8AEB6", 0.25, metal=1.0), root, thick=0.16)
        _ribbon_wall("%s_glass%d" % (name, sx), top, x + sx * 0.1, 0.33, 0.98, glass, root, thick=0.012)
        hr = [(x + sx * 0.1, y, z + 1.02) for y, z in top]
        _curve("%s_rail%d" % (name, sx), hr, 0.035, "rubber", parent=root)
        for k, (y0, z0, sgn) in enumerate(((top[0][0], top[0][1], -1), (top[-1][0], top[-1][1], 1))):
            tr = torus("%s_newel%d%d" % (name, sx, k), 0.34, 0.035, "rubber", along="x", parent=root, loc=(x + sx * 0.1, y0 + sgn * 0.0, z0 + 0.68))
            box("%s_newelglass%d%d" % (name, sx, k), (0.012, 0.6, 0.62), glass, parent=root, loc=(x + sx * 0.1, y0 + sgn * 0.12, z0 + 0.66))
            box("%s_newelbase%d%d" % (name, sx, k), (0.17, 0.75, 0.33), _flatmat("esc_deckcap", "#A8AEB6", 0.25, metal=1.0), parent=root, loc=(x + sx * 0.08, y0 + sgn * 0.2, z0 + 0.165))
    # red STOP buttons on the right-hand newel base at both landings (US: right side facing the newel)
    E["stop_btn"] = []
    for k, (y0, z0, sgn) in enumerate(((top[0][0], top[0][1], -1), (top[-1][0], top[-1][1], 1))):
        sx = -1 if cutaway else 1
        bx = sx * (width / 2 + 0.006) + sx * 0.08
        pr = empty("%s_stop%d" % (name, k), root, (bx - sx * 0.0, y0 + sgn * 0.42, z0 + 0.2), (0, 0, 0))
        box("%s_stopplate%d" % (name, k), (0.012 if True else 0.1, 0.12, 0.14), _flatmat("esc_yellow", "#F2C230", 0.45, coat=0.3), parent=pr, loc=(-sx * 0.088, 0, 0))
        btn = cyl("%s_stopbtn%d" % (name, k), 0.035, 0.03, glow_mat("esc_red_btn", "#D3222A", 0.6), along="x", parent=pr, loc=(-sx * 0.105, 0, 0.0), segs=24)
        E["stop_btn"].append(btn)
        if font_path:
            text("%s_stoptxt%d" % (name, k), "STOP", 0.028, "white", font_path, extrude=0.001, parent=pr, loc=(-sx * 0.095, 0, -0.052), rot=(R(90), 0, R(-90 * sx)))
    if deck:                                                      # cladding under the incline (soffit) + side panels
        clad = _flatmat("esc_clad", "#B7BDC5", 0.3, metal=1.0)
        for sx in sides:
            _ribbon_wall("%s_side%d" % (name, sx), top, sx * (width / 2 + 0.2), -1.1, 0.33, clad, root, thick=0.03)
        if not cutaway:
            _soffit(name + "_soffit", top, width + 0.42, 1.1, clad, root)
    return E


def _ribbon_wall(name, prof, x, z0, z1, material, parent, thick=0.01):
    """Vertical wall in the YZ plane at local x following a (y, z) profile, from z+z0 to z+z1."""
    bm = bmesh.new()
    rows = []
    for y, z in prof:
        rows.append([bm.verts.new((x + dx, y, z + zz)) for dx, zz in ((-thick / 2, z0), (-thick / 2, z1), (thick / 2, z1), (thick / 2, z0))])
    for a, b_ in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((a[j], a[(j + 1) % 4], b_[(j + 1) % 4], b_[j]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(bm, name, material, smooth_angle=30, parent=parent)


def _soffit(name, prof, width, drop, material, parent):
    bm = bmesh.new()
    rows = [[bm.verts.new((sx * width / 2, y, z - drop)) for sx in (-1, 1)] for y, z in prof]
    for a, b_ in zip(rows, rows[1:]):
        bm.faces.new((a[0], a[1], b_[1], b_[0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(bm, name, material, smooth_angle=30, parent=parent)


def set_escalator(E, s, lift=None):
    """Place every step for chain travel s (m). Steps ride horizontal on the top run and flip on the turnarounds."""
    lp = E["loop"]
    for k, st in enumerate(E["steps"]):
        p, f, tng = lp.at(s + k * E["pitch"])
        st.location = p
        st.rotation_euler = (math.pi * f, 0, 0) if f < 0.999 else (math.pi, 0, 0)


def esc_travel(t, speed, stops=(), decel=0.9):
    """Chain travel at time t for constant speed with optional stops: list of (t_stop, decel m/s2) or (t_stop,)."""
    s = speed * t
    for st_ in stops:
        t0 = st_[0]; d = st_[1] if len(st_) > 1 else decel
        if t > t0:
            tstop = speed / d
            dt = min(t - t0, tstop)
            s = speed * t0 + speed * dt - 0.5 * d * dt * dt
            break
    return s


def esc_point(E, y, z_off=0.0):
    """World point on the top-run tread surface at local y (for Rivet / props riding the steps)."""
    info = E["info"]; top = E["skirt_pts"]
    for (y0, z0), (y1, z1) in zip(top, top[1:]):
        if y0 <= y <= y1:
            u = (y - y0) / (y1 - y0) if y1 > y0 else 0.0
            zz = z0 + (z1 - z0) * u
            break
    else:
        zz = top[0][1] if y < top[0][0] else top[-1][1]
    return E["root"].matrix_world @ Vector((0, y, zz + z_off))


def tread_z(E, y):
    """Height of the step tread under local y (stair-stepped on the incline)."""
    lp = E["top"]; best = None
    for st in E["steps"]:
        p = st.location
        if st.rotation_euler[0] < 0.1 and p.y - 0.39 <= y <= p.y:
            best = p.z if best is None else max(best, p.z)
    return best if best is not None else esc_point(E, y).z - E["root"].matrix_world.translation.z


def build_mall(font_path=None, loc=ML_LOC):
    """Two-level US shopping-mall atrium (no store names): polished tile floor, upper floor slab with glass
    railings at z = ML_RISE, storefronts with lit windows, columns, planters, benches and a skylight. An up
    escalator (x = +0.8) and a down escalator (x = -0.8) side by side. Returns dict with both escalators."""
    M = {}
    root = M["root"] = empty("mall", loc=loc)
    tile = _flatmat("ml_tile", "#D8D4CC", 0.12, coat=0.6, bump=(6, 0.04))
    slabm = _flatmat("ml_slab", "#E9E6E0", 0.5)
    rail = _flatmat("esc_skirt", "#C4CAD2", 0.22, metal=1.0)
    m, nt_, b = _mat("LL_ml_rail_glass")
    b.inputs["Base Color"].default_value = lin("#D7E8F0"); b.inputs["Roughness"].default_value = 0.02
    b.inputs["Alpha"].default_value = 0.2; b.inputs["Coat Weight"].default_value = 1.0
    rglass = m
    box("ml_floor", (40, 40, 0.1), tile, parent=root, loc=(0, 4, -0.05))
    for k in range(-10, 11):                                    # tile joints
        box("ml_jx", (0.01, 40, 0.002), _flatmat("ml_joint", "#B9B4AA", 0.4), parent=root, loc=(k * 1.2, 4, 0.001))
        box("ml_jy", (40, 0.01, 0.002), _flatmat("ml_joint", "#B9B4AA", 0.4), parent=root, loc=(0, 4 + k * 1.2, 0.001))
    up = M["up"] = build_escalator("esc_up", root, (0.8, 0.0, 0.0), 0.0, ML_RISE, 1.0, font_path=font_path)
    dn = M["down"] = build_escalator("esc_dn", root, (-0.8, 0.0, 0.0), 0.0, ML_RISE, 1.0, font_path=font_path)
    yhi = up["info"]["yhi"]; M["yhi"] = yhi
    box("ml_mid", (0.42, yhi + 0.4, 0.05), _flatmat("esc_deckcap", "#A8AEB6", 0.25, metal=1.0), parent=root, loc=(0, yhi / 2, -9))
    # upper floor slab (beyond the upper landing) and side balconies
    box("ml_upper", (40, 14, 0.5), slabm, parent=root, loc=(0, yhi + 0.4 + 7, ML_RISE - 0.25))
    box("ml_upper_tile", (40, 14, 0.02), tile, parent=root, loc=(0, yhi + 0.4 + 7, ML_RISE + 0.01))
    for sx in (-1, 1):
        box("ml_balc%d" % sx, (6, yhi + 1, 0.5), slabm, parent=root, loc=(sx * 7.0, yhi / 2, ML_RISE - 0.25))
        box("ml_balct%d" % sx, (6, yhi + 1, 0.02), tile, parent=root, loc=(sx * 7.0, yhi / 2, ML_RISE + 0.01))
        box("ml_balcg%d" % sx, (0.02, yhi + 1, 1.0), rglass, parent=root, loc=(sx * 4.02, yhi / 2, ML_RISE + 0.5))
        box("ml_balcr%d" % sx, (0.06, yhi + 1, 0.05), rail, parent=root, loc=(sx * 4.02, yhi / 2, ML_RISE + 1.02))
    for x0, x1 in ((-4.0, -1.45), (1.45, 4.0)):                  # upper edge railing beside the escalator heads
        box("ml_edgeg", (x1 - x0, 0.02, 1.0), rglass, parent=root, loc=((x0 + x1) / 2, yhi + 0.42, ML_RISE + 0.5))
        box("ml_edger", (x1 - x0, 0.06, 0.05), rail, parent=root, loc=((x0 + x1) / 2, yhi + 0.42, ML_RISE + 1.02))
    # storefronts both levels, both sides (lit windows, no names)
    cols = ["#F3D9A4", "#CFE3F2", "#F2C7C0", "#DDEFD5", "#F0E3C8", "#D9D2F0"]
    k = 0
    for sx in (-1, 1):
        for lv, z0 in ((0, 0.0), (1, ML_RISE)):
            for j in range(-1, 4):
                y = -2.0 + j * 3.2
                x = sx * 10.0 if lv == 0 else sx * 10.0
                box("ml_shopwall%d" % k, (0.3, 3.2, 3.6), _flatmat("ml_shopwall", "#3B4452", 0.6), parent=root, loc=(x, y, z0 + 1.8))
                box("ml_win%d" % k, (0.05, 2.6, 2.4), glow_mat("ml_win%d" % (k % 6), cols[k % 6], 1.6), parent=root, loc=(x - sx * 0.17, y, z0 + 1.45))
                box("ml_awn%d" % k, (0.25, 2.8, 0.25), glow_mat("ml_awn", "#FFF2DA", 2.2), parent=root, loc=(x - sx * 0.22, y, z0 + 3.0))
                k += 1
        for j in range(-1, 4):
            cyl("ml_col%d%d" % (sx, j), 0.22, ML_RISE * 2 + 1, _flatmat("ml_col", "#EEEBE5", 0.4), parent=root, loc=(sx * 4.6, -2.0 + j * 3.2, ML_RISE + 0.5))
    box("ml_ceiling", (40, 40, 0.2), slabm, parent=root, loc=(0, 4, ML_RISE * 2 + 1.1))
    box("ml_sky", (6, 12, 0.05), glow_mat("ml_skylight", "#EAF3FF", 3.0), parent=root, loc=(0, 3.5, ML_RISE * 2 + 0.98))
    for j, (x, y) in enumerate(((-3.6, -3.4), (3.6, -3.4), (-3.4, 4.5), (3.4, 4.5))):
        cyl("ml_planter%d" % j, 0.45, 0.55, _flatmat("ml_planter", "#5A606A", 0.5), parent=root, loc=(x, y, 0.275))
        for q in range(5):
            ball("ml_leaf%d%d" % (j, q), 0.28, _flatmat("ml_leaf", "#3E7A3C", 0.8, bump=(40, 0.3)), scale=(1, 1, 1.4), parent=root,
                 loc=(x + 0.18 * math.cos(q * 1.3), y + 0.18 * math.sin(q * 1.3), 0.75 + 0.08 * q))
    for j, y in enumerate((-4.0, 6.0)):
        box("ml_bench%d" % j, (1.6, 0.45, 0.06), _flatmat("ml_bench", "#9C6B43", 0.5), parent=root, loc=(-3.2, y, 0.45))
    return M


# ---- Latch Lab teaching model: escalator with motor, brake and safety switches (scaled by EM_SCALE)

def _switch(name, parent, loc, rot=(0, 0, 0), size=(0.12, 0.08, 0.1)):
    """Safety switch: dark body, highlight shell, status LED (green/red), lever."""
    S = {}
    root = S["root"] = empty(name, parent, loc, rot)
    S["body"] = box(name + "_body", size, "dark", bevel=0.01, parent=root)
    S["hi"] = box(name + "_hi", tuple(v + 0.02 for v in size), "amber_soft", bevel=0.012, parent=root)
    S["hi"].hide_render = True
    S["led_m"] = var_mat(name + "_led", "#2BD36B", emit=4.0)
    S["led"] = ball(name + "_ledb", 0.022, S["led_m"], parent=root, loc=(0, -size[1] / 2 - 0.01, size[2] * 0.25))
    S["lever"] = empty(name + "_lev", root, (0, -size[1] / 2, -size[2] * 0.2))
    box(name + "_levb", (0.02, 0.012, 0.12), "steel", parent=S["lever"], loc=(0, -0.01, -0.05))
    return S


def set_switch(S, ok=True, hi=False, trip=0.0, show_led=True):
    set_var_mat(S["led_m"], "#2BD36B" if ok else "#FF2E2E", 4.0 if show_led else 0.0)
    S["hi"].hide_render = not hi
    S["lever"].rotation_euler = (R(-35 * trip), 0, 0)


def build_escalator_model(font_path=None, loc=EM_LOC):
    """Latch Lab teaching model of an escalator (scale EM_SCALE, runs up toward world +X, open side facing the
    camera at -Y): see-through truss, step chain loop with steps, drive and tension sprockets, motor + gearbox,
    drum brake (two shoes on arms, closing spring, power-held electromagnet), controller and power wiring, and the
    safety switches: comb (both ends), skirt, broken chain, missing step, overspeed. On a navy plinth."""
    G = {}
    base = G["base"] = empty("esc_model", loc=loc)
    box("em_plinth", (4.2, 0.9, 0.24), "navy", bevel=0.02, parent=base, loc=(1.6, 0.0, 0.12))
    box("em_trim", (4.22, 0.92, 0.02), "steel", parent=base, loc=(1.6, 0.0, 0.24))
    sc_ = G["scale"] = empty("em_scale", base, (0, 0, 0.24 + 1.42 * EM_SCALE), (0, 0, -90))
    sc_.scale = (EM_SCALE,) * 3
    E = G["E"] = build_escalator("em", sc_, (0, 0, 0), 0.0, 2.4, 1.0, flat=0.8, ext=0.55, font_path=font_path, cutaway=True, deck=False)
    info = E["info"]
    # see-through truss on the camera side (+X local) and solid back panel
    xr = 0.62
    top = E["skirt_pts"]
    _ribbon_wall("em_truss_back", top, -0.75, -1.35, 0.3, _flatmat("em_back", "#1A2A44", 0.6), sc_, thick=0.03)
    for i in range(0, len(top) - 1, 2):
        y, z = top[i]
        cyl("em_post%d" % i, 0.018, 1.35, "xray_dim", parent=sc_, loc=(xr, y, z - 0.68))
    _curve("em_chord_top", [(xr, y, z + 0.0) for y, z in top], 0.02, "xray", parent=sc_)
    _curve("em_chord_bot", [(xr, y, z - 1.35) for y, z in top], 0.02, "xray", parent=sc_)
    _ribbon_wall("em_skirt_x", top, 0.506, 0.02, 0.28, "xray_dim", sc_, thick=0.01)
    # step chain on the camera side
    lp = E["loop"]
    n = int(lp.L / 0.2)
    G["chain_pitch"] = lp.L / n
    G["links"] = []
    cm = var_mat("em_chain", "#2A2E35", emit=0.0, rough=0.4)
    G["chain_m"] = cm
    for k in range(n):
        o = empty("em_link%03d" % k, sc_)
        box("em_lp%03d" % k, (0.02, 0.2, 0.05), cm, bevel=0.008, parent=o, loc=(0, -0.1, 0))
        cyl("em_lr%03d" % k, 0.03, 0.05, "steel", along="x", parent=o, segs=12)
        G["links"].append(o)
    G["chain_x"] = 0.56
    # sprockets
    G["sprockets"] = []
    for nm, (cy, cz) in (("hi", info["hi_c"]), ("lo", info["lo_c"])):
        sp = empty("em_spr_" + nm, sc_, (0.58, cy, cz))
        cyl("em_spr_disc_" + nm, info["rs"] - 0.02, 0.04, "steel", along="x", parent=sp, segs=48)
        cyl("em_spr_hub_" + nm, 0.08, 0.1, "dark", along="x", parent=sp, segs=24)
        for j in range(14):
            a = 2 * math.pi * j / 14
            box("em_spr_t_" + nm, (0.04, 0.06, 0.06), "steel", parent=sp, loc=(0, (info["rs"] + 0.005) * math.cos(a), (info["rs"] + 0.005) * math.sin(a)), rot=(a, 0, 0))
        cyl("em_spr_axle_" + nm, 0.035, 1.3, "dark", along="x", parent=sc_, loc=(0.0, cy, cz))
        G["sprockets"].append(sp)
    # motor, gearbox, drum brake beyond the upper turnaround
    hy, hz = info["hi_c"]
    my, mz = hy + 0.95, hz - 0.35
    G["motor_c"] = (my, mz)
    mot = G["motor"] = empty("em_motor", sc_, (0.15, my, mz))
    cyl("em_mot_body", 0.24, 0.55, _flatmat("em_motor", "#2E4E86", 0.35, coat=0.5), along="x", parent=mot, segs=40)
    for j in range(10):
        box("em_mot_fin", (0.5, 0.02, 0.05), "dark", parent=mot, loc=(0, 0, 0.245), rot=(2 * math.pi * j / 10, 0, 0))
    box("em_gearbox", (0.4, 0.42, 0.42), "dark", bevel=0.03, parent=sc_, loc=(0.15, my - 0.42, mz + 0.05))
    cyl("em_shaft", 0.03, 0.55, "steel", along="x", parent=sc_, loc=(0.6, my, mz))
    # drive chain from gearbox sprocket to main sprocket (simple loop curve)
    dc = [(0.62, my - 0.42 + 0.15 * math.cos(a), mz + 0.05 + 0.15 * math.sin(a)) for a in [i * math.pi / 8 for i in range(17)]]
    _curve("em_drivechain", [(0.66, my - 0.42, mz + 0.2), (0.66, hy + 0.1, hz + 0.32), (0.66, hy + 0.1, hz - 0.32), (0.66, my - 0.42, mz - 0.1)], 0.018, "dark", parent=sc_)
    # brake: drum on the motor shaft (camera side), two shoes on arms pivoting below, spring on top, magnet between
    bk = G["brake"] = empty("em_brake", sc_, (0.78, my, mz))
    G["drum"] = cyl("em_drum", 0.2, 0.12, _flatmat("em_drum", "#9DA3AB", 0.3, metal=1.0), along="x", parent=bk, segs=48)
    for j in range(6):
        a = 2 * math.pi * j / 6
        cyl("em_drum_bolt", 0.018, 0.13, "dark", along="x", parent=G["drum"], loc=(0, 0.11 * math.cos(a), 0.11 * math.sin(a)), segs=10)
    G["arms"] = []
    for side in (-1, 1):
        arm = empty("em_arm%d" % side, bk, (0, side * 0.27, -0.34))
        box("em_armbar%d" % side, (0.05, 0.05, 0.72), "steel", bevel=0.01, parent=arm, loc=(0, 0, 0.34))
        shoe = box("em_shoe%d" % side, (0.13, 0.05, 0.24), _flatmat("em_shoe", "#C96A1E", 0.6), bevel=0.01, parent=arm, loc=(0, -side * 0.045, 0.34))
        cyl("em_pivot%d" % side, 0.03, 0.08, "dark", along="x", parent=arm, segs=16)
        G["arms"].append((arm, side, shoe))
    G["spring"] = helix("em_spring", 0.05, 0.012, -0.36, 0.36, 7, _flatmat("em_spring", "#D9DEE4", 0.25, metal=1.0), parent=bk, loc=(0, 0, 0))
    G["spring"].rotation_euler = (0, 0, R(90)); G["spring"].location = (0.0, 0.0, 0.43)
    G["spring_hi"] = helix("em_spring_hi", 0.056, 0.016, -0.36, 0.36, 7, "amber_soft", parent=bk, loc=(0, 0, 0.43))
    G["spring_hi"].rotation_euler = (0, 0, R(90)); G["spring_hi"].hide_render = True
    G["mag_m"] = var_mat("em_mag", "#B87333", emit=0.0, rough=0.3)
    G["magnet"] = cyl("em_magnet", 0.07, 0.24, G["mag_m"], along="y", parent=bk, loc=(0, 0, 0.3), segs=24)
    # controller + power wiring
    G["ctrl"] = box("em_ctrl", (0.32, 0.5, 0.6), "navy", bevel=0.02, parent=sc_, loc=(0.2, my + 0.15, mz + 0.85))
    G["ctrl_led_m"] = var_mat("em_ctrl_led", "#2BD36B", emit=4.0)
    ball("em_ctrl_led", 0.03, G["ctrl_led_m"], parent=sc_, loc=(0.37, my + 0.15, mz + 1.0))
    G["pw_on"] = var_mat("em_wire", "#F59E0B", emit=6.0, rough=0.4)
    wires = []
    wires.append([(0.37, my + 0.1, mz + 0.6), (0.6, my + 0.1, mz + 0.45), (0.78, my, mz + 0.3)])         # to magnet
    wires.append([(0.37, my + 0.25, mz + 0.6), (0.4, my + 0.3, mz + 0.25), (0.3, my + 0.05, mz + 0.05)])  # to motor
    wires.append([(0.37, my - 0.05, mz + 0.85), (0.62, hy - 0.5, info["rise"] - 0.05), (0.62, info["ytop"] - 0.4, info["rise"] - 0.12)])
    G["wires"] = [_curve("em_wire%d" % i, w, 0.02, G["pw_on"], parent=sc_) for i, w in enumerate(wires)]
    # safety switches (local coords inside the scaled model)
    sw = G["sw"] = {}
    sw["comb_lo"] = _switch("em_sw_comb_lo", sc_, (0.62, -0.25, -0.12), size=(0.12, 0.16, 0.12))
    sw["comb_hi"] = _switch("em_sw_comb_hi", sc_, (0.62, info["yhi"] + 0.25, info["rise"] - 0.12), size=(0.12, 0.16, 0.12))
    mid = len(top) // 2
    sy, sz = top[mid]
    sw["skirt"] = _switch("em_sw_skirt", sc_, (0.6, sy, sz + 0.1), size=(0.1, 0.18, 0.12))
    ly, lz = info["lo_c"]
    sw["chain"] = _switch("em_sw_chain", sc_, (0.66, ly - 0.15, lz - 0.55), size=(0.12, 0.18, 0.14))
    sw["missing"] = _switch("em_sw_missing", sc_, (0.62, 0.55, -0.48), size=(0.12, 0.14, 0.1))
    G["beam_m"] = var_mat("em_beam", "#3FD0FF", emit=6.0)
    G["beam"] = cyl("em_beam", 0.03, 0.42, G["beam_m"], parent=sc_, loc=(0.45, 0.55, -0.26))
    sw["speed"] = _switch("em_sw_speed", sc_, (0.7, hy - 0.5, hz - 0.1), size=(0.12, 0.14, 0.12))
    # stop buttons are on the escalator (E["stop_btn"])
    G["jam"] = box("em_jam", (0.14, 0.1, 0.08), _flatmat("em_jam", "#2F7BD6", 0.5, coat=0.4), bevel=0.02, parent=sc_, loc=(0.0, 0.03, 0.06))
    G["jam"].hide_render = True
    return G


def set_escalator_model(G, s, power=True, brake=0.0, hi=(), tripped=(), jam=0.0, missing_beam=False, chain_glow=False,
                        mag_glow=None):
    """s = chain travel; power False darkens the wiring + magnet; brake 0 open .. 1 clamped; hi = keys to
    highlight ('comb_lo', 'skirt', ... , 'spring', 'magnet', 'drum', 'motor'); tripped = switch keys showing red."""
    E = G["E"]
    set_escalator(E, s)
    lp = E["loop"]
    for k, o in enumerate(G["links"]):
        p, f, tng = lp.at(s + k * G["chain_pitch"])
        o.location = (G["chain_x"], p.y, p.z)
        o.rotation_euler = (math.atan2(tng.z, tng.y), 0, 0)
    set_var_mat(G["chain_m"], "#F59E0B" if chain_glow else "#2A2E35", 3.0 if chain_glow else 0.0)
    for sp in G["sprockets"]:
        sp.rotation_euler = (-s / E["info"]["rs"], 0, 0)
    G["drum"].rotation_euler = (-s * 3.0, 0, 0)
    G["motor"].rotation_euler = (0, 0, 0)
    for arm, side, shoe in G["arms"]:
        arm.rotation_euler = (R(side * (-7.0 * (1 - brake))), 0, 0)
    G["spring"].scale = (1.0 - 0.14 * (1 - brake), 1, 1)
    G["spring_hi"].scale = G["spring"].scale
    G["spring_hi"].hide_render = "spring" not in hi
    mg = power if mag_glow is None else mag_glow
    set_var_mat(G["mag_m"], "#FFB547" if mg else "#B87333", 7.0 if mg else 0.0)
    set_var_mat(G["pw_on"], "#F59E0B" if power else "#20242B", 6.0 if power else 0.0)
    set_var_mat(G["ctrl_led_m"], "#2BD36B" if power else "#FF2E2E", 4.0)
    for k, S in G["sw"].items():
        set_switch(S, ok=k not in tripped, hi=k in hi, trip=1.0 if k in tripped else 0.0)
    G["jam"].hide_render = jam <= 0.0
    if jam > 0:
        G["jam"].location = (0.0, 0.03 - 0.06 * jam, 0.05)
    E["comb_lo"].location = (0, E["comb_lo_y"] - 0.05 * jam, 0.0)
    G["beam"].hide_render = not missing_beam

# ---------------------------------------------------------------- oxygen masks: cabin PSU + giant chemical oxygen generator (019)

AC_LOC = (360.0, 0.0, 0.0)          # airplane cabin set origin for 019 (the 005 cabin is built at the world origin; move its root here)
OG_LOC = (0.0, 0.85, 1.05)          # giant oxygen generator axis centre (world, Latch Lab); canister along X


def mask_mat():
    return _flatmat("o2_cup", "#F2C230", 0.45)


def bag_soft_mat():
    if "o2_bag" in _cache and _cache["o2_bag"].name in bpy.data.materials:
        return _cache["o2_bag"]
    m = var_mat("o2_bag", "#E8EEF2", emit=0.0, rough=0.15, alpha=0.45)
    _cache["o2_bag"] = m
    return m


def build_o2_mask(name, parent=None, loc=(0, 0, 0), scale=1.0):
    """Passenger oxygen mask: yellow cup (opening toward local -Y), elastic band, clear reservoir bag hanging under it.
    The tube is a separate curve (see set_o2_tube). Returns the root empty."""
    r = empty(name, parent, loc)
    r.scale = (scale, scale, scale)
    cup = lathe(name + "_cup", [(0.0, 0.0), (0.026, 0.0), (0.05, 0.045), (0.056, 0.07), (0.05, 0.07), (0.044, 0.05), (0.022, 0.008), (0.0, 0.008)],
                mask_mat(), steps=32, parent=r, rot=(R(90), 0, 0), loc=(0, 0.035, 0))
    torus(name + "_rim", 0.053, 0.005, _flatmat("o2_rim", "#E4E8EC", 0.4), segs=32, rs=8, along="y", parent=r, loc=(0, -0.035, 0))
    torus(name + "_band", 0.075, 0.003, _flatmat("o2_band", "#C9CDD2", 0.6), segs=32, rs=6, along="z", parent=r, loc=(0, 0.0, 0.0)).scale = (1.0, 0.6, 1)
    ball(name + "_bag", 0.04, bag_soft_mat(), scale=(1.0, 0.7, 1.6), parent=r, loc=(0, 0.04, -0.09))
    cyl(name + "_neck", 0.012, 0.04, mask_mat(), parent=r, loc=(0, 0.04, -0.03))
    return r


def build_psu(name, parent=None, loc=(0, 0, 0), side=-1, n_masks=4, font_path=None, span=0.48, rot_z=0.0):
    """Passenger service unit under the overhead bin, centred over a 3-seat block. Panel ~0.75 (X) x 0.5 (Y), faces down.
    Mask door hinged on its aisle edge; masks hang on tubes from the chemical generator in the box (x-ray-able).
    Returns dict: root, door (pivot), masks[(root, tube, top)], gen (canister), gen_mats, lights."""
    P = {"masks": []}
    root = P["root"] = empty(name, parent, loc, (0, 0, rot_z))
    lining = _flatmat("lining", "#CFCAC0", 0.55, bump=(120, 0.03))
    trim = _flatmat("psu_trim", "#B9B4AA", 0.5)
    PL = span + 0.3
    P["box"] = box(name + "_box", (PL, 0.5, 0.06), lining, bevel=0.01, parent=root, loc=(0, 0, 0.03))
    # reading lights + call button (aisle half)
    P["lights"] = []
    for k, dx in enumerate((-span / 2, 0.0, span / 2)):
        cyl(name + "_rl", 0.022, 0.01, trim, parent=root, loc=(dx, -side * 0.17, -0.002))
        P["lights"].append(cyl(name + "_rlg", 0.015, 0.004, "white_glow", parent=root, loc=(dx, -side * 0.17, -0.007)))
    cyl(name + "_vent", 0.018, 0.012, "dark", parent=root, loc=(span / 2 + 0.1, -side * 0.17, -0.004))
    # mask door (window half), hinged on the edge toward the aisle
    hy = -side * 0.05
    P["door"] = dv = empty(name + "_door_piv", root, (0, hy, -0.003))
    box(name + "_door", (span + 0.12, 0.18, 0.012), lining, bevel=0.004, parent=dv, loc=(0, side * 0.09, -0.004))
    box(name + "_door_gap", (span + 0.13, 0.19, 0.004), "dark", parent=root, loc=(0, hy + side * 0.09, 0.004))
    # generator canister inside the box (only seen in x-ray)
    P["gen_mat"] = var_mat(name + "_gen", "#8E959E", emit=0.0, rough=0.35)
    P["gen"] = cyl(name + "_gen", 0.025, 0.3, P["gen_mat"], along="x", parent=root, loc=(0, hy + side * 0.1, 0.03))
    P["shell"] = [P["box"]]
    # masks: start stowed (inside), drop to hang below
    for k in range(n_masks):
        dx = -span / 2 + span * k / max(n_masks - 1, 1)
        top = Vector((dx, hy + side * 0.1, 0.0))
        m = build_o2_mask(name + "_mask%d" % k, root, top)
        tube = _curve(name + "_tube%d" % k, [top, top + Vector((0, 0, -0.1)), top + Vector((0, 0, -0.2))], 0.0045,
                      _flatmat("o2_tube", "#CFE6D2", 0.3), parent=root)
        P["masks"].append((m, tube, top))
    return P


def set_o2_tube(tube, a, b_, sag=0.0):
    pts = tube.data.splines[0].points
    a, b_ = Vector(a), Vector(b_)
    for i, p_ in enumerate(pts):
        u = i / (len(pts) - 1)
        c = a.lerp(b_, u) + Vector((0, 0, -sag * math.sin(math.pi * u)))
        p_.co = (c.x, c.y, c.z, 1)


def set_psu(P, t, door=0.0, drop=0.0, side=-1, pulled=None, pull_to=None, xray=False, gen_hot=0.0):
    """door 0..1 (swings open 100 deg), drop 0..1 (masks fall to ~0.55 m below the panel, with damped sway),
    pulled = index of a mask moved to pull_to (a point in the PSU's local frame), xray shows the canister."""
    P["door"].rotation_euler = (R(side * -100 * door), 0, 0)
    L = 0.42
    for k, (m, tube, top) in enumerate(P["masks"]):
        d = min(1.0, drop * (1 + 0.08 * k)) if drop < 1 else 1.0
        fall = L * (d * d * (3 - 2 * d)) if d < 1 else L
        sway = 0.0
        if drop > 0.6:
            ts = max(0.0, (drop - 0.6))
            sway = 0.05 * math.sin(t * 5.2 + k * 1.3) * math.exp(-ts * 1.5)
        pos = top + Vector((sway * 0.4, sway, -0.02 - fall)) if drop > 0 else top + Vector((0, 0, 0.02))
        if pulled == k and pull_to is not None:
            pos = Vector(pull_to)
        m.location = pos
        m.rotation_euler = (0, 0, R(-90 * side * 0) + sway * 2)
        show(m, drop > 0)
        tube.hide_render = drop <= 0
        set_o2_tube(tube, top + Vector((0, 0, 0.0)), pos + Vector((0, 0.04, -0.01)), sag=0.06 if pulled == k else 0.0)
    P["box"].material_slots[0].material = mat("xray_dim") if xray else _flatmat("lining", "#CFCAC0", 0.55)
    set_var_mat(P["gen_mat"], mix_hex("#8E959E", "#FF7A1A", gen_hot), 4.0 * gen_hot)


def build_giant_o2_generator(font_path=None, loc=OG_LOC):
    """Latch Lab teaching model of a chemical oxygen generator, ~1.5 m long, axis along X, cut open toward -Y.
    +X end: firing assembly (spring, striker held back by a pin with a pull ring + lanyard), percussion cap.
    Core: sodium chlorate block in 14 slices (colour per frame: fresh / burning / spent). -X end: filter + outlet,
    tube up and over to a giant mask. Oxygen dots run along the tube. Returns dict."""
    G = {}
    root = G["root"] = empty("giant_o2", loc=loc)
    Lh, R0 = 0.62, 0.2
    G["shell_mat"] = var_mat("go2_shell", "#B5BCC6", emit=0.0, rough=0.3)
    sh = lathe("go2_shell", [(R0 - 0.015, -Lh), (R0, -Lh), (R0, Lh), (R0 - 0.015, Lh)], G["shell_mat"], a0=-50, sweep=280,
               steps=80, parent=root, rot=(0, R(90), 0))
    G["shell"] = sh
    for x in (-Lh, Lh):                       # end caps (cut open too)
        lathe("go2_cap", [(0.0, -0.01), (R0, -0.01), (R0, 0.01), (0.0, 0.01)], G["shell_mat"], a0=-50, sweep=280, steps=60,
              parent=root, loc=(x, 0, 0), rot=(0, R(90), 0))
    # insulation sleeve
    lathe("go2_ins", [(R0 - 0.04, -Lh + 0.02), (R0 - 0.015, -Lh + 0.02), (R0 - 0.015, Lh - 0.02), (R0 - 0.04, Lh - 0.02)],
          _flatmat("go2_ins", "#D8C9A3", 0.9, bump=(90, 0.3)), a0=-48, sweep=276, steps=60, parent=root, rot=(0, R(90), 0))
    # core slices: from x = -0.5 (outlet end) to +0.38 (cap end); burn runs from the cap toward the outlet
    G["slices"] = []
    n = 14; x0, x1, rc = -0.5, 0.38, R0 - 0.06
    for k in range(n):
        xa = x0 + (x1 - x0) * k / n; xb = x0 + (x1 - x0) * (k + 1) / n
        m = var_mat("go2_core%d" % k, "#EFE6D2", emit=0.0, rough=0.85)
        o = lathe("go2_core", [(0.0, xa), (rc, xa), (rc, xb - 0.003), (0.0, xb - 0.003)], m, a0=-46, sweep=272, steps=48,
                  parent=root, rot=(0, R(90), 0))
        o.rotation_euler = (0, 0, 0)
        o.data.transform(Matrix.Rotation(R(90), 4, "Y") @ Matrix.Rotation(0, 4, "Z"))
        G["slices"].append((o, m, (xa + xb) / 2))
    # fix orientation: lathe revolves around Z; we transformed the mesh so its axis is X
    # percussion cap (brass) at the +X end of the core
    G["cap_mat"] = var_mat("go2_cap", "#C9A23A", emit=0.0, rough=0.3)
    G["cap"] = cyl("go2_capsule", 0.035, 0.03, G["cap_mat"], along="x", parent=root, loc=(x1 + 0.02, 0, 0))
    # firing assembly: guide tube, striker (moves along X), spring behind it, pin through the guide
    cyl("go2_guide", 0.05, 0.2, mat("xray_dim"), along="x", parent=root, loc=(x1 + 0.15, 0, 0))
    G["striker"] = st_ = empty("go2_striker", root, (x1 + 0.2, 0, 0))
    cyl("go2_str_body", 0.032, 0.1, "steel", along="x", parent=st_, loc=(0, 0, 0))
    cyl("go2_str_tip", 0.012, 0.04, "steel", r2=0.002, along="x", parent=st_, loc=(-0.07, 0, 0))
    G["str_tip"] = st_
    G["spring"] = helix("go2_spring", 0.03, 0.005, 0.0, 0.12, 7, "amber_paint", parent=root, loc=(x1 + 0.25, 0, 0))
    G["pin"] = pin = empty("go2_pin", root, (x1 + 0.17, 0, 0))
    cyl("go2_pin_rod", 0.008, 0.22, "steel", parent=pin, loc=(0, 0, 0.04))
    torus("go2_pin_ring", 0.035, 0.006, "steel", along="y", parent=pin, loc=(0, 0, 0.18))
    G["lanyard"] = _curve("go2_lanyard", [(0, 0, 0.2), (0, 0, 0.4), (0, 0, 0.6)], 0.004, _flatmat("go2_cord", "#E8E2D0", 0.7), parent=pin)
    G["lan_pts"] = [Vector((0, 0, 0.215)), Vector((-0.08, -0.06, 0.3)), Vector((-0.2, -0.1, 0.34))]
    # outlet + filter at -X, tube to a giant mask hanging in front-left
    box("go2_filter", (0.04, 0.26, 0.26), _flatmat("go2_filter", "#5D646E", 0.7, metal=0.5, bump=(400, 0.6)), parent=root, loc=(x0 - 0.04, 0, 0))
    cyl("go2_outlet", 0.025, 0.14, "steel", along="x", parent=root, loc=(-Lh - 0.07, 0, 0))
    tube_pts = [Vector((-Lh - 0.14, 0, 0)), Vector((-Lh - 0.3, 0, 0.05)), Vector((-Lh - 0.42, -0.1, -0.15)), Vector((-Lh - 0.45, -0.18, -0.4))]
    G["tube_m"] = var_mat("go2_tube_m", "#CFE6D2", rough=0.2, alpha=0.6)
    G["tube"] = _curve("go2_tube", tube_pts, 0.018, G["tube_m"], parent=root, kind="BEZIER")
    G["tube_pts"] = tube_pts
    G["mask"] = build_o2_mask("go2_mask", root, tube_pts[-1] + Vector((0, -0.05, -0.12)), scale=3.0)
    G["dots"] = [ball("go2_dot", 0.014, "cyan_glow", parent=root) for _ in range(14)]
    # heat glow ring lights (visible only when hot)
    G["heat"] = []
    for k in range(3):
        G["heat"].append(torus("go2_heat%d" % k, R0 + 0.03 + 0.03 * k, 0.004, glow_mat("go2_heat", "#FF6A1A", 6.0),
                               segs=48, rs=6, along="x", parent=root, loc=(-0.3 + 0.3 * k, 0, 0)))
    # stand
    for x in (-0.45, 0.45):
        box("go2_saddle", (0.06, 0.34, 0.08), "dark", bevel=0.01, parent=root, loc=(x, 0, -R0 - 0.03))
        box("go2_leg", (0.05, 0.05, 1.0 - R0 - 0.07), "dark", parent=root, loc=(x, 0, -(1.0 + R0 + 0.07) / 2))
    box("go2_base", (1.2, 0.5, 0.04), "navy", bevel=0.01, parent=root, loc=(0, 0, -1.03))
    return G


def _bez_eval(pts, u):
    """Catmull-ish smooth path through the control points (for the oxygen dots)."""
    n = len(pts) - 1
    s = min(max(u, 0.0), 0.9999) * n; i = int(s); f = s - i
    p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[min(i + 1, n)]; p3 = pts[min(i + 2, n)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f * f * f)


def set_giant_o2_generator(G, t, pin=0.0, fire=0.0, burn=0.0, flow=0.0, hot=0.0, xray=True, hi=()):
    """pin 0 in .. 1 pulled out; fire 0 cocked .. 1 striker hit the cap (cap flashes for fire in 1..1.3 via 'hi');
    burn 0..1 burn front from the cap to the outlet; flow 0..1 oxygen dots; hot 0..1 shell glow.
    hi: 'pin', 'striker', 'cap', 'core', 'tube' get an amber glow."""
    x1 = 0.38
    G["pin"].location = (x1 + 0.17, -0.0, 0.0 + 0.32 * ease_io(pin))
    G["pin"].rotation_euler = (R(-25 * pin), 0, 0)
    lp = G["lanyard"].data.splines[0].points
    for p_, c in zip(lp, G["lan_pts"]):
        c2 = c + Vector((0, 0, 0.05 * pin))
        p_.co = (c2.x, c2.y, c2.z, 1)
    G["striker"].location = (x1 + 0.2 - 0.12 * ease_in(fire), 0, 0)
    G["spring"].scale = (1.0 + 0.9 * ease_in(fire), 1, 1)
    cap_flash = 1.0 if "cap" in hi else 0.0
    set_var_mat(G["cap_mat"], "#FFD27A" if cap_flash else "#C9A23A", 25.0 * cap_flash)
    front = 1.0 - burn                              # 1 = cap end (x1), 0 = outlet end
    n = len(G["slices"])
    for k, (o, m, xc) in enumerate(G["slices"]):
        u = (k + 0.5) / n                            # 0 outlet .. 1 cap
        if burn <= 0:
            set_var_mat(m, "#F59E0B" if "core" in hi else "#EFE6D2", 1.5 if "core" in hi else 0.0)
        elif u > front + 0.07:
            set_var_mat(m, "#4A4640", 0.0)           # spent
        elif u > front - 0.02:
            set_var_mat(m, "#FF8A1E", 14.0)          # burning front
        else:
            set_var_mat(m, "#F59E0B" if "core" in hi else "#EFE6D2", 1.5 if "core" in hi else 0.0)
    set_var_mat(G["shell_mat"], mix_hex("#B5BCC6", "#E0702A", hot), 2.5 * hot)
    for h in G["heat"]:
        h.hide_render = hot < 0.3
    G["shell"].hide_render = False
    G["shell"].material_slots[0].material = mat("xray") if xray else G["shell_mat"]
    for k, d in enumerate(G["dots"]):
        u = ((t * 0.45 + k / len(G["dots"])) % 1.0)
        d.location = _bez_eval(G["tube_pts"], u)
        d.hide_render = flow <= 0.05 or u > flow * 1.05
    gl = "tube" in hi
    G["tube"].material_slots[0].material = mat("amber_soft") if gl else G["tube_m"]


def ease_io(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def ease_in(u):
    u = max(0.0, min(1.0, u)); return u * u

# ---------------------------------------------------------------- backyard woodpile + chainsaw chain brake (020)

BY_LOC = (400.0, 0.0, 0.0)          # backyard set origin; fence along X at local y = 3.2, viewer at -Y
BY_LOG = (0.62, 0.62, 0.80)         # log on the sawbuck (local), axis along Y; cut on the overhang at y ~ 0.04
BY_LOG_R = 0.13
GB_LOC = (0.35, 1.05, 1.25)         # giant chain-brake teaching model, drum centre (world, Latch Lab); faces -Y
GB_DRUM_R = 0.30
GB_BAND_R = 0.335
SAW_BAR = (0.30, 0.76, -0.005, 0.03, -0.098)   # bar x0, nose centre x, centre z, half height, y (saw local)


def build_backyard(font_path=None, loc=BY_LOC):
    """US backyard with a wooden privacy fence (y=3.2), trees, a small shed, a firewood stack, a chopping stump and a
    sawbuck holding a log (axis along Y). Sunny. Returns dict."""
    B = {}
    root = B["root"] = empty("backyard", loc=loc)
    o = Vector(loc)
    grass = _flatmat("by_grass", "#4C7433", 0.92, bump=(70, 0.7))
    dirt = _flatmat("by_dirt", "#5E4A36", 0.95, bump=(40, 0.5))
    bark = _flatmat("by_bark", "#5A4230", 0.92, bump=(45, 0.9))
    endw = _flatmat("by_endgrain", "#D7B98C", 0.8, bump=(120, 0.15))
    wood = _flatmat("by_fence", "#A97E54", 0.8, bump=(30, 0.2))
    wood2 = _flatmat("by_fence2", "#9A7049", 0.8, bump=(30, 0.2))
    lumber = _flatmat("by_lumber", "#C59A68", 0.7, bump=(30, 0.15))
    box("by_ground", (60, 60, 0.1), grass, parent=root, loc=(0, 0, -0.05))
    cyl("by_patch", 1.7, 0.012, dirt, segs=48, parent=root, loc=(0.3, 0.3, 0.006))
    for k in range(40):                                    # sawdust flecks on the dirt
        a = k * 2.399; rr = 0.15 + 0.012 * k
        box("by_dust", (0.035, 0.02, 0.004), endw, parent=root, loc=(0.62 + rr * math.cos(a) * 0.8, 0.1 + rr * math.sin(a) * 0.5, 0.013), rot=(0, 0, a))
    # privacy fence
    for i in range(-40, 41):
        box("by_board", (0.135, 0.02, 1.85), wood if i % 3 else wood2, parent=root, loc=(i * 0.14, 3.2, 0.925))
    for z in (0.35, 1.5):
        box("by_rail", (11.5, 0.05, 0.09), wood2, parent=root, loc=(0, 3.25, z))
    for i in range(-5, 6):
        box("by_post", (0.1, 0.1, 1.95), wood2, parent=root, loc=(i * 1.12, 3.27, 0.97))
    for k, (x, y, h) in enumerate([(-3.4, 6.5, 7.5), (-0.6, 8.0, 8.5), (2.4, 6.8, 7.0), (5.4, 7.5, 8.0), (-6.5, 7.2, 6.5)]):
        build_tree((x, y, 0), h=h, parent=root, seed=k)
    # shed (screen left)
    sid = _flatmat("by_shed", "#6F7F6E", 0.75, bump=(18, 0.1))
    box("by_shed", (2.0, 1.6, 2.0), sid, parent=root, loc=(-3.0, 2.1, 1.0))
    box("by_shed_roof", (2.3, 1.9, 0.08), _flatmat("by_roof", "#3A3F47", 0.8, bump=(50, 0.3)), parent=root, loc=(-3.0, 2.1, 2.08), rot=(R(-8), 0, 0))
    box("by_shed_door", (0.8, 0.02, 1.7), _flatmat("by_door", "#E8E4DA", 0.6), parent=root, loc=(-2.8, 1.29, 0.86))
    box("by_shed_trim", (2.04, 0.03, 0.06), "white", parent=root, loc=(-3.0, 1.29, 1.97))
    # firewood stack (screen right, against the fence)
    for row in range(5):
        for k in range(10 - (row % 2)):
            rr = 0.075 + 0.012 * ((k * 7 + row * 3) % 4)
            x = 1.75 + k * 0.17 + (0.085 if row % 2 else 0.0)
            cyl("by_split", rr, 0.46, bark, segs=10, along="y", parent=root, loc=(x, 2.55, 0.08 + row * 0.15))
            cyl("by_split_end", rr - 0.01, 0.005, endw, segs=10, along="y", parent=root, loc=(x, 2.318, 0.08 + row * 0.15))
    box("by_stack_rail", (1.9, 0.08, 0.06), lumber, parent=root, loc=(2.55, 2.55, 0.0))
    # chopping stump (screen left of the work area)
    cyl("by_stump", 0.26, 0.45, bark, segs=24, parent=root, loc=(-1.05, -0.15, 0.225))
    cyl("by_stump_top", 0.25, 0.01, endw, segs=24, parent=root, loc=(-1.05, -0.15, 0.452))
    # sawbuck: two X frames + a stretcher; log rests in the upper V
    lx, ly, lz = BY_LOG
    for y in (ly - 0.32, ly + 0.4):
        for s in (-1, 1):
            box("by_buck_leg", (0.07, 0.05, 1.25), lumber, parent=root, loc=(lx, y, 0.56), rot=(0, R(28 * s), 0))
    box("by_buck_str", (0.05, 0.8, 0.06), lumber, parent=root, loc=(lx, ly, 0.42))
    B["log"] = cyl("by_log", BY_LOG_R, 1.6, bark, segs=28, along="y", parent=root, loc=(lx, ly, lz))
    for y in (ly - 0.802, ly + 0.802):
        cyl("by_log_end", BY_LOG_R - 0.012, 0.004, endw, segs=28, along="y", parent=root, loc=(lx, y, lz))
    B["kerf"] = box("by_kerf", (0.12, 0.012, 0.04), _flatmat("by_kerf", "#2A1E14", 0.9), parent=root, loc=(lx, 0.04, lz + BY_LOG_R - 0.025))
    # light
    sun = bpy.data.lights.new("by_sun", "SUN"); sun.energy = 3.6; sun.angle = R(1.5); sun.color = (1.0, 0.95, 0.86)
    so = link(bpy.data.objects.new("by_sun", sun)); so.rotation_euler = (R(48), 0, R(-35))
    B["sun"] = so
    area("by_fill", o + Vector((0.5, -3.2, 2.2)), o + Vector((0.3, 0.3, 1.0)), 3.0, 140, (0.85, 0.9, 1.0))
    return B


def build_ppe_helmet(J):
    """Forestry helmet with a mesh visor and ear muffs on Rivet's head joint."""
    h = J["head"]
    shell = _flatmat("ppe_helmet", "#F59E0B", 0.35, coat=0.6)
    ball("ppe_dome", 0.165, shell, scale=(1.0, 1.08, 0.72), parent=h, loc=(0, 0.01, 0.235))
    cyl("ppe_brim", 0.172, 0.018, shell, r2=0.168, parent=h, loc=(0, 0.0, 0.215))
    box("ppe_ridge", (0.03, 0.30, 0.02), shell, bevel=0.008, parent=h, loc=(0, 0.01, 0.35))
    for sx in (-1, 1):
        cyl("ppe_muff", 0.058, 0.045, "dark", along="x", parent=h, loc=(sx * 0.168, 0.0, 0.12), bevel=0.01)
        torus("ppe_muff_ring", 0.05, 0.006, shell, along="x", parent=h, loc=(sx * 0.192, 0.0, 0.12))
        box("ppe_arm", (0.012, 0.03, 0.12), "dark", parent=h, loc=(sx * 0.17, -0.02, 0.2))
    vf = empty("ppe_visor", h, (0, -0.16, 0.12))
    mesh = _flatmat("ppe_mesh", "#20242B", 0.5, metal=0.6)
    box("ppe_visor_top", (0.27, 0.012, 0.014), "dark", parent=vf, loc=(0, 0, 0.085))
    box("ppe_visor_bot", (0.27, 0.012, 0.014), "dark", parent=vf, loc=(0, 0, -0.07))
    for k in range(13):
        box("ppe_vbar", (0.003, 0.006, 0.155), mesh, parent=vf, loc=(-0.12 + 0.02 * k, 0, 0.008))
    for k in range(7):
        box("ppe_hbar", (0.25, 0.006, 0.003), mesh, parent=vf, loc=(0, 0, -0.06 + 0.024 * k))
    return vf


def _fan(name, r, a0, a1, material, parent=None, loc=(0, 0, 0), steps=16):
    """Flat circular sector in the local XZ plane (angle from +X toward +Z), facing -Y."""
    bm = bmesh.new()
    c = bm.verts.new((0, 0, 0))
    vs = [bm.verts.new((r * math.cos(R(a0 + (a1 - a0) * i / steps)), 0, r * math.sin(R(a0 + (a1 - a0) * i / steps)))) for i in range(steps + 1)]
    for i in range(steps):
        bm.faces.new((c, vs[i + 1], vs[i]))
    return _finish(bm, name, material, smooth_angle=180, parent=parent, loc=loc)


def stadium_point(x0, x1, zc, r, s):
    """Point + tangent angle on a stadium loop (rear arc at x0, nose arc at x1, radius r) at arc length s.
    Order: top run toward the nose, nose arc, bottom run back, rear arc. Angle = rotation about +Y for a +X tangent."""
    L = x1 - x0; P = 2 * L + 2 * math.pi * r
    s %= P
    if s < L:
        return Vector((x0 + s, 0, zc + r)), 0.0
    s -= L
    if s < math.pi * r:
        a = math.pi / 2 - s / r
        return Vector((x1 + r * math.cos(a), 0, zc + r * math.sin(a))), math.pi / 2 - a
    s -= math.pi * r
    if s < L:
        return Vector((x1 - s, 0, zc - r)), math.pi
    s -= L
    a = -math.pi / 2 - s / r
    return Vector((x0 + r * math.cos(a), 0, zc + r * math.sin(a))), math.pi / 2 - a


def build_chainsaw(name="saw", parent=None, loc=(0, 0, 0), font_path=None, n_teeth=44):
    """Generic gas chainsaw (no brand): origin at the rear-handle grip, +X forward, Z up, bar + chain on the -Y side.
    Navy body, steel covers, amber hand guard (pivots forward about Y). Returns dict."""
    C = {}
    root = C["root"] = empty(name, parent, loc)
    body = _flatmat("saw_body", "#1E3D73", 0.4, coat=0.5)
    grip = _flatmat("saw_grip", "#14171C", 0.85, bump=(300, 0.3))
    box(name + "_body", (0.27, 0.12, 0.17), body, bevel=0.025, parent=root, loc=(0.19, 0, 0.02))
    box(name + "_top", (0.15, 0.10, 0.05), "steel", bevel=0.015, parent=root, loc=(0.16, 0, 0.12))
    for k in range(5):
        box(name + "_fin", (0.006, 0.104, 0.02), "dark", parent=root, loc=(0.1 + 0.03 * k, 0, 0.15))
    box(name + "_base", (0.40, 0.10, 0.02), "dark", bevel=0.006, parent=root, loc=(0.12, 0, -0.075))
    box(name + "_grip", (0.13, 0.034, 0.034), grip, bevel=0.012, parent=root, loc=(0.0, 0, 0.0))
    box(name + "_post", (0.03, 0.03, 0.08), grip, bevel=0.008, parent=root, loc=(-0.065, 0, -0.04))
    box(name + "_trigger", (0.04, 0.012, 0.022), "amber_paint", bevel=0.004, parent=root, loc=(0.03, 0, -0.024))
    box(name + "_lockout", (0.035, 0.014, 0.012), "dark", bevel=0.003, parent=root, loc=(0.0, 0, 0.022))
    cyl(name + "_fuelcap", 0.022, 0.015, "dark", along="y", parent=root, loc=(0.12, 0.062, -0.02))
    box(name + "_starter", (0.04, 0.02, 0.018), grip, bevel=0.005, parent=root, loc=(0.22, 0.072, 0.07))
    box(name + "_clutchcover", (0.13, 0.03, 0.12), "dark", bevel=0.02, parent=root, loc=(0.31, -0.072, -0.012))
    _curve(name + "_fhandle", [(0.30, -0.064, 0.05), (0.29, -0.035, 0.165), (0.285, 0.03, 0.175), (0.295, 0.072, 0.11),
                               (0.30, 0.072, -0.06)], 0.014, grip, parent=root, kind="BEZIER")
    gp = C["guard"] = empty(name + "_guard_piv", root, (0.355, 0, 0.075))
    C["guard_plate"] = box(name + "_guard", (0.012, 0.13, 0.16), "amber_paint", bevel=0.004, parent=gp, loc=(0, 0, 0.085), rot=(0, R(-12), 0))
    x0, x1, zc, hr, by = SAW_BAR
    box(name + "_bar", (x1 - x0, 0.006, 2 * hr), "steel", parent=root, loc=((x0 + x1) / 2, by, zc))
    cyl(name + "_nose", hr, 0.006, "steel", along="y", parent=root, loc=(x1, by, zc))
    cyl(name + "_nose_spr", hr * 0.55, 0.008, "dark", along="y", parent=root, loc=(x1, by - 0.001, zc))
    C["teeth"] = []
    tm = _flatmat("saw_chain", "#3B4048", 0.35, metal=1.0)
    for k in range(n_teeth):
        t_ = empty(name + "_tooth", root)
        box(name + "_link", (0.016, 0.009, 0.008), tm, parent=t_, loc=(0, 0, 0))
        if k % 2 == 0:
            box(name + "_cutter", (0.009, 0.01, 0.009), "steel", parent=t_, loc=(0.002, 0, 0.007))
        C["teeth"].append(t_)
    C["chain_r"] = hr + 0.004
    C["zone"] = _fan(name + "_zone", 0.06, 0, 90, glow_mat("kick_zone", "#F59E0B", 8.0), parent=root, loc=(x1, by - 0.012, zc))
    C["zone"].hide_render = True
    return C


def set_chainsaw(C, s=0.0, guard=0.0, zone=False, hi_guard=False):
    """s = chain travel (m, grows while running); guard 0 rest .. 1 pushed forward (brake on)."""
    x0, x1, zc, hr, by = SAW_BAR
    r = C["chain_r"]; n = len(C["teeth"]); P = 2 * (x1 - x0) + 2 * math.pi * r
    for k, t_ in enumerate(C["teeth"]):
        p, a = stadium_point(x0, x1, zc, r, s + k * P / n)
        t_.location = (p.x, by - 0.002, p.z)
        t_.rotation_euler = (0, a, 0)
        t_.hide_render = p.x < x0 + 0.02                 # under the clutch cover
    C["guard"].rotation_euler = (0, R(30 * guard), 0)
    C["guard_plate"].material_slots[0].material = mat("amber_soft") if hi_guard else mat("amber_paint")
    C["zone"].hide_render = not zone


def build_giant_chain_brake(font_path=None, loc=GB_LOC):
    """Latch Lab teaching model of a chain brake, ~2.2 m wide, in the XZ plane facing -Y (drum centre = origin).
    Clutch drum + sprocket (spin), chain loop out to a bar stub on +X, steel brake band around the drum (ends at the
    top), compression spring held by a latch, hand guard on a pivot with an inertia weight, front handle. Returns dict."""
    G = {}
    root = G["root"] = empty("giant_brake", loc=loc)
    G["pitch"] = pit = empty("gb_pitch", root)              # whole model tilts here (inertia shot)
    box("gb_board", (2.5, 0.05, 1.75), "navy", bevel=0.02, parent=pit, loc=(0.32, 0.2, 0.22))
    box("gb_board_edge", (2.56, 0.03, 1.81), "amber_paint", parent=pit, loc=(0.32, 0.23, 0.22))
    for x in (-0.6, 1.25):
        box("gb_leg", (0.08, 0.08, loc[2] - 0.66), "dark", parent=root, loc=(x, 0.25, -(loc[2] + 0.66) / 2 + 0.0))
    box("gb_base", (2.4, 0.6, 0.05), "dark", bevel=0.01, parent=root, loc=(0.32, 0.25, -loc[2] + 0.025))
    # drum (spins about Y)
    G["spin"] = sp = empty("gb_spin", pit)
    G["drum_mat"] = var_mat("gb_drum", "#B9C0C9", emit=0.0, rough=0.3)
    G["drum"] = cyl("gb_drum", GB_DRUM_R, 0.1, G["drum_mat"], segs=64, along="y", parent=sp, bevel=0.01)
    for k in range(5):
        a = 2 * math.pi * k / 5
        cyl("gb_hole", 0.048, 0.012, "dark", along="y", parent=sp, loc=(0.18 * math.cos(a), -0.048, 0.18 * math.sin(a)))
    cyl("gb_hub", 0.07, 0.03, "dark", along="y", parent=sp, loc=(0, -0.06, 0))
    cyl("gb_spr", 0.15, 0.03, "dark", along="y", parent=sp, loc=(0, -0.095, 0))
    for k in range(7):
        a = 2 * math.pi * k / 7
        box("gb_spr_t", (0.05, 0.03, 0.05), "dark", parent=sp, loc=(0.16 * math.cos(a), -0.095, 0.16 * math.sin(a)), rot=(0, -a, 0))
    # bar stub + chain
    bx1, br = 1.12, 0.15
    box("gb_bar", (bx1 - 0.1, 0.02, 2 * br), "steel", parent=pit, loc=((bx1 + 0.1) / 2, -0.13, 0))
    cyl("gb_nose", br, 0.02, "steel", along="y", parent=pit, loc=(bx1, -0.13, 0))
    G["chain"] = []
    for k in range(34):
        t_ = empty("gb_tooth", pit)
        box("gb_link", (0.06, 0.03, 0.028), _flatmat("saw_chain", "#3B4048", 0.35, metal=1.0), parent=t_)
        if k % 2 == 0:
            box("gb_cutter", (0.034, 0.034, 0.03), "steel", parent=t_, loc=(0.008, 0, 0.026))
        G["chain"].append(t_)
    G["chain_geom"] = (0.0, bx1, 0.0, 0.175)
    # brake band (lathe ring about Y), from 125 deg around the bottom to 415 deg; ends at the top
    G["band_mat"] = var_mat("gb_band", "#D5DAE0", emit=0.0, rough=0.25)
    next(n for n in G["band_mat"].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Metallic"].default_value = 1.0
    G["band"] = lathe("gb_band", [(GB_BAND_R - 0.012, -0.045), (GB_BAND_R + 0.012, -0.045), (GB_BAND_R + 0.012, 0.045),
                                  (GB_BAND_R - 0.012, 0.045)], G["band_mat"], a0=125, sweep=290, steps=96, parent=pit,
                      rot=(R(90), 0, 0))
    G["band"].rotation_euler = (R(90), 0, 0)
    # fixed anchor at the 55 deg end, moving end (lug) at 125 deg
    a = R(55)
    box("gb_anchor", (0.07, 0.08, 0.07), "dark", bevel=0.01, parent=pit, loc=(0.375 * math.cos(a), 0, 0.375 * math.sin(a)))
    G["lug"] = box("gb_lug", (0.06, 0.08, 0.06), "dark", bevel=0.01, parent=pit)
    # compression spring (along X) anchored on the left, pushing a head that drives the link to the band lug
    box("gb_spring_block", (0.08, 0.12, 0.14), "dark", bevel=0.01, parent=pit, loc=(-0.98, 0, 0.48))
    G["spring"] = helix("gb_spring", 0.05, 0.009, 0.0, 0.5, 9, var_mat("gb_spring_m", "#F59E0B", emit=0.0, rough=0.35),
                        parent=pit, loc=(-0.94, 0, 0.48))
    G["spring_m"] = G["spring"].material_slots[0].material
    G["head"] = cyl("gb_head", 0.065, 0.03, "steel", along="x", parent=pit)
    G["link"] = _curve("gb_link_rod", [(0, 0, 0), (0.1, 0, 0)], 0.014, "steel", parent=pit)
    # latch (hooks the spring head while the brake is off)
    G["latch"] = lp = empty("gb_latch_piv", pit, (-0.36, 0, 0.62))
    G["latch_m"] = var_mat("gb_latch_m", "#2A2F37", emit=0.0, rough=0.4)
    box("gb_latch", (0.2, 0.05, 0.035), G["latch_m"], parent=lp, loc=(-0.08, -0.02, 0))
    box("gb_latch_hook", (0.03, 0.05, 0.08), G["latch_m"], parent=lp, loc=(-0.17, -0.02, -0.05))
    cyl("gb_latch_pin", 0.02, 0.07, "steel", along="y", parent=lp, loc=(0, -0.02, 0))
    # hand guard on a pivot with an inertia weight on a short arm
    G["guard"] = gp = empty("gb_guard_piv", pit, (-0.62, -0.06, 0.66))
    G["guard_m"] = var_mat("gb_guard_m", "#F59E0B", emit=0.0, rough=0.35)
    box("gb_guard", (0.05, 0.3, 0.62), G["guard_m"], bevel=0.015, parent=gp, loc=(0, 0, 0.33))
    cyl("gb_guard_pin", 0.03, 0.4, "steel", along="y", parent=gp)
    G["weight_m"] = var_mat("gb_weight_m", "#5A6270", emit=0.0, rough=0.3)
    box("gb_warm", (0.44, 0.03, 0.03), "dark", parent=gp, loc=(-0.14, -0.08, -0.17), rot=(0, R(129.5), 0))
    G["weight"] = ball("gb_weight", 0.08, G["weight_m"], parent=gp, loc=(-0.28, -0.08, -0.34))
    G["front_handle"] = cyl("gb_fhandle", 0.045, 0.5, _flatmat("saw_grip", "#14171C", 0.85, bump=(300, 0.3)), along="y", parent=pit, loc=(-0.88, -0.05, 0.95))
    box("gb_fh_mount", (0.05, 0.05, 0.42), "dark", parent=pit, loc=(-0.88, 0.12, 0.76))
    return G


def set_giant_chain_brake(G, spin_s=0.0, guard=0.0, latch=0.0, spring=0.0, band=0.0, pitch=0.0, hi=()):
    """spin_s: chain travel (model m); guard 0..1 forward; latch 0 hooked .. 1 lifted; spring 0 compressed .. 1 extended;
    band 0 loose .. 1 clamped on the drum; pitch deg (negative = bar end up). hi: guard, weight, spring, band, drum, latch."""
    G["pitch"].rotation_euler = (0, R(pitch), 0)
    x0, x1, zc, r = G["chain_geom"]
    P = 2 * (x1 - x0) + 2 * math.pi * r; n = len(G["chain"])
    for k, t_ in enumerate(G["chain"]):
        p, a = stadium_point(x0, x1, zc, r, spin_s + k * P / n)
        t_.location = (p.x, -0.155, p.z); t_.rotation_euler = (0, a, 0)
    G["spin"].rotation_euler = (0, spin_s / r, 0)
    G["guard"].rotation_euler = (0, R(-14 + 32 * guard), 0)
    G["latch"].rotation_euler = (0, R(-38 * latch), 0)
    L = 0.26 + 0.26 * spring                               # spring length along X
    G["spring"].scale = (L / 0.5, 1, 1)
    hx = -0.94 + L
    G["head"].location = (hx + 0.015, 0, 0.48)
    rb = GB_BAND_R - 0.03 * band
    G["band"].scale = (rb / GB_BAND_R,) * 3
    a = R(125 - 6 * band)
    lug = Vector((rb * math.cos(a) - 0.01, 0, rb * math.sin(a) + 0.02))
    G["lug"].location = lug
    pts = G["link"].data.splines[0].points
    pts[0].co = (hx + 0.03, -0.02, 0.48, 1); pts[1].co = (lug.x, -0.02, lug.z, 1)
    glow = lambda key, m, base, e=2.5: set_var_mat(m, "#F59E0B" if key in hi else base, e if key in hi else 0.0)
    glow("guard", G["guard_m"], "#F59E0B", 3.0)
    glow("weight", G["weight_m"], "#5A6270")
    glow("spring", G["spring_m"], "#F59E0B", 4.0)
    glow("band", G["band_mat"], "#D5DAE0", 3.0)
    glow("drum", G["drum_mat"], "#B9C0C9", 1.5)
    glow("latch", G["latch_m"], "#2A2F37")

# ---------------------------------------------------------------- winter road + giant ABS model (021)

WR_LOC = (440.0, 0.0, 0.0)          # winter road set origin; road along Y, our car drives toward -Y in the right lane (x<0)
WR_LANE = 1.8                       # lane centre offset from the centre line
WR_STALL_Y = -34.0                  # stalled car position (local y), right lane
AB_LOC = (0.3, 1.0, 1.18)           # giant ABS teaching model rotor centre (world, Latch Lab); axis along Y, faces -Y
AB_ROTOR_R = 0.52
AB_RING_R = 0.30


def ice_mat():
    return _flatmat("wr_ice", "#3A444D", 0.03, coat=1.0)


def build_traffic_cone(name="cone", loc=(0, 0, 0), parent=None, h=0.7):
    c = empty(name, parent, loc)
    org = _flatmat("cone_orange", "#F26A1B", 0.5, coat=0.3)
    box(name + "_base", (h * 0.55, h * 0.55, h * 0.05), _flatmat("cone_base", "#1A1A1C", 0.8), bevel=0.01, parent=c, loc=(0, 0, h * 0.025))
    cyl(name + "_body", h * 0.2, h * 0.92, org, r2=h * 0.04, segs=24, parent=c, loc=(0, 0, h * 0.5))
    cyl(name + "_band", h * 0.135, h * 0.14, "white", r2=h * 0.105, segs=24, parent=c, loc=(0, 0, h * 0.6))
    return c


def build_winter_road(font_path=None, loc=WR_LOC, y0=-110.0, y1=70.0):
    """US two-lane rural road in winter: icy asphalt with glossy ice patches, snow-covered shoulders and banks, pines with
    snow, a guardrail, a 'BRIDGE ICES BEFORE ROAD' warning sign, and a stalled generic sedan with hazard lights and
    cones in the right lane at WR_STALL_Y. Overcast light. Returns dict (root, hazards, stalled)."""
    M = _road_mats()
    P = {}
    root = P["root"] = empty("winter_road", loc=loc)
    o = Vector(loc)
    L = y1 - y0; yc = (y0 + y1) / 2
    snow = _flatmat("wr_snow", "#E6ECF2", 0.62, bump=(5, 0.35))
    slush = _flatmat("wr_slush", "#8C939B", 0.55, bump=(40, 0.3))
    asph = _flatmat("wr_asphalt", "#33363B", 0.5, coat=0.25, bump=(160, 0.2))       # wet/icy sheen
    box("wr_terrain", (300, L + 200, 0.2), snow, parent=root, loc=(0, yc, -0.3))
    box("wr_road", (8.0, L, 0.1), asph, parent=root, loc=(0, yc, -0.05))
    for sx in (-1, 1):
        box("wr_edge", (0.14, L, 0.01), M["paint_w"], parent=root, loc=(sx * 3.6, yc, 0.004))
        box("wr_slush_edge", (0.7, L, 0.03), slush, parent=root, loc=(sx * 4.15, yc, 0.0))
        box("wr_shoulder", (2.4, L, 0.16), snow, parent=root, loc=(sx * 5.6, yc, -0.02))
    for k in range(int(L / 12)):
        y = y0 + k * 12 + 3
        for dx in (-0.08, 0.08):
            box("wr_dash", (0.12, 3.0, 0.01), M["paint_y"], parent=root, loc=(dx, y, 0.004))
    # glossy ice patches on the asphalt (thin, slightly above the road; never coplanar with the paint)
    import random
    rnd = random.Random(21)
    for k in range(30):
        x = rnd.uniform(-3.0, 3.0); y = rnd.uniform(y0 + 10, y1 - 10)
        cyl("wr_ice", 1.0, 0.004, ice_mat(), segs=28, parent=root, loc=(x, y, 0.009)).scale = (rnd.uniform(0.3, 0.8), rnd.uniform(0.8, 2.5), 1)
    box("wr_ice_sheet", (3.4, 22.0, 0.004), ice_mat(), parent=root, loc=(-WR_LANE, WR_STALL_Y + 16, 0.008))
    # stretch of unpacked fresh snow over the right lane (y 24..56) for the loose-surface shot
    P["snow_patch"] = box("wr_fresh", (3.6, 32.0, 0.06), snow, parent=root, loc=(-WR_LANE, 40.0, 0.03))
    for k in range(14):
        box("wr_fresh_lump", (rnd.uniform(0.4, 1.2), rnd.uniform(0.6, 2.0), 0.05), snow, bevel=0.02, parent=root,
            loc=(-WR_LANE + rnd.uniform(-1.6, 1.6), rnd.uniform(25, 55), 0.07))
    # plowed snow banks (lumpy) along both sides
    tex = bpy.data.textures.get("wr_bank_noise") or bpy.data.textures.new("wr_bank_noise", "CLOUDS")
    tex.noise_scale = 0.8
    for sx in (-1, 1):
        for k in range(int(L / 6)):
            y = y0 + k * 6 + rnd.uniform(-1, 1)
            b = ball("wr_bank", 1.0, snow, scale=(1.3, 4.2, 0.75 + rnd.uniform(-0.15, 0.2)), parent=root, loc=(sx * 7.3, y, 0.0))
            md = b.modifiers.new("disp", "DISPLACE"); md.texture = tex; md.strength = 0.35; md.texture_coords = "GLOBAL"
    # guardrail on the left (oncoming side) with posts, snow on top
    box("wr_rail", (0.06, L, 0.3), "steel", parent=root, loc=(5.2, yc, 0.62))
    box("wr_rail_snow", (0.12, L, 0.05), snow, parent=root, loc=(5.2, yc, 0.79))
    for k in range(int(L / 4)):
        box("wr_rail_post", (0.1, 0.1, 0.8), "dark", parent=root, loc=(5.26, y0 + k * 4, 0.4))
    # pines with snow caps
    for k in range(60):
        side = -1 if k % 2 else 1
        x = side * rnd.uniform(10, 40); y = rnd.uniform(y0 + 10, y1 + 30)
        h = rnd.uniform(6, 12)
        t = build_pine((x, y, -0.2), h, root)
        cyl("wr_cap", h * 0.13, h * 0.16, snow, r2=0.0, segs=10, parent=t, loc=(0, 0, h * 0.86))
        cyl("wr_cap2", h * 0.2, h * 0.06, snow, r2=h * 0.14, segs=10, parent=t, loc=(0, 0, h * 0.5))
    # warning sign on the right shoulder facing our traffic (coming along -Y)
    P["sign"] = build_road_sign(["BRIDGE ICES", "BEFORE ROAD"], (-5.4, 26.0, 0), root, font_path, w=2.2, h=1.4, rot_z=180)
    # stalled car with hazards + cones behind it (toward +Y)
    P["stalled"] = build_sedan(loc=(-WR_LANE, WR_STALL_Y, 0), paint="#7A2626", parent=root)
    P["stalled"]["root"].rotation_euler = (0, 0, R(180))
    P["hazards"] = []
    for sx in (-1, 1):
        for sy, yy in ((1, 2.33), (-1, -2.33)):
            P["hazards"].append(box("wr_haz", (0.2, 0.05, 0.08), "amber_glow", parent=P["stalled"]["root"], loc=(sx * 0.72, yy, 0.8)))
    for k, (x, y) in enumerate([(-WR_LANE - 0.6, WR_STALL_Y + 6.0), (-WR_LANE + 0.2, WR_STALL_Y + 8.5), (-WR_LANE + 1.0, WR_STALL_Y + 11.0)]):
        build_traffic_cone("wr_cone%d" % k, (x, y, 0.0), root)
    # overcast light: weak sun + big soft fill
    sun = bpy.data.lights.new("wr_sun", "SUN"); sun.energy = 1.6; sun.angle = R(12); sun.color = (0.92, 0.95, 1.0)
    so = link(bpy.data.objects.new("wr_sun", sun)); so.rotation_euler = (R(55), 0, R(150))
    P["sun"] = so
    return P


def build_giant_abs(font_path=None, loc=AB_LOC):
    """Giant ABS teaching model in the Latch Lab: brake rotor + hub (axis along Y, facing -Y) with a toothed tone ring and
    a wheel speed sensor, a caliper clamping the rotor top, a brake line to a hydraulic modulator block (valve plunger
    in an x-ray window) with a small computer box on top, a PRESSURE bar column and CAR / WHEEL speed bars.
    Returns dict; drive it with set_giant_abs."""
    G = {}
    root = G["root"] = empty("gabs", loc=loc)
    stand = _flatmat("gabs_stand", "#2A2E35", 0.5, metal=0.8)
    # pedestal + axle
    box("gabs_base", (2.4, 0.9, 0.06), stand, bevel=0.01, parent=root, loc=(-0.35, 0.15, -loc[2] + 0.03))
    box("gabs_post", (0.12, 0.12, loc[2] - 0.05), stand, bevel=0.01, parent=root, loc=(0, 0.25, -(loc[2]) / 2 + 0.02))
    cyl("gabs_axle", 0.06, 0.3, "dark", along="y", parent=root, loc=(0, 0.16, 0))
    spin = G["spin"] = empty("gabs_spin", root, (0, 0, 0))
    # rotor: lathe disc with a hat; drilled holes as dark dots
    lathe("gabs_rotor", [(0.17, -0.03), (AB_ROTOR_R, -0.03), (AB_ROTOR_R, 0.03), (0.17, 0.03)], "steel", steps=96, parent=spin, rot=(R(90), 0, 0))
    cyl("gabs_hat", 0.18, 0.12, "steel", along="y", parent=spin, loc=(0, -0.08, 0), bevel=0.01)
    cyl("gabs_hub", 0.09, 0.05, "dark", along="y", parent=spin, loc=(0, -0.16, 0), bevel=0.006)
    for i in range(5):
        a = 2 * math.pi * i / 5
        cyl("gabs_stud", 0.016, 0.06, "steel", segs=10, along="y", parent=spin, loc=(0.12 * math.cos(a), -0.17, 0.12 * math.sin(a)))
    for i in range(24):
        a = 2 * math.pi * (i + 0.5) / 24; r = 0.36 + 0.07 * (i % 2)
        cyl("gabs_hole", 0.014, 0.065, _flatmat("deep_black", "#020203", 0.9), segs=10, along="y", parent=spin, loc=(r * math.cos(a), 0, r * math.sin(a)))
    # tone ring (toothed) on the hat, in front of the rotor
    G["ring_mat"] = _flatmat("gabs_ring", "#8E949C", 0.35, metal=1.0)
    G["teeth"] = []
    torus("gabs_ring_base", AB_RING_R - 0.02, 0.018, G["ring_mat"], along="y", parent=spin, loc=(0, -0.1, 0))
    for i in range(36):
        a = 2 * math.pi * i / 36
        t = box("gabs_tooth", (0.028, 0.04, 0.045), G["ring_mat"], parent=spin, loc=((AB_RING_R + 0.01) * math.cos(a), -0.1, (AB_RING_R + 0.01) * math.sin(a)), rot=(0, -a + R(90), 0))
        G["teeth"].append(t)
    # wheel speed sensor at lower right, pointing at the ring
    sa = R(-35)
    sens = G["sensor"] = empty("gabs_sensor", root, ((AB_RING_R + 0.2) * math.cos(sa), -0.1, (AB_RING_R + 0.2) * math.sin(sa)), (0, 90 - math.degrees(sa), 0))
    cyl("gabs_sens_body", 0.035, 0.24, "dark", parent=sens, loc=(0, 0, 0.0), bevel=0.006)
    G["sens_tip"] = cyl("gabs_sens_tip", 0.026, 0.03, "cyan_glow", parent=sens, loc=(0, 0, -0.13))
    G["sens_tip_off"] = cyl("gabs_sens_tip_off", 0.026, 0.03, "steel", parent=sens, loc=(0, 0, -0.13))
    # caliper over the top of the rotor (pads either side of the disc), fixed to the root
    cal = G["caliper"] = empty("gabs_caliper", root, (0, 0, AB_ROTOR_R - 0.06))
    G["cal_mat"] = _flatmat("gabs_cal", "#F59E0B", 0.38, coat=0.6)
    box("gabs_cal_bridge", (0.34, 0.24, 0.07), G["cal_mat"], bevel=0.02, parent=cal, loc=(0, 0, 0.15))
    for sy in (-1, 1):
        box("gabs_cal_side", (0.34, 0.06, 0.26), G["cal_mat"], bevel=0.02, parent=cal, loc=(0, sy * 0.1, 0.05))
    G["pads"] = []
    for sy in (-1, 1):
        p = box("gabs_pad", (0.28, 0.025, 0.16), _flatmat("gabs_pad", "#3B3631", 0.9, bump=(80, 0.3)), parent=cal, loc=(0, sy * 0.06, 0.01))
        G["pads"].append((p, sy))
    # modulator (hydraulic unit) block on the left, low; valve plunger behind an x-ray window; computer box on top
    mod = G["mod"] = empty("gabs_mod", root, (-1.0, 0.0, -0.55))
    box("gabs_mod_block", (0.46, 0.34, 0.32), _flatmat("gabs_alu", "#A9B0B9", 0.32, metal=1.0), bevel=0.02, parent=mod)
    box("gabs_mod_window", (0.2, 0.01, 0.22), "glass_dark", parent=mod, loc=(0.08, -0.172, 0.0))
    G["valve"] = empty("gabs_valve", mod, (0.08, -0.18, -0.06))
    G["valve_mat_ok"] = mat("steel"); G["valve_mat_hi"] = mat("amber_glow")
    G["valve_rod"] = cyl("gabs_valve_rod", 0.035, 0.12, "steel", parent=G["valve"], loc=(0, 0, 0.06))
    cyl("gabs_valve_seat", 0.05, 0.02, "dark", parent=mod, loc=(0.08, -0.18, -0.075))
    box("gabs_motor", (0.18, 0.2, 0.18), "dark", bevel=0.02, parent=mod, loc=(-0.31, 0.0, -0.02))
    ecu = G["ecu"] = empty("gabs_ecu", mod, (0.0, 0.0, 0.23))
    box("gabs_ecu_box", (0.4, 0.28, 0.14), "navy", bevel=0.02, parent=ecu)
    G["ecu_led"] = box("gabs_ecu_led", (0.3, 0.01, 0.02), "cyan_glow", parent=ecu, loc=(0, -0.142, 0.02))
    G["ecu_led_hi"] = box("gabs_ecu_led_hi", (0.3, 0.012, 0.03), "amber_glow", parent=ecu, loc=(0, -0.143, 0.02))
    # brake line: modulator -> caliper, a steel tube with a glowing fluid core whose brightness follows pressure
    pts = [(-0.77, 0.0, -0.5), (-0.55, -0.02, -0.3), (-0.5, -0.02, 0.35), (-0.3, 0.0, AB_ROTOR_R + 0.2), (-0.17, 0.0, AB_ROTOR_R + 0.1)]
    _curve("gabs_line", pts, 0.022, "steel", parent=root, kind="BEZIER")
    fm, nt, b = _mat("LL_gabs_fluid")
    b.inputs["Base Color"].default_value = lin(AMBER); b.inputs["Emission Color"].default_value = lin(AMBER)
    b.inputs["Emission Strength"].default_value = 6.0
    G["fluid_mat"] = b
    pts2 = [(p[0], p[1] - 0.024, p[2]) for p in pts]
    G["fluid"] = _curve("gabs_fluid", pts2, 0.012, fm, parent=root, kind="BEZIER")
    # sensor wire to the computer
    _curve("gabs_wire", [((AB_RING_R + 0.32) * math.cos(sa), -0.1, (AB_RING_R + 0.32) * math.sin(sa)), (0.45, -0.1, -0.6),
                         (-0.2, -0.1, -0.75), (-0.8, -0.1, -0.33)], 0.01, "dark", parent=root, kind="BEZIER")
    # PRESSURE column (left of the modulator) and CAR / WHEEL speed bars (right of the rotor)
    col = G["pcol"] = empty("gabs_pcol", root, (-1.42, -0.05, -0.62))
    box("gabs_pcol_frame_l", (0.02, 0.03, 0.82), "steel", parent=col, loc=(-0.08, 0, 0.41))
    box("gabs_pcol_frame_r", (0.02, 0.03, 0.82), "steel", parent=col, loc=(0.08, 0, 0.41))
    box("gabs_pcol_frame_b", (0.18, 0.03, 0.02), "steel", parent=col, loc=(0, 0, 0.0))
    box("gabs_pcol_back", (0.16, 0.01, 0.8), _flatmat("gabs_back", "#0A1428", 0.8), parent=col, loc=(0, 0.02, 0.41))
    G["pfill"] = box("gabs_pfill", (0.13, 0.02, 0.78), "amber_glow", parent=col, loc=(0, 0, 0.4))
    G["pfill"].data.transform(Matrix.Translation((0, 0, 0.39)))      # origin at the bottom
    G["pfill"].location = (0, 0, 0.01)
    text("gabs_plabel", "PRESSURE", 0.06, "white_glow", font_path, extrude=0.003, parent=col, loc=(0, -0.02, 0.88), rot=(R(90), 0, 0))
    bars = G["bars"] = empty("gabs_bars", root, (0.72, -0.05, 0.42))
    G["bar"] = {}
    for k, (nm, z) in enumerate((("CAR", 0.1), ("WHEEL", -0.06))):
        text("gabs_blabel", nm, 0.055, "white_glow", font_path, extrude=0.003, align="LEFT", parent=bars, loc=(0, -0.02, z - 0.02), rot=(R(90), 0, 0))
        box("gabs_btrack", (0.46, 0.01, 0.06), _flatmat("gabs_back", "#0A1428", 0.8), parent=bars, loc=(0.48, 0.01, z))
        f = box("gabs_bfill_" + nm, (0.44, 0.02, 0.045), "cyan_glow" if k == 0 else "amber_glow", parent=bars, loc=(0.48, 0, z))
        f.data.transform(Matrix.Translation((0.22, 0, 0))); f.location = (0.26, 0, z)
        G["bar"][nm] = f
    return G


def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def set_giant_abs(G, angle=0.0, pressure=1.0, valve=0.0, pulse=False, ecu_hi=False, hi=(), car=1.0, wheel=1.0, bars=True):
    """angle: rotor angle (rad). pressure 0..1 (caliper clamp, fluid glow, PRESSURE column). valve 0..1 (plunger lifts,
    release). pulse: sensor tip lit. hi: subset of ("ring", "sensor", "valve", "caliper", "ecu")."""
    G["spin"].rotation_euler = (0, angle, 0)
    for p, sy in G["pads"]:
        p.location = (0, sy * (0.06 - 0.0 * pressure) + sy * 0.012 * (1 - pressure), 0.01)
    G["fluid_mat"].inputs["Emission Strength"].default_value = 0.4 + 7.0 * pressure
    G["pfill"].scale = (1, 1, max(0.02, pressure))
    G["valve"].location = (0.08, -0.18, -0.06 + 0.07 * valve)
    G["valve_rod"].data.materials[0] = G["valve_mat_hi"] if ("valve" in hi) else G["valve_mat_ok"]
    G["sens_tip"].hide_render = not (pulse or "sensor" in hi); G["sens_tip_off"].hide_render = not G["sens_tip"].hide_render
    G["ecu_led_hi"].hide_render = not (ecu_hi or "ecu" in hi)
    ring_hi = "ring" in hi
    _bsdf(G["ring_mat"]).inputs["Emission Color"].default_value = lin(AMBER)
    _bsdf(G["ring_mat"]).inputs["Emission Strength"].default_value = 3.0 if ring_hi else 0.0
    _bsdf(G["cal_mat"]).inputs["Emission Color"].default_value = lin(AMBER)
    _bsdf(G["cal_mat"]).inputs["Emission Strength"].default_value = 1.5 * pressure if "caliper" in hi else 0.0
    G["bar"]["CAR"].scale = (max(0.02, car), 1, 1); G["bar"]["WHEEL"].scale = (max(0.02, wheel), 1, 1)
    show(G["bars"], bars)
