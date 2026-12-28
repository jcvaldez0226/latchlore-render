"""012 What does a circuit breaker actually do? Hook, wire, overload and reset in an unfinished US basement
(breaker panel on a block wall, open stud wall with a branch cable, space heaters on a power strip, Rivet);
explanation in the Latch Lab on a giant cutaway thermal-magnetic breaker (bimetal strip, trip bar, electromagnet,
spring-loaded contacts, current particles). No human."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.23, 5.19, 9.03, 10.40, 13.85, 17.45, 21.03, 23.28, 26.21, 30.75, 33.53, 36.75, 38.22, 40.54, 43.16, 49.3]
W = {"do": 1.46, "wires": 3.76, "walls": 4.38, "current": 5.42, "hot": 6.38, "fire": 8.24, "inside": 9.0, "two": 9.42,
     "triggers": 9.6, "bimetal": 11.04, "metals": 12.28, "bonded": 12.62, "heat": 13.82, "more": 15.1, "other": 15.74,
     "bends": 16.58, "overload": 17.46, "circuit": 17.98, "curls": 18.96, "kicks": 20.0, "latch": 20.3, "bigger": 21.06,
     "faster": 22.14, "trips": 22.58, "electromagnet": 24.0, "short": 25.02, "short2": 26.1, "surge": 26.98,
     "coil": 28.18, "yanks": 28.38, "plunger": 28.92, "instantly": 29.54, "spring": 31.5, "snaps": 31.8,
     "contacts": 32.44, "apart": 32.72, "amp": 33.56, "gauge": 35.22, "never": 36.76, "bigger2": 37.38,
     "reset": 38.26, "off": 39.5, "on": 39.96, "again": 40.8, "electrician": 42.18, "two2": 43.18, "cool": 44.86,
     "follow": 45.94}
GB = Vector((0.35, 0.6, 1.3))            # giant breaker centre (lab)
RIV_LAB = (-0.8, 0.2, 0.0)
RIV_BS = (0.3, 1.12, 0.0)


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def g(x, y, z):
    p = GB + Vector((x, y, z)); return (p.x, p.y, p.z)


def _b(x, y, z):
    from ll import BS_LOC
    return (BS_LOC[0] + x, BS_LOC[1] + y, BS_LOC[2] + z)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.5, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.45)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab: giant breaker on a stand
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights(tuple(GB), 380)
    st["G"] = ll.build_giant_breaker("gb", loc=tuple(GB), font_path=F)
    ll.cyl("gb_post", 0.05, GB.z - 0.6, "dark", loc=(GB.x, GB.y + 0.12, (GB.z - 0.6) / 2))
    ll.cyl("gb_base", 0.32, 0.04, "steel", loc=(GB.x, GB.y + 0.12, 0.02), bevel=0.01)
    ll.box("gb_cradle", (0.6, 0.18, 0.04), "dark", bevel=0.01, loc=(GB.x, GB.y, GB.z - 0.57))
    # --- basement
    st["B"] = B = ll.build_basement(F)
    st["P"] = B["panel"]
    ll.area("bs_bulb", _b(0.2, 0.4, 2.15), _b(0.0, 1.2, 1.0), 0.5, 80, (1.0, 0.86, 0.66))
    ll.area("bs_key", _b(-0.6, -1.4, 2.0), _b(0.0, 1.3, 1.1), 1.6, 45, (1.0, 0.93, 0.85))
    ll.area("bs_fill", _b(1.6, -1.2, 1.3), _b(0.6, 1.2, 0.8), 1.4, 22, (0.8, 0.88, 1.0))
    ll.area("bs_low", _b(1.1, -0.5, 0.5), _b(1.1, 0.9, 0.3), 0.8, 18, (1.0, 0.9, 0.8))
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=RIV_LAB, rot_z=25, font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, m, pos):
        tags[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # basement tags
    tag("click", "CLICK!", 0.09, "amber_soft", _b(-0.2, 1.3, 1.66))
    tag("walls", "THE WIRES IN YOUR WALLS", 0.075, "amber_soft", _b(0.9, 1.3, 1.5))
    tag("current", "TOO MUCH CURRENT", 0.02, "white_glow", _b(0.6, 1.38, 1.3))
    tag("hotwire", "HOT WIRE", 0.026, "amber_soft", _b(0.6, 1.38, 1.26))
    tag("fire", "FIRE RISK", 0.026, "amber_soft", _b(0.6, 1.38, 1.26))
    tag("overload", "OVERLOAD", 0.08, "amber_soft", _b(1.12, 0.85, 0.7))
    tag("amp", "15 AMP BREAKER", 0.032, "amber_soft", _b(-0.26, 1.3, 1.66))
    tag("gauge", "14 AWG WIRE", 0.03, "amber_soft", _b(-0.14, 1.36, 1.13))
    tag("never", "NEVER A BIGGER BREAKER", 0.075, "amber_soft", _b(0.0, 1.25, 1.98))
    tag("off", "1. FULLY OFF", 0.016, "amber_soft", _b(-0.37, 1.35, 1.605))
    tag("on", "2. BACK ON", 0.016, "amber_soft", _b(-0.37, 1.35, 1.605))
    tag("again", "TRIPS AGAIN?", 0.11, "white_glow", _b(0.05, 1.2, 1.98))
    tag("call", "CALL AN ELECTRICIAN", 0.085, "amber_soft", _b(0.05, 1.2, 1.82))
    # lab tags
    tag("two", "2 TRIGGERS", 0.14, "amber_soft", g(0.0, -0.18, 0.8))
    tag("bimetal", "BIMETAL STRIP", 0.04, "amber_soft", g(0.18, -0.14, 0.43))
    tag("brass", "BRASS", 0.028, "amber_soft", g(0.08, -0.14, 0.2))
    tag("steel", "STEEL", 0.028, "cyan_glow", g(0.30, -0.14, 0.2))
    tag("more", "GROWS MORE", 0.026, "amber_soft", g(0.04, -0.14, 0.2))
    tag("less", "GROWS LESS", 0.026, "white_glow", g(0.33, -0.14, 0.14))
    tag("latch", "TRIP LATCH", 0.035, "amber_soft", g(0.36, -0.15, 0.24))
    tag("bigger", "BIGGER OVERLOAD", 0.09, "white_glow", g(0.0, -0.18, 0.86))
    tag("faster", "FASTER TRIP", 0.1, "amber_soft", g(0.0, -0.18, 0.74))
    tag("magnet", "ELECTROMAGNET", 0.035, "amber_soft", g(0.11, -0.14, -0.23))
    tag("short", "SHORT CIRCUIT", 0.05, "amber_soft", g(0.12, -0.16, 0.06))
    tag("instant", "INSTANT TRIP", 0.05, "white_glow", g(0.12, -0.16, -0.02))
    tag("spring", "SPRING", 0.065, "amber_soft", g(-0.26, -0.16, 0.3))
    tag("open", "CONTACTS OPEN", 0.06, "amber_soft", g(-0.15, -0.18, 0.4))
    tag("cool", "KEEP THE WIRES COOL", 0.075, "amber_soft", g(0.0, -0.18, 0.88))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0],  "hook",     _b(0.1, -0.95, 1.5), _b(-0.02, -0.62, 1.5), _b(-0.02, 1.4, 1.22), _b(-0.06, 1.4, 1.26), 30, None),
    (S[1],  "walls",    _b(1.25, -0.35, 1.42), _b(1.05, -0.2, 1.38), _b(0.8, 1.45, 1.0), _b(0.8, 1.45, 1.0), 30, None),
    (S[2],  "hot",      _b(0.82, 0.82, 1.32), _b(0.75, 0.92, 1.3), _b(0.62, 1.455, 1.14), _b(0.6, 1.455, 1.14), 35, 2.8),
    (S[3],  "lab",      (0.75, -1.85, 1.35), (0.62, -1.7, 1.34), (-0.1, 0.6, 1.12), (-0.1, 0.6, 1.12), 28, None),
    (S[4],  "bimetal",  (0.78, -0.25, 1.5), (0.7, -0.18, 1.48), g(0.18, 0, -0.02), g(0.18, 0, -0.02), 30, None),
    (S[5],  "bend",     (0.36, -0.3, 1.45), (0.44, -0.24, 1.43), g(0.2, 0, -0.03), g(0.2, 0, -0.03), 30, None),
    (S[6],  "overload", _b(1.0, -0.45, 0.95), _b(1.05, -0.3, 0.9), _b(1.12, 0.9, 0.32), _b(1.12, 0.9, 0.32), 30, None),
    (18.9,  "curl",     (0.86, -0.36, 1.45), (0.8, -0.3, 1.42), g(0.24, 0, -0.08), g(0.24, 0, -0.08), 30, None),
    (S[7],  "faster",   (-0.2, -1.45, 1.35), (-0.08, -1.38, 1.34), g(0.0, 0, -0.06), g(0.0, 0, -0.06), 30, None),
    (S[8],  "magnet",   (0.22, -0.2, 1.08), (0.3, -0.15, 1.06), g(0.11, 0, -0.42), g(0.11, 0, -0.42), 30, None),
    (S[9],  "surge",    (0.95, -0.7, 1.3), (0.8, -0.62, 1.26), g(0.08, 0, -0.25), g(0.08, 0, -0.25), 30, None),
    (S[10], "spring",   (-0.05, -1.1, 1.42), (0.06, -1.02, 1.4), g(-0.05, 0, -0.12), g(-0.05, 0, -0.12), 30, None),
    (S[11], "match",    _b(-0.04, 0.5, 1.48), _b(-0.1, 0.6, 1.46), _b(-0.2, 1.4, 1.32), _b(-0.2, 1.4, 1.32), 32, None),
    (S[12], "never",    _b(0.1, -0.95, 1.45), _b(0.14, -0.82, 1.45), _b(0.1, 1.1, 1.08), _b(0.1, 1.1, 1.08), 30, None),
    (S[13], "reset",    _b(-0.24, 1.05, 1.62), _b(-0.27, 1.1, 1.61), _b(-0.36, 1.39, 1.5), _b(-0.36, 1.39, 1.5), 35, 2.8),
    (S[14], "call",     _b(0.6, -0.95, 1.4), _b(0.48, -0.85, 1.4), _b(0.15, 1.1, 1.05), _b(0.15, 1.1, 1.05), 30, None),
    (S[15], "hero",     (1.5, -1.7, 1.55), (-0.7, -1.85, 1.55), g(0.0, 0, -0.12), g(0.0, 0, -0.12), 28, None),
    (45.8,  "outro",    (-0.45, -2.4, 1.35), (-0.5, -2.25, 1.35), (-0.25, 0.4, 1.0), (-0.25, 0.4, 1.0), 28, None),
]
BASE = {"hook", "walls", "hot", "overload", "match", "never", "reset", "call"}


def animate(st, t):
    ll, J = st["ll"], st["J"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name == "hook" and W["do"] <= t < W["do"] + 0.35:
        k = 1 - (t - W["do"]) / 0.35
        loc = loc + Vector((0.008 * math.sin(t * 90), 0, 0.006 * math.cos(t * 70))) * k
    if name == "spring" and W["snaps"] <= t < W["snaps"] + 0.35:
        k = 1 - (t - W["snaps"]) / 0.35
        loc = loc + Vector((0.01 * math.sin(t * 85), 0, 0.008 * math.cos(t * 75))) * k
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length

    # --- basement: hero breaker trips in the hook, stays tripped until the reset shot
    from ll import BS_HERO
    P, B = st["P"], st["B"]
    if name == "hook":
        ll.set_panel_breaker(P, BS_HERO, "trip", ease((t - W["do"]) / 0.08))
    elif name == "reset":
        if t < W["off"] - 0.1:
            ll.set_panel_breaker(P, BS_HERO, "trip")
        elif t < W["on"] - 0.1:
            u = ease((t - W["off"] + 0.1) / 0.15); ll.set_panel_breaker(P, BS_HERO, -32.0 * u)
        else:
            u = ease((t - W["on"] + 0.1) / 0.15); ll.set_panel_breaker(P, BS_HERO, -32.0 + 64.0 * u)
    elif name in BASE:
        ll.set_panel_breaker(P, BS_HERO, "trip")
    hot = name == "hot" and on(t, "hot", 0.1)
    lit = name == "walls" and on(t, "wires", 0.1)
    B["cable"].material_slots[0].material = ll.mat("amber_soft") if hot else (ll.mat("cyan_glow") if lit else ll._cache["bs_sheath"])
    heat_on = name == "overload"
    for H in B["heaters"]:
        for c in H["coils"]:
            c.material_slots[0].material = ll.mat("amber_glow") if heat_on else ll.mat("dark")
    B["strip_led"].hide_render = not (name == "overload")

    # --- giant breaker state per shot
    G = st["G"]
    kw = dict(t=t, cover=False, handle=-1.0, open_=0.0, bend=0.0, heat=0.0, tripbar=0.0, latch_glow=False,
              coil_glow=False, plunger=0.0, flow=1.0, surge=0.0, spark=0.0, glow=())
    if name == "lab":
        kw.update(cover=t < W["two"] - 0.05, flow=0.0 if t < W["two"] else ease((t - W["two"]) / 0.4))
    elif name == "bimetal":
        gl = []
        if on(t, "bimetal", 0.1) and t < W["metals"] - 0.1:
            gl = ["brass", "steel"]
        if on(t, "metals", 0.1):
            gl = ["brass"]
        if on(t, "bonded", 0.1):
            gl = ["brass", "steel"]
        kw.update(glow=tuple(gl))
    elif name == "bend":
        kw.update(heat=1.0 if on(t, "heat") else 0.0, bend=0.45 * ease((t - W["heat"] - 0.2) / 2.6))
    elif name == "curl":
        kw.update(heat=1.0, bend=0.45 + 0.55 * ease((t - 19.0) / (W["kicks"] - 19.0)),
                  tripbar=ease((t - W["kicks"]) / 0.15), latch_glow=on(t, "kicks", 0.0))
    elif name == "faster":
        b_ = ease((t - (W["faster"] - 0.2)) / 0.35)
        kw.update(heat=1.0 if on(t, "faster", 0.4) else 0.0, bend=b_, tripbar=ease((t - W["faster"] - 0.15) / 0.12),
                  latch_glow=t >= W["faster"] + 0.15)
    elif name == "magnet":
        kw.update(coil_glow=on(t, "electromagnet", 0.1))
    elif name == "surge":
        kw.update(surge=ease((t - W["surge"] + 0.1) / 0.3), coil_glow=on(t, "surge", 0.0),
                  plunger=ease((t - W["yanks"]) / 0.1), tripbar=ease((t - W["yanks"] - 0.05) / 0.1),
                  latch_glow=on(t, "yanks", -0.1))
    elif name == "spring":
        sn = ease((t - W["snaps"]) / 0.12)
        sp = max(0.0, 1 - (t - W["snaps"]) / 0.5) if t >= W["snaps"] else 0.0
        kw.update(open_=sn, handle=-1.0 + sn, spark=sp, glow=("spring",) if on(t, "spring", 0.1) and t < W["contacts"] else ())
    elif name == "hero":
        kw.update(glow=("brass", "coil") if on(t, "two2", 0.1) and t < W["cool"] - 0.3 else (),
                  coil_glow=on(t, "two2", 0.1) and t < W["cool"] - 0.3)
    ll.set_giant_breaker(G, **kw)

    # --- tags
    T = st["tags"]
    vis = {
        "click": name == "hook" and on(t, "do", 0.0),
        "walls": name == "walls" and on(t, "wires", 0.15),
        "current": name == "hot" and on(t, "current", 0.1),
        "hotwire": name == "hot" and on(t, "hot", 0.1) and t < W["fire"] - 0.1,
        "fire": name == "hot" and on(t, "fire", 0.1),
        "overload": name == "overload" and on(t, "overload", 0.0),
        "amp": name == "match" and on(t, "amp", 0.1),
        "gauge": name == "match" and on(t, "gauge", 0.1),
        "never": name == "never" and on(t, "never", 0.1),
        "off": name == "reset" and on(t, "off", 0.15) and t < W["on"] - 0.1,
        "on": name == "reset" and on(t, "on", 0.1),
        "again": name == "call" and on(t, "again", 0.2),
        "call": name == "call" and on(t, "electrician", 0.2),
        "two": name == "lab" and on(t, "two", 0.1),
        "bimetal": name == "bimetal" and on(t, "bimetal", 0.1) and t < W["metals"] - 0.1,
        "brass": name == "bimetal" and on(t, "metals", 0.1),
        "steel": name == "bimetal" and on(t, "bonded", 0.1),
        "more": name == "bend" and on(t, "more", 0.15),
        "less": name == "bend" and on(t, "other", 0.15),
        "latch": name == "curl" and on(t, "kicks", 0.0),
        "bigger": name == "faster" and on(t, "bigger", 0.1),
        "faster": name == "faster" and on(t, "faster", 0.1),
        "magnet": name == "magnet" and on(t, "electromagnet", 0.1),
        "short": name == "surge" and on(t, "short2", 0.1) and t < W["instantly"] - 0.1,
        "instant": name == "surge" and on(t, "instantly", 0.1),
        "spring": name == "spring" and on(t, "spring", 0.1) and t < W["contacts"] - 0.1,
        "open": name == "spring" and on(t, "contacts", 0.1),
        "cool": name == "hero" and on(t, "cool", 0.1),
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()

    # --- Rivet: basement bystander / lab presenter
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    if name in BASE:
        rloc = tuple(Vector(_b(*RIV_BS))); rz = {"never": -15, "call": -10}.get(name, -30)
    else:
        rloc = RIV_LAB; rz = 25
    pose = "stand"
    if name == "hook":
        pose = "duck" if on(t, "do", 0.0) else "peek"
    elif name == "never":
        pose = {"shoulder_R": (-85, -12, 0), "elbow_R": (-15, 0, 0), "shoulder_L": (-8, 12, 0), "head": (12, 0, 10)}
        extra["elbow_R"] = (0, 0, 14 * math.sin(t * 9))
    elif name == "call":
        pose = "shrug" if t < W["electrician"] - 0.2 else "thumbs"
    elif name in ("lab", "hero", "faster"):
        pose = "present"
    elif name == "outro":
        pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0); rz = 15
    ll.set_pose(J, pose, extra)
    ll.show(st["rivet"], name in ("hook", "never", "call", "lab", "faster", "hero", "outro"))
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
