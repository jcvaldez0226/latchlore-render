"""021 What does ABS actually do when you slam the brakes? Hook on a new set (winter road: icy two-lane rural road,
snow banks, pines, BRIDGE ICES sign, stalled sedan with hazards and cones). Rivet drives a generic sedan (interior +
shell on one rig). Mechanism in the Latch Lab on a giant ABS model (rotor, tone ring + wheel speed sensor, caliper,
brake line, modulator with valve plunger, computer box, PRESSURE column, CAR/WHEEL speed bars). No human, no brand."""
import os, math
import bpy
from mathutils import Vector, Matrix

S = [0.15, 4.476, 5.835, 9.645, 12.066, 15.301, 19.215, 23.794, 26.828, 30.624, 33.34, 34.767, 38.056, 42.991, 49.45]
W = {"slam": 0.2, "icy": 1.28, "pedal": 2.42, "buzzing": 3.02, "break": 5.02, "no": 5.84, "abs": 7.18, "steering": 8.5,
     "lock": 10.96, "wheels": 11.34, "locked": 12.08, "skids": 12.88, "cant": 14.2, "sensor": 16.46, "toothed": 17.48,
     "slows": 19.7, "car": 21.14, "computer": 21.74, "lock2": 23.06, "valves": 23.96, "drop": 24.10, "pressure": 24.64,
     "grips": 27.1, "spins": 27.68, "comes": 29.24, "back": 29.88, "15": 31.76, "buzz": 33.6, "pump": 35.02,
     "press": 36.5, "hold": 36.94, "steer": 37.32, "gravel": 38.34, "snow": 39.6, "longer": 42.1, "control": 43.32,
     "press2": 44.72, "steer2": 45.2, "follow": 46.78}
TIRE_R = 0.33
CAR_Z = 0.36                       # interior root height above the road
SEAT = (0.0, 0.1, CAR_Z - 0.325)   # Rivet root in the car rig (car-rig local)
PEDAL = (0.13, -0.58, 0.0)         # brake pedal (interior local)
PULSE_HZ = 4.0                     # visual ABS cycling rate (real systems: up to ~15 Hz; slowed so the eye can follow)


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def r_(x, y, z):
    from ll import WR_LOC
    return (WR_LOC[0] + x, WR_LOC[1] + y, WR_LOC[2] + z)


def g_(x, y, z):
    from ll import AB_LOC
    return (AB_LOC[0] + x, AB_LOC[1] + y, AB_LOC[2] + z)


def brake_run(t, t0, v0, a, t_brake):
    """Distance travelled since t0 at v0, decelerating at a from t_brake. Returns (dist, speed)."""
    if t <= t_brake:
        return v0 * (t - t0), v0
    d0 = v0 * (t_brake - t0); dt = t - t_brake; ts = v0 / a
    if dt >= ts:
        return d0 + v0 * ts / 2, 0.0
    return d0 + v0 * dt - a * dt * dt / 2, v0 - a * dt


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.9, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "sunrise", 0.9)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights((0.0, 0.8, 1.0), 380)
    st["G"] = ll.build_giant_abs(F)
    st["R"] = ll.build_winter_road(F)
    # car rig: interior + shell + driver Rivet + brake pedal
    car = st["car"] = ll.empty("car_rig")
    C = st["C"] = ll.build_car_interior(F, loc=(0, 0, 0))
    C["root"].parent = car; C["root"].location = (0, 0, CAR_Z)
    for ch in list(C["root"].children):
        if ch.name.startswith("ground"):
            ch.hide_render = True
    ll.show(C["booster"]["root"] if isinstance(C["booster"], dict) else C["booster"], False)
    st["pedal"] = ll.build_pedal(loc=PEDAL)
    st["pedal"].parent = C["root"]; st["pedal"].location = PEDAL
    st["pedal_piv"] = next(o for o in st["pedal"].children if o.name.startswith("pedal_pivot"))
    P = st["shell"] = ll.build_sedan(loc=(-0.38, 0.1, 0), parent=car)
    P["root"].rotation_euler = (0, 0, math.radians(180))
    st["wheels"] = [o for o in P["root"].children if o.name.startswith("wheel")]
    st["brake_l"] = ll.box("brake_glow", (1.5, 0.05, 0.1), ll._flatmat("brake_red", "#FF2A1A", 0.3), parent=P["root"], loc=(0, -2.34, 0.78))
    bm = ll._bsdf(st["brake_l"].data.materials[0]); bm.inputs["Emission Color"].default_value = ll.lin("#FF2A1A")
    bm.inputs["Emission Strength"].default_value = 8.0
    fl = ll.area("footwell", (0.25, -0.15, 0.9), (0.13, -0.6, 0.4), 0.4, 25, (1.0, 0.96, 0.9))
    fl.parent = car
    st["rivet"], st["J"] = ll.build_rivet("seated", loc=(0, 0, 0), rot_z=0, font_path=F)
    st["rivet"].parent = car; st["rivet"].location = SEAT
    st["lrivet"], st["LJ"] = ll.build_rivet("stand", loc=(1.3, 0.25, 0), rot_z=-15, font_path=F)
    tags = st["tags"] = {}

    def tag(key, body, size, mm, pos):
        tags[key] = ll.text("tag_" + key, body, size, mm, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    tag("abs", "ABS", 0.26, "amber_soft", g_(0.3, -0.6, 0.95))
    tag("abs2", "ANTI-LOCK BRAKES", 0.1, "white_glow", g_(0.3, -0.6, 0.78))
    tag("sensor", "SPEED SENSOR", 0.06, "amber_soft", g_(0.5, -0.35, -0.45))
    tag("ring", "TOOTHED RING", 0.06, "amber_soft", g_(0.45, -0.6, 0.02))
    tag("computer", "COMPUTER", 0.11, "amber_soft", g_(-0.9, -0.45, -0.08))
    tag("aboutlock", "ABOUT TO LOCK", 0.12, "white_glow", g_(-0.2, -0.6, 0.82))
    tag("valves", "VALVES", 0.08, "amber_soft", g_(-1.0, -0.45, -0.2))
    tag("pdrop", "PRESSURE DROPS", 0.07, "white_glow", g_(-1.05, -0.5, 0.08))
    tag("pback", "PRESSURE BACK", 0.11, "amber_soft", g_(-0.45, -0.6, 0.85))
    tag("x15", "15 TIMES A SECOND", 0.15, "amber_soft", g_(-0.35, -0.6, 0.95))
    tag("hero", "PRESS. HOLD. STEER.", 0.16, "amber_soft", g_(0.3, -0.6, 0.98))
    # road / car (positions set per frame for the moving ones)
    tag("locked", "LOCKED", 0.12, "amber_soft", (0, 0, 0))
    tag("cant", "CAN'T STEER", 0.5, "amber_soft", r_(-0.5, -16.0, 3.2))
    tag("pump", "DON'T PUMP", 0.55, "white_glow", r_(-1.0, -15.0, 4.3))
    tag("phs", "PRESS. HOLD. STEER.", 0.42, "amber_soft", r_(-1.0, -15.0, 3.6))
    tag("buzz", "THAT'S ABS WORKING", 0.035, "amber_soft", (0, 0, 0))
    tag("loose", "LOOSE GRAVEL OR SNOW", 0.3, "white_glow", (0, 0, 0))
    tag("longer", "STOP CAN BE LONGER", 0.36, "amber_soft", (0, 0, 0))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, frame, cam0, cam1, target0, target1, lens); frame: "road" (WR_LOC), "car" (car rig, follows it), "lab"
SHOTS = [
    (S[0],  "hook",   "road", (-0.2, -14.0, 0.45), (-0.3, -13.4, 0.5), (-1.7, 0.0, 0.35), (-1.75, -4.0, 0.3), 40),
    (2.3,   "pedal",  "car",  (0.32, -0.12, 0.98), (0.3, -0.16, 0.95), (0.13, -0.6, 0.42), (0.13, -0.6, 0.42), 30),
    (S[1],  "shrug",  "car",  (0.16, -1.35, 1.72), (0.11, -1.25, 1.7), (0.08, 0.0, 1.34), (0.08, 0.0, 1.34), 30),
    (S[2],  "lab",    "lab",  (0.0, -3.3, 1.45), (0.25, -3.1, 1.4), g_(0.3, 0.0, -0.1), g_(0.3, 0.0, -0.08), 30),
    (S[3],  "nolock", "car",  (-5.8, -3.2, 0.8), (-5.7, -2.8, 0.8), (-1.2, -0.9, 0.3), (-1.2, -0.9, 0.3), 30),
    (S[4],  "skid",   "road", (1.5, -4.0, 5.5), (1.2, -8.0, 5.0), (-1.6, -18.0, 0.0), (-1.6, -25.0, 0.0), 28),
    (S[5],  "sensor", "lab",  g_(0.75, -1.25, -0.15), g_(0.7, -1.15, -0.18), g_(0.25, 0.0, -0.18), g_(0.24, 0.0, -0.2), 30),
    (S[6],  "ecu",    "lab",  g_(-0.45, -2.45, 0.3), g_(-0.5, -2.3, 0.28), g_(-0.5, 0.0, -0.05), g_(-0.5, 0.0, -0.05), 24),
    (S[7],  "valve",  "lab",  g_(-0.95, -1.5, -0.25), g_(-1.0, -1.4, -0.28), g_(-1.1, 0.0, -0.45), g_(-1.12, 0.0, -0.45), 30),
    (S[8],  "grip",   "lab",  g_(-0.4, -2.3, 0.35), g_(-0.45, -2.15, 0.33), g_(-0.45, 0.0, -0.05), g_(-0.45, 0.0, -0.05), 24),
    (S[9],  "pulse",  "lab",  (-0.8, -3.2, 1.5), (-0.55, -3.3, 1.45), g_(-0.35, 0.0, -0.1), g_(-0.35, 0.0, -0.08), 30),
    (S[10], "pedal2", "car",  (0.3, -0.05, 1.0), (0.3, -0.12, 0.96), (0.13, -0.6, 0.42), (0.13, -0.62, 0.4), 28),
    (S[11], "steer",  "road", (-3.5, -4.0, 6.5), (-3.0, -8.0, 6.0), (-0.5, -22.0, 0.4), (0.3, -30.0, 0.4), 26),
    (S[12], "gravel", "car",  (-5.5, -6.0, 1.3), (-5.4, -5.0, 1.25), (-0.6, -1.0, -0.2), (-0.6, -1.5, -0.2), 28),
    (S[13], "hero",   "lab",  (0.1, -3.3, 1.45), (0.35, -3.15, 1.4), g_(0.3, 0.0, -0.1), g_(0.3, 0.0, -0.08), 30),
    (45.9,  "outro",  "lab",  (0.7, -2.6, 1.3), (0.75, -2.45, 1.3), (1.15, 0.25, 1.0), (1.15, 0.25, 1.0), 28),
]
ROAD = {"hook", "pedal", "shrug", "nolock", "skid", "pedal2", "steer", "gravel"}


def car_motion(name, t):
    """Car rig state on the road: x, y (road local), yaw (rad), wheel spin distance, steer (rad), braking, pedal pulse."""
    from ll import WR_LANE
    x, yaw, steer, braking, pulse = -WR_LANE, 0.0, 0.0, False, False
    if name in ("hook", "pedal", "shrug"):
        d, v = brake_run(t, 0.0, 12.0, 4.5, W["slam"])
        y = 12.0 - d; spin = d; braking = t >= W["slam"]; pulse = braking and v > 0.3
    elif name == "nolock":
        d, v = brake_run(t, S[3], 9.0, 3.0, S[3] + 0.4)
        y = 8.0 - d; braking = t >= S[3] + 0.4
        spin = brake_run(min(t, W["lock"] - 0.05), S[3], 9.0, 3.0, S[3] + 0.4)[0]      # wheels freeze at 'lock'
    elif name == "skid":
        d, v = brake_run(t, S[4], 6.0, 1.2, S[4])
        y = -12.0 - d; spin = 0.0; braking = True
        steer = math.radians(28) * ease((t - W["skids"] + 0.3) / 0.5)
        yaw = math.radians(4) * ease((t - S[4]) / 2.5)
    elif name == "steer":
        d, v = brake_run(t, S[11], 8.5, 2.3, S[11])
        y = -10.0 - d; spin = d; braking = True; pulse = True
        u = ease((-y - 18.0) / 9.0)
        x = -WR_LANE + 2 * WR_LANE * u
        du = (ease((-y - 18.0 + 0.3) / 9.0) - u) / 0.3
        yaw = math.atan2(2 * WR_LANE * du, 1.0)
        steer = max(-0.5, min(0.5, 2.2 * yaw))
    elif name == "gravel":
        d, v = brake_run(t, S[12], 7.0, 1.6, S[12] + 0.3)
        y = 52.0 - d; spin = d; braking = True; pulse = v > 0.3
    else:
        y, spin = 60.0, 0.0
    return x, y, yaw, spin, steer, braking, pulse


def animate(st, t):
    ll, G, C, J, LJ = st["ll"], st["G"], st["C"], st["J"], st["LJ"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, frame, c0, c1, g0, g1, lens = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    road = name in ROAD

    # ---------------- car rig
    from ll import WR_LOC
    x, y, yaw, spin, steer, braking, pulse = car_motion(name, t)
    car = st["car"]; car.location = r_(x, y, 0.0); car.rotation_euler = (0, 0, yaw)
    for w in st["wheels"]:
        front = w.location.y > 0                 # shell local +Y = front of the car (shell is turned 180 deg)
        w.rotation_euler = (spin / TIRE_R, 0, (steer if front else 0.0))
    st["brake_l"].hide_render = not braking
    for k, hz in enumerate(st["R"]["hazards"]):
        hz.hide_render = (t * 1.6) % 1.0 > 0.55
    interior = frame == "car" and name not in ("nolock", "gravel")
    ll.show(C["root"], interior); ll.show(st["shell"]["root"], road and not interior)
    for ch in C["root"].children_recursive:
        if ch.name.startswith(("ground", "booster", "ci_bag")):
            ch.hide_render = True
    ll.show(st["rivet"], interior)
    st["brake_l"].hide_render = st["brake_l"].hide_render or not road or interior
    # driver pose + right foot on the brake pedal (pulsing under ABS)
    seated = dict(ll.RIVET_POSES["seated"])
    drive = dict(seated); drive.update({"shoulder_R": (-80, -4, 0), "elbow_R": (-18, 0, 0), "shoulder_L": (-80, 4, 0), "elbow_L": (-18, 0, 0)})
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    if name == "shrug":
        drive.update({"shoulder_R": (-30, -30, 0), "elbow_R": (-80, 0, 0), "shoulder_L": (-30, 30, 0), "elbow_L": (-80, 0, 0)})
        extra = {"head": (8, 0, 18 * math.sin(t * 3.0))}
    ll.set_pose(J, drive, extra)
    press = 1.0 if braking else 0.3
    if name in ("pedal", "pedal2") or pulse:
        press = 0.82 + 0.18 * (0.5 + 0.5 * math.sin(2 * math.pi * PULSE_HZ * t))
    st["pedal_piv"].rotation_euler = (math.radians(-(24 - 20 * press)), 0, 0)
    bpy.context.view_layer.update()
    tgt_w = st["pedal_piv"].matrix_world @ Vector((0, -0.12, 0.114))
    hip = J["hip_R"].matrix_world.translation
    ll.leg_ik(J, "R", (tgt_w.x, tgt_w.y, tgt_w.z), foot_pitch=-8)

    # ---------------- camera
    if frame == "road":
        o = Vector(WR_LOC)
        loc = o + Vector(c0).lerp(Vector(c1), e); tgt = o + Vector(g0).lerp(Vector(g1), e)
    elif frame == "car":
        M = car.matrix_world if interior else Matrix.Translation(car.location)
        loc = M @ Vector(c0).lerp(Vector(c1), e); tgt = M @ Vector(g0).lerp(Vector(g1), e)
    else:
        loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = False

    # ---------------- lab Rivet
    lr = st["lrivet"]
    ll.show(lr, not road and name in ("lab", "pulse", "hero", "outro"))
    lp, lx = "present", {"head": (1.5 * math.sin(t * 2.0), 0, 0)}
    if name == "pulse":
        lp = "shrug" if on(t, "15", 0.1) else "present"
    elif name == "hero":
        lp = "thumbs" if on(t, "press2", 0.1) else "present"
    elif name == "outro":
        lp = "wave"; lx["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    ll.set_pose(LJ, lp, lx)

    # ---------------- giant ABS
    omega = 2.2
    ga = dict(angle=omega * t, pressure=0.0, valve=0.0, pulse=False, hi=(), car=0.85, wheel=0.85, bars=True)
    if name == "lab":
        ga["pressure"] = 0.5 + 0.5 * math.sin(2 * math.pi * PULSE_HZ * t) if on(t, "abs", 0.1) else 0.0
        ga["valve"] = 1.0 - ga["pressure"]
    elif name == "sensor":
        tooth = (omega * t / (2 * math.pi / 36)) % 1.0
        ga["pulse"] = tooth < 0.5
        ga["hi"] = ("ring",) if on(t, "toothed", 0.1) else (("sensor",) if on(t, "sensor", 0.1) else ())
        ga["bars"] = False
    elif name == "ecu":
        k = ease((t - W["slows"] + 0.05) / 1.2)
        ga["wheel"] = 0.85 - 0.6 * k; ga["pressure"] = 1.0
        ga["angle"] = omega * (min(t, W["slows"]) + max(0.0, t - W["slows"]) * 0.4)
        ga["ecu_hi"] = on(t, "computer", 0.1)
    elif name == "valve":
        k = ease((t - W["drop"] + 0.02) / 0.35)
        ga.update(pressure=1.0 - 0.85 * k, valve=k, wheel=0.25, angle=omega * 0.4 * t)
        ga["hi"] = ("valve",) if on(t, "valves", 0.1) else ()
        ga["bars"] = False
    elif name == "grip":
        k = ease((t - W["spins"] + 0.05) / 0.8); kp = ease((t - W["comes"] + 0.05) / 0.35)
        ga.update(pressure=0.15 + 0.85 * kp, valve=1.0 - kp, wheel=0.25 + 0.6 * k)
        ga["angle"] = omega * 0.4 * t + omega * 0.6 * max(0.0, t - W["spins"]) * k
        ga["hi"] = ("caliper",) if on(t, "comes", 0.05) else ()
    elif name in ("pulse", "hero", "outro"):
        ph = 0.5 + 0.5 * math.sin(2 * math.pi * PULSE_HZ * t)
        ga.update(pressure=ph, valve=1.0 - ph, wheel=0.7 + 0.12 * ph, pulse=ph > 0.5)
        if name == "outro":
            ga.update(pressure=0.0, valve=0.0, wheel=0.85)
    ll.set_giant_abs(G, **ga)

    # ---------------- tags
    T = st["tags"]
    fw = car.matrix_world @ Vector((-1.2, -1.32, 0.33))
    T["locked"].location = fw + Vector((-0.1, 0.0, 0.62))
    pl = st["pedal_piv"].matrix_world.translation
    T["buzz"].location = car.matrix_world @ Vector((0.14, -0.42, 0.66))
    cg = car.matrix_world.translation
    T["loose"].location = cg + Vector((-1.6, -2.5, 2.1)); T["longer"].location = cg + Vector((-1.6, -2.5, 1.65))
    vis = {
        "abs": name == "lab" and on(t, "abs", 0.1), "abs2": name == "lab" and on(t, "abs", 0.1),
        "sensor": name == "sensor" and on(t, "sensor", 0.1), "ring": name == "sensor" and on(t, "toothed", 0.1),
        "computer": name == "ecu" and on(t, "computer", 0.1), "aboutlock": name == "ecu" and on(t, "lock2", 0.15),
        "valves": name == "valve" and on(t, "valves", 0.1), "pdrop": name == "valve" and on(t, "pressure", 0.1),
        "pback": name == "grip" and on(t, "comes", 0.1),
        "x15": name == "pulse" and on(t, "15", 0.1),
        "hero": name == "hero" and on(t, "press2", 0.1),
        "locked": name == "nolock" and on(t, "lock", 0.05),
        "cant": name == "skid" and on(t, "cant", 0.1),
        "pump": name == "steer" and on(t, "pump", 0.1), "phs": name == "steer" and on(t, "press", 0.1),
        "buzz": False,
        "loose": name == "gravel" and on(t, "gravel", 0.1), "longer": name == "gravel" and on(t, "longer", 0.1),
    }
    for kk, o in T.items():
        o.hide_render = not vis.get(kk, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
