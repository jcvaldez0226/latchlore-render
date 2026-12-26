"""005 What if you pull an airplane door handle mid-flight? Cabin section with a plug door (inside), skin + wing in a sky HDRI (outside)."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 3.78, 5.51, 8.01, 11.90, 13.54, 17.74, 23.16, 25.51, 28.58, 31.63, 34.73, 38.16, 43.55, 45.05, 47.0]
W = {"pulled": 0.44, "35k": 1.94, "budge": 4.06, "inch": 4.84, "pumped": 6.54, "balloon": 7.24, "8k": 10.26,
     "thinner": 12.74, "presses": 13.9, "8": 16.44, "6ft": 18.02, "wide": 20.12, "24k": 21.2, "plug": 24.44,
     "bigger": 25.92, "cork": 27.32, "inward": 29.74, "swing": 30.74, "pushes": 32.48, "seals": 33.84,
     "lock": 35.82, "flight": 37.48, "drops": 39.52, "zero": 40.12, "open": 41.4, "emergency": 42.5, "air": 43.6}
RIV = (-0.80, 1.52, 0.0)


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def win(t, a, b, fade=0.25):
    """1 inside [a, b] with short fades."""
    return ease((t - a) / fade) * (1 - ease((t - b) / fade))


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=1.0, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "sunrise", 1.0)
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.0; sun.angle = math.radians(2.0); sun.color = (1.0, 0.95, 0.88)
    so = ll.link(bpy.data.objects.new("sun", sun)); so.rotation_euler = (math.radians(40), 0, math.radians(150))
    st = {"ll": ll, "sc": sc}
    st["cabin"], st["C"] = ll.build_airplane_cabin(ctx["font"])
    st["D"] = ll.build_plug_door(ctx["font"])
    ll.build_bolt_receivers()
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=RIV, rot_z=90, font_path=ctx["font"])
    # interior lights
    ll.area("door_key", (-1.2, -0.6, 2.6), (0, 1.9, 1.0), 1.0, 70, (1, 0.94, 0.86))
    ll.area("door_fill", (1.4, 0.2, 1.4), (0, 1.9, 1.0), 0.8, 22, (0.8, 0.88, 1))
    ll.area("cabin_top_a", (-2.5, 0, 2.9), (-2.5, 0, 0), 2.0, 60, (1, 0.96, 0.9))
    ll.area("cabin_top_b", (2.5, 0, 2.9), (2.5, 0, 0), 2.0, 60, (1, 0.96, 0.9))
    F = ctx["font"]
    def tag(key, body, size, m, loc, rot=(math.radians(90), 0, 0)):
        st.setdefault("tags", {})[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.004, loc=loc, rot=rot)
    # cabin readouts (inside, on the bulkhead area left of the door) and outside labels
    tag("alt", "ALT 35,000 FT", 0.13, "amber_soft", (-1.05, 1.62, 1.86), (math.radians(82), 0, 0))
    tag("alt_m", "(10,700 M)", 0.09, "white_glow", (-1.05, 1.60, 1.73), (math.radians(82), 0, 0))
    tag("alt0", "ALT 0 FT", 0.13, "amber_soft", (-1.05, 1.62, 1.86), (math.radians(82), 0, 0))
    tag("cab8k", "CABIN ~8,000 FT", 0.62, "amber_soft", (-0.6, 3.4, 3.75), (math.radians(90), 0, math.pi))
    tag("cab8k_m", "(2,400 M)", 0.42, "white_glow", (-0.6, 3.4, 3.15), (math.radians(90), 0, math.pi))
    tag("out35", "OUTSIDE 35,000 FT", 0.62, "white_glow", (0.3, 3.4, 3.75), (math.radians(90), 0, math.pi))
    tag("ext35", "35,000 FT", 0.5, "amber_soft", (0.0, 3.0, 2.95), (math.radians(90), 0, math.pi))
    tag("ext35_m", "(10,700 M)", 0.3, "white_glow", (0.0, 3.0, 2.5), (math.radians(90), 0, math.pi))
    tag("psi", "8 PSI", 0.16, "amber_soft", (-0.72, 1.45, 1.62))
    tag("psi_m", "(55 KPA)", 0.08, "white_glow", (-0.72, 1.45, 1.50))
    tag("dim", "6 FT x 3.5 FT", 0.12, "white_glow", (0.0, 1.55, 2.06))
    tag("dim_m", "(1.8 x 1.1 M)", 0.08, "white_glow", (0.0, 1.55, 1.95))
    tag("lb", "24,000 LB", 0.2, "amber_soft", (0.0, 1.30, 1.12))
    tag("lb_m", "(10,900 KG)", 0.1, "white_glow", (0.0, 1.30, 0.97))
    # pressure arrows on the door (cabin -> door, +Y), and a radial ring for the "balloon" view
    st["parrows"] = []
    for x in (-0.3, 0.0, 0.3):
        for z in (0.45, 0.8, 1.15, 1.5):
            y1 = ll.wall_y(z, 1.90) - 0.06
            st["parrows"].append(ll.arrow("p_arrow", (x, y1 - 0.42, z), (x, y1, z), "cyan_glow", r=0.008, head=0.05))
    st["rarrows"] = []
    for x in (-4.0, -3.2, -2.4, -1.2, 1.2, 2.4):
        for k in range(10):
            a = 2 * math.pi * k / 10
            d = Vector((0, math.cos(a), math.sin(a)))
            c = Vector((x, 0, ll.FUS_CZ))
            if d.z < -0.15:
                continue
            st["rarrows"].append(ll.arrow("r_arrow", c + d * 1.05, c + d * 1.85, "cyan_glow", r=0.02, head=0.12))
    st["skin_mats"] = [(o, o.material_slots[0].material) for o in st["C"]["skin"]]
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


DC = (0.0, 1.85, 1.0)       # door centre (inside)
# (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0],  "grab",    (0.9, -0.2, 1.45), (0.75, -0.05, 1.4), (-0.35, 1.6, 1.15), (-0.3, 1.6, 1.12), 30, 3.5),
    (1.75,  "ext",     (2.2, 7.5, 0.5), (1.6, 7.0, 0.6), (0.0, 2.0, 1.3), (0.0, 2.0, 1.35), 30, None),
    (S[1],  "strain",  (0.5, 0.55, 1.35), (0.45, 0.65, 1.33), (-0.35, 1.7, 1.15), (-0.35, 1.7, 1.15), 28, 3.2),
    (4.5,   "shrug",   (0.6, -0.3, 1.4), (0.55, -0.15, 1.38), (-0.75, 1.5, 1.2), (-0.75, 1.5, 1.2), 32, 3.2),
    (S[2],  "balloon", (-5.6, -0.35, 1.7), (-5.0, -0.3, 1.65), (0.0, 0.25, 1.45), (0.0, 0.25, 1.45), 22, None),
    (S[3],  "cab8k",   (-3.0, 10.0, 0.9), (-1.5, 10.6, 1.0), (0.0, 1.5, 2.3), (0.0, 1.5, 2.45), 26, None),
    (S[4],  "out35",   (1.5, 11.0, 1.0), (0.5, 13.0, 1.4), (0.0, 1.5, 2.3), (0.0, 1.5, 2.6), 26, None),
    (S[5],  "press",   (-0.9, -0.4, 1.3), (-0.75, -0.2, 1.25), (0.0, 1.6, 1.0), (0.0, 1.6, 1.0), 26, None),
    (15.6,  "press2",  (0.55, 0.15, 1.5), (0.45, 0.3, 1.45), (0.0, 1.5, 1.3), (0.0, 1.5, 1.3), 30, 4.0),
    (S[6],  "dims",    (0.0, -0.8, 1.15), (0.0, -0.6, 1.1), (0.0, 1.85, 1.1), (0.0, 1.85, 1.1), 24, None),
    (20.85, "force",   (-0.5, -0.1, 1.1), (-0.35, 0.05, 1.05), (0.0, 1.6, 1.05), (0.0, 1.6, 1.05), 28, None),
    (S[7],  "plug",    (0.7, -0.2, 1.25), (0.55, -0.05, 1.2), (0.0, 1.85, 1.0), (0.0, 1.85, 1.0), 26, None),
    (S[8],  "lip",     (0.9, 4.6, 0.75), (0.6, 4.3, 0.8), (0.0, 1.95, 1.0), (0.0, 1.95, 1.0), 30, None),
    (S[9],  "open",    (0.2, -0.9, 1.3), (0.1, -0.7, 1.25), (0.0, 1.8, 1.0), (0.0, 1.8, 1.0), 24, None),
    (S[10], "seal",    (0.95, 0.4, 1.4), (0.85, 0.5, 1.35), (0.15, 1.85, 1.0), (0.15, 1.85, 1.0), 26, None),
    (S[11], "bolts",   (0.2, 0.45, 1.3), (0.12, 0.55, 1.25), (-0.5, 1.75, 0.95), (-0.5, 1.75, 0.95), 26, None),
    (S[12], "ground",  (0.6, -0.1, 1.35), (0.5, 0.05, 1.3), (0.0, 1.6, 1.05), (0.0, 1.6, 1.05), 28, None),
    (40.6,  "gopen",   (-0.3, -0.9, 1.3), (-0.2, -0.75, 1.25), (0.1, 1.8, 1.0), (0.1, 1.8, 1.0), 24, None),
    (S[13], "hero",    (2.6, 8.2, 0.5), (1.2, 7.6, 0.6), (0.0, 2.0, 1.3), (0.0, 2.0, 1.35), 32, None),
    (S[14], "outro",   (0.6, -0.4, 1.4), (0.5, -0.25, 1.38), (-0.75, 1.5, 1.15), (-0.75, 1.5, 1.15), 30, 3.2),
]


def door_state(t):
    """(inward, gates, swing, handle, bolts) over the whole timeline."""
    inward = gates = swing = 0.0; handle = 0.0; bolts = 1.0
    # hook: Rivet lifts the handle a little, nothing moves
    handle = 0.35 * ease((t - W["pulled"]) / 0.35) * (1 - ease((t - S[2] + 0.4) / 0.4))
    # demo: inward, gates fold, swing out; snaps back on "So the harder..."
    if S[9] - 0.2 <= t < S[10] + 0.6:
        bolts = 1 - ease((t - (S[9] - 0.2)) / 0.5)
        handle = ease((t - (S[9] - 0.2)) / 0.5)
        inward = 0.14 * ease((t - (W["inward"] - 0.25)) / 0.45)
        gates = ease((t - (W["inward"] + 0.25)) / 0.4)
        swing = 28 * ease((t - W["swing"]) / 0.7)
        back = ease((t - S[10]) / 0.45)
        inward *= 1 - back; gates *= 1 - back; swing *= 1 - back; handle *= 1 - back
        bolts = max(bolts, back)
    # lock bolts: retract just before, slide home on "lock"
    if S[11] <= t < S[12]:
        bolts = ease((t - (W["lock"] - 0.15)) / 0.4) if t >= S[11] + 0.6 else 1 - ease((t - S[11]) / 0.4)
    # on the ground: full opening
    if S[12] <= t < S[13]:
        bolts = 1 - ease((t - (W["open"] - 0.9)) / 0.4)
        handle = ease((t - (W["open"] - 0.9)) / 0.4)
        inward = 0.14 * ease((t - (W["open"] - 0.25)) / 0.4)
        gates = ease((t - (W["open"] + 0.15)) / 0.35)
        swing = 105 * ease((t - (W["open"] + 0.45)) / 1.3)
    return inward, gates, swing, handle, bolts


def animate(st, t):
    ll, J, D = st["ll"], st["J"], st["D"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length
    ll.set_plug_door(D, *door_state(t))
    # x-ray skin for the balloon view, x-ray door while explaining the plug + bolts
    xs = name == "lip"
    for o, m in st["skin_mats"]:
        o.material_slots[0].material = ll.mat("xray_dim") if xs else m
    xd = name in ("plug", "bolts", "lip") and t >= (W["plug"] - 0.05 if name == "plug" else 0)
    for key in ("plug_out", "plug_in"):
        o = D[key]
        if "orig" not in st.setdefault("dm", {}).setdefault(key, {}):
            st["dm"][key]["orig"] = o.material_slots[0].material
        o.material_slots[0].material = ll.mat("xray") if xd else st["dm"][key]["orig"]
    glow = (name == "lip" and t >= W["bigger"] - 0.05) or (name == "seal" and t >= W["seals"] - 0.05) or (name == "plug" and t >= W["plug"])
    for o in D["lips"] + [pv.children[0] for pv, _, _ in D["gates"]]:
        o.material_slots[0].material = ll.mat("amber_glow" if glow else "amber_paint")
    for b, hx in D["bolts"]:
        b.material_slots[0].material = ll.mat("amber_glow" if name == "bolts" and t >= W["lock"] - 0.1 else "steel")
    # arrows
    pa = 0.0
    if name in ("press", "press2", "dims", "force"):
        pa = ease((t - W["presses"]) / 0.4)
    elif name == "seal":
        pa = ease((t - W["pushes"]) / 0.3)
    elif name == "ground":
        pa = 1 - ease((t - W["drops"]) / (W["zero"] + 0.3 - W["drops"]))
    for k, a in enumerate(st["parrows"]):
        s = max(pa, 1e-3)
        a.scale = (1, 1, s); ll.show(a, pa > 0.02)
    ra = ease((t - W["pumped"]) / 0.6) if name == "balloon" else 0.0
    for a in st["rarrows"]:
        a.scale = (1, 1, max(ra * (1 + 0.06 * math.sin(t * 6)), 1e-3)); ll.show(a, ra > 0.02)
    # text tags
    T = st["tags"]
    vis = {
        "alt": name == "grab" or name == "strain", "alt_m": name == "grab" or name == "strain",
        "alt0": name in ("ground", "gopen"),
        "cab8k": name == "cab8k" and t >= W["8k"] - 0.1, "cab8k_m": name == "cab8k" and t >= W["8k"] - 0.1,
        "out35": name == "out35", "ext35": name == "ext" and t >= W["35k"] - 0.1, "ext35_m": name == "ext" and t >= W["35k"] - 0.1,
        "psi": name == "press2" and t >= W["8"] - 0.1, "psi_m": name == "press2" and t >= W["8"] - 0.1,
        "dim": name == "dims" and t >= W["6ft"] - 0.1, "dim_m": name == "dims" and t >= W["6ft"] - 0.1,
        "lb": name == "force" and t >= W["24k"] - 0.1, "lb_m": name == "force" and t >= W["24k"] - 0.1,
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
    # Rivet
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    pull = {"shoulder_R": (-72, -8, 0), "elbow_R": (-28, 0, 0), "shoulder_L": (-66, 18, 0), "elbow_L": (-40, 0, 0), "chest": (-6, 0, 0), "head": (6, 0, 12)}
    pose = "stand"
    if name in ("grab", "strain"):
        pose = dict(pull)
        if name == "strain":
            k = 0.5 + 0.5 * math.sin(t * 18)
            pose["chest"] = (-12 - 4 * k, 0, 0)
    elif name == "shrug":
        pose = "shrug" if t >= W["inch"] - 0.3 else dict(pull)
    elif name in ("press", "press2"):
        pose = "present"
    elif name == "force":
        pose = "peek"
    elif name in ("dims", "plug", "lip", "open"):
        pose = "side"
    elif name in ("seal", "bolts"):
        pose = "present"
    elif name in ("ground", "gopen"):
        pose = "thumbs" if t >= W["open"] else "present"
    elif name == "outro":
        pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    ll.set_pose(J, pose, extra)
    # Rivet stands clear when the door swings in the ground shot
    st["rivet"].location = (-1.3, 1.1, 0) if name == "bolts" else RIV if name not in ("gopen", "ground", "open") else (-1.05, 1.15, 0)
    st["rivet"].rotation_euler = (0, 0, math.radians(90 if name not in ("gopen", "ground", "open", "outro", "shrug") else 30))
