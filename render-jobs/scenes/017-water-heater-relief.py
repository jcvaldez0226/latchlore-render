"""017 Why doesn't a water heater explode? Hook in a new basement laundry room (Rivet eyes the water heater);
explanation in the Latch Lab on a giant cutaway water heater (hot water turning orange, thermometer past 212 F,
pressure arrows, crack + steam flash), a 1:10 model house the tank rockets out of, and a giant cutaway T&P relief
valve (spring, disc, probe in the hottest water, PSI gauge, hot water out the discharge pipe); back in the laundry
room for the discharge pipe, "never cap it" and "if it drips, call a plumber". No human: Rivet is the user."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.34, 5.25, 9.49, 11.22, 15.61, 18.99, 22.58, 25.23, 28.75, 33.81, 37.16, 40.41, 42.39, 43.84, 50.5]
W = {"heater": 0.56, "hotter": 2.92, "boiling": 3.38, "not": 4.3, "pressure": 5.34, "212": 6.94, "liquid": 8.7,
     "superheated": 9.84, "splits": 11.58, "flashes": 12.26, "steam": 12.9, "1600": 13.76, "launch": 16.22,
     "rocket": 17.08, "roof": 18.34, "every": 19.1, "valve": 21.06, "top": 21.9, "temperature": 23.02,
     "relief": 24.02, "spring": 25.3, "shut": 26.04, "probe": 26.7, "hottest": 27.56, "150": 28.98, "psi": 29.5,
     "210": 31.18, "pops": 32.74, "hot": 33.8, "rushes": 34.22, "pipe": 35.0, "floor": 36.46, "dumps": 37.4,
     "explode": 39.5, "never": 40.5, "cap": 40.52, "plug": 41.34, "drips": 42.52, "plumber": 43.12,
     "little": 43.94, "launchpad": 46.06, "follow": 47.82}
RIV_LAB = (0.05, -0.55, 0.0)
POSE_STOP = {"shoulder_R": (-88, -12, 0), "elbow_R": (-75, 0, 0), "shoulder_L": (-8, 12, 0), "head": (0, 0, -8)}
POSE_POINT = {"shoulder_R": (-80, -30, 0), "elbow_R": (-10, 0, 0), "shoulder_L": (-8, 12, 0), "head": (0, 0, -20)}
POSE_SCRATCH = {"shoulder_R": (-150, -30, 0), "elbow_R": (-120, 0, 0), "shoulder_L": (-8, 12, 0), "elbow_L": (-30, 0, 0), "head": (8, 0, -15)}


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def l(a, c, d):
    from ll import LR_LOC
    return (LR_LOC[0] + a, LR_LOC[1] + c, LR_LOC[2] + d)


def g(a, c, d):
    from ll import WH_LOC
    return (WH_LOC[0] + a, WH_LOC[1] + c, WH_LOC[2] + d)


def v(a, c, d):
    from ll import TP_LOC
    return (TP_LOC[0] + a, TP_LOC[1] + c, TP_LOC[2] + d)


def h(a, c, d):
    from ll import MH_LOC
    return (MH_LOC[0] + a, MH_LOC[1] + c, MH_LOC[2] + d)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.5, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.45)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights((0.0, 0.8, 1.1), 420)
    st["G"] = ll.build_giant_water_heater(F)
    st["V"] = ll.build_giant_tp_valve(os.path.join(ctx["brand"], "dial-psi.png"))
    st["H"] = ll.build_mini_house(F)
    ll.area("tp_key", v(-0.8, -1.4, 2.0), v(0.0, 0.0, 1.0), 1.0, 120, (1.0, 0.95, 0.88))
    ll.area("wh_key", g(0.6, -1.8, 2.4), g(0.0, 0.0, 1.2), 1.4, 160, (1.0, 0.95, 0.88))
    # --- laundry room
    st["L"] = ll.build_laundry_room(F)
    ll.area("lr_key", l(-0.6, -1.8, 2.3), l(0.1, 0.4, 0.9), 1.6, 170, (1.0, 0.96, 0.9))
    ll.area("lr_fill", l(1.6, -1.4, 1.6), l(0.1, 0.4, 0.9), 2.0, 90, (0.8, 0.88, 1.0))
    ll.area("lr_top", l(0.3, -0.6, 2.38), l(0.3, -0.6, 0.0), 2.0, 80, (1.0, 0.98, 0.95))
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=l(-0.65, 0.05, 0), rot_z=math.radians(40), font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, mm, pos):
        tags[key] = ll.text("tag_" + key, body, size, mm, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # lab: giant tank + thermometer
    tag("boil", "212°F (100°C) = BOILING", 0.07, "amber_soft", g(-1.05, -0.45, 1.95))
    tag("noboil", "STILL NOT BOILING", 0.06, "white_glow", g(0.0, -0.75, 1.55))
    tag("pressure", "PRESSURE", 0.16, "amber_soft", g(0.0, -1.0, 2.0))
    tag("liquid", "STILL LIQUID", 0.06, "white_glow", g(-0.85, -0.55, 1.55))
    tag("super", "SUPERHEATED", 0.08, "amber_soft", g(0.0, -0.8, 1.72))
    tag("x1600", "~1,600× BIGGER", 0.36, "amber_soft", g(0.45, -2.2, 2.15))
    tag("dumps", "HEAT + PRESSURE OUT", 0.24, "amber_soft", g(0.5, -1.6, 2.15))
    tag("safe", "NO EXPLOSION", 0.28, "white_glow", g(0.5, -1.6, 1.8))
    # lab: valve
    tag("tp1", "TEMPERATURE &", 0.1, "amber_soft", v(-0.05, -0.6, 1.9))
    tag("tp2", "PRESSURE RELIEF VALVE", 0.1, "amber_soft", v(-0.05, -0.6, 1.76))
    tag("spring", "SPRING", 0.045, "amber_soft", v(-0.1, -0.35, 1.44))
    tag("probe", "PROBE", 0.06, "amber_soft", v(-0.25, -0.42, 0.62))
    tag("hottest", "HOTTEST WATER", 0.045, "white_glow", v(0.02, -0.42, 0.42))
    tag("psi", "150 PSI (10 BAR)", 0.033, "amber_soft", v(-0.33, -0.35, 1.21))
    tag("deg", "210°F (99°C)", 0.11, "amber_soft", v(-0.15, -0.5, 0.62))
    tag("pops", "POPS OPEN", 0.13, "white_glow", v(0.2, -0.5, 1.62))
    # laundry room
    tag("small", "RELIEF VALVE", 0.026, "amber_soft", l(0.42, 0.3, 1.47))
    tag("dpipe", "DISCHARGE PIPE", 0.07, "amber_soft", l(0.62, 0.25, 0.8))
    tag("six", "6 IN (15 CM) MAX", 0.06, "white_glow", l(0.65, 0.25, 0.3))
    tag("cap", "NEVER CAP IT", 0.1, "amber_soft", l(0.4, -0.4, 0.75))
    tag("plug", "NEVER PLUG IT", 0.1, "white_glow", l(0.4, -0.4, 0.62))
    tag("drips", "DRIPS?", 0.045, "amber_soft", l(0.5, 0.3, 0.42))
    tag("plumber", "CALL A PLUMBER", 0.04, "white_glow", l(0.5, 0.3, 0.34))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens)
SHOTS = [
    (S[0],  "hook",     l(0.15, -2.3, 1.35), l(0.1, -2.0, 1.3), l(-0.2, 0.4, 0.95), l(-0.2, 0.4, 0.95), 24),
    (1.2,   "tanklow",  l(0.55, -0.55, 0.35), l(0.5, -0.5, 0.4), l(0.0, 0.5, 1.2), l(0.0, 0.5, 1.25), 22),
    (S[1],  "tank",     (-0.6, -2.6, 1.7), (-0.75, -2.4, 1.65), g(-0.3, 0.0, 1.15), g(-0.3, 0.0, 1.15), 26),
    (3.9,   "noboil",   g(0.1, -1.3, 1.5), g(0.05, -1.2, 1.48), g(-0.05, 0.0, 1.3), g(-0.05, 0.0, 1.3), 28),
    (S[2],  "pressure", g(0.25, -3.1, 1.6), g(0.2, -2.9, 1.6), g(0.0, 0.0, 1.2), g(0.0, 0.0, 1.2), 26),
    (6.7,   "therm",    g(-0.6, -1.65, 1.6), g(-0.65, -1.5, 1.6), g(-1.05, -0.35, 1.45), g(-1.05, -0.35, 1.45), 30),
    (S[3],  "super",    g(0.2, -1.6, 1.8), g(0.15, -1.45, 1.75), g(-0.05, 0.0, 1.45), g(-0.05, 0.0, 1.45), 26),
    (S[4],  "split",    g(-0.3, -2.4, 1.6), g(-0.4, -2.2, 1.6), g(-0.2, 0.0, 1.4), g(-0.2, 0.0, 1.4), 26),
    (13.3,  "steam",    (-0.3, -4.2, 2.0), (-0.4, -4.0, 2.0), g(0.0, 0.0, 1.5), g(0.0, 0.0, 1.6), 22),
    (S[5],  "rocket",   h(-0.2, -3.0, 0.8), h(-0.25, -2.9, 0.85), h(-0.25, -0.3, 0.9), h(-0.2, -0.3, 1.55), 20),
    (S[6],  "heater",   l(0.15, -1.8, 1.2), l(0.2, -1.6, 1.25), l(0.05, 0.5, 0.95), l(0.1, 0.5, 1.05), 26),
    (20.6,  "valve",    l(0.55, -0.15, 1.42), l(0.5, -0.05, 1.4), l(0.36, 0.48, 1.33), l(0.36, 0.48, 1.33), 34),
    (S[7],  "tp",       v(-0.6, -2.2, 1.45), v(-0.5, -2.05, 1.42), v(0.05, 0.0, 1.1), v(0.05, 0.0, 1.1), 28),
    (S[8],  "spring",   v(-0.25, -0.85, 1.35), v(-0.22, -0.78, 1.33), v(0.0, 0.0, 1.27), v(0.0, 0.0, 1.27), 34),
    (26.5,  "probe",    v(-0.2, -1.2, 0.75), v(-0.18, -1.1, 0.73), v(0.0, 0.0, 0.58), v(0.0, 0.0, 0.58), 30),
    (S[9],  "gauge",    v(-0.36, -0.75, 1.1), v(-0.36, -0.65, 1.08), v(-0.33, -0.1, 1.06), v(-0.33, -0.1, 1.06), 36),
    (30.9,  "open",     v(-0.35, -1.95, 1.2), v(-0.3, -1.85, 1.18), v(0.15, 0.0, 0.95), v(0.15, 0.0, 0.95), 26),
    (S[10], "pipe",     l(1.05, -0.65, 1.2), l(1.0, -0.6, 0.55), l(0.37, 0.5, 1.0), l(0.37, 0.5, 0.3), 28),
    (S[11], "cool",     (-0.2, -3.6, 1.7), (-0.35, -3.4, 1.7), g(0.2, 0.0, 1.25), g(0.2, 0.0, 1.25), 24),
    (S[12], "cap",      l(0.55, -1.5, 0.85), l(0.5, -1.4, 0.82), l(0.05, 0.3, 0.6), l(0.05, 0.3, 0.6), 22),
    (S[13], "drip",     l(0.7, -0.2, 0.32), l(0.66, -0.15, 0.3), l(0.37, 0.5, 0.2), l(0.37, 0.5, 0.2), 32),
    (S[14], "hero",     (1.2, -4.4, 2.0), (0.2, -4.6, 1.9), (0.0, 0.9, 1.15), (0.0, 0.9, 1.2), 20),
    (45.9,  "basement", l(-0.1, -2.6, 1.5), l(0.0, -2.4, 1.45), l(0.3, 0.4, 1.0), l(0.3, 0.4, 1.0), 22),
    (W["follow"], "outro", l(0.1, -2.3, 1.4), l(0.05, -2.1, 1.4), l(-0.2, 0.2, 0.95), l(-0.2, 0.2, 0.95), 26),
]
ROOM = {"hook", "tanklow", "heater", "valve", "pipe", "cap", "drip", "basement", "outro"}


def temp_at(name, t):
    """Water temperature story (F) for the lab beats."""
    if name == "tank":
        return 120 + 110 * ease((t - S[1]) / 2.6)
    if name in ("noboil", "pressure"):
        return 230
    if name == "therm":
        return 200 + 40 * ease((t - 6.7) / 1.6)
    if name in ("super", "split", "steam"):
        return 245
    if name in ("gauge",):
        return 205
    if name == "open":
        return 210
    if name == "cool":
        return 210 - 90 * ease((t - S[11]) / 2.8)
    if name == "hero":
        return 120
    return 190


def animate(st, t):
    ll, J, G, V, Hm, L = st["ll"], st["J"], st["G"], st["V"], st["H"], st["L"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name in ("steam", "rocket"):
        loc = loc + Vector((0.008 * math.sin(t * 37), 0, 0.008 * math.cos(t * 29)))
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = False

    temp = temp_at(name, t)
    # --- giant tank
    power = 1.0 if name in ("tank", "noboil", "pressure", "therm", "super") else 0.0
    crack, steam = 0.0, 0.0
    if name == "split":
        crack = ease((t - W["splits"] + 0.05) / 0.4)
        steam = 0.6 * ease((t - W["flashes"] + 0.05) / 1.0)
    elif name == "steam":
        crack, steam = 1.0, 0.6 + 0.4 * ease((t - 13.3) / 1.5)
    ll.set_giant_water_heater(G, t, temp=temp, power=power, arrows=(name == "pressure" and on(t, "pressure", 0.1)),
                              crack=crack, steam=steam)
    # --- giant valve
    kw = dict(temp=temp if name != "probe" else 205, psi=60.0, lift=0.0, flow=0.0, spring_hi=False, probe_hi=False, t0=W["pops"])
    if name == "spring":
        kw.update(spring_hi=on(t, "spring", 0.1), psi=80)
    elif name == "probe":
        kw.update(probe_hi=on(t, "probe", 0.1), psi=80)
    elif name == "gauge":
        kw.update(psi=80 + 70 * ease((t - W["150"] + 0.3) / 0.6))
    elif name == "open":
        lift = ease((t - W["pops"] + 0.05) / 0.25)
        kw.update(psi=150 - 40 * lift, probe_hi=on(t, "210", 0.1), lift=lift, flow=lift)
    elif name == "tp":
        kw.update(psi=70)
    elif name == "hero":
        kw.update(psi=60)
    ll.set_giant_tp_valve(V, t, **kw)
    # --- mini house
    ll.set_mini_house(Hm, t, W["launch"] if name == "rocket" else None)
    # --- laundry room
    flow = 1.0 if name == "pipe" and on(t, "hot", 0.2) else 0.0
    ll.set_laundry(L, t, flow=flow, drip=(name == "drip"), cap=(name == "cap" and on(t, "cap", 0.05)), t0=S[10])

    # --- Rivet
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    if name in ROOM:
        rloc, rz, pose, vis_r = l(-0.65, 0.05, 0), 40, "stand", name in ("hook", "heater", "cap", "basement", "outro")
        if name == "hook":
            pose = POSE_SCRATCH if t > 0.5 else "stand"
        elif name == "heater":
            pose = POSE_POINT if on(t, "valve", 0.2) else "stand"
        elif name == "cap":
            rloc, rz, pose = l(-0.5, 0.0, 0), 30, POSE_STOP
        elif name == "basement":
            pose = "thumbs"
        elif name == "outro":
            rloc, rz, pose = l(-0.6, -0.2, 0), 10, "wave"
            extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    else:
        rloc, rz, pose, vis_r = RIV_LAB, -10, "present", name in ("tank", "cool", "hero", "rocket")
        if name == "rocket":
            rloc, rz, pose = h(-0.8, -0.9, 0), 25, ("duck" if on(t, "launch", 0.1) else "side")
        elif name == "hero":
            pose = "thumbs"
    ll.set_pose(J, pose, extra)
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
    ll.show(st["rivet"], vis_r)

    # --- tags
    vis = {
        "boil": name == "tank" and on(t, "boiling", 0.1),
        "noboil": name == "noboil" and on(t, "not", 0.1),
        "pressure": name == "pressure" and on(t, "pressure", 0.1),
        "liquid": name == "therm" and on(t, "liquid", 0.1),
        "super": name == "super" and on(t, "superheated", 0.1),
        "x1600": name == "steam" and on(t, "1600", 0.1),
        "dumps": name == "cool" and on(t, "dumps", 0.1),
        "safe": name == "cool" and on(t, "explode", 0.2),
        "tp1": name == "tp" and on(t, "temperature", 0.1),
        "tp2": name == "tp" and on(t, "relief", 0.3),
        "spring": name == "spring" and on(t, "spring", 0.1),
        "probe": name == "probe" and on(t, "probe", 0.1),
        "hottest": name == "probe" and on(t, "hottest", 0.1),
        "psi": name == "gauge" and on(t, "150", 0.1),
        "deg": name == "open" and on(t, "210", 0.1),
        "pops": name == "open" and on(t, "pops", 0.05),
        "small": name == "valve",
        "dpipe": name == "pipe" and on(t, "pipe", 0.1),
        "six": name == "pipe" and on(t, "floor", 0.2),
        "cap": name == "cap" and on(t, "cap", 0.05),
        "plug": name == "cap" and on(t, "plug", 0.1),
        "drips": name == "drip" and on(t, "drips", 0.1),
        "plumber": name == "drip" and on(t, "plumber", 0.2),
    }
    for k, o in st["tags"].items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
