"""002 What if you shift into Park at 60 mph? Latch Lab: park-lock display (center), shifter console (right), dash display (left)."""
import os, math
import bpy
from mathutils import Vector

# sentence starts (vo_marks.json); last = end of video
S = [0.0, 3.48, 5.74, 7.09, 10.60, 16.37, 20.52, 23.56, 27.73, 30.77, 36.19, 40.68, 42.96, 45.75, 46.9]
W = {"park1": 1.40, "pawl": 9.84, "cam": 11.74, "notched": 13.36, "output": 15.12, "drop": 16.30, "notch": 16.96,
     "highway": 20.64, "bounce": 24.64, "catches": 27.92, "few": 29.5, "refuse": 33.28, "neutral": 34.84,
     "chip": 38.40, "hill": 42.38, "no": 44.62}
PL = Vector((0.0, 0.8, 1.15))      # park lock gear centre
SH = Vector((1.05, -0.25, 0.0))    # shifter console
DP = Vector((-1.2, 0.45, 1.5))     # dash display


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def build(ll, sc, ctx):
    hdr = os.path.join(ctx["assets"], "lab.hdr")
    ll.world_hdri(sc, strength=0.3, path=hdr) if os.path.exists(hdr) else ll.world_hdri(sc, "interior", 0.12)
    ll.build_latch_lab(ctx["font"])
    ll.lab_lights((0, 0.6, 1.1))
    ll.area("mech_key", (-1.0, -1.6, 2.2), tuple(PL), 1.0, 120, (1, 0.95, 0.88))
    st = {"ll": ll, "sc": sc}
    st["lock"], st["P"] = ll.build_park_lock(tuple(PL))
    st["lock_b"], st["Pb"] = ll.build_park_lock(tuple(PL), chipped=True)
    st["shifter"], st["lever"] = ll.build_shifter(tuple(SH), ctx["font"])
    st["disp"], st["D"] = ll.build_display(tuple(DP), ctx["font"], [
        ("s60", "60 MPH", 0.15, "amber_glow", (0, 0.08)), ("k97", "(97 KM/H)", 0.065, "white_glow", (0, -0.04)),
        ("s3", "3 MPH", 0.15, "amber_glow", (0, 0.08)), ("k5", "(5 KM/H)", 0.065, "white_glow", (0, -0.04)),
        ("gD", "D", 0.11, "white_glow", (0, -0.15)), ("gP", "P", 0.11, "amber_glow", (0, -0.15)),
        ("gN", "N", 0.11, "cyan_glow", (0, -0.15))])
    st["rivet"], st["J"] = ll.build_rivet("stand", font_path=ctx["font"])
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens, fstop, roll_deg)
SHOTS = [
    (S[0],  "dash",     (-1.0, -0.75, 1.58), (-1.05, -0.62, 1.56), (-1.2, 0.45, 1.5), (-1.2, 0.45, 1.5), 50, 2.8, 0),
    (1.15,  "shift",    (0.75, -0.75, 1.35), (0.82, -0.6, 1.3), (1.05, -0.25, 1.0), (1.05, -0.25, 1.0), 45, 2.8, 0),
    (S[1],  "brace",    (0.3, -3.4, 1.4), (0.2, -3.0, 1.35), (0.4, 0.2, 1.05), (0.4, 0.2, 1.05), 36, 4.0, 0),
    (S[2],  "shrug",    (0.9, -2.2, 1.35), (0.85, -1.95, 1.33), (1.45, 0.1, 1.15), (1.45, 0.1, 1.15), 45, 3.2, 0),
    (S[3],  "intro",    (-0.2, -2.6, 1.3), (-0.1, -1.8, 1.25), (0.0, 0.8, 1.2), (-0.15, 0.8, 1.35), 40, 5.6, 0),
    (S[4],  "cam",      (0.75, -0.55, 1.75), (0.6, -0.5, 1.7), (0.3, 0.72, 1.55), (0.15, 0.72, 1.52), 50, 4.0, 0),
    (13.2,  "shaft",    (-0.9, -1.35, 1.0), (-0.75, -1.25, 1.05), (0.0, 0.7, 1.15), (0.0, 0.7, 1.15), 40, 5.6, 0),
    (S[5],  "drop",     (-0.35, -0.65, 1.5), (-0.3, -0.55, 1.48), (-0.06, 0.72, 1.4), (-0.06, 0.72, 1.4), 60, 4.0, 0),
    (18.2,  "locked",   (0.25, -1.55, 1.2), (0.1, -1.5, 1.2), (0.0, 0.8, 1.2), (0.0, 0.8, 1.2), 42, 5.6, 0),
    (S[6],  "fast",     (-0.55, -1.2, 0.75), (-0.4, -1.1, 0.8), (0.0, 0.8, 1.15), (0.0, 0.8, 1.15), 35, 5.6, 0),
    (22.0,  "dash60",   (-1.05, -0.7, 1.55), (-1.1, -0.6, 1.55), (-1.2, 0.45, 1.5), (-1.2, 0.45, 1.5), 50, 2.8, 0),
    (S[7],  "bounce",   (-0.3, -0.6, 1.55), (-0.2, -0.55, 1.5), (-0.06, 0.72, 1.4), (-0.06, 0.72, 1.4), 60, 4.0, 0),
    (S[8],  "dash3",    (-1.05, -0.7, 1.55), (-1.1, -0.6, 1.55), (-1.2, 0.45, 1.5), (-1.2, 0.45, 1.5), 50, 2.8, 0),
    (28.6,  "catch",    (-0.35, -0.65, 1.5), (-0.3, -0.55, 1.48), (-0.06, 0.72, 1.4), (-0.06, 0.72, 1.4), 60, 4.0, 0),
    (S[9],  "electric", (0.75, -0.7, 1.4), (0.8, -0.6, 1.35), (1.05, -0.25, 1.0), (1.05, -0.25, 1.0), 45, 2.8, 0),
    (W["refuse"] - 0.2, "dashN", (-1.0, -0.72, 1.6), (-1.1, -0.62, 1.55), (-1.2, 0.45, 1.45), (-1.2, 0.45, 1.45), 50, 2.8, 0),
    (S[10], "warn",     (1.0, -2.3, 1.35), (0.95, -2.0, 1.33), (1.45, 0.1, 1.2), (1.45, 0.1, 1.2), 45, 3.2, 0),
    (38.2,  "chipped",  (-0.3, -0.6, 1.5), (-0.25, -0.52, 1.46), (-0.06, 0.72, 1.4), (-0.06, 0.72, 1.4), 60, 4.0, 0),
    (S[11], "hill",     (0.6, -1.7, 1.45), (0.4, -1.6, 1.4), (0.0, 0.8, 1.2), (0.0, 0.8, 1.2), 40, 5.6, -9),
    (S[12], "hero",     (-0.7, -1.0, 1.65), (-0.3, -1.15, 1.6), (-0.15, 0.75, 1.45), (-0.15, 0.75, 1.45), 55, 3.2, 0),
    (S[13], "outro",    (0.6, -3.2, 1.35), (0.65, -2.85, 1.33), (0.9, 0.3, 1.1), (0.9, 0.3, 1.1), 38, 4.0, 0),
]
PAWL_UP = 16.0     # resting lift (deg) when not in Park
PAWL_TIP = 8.5     # lift where the pawl tooth rides on the gear teeth


def gear_angle(t, pitch):
    """Gear rotation (rad) as a function of time; multiples of pitch = a notch under the pawl."""
    slow, fast = 0.35, 2 * math.pi * 0.62
    if t < W["drop"] + 0.66:                            # creeping at walking pace, stops in a notch at 'notch'
        stop = W["drop"] + 0.66
        return -pitch * 0.0 - slow * max(0.0, stop - t) * ease(min(1.0, (stop - t) / 0.4) + 0.0) if t < stop else 0.0
    if t < S[6]:
        return 0.0                                      # locked
    if t < W["catches"]:
        return fast * (t - S[6])                        # highway speed
    # slowing down to a crawl, then caught by the pawl in the next notch after 'few'
    base = fast * (W["catches"] - S[6])
    lock_t = W["few"] + 0.15
    dt = t - W["catches"]; T = lock_t - W["catches"]
    v0, v1 = fast, 0.0
    a = base + v0 * min(dt, T) - 0.5 * (v0 / T) * min(dt, T) ** 2
    end = base + 0.5 * v0 * T
    k = math.ceil(end / pitch) * pitch                  # snap into the next notch
    if t < lock_t:
        return a + (k - end) * ease(dt / T)
    if t < S[10]:
        return k
    # chipped pawl grinding (s11) and creeping on a hill (s12)
    if t < S[11]:
        return k + fast * 0.55 * (t - S[10])
    k2 = k + fast * 0.55 * (S[11] - S[10])
    if t < S[12]:
        return k2 + 0.6 * (t - S[11])
    return k2 + 0.6 * (S[12] - S[11])


def pawl_lift(t, gear, pitch):
    """Pawl lift in degrees."""
    if t < W["cam"] + 0.25:
        return PAWL_UP
    if t < W["drop"]:                                   # cam pushes it down onto the (still) gear
        return PAWL_UP + (PAWL_TIP - PAWL_UP) * ease((t - W["cam"] - 0.25) / 1.2)
    ph = (gear / pitch) % 1.0                           # 0 = notch under the tooth
    ride = PAWL_TIP + 3.0 * abs(math.sin(math.pi * ph))  # rides over each tooth and slaps back
    if t < S[6]:
        return PAWL_TIP * (1 - ease((t - W["drop"]) / 0.55)) if t > W["drop"] else PAWL_TIP
    if t < W["few"] + 0.15:
        return ride
    if t < S[10]:
        return 0.0
    return ride * 0.75


def animate(st, t):
    ll, J = st["ll"], st["J"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop, roll = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    u = (t - start) / max(end - start, 1e-6); e = ease(u)
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    cam = st["cam"]; cam.location = loc
    q = (tgt - loc).to_track_quat("-Z", "Y")
    if roll:
        from mathutils import Quaternion
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_euler = q.to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length

    broken = name in ("chipped", "hill")
    ll.show(st["lock"], not broken); ll.show(st["lock_b"], broken)
    for key, P in (("P", st["P"]), ("Pb", st["Pb"])):
        g = gear_angle(t, P["pitch"])
        P["spin"].rotation_euler = (0, g, 0)
        P["pawl"].rotation_euler = (0, -math.radians(pawl_lift(t, g, P["pitch"])), 0)
        cx = 0.45 if t < W["cam"] else 0.45 - 0.2 * ease((t - W["cam"]) / 0.9)
        if t >= S[10]:
            cx = 0.25
        P["cam"].location = (cx, -0.075, 0.46)

    # shifter lever: D -> P on "Park" (s1); P on later shots
    if t < W["park1"] - 0.15:
        gear = "D"
    else:
        gear = "P"
    ang = ll.SHIFT_ANGLE["D"] + (ll.SHIFT_ANGLE["P"] - ll.SHIFT_ANGLE["D"]) * ease((t - W["park1"] + 0.15) / 0.35)
    if name == "electric":
        ang = ll.SHIFT_ANGLE["P"] + 3 * math.sin(t * 9) * math.exp(-2 * max(0, t - S[9]))
    st["lever"].rotation_euler = (math.radians(ang), 0, 0)

    # dash display
    D = st["D"]
    spd3 = W["catches"] <= t < S[9]
    for k in D:
        ll.show(D[k], False)
    ll.show(D["s3" if spd3 else "s60"], True); ll.show(D["k5" if spd3 else "k97"], True)
    if name in ("dashN",) and t > W["neutral"] - 0.1:
        ll.show(D["gN"], True)
    elif name == "dashN":
        ll.show(D["gP"], (t * 4) % 1 < 0.55)            # blinking: request refused
    elif t < W["park1"]:
        ll.show(D["gD"], True)
    else:
        ll.show(D["gP"], True)

    # Rivet
    R = st["rivet"]
    spots = {"brace": ((1.55, 0.15, 0), -20, "duck"), "shrug": ((1.55, 0.15, 0), -20, "shrug"),
             "warn": ((1.55, 0.15, 0), -20, {"shoulder_R": (-95, -10, 0), "elbow_R": (-60, 0, 0), "head": (0, 0, -8)}),
             "hill": ((1.15, 0.6, 0), -55, "peek"), "outro": ((1.2, 0.35, 0), -18, "wave"),
             "intro": ((1.15, 0.5, 0), -35, "present")}
    p, rz, pose = spots.get(name, ((1.55, 0.15, 0), -20, "stand"))
    R.location = p; R.rotation_euler = (0, 0, math.radians(rz))
    extra = {"head": (2 * math.sin(t * 2.2), 0, 0)}
    if name == "outro":
        extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    if name == "warn":
        extra["wrist_R"] = (0, 0, 25 * math.sin(t * 10))
    ll.set_pose(J, pose, extra)
