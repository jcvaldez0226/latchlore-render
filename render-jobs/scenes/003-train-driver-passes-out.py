"""003 What if a train driver passes out? Locomotive on open track (exterior) + cab interior with Rivet as the engineer."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 3.38, 6.47, 8.58, 12.70, 16.52, 19.31, 24.66, 30.28, 33.82, 38.68, 41.14, 45.97, 47.0]
W = {"passes": 0.92, "knows": 5.6, "pedal": 7.92, "hold": 9.32, "slipped": 10.76, "brakes": 11.5, "rest": 13.24,
     "alerter": 18.52, "throttle": 20.82, "handle": 21.7, "horn": 22.56, "resets": 23.6, "forty": 27.64,
     "nothing": 30.34, "alarm": 31.6, "response": 34.18, "cuts": 35.36, "penalty": 36.88, "stop": 40.4, "blind": 45.06}
FZ = 1.2                     # cab floor height
FRONT = 1.8                  # loco nose
V = 5.5                      # on-screen track speed (m/s), slowed so ties don't strobe at 24 fps
T_BRAKE, T_STOP = W["penalty"], W["stop"]


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def dist(t):
    """Distance travelled (m): constant speed, then a smooth stop between penalty and stop."""
    if t < T_BRAKE:
        return V * t
    T = T_STOP - T_BRAKE; d0 = V * T_BRAKE
    x = min(t - T_BRAKE, T)
    return d0 + V * x - 0.5 * (V / T) * x * x


def speed_mph(t):
    if t < T_BRAKE:
        return 60.0
    return max(0.0, 60.0 * (1 - (t - T_BRAKE) / (T_STOP - T_BRAKE)))


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    lab = os.path.join(ctx["assets"], "lab.hdr")
    if os.path.exists(sky):
        ll.world_hdri(sc, strength=0.9, path=sky)
    elif os.path.exists(lab):
        ll.world_hdri(sc, strength=0.6, path=lab)
    else:
        ll.world_hdri(sc, "courtyard", 0.9)
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(2.5); sun.color = (1.0, 0.95, 0.86)
    so = ll.link(bpy.data.objects.new("sun", sun)); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    st = {"ll": ll, "sc": sc}
    st["track"], st["scroll"] = ll.build_track()
    st["loco"], st["L"] = ll.build_locomotive(FRONT, FZ, ctx["font"])
    st["cab"], st["C"] = ll.build_cab_interior((0, 0, FZ), ctx["font"], os.path.join(ctx["brand"], "dial-psi.png"))
    ll.area("cab_key", (0.9, 0.9, FZ + 2.3), (0, 0.2, FZ + 1.1), 0.8, 60, (1, 0.93, 0.85))
    ll.area("cab_fill", (-0.9, -0.9, FZ + 1.9), (0, 0.4, FZ + 1.0), 0.9, 25, (0.75, 0.85, 1))
    st["rivet"], st["J"] = ll.build_rivet("seated", loc=(0, 0.0, FZ - 0.36 + 0.02), rot_z=180, font_path=ctx["font"])
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


Z = FZ
# (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0],  "ext_run",   (1.6, 14.0, 0.45), (1.5, 12.5, 0.5), (0.0, 0.0, 2.2), (0.0, 0.0, 2.2), 40, None),
    (1.55,  "slump",     (0.75, 0.95, Z + 1.55), (0.7, 0.85, Z + 1.5), (0.0, 0.05, Z + 1.1), (0.0, 0.05, Z + 1.05), 35, 2.8),
    (S[1],  "window",    (0.45, -0.55, Z + 1.55), (0.4, -0.35, Z + 1.5), (0.0, 8.0, Z + 0.9), (0.0, 8.0, Z + 0.9), 32, None),
    (4.85,  "desk",      (-0.15, 0.45, Z + 1.35), (-0.05, 0.5, Z + 1.32), (0.0, 1.0, Z + 0.95), (0.0, 1.0, Z + 0.95), 35, 2.8),
    (S[2],  "pedal",     (0.8, 0.3, Z + 0.4), (0.75, 0.35, Z + 0.36), (-0.1, 0.5, Z + 0.1), (-0.1, 0.5, Z + 0.1), 35, 2.8),
    (S[3],  "pedal2",    (-0.8, 0.25, Z + 0.45), (-0.75, 0.3, Z + 0.4), (-0.1, 0.45, Z + 0.15), (-0.1, 0.45, Z + 0.15), 35, 2.8),
    (W["brakes"] - 0.05, "shoe", (2.0, -1.2, 0.55), (1.9, -1.05, 0.55), (0.75, -0.3, 0.5), (0.75, -0.3, 0.5), 45, 2.8),
    (S[4],  "rest",      (0.95, 0.4, Z + 0.7), (0.9, 0.45, Z + 0.85), (-0.05, 0.3, Z + 0.45), (-0.02, 0.2, Z + 0.75), 30, 2.8),
    (S[5],  "alerter",   (0.1, 0.55, Z + 1.3), (0.05, 0.62, Z + 1.27), (0.0, 1.15, Z + 1.12), (0.0, 1.15, Z + 1.12), 40, 2.8),
    (S[6],  "controls",  (0.1, 0.2, Z + 1.75), (-0.05, 0.25, Z + 1.7), (0.0, 0.95, Z + 0.95), (0.0, 0.95, Z + 0.95), 24, 4.0),
    (S[7],  "readout",   (0.0, 0.6, Z + 1.3), (0.02, 0.66, Z + 1.28), (0.02, 1.15, Z + 1.12), (0.02, 1.15, Z + 1.12), 38, 2.8),
    (S[8],  "alarm",     (0.85, -0.35, Z + 1.6), (0.75, -0.25, Z + 1.55), (0.0, 1.0, Z + 1.1), (0.0, 1.0, Z + 1.1), 30, 4.0),
    (31.5,  "light",     (0.1, 0.62, Z + 1.27), (0.08, 0.68, Z + 1.25), (0.0, 1.15, Z + 1.14), (0.0, 1.15, Z + 1.14), 45, 2.8),
    (S[9],  "cut",       (-0.75, 0.3, Z + 1.35), (-0.7, 0.4, Z + 1.32), (-0.3, 0.95, Z + 0.98), (-0.3, 0.95, Z + 0.98), 35, 2.8),
    (36.35, "gauge",     (0.52, 0.72, Z + 1.38), (0.55, 0.78, Z + 1.36), (0.62, 1.12, Z + 1.33), (0.62, 1.12, Z + 1.33), 45, 2.8),
    (S[10], "shoe2",     (2.0, -1.2, 0.55), (1.9, -1.05, 0.55), (0.75, -0.3, 0.5), (0.75, -0.3, 0.5), 45, 2.8),
    (39.75, "ext_stop",  (2.3, 11.0, 0.6), (2.2, 10.5, 0.6), (0.0, 0.0, 2.0), (0.0, 0.0, 2.0), 35, None),
    (S[11], "safe",      (0.75, 0.95, Z + 1.55), (0.6, 0.9, Z + 1.5), (0.0, 0.05, Z + 1.1), (0.0, 0.1, Z + 1.1), 32, 2.8),
    (S[12], "outro",     (0.6, 1.0, Z + 1.45), (0.55, 0.95, Z + 1.45), (0.0, 0.0, Z + 1.2), (0.0, 0.0, Z + 1.2), 30, 2.8),
]
INTERIOR = {"slump", "window", "desk", "pedal", "pedal2", "rest", "alerter", "controls", "readout", "alarm", "light", "cut", "gauge", "safe", "outro"}


def animate(st, t):
    ll, J, C, L = st["ll"], st["J"], st["C"], st["L"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    u = (t - start) / max(end - start, 1e-6); e = ease(u)
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length
    # motion: track scrolls toward -Y, wheels turn
    d = dist(t)
    st["scroll"].location = (0, -(d % 12.0), 0)
    for w in L["wheels"]:
        w.rotation_euler = (d / 0.5, 0, 0)
    # cab interior only inside (the shell hides the camera otherwise)
    inside = name in INTERIOR
    ll.show(st["cab"], inside)
    for o in st["loco"].children:
        if o.name.startswith(("cab", "windshield", "side_win", "nose", "hood", "stripe")):
            o.hide_render = inside
    # brake shoe: applied after 'brakes' (pedal flashback) and after 'penalty'
    braking = (W["brakes"] <= t < S[4]) or (t >= T_BRAKE and t < T_STOP + 0.6)
    L["shoe"].location.y = FRONT - 3.6 + 1.1 + (0.54 if braking else 0.6)
    L["shoe_hot"].hide_render = not braking
    # controls
    thr = 0.0
    for k in ("throttle",):
        if W[k] <= t < W[k] + 0.6:
            thr = math.sin(math.pi * (t - W[k]) / 0.6) * 12
    thr_base = -18 if t < W["cuts"] else -18 + 36 * ease((t - W["cuts"]) / 0.3)   # cut to idle
    C["throttle"].rotation_euler = (math.radians(thr_base + thr), 0, 0)
    brk = 25 * math.sin(math.pi * min(1, max(0, (t - W["handle"]) / 0.6))) if W["handle"] <= t < W["handle"] + 0.6 else 0
    C["brake"].rotation_euler = (0, 0, math.radians(brk))
    hrn = -25 * math.sin(math.pi * min(1, max(0, (t - W["horn"]) / 0.5))) if W["horn"] <= t < W["horn"] + 0.5 else 0
    C["horn"].rotation_euler = (math.radians(hrn), 0, 0)
    # alerter light flashes from 'alarm' until the stop
    flashing = W["alarm"] <= t < T_STOP + 0.8 and (t * 3) % 1 < 0.55
    C["al_on"].hide_render = not flashing; C["al_off"].hide_render = flashing
    # timer readout: resets to 40 at each control touch, counts down (compressed) before the alarm
    if t < W["throttle"]:
        body = ""
    elif t < W["nothing"]:
        body = "40 s"
    elif t < W["alarm"] - 0.1:
        body = f"{max(0, round(40 * (1 - (t - W['nothing']) / (W['alarm'] - 0.1 - W['nothing'])))):d} s"
    else:
        body = "0 s"
    C["timer"].data.body = body
    mph = speed_mph(t)
    C["spd"].data.body = f"{mph:.0f} MPH"; C["kmh"].data.body = f"({mph * 1.609:.0f} KM/H)"
    if "needle" in C:
        p = 0.56 if t < T_BRAKE else 0.56 - 0.2 * ease((t - T_BRAKE) / 1.2)
        C["needle"].rotation_euler = (0, math.radians(-135 + 270 * p), 0)
    # Rivet: alert in the flashback (pedal held / controls), slumped otherwise
    awake = name in ("pedal", "pedal2", "controls") or (name == "outro") or (t < W["passes"] + 0.3)
    pose = "seated" if awake else "slumped"
    extra = {"head": (2 * math.sin(t * 2.2), 0, 0)} if awake else {"head": (1.2 * math.sin(t * 0.8), 0, 0)}
    if name == "slump":                                  # passes out on camera
        k = ease((t - W["passes"] - 0.3) / 0.8)
        P0, P1 = ll.RIVET_POSES["seated"], ll.RIVET_POSES["slumped"]
        pose = {n: tuple(a + (b - a) * k for a, b in zip(P0.get(n, (0, 0, 0)), P1.get(n, (0, 0, 0)))) for n in set(P0) | set(P1)}
    if name == "outro":
        pose = dict(ll.RIVET_POSES["seated"]); pose.update({"shoulder_R": (0, -125, 0), "elbow_R": (0, -45, 0)})
        extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    ll.set_pose(J, pose, extra)
    # foot on the dead man's pedal: held in the flashback and while slumped (resting weight); off after 'slipped'
    lifted = W["slipped"] <= t < S[4]
    press = 0.0 if lifted else 1.0
    C["pedal_piv"].rotation_euler = (math.radians(-(24 - 20 * press)), 0, 0)
    bpy.context.view_layer.update()
    tgt_w = C["pedal_piv"].matrix_world @ Vector((0, -0.12, 0.114))
    if lifted:
        tgt_w = tgt_w + Vector((0, -0.12, 0.16 * ease((t - W["slipped"]) / 0.3)))
    hip = J["hip_R"].matrix_world.translation
    ll.leg_ik(J, "R", (tgt_w.x, 2 * hip.y - tgt_w.y, tgt_w.z), foot_pitch=-8)
