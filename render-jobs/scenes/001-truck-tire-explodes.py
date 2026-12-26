"""001 Why do truck tires explode? Latch Lab, wheel on a stand (center), inflation cage bay (screen left)."""
import os, math
import bpy
from mathutils import Vector

# sentence start times from vo_marks.json
S = [0.0, 1.83, 6.53, 8.75, 11.44, 15.58, 19.58, 22.78, 26.72, 28.26, 32.94, 35.80, 38.30, 39.55, 40.85, 42.54, 46.9]
#     s1   s2    s3    s4    s5     s6     s7     s8     s9     s10    s11    s12    s13a   s13b   s13c   s14    end
WC = Vector((0.0, 0.6, 0.95))      # wheel on the stand
CG = Vector((-2.5, 0.9, 0.0))      # cage bay
CW = CG + Vector((0, 0, 0.53))     # wheel inside the cage


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def build(ll, sc, ctx):
    hdr = os.path.join(ctx["assets"], "lab.hdr")
    ll.world_hdri(sc, strength=0.3, path=hdr) if os.path.exists(hdr) else ll.world_hdri(sc, "interior", 0.12)
    ll.build_latch_lab(ctx["font"])
    ll.lab_lights((0, 0.5, 1.1))
    ll.area("cage_key", (-3.4, -2.2, 3.0), tuple(CW), 1.6, 160, (1, 0.95, 0.88))
    st = {"ll": ll, "sc": sc}
    st["stand"] = ll.build_wheel_stand((WC.x, WC.y, 0))
    st["full"], _ = ll.build_wheel(cutaway=False, loc=tuple(WC))
    st["cut"], st["anchors"] = ll.build_wheel(cutaway=True, loc=tuple(WC))
    st["xray"], _ = ll.build_wheel(cutaway=False, xray=True, loc=tuple(WC))
    st["cage"] = ll.build_tire_cage(tuple(CG))
    st["caged"], _ = ll.build_wheel(cutaway=False, loc=tuple(CW))
    for k in ("full", "xray", "caged"):
        st[k + "_ring"] = next(o for o in st[k].children if o.name.startswith("lock_ring"))
    st["gauge"] = ll.build_gauge(os.path.join(ctx["brand"], "dial-psi.png"), (WC.x - 0.62, WC.y - 0.25, 1.42), value=0.0, scale=1.25, face=(-6, 0, 16))
    st["needle"] = next(o for o in st["gauge"].children if o.name.startswith("needle_pivot"))
    st["hose"] = ll.build_hose([(-3.9, 3.2, 1.3), (-3.6, 2.2, 0.25), (-3.2, 1.0, 0.06), (CW.x + 0.42, CW.y - 0.2, 0.10), (CW.x + 0.16, CW.y - 0.02, CW.z - 0.27)])
    st["chuck"] = ll.cyl("chuck", 0.022, 0.07, "amber_paint", loc=(CW.x + 0.15, CW.y - 0.015, CW.z - 0.285))
    st["chuck"].rotation_euler = (0, math.radians(60), 0)
    st["reg"] = ll.build_gauge(os.path.join(ctx["brand"], "dial-psi.png"), (-3.9, 3.25, 1.45), value=0.64, scale=1.0)
    st["strip"] = ll.danger_strip((CG.x, CG.y, 0.004), length=4.2, width=0.8)
    st["rivet"], st["J"] = ll.build_rivet("stand", font_path=ctx["font"])
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# shot table: (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0], "hook",    (0.9, -3.6, 1.35), (0.7, -3.1, 1.3),  (0.35, 0.6, 1.05), (0.35, 0.6, 1.05), 38, 4.0),
    (S[1], "gauge",   (-0.35, -1.15, 1.5), (-0.5, -0.95, 1.47), (-0.6, 0.35, 1.42), (-0.6, 0.35, 1.42), 60, 4.0),
    (S[2], "cutaway", (0.6, -1.5, 1.5), (0.45, -1.3, 1.5),  (-0.13, 0.6, 1.2), (-0.1, 0.6, 1.22), 50, 8),
    (S[3], "xray",    (-1.7, -1.6, 1.25), (-1.2, -1.9, 1.2), (0.0, 0.6, 0.95), (0.0, 0.6, 0.95), 45, None),
    (S[4], "seat",    (-1.5, -0.7, 1.1), (-1.25, -0.6, 1.05), (-0.1, 0.6, 0.95), (-0.1, 0.6, 0.95), 50, None),
    (S[5], "peek",    (-1.6, -1.3, 1.25), (-1.35, -1.1, 1.2), (0.0, 0.6, 1.0), (0.0, 0.6, 1.0), 45, 4.0),
    (S[6], "letgo",   (-0.1, -3.0, 1.3), (-0.4, -3.3, 1.35), (0.0, 0.6, 1.0), (-0.5, 0.6, 1.0), 38, None),
    (S[7], "cage",    (-1.2, -2.7, 1.6), (-1.6, -2.4, 1.45), (-2.5, 0.9, 0.7), (-2.5, 0.9, 0.7), 40, 5.6),
    (S[8], "catch",   (-3.9, -1.2, 0.95), (-3.8, -1.1, 0.95), (-2.75, 0.9, 0.6), (-2.75, 0.9, 0.6), 45, None),
    (S[9], "rated",   (-3.3, -0.9, 1.5), (-3.0, -1.0, 1.35), (-2.6, 0.9, 0.9), (-2.6, 0.9, 0.85), 55, 4.0),
    (S[10], "chuck",  (-1.7, 0.9, 0.42), (-1.78, 0.9, 0.36), (-2.35, 0.885, 0.25), (-2.35, 0.885, 0.25), 35, 2.8),
    (S[11], "side",   (-2.4, -4.4, 2.3), (-2.4, -4.0, 2.1), (-2.5, 0.6, 0.6), (-2.5, 0.6, 0.6), 30, None),
    (S[12], "one_ring", (-3.6, -0.6, 0.75), (-3.5, -0.5, 0.75), (-2.63, 0.9, 0.53), (-2.63, 0.9, 0.53), 60, 4.0),
    (S[13], "one_cage", (-3.9, -2.2, 1.5), (-3.8, -2.1, 1.45), (-2.5, 0.9, 0.7), (-2.5, 0.9, 0.7), 40, None),
    (S[14], "one_step", (-2.4, -4.0, 1.5), (-2.4, -3.8, 1.45), (-2.2, 0.2, 0.95), (-2.2, 0.2, 0.95), 35, None),
    (S[15], "outro",  (0.2, -3.4, 1.3), (0.3, -3.0, 1.3),  (0.35, 0.5, 1.15), (0.35, 0.5, 1.15), 38, 4.0),
]


def animate(st, t):
    ll, J = st["ll"], st["J"]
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
    # which wheel is on the stand
    on = {"full": name in ("hook", "gauge", "peek", "letgo", "outro"), "cut": name == "cutaway", "xray": name in ("xray", "seat")}
    for k, v in on.items():
        ll.show(st[k], v)
    ll.show(st["gauge"], name in ("gauge", "cutaway"))
    bay = name in ("cage", "catch", "rated", "chuck", "side", "one_ring", "one_cage", "one_step")
    for k in ("cage", "caged", "hose", "chuck", "reg"):
        ll.show(st[k], bay)
    ll.show(st["stand"], not bay)
    if bay:
        ll.show(st["full"], False)
    ll.show(st["strip"], name in ("side", "one_step"))
    st["needle"].rotation_euler = (0, math.radians(-135 + 270 * 0.64 * ease((t - S[1]) / 2.6)), 0)
    # lock rings (local Z is the axle; the ring leaves toward -Z local = world -X)
    for k in ("full", "xray", "caged"):
        st[k + "_ring"].location = (0, 0, 0); st[k + "_ring"].rotation_euler = (0, 0, 0)
    if name == "seat":                       # ring slides on and seats
        st["xray_ring"].location = (0, 0, -0.32 * (1 - ease(u * 1.6)))
    if name == "peek":                       # not fully seated: cocked and creeping
        st["full_ring"].rotation_euler = (math.radians(3.5), 0, 0)
        st["full_ring"].location = (0, 0, -0.012 - 0.01 * u + 0.002 * math.sin(t * 40))
    if name == "letgo":
        d = max(0.0, t - (S[6] + 0.55))
        st["full_ring"].location = (0, 0, -min(6.0 * d, 4.1)); st["full_ring"].rotation_euler = (d * 9, d * 4, 0)
    if name in ("catch", "rated", "chuck", "side", "one_ring", "one_cage", "one_step"):
        d = max(0.0, t - (S[8] + 0.25)) if name == "catch" else 1.0
        z = min(9.0 * d, 0.215)              # stops against the cage bars
        wob = 0.012 * math.exp(-6 * max(d - 0.03, 0)) * math.sin(60 * d) if name == "catch" else 0.0
        st["caged_ring"].location = (0, 0, -(z + wob)); st["caged_ring"].rotation_euler = (math.radians(6), 0, 0)
    # Rivet
    bob = {"head": (2 * math.sin(t * 2.2), 0, 0)}
    R = st["rivet"]
    spots = {"hook": ((0.95, 0.5, 0), -18, "present"), "gauge": ((0.95, 0.5, 0), -18, "present"), "cutaway": ((1.6, 0.9, 0), -18, "stand"),
             "xray": ((1.7, 1.2, 0), -20, "stand"), "seat": ((1.7, 1.2, 0), -20, "stand"), "peek": ((0.35, 1.35, 0), -40, {"head": (16, 0, 0), "shoulder_R": (-12, -12, 0), "shoulder_L": (-12, 12, 0)}),
             "letgo": ((0.85, 0.1, 0), 10, "duck"), "cage": ((-1.3, 1.5, 0), 70, "present"), "catch": ((-1.3, -0.4, 0), 40, "stand"),
             "rated": ((-1.3, -0.4, 0), 40, "stand"), "chuck": ((-1.2, -0.6, 0), 40, "stand"), "side": ((-2.3, -0.75, 0), 0, "side"),
             "one_ring": ((-2.3, -0.75, 0), 0, "side"), "one_cage": ((-2.3, -0.75, 0), 0, "side"), "one_step": ((-2.3, -0.75, 0), 0, "thumbs"),
             "outro": ((0.55, 0.3, 0), -14, "wave")}
    p, rz, pose = spots[name]
    if name == "letgo" and t < S[6] + 0.5:
        pose = "peek"
    if name == "one_step":
        p = (p[0] + 0.0, p[1] - 0.35 * ease(u * 2), 0)
    R.location = p; R.rotation_euler = (0, 0, math.radians(rz))
    extra = dict(bob)
    if name == "outro":
        extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    ll.set_pose(J, pose, extra)
