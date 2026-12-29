"""018 What stops an escalator if something gets caught? Hook in a new two-level US mall atrium (up + down
escalators, Rivet riding up; a toy block jams the down escalator's lower comb and it stops); explanation in the
Latch Lab on a see-through escalator teaching model (step chain loop, sprockets, motor, drum brake with spring and
power-held magnet, controller wiring, comb / skirt / broken-chain / missing-step / overspeed switches); back in the
mall for the comb close-up, the red STOP button, the gentle stop of the down escalator, the clog at the side gap
and "stand in the middle, hold the handrail". No human: Rivet is the rider; the clog is an empty prop."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.63, 5.52, 7.31, 10.72, 14.57, 18.21, 22.50, 24.75, 28.75, 33.01, 37.44, 43.21, 45.31, 51.25]
W = {"caught": 1.84, "motor": 3.2, "loop": 3.98, "chains": 4.7, "wired": 5.66, "safety": 6.1, "comb": 8.1,
     "mesh": 8.78, "grooves": 9.42, "something": 10.76, "jams": 11.02, "plate": 12.14, "shifts": 12.32,
     "switch": 12.9, "cuts": 13.28, "power": 13.84, "side": 14.72, "gap": 15.78, "panels": 17.32, "broken": 18.82,
     "missing": 19.9, "running": 21.02, "fast": 21.64, "landings": 22.68, "red": 23.44, "stop": 23.62,
     "clever": 25.04, "brake": 26.56, "held": 26.94, "electricity": 27.74, "springs": 28.59, "shut": 29.48,
     "trips": 30.5, "power2": 31.14, "fails": 31.34, "clamps": 32.02, "codes": 32.94, "hard": 33.78, "down": 34.26,
     "stop2": 35.24, "tumble": 36.74, "falls": 39.0, "soft": 39.7, "clogs": 40.68, "pulled": 41.56, "gap2": 42.48,
     "stand": 43.24, "middle": 43.58, "hold": 44.04, "handrail": 44.44, "web": 45.32, "switches": 45.58,
     "spring": 46.4, "brake2": 46.98, "follow": 48.58}
V = 0.5                      # escalator speed (m/s), about 100 ft/min
RIV_LAB = (2.85, -0.35, 0.0)
POSE_POINT = {"shoulder_R": (-80, -30, 0), "elbow_R": (-10, 0, 0), "shoulder_L": (-8, 12, 0), "head": (0, 0, -20)}
POSE_RAIL = {"shoulder_L": (-10, 52, 0), "elbow_L": (-15, 0, 0), "shoulder_R": (-8, -12, 0), "head": (0, 0, 0)}
POSE_PRESS = {"shoulder_R": (-70, -10, 0), "elbow_R": (-20, 0, 0), "shoulder_L": (-8, 12, 0), "head": (14, 0, -10)}
T_JAM = 2.05                 # hook: block reaches the down escalator's lower comb
T_JAM_M = 11.05              # model: block jams the lower comb
T_CUT_M = 13.28              # model: power cut (steps decelerate)
T_STOP_D = 35.0              # gentle stop of the down escalator


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def m(a, c, d):
    from ll import ML_LOC
    return (ML_LOC[0] + a, ML_LOC[1] + c, ML_LOC[2] + d)


def k_(a, c, d):
    """Latch Lab escalator model: a along the model (world x from the model root), c depth, d height."""
    from ll import EM_LOC
    return (EM_LOC[0] + a, EM_LOC[1] + c, EM_LOC[2] + d)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.5, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.45)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights((0.0, 0.8, 1.1), 420)
    st["G"] = ll.build_escalator_model(F)
    ll.area("em_key", k_(1.6, -2.0, 2.6), k_(1.6, 0.0, 1.2), 2.0, 200, (1.0, 0.95, 0.88))
    ll.area("em_brake", k_(3.4, -1.0, 2.0), k_(3.2, 0.0, 1.5), 0.8, 60, (1.0, 0.95, 0.88))
    # --- mall
    st["M"] = ll.build_mall(F)
    ll.area("ml_key", m(-3.0, -5.0, 6.0), m(0.0, 3.0, 1.5), 4.0, 420, (1.0, 0.96, 0.9))
    ll.area("ml_fill", m(4.0, -3.0, 3.0), m(0.0, 2.0, 1.0), 3.0, 350, (0.85, 0.9, 1.0))
    ll.area("ml_top", m(0.0, 8.0, 8.8), m(0.0, 8.0, 0.0), 6.0, 380, (1.0, 0.98, 0.95))
    ll.area("ml_low", m(0.0, -1.0, 3.6), m(0.0, -1.0, 0.0), 3.0, 300, (1.0, 0.97, 0.92))
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=RIV_LAB, rot_z=0, font_path=F)
    # props: toy block for the hook jam, empty clog at the side gap
    dn = st["M"]["down"]["root"]
    st["block"] = ll.box("ml_block", (0.12, 0.1, 0.09), ll._flatmat("ml_block", "#2F7BD6", 0.45, coat=0.5), bevel=0.015, parent=dn)
    clog = st["clog"] = ll.empty("ml_clog", st["M"]["up"]["root"])
    cm = ll._flatmat("ml_clog", "#3FA66B", 0.55, coat=0.3)
    ll.ball("ml_clog_toe", 0.06, cm, scale=(1.0, 1.6, 0.75), parent=clog, loc=(0, 0.05, 0.045))
    ll.box("ml_clog_heel", (0.1, 0.12, 0.05), cm, bevel=0.02, parent=clog, loc=(0, -0.06, 0.03))
    ll.box("ml_clog_sole", (0.11, 0.28, 0.02), ll._flatmat("ml_clog_sole", "#E8E2D6", 0.7), bevel=0.008, parent=clog, loc=(0, 0.0, 0.01))
    st["gapglow"] = ll.box("ml_gapglow", (0.012, 3.0, 0.01), "amber_glow", parent=st["M"]["up"]["root"], loc=(0.507, 0.6, 0.02))

    tags = st["tags"] = {}

    def tag(key, body, size, mm, pos):
        tags[key] = ll.text("tag_" + key, body, size, mm, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # lab model (world positions)
    tag("motor", "MOTOR", 0.14, "amber_soft", k_(3.3, -0.45, 2.15))
    tag("chain", "STEP CHAIN", 0.15, "amber_soft", k_(1.6, -0.45, 0.62))
    tag("switches", "SAFETY SWITCHES", 0.2, "white_glow", k_(1.6, -0.5, 2.6))
    tag("shift", "PLATE SHIFTS", 0.05, "amber_soft", k_(0.05, -0.35, 1.08))
    tag("cut", "POWER CUT", 0.06, "white_glow", k_(0.05, -0.35, 0.98))
    tag("skirt", "SKIRT SWITCH", 0.06, "amber_soft", k_(1.45, -0.35, 1.55))
    tag("gap", "STEP-TO-SIDE GAP", 0.045, "white_glow", k_(1.45, -0.35, 1.45))
    tag("broken", "BROKEN CHAIN", 0.05, "amber_soft", k_(-0.15, -0.35, 0.62))
    tag("missing", "MISSING STEP", 0.05, "amber_soft", k_(0.25, -0.35, 0.5))
    tag("fast", "TOO FAST", 0.06, "amber_soft", k_(2.55, -0.35, 1.48))
    tag("brake", "BRAKE", 0.07, "amber_soft", k_(3.3, -0.45, 2.02))
    tag("held", "HELD OPEN BY POWER", 0.04, "white_glow", k_(3.3, -0.45, 1.93))
    tag("springs", "SPRING", 0.06, "amber_soft", k_(3.3, -0.45, 2.02))
    tag("off", "POWER OFF", 0.045, "white_glow", k_(3.3, -0.45, 1.93))
    tag("clamps", "CLAMPS ON", 0.06, "amber_soft", k_(3.3, -0.45, 1.3))
    tag("web", "A WEB OF SWITCHES", 0.19, "white_glow", k_(1.6, -0.5, 2.65))
    tag("one", "+ 1 SPRING-LOADED BRAKE", 0.15, "amber_soft", k_(1.6, -0.5, 2.4))
    # mall
    tag("comb", "COMB PLATE", 0.08, "amber_soft", m(0.8, 0.05, 0.42))
    tag("grooves", "TEETH IN THE GROOVES", 0.05, "white_glow", m(0.8, 0.05, 0.32))
    tag("button", "RED STOP BUTTON", 0.07, "amber_soft", m(1.5, -0.55, 1.1))
    tag("both", "TOP + BOTTOM", 0.06, "white_glow", m(1.5, -0.55, 0.99))
    tag("gentle", "GENTLE STOP", 0.22, "amber_soft", m(-0.8, 4.6, 4.75))
    tag("max", "MAX 3 FT/S² (0.9 M/S²)", 0.14, "white_glow", m(-0.8, 4.6, 4.42))
    tag("falls", "MOSTLY FALLS", 0.09, "white_glow", m(1.0, 3.3, 1.45))
    tag("soft", "SOFT SHOES", 0.09, "amber_soft", m(1.0, 3.3, 1.45))
    tag("sgap", "SIDE GAP", 0.08, "white_glow", m(1.0, 3.3, 1.34))
    tag("middle", "STAND IN THE MIDDLE", 0.2, "amber_soft", m(0.8, 7.5, 5.55))
    tag("rail", "HOLD THE HANDRAIL", 0.17, "white_glow", m(0.8, 7.5, 5.25))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens)
SHOTS = [
    (S[0],  "hook",     m(2.3, -3.2, 1.5), m(2.1, -2.9, 1.5), m(0.5, 3.2, 2.0), m(0.5, 3.4, 2.1), 24),
    (1.5,   "jam",      m(-0.35, -0.75, 0.42), m(-0.4, -0.7, 0.4), m(-0.62, 0.2, 0.06), m(-0.62, 0.2, 0.06), 34),
    (S[1],  "model",    k_(0.2, -3.3, 2.0), k_(0.4, -3.1, 1.95), k_(1.6, 0.0, 1.25), k_(1.7, 0.0, 1.25), 24),
    (S[2],  "wired",    k_(3.2, -3.1, 2.1), k_(3.0, -3.0, 2.05), k_(1.6, 0.0, 1.3), k_(1.6, 0.0, 1.3), 24),
    (S[3],  "comb",     m(0.35, -0.85, 0.35), m(0.4, -0.75, 0.33), m(0.8, 0.35, 0.08), m(0.8, 0.35, 0.08), 28),
    (S[4],  "mjam",     k_(0.25, -1.1, 1.2), k_(0.22, -1.0, 1.17), k_(-0.05, 0.0, 0.85), k_(-0.05, 0.0, 0.85), 30),
    (S[5],  "skirt",    k_(1.1, -1.2, 1.55), k_(1.15, -1.1, 1.52), k_(1.45, 0.0, 1.3), k_(1.45, 0.0, 1.3), 30),
    (S[6],  "chainsw",  k_(-0.4, -1.1, 0.6), k_(-0.35, -1.0, 0.6), k_(-0.15, 0.0, 0.45), k_(-0.15, 0.0, 0.45), 30),
    (19.75, "missing",  k_(0.0, -1.1, 0.62), k_(0.05, -1.0, 0.6), k_(0.25, 0.0, 0.5), k_(0.25, 0.0, 0.5), 30),
    (20.9,  "speed",    k_(2.45, -1.1, 1.85), k_(2.5, -1.0, 1.82), k_(2.75, 0.0, 1.62), k_(2.75, 0.0, 1.62), 30),
    (S[7],  "button",   m(0.35, -2.7, 1.25), m(0.4, -2.55, 1.22), m(1.55, -0.7, 0.65), m(1.55, -0.7, 0.65), 32),
    (S[8],  "clever",   (2.0, -2.9, 1.45), (2.2, -2.7, 1.45), (2.7, -0.3, 1.1), (2.7, -0.3, 1.1), 28),
    (26.2,  "brake",    k_(3.25, -1.25, 1.8), k_(3.3, -1.15, 1.77), k_(3.3, 0.0, 1.6), k_(3.3, 0.0, 1.6), 30),
    (S[9],  "springs",  k_(3.3, -1.15, 1.75), k_(3.3, -1.05, 1.73), k_(3.3, 0.0, 1.6), k_(3.3, 0.0, 1.6), 30),
    (S[10], "gentle",   m(-2.1, 1.6, 2.9), m(-2.0, 1.9, 2.95), m(-0.8, 4.8, 3.2), m(-0.8, 4.6, 3.1), 28),
    (S[11], "clog",     m(0.82, 1.2, 1.7), m(0.84, 2.6, 2.4), m(1.18, 2.6, 0.95), m(1.18, 4.2, 1.85), 30),
    (S[12], "middle",   m(0.8, 1.2, 2.2), m(0.8, 1.6, 2.4), m(0.8, 4.6, 2.9), m(0.8, 5.0, 3.1), 26),
    (S[13], "hero",     k_(0.2, -2.9, 1.95), k_(3.0, -2.9, 1.95), k_(1.4, 0.0, 1.3), k_(1.7, 0.0, 1.3), 22),
    (W["follow"], "outro", m(0.8, 13.5, 5.6), m(0.8, 13.2, 5.6), m(0.8, 9.6, 4.9), m(0.8, 9.6, 4.9), 26),
]
MALL = {"hook", "jam", "comb", "button", "gentle", "clog", "middle", "outro"}


def model_travel(t):
    """Teaching model runs DOWN (chain travel negative). Stops after the jam cut; restarts for later beats."""
    v = 0.35
    if t < T_CUT_M:
        return -v * t
    if t < S[5]:
        dt = min(t - T_CUT_M, v / 0.9)
        return -v * T_CUT_M - v * dt + 0.45 * dt * dt
    if t < 31.14:                                   # running again for skirt..brake beats
        return -v * t
    if t < S[11]:
        dt = min(t - 31.14, v / 0.6)
        return -v * 31.14 - v * dt + 0.3 * dt * dt
    return -v * t


def up_travel(t):
    return V * t


def down_travel(t):
    if t < S[1]:
        if t < T_JAM:
            return -V * t
        dt = min(t - T_JAM, 0.3)
        return -V * T_JAM - V * dt + 0.5 * (V / 0.3) * dt * dt
    if S[10] <= t < S[11]:
        if t < T_STOP_D:
            return -V * t
        dt = min(t - T_STOP_D, V / 0.9)
        return -V * T_STOP_D - V * dt + 0.45 * dt * dt
    return -V * t


def step_world(ll, E, k, s, dy=-0.2):
    st = E["steps"][k % len(E["steps"])]
    p, f, tng = E["loop"].at(s + k * E["pitch"])
    return E["root"].matrix_world @ Vector((0, p.y + dy, p.z)), p


def ride_step(E, y_at_t0, s0):
    """Index of the step whose nose is nearest local y at chain travel s0 on the top run."""
    best, bk = 1e9, 0
    for k in range(len(E["steps"])):
        p, f, tng = E["loop"].at(s0 + k * E["pitch"])
        if f < 0.01 and abs(p.y - y_at_t0) < best:
            best, bk = abs(p.y - y_at_t0), k
    return bk


def animate(st, t):
    ll, J, G, M = st["ll"], st["J"], st["G"], st["M"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name == "jam" and t > T_JAM:
        a = max(0.0, 1 - (t - T_JAM) / 0.4)
        loc = loc + Vector((0.006 * a * math.sin(t * 61), 0, 0.006 * a * math.cos(t * 47)))
    if name == "clog":                              # follow the clog up the incline
        up_ = M["up"]; kc = st.setdefault("clog_k", ride_step(up_, 1.3, V * S[11]))
        pc, f_, t_ = up_["loop"].at(up_travel(t) + kc * up_["pitch"])
        cw = up_["root"].matrix_world @ Vector((0.43, pc.y - 0.2, pc.z))
        loc = cw + Vector((-0.42, -1.15, 0.95)); tgt = cw + Vector((-0.12, 0.35, 0.12))
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = False

    # --- mall escalators (only when a mall shot is live, to save time in the lab)
    up, dn = M["up"], M["down"]
    su, sd = up_travel(t), down_travel(t)
    if name in MALL:
        ll.set_escalator(up, su)
        ll.set_escalator(dn, sd)
    # toy block on a down step until it jams at the comb
    blk = st["block"]
    blk.hide_render = name != "jam"
    if name == "jam":
        k = st.setdefault("blk_k", ride_step(dn, 1.25, -V * 1.5))
        p, f, tng = dn["loop"].at(sd + k * dn["pitch"])
        y = max(p.y - 0.2, 0.06)
        blk.location = (0.18, y, p.z + 0.045 if p.y - 0.2 > 0.06 else 0.05)
        blk.rotation_euler = (0, 0, math.radians(12))
        dn["comb_lo"].location = (0, dn["comb_lo_y"] - (0.02 if t > T_JAM else 0.0), 0.0)
    else:
        dn["comb_lo"].location = (0, dn["comb_lo_y"], 0.0)
    # clog riding up at the right-hand side gap
    clog = st["clog"]; ll.show(clog, name == "clog")
    st["gapglow"].hide_render = not (name == "clog" and on(t, "gap2", 0.1))
    if name == "clog":
        k = st.setdefault("clog_k", ride_step(up, 1.3, V * S[11]))
        p, f, tng = up["loop"].at(su + k * up["pitch"])
        pull = ease((t - W["pulled"] + 0.05) / 0.6) if on(t, "pulled", 0.05) else 0.0
        clog.location = (0.41 + 0.035 * pull, p.y - 0.2, p.z + 0.005)
        clog.rotation_euler = (0, math.radians(-8 * pull), math.radians(6 + 10 * pull))
        cw = clog.matrix_parent_inverse @ Vector((0, 0, 0))
        cw = up["root"].matrix_world @ Vector(clog.location)
        for kk, dz in (("falls", 0.45), ("soft", 0.45), ("sgap", 0.32)):
            st["tags"][kk].location = cw + Vector((-0.28, 0.25, dz))

    # --- lab model
    trip, hi, power, brake = (), (), True, 0.0
    jam, beam, cglow, magg = 0.0, False, False, None
    if name == "model":
        hi = ("motor",) if on(t, "motor", 0.1) and t < W["chains"] - 0.1 else ()
        cglow = on(t, "chains", 0.1) or (on(t, "loop", 0.1))
    elif name == "wired":
        hi = ("comb_lo", "comb_hi", "skirt", "chain", "missing", "speed") if on(t, "safety", 0.1) else ()
    elif name == "mjam":
        jam = ease((t - W["plate"] + 0.05) / 0.25) * 1.0 if on(t, "plate", 0.05) else 0.0
        trip = ("comb_lo",) if on(t, "switch", 0.05) else ()
        hi = ("comb_lo",) if on(t, "switch", 0.05) else ()
        power = not on(t, "cuts", 0.05)
        brake = ease((t - W["cuts"]) / 0.4) if not power else 0.0
    elif name == "skirt":
        hi = ("skirt",) if on(t, "side", 0.1) else ()
    elif name == "chainsw":
        hi = ("chain",) if on(t, "broken", 0.1) else ()
    elif name == "missing":
        hi = ("missing",) if on(t, "missing", 0.1) else (); beam = True
    elif name == "speed":
        hi = ("speed",) if on(t, "running", 0.1) else ()
    elif name in ("brake",):
        hi = ("magnet",)
    elif name == "springs":
        hi = ("spring",) if on(t, "springs", 0.1) and t < W["power2"] else ()
        power = not on(t, "power2", 0.05)
        brake = ease((t - W["fails"]) / 0.5) if not power else 0.0
    elif name == "hero":
        hi = ("comb_lo", "comb_hi", "skirt", "chain", "missing", "speed") if on(t, "web", 0.1) else ()
        if on(t, "spring", 0.1):
            hi = hi + ("spring",)
    if name not in MALL:
        ll.set_escalator_model(G, model_travel(t), power=power, brake=brake, hi=hi, tripped=trip, jam=jam,
                               missing_beam=beam, chain_glow=cglow, mag_glow=magg)

    # --- Rivet
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    vis_r = True
    if name in ("hook", "middle"):
        s0 = 0.0 if name == "hook" else V * S[12]
        key = "riv_k_" + name
        k = st.setdefault(key, ride_step(up, 2.4 if name == "hook" else 3.6, s0))
        w_, p = step_world(ll, up, k, su)
        rloc, rz = tuple(w_), 180
        pose = POSE_RAIL if name == "middle" and on(t, "hold", 0.1) else ("stand" if name == "middle" else POSE_RAIL)
    elif name == "gentle":
        k = st.setdefault("riv_k_dn", ride_step(dn, 6.0, -V * S[10]))
        w_, p = step_world(ll, dn, k, sd, dy=-0.2)
        rloc, rz, pose = tuple(w_), 0, {"shoulder_L": (-10, 52, 0), "elbow_L": (-15, 0, 0), "head": (6, 0, 0)}
        rloc = (rloc[0] - 0.0, rloc[1], rloc[2])
    elif name == "button":
        rloc, rz = m(2.2, -0.62, 0.0), -90
        pose = POSE_PRESS if on(t, "red", 0.1) else POSE_POINT
    elif name == "outro":
        rloc, rz, pose = m(0.8, 11.3, ll.ML_RISE), 180 + 180, "wave"
        rz = 0
        extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    elif name == "clog":
        k = st.setdefault("riv_k_clog", ride_step(up, 4.2, V * S[11]))
        w_, p = step_world(ll, up, k, su)
        rloc, rz, pose = tuple(w_), 180, POSE_RAIL
    elif name in MALL:
        rloc, rz, pose, vis_r = m(4.0, -4.0, 0), 0, "stand", False
    else:
        rloc, rz, pose = RIV_LAB, -20, "present"
        vis_r = name in ("model", "wired", "clever", "hero")
        if name == "clever":
            pose = "thumbs"
        elif name == "hero":
            pose = "thumbs" if on(t, "spring", 0.1) else "present"
    ll.set_pose(J, pose, extra)
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
    ll.show(st["rivet"], vis_r)

    # --- tags
    vis = {
        "motor": name == "model" and on(t, "motor", 0.1) and t < W["chains"] - 0.1,
        "chain": name == "model" and on(t, "chains", 0.1),
        "switches": name == "wired" and on(t, "safety", 0.1),
        "shift": name == "mjam" and on(t, "shifts", 0.1),
        "cut": name == "mjam" and on(t, "cuts", 0.1),
        "skirt": name == "skirt" and on(t, "side", 0.1),
        "gap": name == "skirt" and on(t, "gap", 0.1),
        "broken": name == "chainsw" and on(t, "broken", 0.1),
        "missing": name == "missing" and on(t, "missing", 0.1),
        "fast": name == "speed" and on(t, "running", 0.1),
        "brake": name == "brake" and on(t, "brake", 0.1),
        "held": name == "brake" and on(t, "held", 0.1),
        "springs": name == "springs" and on(t, "springs", 0.1) and t < W["power2"] - 0.05,
        "off": name == "springs" and on(t, "power2", 0.05),
        "clamps": name == "springs" and on(t, "clamps", 0.05),
        "web": name == "hero" and on(t, "web", 0.1),
        "one": name == "hero" and on(t, "spring", 0.1),
        "comb": name == "comb" and on(t, "comb", 0.1),
        "grooves": name == "comb" and on(t, "grooves", 0.1),
        "button": name == "button" and on(t, "red", 0.1),
        "both": name == "button" and on(t, "landings", 0.1),
        "gentle": name == "gentle" and on(t, "stop2", 0.1),
        "max": name == "gentle" and on(t, "hard", 0.1),
        "falls": name == "clog" and on(t, "falls", 0.1) and t < W["soft"] - 0.1,
        "soft": name == "clog" and on(t, "soft", 0.1),
        "sgap": name == "clog" and on(t, "gap2", 0.1),
        "middle": name == "middle" and on(t, "middle", 0.1),
        "rail": name == "middle" and on(t, "hold", 0.1),
    }
    for kk, o in st["tags"].items():
        o.hide_render = not vis.get(kk, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
