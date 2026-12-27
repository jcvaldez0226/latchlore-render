"""008 Why doesn't a pressure cooker explode? US kitchen, stovetop pressure cooker on the front burner. Rivet locks the
lid, tries to twist it open, points at the valves. Cutaway for water/steam, x-ray for force and exits. No human."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.05, 4.49, 10.74, 12.49, 16.75, 19.55, 23.19, 26.69, 29.72, 33.27, 36.72, 39.96, 44.91, 48.53, 50.3]
W = {"explode": 1.02, "lock": 2.02, "steam": 2.86, "nowhere": 3.34, "15": 4.56, "water": 6.4, "boils": 6.6,
     "250": 7.44, "not": 9.08, "212": 9.26, "food": 11.06, "fast": 11.7, "9in": 12.6, "pressure": 13.72,
     "pushes": 14.0, "1000": 15.28, "twists": 17.06, "lugs": 17.94, "hook": 18.56, "small": 19.58, "rises": 20.14,
     "so": 21.5, "turn": 22.28, "top": 23.26, "regulator": 25.44, "past": 26.78, "lifts": 27.54, "lets": 28.08,
     "vent": 29.96, "clogs": 30.42, "backup": 31.14, "pops": 32.04, "both": 33.4, "blocked": 33.82,
     "rubber": 34.72, "blows": 35.34, "makers": 36.7, "replace": 37.36, "two": 38.94, "exit": 40.08,
     "weak": 40.76, "spot": 40.94, "escapes": 42.72, "fail": 44.1, "built": 45.68, "leak": 46.08,
     "safely": 46.18, "follow": 47.88}
RIV = (-0.45, 0.22, 0.0)


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.55, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.45)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    st["kitchen"] = ll.build_kitchen(F)
    st["P"] = ll.build_pressure_cooker(F)
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=RIV, rot_z=30, font_path=F)
    C = Vector(ll.PC_LOC)
    st["C"] = C
    ll.area("ceil", (0, -0.6, 2.8), (0, 0.4, 0.9), 1.8, 150, (1, 0.95, 0.88))
    ll.area("key", (-0.9, -0.5, 1.8), tuple(C + Vector((0, 0, 0.12))), 0.6, 60, (1, 0.94, 0.86))
    ll.area("rim", (0.8, 0.2, 1.6), tuple(C + Vector((0, 0, 0.12))), 0.5, 35, (0.8, 0.88, 1.0))
    ll.area("riv_fill", (-0.2, -1.2, 1.6), (-0.58, 0.12, 1.2), 0.8, 60, (1, 0.96, 0.9))
    st["burner_glow"] = bpy.data.objects[st["kitchen"]["burner_fc"]]

    tags = st["tags"] = {}

    def tag(key, body, size, m, off):
        tags[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.002, loc=tuple(C + Vector(off)))
        ll.tag_plate(tags[key])
    H = ll.PC_H
    tag("psi", "15 PSI", 0.061, "amber_soft", (0.0, 0.0, H + 0.19))
    tag("psi_m", "(103 KPA)", 0.027, "white_glow", (0.0, 0.0, H + 0.155))
    tag("f212", "NOT 212°F (100°C)", 0.03, "white_glow", (0.0, 0.0, H + 0.08))
    tag("f250", "250°F (121°C)", 0.043, "amber_soft", (0.0, 0.0, H + 0.12))
    tag("dia", "9 IN (23 CM) LID", 0.032, "white_glow", (0.0, 0.0, H + 0.19))
    tag("lb", "~1,000 LB", 0.061, "amber_soft", (0.0, 0.0, H + 0.145))
    tag("lb_m", "(~430 KG)", 0.027, "white_glow", (0.0, 0.0, H + 0.105))
    tag("lugs", "STEEL LUGS", 0.027, "amber_soft", (-0.09, -0.12, H + 0.035))
    tag("lock", "PRESSURE LOCK", 0.022, "amber_soft", (-0.07, -0.02, H + 0.085))
    tag("reg", "PRESSURE REGULATOR", 0.023, "amber_soft", (0.0, 0.0, H + 0.15))
    tag("vent", "VENT CLOGGED", 0.023, "white_glow", (0.0, 0.0, H + 0.15))
    tag("relief", "BACKUP VALVE", 0.023, "amber_soft", (0.04, -0.06, H + 0.11))
    tag("plug", "RUBBER PLUG", 0.023, "amber_soft", (-0.04, 0.0, H + 0.16))
    tag("years", "REPLACE EVERY 2 YEARS", 0.07, "amber_soft", (0.12, -0.05, H + 0.42))
    tag("weak", "WEAK SPOTS ON PURPOSE", 0.027, "amber_soft", (0.0, 0.0, H + 0.2))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


def _c(x, y, z):
    from ll import PC_LOC
    return (PC_LOC[0] + x, PC_LOC[1] + y, PC_LOC[2] + z)


H = 0.17
TOP = _c(0, 0, H + 0.03)
# (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0],  "hook",    _c(0.26, -0.58, 0.26), _c(0.2, -0.5, 0.24), _c(0, 0, 0.05), _c(0, 0, 0.06), 35, 2.8),
    (S[1],  "wide",    (0.35, -1.55, 1.38), (0.28, -1.3, 1.34), (-0.22, 0.4, 0.92), (-0.2, 0.4, 0.94), 26, None),
    (S[2],  "boil",    _c(0.03, -0.75, 0.16), _c(0.0, -0.7, 0.15), _c(0, 0, 0.11), _c(0, 0, 0.11), 35, None),
    (S[3],  "fast",    (0.15, -1.3, 1.35), (0.1, -1.2, 1.33), (-0.22, 0.35, 1.08), (-0.2, 0.35, 1.08), 28, None),
    (S[4],  "force",   _c(0.12, -0.75, 0.3), _c(0.08, -0.7, 0.28), _c(0, 0, 0.11), _c(0, 0, 0.11), 35, None),
    (S[5],  "lugs",    _c(-0.32, -0.36, 0.26), _c(-0.28, -0.32, 0.25), _c(-0.06, -0.06, 0.1), _c(-0.06, -0.06, 0.1), 35, 2.8),
    (S[6],  "lock",    _c(-0.16, -0.42, 0.34), _c(-0.14, -0.38, 0.33), _c(-0.05, 0, 0.13), _c(-0.05, 0, 0.13), 35, 2.8),
    (S[7],  "reg",     _c(0.24, -0.42, 0.36), _c(0.14, -0.45, 0.37), _c(0, 0, 0.15), _c(0, 0, 0.15), 35, 2.8),
    (S[8],  "steam",   _c(0.2, -0.52, 0.38), _c(0.17, -0.48, 0.38), _c(0, 0, 0.17), _c(0, 0, 0.18), 35, None),
    (S[9],  "relief",  _c(0.22, -0.42, 0.34), _c(0.18, -0.38, 0.33), _c(0.03, -0.04, 0.14), _c(0.03, -0.04, 0.14), 35, 2.8),
    (S[10], "plug",    _c(0.26, -0.48, 0.42), _c(0.24, -0.45, 0.44), _c(0.02, 0.03, 0.17), _c(0.03, 0.04, 0.2), 34, None),
    (S[11], "replace", (0.2, -1.3, 1.35), (0.15, -1.2, 1.33), (-0.2, 0.4, 1.08), (-0.18, 0.4, 1.08), 28, None),
    (S[12], "weak",    _c(0.4, -0.55, 0.36), _c(-0.22, -0.62, 0.36), _c(0, 0, 0.12), _c(0, 0, 0.12), 34, None),
    (S[13], "hero",    (0.6, -1.3, 1.3), (0.42, -1.1, 1.28), (-0.2, 0.42, 0.95), (-0.2, 0.42, 0.97), 26, None),
    (47.6,  "outro",   (-0.15, -1.25, 1.25), (-0.18, -1.15, 1.25), (-0.36, 0.2, 0.98), (-0.36, 0.2, 0.98), 28, 3.5),
]

CLOSE = {"hook", "boil", "force", "lugs", "lock", "reg", "steam", "relief", "plug", "weak"}


def _pull(c, g, k=1.2, dz=-0.025):
    g2 = Vector(g) + Vector((0, 0, dz))
    return tuple(g2 + (Vector(c) - Vector(g)) * k), tuple(g2)


SHOTS = [(s0, n) + (_pull(c0, g0)[0], _pull(c1, g1)[0], _pull(c0, g0)[1], _pull(c1, g1)[1]) + (ln, fs) if n in CLOSE
         else (s0, n, c0, c1, g0, g1, ln, fs) for (s0, n, c0, c1, g0, g1, ln, fs) in SHOTS]


def animate(st, t):
    ll, P, J = st["ll"], st["P"], st["J"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name == "plug" and W["blows"] <= t < W["blows"] + 0.4:          # small kick when the plug blows
        k = 1 - (t - W["blows"]) / 0.4
        loc = loc + Vector((0.004 * math.sin(t * 90), 0, 0.003 * math.cos(t * 70))) * k
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length

    # cooker state per shot
    kw = dict(t=t, lock=1.0, reg_lift=0.0, reg_steam=0.25, relief=0.0, relief_steam=0.0, plug=0.0, plug_steam=0.0,
              cutaway=False, inside=0.0, arrows=0.0, twist=0.0, xray=False, glow=())
    glow = []
    if name == "hook":
        kw["reg_steam"] = 0.6; kw["reg_lift"] = 0.6
    elif name == "wide":
        k = ease((t - W["lock"]) / 0.8)
        kw["twist"] = 1 - k; kw["lock"] = ease((t - W["nowhere"]) / 0.8); kw["reg_steam"] = 0.0
    elif name == "boil":
        kw.update(cutaway=True, inside=0.3 + 0.7 * ease((t - W["boils"]) / 1.5), reg_steam=0.0)
    elif name == "fast":
        kw.update(reg_steam=0.4)
    elif name == "force":
        kw.update(xray=True, cutaway=True, inside=0.8, arrows=ease((t - W["pushes"]) / 1.2), reg_steam=0.0)
    elif name == "lugs":
        kw["twist"] = 1 - ease((t - W["twists"]) / 1.0); kw["lock"] = 0.0; kw["reg_steam"] = 0.0
        if on(t, "lugs"):
            glow.append("lugs")
    elif name == "lock":
        kw["lock"] = ease((t - W["rises"]) / 0.6); kw["reg_steam"] = 0.0
        if on(t, "rises"):
            glow.append("lock")
        if t >= W["so"]:                                            # Rivet tries to turn it: tiny shudder, no turn
            kw["twist"] = 0.03 * max(0.0, math.sin((t - W["so"]) * 14)) * (1 - ease((t - W["turn"] - 0.6) / 0.5))
    elif name == "reg":
        kw["reg_steam"] = 0.2
        if on(t, "regulator"):
            glow.append("reg")
    elif name == "steam":
        kw["reg_lift"] = ease((t - W["lifts"]) / 0.4); kw["reg_steam"] = 0.15 + 0.85 * ease((t - W["lets"]) / 0.4)
    elif name == "relief":
        kw["reg_steam"] = 0.0 if on(t, "clogs") else 0.2
        kw["relief"] = ease((t - W["pops"]) / 0.15); kw["relief_steam"] = ease((t - W["pops"] - 0.05) / 0.3)
        if on(t, "backup"):
            glow.append("relief")
    elif name == "plug":
        kw["reg_steam"] = 0.0
        kw["plug"] = ease((t - W["blows"]) / 0.35); kw["plug_steam"] = ease((t - W["blows"]) / 0.3)
        if on(t, "rubber"):
            glow.append("plug")
    elif name == "replace":
        kw["reg_steam"] = 0.2
        if on(t, "replace"):
            glow.append("plug")
    elif name == "weak":
        kw.update(xray=True)
        kw["reg_steam"] = 0.0
        for key, w in (("reg", "exit"), ("relief", "weak"), ("plug", "spot")):
            if on(t, w):
                glow.append(key)
        es = ease((t - W["escapes"]) / 0.5) * (1 - ease((t - W["fail"] - 0.4) / 0.6))
        kw.update(reg_steam=es, relief_steam=es * 0.7, plug_steam=es * 0.7, reg_lift=es, relief=es)
    elif name in ("hero", "outro"):
        kw["reg_steam"] = 0.35; kw["reg_lift"] = 0.3
    kw["glow"] = tuple(glow)
    ll.set_pressure_cooker(P, **kw)
    st["burner_glow"].material_slots[0].material = ll.mat("amber_soft" if name not in ("wide",) or on(t, "nowhere") else "dark")

    # tags (billboarded toward the camera)
    T = st["tags"]
    vis = {
        "psi": name == "boil" and on(t, "15", 0.1), "psi_m": name == "boil" and on(t, "15", 0.1),
        "f250": name == "boil" and on(t, "250", 0.1) and t < W["not"] - 0.05,
        "f212": name == "boil" and on(t, "212", 0.1),
        "dia": name == "force" and on(t, "9in", 0.1),
        "lb": name == "force" and on(t, "1000", 0.1), "lb_m": name == "force" and on(t, "1000", 0.1),
        "lugs": name == "lugs" and on(t, "lugs", 0.1),
        "lock": name == "lock" and on(t, "rises", 0.1),
        "reg": name == "reg" and on(t, "regulator", 0.15),
        "vent": name == "relief" and on(t, "clogs", 0.1) and t < W["backup"] - 0.05,
        "relief": name == "relief" and on(t, "backup", 0.1),
        "plug": name == "plug" and on(t, "rubber", 0.1),
        "years": name == "replace" and on(t, "two", 0.6),
        "weak": name == "weak" and on(t, "weak", 0.1),
    }
    if name == "boil" and t >= W["not"] - 0.05:                    # 250 moves up, 212 shown under it
        T["f250"].hide_render = False
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
        if name == "boil" and k == "f250" and t >= W["not"] - 0.05:
            o.hide_render = False
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
    if name == "boil":
        T["f250"].location = Vector(_c(0, 0, H + 0.12 + (0.0 if t < W["not"] - 0.05 else 0.0)))
        T["f212"].location = Vector(_c(0, 0, H + 0.075))

    # Rivet
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    reach = {"shoulder_R": (-55, -10, 0), "elbow_R": (-35, 0, 0), "chest": (12, 0, 0), "head": (15, 0, 15)}
    pose = "stand"; rloc = RIV; rz = 30
    if name == "wide":
        pose = dict(reach); k = ease((t - W["lock"]) / 0.8)
        pose["elbow_R"] = (-35, 0, -25 * k)
    elif name == "fast":
        pose = "thumbs" if on(t, "fast", 0.4) else "stand"
    elif name == "lock":
        pose = dict(reach)
        if t >= W["so"]:
            pose["chest"] = (16 + 3 * math.sin(t * 14), 0, 0)
    elif name == "replace":
        pose = "present"
    elif name in ("hook", "boil", "force", "lugs", "reg", "steam", "relief", "plug", "weak"):
        pose = "peek"
    elif name == "hero":
        pose = "thumbs" if on(t, "safely", 0.3) else "present"
    elif name == "outro":
        pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0); rz = 10
    ll.set_pose(J, pose, extra)
    ll.show(st["rivet"], name not in CLOSE)
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
