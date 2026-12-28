"""014 How does a smoke alarm smell smoke? Hook in a new US home hallway in the evening (smoke rolls along the
ceiling from a warm-lit doorway, the ceiling alarm blinks and sounds, Rivet covers his ears); explanation in the
Latch Lab on a giant see-through smoke alarm (ionization chamber: source, plates, ions, current meter;
photoelectric chamber: labyrinth, LED beam, sensor, scatter rays; piezo horn); back in the hallway for "use both",
the two-thirds statistic (dead alarm, battery out) and the monthly test (Rivet on a step stool). No human."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.04, 5.52, 7.52, 8.93, 12.08, 17.25, 20.87, 22.43, 26.18, 29.17, 35.25, 39.41, 44.30, 47.52, 54.2]
W = {"smell": 0.76, "smoke": 1.2, "doesnt": 2.08, "notices": 3.44, "way": 4.9, "two": 6.58, "tricks": 6.74,
     "trick1": 7.62, "ionization": 7.78, "speck": 9.78, "radioactive": 10.4, "americium": 10.72, "knocks": 12.12,
     "electrons": 12.34, "air": 13.4, "current": 14.98, "flows": 15.36, "plates": 16.42, "smoke2": 17.24,
     "breaks": 17.44, "drops": 19.02, "horn": 19.74, "off": 20.18, "trick2": 20.94, "photo": 21.22, "light": 22.46,
     "dark": 23.66, "chamber": 23.84, "away": 24.76, "sensor": 25.4, "drifts": 26.42, "scatters": 27.18,
     "sensor2": 28.4, "ionization2": 29.17, "flaming": 30.6, "photo2": 32.32, "smoldering": 34.0, "both": 37.08,
     "dual": 37.98, "thirds": 39.8, "deaths": 40.8, "no": 42.4, "working": 42.64, "test": 44.36, "month": 45.0,
     "replace": 45.6, "10": 46.46, "nose": 47.62, "current2": 49.24, "beam": 49.86, "light2": 50.16,
     "follow": 51.6}
GA = Vector((0.35, 0.6, 1.45))           # giant smoke alarm centre (lab), faces -Y
RIV_LAB = (-1.15, 0.1, 0.0)


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def g(x, y, z):
    p = GA + Vector((x, y, z)); return (p.x, p.y, p.z)


def h(x, y, z):
    from ll import HW_LOC
    return (HW_LOC[0] + x, HW_LOC[1] + y, HW_LOC[2] + z)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.5, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.45)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab: giant smoke alarm on a stand
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights(tuple(GA), 380)
    st["G"] = ll.build_giant_smoke_alarm("gsa", loc=tuple(GA), font_path=F)
    ll.cyl("gsa_post", 0.06, GA.z - 0.6, "dark", loc=(GA.x, GA.y + 0.1, (GA.z - 0.6) / 2))
    ll.cyl("gsa_foot", 0.34, 0.04, "steel", loc=(GA.x, GA.y + 0.1, 0.02), bevel=0.01)
    # --- hallway
    st["H"] = H = ll.build_hallway(F)
    ll.area("h_fill", h(0.0, -1.6, 1.9), h(0.0, 2.0, 1.4), 1.0, 70, (0.95, 0.92, 0.88))
    ll.area("h_top", h(0.0, 1.0, 2.38), h(0.0, 1.0, 0.0), 0.6, 30, (1.0, 0.9, 0.78))
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=h(0.15, 1.5, 0), rot_z=0, font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, m, pos):
        tags[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # hallway
    tag("beep", "BEEP! BEEP!", 0.16, "amber_soft", h(0.0, 1.55, 2.12))
    tag("nonose", "NO NOSE", 0.096, "white_glow", h(0.0, 1.55, 2.3))
    tag("vents", "SMOKE GETS IN", 0.048, "amber_soft", h(0.0, 1.6, 2.3))
    tag("both", "USE BOTH", 0.16, "amber_soft", h(0.0, 2.5, 2.1))
    tag("dual", "OR A DUAL-SENSOR ALARM", 0.096, "white_glow", h(0.0, 2.5, 1.95))
    tag("deaths", "2/3 OF HOME FIRE DEATHS", 0.1, "amber_soft", h(0.0, 2.6, 2.05))
    tag("noalarm", "NO WORKING ALARM", 0.12, "white_glow", h(0.0, 2.6, 1.9))
    tag("monthly", "TEST MONTHLY", 0.085, "amber_soft", h(0.15, 1.1, 2.3))
    tag("ten", "REPLACE EVERY 10 YEARS", 0.055, "white_glow", h(0.15, 1.1, 2.2))
    # lab
    tag("tricks", "2 TRICKS", 0.156, "amber_soft", g(0.0, -0.3, 0.78))
    tag("ion", "IONIZATION", 0.091, "amber_soft", g(-0.25, -0.3, 0.27))
    tag("speck", "TINY RADIOACTIVE SPECK", 0.039, "amber_soft", g(-0.25, -0.25, -0.05))
    tag("current", "TINY CURRENT", 0.058, "white_glow", g(-0.25, -0.25, 0.22))
    tag("plates", "2 PLATES", 0.046, "amber_soft", g(-0.25, -0.25, -0.29))
    tag("drops", "CURRENT DROPS", 0.058, "amber_soft", g(-0.25, -0.25, 0.22))
    tag("horn", "BEEP!", 0.104, "amber_soft", g(0.0, -0.3, 0.58))
    tag("pho", "PHOTOELECTRIC", 0.085, "amber_soft", g(0.25, -0.3, 0.27))
    tag("light", "LIGHT", 0.046, "white_glow", g(0.17, -0.2, 0.06))
    tag("sensor", "SENSOR", 0.046, "amber_soft", g(0.27, -0.2, -0.2))
    tag("scatter", "SCATTERED LIGHT", 0.052, "amber_soft", g(0.25, -0.25, 0.22))
    tag("flaming", "FLAMING FIRES", 0.078, "amber_soft", g(-0.25, -0.3, 0.27))
    tag("smolder", "SMOLDERING FIRES", 0.078, "amber_soft", g(0.25, -0.3, 0.27))
    tag("hero", "A CURRENT + A BEAM", 0.104, "amber_soft", g(0.0, -0.3, 0.76))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens)
SHOTS = [
    (S[0],  "hook",    h(-0.35, -0.9, 1.2), h(-0.3, -0.55, 1.25), h(0.05, 2.2, 1.85), h(0.05, 2.0, 1.95), 24),
    (S[1],  "shrug",   h(0.35, -0.4, 1.45), h(0.32, -0.25, 1.45), h(0.1, 1.5, 1.4), h(0.1, 1.5, 1.45), 28),
    (3.3,   "vents",   h(0.3, 0.55, 1.5), h(0.27, 0.7, 1.55), h(0.0, 1.6, 2.38), h(0.0, 1.6, 2.38), 45),
    (S[2],  "lab",     (1.3, -2.5, 1.55), (1.15, -2.35, 1.55), (-0.25, 0.5, 1.2), (-0.25, 0.5, 1.25), 26),
    (S[3],  "ion",     (-0.15, -1.25, 1.62), (-0.1, -1.12, 1.6), g(-0.25, 0, 0.02), g(-0.25, 0, 0.02), 30),
    (S[4],  "speck",   (-0.25, -0.72, 1.42), (-0.2, -0.65, 1.4), g(-0.25, 0, -0.08), g(-0.25, 0, -0.08), 32),
    (S[5],  "flow",    (-0.3, -0.95, 1.6), (-0.2, -0.9, 1.58), g(-0.25, 0, 0.0), g(-0.25, 0, 0.0), 32),
    (S[6],  "drop",    (-0.05, -1.25, 1.75), (0.02, -1.18, 1.72), g(-0.2, 0, 0.08), g(-0.15, 0, 0.12), 30),
    (S[7],  "pho",     (0.15, -1.25, 1.62), (0.2, -1.12, 1.6), g(0.25, 0, 0.02), g(0.25, 0, 0.02), 30),
    (S[8],  "beam",    (0.4, -0.95, 1.55), (0.33, -0.9, 1.53), g(0.25, 0, -0.01), g(0.25, 0, -0.01), 32),
    (S[9],  "scatter", (0.15, -0.9, 1.6), (0.22, -0.86, 1.58), g(0.25, 0, -0.01), g(0.25, 0, -0.01), 32),
    (S[10], "fast1",   (-0.1, -1.5, 1.6), (-0.05, -1.42, 1.6), g(-0.2, 0, 0.05), g(-0.2, 0, 0.05), 30),
    (32.2,  "fast2",   (0.6, -1.5, 1.6), (0.55, -1.42, 1.6), g(0.2, 0, 0.05), g(0.2, 0, 0.05), 30),
    (S[11], "both",    h(0.3, 0.35, 1.45), h(0.27, 0.5, 1.47), h(0.0, 2.5, 2.15), h(0.0, 2.5, 2.2), 32),
    (S[12], "deaths",  h(-0.25, 0.45, 1.55), h(-0.22, 0.6, 1.58), h(0.0, 1.85, 2.0), h(0.0, 1.85, 2.05), 30),
    (S[13], "test",    h(-0.45, -0.45, 1.7), h(-0.42, -0.3, 1.72), h(-0.1, 1.55, 1.75), h(-0.1, 1.55, 1.8), 28),
    (S[14], "hero",    (2.0, -2.0, 1.75), (-1.4, -2.2, 1.65), g(0.0, 0, 0.0), g(0.0, 0, 0.0), 30),
    (W["follow"], "outro", (-0.55, -2.6, 1.4), (-0.6, -2.45, 1.4), (-0.4, 0.4, 1.05), (-0.4, 0.4, 1.05), 28),
]
HALL = {"hook", "shrug", "vents", "both", "deaths", "test"}


def animate(st, t):
    ll, J, G, H = st["ll"], st["J"], st["G"], st["H"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    kick = None
    if name == "drop" and W["horn"] <= t < W["horn"] + 0.35:
        kick = t - W["horn"]
    if name == "hook" and W["smoke"] <= t < W["smoke"] + 0.35:
        kick = t - W["smoke"]
    if kick is not None:
        k = 1 - kick / 0.35
        loc = loc + Vector((0.008 * math.sin(t * 90), 0, 0.006 * math.cos(t * 70))) * k
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = False

    # --- hallway: smoke, alarms
    blink = (t * 2.0) % 1.0 < 0.5
    smoke_amt = {"hook": 1.0, "shrug": 1.0, "vents": 0.5}.get(name, 0.0)
    ll.set_hallway_smoke(H, t, smoke_amt, t0=-1.0)
    a0, a1 = H["alarms"]
    if name in ("hook", "shrug", "vents"):
        sounding = on(t, "smoke", 0.1)
        ll.set_smoke_alarm(a0, t, led=1.0 if (sounding and blink) else 0.0, sound=1.0 if sounding else 0.0)
    elif name == "deaths":
        ll.set_smoke_alarm(a0, t, led=0.0, door_open=True)
    elif name == "test":
        pr = 1.0 if W["test"] - 0.05 <= t < W["test"] + 0.9 else 0.0
        snd = on(t, "test", 0.0) and t < W["replace"] + 0.6
        ll.set_smoke_alarm(a0, t, led=1.0 if (snd and blink) else 0.0, sound=1.0 if snd else 0.0, press=pr)
    else:
        ll.set_smoke_alarm(a0, t, led=1.0 if (t * 0.5) % 1.0 < 0.08 else 0.0)
    ll.set_smoke_alarm(a1, t, led=1.0 if name == "both" and on(t, "dual", 0.1) and blink else 0.0,
                       glow=name == "both" and on(t, "dual", 0.1))
    if name == "both" and on(t, "both", 0.1) and t < W["dual"] - 0.1:
        ll.set_smoke_alarm(a0, t, glow=True)

    # --- Rivet
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    stool = name == "test"
    if name in HALL:
        rloc = h(0.18, 1.45, 0.0); rz = 0; pose = "lookup"
        if name == "hook":
            rloc = h(0.3, 2.5, 0.0); rz = -10
            pose = "point_up" if on(t, "smoke", 0.0) else "lookup"
        elif name == "shrug":
            pose = "shrug" if on(t, "doesnt", 0.1) else "lookup"
        elif name == "vents":
            pose = "point_up"; rloc = h(0.35, 1.25, 0.0); rz = 20
        elif name == "both":
            pose = "point_up"; rloc = h(-0.33, 2.9, 0.0); rz = -25
        elif name == "deaths":
            pose = "side"; rloc = h(0.28, 2.4, 0.0); rz = -10
            extra["head"] = (30, 0, 18 * math.sin(t * 4.0))
        elif name == "test":
            rloc = h(-0.24, 1.62, 0.338); rz = 0
            pose = "reach" if W["test"] - 0.35 <= t < W["test"] + 1.2 else "lookup"
            if pose == "reach":
                extra["shoulder_R"] = (0, 0, 0)
    else:
        rloc = RIV_LAB; rz = 25; pose = "stand"
        if name in ("lab", "hero"):
            pose = "present"
        elif name == "outro":
            pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0); rz = 15
    ll.set_pose(J, pose, extra)
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
    ll.show(st["rivet"], name in HALL or name in ("lab", "hero", "outro"))
    ll.show(H["stool"], stool)
    H["stool"].location = (-0.24, 1.6, 0.0)

    # --- giant alarm state per shot
    kw = dict(xray=True, ions=0.0, ion_smoke=0.0, current=1.0, beam_on=False, pho_smoke=0.0, scatter=0.0, sound=0.0,
              alpha=0.0, glow=(), press=0.0, led=False)
    if name == "lab":
        kw.update(xray=on(t, "tricks", 0.3), glow=("cage",) if on(t, "two", 0.0) else ())
    elif name == "ion":
        kw.update(ions=0.4, glow=("cage",) if on(t, "ionization", 0.1) else ())
    elif name == "speck":
        kw.update(ions=0.4, glow=("source",) if on(t, "speck", 0.1) else (), alpha=1.0 if on(t, "radioactive", 0.1) else 0.0)
    elif name == "flow":
        kw.update(alpha=1.0, ions=ease((t - W["knocks"]) / 2.5), current=ease((t - W["current"] + 0.2) / 0.6),
                  glow=("plates",) if on(t, "plates", 0.1) else ())
    elif name == "drop":
        sm = ease((t - W["smoke2"]) / 1.6)
        cur = 1.0 - ease((t - W["drops"] + 0.25) / 0.5)
        kw.update(alpha=1.0, ions=1.0, ion_smoke=sm, current=cur, sound=1.0 if on(t, "horn", 0.0) else 0.0,
                  glow=("horn",) if on(t, "horn", 0.0) else (), led=on(t, "horn", 0.0) and blink)
    elif name == "pho":
        kw.update(ions=0.5, glow=())
    elif name == "beam":
        kw.update(ions=0.5, beam_on=on(t, "light", 0.0), glow=("sensor",) if on(t, "sensor", 0.1) else ())
    elif name == "scatter":
        sm = ease((t - W["drifts"]) / 1.0)
        sc_ = ease((t - W["scatters"]) / 0.8)
        kw.update(ions=0.5, beam_on=True, pho_smoke=sm, scatter=sc_, glow=("sensor",) if on(t, "sensor2", 0.1) else (),
                  sound=1.0 if on(t, "sensor2", 0.0) else 0.0, led=on(t, "sensor2", 0.0) and blink)
    elif name == "fast1":
        kw.update(ions=1.0, alpha=1.0, ion_smoke=0.5, glow=("cage", "plates") if on(t, "flaming", 0.2) else ("cage",))
    elif name == "fast2":
        kw.update(ions=0.5, beam_on=True, pho_smoke=0.6, scatter=1.0, glow=("sensor",) if on(t, "smoldering", 0.2) else ())
    elif name == "hero":
        kw.update(ions=1.0, alpha=1.0, beam_on=True, glow=(("plates",) if on(t, "current2", 0.1) else ()) + (("led",) if on(t, "beam", 0.1) else ()))
    elif name == "outro":
        kw.update(ions=1.0, beam_on=True)
    ll.set_giant_smoke_alarm(G, t, **kw)

    # --- tags
    T = st["tags"]
    vis = {
        "beep": name == "hook" and on(t, "smoke", 0.0),
        "nonose": name == "shrug" and on(t, "doesnt", 0.1),
        "vents": name == "vents" and on(t, "notices", 0.0),
        "both": name == "both" and on(t, "both", 0.1),
        "dual": name == "both" and on(t, "dual", 0.1),
        "deaths": name == "deaths" and on(t, "thirds", 0.3),
        "noalarm": name == "deaths" and on(t, "no", 0.1),
        "monthly": name == "test" and on(t, "month", 0.3),
        "ten": name == "test" and on(t, "10", 0.6),
        "tricks": name == "lab" and on(t, "two", 0.1),
        "ion": name == "ion" and on(t, "ionization", 0.1),
        "speck": name == "speck" and on(t, "speck", 0.1),
        "current": name == "flow" and on(t, "current", 0.1),
        "plates": name == "flow" and on(t, "plates", 0.1),
        "drops": name == "drop" and on(t, "drops", 0.1),
        "horn": name == "drop" and on(t, "horn", 0.0),
        "pho": name == "pho" and on(t, "photo", 0.1),
        "light": name == "beam" and on(t, "light", 0.0),
        "sensor": name == "beam" and on(t, "sensor", 0.1),
        "scatter": name == "scatter" and on(t, "scatters", 0.1),
        "flaming": name == "fast1" and on(t, "flaming", 0.2),
        "smolder": name == "fast2" and on(t, "smoldering", 0.4),
        "hero": name == "hero" and on(t, "current2", 0.2),
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
