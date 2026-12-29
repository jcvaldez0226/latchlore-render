"""019 What happens when the oxygen masks drop on a plane? Hook in an airplane cabin (005 cabin moved to AC_LOC, new
passenger service units with mask doors, masks on tubes, a chemical generator in each box): Rivet sits in an aisle
seat, the masks drop. Mechanism in the Latch Lab on a giant cut-open chemical oxygen generator (pin + lanyard,
spring striker, percussion cap, sodium chlorate core that burns from one end, filter, tube to a giant mask, oxygen
dots). Exterior shots: cabin altitude climbing, then the emergency descent. No human: Rivet is the passenger."""
import os, math
import bpy
from mathutils import Vector, Matrix

S = [0.15, 3.948, 5.468, 11.375, 13.197, 14.751, 17.498, 20.961, 24.929, 26.801, 29.139, 33.773, 37.714, 42.477, 44.126, 51.6]
W = {"dropped": 1.36, "tank": 2.50, "thin": 6.64, "14k": 7.36, "pop": 9.32, "more": 11.72, "seats": 12.44,
     "pull": 13.28, "tug": 14.82, "pin": 15.42, "canister": 16.48, "striker": 18.16, "snaps": 18.46, "fires": 19.58,
     "cap": 20.28, "ignites": 21.04, "sodium": 22.10, "oxygen": 23.98, "starts": 25.14, "stopped": 26.02,
     "flows": 26.86, "12": 27.54, "minutes": 28.38, "hotter": 29.96, "500": 30.60, "burning": 32.14, "normal": 33.02,
     "first": 34.38, "thin2": 35.08, "knock": 35.88, "pilots": 38.32, "dive": 38.58, "10k": 39.54, "breathe": 41.22,
     "buy": 43.02, "tug2": 44.16, "spark": 45.48, "air": 47.0, "follow": 48.96}
ROW_X, SEAT_Y = 2.4, -0.42          # Rivet's seat (cabin local): left side (y<0), aisle seat, row at x=2.4
POSE_SEAT = {"hip_R": (-88, 0, 0), "knee_R": (88, 0, 0), "hip_L": (-88, 0, 0), "knee_L": (88, 0, 0)}


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def a(x, y, z):
    from ll import AC_LOC
    return (AC_LOC[0] + x, AC_LOC[1] + y, AC_LOC[2] + z)


def g(x, y, z):
    from ll import OG_LOC
    return (OG_LOC[0] + x, OG_LOC[1] + y, OG_LOC[2] + z)


def seated(**kw):
    p = dict(POSE_SEAT)
    p.update({"shoulder_R": (-40, -8, 0), "elbow_R": (-50, 0, 0), "shoulder_L": (-40, 8, 0), "elbow_L": (-50, 0, 0)})
    p.update(kw)
    return p


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.9, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "sunrise", 0.9)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights((0.0, 0.8, 1.1), 380)
    st["G"] = ll.build_giant_o2_generator(F)
    # --- airplane cabin (moved off the lab)
    st["cabin"], st["C"] = ll.build_airplane_cabin(F)
    st["cabin"].location = ll.AC_LOC
    lining = ll._flatmat("lining", "#CFCAC0", 0.55, bump=(120, 0.03))
    for x in (-6.3, 6.3):                                  # bulkheads so the open tube ends never show
        bh = ll.box("bulkhead", (0.08, 3.9, 3.2), lining, parent=st["cabin"], loc=(x, 0, 1.25))
        ll.box("bulkhead_curtain", (0.02, 0.6, 1.9), ll._flatmat("curtain", "#1A3466", 0.9), parent=st["cabin"], loc=(x - 0.05 * (x / abs(x)), 0, 0.95))
    st["D"] = ll.build_plug_door(F)
    st["D"]["hinge"].parent = st["cabin"]
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.0; sun.angle = math.radians(2.0); sun.color = (1.0, 0.95, 0.88)
    so = ll.link(bpy.data.objects.new("sun", sun)); so.rotation_euler = (math.radians(40), 0, math.radians(150))
    for k, x in enumerate((-3.0, 0.5, 3.6)):
        ll.area("cab_top%d" % k, a(x, 0, 2.9), a(x, 0, 0), 2.0, 70, (1, 0.96, 0.9))
    ll.area("cab_key", a(3.4, 0.6, 2.2), a(ROW_X, -0.6, 1.3), 1.0, 90, (1, 0.95, 0.88))
    ll.area("cab_fill", a(3.2, -1.4, 1.5), a(ROW_X, -0.3, 1.3), 0.8, 25, (0.8, 0.88, 1.0))
    # PSUs over every seat block (both sides), masks span across the three seats
    st["psus"] = []
    for sy in (-1, 1):
        for i in range(-7, 8):
            x = i * 0.8
            if abs(x) < 1.3 or abs(x) > 5.7:
                continue
            P = ll.build_psu("psu", st["cabin"], (x + 0.45, sy * 0.9, 1.93), side=-1, n_masks=4, span=0.96, rot_z=-90)
            st["psus"].append((P, x, sy))
            if sy < 0 and abs(x - ROW_X) < 0.01:
                st["P"] = P
    # Rivet (one robot, moved between the cabin seat and the lab)
    st["rivet"], st["J"] = ll.build_rivet(POSE_SEAT, loc=a(ROW_X + 0.04, SEAT_Y, -0.3), rot_z=90, font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, mm, pos):
        tags[key] = ll.text("tag_" + key, body, size, mm, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # cabin
    tag("notank", "NO TANK", 0.09, "amber_soft", a(ROW_X + 0.62, -0.5, 1.62))
    tag("masks", "4 MASKS", 0.1, "amber_soft", a(ROW_X + 0.8, -0.45, 1.72))
    tag("seats", "3 SEATS", 0.08, "white_glow", a(ROW_X + 0.8, -0.45, 1.58))
    tag("first", "YOURS FIRST", 0.075, "amber_soft", a(ROW_X + 0.22, -0.42, 1.62))
    tag("alt", "CABIN 14,000 FT", 0.34, "amber_soft", a(0.3, 4.2, 3.4))
    tag("alt_m", "(4,300 M)", 0.24, "white_glow", a(0.3, 4.2, 3.02))
    tag("dive", "35,000 FT", 0.5, "amber_soft", a(-0.6, 4.2, 3.5))
    tag("dive_m", "(10,700 M)", 0.3, "white_glow", a(-0.6, 4.2, 3.0))
    # lab
    tag("pin", "PIN", 0.1, "amber_soft", g(0.62, -0.25, 0.55))
    tag("canister", "STEEL CANISTER", 0.09, "white_glow", g(-0.15, -0.35, 0.4))
    tag("striker", "SPRING STRIKER", 0.04, "amber_soft", g(0.47, -0.3, 0.19))
    tag("cap", "CAP", 0.045, "amber_soft", g(0.40, -0.25, -0.15))
    tag("core", "SODIUM CHLORATE", 0.13, "amber_soft", g(-0.05, -0.4, 0.36))
    tag("oxygen", "OXYGEN", 0.12, "white_glow", g(-0.5, -0.5, -0.32))
    tag("nooff", "NO OFF SWITCH", 0.15, "amber_soft", g(0.05, -0.7, 0.42))
    tag("min", "12-20 MIN", 0.08, "amber_soft", g(-0.75, -0.6, 0.25))
    tag("hot", "500\u00b0F (260\u00b0C)", 0.15, "amber_soft", g(0.0, -0.45, 0.5))
    tag("smell", "BURNING SMELL = NORMAL", 0.1, "white_glow", g(0.0, -0.45, -0.38))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


R_ = (ROW_X, SEAT_Y)
# (start, name, cam0, cam1, target0, target1, lens)
SHOTS = [
    (S[0],  "hook",    a(3.1, 0.32, 1.55), a(3.05, 0.28, 1.52), a(2.45, -0.45, 1.15), a(2.45, -0.45, 1.2), 20),
    (1.95,  "tank",    a(3.05, 0.25, 1.25), a(3.0, 0.2, 1.22), a(2.85, -0.85, 1.9), a(2.85, -0.85, 1.9), 20),
    (S[1],  "where",   a(3.05, 0.3, 1.45), a(3.0, 0.26, 1.43), a(2.45, -0.45, 1.1), a(2.45, -0.45, 1.1), 20),
    (S[2],  "ext",     a(1.6, 9.5, 0.8), a(0.9, 9.0, 0.9), a(0.0, 2.0, 1.6), a(0.0, 2.0, 1.7), 30),
    (8.85,  "pop",     a(0.9, 0.0, 1.75), a(1.2, 0.0, 1.7), a(6.0, -0.2, 1.35), a(6.0, -0.2, 1.35), 22),
    (S[3],  "extra",   a(3.3, 0.35, 1.45), a(3.25, 0.3, 1.43), a(2.85, -0.9, 1.6), a(2.85, -0.9, 1.6), 20),
    (S[4],  "pull",    a(3.35, 0.4, 1.7), a(3.3, 0.35, 1.68), a(2.6, -0.42, 1.3), a(2.6, -0.42, 1.3), 22),
    (S[5],  "pin",     g(1.0, -1.25, 0.65), g(0.95, -1.15, 0.62), g(0.4, 0.0, 0.12), g(0.4, 0.0, 0.12), 28),
    (S[6],  "striker", g(0.75, -0.9, 0.25), g(0.72, -0.82, 0.24), g(0.45, 0.0, 0.0), g(0.45, 0.0, 0.0), 32),
    (S[7],  "core",    g(-0.15, -1.8, 0.55), g(-0.2, -1.7, 0.52), g(-0.15, 0.0, 0.0), g(-0.15, 0.0, 0.0), 22),
    (S[8],  "stop",    (0.6, -1.85, 1.4), (0.5, -1.75, 1.38), g(0.45, -0.3, -0.1), g(0.45, -0.3, -0.1), 24),
    (S[9],  "flows",   g(-0.55, -1.3, 0.1), g(-0.6, -1.2, 0.08), g(-0.9, 0.0, -0.2), g(-0.9, 0.0, -0.2), 28),
    (S[10], "hot",     g(0.35, -1.75, 0.4), g(0.25, -1.65, 0.38), g(0.0, 0.0, 0.0), g(0.0, 0.0, 0.0), 24),
    (S[11], "first",   a(3.1, 0.3, 1.45), a(3.05, 0.25, 1.42), a(2.5, -0.45, 1.15), a(2.5, -0.45, 1.15), 20),
    (S[12], "dive",    a(1.0, 9.6, 1.0), a(0.4, 9.2, 1.4), a(0.0, 1.5, 1.4), a(0.0, 1.5, 1.6), 30),
    (S[13], "time",    a(3.05, 0.3, 1.4), a(3.0, 0.25, 1.38), a(2.5, -0.45, 1.12), a(2.5, -0.45, 1.12), 20),
    (S[14], "hero",    (1.6, -3.1, 1.9), (0.7, -3.3, 1.8), g(-0.1, 0.0, -0.1), g(-0.1, 0.0, -0.05), 24),
    (46.6,  "outro",   a(3.15, 0.35, 1.5), a(3.1, 0.3, 1.48), a(2.45, -0.45, 1.1), a(2.45, -0.45, 1.1), 20),
]
CABIN = {"hook", "tank", "where", "ext", "pop", "extra", "pull", "first", "dive", "time", "outro"}
EXT = {"ext", "dive"}


def mask_face(st):
    """Point in front of Rivet's face plate (world)."""
    bpy.context.view_layer.update()
    h = st["J"]["head"].matrix_world
    return h @ Vector((0.0, -0.17, 0.1))


def animate(st, t):
    ll, J, G = st["ll"], st["J"], st["G"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    # emergency descent: the cabin pitches nose down (+X is the nose); exterior camera rides along
    pitch = 0.0
    if name == "dive":
        pitch = 9.0 * ease((t - W["dive"] + 0.3) / 1.2)
        rot = Matrix.Rotation(math.radians(pitch), 3, "Y")
        A = Vector(ll.AC_LOC)
        loc = A + rot @ (loc - A) + Vector((0, 0, 0)); tgt = A + rot @ (tgt - A)
        loc = loc + Vector((0, 0, 0)) ; 
    st["cabin"].rotation_euler = (0, math.radians(pitch), 0)
    cam = st["cam"]; cam.location = loc
    q = (tgt - loc).to_track_quat("-Z", "Y")
    if name == "dive":                                   # camera rolls with the airplane a little
        q = q @ Matrix.Rotation(math.radians(-pitch * 0.4), 4, "Z").to_quaternion()
    cam.rotation_euler = q.to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = False

    # --- masks: all PSUs drop together on "dropped" in the hook; in "pop" they open row by row
    drop_t = W["dropped"] - 0.25
    for P, x, sy in st["psus"]:
        if name == "pop":
            t0 = W["pop"] - 0.15 + 0.05 * abs(x - 1.6) + (0.04 if sy > 0 else 0.0)
            door, drop = ease((t - t0) / 0.25), max(0.0, (t - t0 - 0.12) / 0.6)
        elif name in ("hook",):
            door, drop = ease((t - drop_t) / 0.25), max(0.0, (t - drop_t - 0.12) / 0.6)
        elif name in ("ext",):
            door, drop = 0.0, 0.0
        else:
            door, drop = 1.0, 3.0
        ll.set_psu(P, t, door=door, drop=drop)
    Pm = st["P"]
    ll.set_psu(Pm, t, door=1.0 if name not in ("hook", "pop", "ext") else ease((t - drop_t) / 0.25) if name == "hook" else 1.0,
               drop=(max(0.0, (t - drop_t - 0.12) / 0.6) if name == "hook" else 3.0) if name != "ext" else 0.0,
               xray=False)
    # Rivet's own mask: pulled toward him, then on his face
    pose = seated()
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    if name == "hook":
        pose = seated(head=(-18 if on(t, "dropped", 0.0) else 0, 0, 0))
    elif name == "tank":
        pose = seated(head=(-28, 0, 0))
    elif name == "where":
        pose = seated(shoulder_R=(0, -40, 0), elbow_R=(-110, 0, 30), shoulder_L=(0, 40, 0), elbow_L=(-110, 0, -30), head=(0, 10, 0))
    elif name == "pull":
        pose = seated(shoulder_L=(-125, 6, 0), elbow_L=(-30, 0, 0), head=(-14, 0, 0))
    elif name in ("first", "time"):
        pose = seated(shoulder_R=(-60, -28, 0), elbow_R=(-118, 0, 0), shoulder_L=(-60, 28, 0), elbow_L=(-118, 0, 0))
        if name == "time" and on(t, "buy", 0.2):
            pose = seated(shoulder_R=(-70, -20, 0), elbow_R=(-75, 0, 0), shoulder_L=(-60, 28, 0), elbow_L=(-118, 0, 0))
    elif name == "outro":
        pose = seated(shoulder_R=(0, -125, 0), elbow_R=(0, -45, 0))
        extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0)
    if name in CABIN:
        st["rivet"].location = a(ROW_X + 0.04, SEAT_Y, -0.3)
        st["rivet"].rotation_euler = (0, 0, math.radians(90))
        ll.set_pose(J, pose, extra)
        ll.show(st["rivet"], name not in EXT and name != "pop")
    else:
        st["rivet"].location = (1.12, 0.5, 0.0) if name == "hero" else (0.92, 0.15, 0.0)
        st["rivet"].rotation_euler = (0, 0, math.radians(30))
        lp = "present"
        if name == "stop":
            lp = "shrug" if on(t, "stopped", 0.3) else "present"
        ll.set_pose(J, lp, extra)
        ll.show(st["rivet"], name in ("stop", "hero"))
    if name in ("pull", "first", "time"):
        bpy.context.view_layer.update()
        inv = Pm["root"].matrix_world.inverted()
        m0 = Pm["masks"][0]
        hang = m0[2] + Vector((0, 0, -0.6))
        face = inv @ mask_face(st)
        if name == "pull":
            u = ease((t - W["pull"]) / 1.0)
            tgt_m = hang.lerp(face + Vector((0, 0, 0)), u * 0.75)
        else:
            tgt_m = face
            if name == "outro":
                tgt_m = hang
        ll.set_psu(Pm, t, door=1.0, drop=3.0, pulled=0, pull_to=tgt_m)

    # --- giant generator
    kw = dict(pin=1.0, fire=1.0, burn=0.0, flow=0.0, hot=0.0, hi=())
    if name == "pin":
        kw.update(pin=ease((t - W["pin"] + 0.1) / 0.35), fire=0.0, hi=("pin",) if on(t, "pin", 0.1) else ())
    elif name == "striker":
        f = ease((t - W["snaps"]) / 0.12)
        kw.update(fire=f, hi=("cap",) if W["fires"] - 0.05 <= t < W["fires"] + 0.35 else ())
    elif name == "core":
        b = 0.12 * ease((t - W["ignites"]) / 0.8) + 0.06 * max(0.0, t - W["ignites"] - 0.8)
        kw.update(burn=b if on(t, "ignites", 0.0) else 0.0, flow=ease((t - W["oxygen"] + 0.2) / 1.0),
                  hi=("core",) if on(t, "sodium", 0.05) and not on(t, "ignites", -0.9) else ())
        if not on(t, "ignites", 0.0):
            kw.update(hi=())
    elif name in ("stop", "flows", "hot", "hero"):
        base = 0.12 + 0.06 * (W["oxygen"] + 1.0 - W["ignites"] - 0.8)
        kw.update(burn=min(0.92, base + 0.035 * (t - W["oxygen"] - 1.0)), flow=1.0)
        if name == "hot":
            kw.update(hot=ease((t - W["hotter"] + 0.2) / 1.0))
        if name == "hero":
            kw.update(hot=0.6)
        if name == "flows":
            kw.update(hi=("tube",) if on(t, "flows", 0.1) else ())
    ll.set_giant_o2_generator(G, t, **kw)

    # --- altitude counters (text bodies change per frame)
    T = st["tags"]
    if name == "ext":
        alt = 8000 + 6000 * ease((t - W["thin"] + 0.4) / (W["14k"] - W["thin"] + 0.6))
        T["alt"].data.body = "CABIN %s FT" % format(int(round(alt / 100.0) * 100), ",")
        T["alt_m"].data.body = "(%s M)" % format(int(round(alt * 0.3048 / 100.0) * 100), ",")
    if name == "dive":
        alt = 35000 - 25000 * ease((t - W["dive"]) / (W["10k"] - W["dive"] + 0.4))
        T["dive"].data.body = "%s FT" % format(int(round(alt / 100.0) * 100), ",")
        T["dive_m"].data.body = "(%s M)" % format(int(round(alt * 0.3048 / 100.0) * 100), ",")
    vis = {
        "notank": name == "tank" and on(t, "tank", 0.2),
        "masks": name == "extra" and on(t, "more", 0.1),
        "seats": name == "extra" and on(t, "seats", 0.1),
        "first": name == "first" and on(t, "first", 0.2),
        "alt": name == "ext", "alt_m": name == "ext",
        "dive": name == "dive", "dive_m": name == "dive",
        "pin": name == "pin" and on(t, "pin", 0.1),
        "canister": name == "pin" and on(t, "canister", 0.1),
        "striker": name == "striker" and on(t, "striker", 0.1),
        "cap": name == "striker" and on(t, "cap", 0.15),
        "core": name == "core" and on(t, "sodium", 0.1),
        "oxygen": name == "core" and on(t, "oxygen", 0.1),
        "nooff": name == "stop" and on(t, "stopped", 0.3),
        "min": name == "flows" and on(t, "12", 0.1),
        "hot": name == "hot" and on(t, "500", 0.1),
        "smell": name == "hot" and on(t, "burning", 0.1),
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
