"""006 Why is a garage door spring so dangerous? One-car garage (inside), sectional door, torsion spring over the
header, extension-spring variant with safety cable. Rivet lifts, strains and points; no human."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.57, 4.91, 7.48, 10.97, 14.15, 17.98, 21.26, 22.64, 26.02, 29.47, 33.57, 37.51, 40.72, 45.73, 47.78, 49.8]
W = {"dangerous": 1.56, "holding": 3.12, "door": 4.1, "weigh": 5.74, "lift": 7.88, "one": 8.44, "spring": 9.56,
     "torsion": 11.8, "bar": 12.86, "closes": 14.44, "twists": 15.46, "stores": 16.58, "energy": 17.14,
     "open": 18.14, "unwinds": 19.04, "lifts": 19.92, "steel": 21.32, "tired": 21.74, "rated": 23.58,
     "10k": 24.32, "cycles": 25.14, "1500": 26.24, "seven": 28.3, "snaps": 30.12, "bang": 30.8,
     "gunshot": 31.42, "heavy": 32.74, "extension": 34.2, "stretch": 35.52, "tracks": 36.3, "safety": 37.92,
     "cable": 38.22, "catch": 39.5, "pieces": 39.92, "winding": 41.56, "bars": 41.92, "clamps": 42.68,
     "slip": 43.46, "injuries": 44.6, "quiet": 45.78, "hammer": 47.04, "follow": 47.76}
RIV = (-0.95, 1.50, 0.0)


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.8, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "sunrise", 0.8)
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 2.5; sun.angle = math.radians(3.0); sun.color = (1.0, 0.94, 0.85)
    so = ll.link(bpy.data.objects.new("sun", sun)); so.rotation_euler = (math.radians(55), 0, math.radians(200))
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    st["garage"] = ll.build_garage(F)
    st["D"] = ll.build_sectional_door(F)
    st["E"] = ll.build_extension_spring_set(F)
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=RIV, rot_z=90, font_path=F)
    ll.area("ceil", (0, -0.8, 2.9), (0, -0.8, 0), 1.6, 200, (1, 0.95, 0.86))
    ll.area("door_key", (-1.6, -0.9, 2.4), (0, 1.9, 1.4), 1.2, 200, (1, 0.94, 0.86))
    ll.area("door_fill", (1.8, -0.6, 1.6), (0, 1.9, 1.2), 1.0, 70, (0.8, 0.88, 1))
    ll.area("spring_key", (0.3, 0.6, 2.9), (0.5, 1.9, 2.66), 0.6, 45, (1, 0.95, 0.88))
    ll.area("ext_key", (1.0, 0.2, 2.9), (1.6, 0.4, 2.62), 0.6, 40, (1, 0.95, 0.88))

    def tag(key, body, size, m, loc, rot=(math.radians(90), 0, 0)):
        st.setdefault("tags", {})[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.004, loc=loc, rot=rot)
    tag("lb", "150-300+ LB", 0.22, "amber_soft", (0.0, 1.88, 1.25))
    tag("lb_m", "(70-135+ KG)", 0.12, "white_glow", (0.0, 1.88, 1.06))
    tag("torsion", "TORSION SPRING", 0.075, "amber_soft", (0.55, 1.88, 2.84))
    tag("energy", "STORED ENERGY", 0.075, "amber_soft", (0.55, 1.88, 2.84))
    tag("cycles", "0 CYCLES", 0.3, "amber_soft", (0.0, 1.88, 1.25))
    tag("cycles_sub", "RATED LIFE", 0.14, "white_glow", (0.0, 1.88, 1.55))
    tag("yr", "1,500 / YEAR", 0.2, "white_glow", (0.0, 1.88, 1.35))
    tag("yr7", "= ~7 YEARS", 0.2, "amber_soft", (0.0, 1.88, 1.08))
    tag("bang", "BANG!", 0.14, "amber_glow", (0.62, 1.86, 2.88))
    tag("ext", "EXTENSION SPRING", 0.07, "amber_soft", (1.62, 0.55, 2.79), (math.radians(90), 0, math.radians(0)))
    tag("safety", "SAFETY CABLE", 0.07, "amber_soft", (1.62, 0.55, 2.79))
    tag("bars", "WINDING BARS", 0.07, "amber_soft", (0.62, 1.84, 2.86))
    tag("pros", "TRAINED PROS ONLY", 0.14, "amber_soft", (0.6, 1.88, 0.75))
    # gravity arrows on the door, energy arrows around the spring
    st["garrows"] = [ll.arrow("g_arrow", (x, 1.85, 0.95), (x, 1.85, 0.45), "cyan_glow", r=0.012, head=0.07) for x in (-0.9, -0.3, 0.3, 0.9)]
    st["counter"] = st["tags"]["cycles"]
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    st["spring_mats"] = [st["D"]["spring_a"], st["D"]["spring_b"]]
    return st


SP = (0.5, 1.9, 2.66)        # torsion spring centre
WIDE0, WIDE1 = (0.0, -2.9, 1.45), (0.0, -2.5, 1.45)
# (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0],  "hook",    (1.05, 0.85, 2.15), (0.95, 1.05, 2.25), SP, SP, 28, 2.8),
    (S[1],  "holding", WIDE0, WIDE1, (0.0, 1.9, 1.5), (0.0, 1.9, 1.5), 22, None),
    (S[2],  "weight",  (0.7, -0.9, 1.2), (0.6, -0.65, 1.2), (0.0, 1.9, 1.1), (0.0, 1.9, 1.1), 24, None),
    (S[3],  "lift",    (1.0, -0.9, 1.3), (0.9, -0.7, 1.4), (-0.4, 1.8, 1.1), (-0.4, 1.7, 1.3), 24, None),
    (S[4],  "torsion", (0.0, 0.7, 2.2), (0.2, 0.9, 2.3), SP, SP, 26, 3.2),
    (S[5],  "closes",  (-0.6, -1.4, 1.7), (-0.4, -1.2, 1.8), (0.2, 1.9, 1.9), (0.3, 1.9, 2.1), 22, None),
    (16.3,  "stores",  (1.0, 1.0, 2.35), (0.9, 1.15, 2.4), SP, SP, 28, 3.0),
    (S[6],  "opens",   (0.6, -1.6, 1.6), (0.4, -1.4, 1.7), (0.0, 1.5, 1.8), (0.0, 1.4, 2.0), 22, None),
    (S[7],  "tired",   (0.15, 1.15, 2.5), (0.25, 1.25, 2.55), SP, SP, 32, 2.8),
    (S[8],  "cycles",  (0.0, -1.9, 1.45), (0.0, -1.6, 1.45), (0.0, 1.9, 1.5), (0.0, 1.9, 1.5), 22, None),
    (S[9],  "years",   (0.0, -1.2, 1.4), (0.0, -1.0, 1.4), (0.0, 1.9, 1.3), (0.0, 1.9, 1.3), 24, None),
    (S[10], "snap",    (0.95, 1.05, 2.3), (0.9, 1.1, 2.32), SP, SP, 28, 3.0),
    (31.9,  "heavy",   (1.0, -0.6, 1.2), (0.9, -0.45, 1.25), (-0.4, 1.8, 0.9), (-0.4, 1.8, 0.9), 24, None),
    (S[11], "ext",     (0.6, -0.6, 2.2), (0.75, -0.4, 2.3), (1.62, 0.4, 2.62), (1.62, 0.5, 2.62), 24, None),
    (S[12], "safety",  (1.0, -0.3, 2.45), (1.05, -0.2, 2.5), (1.62, 0.45, 2.62), (1.62, 0.45, 2.62), 26, None),
    (S[13], "pros",    (1.7, -1.1, 1.5), (1.5, -0.9, 1.55), (0.05, 1.6, 1.65), (0.1, 1.6, 1.75), 22, None),
    (S[14], "hammer",  (0.2, -1.6, 1.5), (0.3, -0.9, 1.7), (-0.15, 1.9, 1.75), (0.0, 1.9, 1.95), 24, None),
    (S[15], "outro",   (0.4, -1.6, 1.3), (0.35, -1.4, 1.3), (-0.9, 1.4, 1.1), (-0.9, 1.4, 1.1), 26, 3.5),
]


def door_u(name, t):
    if name == "lift":
        return 0.5 * ease((t - W["lift"]) / 2.4)
    if name == "closes":
        return 0.62 * (1 - ease((t - W["closes"]) / 1.8))
    if name == "opens":
        return 0.75 * ease((t - (W["open"] - 0.1)) / 2.8)
    if name == "cycles":
        k = max(0.0, t - (W["rated"] - 0.6))
        return 0.42 * (0.5 - 0.5 * math.cos(min(k, 2.6) * 5.0)) if t < W["cycles"] + 0.5 else 0.0
    if name == "heavy":
        return 0.012 * max(0.0, math.sin((t - 31.9) * 7.0))
    if name == "outro":
        return 0.85
    return 0.0


def animate(st, t):
    ll, J, D, E = st["ll"], st["J"], st["D"], st["E"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name == "snap" and W["snaps"] <= t < W["snaps"] + 0.5:       # camera kick on the break
        k = 1 - (t - W["snaps"]) / 0.5
        loc = loc + Vector((0.012 * math.sin(t * 90), 0, 0.01 * math.cos(t * 70))) * k
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length
    u = door_u(name, t)
    snap = 0.0
    if name == "snap":
        snap = ease((t - W["snaps"]) / 0.18)
    elif name in ("heavy",):
        snap = 1.0
    ll.set_sectional_door(D, u=u, wind=-u * 1400, snap=snap)
    # torsion vs extension assembly
    ext = name in ("ext", "safety")
    ll.show(D["torsion"], not ext)
    ll.show(E["root"], ext)
    for b in D["bars"]:
        ll.show(b, name == "pros" and t >= W["winding"] - 0.1)
    ll.show(D["clamp"], name == "pros" and t >= W["clamps"] - 0.1)
    # spring glow: danger in the hook, energy while closing, fades when opening, hammer at the end
    g = False
    if name == "hook":
        g = t >= W["dangerous"] - 0.05
    elif name in ("closes", "stores"):
        g = t >= W["twists"] - 0.05
    elif name == "torsion":
        g = t >= W["torsion"] - 0.05
    elif name == "hammer":
        g = t >= W["hammer"] - 0.3
    elif name == "snap":
        g = t < W["snaps"] + 0.12
    for o in st["spring_mats"]:
        o.material_slots[0].material = ll.mat("amber_glow" if g else "dark")
    # extension spring: stretched, safety cable glow, snap halves recoil along the cable and stop
    sc_glow = name == "safety" and t >= W["safety"] - 0.05
    E["safety"].material_slots[0].material = ll.mat("amber_glow" if sc_glow else "steel")
    rec = 0.0
    if name == "safety" and t >= W["catch"] - 0.3:
        k = t - (W["catch"] - 0.3)
        rec = 0.22 * (1 - math.exp(-k * 9)) + 0.03 * math.exp(-k * 3) * math.sin(k * 25)
    mid = E["ha"].location
    E["ha"].location = (0, E.setdefault("mid", mid.y) + rec, 0)
    E["hb"].location = (0, E["mid"] - rec, 0)
    for o in E["springs"]:
        o.material_slots[0].material = ll.mat("amber_soft" if name == "ext" and t >= W["extension"] - 0.05 else "dark")
    # gravity arrows
    ga = ease((t - W["weigh"]) / 0.4) if name == "weight" else 0.0
    for a in st["garrows"]:
        a.scale = (1, 1, max(ga, 1e-3)); ll.show(a, ga > 0.02)
    # tags
    T = st["tags"]
    n = int(10000 * ease((t - W["rated"]) / (W["cycles"] - W["rated"] + 0.3))) if name == "cycles" else 0
    n = int(round(n / 50.0) * 50)
    st["counter"].data.body = f"{n:,} CYCLES"
    vis = {
        "lb": name == "weight" and t >= W["weigh"] - 0.1, "lb_m": name == "weight" and t >= W["weigh"] - 0.1,
        "torsion": name == "torsion" and t >= W["torsion"] - 0.1,
        "energy": name == "stores" and t >= W["stores"] - 0.15,
        "cycles": name == "cycles" and t >= W["rated"] - 0.3, "cycles_sub": name == "cycles" and t >= W["rated"] - 0.3,
        "yr": name == "years" and t >= W["1500"] - 0.1, "yr7": name == "years" and t >= W["seven"] - 0.1,
        "bang": name == "snap" and t >= W["bang"] - 0.35,
        "ext": name == "ext" and t >= W["extension"] - 0.1,
        "safety": name == "safety" and t >= W["safety"] - 0.1,
        "bars": name == "pros" and t >= W["winding"] - 0.1,
        "pros": name == "pros" and t >= W["slip"] - 0.1,
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
    # Rivet
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    reach = {"shoulder_R": (-35, 0, 0), "elbow_R": (-20, 0, 0), "chest": (10, 0, 0), "head": (10, 0, 10)}
    pose = "stand"; loc = RIV; rz = 90
    if name == "lift":
        k = ease((t - W["lift"]) / 2.4)
        pose = {"shoulder_R": (-35 - 110 * k, 0, 0), "elbow_R": (-20 + 10 * k, 0, 0), "chest": (10 - 14 * k, 0, 0), "head": (10 - 25 * k, 0, 10),
                "shoulder_L": (-5, 12, 0)}
    elif name == "weight":
        pose = "peek"
    elif name == "heavy":
        pose = dict(reach); w = 0.5 + 0.5 * math.sin(t * 18)
        pose["chest"] = (18 + 4 * w, 0, 0); pose["shoulder_L"] = (-35, 0, 0); pose["elbow_L"] = (-20, 0, 0)
    elif name in ("holding", "years", "cycles"):
        pose = "present" if name != "cycles" else "stand"
    elif name in ("pros",):
        pose = "present"; loc = (-0.55, 1.3, 0); rz = 60
    elif name == "hammer":
        pose = "peek"; loc = (-0.75, 1.15, 0); rz = 40
    elif name == "outro":
        pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0); loc = (-0.9, 1.3, 0); rz = 20
    ll.set_pose(J, pose, extra)
    st["rivet"].location = loc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
