"""007 What if a truck's brakes fail on a steep downhill? Mountain highway on a 6% grade, a generic semi (Rivet drives),
cutaway drum brake in the Latch Lab (brake fade), and a runaway truck ramp: gravel arrester bed climbing uphill."""
import os, math
import bpy
from mathutils import Vector, Matrix, Euler

S = [0.0, 2.557, 5.365, 9.169, 12.443, 15.797, 18.785, 21.721, 24.36, 29.387, 32.95, 35.855, 39.821, 44.407, 50.1]
W = {"downhill": 1.62, "weigh": 3.6, "pounds": 4.54, "brakes": 6.82, "heat": 8.44, "drums": 9.36, "hot": 10.1,
     "expand": 10.66, "shoes": 11.66, "linings": 12.46, "grip": 13.04, "fade": 14.94, "pedal": 15.84, "down": 16.6,
     "speeding": 17.76, "ramps": 20.9, "gravel": 22.38, "three": 23.12, "stones": 24.4, "round": 25.0, "size": 26.4,
     "roll": 27.36, "truck": 29.4, "sinks": 29.58, "foot": 30.44, "wheel": 31.2, "plow": 32.0, "climb": 33.56,
     "uphill": 33.96, "gravity": 34.74, "design": 36.08, "90": 38.14, "avoid": 39.88, "low": 41.4, "gear": 41.6,
     "short": 42.18, "firm": 42.48, "brake2": 42.88, "wall": 45.64, "follow": 48.22}
GA = math.atan(0.06)                     # 6% grade
MW = Matrix.Rotation(-GA, 4, "X")        # highway-local -> world
LAB = Vector((-400.0, 0.0, 0.0))
LANE = 1.8


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def build(ll, sc, ctx):
    F = ctx["font"]
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.9, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "sunrise", 0.9)
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(2.5); sun.color = (1.0, 0.93, 0.82)
    so = ll.link(bpy.data.objects.new("sun", sun)); so.rotation_euler = (math.radians(50), 0, math.radians(215))
    st = {"ll": ll, "sc": sc}
    st["H"] = H = ll.build_mountain_highway(F)
    H["root"].rotation_euler = (-GA, 0, 0)
    st["T"] = T = ll.build_semi_truck(F)
    T["root"].parent = H["root"]
    # Rivet drives (seated, hands on the wheel)
    st["rv_cab"], st["Jc"] = ll.build_rivet("stand", loc=(-0.55, -1.25, 0.915), rot_z=180, font_path=F)
    st["rv_cab"].parent = T["cab"]
    # Rivet outside for the ending (on the ramp curb)
    st["rv_out"], st["Jo"] = ll.build_rivet("stand", font_path=F)
    st["rv_out"].parent = H["bed"]
    # wheel-in-gravel mounds (visible once the truck is in the bed)
    gm = ll._road_mats()["gravel"]
    st["mounds"] = []
    for y in (0.75, -2.85, -4.15 - 0.0, -13.85):
        o = ll.ball("mound", 1.0, gm, scale=(1.5, 0.55, 0.32), parent=T["root"], loc=(0, y, 0.0))
        st["mounds"].append(o)
    # Latch Lab with the cutaway drum brake
    lab = ll.build_latch_lab(F, sign=False); lab.location = LAB
    st["D"] = D = ll.build_brake_drum(F)
    D["root"].location = LAB + Vector((0.0, 0.6, 1.35)); D["root"].scale = (2.2, 2.2, 2.2)
    ll.box("pedestal", (0.6, 0.6, 0.7), "navy", bevel=0.03, loc=tuple(LAB + Vector((0.0, 0.9, 0.35))))
    ll.cyl("post", 0.05, 0.4, "steel", loc=tuple(LAB + Vector((0.0, 0.9, 0.85))))
    st["rv_lab"], st["Jl"] = ll.build_rivet("present", loc=tuple(LAB + Vector((-1.15, 0.9, 0.0))), rot_z=-20, font_path=F)
    for nm, p, tg, sz, pw, colr in [("lkey", (-2.4, -2.6, 3.2), (0, 0.6, 1.3), 2.0, 380, (1, 0.95, 0.88)),
                                    ("lfill", (2.8, -2.2, 1.6), (0, 0.6, 1.3), 2.6, 120, (0.75, 0.85, 1)),
                                    ("lrim", (1.8, 2.6, 3.0), (0, 0.6, 1.3), 1.2, 300, (1, 0.72, 0.35)),
                                    ("ltop", (0, 0.4, 4.4), (0, 0.4, 0), 4.0, 150, (0.9, 0.95, 1))]:
        ll.area(nm, tuple(LAB + Vector(p)), tuple(LAB + Vector(tg)), sz, pw, colr)
    # radial expansion arrows (cyan) around the drum
    st["exp_arrows"] = []
    for k in range(6):
        a = math.radians(30 + k * 60)
        c = LAB + Vector((0.0, 0.5, 1.35))
        p0 = c + Vector((0.58 * math.cos(a), 0, 0.58 * math.sin(a))); p1 = c + Vector((0.78 * math.cos(a), 0, 0.78 * math.sin(a)))
        st["exp_arrows"].append(ll.arrow("exp", tuple(p0), tuple(p1), "cyan_glow", r=0.01, head=0.05))
    # gravel macro patch on the bed (bed-local y=22)
    gy = 22.0
    st["patch"], st["stones"] = ll.build_gravel_patch(loc=(0.0, gy, 0.0), parent=H["bed"], size=(0.9, 0.7), r=0.011)
    st["patch_loc"] = Vector((ll.RMP_X, ll.RMP_Y0 + gy * math.cos(math.atan(ll.RMP_SLOPE)), ll.ramp_z(ll.RMP_Y0 + gy)))
    st["roll"] = sorted(st["stones"], key=lambda o: (abs(o.location.y - 0.0), o.location.x))[:0]
    hl = [o for o in st["stones"] if abs(o.location.y) < 0.02 and o.location.z > 0.02 and -0.25 < o.location.x < 0.05]
    st["roll"] = hl[:8]
    for o in st["roll"]:
        o["home"] = tuple(o.location); o["rot0"] = tuple(o.rotation_euler)
    # tags (world space, turned to face the camera each frame)
    st["tags"] = {}
    hd = ll._flatmat("hot_drum", "#6A3A20", 0.35, metal=0.7)
    b = hd.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = ll.lin("#FF7A1A"); b.inputs["Emission Strength"].default_value = 0.55
    st["hot_drum"] = hd
    hg = ll._flatmat("hot_glow", "#7A2A08", 0.4)
    b = hg.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = ll.lin("#FF6A10"); b.inputs["Emission Strength"].default_value = 2.5
    st["hot_glow"] = hg
    # interior cab light and wheel fill light (shown only in their shots)
    st["cab_light"] = ll.area("cab_light", (0, 0, 0), (0, 0, -1), 1.0, 90, (1, 0.9, 0.78))
    st["wheel_fill"] = ll.area("wheel_fill", (0, 0, 0), (0, 0, -1), 2.0, 600, (1, 0.95, 0.9))

    def tag(key, body, size, m):
        st["tags"][key] = ll.text("tag_" + key, body, size, m, F, extrude=0.004)
    tag("lb", "80,000 LB", 1.1, "amber_soft"); tag("lb_m", "(36,000 KG)", 0.55, "white_glow")
    tag("heat", "HEAT", 0.22, "amber_soft")
    tag("expand", "DRUM EXPANDS", 0.16, "amber_soft"); tag("fade", "BRAKE FADE", 0.2, "amber_soft")
    tag("mph", "55 MPH", 0.07, "amber_glow")
    tag("deep", "3 FT", 0.6, "amber_soft"); tag("deep_m", "(0.9 M)", 0.3, "white_glow")
    tag("round", "ROUND, ONE SIZE", 0.04, "amber_soft")
    tag("sink", "12 IN (30 CM)", 0.5, "amber_soft")
    tag("gravity", "GRAVITY", 1.4, "cyan_glow")
    tag("ninety", "90 MPH", 3.0, "amber_soft"); tag("ninety_m", "(145 KM/H)", 1.5, "white_glow")
    tag("gear", "LOW GEAR", 0.05, "amber_soft"); tag("taps", "SHORT, FIRM", 0.05, "amber_soft")
    st["dim"] = ll.arrow("dim", (0, 0, 0), (0, 0, 1), "cyan_glow", r=0.05, head=0.25)
    st["grav"] = ll.arrow("grav", (0, 0, 0), (0, 1, 0), "cyan_glow", r=0.15, head=1.2)
    st["sinkarrow"] = ll.arrow("sinkar", (0, 0, 0), (0, 0, 1), "cyan_glow", r=0.03, head=0.15)
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36; cam.clip_end = 2000
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# ------------------------------------------------------------------ truck state per shot (highway-local)
def approach_x(y, ll):
    ya, yb = ll.RMP_Y0 - 40, ll.RMP_Y0
    u = max(0.0, min(1.0, (y - ya) / (yb - ya)))
    return LANE + (ll.RMP_X - LANE) * u * u * (3 - 2 * u), (ll.RMP_X - LANE) * 6 * u * (1 - u) / (yb - ya)


def truck_y(name, t):
    if name == "hook":   return -18 + 7 * t
    if name == "weight": return -20 + 18 * (t - S[1])
    if name in ("heat",): return -40 + 22 * (t - S[2])
    if name in ("pedal", "speed"): return -80 + (20 + 2.0 * (t - S[5])) * (t - S[5])
    if name == "ramps":  return -5 + 26 * (t - S[6])
    if name == "ninety": return 8 + 15 * (t - S[11])
    if name in ("gear", "taps"): return -120 + 15 * (t - S[12])
    if name == "sinks":                                   # decelerating through the bed
        u = (t - S[9]) / (S[10] - S[9]); return 68 + 32 * (1 - (1 - u) ** 2)
    if name == "uphill": return 100 + 12 * ease((t - S[10]) / 2.4)
    if name in ("wall", "outro"): return 112
    return 0.0


def truck_pose(st, name, t):
    ll = st["ll"]; y = truck_y(name, t)
    x, dxdy = approach_x(y, ll)
    yaw = -math.atan(dxdy) if y < ll.RMP_Y0 else 0.0
    z, pitch, sink = 0.0, 0.0, 0.0
    if y >= ll.RMP_Y0:
        full = min(1.0, (y - ll.RMP_Y0) / 17.0)
        sink = 0.30 * min(1.0, (y - ll.RMP_Y0) / 6.0)
        pitch = math.atan(ll.RMP_SLOPE) * full
        z = ll.ramp_z(y) - sink
    return Vector((x, y, z)), pitch, yaw, sink


# ------------------------------------------------------------------ shots
# each: (start, name, space, cam0, cam1, tgt0, tgt1, lens, fstop); space: hw | truck | lab | patch
SHOTS = [
    (S[0],  "hook",   "hw",    (4.4, 5.0, 0.5), (4.2, 5.5, 0.6), "T(0,1,1.9)", "T(0,0,2.1)", 26, None),
    (S[1],  "weight", "hw",    (-12, 6, 2.6), (-12, 11, 3.0), "T(0,-7,2.2)", "T(0,-7,2.6)", 22, None),
    (S[2],  "heat",   "truck", (3.4, -2.6, 0.55), (3.3, -3.2, 0.6), (1.2, -4.3, 0.55), (1.2, -4.4, 0.55), 30, None),
    (S[3],  "drum",   "lab",   (0.2, -1.9, 1.5), (0.0, -1.55, 1.45), (-0.25, 0.6, 1.25), (0.0, 0.6, 1.35), 30, None),
    (S[4],  "lining", "lab",   (0.45, -0.75, 1.75), (0.4, -0.62, 1.72), (0.1, 0.5, 1.55), (0.1, 0.5, 1.55), 34, 4.0),
    (S[5],  "pedal",  "truck", (0.05, -0.45, 1.75), (0.0, -0.4, 1.72), (-0.65, -0.72, 1.4), (-0.65, -0.72, 1.38), 24, 3.0),
    (17.2,  "speed",  "truck", (0.6, -1.8, 2.5), (0.55, -1.7, 2.48), (-0.9, 0.2, 2.05), (-0.9, 0.2, 2.05), 16, None),
    (S[6],  "ramps",  "hw",    (-14, -30, 22), (-12, -20, 20), (6, 55, 0), (7, 62, 1), 24, None),
    (S[7],  "deep",   "hw",    (0.2, 87.5, 3.0), (0.6, 88.0, 3.0), (5.6, 92.8, 3.1), (5.6, 93.0, 3.1), 26, None),
    (S[8],  "stones", "patch", (0.42, -0.42, 0.24), (0.32, -0.36, 0.2), (0.0, 0.0, 0.0), (-0.05, 0.0, 0.0), 40, 4.0),
    (S[9],  "sinks",  "hw",    (19, 76, 4.4), (19, 92, 6.2), "T(0,-2,0.6)", "T(0,-2,0.6)", 26, None),
    (S[10], "uphill", "hw",    (40, 96, 16), (40, 100, 16.5), (10, 104, 6.5), (10, 108, 7.0), 28, None),
    (S[11], "ninety", "hw",    (-1.5, -2, 9), (0.5, 16, 10), (7, 60, 2), (9, 72, 3), 24, None),
    (S[12], "gear",   "truck", (0.35, -1.35, 2.25), (0.3, -1.25, 2.2), (-0.15, -0.95, 1.75), (-0.15, -0.95, 1.78), 24, 3.0),
    (42.3,  "taps",   "truck", (0.05, -0.45, 1.75), (0.0, -0.4, 1.72), (-0.65, -0.72, 1.4), (-0.65, -0.72, 1.38), 24, 3.0),
    (S[13], "wall",   "hw",    (19, 128, 15), (18, 126, 14.4), (10, 112, 12.2), (10, 112, 12.0), 30, None),
    (48.1,  "outro",  "hw",    (18, 126, 14.4), (17.8, 125.6, 14.3), (14.6, 116, 12.6), (14.6, 116, 12.6), 34, None),
]


def animate(st, t):
    ll, H, T, D = st["ll"], st["H"], st["T"], st["D"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, space, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    # truck
    pos, pitch, yaw, sink = truck_pose(st, name, t)
    T["root"].location = pos; T["root"].rotation_euler = (pitch, 0, yaw)
    TL = Matrix.Translation(pos) @ Euler((pitch, 0, yaw)).to_matrix().to_4x4()
    TW = MW @ TL
    spin = -truck_y(name, t) / 0.51
    if name in ("wall", "outro"):
        spin = -112 / 0.51
    for w in T["wheels"]:
        w.rotation_euler = (spin, 0, 0)
    for m in st["mounds"]:
        ll.show(m, sink > 0.05)
        m.location.z = sink - 0.04
    # camera
    def P(p, sp):
        if isinstance(p, str):                       # "T(x,y,z)" = truck-local point
            v = Vector(eval(p[1:])); return TW @ v
        if sp == "hw":    return MW @ Vector(p)
        if sp == "truck": return TW @ Vector(p)
        if sp == "lab":   return LAB + Vector(p)
        if sp == "patch": return MW @ (st["patch_loc"] + Vector(p) * 1.0)
    loc = P(c0, space).lerp(P(c1, space), e); tgt = P(g0, space).lerp(P(g1, space), e)
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length
    incab = space == "truck" and name != "heat"
    cl = st["cab_light"]; cl.hide_render = not incab
    cl.location = TW @ Vector((-0.2, -0.9, 3.0)); cl.rotation_euler = (TW.to_3x3() @ Vector((0, 0, -1))).to_track_quat("-Z", "Y").to_euler()
    wf = st["wheel_fill"]; wf.hide_render = name != "heat"
    wf.location = TW @ Vector((4.5, -3.0, 1.6)); wf.rotation_euler = (TW @ Vector((1.2, -4.3, 0.5)) - wf.location).to_track_quat("-Z", "Y").to_euler()
    # brake heat: drive/trailer drums glow during the long grade
    hot = 0.0
    if name == "heat":
        hot = ease((t - W["brakes"]) / (W["heat"] - W["brakes"] + 0.3))
    elif name in ("pedal", "speed"):
        hot = 1.0
    dm = st["hot_glow"] if hot > 0.66 else (st["hot_drum"] if hot > 0.25 else ll.mat("dark"))
    for d in T["drums"]:
        d.material_slots[0].material = dm
    # drum cutaway: expansion + glow, linings flicker on fade
    ex = 0.0
    if name == "drum":
        ex = ease((t - W["expand"]) / 0.9)
    elif name == "lining":
        ex = 1.0
    D["drum"].scale = (1 + 0.09 * ex, 1 + 0.09 * ex, 1.0)
    D["drum_mesh"].material_slots[0].material = st["hot_drum"] if (name == "drum" and t >= W["hot"] - 0.05) or name == "lining" else ll.mat("steel")
    fl = name == "lining" and t >= W["linings"] - 0.05 and int(t * 8) % 2 == 0
    for ln in D["linings"]:
        ln.material_slots[0].material = st["hot_glow"] if fl else bpy.data.materials["LL_lining"]
    for a in st["exp_arrows"]:
        ll.show(a, name == "drum" and t >= W["expand"] - 0.05)
    # gravel window for the depth shot
    ll.show(H["fill_gap"], name != "deep")
    # gravel: highlighted stones glow on "round", roll on "roll"
    for k, o in enumerate(st["roll"]):
        glow = name == "stones" and t >= W["round"] - 0.05
        o.material_slots[0].material = ll.mat("amber_paint") if glow else bpy.data.materials["LL_stone_a"]
        r = ease((t - W["roll"]) / 1.0) if name == "stones" else 0.0
        hx, hy, hz = o["home"]
        o.location = (hx + 0.06 * r, hy, hz)
        o.rotation_euler = (o["rot0"][0], o["rot0"][1] + 0.06 * r / o.scale[0], o["rot0"][2])
    # speedo
    if name in ("pedal", "speed"):
        T["speedo"].data.body = str(int(55 + 17 * ease((t - W["down"]) / 2.0)))
    else:
        T["speedo"].data.body = "35" if name in ("gear", "taps") else "55"
    # pedal / gear
    press = 0.0
    if name == "pedal":
        press = ease((t - W["pedal"]) / 0.4)
    elif name == "speed":
        press = 1.0
    elif name == "taps":
        k = (t - W["firm"]); press = 1.0 if 0.0 <= k % 1.2 < 0.7 else 0.0
    piv = next(o for o in T["pedal"].children if o.name.startswith("pedal_pivot"))
    piv.rotation_euler = (math.radians(-(24 - 20 * press)), 0, 0)
    gk = ease((t - W["gear"] + 0.3) / 0.5) if name == "gear" else (1.0 if name == "taps" else 0.0)
    T["gear"].rotation_euler = (math.radians(14 * gk), 0, 0)
    # Rivet driving: seated, hands on wheel; right foot on the pedal; right hand to the gear lever in "gear"
    seat = {"hip_R": (-80, 0, 0), "knee_R": (50 + 4 * press, 0, 0), "ankle_R": (-24 - 8 * press, 0, 0),
            "hip_L": (-90, 0, 4), "knee_L": (88, 0, 0),
            "shoulder_R": (-62, -8, 0), "elbow_R": (-38, 0, 0), "shoulder_L": (-62, 8, 0), "elbow_L": (-38, 0, 0),
            "head": (4, 0, 0)}
    if name == "gear":
        k = ease((t - W["low"] + 0.6) / 0.5)
        seat["shoulder_R"] = (-62 + 30 * k, -8 - 14 * k, 0); seat["elbow_R"] = (-38 - 22 * k, 0, 0); seat["head"] = (16 * k, 0, -20 * k)
    if name in ("speed",):
        seat["head"] = (0, 0, 6 * math.sin(t * 9))
    ll.set_pose(st["Jc"], seat)
    # Rivet outside at the end, on the curb next to the stopped truck
    out = name in ("wall", "outro")
    ll.show(st["rv_out"], out)
    if out:
        st["rv_out"].location = (4.3, 56.5, 0.45)
        st["rv_out"].rotation_euler = (0, 0, math.radians(150))
        if name == "wall":
            ll.set_pose(st["Jo"], "thumbs" if t >= W["wall"] - 0.2 else "present")
        else:
            ll.set_pose(st["Jo"], "wave", {"elbow_R": (0, 18 * math.sin(t * 7), 0)})
    ll.set_pose(st["Jl"], "present", {"head": (2 * math.sin(t * 2), 0, 0)})
    # tags: position (world) and turn to face the camera
    tags = st["tags"]
    vis = {}

    def put(key, p, show):
        o = tags[key]; o.hide_render = not show
        if show:
            o.location = p; o.rotation_euler = (loc - Vector(p)).to_track_quat("Z", "Y").to_euler()
    put("lb", TW @ Vector((-1.5, -7.5, 5.9)), name == "weight" and t >= W["weigh"] - 0.1)
    put("lb_m", TW @ Vector((-1.5, -7.5, 4.8)), name == "weight" and t >= W["weigh"] - 0.1)
    put("heat", TW @ Vector((1.7, -4.25, 1.2)), name == "heat" and t >= W["heat"] - 0.1)
    put("expand", LAB + Vector((0.0, 0.3, 2.05)), name == "drum" and t >= W["expand"] - 0.1)
    put("fade", LAB + Vector((0.0, 0.3, 2.0)), name == "lining" and t >= W["fade"] - 0.15)
    put("mph", TW @ Vector((-0.2, -0.45, 2.23)), name == "speed")
    T["speedo"].hide_render = name not in ("speed", "pedal", "gear", "taps")
    tags["mph"].data.body = T["speedo"].data.body + " MPH"
    gx0 = Vector((ll.RMP_X - ll.RMP_W / 2 - 0.3, ll.RMP_Y0 + 33 * math.cos(math.atan(ll.RMP_SLOPE)), 0))
    gz = ll.ramp_z(gx0.y)
    put("deep", MW @ Vector((gx0.x - 1.2, gx0.y + 1.2, gz + 1.0)), name == "deep" and t >= W["three"] - 0.1)
    put("deep_m", MW @ Vector((gx0.x - 1.2, gx0.y + 1.2, gz + 0.25)), name == "deep" and t >= W["three"] - 0.1)
    st["dim"].location = MW @ Vector((gx0.x - 0.2, gx0.y, gz - 0.9)); st["dim"].rotation_euler = (-GA, 0, 0)
    st["dim"].scale = (1, 1, 0.9 * ease((t - W["three"]) / 0.5) + 1e-3) if name == "deep" else (1, 1, 1e-3)
    ll.show(st["dim"], name == "deep" and t >= W["three"] - 0.05)
    put("round", MW @ (st["patch_loc"] + Vector((-0.14, 0.12, 0.09))), name == "stones" and t >= W["round"] - 0.1)
    put("sink", TW @ Vector((3.0, -2.0, 4.4)), name == "sinks" and t >= W["foot"] - 0.15)
    st["sinkarrow"].location = TW @ Vector((1.5, -3.6, 0.95)); st["sinkarrow"].rotation_euler = (math.pi + pitch - GA, 0, 0)
    st["sinkarrow"].scale = (1, 1, 0.3 / 1.0 * 1.6)
    ll.show(st["sinkarrow"], name == "sinks" and t >= W["foot"] - 0.15)
    put("gravity", TW @ Vector((4.5, -6.0, 6.5)), name == "uphill" and t >= W["gravity"] - 0.15)
    st["grav"].location = TW @ Vector((3.5, 0.0, 4.4))
    st["grav"].rotation_euler = (Vector((0, -1, 0))).to_track_quat("Z", "X").to_euler()
    gdir = (MW @ Matrix.Rotation(pitch, 4, "X")).to_3x3() @ Vector((0, -1, 0))
    st["grav"].rotation_euler = gdir.to_track_quat("Z", "X").to_euler()
    st["grav"].scale = (1, 1, 10 * ease((t - W["gravity"]) / 0.6) + 1e-3)
    ll.show(st["grav"], name == "uphill" and t >= W["gravity"] - 0.1)
    put("ninety", MW @ Vector((ll.RMP_X, ll.RMP_Y0 + 8, 6.5)), name == "ninety" and t >= W["90"] - 0.15)
    put("ninety_m", MW @ Vector((ll.RMP_X, ll.RMP_Y0 + 8, 3.9)), name == "ninety" and t >= W["90"] - 0.15)
    put("gear", TW @ Vector((-0.32, -0.72, 1.72)), name == "gear" and t >= W["gear"] - 0.1)
    put("taps", TW @ Vector((-0.5, -0.55, 1.62)), name == "taps")
