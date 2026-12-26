"""004 What if an elevator cable snaps? Open-front hoistway, car with Rivet, governor at the top, safeties on the rails."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.53, 4.32, 10.60, 12.71, 18.00, 20.20, 26.35, 28.58, 31.55, 35.40, 39.38, 43.09, 45.65, 46.8]
W = {"snapped": 1.6, "fall": 11.66, "swing": 24.18, "latch": 25.44, "switch": 26.34, "brake": 27.4, "grabs": 28.72,
     "yanks": 33.24, "wedges": 35.38, "jam": 36.62, "stop": 40.58}
TOP, Z0 = 22.0, 12.0
A = 0.0172                              # slow-motion fall


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def drop(t):
    """Car drop below Z0 (m)."""
    if t < W["fall"]:
        return 0.0
    tw = W["wedges"]
    if t < tw:
        return 0.5 * A * (t - W["fall"]) ** 2
    d0 = 0.5 * A * (tw - W["fall"]) ** 2; v0 = A * (tw - W["fall"]); T = W["stop"] - tw
    x = min(t - tw, T)
    return d0 + v0 * x - 0.5 * (v0 / T) * x * x


def build(ll, sc, ctx):
    hdr = os.path.join(ctx["assets"], "lab.hdr")
    ll.world_hdri(sc, strength=0.35, path=hdr) if os.path.exists(hdr) else ll.world_hdri(sc, "interior", 0.2)
    st = {"ll": ll, "sc": sc}
    st["shaft"], st["G"] = ll.build_elevator_shaft(TOP, ctx["font"])
    st["car"], st["C"] = ll.build_elevator_car(ctx["font"])
    st["car"].location = (0, 0, Z0)
    st["rivet"], st["J"] = ll.build_rivet("stand", font_path=ctx["font"])
    st["rivet"].parent = st["car"]; st["rivet"].location = (0, 0.15, 0.02)
    st["ropes"], st["stubs"] = [], []
    for x in (-0.15, -0.05, 0.05, 0.15):
        r = ll.cyl("hoist_rope", 0.012, 1.0, "steel", segs=10, origin="top", loc=(x, 0, TOP - 0.3))
        st["ropes"].append(r)
        s = ll.cyl("rope_stub", 0.012, 0.5, "steel", segs=10, parent=st["car"], loc=(x, 0, 2.82 + 0.25))
        st["stubs"].append(s)
    G = st["G"]; gx = G["GX"] - G["GR"]
    ll.cyl("gov_rope_a", 0.008, G["GZ"] - 0.6, "dark", segs=8, loc=(gx, -0.05, (G["GZ"] + 0.6) / 2))
    ll.cyl("gov_rope_b", 0.008, G["GZ"] - 0.6, "dark", segs=8, loc=(G["GX"] + G["GR"], -0.05, (G["GZ"] + 0.6) / 2))
    st["beads"] = [(ll.cyl("bead", 0.016, 0.06, "amber_glow", segs=10, loc=(gx, -0.05, 1)), 1) for _ in range(20)] + \
                  [(ll.cyl("bead", 0.016, 0.06, "amber_glow", segs=10, loc=(G["GX"] + G["GR"], -0.05, 1)), -1) for _ in range(20)]
    ll.area("gov_light", (0.3, -1.5, TOP + 0.3), (G["GX"], 0, G["GZ"]), 1.4, 220, (1, 0.93, 0.85))
    ll.area("pit_light", (0.5, -1.5, 1.5), (0, 0, 0.5), 1.0, 40, (0.75, 0.85, 1))
    st["car_key"] = ll.area("car_key", (-0.9, -2.4, Z0 + 2.6), (0, 0, Z0 + 1.0), 1.2, 110, (1, 0.94, 0.86))
    st["car_rim"] = ll.area("car_rim", (1.5, -1.4, Z0 + 3.4), (0.5, 0, Z0 + 2.4), 0.8, 60, (1, 0.72, 0.35))
    st["car_low"] = ll.area("car_low", (1.6, -1.4, Z0 - 0.2), (0.95, 0, Z0 - 0.35), 0.6, 45, (1, 0.9, 0.8))
    st["rope_fill"] = ll.area("rope_fill", (0.2, -2.2, Z0 + 4), (1.1, 0, Z0 + 4), 1.5, 120, (0.85, 0.9, 1))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, frame, cam0, cam1, target0, target1, lens, fstop)   frame "car" = offsets from the car platform
SHOTS = [
    (S[0],  "car_in", "car",   (0.15, -2.5, 1.45), (0.1, -2.2, 1.4), (0, 0.2, 1.05), (0, 0.2, 1.05), 35, 3.2),
    (1.2,   "snap",   "car",   (0.9, -1.2, 3.5), (0.85, -1.1, 3.6), (0, 0, 3.2), (0, 0, 3.6), 30, None),
    (S[1],  "shrug",  "car",   (0.15, -2.5, 1.45), (0.1, -2.25, 1.42), (0, 0.2, 1.05), (0, 0.2, 1.05), 35, 3.2),
    (S[2],  "ropes",  "car",   (0.6, -0.9, 3.0), (0.4, -0.8, 3.0), (0, 0, 5.5), (0, 0, 7.5), 24, None),
    (7.5,   "sheave", "world", (1.0, -2.4, TOP - 1.6), (0.8, -2.2, TOP - 1.3), (0, 0, TOP - 0.9), (0, 0, TOP - 0.7), 32, None),
    (S[3],  "fall",   "world", (0.4, -6.5, Z0 + 1.5), (0.3, -6.0, Z0 + 0.5), (0, 0, Z0 + 1.0), (0, 0, Z0 - 0.5), 28, None),
    (S[4],  "govrope", "world", (0.6, -2.6, Z0 + 2.2), (0.7, -2.6, TOP - 2.0), (1.1, 0, Z0 + 2.6), (1.3, 0, TOP - 0.6), 32, None),
    (S[5],  "fly",    "world", (1.25, -0.75, TOP - 0.55), (1.3, -0.7, TOP - 0.58), (1.4, -0.05, TOP - 0.6), (1.4, -0.05, TOP - 0.6), 40, 2.8),
    (22.0,  "fly2",   "world", (1.72, -0.8, TOP - 0.4), (1.68, -0.75, TOP - 0.45), (1.4, -0.05, TOP - 0.6), (1.4, -0.05, TOP - 0.6), 45, 2.8),
    (S[7],  "switch", "world", (1.2, -1.3, TOP - 0.3), (1.0, -1.3, TOP - 0.25), (0.75, 0.1, TOP - 0.05), (0.75, 0.1, TOP - 0.05), 26, 4.0),
    (S[8],  "jaw",    "world", (0.85, -0.55, TOP - 1.0), (0.88, -0.5, TOP - 1.02), (1.1, 0, TOP - 1.15), (1.1, 0, TOP - 1.15), 45, 2.8),
    (S[9],  "lever",  "car",   (1.55, -1.1, 3.1), (1.5, -1.0, 3.0), (1.1, 0, 2.65), (1.1, 0, 2.65), 38, 2.8),
    (S[10], "wedge",  "car",   (1.6, -0.75, -0.2), (1.55, -0.7, -0.25), (0.95, 0, -0.42), (0.95, 0, -0.4), 40, 2.8),
    (S[11], "stopped", "car",  (0.3, -4.2, 1.6), (0.25, -3.8, 1.5), (0, 0.2, 1.1), (0, 0.2, 1.1), 30, None),
    (S[12], "hero",   "world", (1.1, -1.0, TOP - 0.4), (1.6, -0.9, TOP - 0.5), (1.4, -0.05, TOP - 0.6), (1.4, -0.05, TOP - 0.6), 35, 2.8),
    (S[13], "outro",  "car",   (0.15, -2.5, 1.45), (0.1, -2.3, 1.42), (0, 0.2, 1.1), (0, 0.2, 1.1), 35, 3.2),
]


def animate(st, t):
    ll, J, C, G = st["ll"], st["J"], st["C"], st["G"]
    d = drop(t); zc = Z0 - d
    st["car"].location = (0, 0, zc)
    st["car_key"].location.z = zc + 2.6; st["car_rim"].location.z = zc + 3.4; st["car_low"].location.z = zc - 0.2
    st["rope_fill"].location.z = max(zc + 3.0, min(TOP - 2.0, zc + 3.0 + (TOP - zc - 5.0) * ease((t - S[4]) / (S[5] - S[4]))))
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, frame, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    u = (t - start) / max(end - start, 1e-6); e = ease(u)
    off = Vector((0, 0, zc)) if frame == "car" else Vector((0, 0, 0))
    loc = Vector(c0).lerp(Vector(c1), e) + off; tgt = Vector(g0).lerp(Vector(g1), e) + off
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length
    # hoist ropes: intact, or snapped (in the hook flash and from 'fall' on)
    snapped = (W["snapped"] <= t < S[1]) or t >= W["fall"]
    ts = W["snapped"] if t < S[1] else W["fall"]
    for k, (r, s) in enumerate(zip(st["ropes"], st["stubs"])):
        full = (TOP - 0.3) - (zc + 2.82)
        if not snapped:
            r.scale = (1, 1, full); r.rotation_euler = (0, 0, 0); s.hide_render = True
        else:
            k2 = ease((t - ts) / 0.5)
            r.scale = (1, 1, full * (1 - k2) + 1.4 * k2)
            r.rotation_euler = (0, math.radians((k - 1.5) * 6 * k2 * math.sin(t * 3 + k)), 0)
            s.hide_render = False; s.rotation_euler = (math.radians(20 * (k - 1.5)), math.radians(15 * (k % 2 - 0.5)), 0)
    # governor: speed follows the falling car until the latch grabs the rope
    dg = drop(min(t, W["grabs"]))
    ang = dg * 22.0
    G_spin = next(o for o in st["shaft"].children if o.name.startswith("gov_spin"))
    G_spin.rotation_euler = (0, ang, 0)
    out = 38 * ease((t - (W["swing"] - 1.2)) / 1.2) if t < W["grabs"] + 0.5 else 38
    for piv, sx in G["fly"]:
        piv.rotation_euler = (0, math.radians(-sx * out), 0)
    for j, sy in G["jaws"]:
        j.location.y = sy * (0.09 - 0.045 * ease((t - W["grabs"]) / 0.25))
    on = t >= W["switch"]
    G["switch_on"].hide_render = not on; G["switch_off"].hide_render = on
    for b, sx in G["brake_arms"]:
        b.location.x = sx * (0.42 - 0.07 * ease((t - W["brake"]) / 0.3))
    s_rope = dg * 22.0 * G["GR"]
    span = G["GZ"] - 0.6
    for k, (b, sgn) in enumerate(st["beads"]):
        z = 0.6 + ((k % 20) * span / 20 - sgn * s_rope) % span
        b.location.z = z
    # safety lever: rope held, car keeps dropping -> lever lifts
    rel = max(0.0, d - drop(W["grabs"]))
    C["lever"].rotation_euler = (0, -math.radians(min(38.0, rel * 60.0)), 0)
    wk = ease((t - W["wedges"]) / (W["jam"] - W["wedges"]))
    for w, sx, sy in C["wedges"]:
        w.location = (sx * 0.95, sy * (0.045 - 0.019 * wk), -0.48 + 0.12 * wk)
    # Rivet
    pose = "stand"
    if name == "shrug":
        pose = "shrug"
    elif W["fall"] <= t < W["stop"] and name in ("fall", "stopped"):
        pose = "duck"
    elif name == "stopped" and t >= W["stop"]:
        pose = "thumbs"
    elif name == "outro":
        pose = "wave"
    elif name == "car_in" and t > W["snapped"] - 0.4:
        pose = "duck"
    extra = {"head": (2 * math.sin(t * 2.2), 0, 0)}
    if name == "outro":
        extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    ll.set_pose(J, pose, extra)
