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
    cu.materials.append(mat(material))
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
