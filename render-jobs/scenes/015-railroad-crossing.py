"""015 How does a railroad crossing know a train is coming? Hook at a new rural US grade crossing (lights flashing,
gates down, a freight train approaching, Rivet waiting on the shoulder behind the stop line); explanation in the
Latch Lab on a giant tabletop track circuit (battery, two rails, gravity relay, mini signal, rolling wheelset,
current particles that take the axle shortcut; then power-out and broken-rail fail-safe); back at the crossing for
the 20-second warning, speed sensing, gate timing, gravity-drop gates, the backup batteries in the signal hut and
"never drive around a lowered gate". No human: the stopped sedan is empty-looking (dark glass), Rivet is the bystander."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.74, 3.825, 8.033, 11.317, 15.381, 19.911, 24.521, 29.545, 30.958, 35.568, 39.793, 42.24, 44.086, 49.6]
W = {"rails": 2.78, "current": 4.10, "rail": 5.38, "relay": 6.30, "other": 7.40, "train": 8.16, "wheels": 8.78,
     "axles": 9.38, "bridge": 9.82, "shortcut": 12.12, "relay2": 12.94, "drops": 13.14, "lights": 13.96,
     "flashing": 14.44, "20": 16.96, "arrives": 18.96, "measure": 20.82, "speed": 21.80, "same": 23.82,
     "gates": 25.68, "fully": 26.26, "5": 27.52, "clever": 29.96, "power": 31.12, "dies": 31.34, "rail2": 32.16,
     "breaks": 32.40, "relay3": 33.04, "drops2": 33.22, "warning": 34.32, "held": 36.02, "power2": 36.64,
     "lost": 37.64, "gravity": 38.24, "down": 39.06, "backup": 39.92, "lights2": 40.76, "bells": 41.20,
     "never": 42.36, "gate": 43.26, "rails2": 44.12, "feel": 44.32, "see": 45.42, "follow": 46.70}
RIV_LAB = (2.75, -0.45, 0.0)
POSE_STOP = {"shoulder_R": (-88, -12, 0), "elbow_R": (-75, 0, 0), "shoulder_L": (-8, 12, 0), "head": (0, 0, -8)}


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def x(a, b, c):
    from ll import RX_LOC
    return (RX_LOC[0] + a, RX_LOC[1] + b, RX_LOC[2] + c)


def tc(a, b, c):
    from ll import TC_LOC
    return (TC_LOC[0] + a, TC_LOC[1] + b, TC_LOC[2] + c)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.5, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.45)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab: tabletop track circuit
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights(tc(0.0, 0.0, 1.1), 380)
    st["T"] = ll.build_track_circuit(F)
    # --- grade crossing
    st["X"] = X = ll.build_grade_crossing(F)
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.4; sun.angle = math.radians(2.0); sun.color = (1.0, 0.95, 0.86)
    st["sun"] = ll.link(bpy.data.objects.new("sun", sun)); st["sun"].rotation_euler = (math.radians(50), math.radians(15), math.radians(-30))
    lift = ll.RX_RAIL_Z - 0.02
    st["loco"], _ = ll.build_locomotive(front_y=0.0, floor_z=1.2, font_path=F)
    st["loco"].rotation_euler = (0, 0, math.radians(-90))
    st["cars"] = []
    for k, paint in enumerate(("#6B2E22", "#3C4A57")):
        root, _w = ll.build_boxcar((0, 0, 0), -90.0, paint=paint)
        st["cars"].append(root)
    st["lift"] = lift
    st["sedan"] = ll.build_sedan(loc=x(1.75, -9.6, 0.0), paint="#5B6B7E")
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=x(4.2, -7.6, 0), rot_z=0, font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, m, pos):
        tags[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # crossing
    tag("rails", "THE RAILS", 0.16, "amber_soft", x(-3.4, -0.9, 0.62))
    tag("twenty", "20+ SECONDS", 0.62, "amber_soft", x(1.5, -6.5, 4.3))
    tag("before", "OF WARNING", 0.36, "white_glow", x(1.5, -6.5, 3.65))
    tag("speed", "MEASURES SPEED", 0.85, "amber_soft", x(-67.0, -2.0, 5.2))
    tag("same", "SAME WARNING TIME", 0.62, "white_glow", x(-67.0, -2.0, 4.3))
    tag("fully", "FULLY DOWN", 0.3, "amber_soft", x(1.0, -4.3, 3.3))
    tag("five", "5+ SECONDS BEFORE THE TRAIN", 0.17, "white_glow", x(1.7, -4.3, 2.85))
    tag("held", "HELD UP BY POWER", 0.14, "amber_soft", x(3.2, -4.8, 2.3))
    tag("gravity", "GRAVITY", 0.24, "amber_soft", x(2.8, -4.8, 2.1))
    tag("never", "NEVER DRIVE AROUND", 0.42, "amber_soft", x(3.8, -7.2, 2.75))
    tag("battery_x", "BACKUP BATTERIES", 0.2, "amber_soft", x(9.0, -6.4, 2.25))
    tag("lights", "LIGHTS ON", 0.26, "amber_soft", x(3.0, -4.6, 3.95))
    # lab
    tag("current", "SMALL CURRENT", 0.12, "white_glow", tc(-0.3, -0.35, 1.45))
    tag("battery", "BATTERY", 0.09, "amber_soft", tc(-0.9, 0.0, 1.6))
    tag("relay", "RELAY", 0.11, "amber_soft", tc(1.7, -0.3, 1.85))
    tag("axle", "WHEELS + AXLE", 0.09, "amber_soft", tc(-0.65, -0.35, 1.42))
    tag("shortcut", "SHORTCUT", 0.14, "amber_soft", tc(-0.3, -0.35, 1.42))
    tag("drops", "RELAY DROPS", 0.08, "amber_soft", tc(1.68, -0.32, 1.8))
    tag("powerout", "POWER OUT", 0.07, "amber_soft", tc(-1.45, -0.3, 1.42))
    tag("broken", "BROKEN RAIL", 0.09, "amber_soft", tc(-0.55, -0.35, 1.22))
    tag("failsafe", "FAIL-SAFE", 0.11, "amber_soft", tc(1.3, -0.4, 1.12))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens)
SHOTS = [
    (S[0],  "hook",     x(5.6, -17.5, 1.5), x(5.2, -16.2, 1.55), x(-1.0, 0.0, 2.2), x(-1.0, 0.0, 2.3), 26),
    (S[1],  "rails",    x(-1.2, -1.75, 0.42), x(-1.0, -1.6, 0.4), x(-7.0, -0.72, 0.2), x(-7.0, -0.72, 0.22), 26),
    (S[2],  "lab",      tc(-3.0, -1.6, 2.2), tc(-2.8, -1.5, 2.15), tc(0.35, 0.05, 1.0), tc(0.45, 0.05, 1.02), 28),
    (6.05,  "relay",    tc(1.05, -1.25, 1.25), tc(1.12, -1.12, 1.22), tc(1.68, 0.0, 1.12), tc(1.68, 0.0, 1.12), 32),
    (S[3],  "wheels",   tc(-1.6, -1.6, 1.62), tc(-1.2, -1.45, 1.58), tc(-0.8, 0.0, 1.05), tc(-0.45, 0.0, 1.05), 28),
    (S[4],  "shortcut", tc(-2.4, -1.5, 2.3), tc(-2.3, -1.38, 2.25), tc(0.3, 0.05, 1.0), tc(0.3, 0.05, 1.0), 28),
    (12.85, "drop",     tc(1.2, -0.95, 1.3), tc(1.25, -0.88, 1.28), tc(1.72, 0.1, 1.1), tc(1.72, 0.1, 1.12), 34),
    (13.85, "lights",   x(5.4, -9.4, 2.3), x(5.25, -9.0, 2.35), x(4.0, -4.2, 3.1), x(4.0, -4.2, 3.15), 30),
    (S[5],  "twenty",   x(7.0, -14.0, 3.4), x(6.4, -13.2, 3.3), x(-6.0, 0.0, 2.6), x(-6.5, 0.0, 2.6), 22),
    (S[6],  "measure",  x(-54.0, -8.0, 1.9), x(-54.5, -7.4, 2.0), x(-72.0, 0.0, 3.0), x(-71.0, 0.0, 3.0), 26),
    (S[7],  "gates",    x(-1.3, -10.2, 1.6), x(-1.0, -9.6, 1.65), x(2.6, -4.0, 1.9), x(2.6, -4.0, 1.95), 28),
    (S[8],  "clever",   (0.6, -3.3, 1.6), (0.75, -3.1, 1.6), (2.4, 0.2, 1.1), (2.4, 0.2, 1.12), 28),
    (S[9],  "power",    tc(-1.1, -1.25, 1.42), tc(-1.05, -1.15, 1.4), tc(-1.55, 0.0, 1.05), tc(-1.55, 0.0, 1.05), 32),
    (32.0,  "break",    tc(-0.2, -0.95, 1.25), tc(-0.25, -0.88, 1.22), tc(-0.55, -0.2, 1.02), tc(-0.55, -0.2, 1.02), 34),
    (32.95, "failsafe", tc(1.15, -1.05, 1.32), tc(1.22, -0.95, 1.3), tc(1.72, 0.1, 1.12), tc(1.72, 0.1, 1.14), 32),
    (S[10], "gravity",  x(2.3, -7.3, 1.6), x(2.4, -7.0, 1.6), x(3.5, -4.4, 1.75), x(3.5, -4.4, 1.6), 26),
    (S[11], "battery",  x(9.0, -9.2, 1.6), x(9.0, -8.6, 1.55), x(9.0, -4.6, 1.05), x(9.0, -4.6, 1.05), 26),
    (S[12], "never",    x(6.8, -13.8, 1.7), x(6.5, -13.2, 1.7), x(2.8, -5.0, 1.8), x(2.8, -5.0, 1.85), 28),
    (S[13], "hero",     x(-3.4, -14.5, 1.25), x(-2.2, -13.6, 1.35), x(0.5, 0.0, 2.2), x(0.5, 0.0, 2.3), 24),
    (W["follow"], "outro", x(3.1, -11.6, 1.45), x(3.25, -11.2, 1.45), x(4.0, -7.4, 1.2), x(4.0, -7.4, 1.2), 30),
]
LAB = {"lab", "relay", "wheels", "shortcut", "drop", "clever", "power", "break", "failsafe"}


def train_x(name, t):
    if name == "hook":
        return -68.0 + 5.0 * t
    if name == "rails":
        return -44.0 + 5.0 * (t - S[1])
    if name == "twenty":
        return -150.0 + 5.0 * (t - S[5])
    if name == "measure":
        return -105.0 + 5.5 * (t - S[6])
    if name == "gates":
        return -62.0 + 5.0 * (t - S[7])
    if name in ("never", "hero", "outro"):
        return 5.0 + 14.0 * (t - S[12])
    return None


def animate(st, t):
    ll, J, T, X = st["ll"], st["J"], st["T"], st["X"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name == "drop" and W["drops"] <= t < W["drops"] + 0.3:
        k = 1 - (t - W["drops"]) / 0.3
        loc = loc + Vector((0.006 * math.sin(t * 90), 0, 0.005 * math.cos(t * 70))) * k
    if name == "hero":
        k = 0.012
        loc = loc + Vector((k * math.sin(t * 37), 0, k * math.cos(t * 29)))
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = False
    outdoor = name not in LAB
    st["sun"].hide_render = not outdoor

    # --- train
    tx = train_x(name, t)
    vis_train = tx is not None
    ll.show(st["loco"], vis_train)
    for c in st["cars"]:
        ll.show(c, vis_train)
    if vis_train:
        st["loco"].location = x(tx, 0.0, st["lift"])
        for k, c in enumerate(st["cars"]):
            c.location = x(tx - 24.3 - 15.0 * k, 0.0, st["lift"])

    # --- crossing signals
    R_, L_ = X["sig_r"], X["sig_l"]
    flash, down, brake = True, 1.0, None
    if name == "lights":
        flash = on(t, "lights", 0.0); down = 0.0
    elif name == "twenty":
        down = 0.0
    elif name == "gates":
        down = ease((t - W["gates"] + 0.05) / 3.0)
    elif name == "gravity":
        lost = on(t, "lost", 0.0)
        flash = lost; brake = not lost
        u = max(0.0, (t - W["lost"] - 0.15) / 1.25)
        down = min(1.0, u * u)
    elif name == "battery":
        flash = True
    ll.set_crossing_signal(R_, t, flash=flash, down=down, brake=True if brake is None else brake)
    ll.set_crossing_signal(L_, t, flash=flash, down=down, brake=True, phase=0.0)
    for g in X["rail_glow"]:
        g.hide_render = not ((name == "rails" and on(t, "rails", 0.1)) or name == "measure")
    for gl in X["hut"]["batt_glow"]:
        gl.hide_render = not (name == "battery" and on(t, "backup", 0.1))

    # --- Rivet
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    if outdoor:
        rloc = x(4.2, -7.6, 0.0); rz = 180; pose = "stand"; vis_r = name in ("hook", "never", "outro", "gates")
        if name == "hook":
            rz = 200; pose = "side" if t > 1.2 else "stand"
        elif name == "gates":
            rloc = x(5.2, -7.2, 0.0); rz = 205
        elif name == "never":
            rloc = x(3.9, -6.9, 0.0); rz = 0; pose = POSE_STOP if on(t, "never", 0.1) else "stand"
        elif name == "outro":
            rloc = x(4.0, -7.4, 0.0); rz = 10; pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    else:
        rloc = RIV_LAB; rz = -55; pose = "stand"; vis_r = name in ("lab", "clever")
        if name in ("lab", "clever"):
            pose = "present"
        if name == "clever":
            pose = "thumbs" if on(t, "clever", 0.1) else "present"
    ll.set_pose(J, pose, extra)
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
    ll.show(st["rivet"], vis_r)

    # --- track circuit state
    kw = dict(current=1.0, axle_x=None, ws_x=None, relay_up=1.0, flash=False, batt=True, broken=False, glow=())
    if name == "lab":
        kw.update(current=ease((t - W["current"] + 0.2) / 1.5))
    elif name == "wheels":
        wx = -1.75 + 1.45 * ease((t - W["train"]) / (W["bridge"] - W["train"]))
        kw.update(ws_x=wx, axle_x=None, glow=("axle",) if on(t, "bridge", 0.05) else ())
    elif name == "shortcut":
        sc_ = on(t, "shortcut", 0.1)
        kw.update(ws_x=-0.3, axle_x=-0.3 if sc_ else None, glow=("axle",))
    elif name == "drop":
        kw.update(ws_x=-0.3, axle_x=-0.3, glow=("axle",), relay_up=1.0 - ease((t - W["drops"] + 0.05) / 0.25),
                  flash=on(t, "lights", 0.0))
    elif name == "clever":
        kw.update()
    elif name == "power":
        dead = on(t, "dies", 0.0)
        kw.update(batt=not dead, current=0.0 if dead else 1.0)
    elif name == "break":
        br = on(t, "breaks", 0.05)
        kw.update(broken=br, current=0.0 if br else 1.0)
    elif name == "failsafe":
        kw.update(broken=True, current=0.0, relay_up=1.0 - ease((t - W["drops2"] + 0.05) / 0.25), flash=on(t, "warning", 0.1))
    ll.set_track_circuit(T, t, **kw)

    # --- tags
    Tg = st["tags"]
    vis = {
        "rails": name == "rails" and on(t, "rails", 0.0),
        "twenty": name == "twenty" and on(t, "20", 0.3),
        "before": name == "twenty" and on(t, "20", 0.0),
        "speed": name == "measure" and on(t, "measure", 0.1),
        "same": name == "measure" and on(t, "same", 0.6),
        "fully": name == "gates" and on(t, "fully", 0.1),
        "five": name == "gates" and on(t, "5", 0.2),
        "held": name == "gravity" and on(t, "held", 0.1) and t < W["lost"],
        "gravity": name == "gravity" and on(t, "gravity", 0.1),
        "never": name == "never" and on(t, "never", 0.1),
        "battery_x": name == "battery" and on(t, "backup", 0.1),
        "lights": name == "lights" and on(t, "flashing", 0.2),
        "current": name == "lab" and on(t, "current", 0.1),
        "battery": name == "lab" and on(t, "current", -0.6),
        "relay": name == "relay",
        "axle": name == "wheels" and on(t, "axles", 0.1),
        "shortcut": name == "shortcut" and on(t, "shortcut", 0.1),
        "drops": name == "drop" and on(t, "drops", 0.05),
        "powerout": name == "power" and on(t, "dies", 0.05),
        "broken": name == "break" and on(t, "breaks", 0.05),
        "failsafe": name == "failsafe" and on(t, "warning", 0.1),
    }
    for k, o in Tg.items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
