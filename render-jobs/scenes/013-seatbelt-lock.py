"""013 Why does your seatbelt lock when you yank it? Hook (slow pull vs yank), the pillar x-ray, the federal rule
inside a generic sedan cabin (Rivet driving); the hard stop for a kid's ball on a new US suburban street;
explanation in the Latch Lab on a giant cutaway emergency-locking retractor (rewind spring, ratchet gear,
web-sensitive flyweight lever + lock ring, vehicle-sensitive pendulum + pawl). No human."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.30, 4.44, 5.79, 8.41, 12.02, 14.09, 15.65, 17.28, 19.07, 21.44, 25.00, 26.65, 28.85, 32.41, 36.70, 41.98, 48.9]
W = {"seatbelt": 0.5, "yank": 1.5, "pull": 2.26, "slides": 3.16, "out": 3.74, "yank2": 4.4, "freezes": 4.92,
     "spool": 6.26, "pillar": 7.2, "coiled": 8.44, "spring": 8.72, "winding": 9.3, "snug": 11.22, "spool2": 12.16,
     "ratchet": 13.04, "two": 14.66, "triggers": 14.82, "one": 15.74, "belt": 16.62, "weighted": 17.3, "lever": 17.48,
     "pull2": 19.1, "tucked": 20.58, "yank3": 21.42, "spin": 22.3, "flings": 22.66, "catch": 23.88, "teeth": 24.32,
     "two2": 25.1, "car": 26.0, "heavy": 26.82, "pendulum": 26.82, "brake": 28.94, "swings": 29.7, "jams": 30.64,
     "pawl": 31.12, "stop": 32.76, "federal": 33.36, "lock": 34.52, "inch": 35.66, "belts": 36.68, "dying": 37.64,
     "45": 38.9, "front": 40.26, "slow": 42.12, "free": 42.38, "sudden": 43.76, "solid": 44.4, "lock2": 44.68,
     "follow": 46.3}
GR = Vector((0.35, 0.6, 1.3))            # giant retractor centre (lab)
RIV_LAB = (-1.05, 0.2, 0.0)
SEAT_RIV = (0.0, 0.1, -0.325)            # Rivet root in the car (interior local)
GRAB0 = {"shoulder_R": (-20, -10, 0), "elbow_R": (-140, 0, -20)}   # hand on the belt at the shoulder
GRAB1 = {"shoulder_R": (-50, -30, 0), "elbow_R": (-80, 0, 0)}      # hand pulled ~0.3 m out
Y_STOP, V0, DEC = 30.0, 9.0, 6.5         # street: car stops at y=30 (20 mph, ~0.66 g)
T_STOP = V0 / DEC; D_STOP = V0 * V0 / (2 * DEC)


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def g(x, y, z):
    p = GR + Vector((x, y, z)); return (p.x, p.y, p.z)


def _c(x, y, z):
    from ll import CI_LOC
    return (CI_LOC[0] + x, CI_LOC[1] + y, CI_LOC[2] + z)


def _s(x, y, z):
    from ll import SB_LOC
    return (SB_LOC[0] + x, SB_LOC[1] + y, SB_LOC[2] + z)


def car_y(t):
    if t < W["brake"]:
        return Y_STOP - D_STOP - V0 * (W["brake"] - t)
    u = min(t - W["brake"], T_STOP)
    return Y_STOP - D_STOP + V0 * u - 0.5 * DEC * u * u


def car_pitch(t):
    if t < W["brake"]:
        return 0.0
    u = t - W["brake"]
    if u < T_STOP:
        return -2.6 * ease(u / 0.25)
    v = u - T_STOP
    return -2.6 * math.exp(-4.0 * v) * math.cos(9.0 * v)


def ball_x(t):
    t0, v = 27.6, 3.8
    if t < t0:
        return 5.5
    u = t - t0
    if u < 2.9:
        return 5.5 - v * u
    w = min(u - 2.9, 1.2)
    return 5.5 - v * 2.9 - (v * w - 0.5 * (v / 1.2) * w * w)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.5, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.45)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab: giant retractor on a stand
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights(tuple(GR), 380)
    st["G"] = ll.build_giant_retractor("gr", loc=tuple(GR), font_path=F)
    ll.cyl("gr_post", 0.06, GR.z - 0.75, "dark", loc=(GR.x, GR.y + 0.29, (GR.z - 0.75) / 2))
    ll.cyl("gr_foot", 0.34, 0.04, "steel", loc=(GR.x, GR.y + 0.29, 0.02), bevel=0.01)
    # --- car interior + seat belt
    st["C"] = C = ll.build_car_interior(F)
    st["B"] = ll.build_seatbelt(C, F)
    ll.area("c_key", _c(-0.5, -2.4, 1.3), _c(0.0, -0.3, 0.95), 1.2, 140, (1.0, 0.95, 0.88))
    ll.area("c_cab", _c(-0.4, -0.1, 1.41), _c(-0.4, -0.1, 0.4), 0.8, 25, (1.0, 0.96, 0.9))
    ll.area("c_fill", _c(1.6, -1.0, 1.6), _c(0.0, -0.2, 0.9), 1.4, 60, (0.8, 0.88, 1.0))
    ll.area("c_top", _c(-0.4, 0.3, 2.4), _c(-0.4, 0.3, 0.5), 1.4, 90, (1.0, 0.97, 0.92))
    ll.area("c_rear", _c(-1.8, 1.0, 1.4), _c(-0.6, 1.0, 0.7), 1.2, 90, (1.0, 0.8, 0.55))
    # --- suburban street + sedan
    st["SB"] = ll.build_suburb_street(F)
    st["car"] = ll.build_sedan(loc=_s(ll.SB_LANE, 0.0, 0.0), paint="#3A4A63")
    st["wheels"] = [o for o in st["car"]["root"].children if o.name.startswith("wheel")]
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(2.0); sun.color = (1.0, 0.95, 0.86)
    st["sun"] = ll.link(bpy.data.objects.new("sun", sun)); st["sun"].rotation_euler = (math.radians(48), math.radians(18), math.radians(35))
    st["rivet"], st["J"] = ll.build_rivet("seated", loc=_c(*SEAT_RIV), rot_z=0, font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, m, pos):
        tags[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # interior
    tag("slow", "SLOW PULL: SLIDES OUT", 0.05, "white_glow", _c(0.42, -0.32, 1.33))
    tag("locked0", "YANK: LOCKED!", 0.05, "amber_soft", _c(-0.12, -0.5, 1.3))
    tag("spool", "SPOOL", 0.04, "amber_soft", _c(0.33, 0.5, 0.74))
    tag("federal", "FEDERAL RULE", 0.04, "white_glow", _c(-0.3, -0.45, 1.22))
    tag("inch", "LOCKS WITHIN 1 IN (25 MM)", 0.03, "amber_soft", _c(-0.3, -0.45, 1.155))
    # street
    tag("watch", "TRIGGER 2: THE CAR", 0.32, "amber_soft", (0.0, 0.0, 0.0))
    tag("risk", "45% LOWER RISK OF DEATH", 0.5, "amber_soft", _s(1.4, Y_STOP + 0.3, 2.95))
    tag("front", "FRONT-SEAT CAR RIDERS", 0.4, "white_glow", _s(1.4, Y_STOP + 0.3, 2.35))
    # lab
    tag("rewind", "REWIND SPRING", 0.06, "amber_soft", g(0.34, -0.3, 0.38))
    tag("snug", "STAYS SNUG", 0.06, "white_glow", g(0.22, -0.3, 0.55))
    tag("gear", "RATCHET GEAR", 0.055, "amber_soft", g(-0.36, -0.25, 0.4))
    tag("two", "2 TRIGGERS", 0.14, "amber_soft", g(0.0, -0.4, 1.05))
    tag("t1", "TRIGGER 1: THE BELT", 0.07, "amber_soft", g(0.0, -0.3, 0.62))
    tag("lever", "WEIGHTED LEVER", 0.045, "amber_soft", g(-0.42, -0.25, 0.32))
    tag("free", "SLOW = FREE", 0.06, "white_glow", g(-0.42, -0.25, 0.36))
    tag("fast", "FAST SPIN", 0.05, "white_glow", g(-0.42, -0.25, 0.36))
    tag("lockedL", "LOCKED!", 0.08, "amber_soft", g(-0.42, -0.25, 0.36))
    tag("pend", "PENDULUM", 0.05, "amber_soft", g(-0.36, -0.2, -0.62))
    tag("pawl", "PAWL", 0.045, "amber_soft", g(-0.36, -0.05, -0.2))
    tag("lockedP", "LOCKED!", 0.06, "amber_soft", g(-0.36, -0.2, 0.33))
    tag("hfree", "SLOW PULL = FREE", 0.14, "white_glow", g(0.0, -0.35, 0.98))
    tag("hlock", "SUDDEN JOLT = LOCK", 0.14, "amber_soft", g(0.0, -0.35, 0.98))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens, fstop); street "watch" is relative to the moving car
SHOTS = [
    (S[0],  "hook",     _c(0.16, -1.35, 1.36), _c(0.11, -1.22, 1.34), _c(0.1, 0.0, 0.98), _c(0.1, 0.0, 0.98), 30, None),
    (S[1],  "slow",     _c(0.95, -0.85, 1.22), _c(0.9, -0.78, 1.21), _c(0.22, -0.1, 1.02), _c(0.22, -0.12, 1.02), 30, None),
    (S[2],  "yank",     _c(-0.45, -1.05, 1.27), _c(-0.4, -0.98, 1.26), _c(0.14, -0.05, 1.0), _c(0.14, -0.05, 1.0), 30, None),
    (S[3],  "pillar",   _c(-0.08, 1.08, 1.1), _c(-0.03, 1.02, 1.06), _c(0.42, 0.55, 0.68), _c(0.42, 0.55, 0.68), 30, None),
    (S[4],  "spring",   (1.7, -0.75, 1.55), (1.58, -0.66, 1.52), g(0.25, 0, -0.02), g(0.25, 0, -0.02), 30, None),
    (S[5],  "gear",     (-0.85, -0.6, 1.5), (-0.76, -0.54, 1.47), g(-0.36, 0, 0.0), g(-0.36, 0, 0.0), 30, None),
    (S[6],  "two",      (0.95, -2.2, 1.5), (0.8, -2.1, 1.5), (-0.05, 0.6, 1.2), (-0.05, 0.6, 1.2), 26, None),
    (S[7],  "t1",       (0.6, -1.15, 2.0), (0.55, -1.05, 1.95), g(0.0, -0.2, 0.3), g(0.0, -0.2, 0.3), 30, None),
    (S[8],  "lever",    (-1.05, -0.45, 1.4), (-0.97, -0.4, 1.38), g(-0.4, 0, 0.03), g(-0.4, 0, 0.03), 32, None),
    (S[9],  "slowpull", (-1.15, -0.8, 1.55), (-1.07, -0.7, 1.52), g(-0.36, 0, 0.0), g(-0.36, 0, 0.0), 30, None),
    (S[10], "fling",    (-1.0, -0.55, 1.4), (-0.94, -0.48, 1.38), g(-0.4, 0, 0.03), g(-0.4, 0, 0.03), 32, None),
    (S[11], "watch",    (-3.0, 4.2, 1.35), (-3.1, 3.6, 1.3), (0.0, 0.3, 0.75), (0.0, 0.0, 0.75), 30, None),
    (S[12], "pend",     (-1.0, -0.7, 0.95), (-0.93, -0.62, 0.97), g(-0.33, 0.1, -0.33), g(-0.33, 0.1, -0.33), 32, None),
    (S[13], "brake",    _s(-2.4, Y_STOP + 7.0, 0.65), _s(-2.3, Y_STOP + 6.9, 0.62), _s(1.6, Y_STOP + 0.5, 0.75), _s(1.6, Y_STOP + 1.0, 0.7), 30, None),
    (29.6,  "swing",    (-1.05, -0.75, 1.0), (-0.98, -0.66, 1.0), g(-0.33, 0.12, -0.3), g(-0.33, 0.12, -0.3), 32, None),
    (S[14], "rule",     _c(-0.6, -1.15, 1.27), _c(-0.54, -1.05, 1.26), _c(0.05, 0.0, 0.98), _c(0.05, 0.0, 0.98), 30, None),
    (S[15], "risk",     _s(-1.4, Y_STOP - 9.5, 3.0), _s(-1.0, Y_STOP - 8.2, 2.75), _s(1.5, Y_STOP + 0.8, 1.7), _s(1.5, Y_STOP + 0.8, 1.7), 30, None),
    (S[16], "hero",     (2.3, -2.2, 1.75), (-1.9, -2.25, 1.65), g(0.0, 0, 0.0), g(0.0, 0, 0.0), 28, None),
    (W["follow"], "outro", (-0.45, -2.6, 1.4), (-0.5, -2.45, 1.4), (-0.3, 0.4, 1.05), (-0.3, 0.4, 1.05), 28, None),
]
INSIDE = {"hook", "slow", "yank", "pillar", "rule"}
STREET = {"watch", "brake", "risk"}


def animate(st, t):
    ll, J, G, B = st["ll"], st["J"], st["G"], st["B"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)

    # --- street: car, wheels, ball (deterministic from t)
    cy = car_y(t)
    car = st["car"]["root"]
    car.location = _s(1.6, cy, 0.0)
    car.rotation_euler = (math.radians(car_pitch(t)), 0, 0)
    for w_ in st["wheels"]:
        w_.rotation_euler = (-(cy + 100.0) / 0.33, 0, 0)
    bx = ball_x(t)
    st["SB"]["ball"].location = (bx, Y_STOP + 4.0, 0.11)
    st["SB"]["ball"].rotation_euler = (0, -(5.5 - bx) / 0.11, 0)
    if name == "watch":
        base = Vector(car.location)
        loc = base + loc; tgt = base + tgt
    st["sun"].hide_render = name not in STREET

    kick = None
    if name == "yank" and W["yank2"] + 0.12 <= t < W["yank2"] + 0.45:
        kick = t - W["yank2"] - 0.12
    if name == "fling" and W["catch"] <= t < W["catch"] + 0.35:
        kick = t - W["catch"]
    if name == "swing" and W["jams"] <= t < W["jams"] + 0.35:
        kick = t - W["jams"]
    if name == "brake" and W["brake"] + 0.1 <= t < W["brake"] + 0.5:
        kick = t - W["brake"] - 0.1
    if kick is not None:
        k = 1 - kick / 0.35
        loc = loc + Vector((0.008 * math.sin(t * 90), 0, 0.006 * math.cos(t * 70))) * k
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length

    # --- Rivet: driver in the cabin, presenter in the lab
    seated = dict(ll.RIVET_POSES["seated"])
    drive = dict(seated); drive.update({"shoulder_R": (-80, -4, 0), "elbow_R": (-18, 0, 0), "shoulder_L": (-80, 4, 0), "elbow_L": (-18, 0, 0)})
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    pull, grab, payout, lurch = 0.0, 0.0, 0.0, 0.0
    if name in INSIDE:
        rloc = _c(*SEAT_RIV); rz = 0
        pose = dict(drive)
        if name == "hook":
            grab = 1.0
            if t < W["yank"] - 0.05:
                pull = 0.0
            else:
                pull = 0.18 * ease((t - W["yank"] + 0.05) / 0.08)
                if t > W["yank"] + 0.05:
                    extra["chest"] = (4 * math.exp(-8 * (t - W["yank"])), 0, 0)
        elif name == "slow":
            grab = 1.0; pull = ease((t - W["pull"]) / (W["out"] + 0.3 - W["pull"]))
            payout = 0.3 * pull
        elif name == "yank":
            grab = 1.0; pull = 0.16 * ease((t - W["yank2"] + 0.05) / 0.07)
            payout = 0.03 * ease((t - W["yank2"] + 0.05) / 0.07)
            if t > W["yank2"] + 0.03:
                extra["chest"] = (5 * math.exp(-7 * (t - W["yank2"])), 0, 0)
                extra["head"] = (8 * math.exp(-6 * (t - W["yank2"])), 0, 0)
        elif name == "rule":
            u = t - W["stop"]
            lurch = 0.0 if u < 0 else (ease(u / 0.12) if u < 0.5 else max(0.0, 1 - (u - 0.5) / 0.6))
            extra["chest"] = (12 * lurch, 0, 0); extra["head"] = (16 * lurch, 0, 0)
            payout = 0.02 * min(1.0, max(0.0, u / 0.12)) if u > 0 else 0.0
        if grab:
            for k_ in ("shoulder_R", "elbow_R"):
                a, b = Vector(GRAB0[k_]), Vector(GRAB1[k_])
                pose[k_] = tuple(a.lerp(b, min(1.0, pull)))
    else:
        rloc = RIV_LAB; rz = 25
        pose = "stand"
        if name in ("spring", "two", "hero"):
            pose = "present"
        elif name == "outro":
            pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0); rz = 15
    ll.set_pose(J, pose, extra)
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
    ll.show(st["rivet"], name in INSIDE or name in ("spring", "two", "hero", "outro"))
    bpy.context.view_layer.update()
    hand = None
    if pull > 0:
        hand = J["wrist_R"].matrix_world @ Vector((0, 0, -0.06))
    if name in INSIDE:
        ll.set_seatbelt(B, J["chest"], hand=hand, payout=payout, pull=1.0 if pull > 0 else 0.0)
    for o in [B["shoulder"], B["lap"]] + (B["bands"] if name not in INSIDE else []):
        o.hide_render = name not in INSIDE

    # --- pillar x-ray: trim + door see-through, small retractor glows
    xr = name == "pillar" and on(t, "pillar", 0.6)
    ll.show(B["ret"]["root"], name == "pillar")
    B["trim"].hide_render = xr
    for nm in ("door", "door_trim", "armrest", "rear_door", "b_pillar"):
        for o in st["C"]["root"].children:
            if o.name.split(".")[0] == nm:
                if "base" not in st.setdefault("_dm", {}).setdefault(o.name, {}):
                    st["_dm"][o.name]["base"] = o.material_slots[0].material
                o.material_slots[0].material = ll.mat("xray_dim") if xr else st["_dm"][o.name]["base"]
    if name == "pillar":
        ll.set_giant_retractor(B["ret"], spin=-40 * ease((t - W["pillar"]) / 1.0), glow=("web", "gear", "spring") if xr else (), marks=False)

    # --- giant retractor state per shot
    kw = dict(spin=0.0, lever=0.0, pend=0.0, glow=())
    if name == "spring":
        kw.update(spin=120 - 120 * ease((t - W["winding"]) / 2.2), glow=("spring",) if on(t, "spring", 0.1) else ())
    elif name == "gear":
        kw.update(spin=-15 * ease((t - S[5]) / 2.0), glow=("gear",) if on(t, "ratchet", 0.1) else ())
    elif name == "two":
        kw.update(glow=("lever", "pend") if on(t, "two", 0.1) else ())
    elif name == "t1":
        kw.update(spin=40 * ease((t - W["belt"] + 0.2) / 0.8), glow=("web",) if on(t, "belt", 0.2) else ())
    elif name == "lever":
        kw.update(glow=("lever",) if on(t, "weighted", 0.1) else ())
    elif name == "slowpull":
        kw.update(spin=max(0.0, t - W["pull2"]) * 55.0, glow=("lever",) if on(t, "tucked", 0.1) else ())
    elif name == "fling":
        t_lock = W["catch"]
        u = max(0.0, min(t, t_lock) - W["yank3"])
        a0 = 900.0 * u * min(1.0, u / 0.3) if u < 0.3 else 900.0 * 0.15 + 900.0 * (u - 0.3) * 1.0
        kw.update(spin=a0 * 0.35, lever=ease((t - W["flings"]) / (t_lock - W["flings"])),
                  glow=("lever",) if on(t, "flings", 0.1) else ())
    elif name == "pend":
        kw.update(glow=("pend",) if on(t, "pendulum", 0.1) else (), pend=2.0 * math.sin(t * 3.0))
    elif name == "swing":
        sw = ease((t - W["swings"] + 0.1) / 0.5)
        sp = 40.0 * (min(t, W["jams"]) - 29.6)
        kw.update(pend=-22.0 * sw, spin=sp, glow=("pend",) + (("pawl", "gear") if on(t, "jams", 0.0) else ()))
    elif name == "hero":
        sp = 90.0 * (min(t, W["lock2"]) - W["slow"]) if t > W["slow"] else 0.0
        jolt = ease((t - W["sudden"]) / (W["lock2"] - W["sudden"]))
        kw.update(spin=max(0.0, sp), lever=jolt, pend=-20.0 * jolt,
                  glow=(("web",) if on(t, "slow", 0.1) and t < W["sudden"] - 0.1 else ()) + (("lever", "pend", "pawl") if on(t, "sudden", 0.0) else ()))
    ll.set_giant_retractor(G, **kw)

    # --- tags
    T = st["tags"]
    T["watch"].location = car.location + Vector((0.0, 0.6, 2.4))
    vis = {
        "slow": name == "slow" and on(t, "slides", 0.2),
        "locked0": name == "yank" and on(t, "freezes", 0.2),
        "spool": name == "pillar" and on(t, "pillar", 0.4),
        "federal": name == "rule" and on(t, "federal", 0.1),
        "inch": name == "rule" and on(t, "inch", 0.4),
        "watch": name == "watch" and on(t, "car", 0.5),
        "risk": name == "risk" and on(t, "45", 0.3),
        "front": name == "risk" and on(t, "front", 0.2),
        "rewind": name == "spring" and on(t, "spring", 0.1),
        "snug": name == "spring" and on(t, "snug", 0.15),
        "gear": name == "gear" and on(t, "ratchet", 0.1),
        "two": name == "two" and on(t, "two", 0.1),
        "t1": name == "t1" and on(t, "one", 0.1),
        "lever": name == "lever" and on(t, "weighted", 0.1),
        "free": name == "slowpull" and on(t, "tucked", 0.2),
        "fast": name == "fling" and on(t, "spin", 0.1) and t < W["catch"] - 0.05,
        "lockedL": name == "fling" and on(t, "catch", 0.0),
        "pend": name == "pend" and on(t, "pendulum", 0.1),
        "pawl": name == "swing" and on(t, "pawl", 0.2),
        "lockedP": name == "swing" and on(t, "jams", 0.0),
        "hfree": name == "hero" and on(t, "slow", 0.1) and t < W["sudden"] - 0.1,
        "hlock": name == "hero" and on(t, "sudden", 0.0),
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
