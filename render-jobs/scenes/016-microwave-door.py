"""016 Why doesn't a microwave cook you through the glass door? Hook in a new office break room (Rivet peers into a
running microwave, popcorn popping behind the door screen); explanation in the Latch Lab on a giant cutaway
microwave (magnetron, waveguide, metal cavity, wave packets bouncing, two door interlock switches, monitor board
and fuse) and a giant section of the door screen (a wave far bigger than the holes bounces back, light rays pass
through); back in the break room for "nothing lingers" and "never use a bent door". No human: Rivet is the user."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 3.03, 5.11, 9.36, 12.23, 14.36, 18.62, 22.26, 26.90, 29.51, 33.18, 35.42, 38.29, 41.92, 45.32, 51.1]
W = {"metal": 3.98, "magnetron": 5.80, "fires": 6.40, "box": 8.24, "walls": 9.40, "bounce": 9.62, "food": 11.48,
     "5": 12.94, "inches": 13.36, "screen": 15.16, "holes": 15.96, "millimeter": 16.82, "big": 19.36,
     "bounce2": 20.78, "light": 22.24, "smaller": 23.2, "slip": 24.24, "watch": 25.58, "popcorn": 26.0,
     "two": 27.66, "switches": 28.5, "latch": 29.78, "stop": 31.08, "opens": 32.2, "monitoring": 33.2,
     "checks": 33.94, "fails": 35.56, "shuts": 36.34, "repaired": 37.46, "nothing": 38.92, "lingers": 39.14,
     "radioactive": 40.74, "never": 42.06, "bent": 43.52, "damaged": 44.1, "screen2": 45.34, "holes2": 45.92,
     "follow": 48.42}
RIV_LAB = (-0.3, -0.55, 0.0)
POSE_STOP = {"shoulder_R": (-88, -12, 0), "elbow_R": (-75, 0, 0), "shoulder_L": (-8, 12, 0), "head": (0, 0, -8)}


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def b(a, c, d):
    from ll import BR_LOC
    return (BR_LOC[0] + a, BR_LOC[1] + c, BR_LOC[2] + d)


def g(a, c, d):
    from ll import GM_LOC
    return (GM_LOC[0] + a, GM_LOC[1] + c, GM_LOC[2] + d)


def m(a, c, d):
    from ll import MP_LOC
    return (MP_LOC[0] + a, MP_LOC[1] + c, MP_LOC[2] + d)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.5, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.45)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights((0.0, 0.8, 1.1), 400)
    st["G"] = ll.build_giant_microwave(F)
    st["P"] = ll.build_mesh_panel(F)
    st["ruler"] = ll.arrow("ruler", m(0.0, 0.62, 1.25 - 1.25 + 0.42), m(0.0, 1.58, 0.42), "amber_soft", r=0.008, head=0.05)
    st["ruler2"] = ll.arrow("ruler2", m(0.0, 1.58, 0.42), m(0.0, 0.62, 0.42), "amber_soft", r=0.008, head=0.05)
    # --- break room
    st["B"] = B = ll.build_break_room(F)
    st["M"] = B["mw"]
    ll.area("br_key", b(-0.9, -1.6, 2.5), b(0.0, 0.5, 1.0), 1.6, 260, (1.0, 0.96, 0.9))
    ll.area("br_fill", b(1.6, -1.2, 1.6), b(0.0, 0.5, 1.0), 2.0, 90, (0.8, 0.88, 1.0))
    ll.area("br_top", b(0.0, -0.8, 2.65), b(0.0, -0.8, 0.0), 3.0, 160, (1.0, 0.98, 0.95))
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=b(-0.3, -0.05, 0), rot_z=math.radians(163), font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, mm, pos):
        tags[key] = ll.text("tag_" + key, body, size, mm, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # break room
    tag("shield", "METAL SHIELD", 0.012, "amber_soft", b(-0.03, 0.385, 1.115))
    tag("nothing", "NOTHING LINGERS", 0.06, "amber_soft", b(0.05, 0.3, 1.42))
    tag("radio", "NOT RADIOACTIVE", 0.05, "white_glow", b(0.05, 0.3, 1.33))
    tag("bent", "BENT OR DAMAGED DOOR?", 0.042, "amber_soft", b(0.0, 0.3, 1.38))
    tag("dont", "DON'T USE IT", 0.05, "white_glow", b(0.0, 0.3, 1.31))
    # lab: giant microwave
    tag("magnetron", "MAGNETRON", 0.1, "amber_soft", g(0.56, -0.1, 1.08))
    tag("box", "METAL BOX", 0.15, "amber_soft", g(-0.25, -0.2, 1.15))
    tag("food", "HITS THE FOOD", 0.1, "amber_soft", g(-0.25, -0.3, 0.62))
    tag("sw1", "SWITCH 1", 0.055, "amber_soft", g(0.52, -0.5, 0.8))
    tag("sw2", "SWITCH 2", 0.055, "amber_soft", g(0.52, -0.5, 0.32))
    tag("stop", "WAVES STOP", 0.14, "amber_soft", g(-0.25, -0.6, 1.2))
    tag("monitor", "MONITOR", 0.035, "amber_soft", g(0.6, -0.2, 0.5))
    tag("fails", "SWITCH FAILS", 0.04, "amber_soft", g(0.5, -0.55, 0.42))
    tag("shut", "OFF UNTIL REPAIRED", 0.04, "white_glow", g(0.55, -0.3, 0.6))
    # lab: door screen panel
    tag("wave5", "ALMOST 5 IN (12 CM)", 0.1, "amber_soft", m(0.0, 1.1, 0.58))
    tag("holes", "TINY HOLES", 0.09, "amber_soft", m(0.0, -0.12, 0.6))
    tag("mm", "1-2 MM (UNDER 1/10 IN)", 0.06, "white_glow", m(0.0, -0.12, 0.5))
    tag("big", "TOO BIG", 0.16, "amber_soft", m(0.0, 0.9, 0.6))
    tag("lightgo", "LIGHT GETS THROUGH", 0.09, "white_glow", m(0.0, -0.4, 0.62))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens)
SHOTS = [
    (S[0],  "hook",     b(1.0, -1.25, 1.45), b(0.88, -1.08, 1.42), b(-0.15, 0.3, 1.1), b(-0.12, 0.3, 1.1), 26),
    (1.55,  "window",   b(0.08, -0.05, 1.1), b(0.06, 0.04, 1.08), b(-0.03, 0.42, 1.06), b(-0.03, 0.42, 1.06), 34),
    (S[1],  "shield",   b(-0.01, 0.2, 1.08), b(-0.02, 0.25, 1.075), b(-0.03, 0.42, 1.07), b(-0.03, 0.42, 1.07), 40),
    (S[2],  "lab",      (-0.1, -2.5, 2.1), (-0.25, -2.3, 2.05), g(0.0, 0.0, 0.45), g(-0.05, 0.0, 0.45), 28),
    (7.6,   "box",      (-2.7, -1.25, 2.35), (-2.55, -1.15, 2.3), g(-0.25, 0.0, 0.4), g(-0.25, 0.0, 0.4), 28),
    (S[3],  "bounce",   g(-0.15, -1.5, 1.35), g(-0.2, -1.38, 1.3), g(-0.28, 0.1, 0.3), g(-0.28, 0.1, 0.3), 26),
    (S[4],  "wave",     m(-1.8, -0.8, 0.35), m(-1.72, -0.72, 0.35), m(0.0, 0.85, 0.0), m(0.0, 0.9, 0.0), 26),
    (S[5],  "screen",   m(0.0, -1.7, 0.05), m(0.0, -1.4, 0.04), m(0.0, 0.0, 0.0), m(0.0, 0.0, 0.0), 30),
    (S[6],  "reflect",  m(-1.6, -0.75, 0.35), m(-1.55, -0.68, 0.35), m(0.0, 0.75, 0.0), m(0.0, 0.8, 0.0), 26),
    (S[7],  "light",    m(-1.6, -1.6, 0.4), m(-1.5, -1.5, 0.4), m(0.0, 0.4, -0.05), m(0.0, 0.45, -0.05), 26),
    (25.2,  "popcorn",  b(0.32, -0.18, 1.24), b(0.28, -0.1, 1.21), b(-0.03, 0.42, 1.08), b(-0.03, 0.42, 1.08), 32),
    (S[8],  "switches", g(1.0, -1.5, 0.75), g(0.95, -1.4, 0.73), g(0.45, 0.0, 0.48), g(0.45, 0.0, 0.48), 30),
    (S[9],  "latch",    (-0.5, -2.1, 1.85), (-0.6, -1.95, 1.8), g(-0.1, -0.3, 0.45), g(-0.1, -0.3, 0.45), 28),
    (32.0,  "plunger",  g(0.75, -0.75, 0.9), g(0.72, -0.7, 0.88), g(0.37, -0.4, 0.72), g(0.37, -0.4, 0.72), 40),
    (S[10], "monitor",  g(0.5, -0.85, 0.52), g(0.52, -0.78, 0.5), g(0.6, -0.08, 0.38), g(0.6, -0.08, 0.38), 36),
    (S[11], "fail",     g(1.05, -1.2, 0.75), g(1.0, -1.12, 0.73), g(0.48, -0.2, 0.45), g(0.48, -0.2, 0.45), 32),
    (S[12], "lingers",  b(0.45, -1.95, 1.5), b(0.38, -1.8, 1.48), b(-0.3, 0.2, 1.05), b(-0.3, 0.2, 1.05), 26),
    (S[13], "bent",     b(0.4, -1.75, 1.45), b(0.34, -1.6, 1.43), b(-0.3, 0.2, 1.05), b(-0.3, 0.2, 1.05), 26),
    (S[14], "hero",     (2.2, -3.3, 2.0), (1.1, -3.6, 1.9), (0.0, 0.9, 1.1), (0.0, 0.9, 1.15), 22),
    (W["follow"], "outro", b(0.25, -2.4, 1.45), b(0.2, -2.2, 1.45), b(-0.1, 0.0, 1.0), b(-0.1, 0.0, 1.0), 30),
]
BREAK = {"hook", "window", "shield", "popcorn", "lingers", "bent", "outro"}


def animate(st, t):
    ll, J, G, P, M = st["ll"], st["J"], st["G"], st["P"], st["M"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name == "hero":
        loc = loc + Vector((0.01 * math.sin(t * 37), 0, 0.01 * math.cos(t * 29)))
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = False

    # --- break room microwave
    door, mon, pop, bent = 0.0, True, 0.0, False
    if name in ("hook", "window", "shield", "popcorn"):
        mon, pop = True, 1.0
    elif name == "lingers":
        mon, door = False, 95.0 * ease((t - S[12] + 0.1) / 0.8)
    elif name == "bent":
        mon, bent = False, on(t, "bent", 0.15)
    elif name == "outro":
        mon = False
    ll.set_microwave(M, t, door=door, on=mon, pop=pop, bent=bent)

    # --- giant microwave
    kw = dict(power=1.0, door=0.0, waves=1.0, t0=W["fires"] - 0.1, fail=None, monitor=False, fuse=True, highlight=(), pop=0.0)
    if name == "lab":
        kw.update(waves=1.0 if on(t, "fires", 0.1) else 0.0, power=1.0 if on(t, "magnetron", 0.3) else 0.0)
    elif name == "box":
        kw.update(highlight=("walls",) if on(t, "box", 0.1) else ())
    elif name == "bounce":
        kw.update(pop=1.0 if on(t, "food", 0.2) else 0.0)
    elif name == "latch":
        d = 70.0 * ease((t - W["latch"] + 0.05) / 1.2)
        kw.update(door=d, power=0.0 if d > 2 else 1.0, waves=0.0 if d > 2 else 1.0)
    elif name == "plunger":
        d = 70.0 - 70.0 * ease((t - 32.55) / 0.5)
        kw.update(door=d, power=0.0, waves=0.0)
    elif name == "fail":
        f = on(t, "fails", 0.05); s_ = on(t, "shuts", 0.05)
        kw.update(fail=1 if f else None, monitor=s_, fuse=not s_, power=0.0 if s_ else 1.0, waves=0.0 if s_ else 1.0)
    elif name == "hero":
        kw.update(pop=0.6)
    ll.set_giant_microwave(G, t, **kw)

    # --- door screen panel wave + rays
    show_wave = name in ("wave", "reflect", "light", "hero")
    ll.show(P["wave"], show_wave)
    if name == "wave":
        ll.set_mesh_wave(P, t, 1.75)
    elif name == "reflect":
        ll.set_mesh_wave(P, t, 0.6 + 0.9 * (t - S[6]))
    elif name == "light":
        ll.set_mesh_wave(P, t, 0.4 + 0.9 * (t - S[7]))
    elif name == "hero":
        ll.set_mesh_wave(P, t, 1.0 + 0.6 * (t - S[14]))
    rays = name in ("light", "hero") and (name == "hero" or on(t, "light", 0.1))
    for r_ in P["rays"]:
        r_.hide_render = not rays
    P["hole_hi"].hide_render = not (name == "screen" and on(t, "holes", 0.1))
    ll.show(st["ruler"], name == "wave" and on(t, "5", 0.2))
    ll.show(st["ruler2"], name == "wave" and on(t, "5", 0.2))

    # --- Rivet
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    if name in BREAK:
        rloc, rz, pose, vis_r = b(-0.3, -0.05, 0), 163, "peek", name in ("hook", "popcorn", "lingers", "bent", "outro")
        if name == "lingers":
            rloc, rz = b(-0.68, -0.15, 0), 30
            pose = "thumbs" if on(t, "nothing", 0.1) else "stand"
        elif name == "bent":
            rloc, rz, pose = b(-0.68, -0.15, 0), 30, POSE_STOP if on(t, "never", 0.1) else "stand"
        elif name == "outro":
            rloc, rz, pose = b(-0.35, -0.3, 0), 0, "wave"
            extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    else:
        rloc, rz, pose, vis_r = RIV_LAB, -35, "present", name in ("lab", "hero")
    ll.set_pose(J, pose, extra)
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
    ll.show(st["rivet"], vis_r)

    # --- tags
    vis = {
        "shield": name == "shield" and on(t, "metal", 0.1),
        "nothing": name == "lingers" and on(t, "nothing", 0.1),
        "radio": name == "lingers" and on(t, "radioactive", 0.2),
        "bent": name == "bent" and on(t, "bent", 0.15),
        "dont": name == "bent" and on(t, "damaged", 0.1),
        "magnetron": name == "lab" and on(t, "magnetron", 0.1),
        "box": name == "box" and on(t, "box", 0.1),
        "food": name == "bounce" and on(t, "food", 0.15),
        "sw1": name == "switches" and on(t, "two", 0.1),
        "sw2": name == "switches" and on(t, "two", 0.1),
        "stop": name == "latch" and on(t, "stop", 0.1),
        "monitor": name == "monitor" and on(t, "monitoring", 0.0),
        "fails": name == "fail" and on(t, "fails", 0.05),
        "shut": name == "fail" and on(t, "repaired", 0.4),
        "wave5": name == "wave" and on(t, "5", 0.2),
        "holes": name == "screen" and on(t, "holes", 0.1),
        "mm": name == "screen" and on(t, "millimeter", 0.1),
        "big": name == "reflect" and on(t, "big", 0.1),
        "lightgo": name == "light" and on(t, "slip", 0.1),
    }
    for k, o in st["tags"].items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
