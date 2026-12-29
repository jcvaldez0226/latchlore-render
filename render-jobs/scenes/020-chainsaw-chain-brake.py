"""020 What stops a chainsaw when it kicks back? Hook in a backyard (new set: privacy fence, shed, firewood stack,
sawbuck + log): Rivet in a forestry helmet cuts a log, the saw kicks back toward his visor. Mechanism in the Latch Lab
on a giant chain-brake model (hand guard + inertia weight, latch, spring, steel band around the clutch drum, chain
loop to a bar stub). No human: Rivet is the operator. Generic saw, no brand."""
import os, math
import bpy
from mathutils import Vector, Matrix

S = [0.15, 3.74, 5.03, 9.70, 12.38, 16.27, 19.31, 22.81, 25.83, 29.71, 31.33, 34.97, 38.68, 42.34, 49.91]
W = {"kicked": 0.96, "flying": 2.32, "face": 2.96, "stops": 3.80, "full": 5.08, "race": 6.44, "45": 7.62,
     "kickback": 9.66, "top": 10.54, "corner": 10.76, "tip": 11.78, "catches": 12.92, "throws": 14.44, "back": 15.62,
     "faster": 16.42, "reacts": 18.12, "front": 19.38, "guard": 20.8, "brake": 22.04, "flips": 23.18, "wrist": 23.96,
     "knocks": 24.22, "misses": 26.28, "weight": 26.98, "keeps": 27.5, "trips": 28.6, "releases": 29.72,
     "spring": 30.48, "snaps": 31.38, "steel": 31.82, "band": 32.02, "drum": 33.24, "stops2": 35.26,
     "fraction": 35.94, "even": 37.22, "risk": 39.82, "keep": 40.54, "guard2": 42.44, "spring2": 43.9,
     "sudden": 45.38, "follow": 47.26}
RV = (-0.34, 0.36)                 # Rivet's feet in the backyard (local), facing +X (turned 12 deg toward camera)
RV_ROT = 78.0
SAW0 = (0.04, 0.14, 0.98)           # rear-handle grip (local) with the bar in the cut
V_SAW = 6.0                        # visual chain travel speed (m/s) on the real saw (motion reads; true 45 mph blurs)
V_GB = 2.2                         # chain travel speed on the giant model


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def y_(x, y, z):
    from ll import BY_LOC
    return (BY_LOC[0] + x, BY_LOC[1] + y, BY_LOC[2] + z)


def g_(x, y, z):
    from ll import GB_LOC
    return (GB_LOC[0] + x, GB_LOC[1] + y, GB_LOC[2] + z)


def travel(t, t_stop=None, v=V_SAW, decel=0.12):
    """Chain travel at constant speed, stopping over `decel` s after t_stop."""
    if t_stop is None or t <= t_stop:
        return v * t
    d = min(t - t_stop, decel)
    return v * t_stop + v * (d - d * d / (2 * decel))


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=1.0, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "sunrise", 1.0)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights((0.3, 0.8, 1.2), 380)
    st["G"] = ll.build_giant_chain_brake(F)
    st["B"] = ll.build_backyard(F)
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=y_(RV[0], RV[1], 0), rot_z=90, font_path=F)
    st["visor"] = ll.build_ppe_helmet(st["J"])
    st["C"] = ll.build_chainsaw("saw", None, (0, 0, 0), F)
    st["chips"] = [ll.box("chip%d" % k, (0.012, 0.008, 0.004), ll._flatmat("by_endgrain", "#D7B98C", 0.8)) for k in range(16)]
    tags = st["tags"] = {}

    def tag(key, body, size, mm, pos):
        tags[key] = ll.text("tag_" + key, body, size, mm, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # backyard
    tag("mph", "45 MPH", 0.07, "amber_soft", y_(0.55, -0.2, 1.13))
    tag("mph_m", "(72 KM/H)", 0.045, "white_glow", y_(0.55, -0.2, 1.06))
    tag("zone", "KICKBACK ZONE", 0.03, "amber_soft", y_(0.78, -0.12, 1.06))
    tag("fast", "TOO FAST TO REACT", 0.1, "amber_soft", y_(0.2, -0.3, 1.95))
    tag("hguard", "HAND GUARD", 0.05, "amber_soft", y_(0.1, -0.1, 1.45))
    tag("stopped", "STOPPED", 0.1, "amber_soft", y_(0.12, -0.25, 1.92))
    tag("frac", "IN A FRACTION OF A SECOND", 0.05, "white_glow", y_(0.12, -0.25, 1.82))
    tag("throttle", "EVEN AT FULL THROTTLE", 0.055, "amber_soft", y_(0.12, -0.25, 1.72))
    tag("risk", "STILL NOT RISK-FREE", 0.08, "white_glow", y_(0.4, -0.3, 1.55))
    tag("keep", "KEEP THE TIP OUT", 0.1, "amber_soft", y_(0.4, -0.3, 1.42))
    # lab
    tag("gguard", "HAND GUARD", 0.11, "amber_soft", g_(-0.62, -0.35, 1.18))
    tag("brake", "CHAIN BRAKE", 0.17, "amber_soft", g_(0.45, -0.4, 0.82))
    tag("weight", "INERTIA WEIGHT", 0.12, "amber_soft", g_(-0.45, -0.45, -0.08))
    tag("spring", "SPRING", 0.1, "amber_soft", g_(-0.68, -0.35, 0.3))
    tag("band", "STEEL BAND", 0.09, "amber_soft", g_(0.0, -0.4, -0.5))
    tag("drum", "CLUTCH DRUM", 0.08, "white_glow", g_(0.05, -0.4, 0.05))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens)
SHOTS = [
    (S[0],  "hook",     y_(0.15, -2.3, 1.35), y_(0.1, -2.15, 1.38), y_(0.15, 0.2, 1.05), y_(0.1, 0.2, 1.15), 30),
    (2.0,   "hookcu",   y_(0.15, -0.95, 1.55), y_(0.12, -0.9, 1.6), y_(-0.15, 0.25, 1.45), y_(-0.15, 0.25, 1.5), 28),
    (S[1],  "what",     (-1.6, -2.6, 1.6), (-1.45, -2.45, 1.6), g_(-0.6, 0.0, -0.25), g_(-0.6, 0.0, -0.2), 26),
    (S[2],  "speed",    y_(0.3, -0.62, 1.32), y_(0.52, -0.58, 1.28), y_(0.42, 0.04, 0.93), y_(0.62, 0.04, 0.9), 30),
    (S[3],  "zone",     y_(0.9, -0.42, 1.2), y_(0.88, -0.38, 1.18), y_(0.74, 0.04, 0.89), y_(0.74, 0.04, 0.89), 36),
    (S[4],  "catch",    y_(0.35, -1.7, 1.3), y_(0.3, -1.6, 1.32), y_(0.3, 0.2, 1.05), y_(0.25, 0.2, 1.15), 30),
    (S[5],  "react",    y_(0.6, -2.0, 1.45), y_(0.5, -1.85, 1.45), y_(0.0, 0.2, 1.25), y_(0.0, 0.2, 1.3), 28),
    (S[6],  "gguard",   g_(-0.9, -2.1, 0.9), g_(-0.85, -1.95, 0.85), g_(-0.35, 0.0, 0.45), g_(-0.35, 0.0, 0.45), 28),
    (21.6,  "gbrake",   g_(0.2, -2.9, 0.6), g_(0.15, -2.75, 0.6), g_(0.25, 0.0, 0.15), g_(0.25, 0.0, 0.15), 26),
    (S[7],  "wrist",    y_(0.2, -1.05, 1.7), y_(0.2, -1.0, 1.72), y_(0.1, 0.18, 1.2), y_(0.08, 0.18, 1.3), 28),
    (S[8],  "inertia",  g_(-0.7, -2.6, 0.5), g_(-0.75, -2.45, 0.5), g_(-0.45, 0.0, 0.25), g_(-0.45, 0.0, 0.25), 26),
    (S[9],  "spring",   g_(-0.45, -1.55, 0.7), g_(-0.5, -1.45, 0.68), g_(-0.6, 0.0, 0.5), g_(-0.6, 0.0, 0.5), 30),
    (S[10], "band",     g_(0.15, -1.75, 0.05), g_(0.1, -1.65, 0.05), g_(0.0, 0.0, 0.0), g_(0.0, 0.0, 0.0), 28),
    (S[11], "stop",     y_(0.3, -1.25, 1.55), y_(0.28, -1.15, 1.55), y_(0.05, 0.15, 1.45), y_(0.05, 0.15, 1.5), 28),
    (S[12], "risk",     y_(0.4, -1.9, 1.3), y_(0.3, -1.75, 1.3), y_(0.3, 0.2, 1.0), y_(0.3, 0.2, 1.05), 30),
    (S[13], "hero",     (-1.2, -3.6, 1.7), (-0.9, -3.75, 1.65), g_(-0.4, 0.0, -0.3), g_(-0.4, 0.0, -0.25), 24),
    (46.9,  "outro",    y_(-0.4, -2.6, 1.3), y_(-0.45, -2.45, 1.3), y_(-0.55, 0.2, 0.95), y_(-0.55, 0.2, 0.95), 28),
]
YARD = {"hook", "hookcu", "speed", "zone", "catch", "react", "wrist", "stop", "risk", "outro"}
HOLD = {"shoulder_L": (-42, 0, 8), "elbow_L": (-38, 0, 0), "shoulder_R": (-62, 0, 18), "elbow_R": (-48, 0, 0), "head": (14, 0, 0)}


def holding(**kw):
    p = dict(HOLD); p.update(kw); return p


def arm_ik(J, side, target):
    """Two-bone arm IK: rotate shoulder (X pitch + Z swing) and elbow (X) so the palm reaches `target` (world)."""
    sh = J["shoulder_" + side]
    bpy.context.view_layer.update()
    pm = sh.parent.matrix_world
    d = pm.inverted() @ Vector(target) - sh.location
    h = math.hypot(d.x, d.y); phi = math.atan2(d.x, -d.y)
    L1, L2 = 0.31, 0.345
    D = min(max((d.x * d.x + d.y * d.y + d.z * d.z) ** 0.5, 0.12), L1 + L2 - 1e-4)
    ce = (L1 * L1 + L2 * L2 - D * D) / (2 * L1 * L2)
    bend = math.pi - math.acos(max(-1.0, min(1.0, ce)))
    alpha = math.atan2(h, -d.z)
    beta = math.atan2(L2 * math.sin(bend), L1 + L2 * math.cos(bend))
    sh.rotation_euler = (-(alpha - beta), 0, phi)
    J["elbow_" + side].rotation_euler = (-bend, 0, 0)
    J["wrist_" + side].rotation_euler = (math.radians(-20), 0, 0)


def saw_pose(name, t, k):
    """World location + pitch (deg, + = nose down) of the saw grip."""
    x, y, z = SAW0
    if name == "catch":
        x, z = -0.18, 1.01
    return y_(x - 0.12 * k, y, z + 0.22 * k), 8.0 - 66.0 * k


def kick_amount(name, t):
    """0 = saw level in the cut .. 1 = kicked back (bar up toward the visor)."""
    if name == "hook":
        return ease((t - W["kicked"] + 0.05) / 0.35)
    if name == "hookcu":
        return 1.0
    if name == "catch":
        return ease((t - W["throws"] + 0.05) / 0.4)
    if name in ("react", "stop"):
        return 1.0
    if name == "wrist":
        return ease((t - W["flips"] + 0.05) / 0.5)
    return 0.0


def animate(st, t):
    ll, J, G, C, B = st["ll"], st["J"], st["G"], st["C"], st["B"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = False

    # ---------------- Rivet + saw
    extra = {"head": (1.5 * math.sin(t * 2.0), 0, 0)}
    k = kick_amount(name, t)
    yard = name in YARD
    if yard:
        st["rivet"].location = y_(RV[0], RV[1], 0); st["rivet"].rotation_euler = (0, 0, math.radians(RV_ROT))
        sr = C["root"]
        if name == "outro":
            ll.set_pose(J, "wave", {"elbow_R": (0, 18 * math.sin(t * 7), 0)})
            sr.location = y_(-1.15, -0.2, 0.535); sr.rotation_euler = (0, 0, math.radians(20))
        else:
            ll.set_pose(J, {"chest": (-10 * k, 0, 0), "head": (14 - 36 * k, 0, 0)}, extra)
            p, pitch = saw_pose(name, t, k)
            sr.location = p; sr.rotation_euler = (0, math.radians(pitch), 0)
            bpy.context.view_layer.update()
            M = sr.matrix_world
            arm_ik(J, "L", M @ Vector((0.0, 0.0, -0.01)))
            fh = M @ Vector((0.29, 0.0, 0.18))
            if name == "wrist" and on(t, "knocks", 0.25):      # wrist rolls forward into the guard
                fh = M @ Vector((0.33 + 0.03 * ease((t - W["knocks"] + 0.25) / 0.25), 0.0, 0.2))
            arm_ik(J, "R", fh)
        ll.show(st["rivet"], True)
        ll.show(sr, True)
    else:
        st["rivet"].location = (-1.35, 0.45, 0.0) if name != "hero" else (-1.25, 0.25, 0.0)
        st["rivet"].rotation_euler = (0, 0, math.radians(20))
        lp = "present"
        if name == "what":
            lp = "shrug"
        elif name == "hero":
            lp = "thumbs" if on(t, "guard2", 0.0) else "present"
        ll.set_pose(J, lp, extra)
        ll.show(st["rivet"], name in ("what", "hero", "gguard"))
        ll.show(C["root"], False)
    # chain + guard on the real saw
    t_stop = None; guard = 0.0; zone = False; hi_g = False
    if name in ("hook", "hookcu", "what", "outro"):
        t_stop = None if name in ("hook", "hookcu") else -1.0
    if name == "stop":
        t_stop = W["stops2"] - 0.05
        guard = ease((t - W["stops2"] + 0.12) / 0.08)
    if name == "wrist":
        guard = ease((t - W["knocks"] + 0.03) / 0.1); hi_g = on(t, "knocks", 0.05) or True
        t_stop = W["knocks"] + 0.05
    if name == "zone":
        zone = on(t, "top", 0.1)
    if name == "catch":
        zone = True
    if name == "risk":
        zone = on(t, "keep", 0.1)
    if name == "react":
        t_stop = None
    s = travel(t, t_stop) if (t_stop is None or t_stop >= 0) else 0.0
    ll.set_chainsaw(C, s=s, guard=guard, zone=zone, hi_guard=hi_g)
    # wood chips from the cut while the bar is in the log
    cutting = yard and name in ("hook", "speed", "risk", "catch") and k < 0.1
    bpy.context.view_layer.update()
    for n_, ch in enumerate(st["chips"]):
        ch.hide_render = not cutting
        if cutting:
            u = ((t * 2.3 + n_ / len(st["chips"])) % 1.0)
            p0 = Vector(y_(BY_LOG_X(), 0.0, 0.0))
            base = Vector(y_(0.62, -0.1, 0.8 + 0.13))
            ch.location = base + Vector((-0.5 * u - 0.05 * (n_ % 3), -0.06 * (n_ % 4) - 0.1 * u, 0.25 * u - 0.9 * u * u + 0.02 * (n_ % 2)))
            ch.rotation_euler = (n_ + 7 * u, 3 * u, n_ * 0.7)

    # ---------------- giant brake
    gb = dict(spin_s=V_GB * t, guard=0.0, latch=0.0, spring=0.0, band=0.0, pitch=0.0, hi=())
    stop_t = W["snaps"] + 0.1
    if name in ("gguard", "gbrake"):
        gb["hi"] = ("guard",) if name == "gguard" and on(t, "guard", 0.1) else (("band", "spring") if on(t, "brake", 0.1) else ())
    elif name == "inertia":
        gb["pitch"] = -16 * ease((t - W["misses"] + 0.1) / 0.45)
        gb["guard"] = ease((t - W["trips"] + 0.05) / 0.15)
        gb["hi"] = ("weight",) if on(t, "weight", 0.1) else ()
        if on(t, "trips", 0.05):
            gb["hi"] = ("weight", "guard")
    elif name == "spring":
        gb.update(guard=1.0, latch=ease((t - W["releases"]) / 0.1), spring=ease((t - W["releases"] - 0.02) / 0.12) * 0.55)
        gb["hi"] = ("spring",) if on(t, "releases", 0.05) else ()
    elif name == "band":
        sn = ease((t - W["snaps"] + 0.02) / 0.1)
        gb.update(guard=1.0, latch=1.0, spring=0.55 + 0.45 * sn, band=sn)
        gb["spin_s"] = travel(t, stop_t, V_GB, decel=0.25)
        gb["hi"] = ("band",) if on(t, "steel", 0.1) else ()
        if on(t, "drum", 0.1):
            gb["hi"] = ("band", "drum")
    elif name == "hero":
        gb.update(guard=1.0, latch=1.0, spring=1.0, band=1.0, spin_s=travel(stop_t + 0.25, stop_t, V_GB, 0.25))
        gb["hi"] = ("guard",) if on(t, "guard2", 0.05) else ()
        if on(t, "spring2", 0.05):
            gb["hi"] = ("spring",)
        if on(t, "sudden", 0.05):
            gb["hi"] = ("band", "drum")
    ll.set_giant_chain_brake(G, **gb)

    # ---------------- tags
    T = st["tags"]
    vis = {
        "mph": name == "speed" and on(t, "45", 0.1), "mph_m": name == "speed" and on(t, "45", 0.1),
        "zone": name == "zone" and on(t, "top", 0.1),
        "fast": name == "react" and on(t, "faster", 0.1),
        "hguard": name == "wrist" and on(t, "knocks", 0.1),
        "stopped": name == "stop" and on(t, "stops2", 0.05),
        "frac": name == "stop" and on(t, "fraction", 0.1),
        "throttle": name == "stop" and on(t, "even", 0.1),
        "risk": name == "risk" and on(t, "risk", 0.1),
        "keep": name == "risk" and on(t, "keep", 0.1),
        "gguard": name == "gguard" and on(t, "guard", 0.1),
        "brake": name == "gbrake" and on(t, "brake", 0.1),
        "weight": name == "inertia" and on(t, "weight", 0.1),
        "spring": name == "spring" and on(t, "spring", 0.1),
        "band": name == "band" and on(t, "steel", 0.1),
        "drum": name == "band" and on(t, "drum", 0.1),
    }
    for kk, o in T.items():
        o.hide_render = not vis.get(kk, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()


def BY_LOG_X():
    return 0.62
