"""010 What if a hair dryer falls in the tub? Hook, warning and payoff in a US bathroom (tub, vanity, GFCI outlet,
hair dryer with a block plug, Rivet); explanation in the Latch Lab on an 8x giant GFCI with x-ray internals
(hot/neutral wires, sensing coil, trip coil, contacts, current particles, leak into a glass water tank). No human."""
import os, math
import bpy
from mathutils import Vector, Euler

S = [0.0, 2.418, 4.876, 8.528, 11.27, 14.743, 19.065, 22.819, 24.302, 27.908, 30.647, 35.314, 38.056, 40.348, 45.041, 51.4]
W = {"falls": 0.96, "bathtub": 1.58, "plugged": 2.34, "deadly": 3.1, "switched": 3.86, "modern": 4.98, "outlet": 5.26,
     "cut": 5.98, "power": 6.38, "fortieth": 6.94, "two": 9.22, "buttons": 9.4, "gfci": 10.04, "electricity": 11.2,
     "out": 11.98, "wire": 12.58, "back": 13.4, "other": 14.1, "both": 14.68, "coil": 16.12, "magnetic": 16.98,
     "cancel": 17.76, "leaks": 19.42, "water": 20.16, "you": 21.0, "never": 21.6, "coil2": 22.86, "difference": 23.48,
     "5": 24.5, "milliamps": 24.9, "trip": 25.64, "snaps": 26.02, "contacts": 26.68, "built": 28.02, "trip2": 28.4,
     "heart": 29.98, "code": 31.08, "required": 31.84, "bathrooms": 32.82, "1975": 33.7, "hide": 36.12,
     "backup": 36.44, "chunky": 37.06, "plug": 37.3, "never2": 38.24, "grab": 38.58, "water2": 39.66,
     "press": 40.38, "test": 40.6, "month": 41.34, "stays": 43.02, "electrician": 44.08, "two2": 45.04,
     "fortieth2": 46.66, "follow": 48.78}
SC = 8.0                                  # giant lab GFCI scale
GL = Vector((0.0, 0.6, 1.35))             # lab GFCI root
RIV_LAB = (-1.05, 0.1, 0.0)
RIV_BATH = (-0.05, 0.08, 0.0)
FALL0, FALL_D = W["falls"], 0.6
D0, D0R = (-0.22, 0.9, 0.902), (90.0, 0.0, 0.0)          # dryer on the counter (bathroom local), rotation deg
D1, D1R = (0.42, 0.84, 0.26), (90.0, 115.0, 35.0)        # dryer resting under water


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def lab(p, dy=0.0):
    return GL + Vector(p) * SC + Vector((0, dy, 0))


def _b(x, y, z):
    from ll import BT_LOC
    return (BT_LOC[0] + x, BT_LOC[1] + y, BT_LOC[2] + z)


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.6, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.5)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    B0 = Vector(ll.BT_LOC); st["B0"] = B0
    # --- Latch Lab: giant GFCI on a stand, glass water tank under it for the leak
    ll.build_latch_lab(F)
    ll.lab_lights((0.0, 0.6, 1.2), 380)
    st["Gl"] = ll.build_gfci("gf_lab", loc=tuple(GL), scale=SC, font_path=F, internals=True)
    ll.box("stand_back", (0.62, 0.08, 0.96), "dark", bevel=0.01, loc=(GL.x, GL.y + 0.36, GL.z))
    ll.cyl("stand_post", 0.05, GL.z - 0.45, "dark", loc=(GL.x, GL.y + 0.36, (GL.z - 0.45) / 2))
    ll.cyl("stand_base", 0.32, 0.04, "steel", loc=(GL.x, GL.y + 0.36, 0.02), bevel=0.01)
    tank = Vector((0.0, 0.02, 0.0))
    ll.box("tank_glass", (0.5, 0.36, 0.3), "xray_dim", loc=(tank.x, tank.y, 0.17))
    ll.box("tank_water", (0.48, 0.34, 0.2), ll.water_mat(), loc=(tank.x, tank.y, 0.12))
    ll.box("tank_base", (0.54, 0.4, 0.02), "steel", loc=(tank.x, tank.y, 0.01))
    # --- bathroom
    st["bath"] = bath = ll.build_bathroom(F)
    st["Gb"] = bath["outlet"]
    ow = bath["outlet_w"]; st["ow"] = ow
    st["plug"] = ll.build_block_plug("bplug", loc=tuple(ow + Vector((0, -0.006, ll.GF_LO[2]))), font_path=F)
    st["D"] = ll.build_hair_dryer("dryer", loc=_b(*D0), font_path=F)
    st["cord"] = ll.build_cord([tuple(ow + Vector((0, -0.022, -0.065)))] * 4, "dryer_cord")
    # splash drops + ripple rings on the water
    wm = ll.water_mat()
    st["drops"] = [ll.ball("drop", 0.012, wm) for _ in range(12)]
    rip = ll._flatmat("ripple", "#E9F4FA", 0.15, coat=0.6)
    st["ripples"] = [ll.torus("ripple", 0.1, 0.004, rip, segs=48, rs=6) for _ in range(3)]
    ll.area("b_ceil", _b(0.3, -0.2, 2.6), _b(0.2, 0.7, 0.6), 1.6, 80, (1.0, 0.96, 0.9))
    ll.area("b_window", _b(1.4, -1.2, 1.7), _b(0.0, 0.8, 0.9), 1.0, 70, (0.85, 0.92, 1.0))
    ll.area("b_fill", _b(-0.4, -1.6, 1.4), _b(-0.1, 0.8, 1.0), 1.4, 35, (1.0, 0.95, 0.9))
    ll.area("b_outlet", _b(-0.1, 0.7, 1.3), _b(-0.3, 1.2, 1.08), 0.4, 6, (1.0, 0.96, 0.9))
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=RIV_LAB, rot_z=30, font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, m, pos):
        tags[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    # bathroom tags
    tag("plugged", "STILL PLUGGED IN", 0.035, "amber_soft", _b(0.42, 0.7, 0.62))
    tag("switched", "EVEN SWITCHED OFF", 0.035, "white_glow", _b(0.42, 0.7, 0.55))
    tag("click", "CLICK!", 0.03, "amber_soft", ow + Vector((0.075, -0.03, 0.04)))
    tag("fortieth", "1/40 SECOND", 0.024, "amber_soft", ow + Vector((0.0, -0.03, 0.095)))
    tag("required", "REQUIRED IN BATHROOMS", 0.12, "amber_soft", _b(0.1, 0.55, 1.55))
    tag("since", "SINCE 1975", 0.19, "amber_soft", _b(0.1, 0.55, 1.36))
    tag("backup", "BUILT-IN BACKUP", 0.016, "amber_soft", ow + Vector((0.0, -0.05, 0.075)))
    tag("grab", "DON'T REACH IN", 0.11, "amber_soft", _b(1.0, 0.6, 1.66))
    tag("unplug", "NEVER GRAB IT", 0.085, "white_glow", _b(1.0, 0.6, 1.52))
    tag("monthly", "TEST MONTHLY", 0.022, "amber_soft", ow + Vector((0.0, -0.03, 0.095)))
    tag("stays", "POWER STILL ON?", 0.02, "white_glow", ow + Vector((0.0, -0.03, 0.1)))
    tag("call", "CALL AN ELECTRICIAN", 0.017, "amber_soft", ow + Vector((0.0, -0.03, 0.077)))
    # lab tags
    tag("test", "TEST", 0.13, "amber_soft", lab((-0.066, -0.01, 0.0)))
    tag("reset", "RESET", 0.13, "amber_soft", lab((0.072, -0.01, 0.0)))
    tag("gfci", "GFCI", 0.26, "amber_soft", lab((0.0, -0.03, 0.036)))
    tag("gfci2", "GROUND FAULT CIRCUIT INTERRUPTER", 0.075, "white_glow", lab((0.0, -0.03, 0.02)))
    tag("hot", "HOT", 0.1, "amber_soft", lab((-0.03, 0.0, 0.06)))
    tag("neutral", "NEUTRAL", 0.1, "cyan_glow", lab((0.034, 0.0, 0.06)))
    tag("coil", "SENSING COIL", 0.06, "amber_soft", lab((0.0, 0.0, 0.045)))
    tag("cancel", "FIELDS CANCEL", 0.06, "cyan_glow", lab((0.0, -0.01, 0.058)))
    tag("leak", "LEAK", 0.14, "amber_soft", lab((0.03, -0.04, -0.11)))
    tag("noback", "NEVER COMES BACK", 0.1, "white_glow", lab((0.03, -0.04, -0.125)))
    tag("imb", "IMBALANCE!", 0.07, "amber_soft", lab((0.0, 0.0, 0.045)))
    tag("ma", "5 mA", 0.12, "amber_soft", lab((0.0, 0.0, 0.0)))
    tag("ma2", "(0.005 A)", 0.05, "white_glow", lab((0.0, 0.0, -0.011)))
    tag("tripcoil", "TRIP COIL", 0.06, "amber_soft", lab((0.0, 0.01, -0.058)))
    tag("open", "CONTACTS OPEN", 0.06, "amber_soft", lab((0.0, 0.0, 0.012)))
    tag("heart", "BEFORE IT HITS YOUR HEART", 0.085, "amber_soft", (-0.38, -0.1, 1.86))
    tag("hero", "1/40 SECOND", 0.13, "amber_soft", lab((0.0, -0.03, 0.035)))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


def _l(x, y, z):
    p = lab((x, y, z)); return (p.x, p.y, p.z)


O = (-0.30, 1.196, 1.08)          # outlet (bathroom local)
# (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0],  "hook",    _b(0.62, -0.5, 1.22), _b(0.55, -0.42, 1.16), _b(0.08, 0.85, 0.62), _b(0.12, 0.85, 0.56), 30, None),
    (S[1],  "danger",  _b(0.62, 0.12, 0.95), _b(0.58, 0.18, 0.9), _b(0.4, 0.84, 0.3), _b(0.4, 0.84, 0.3), 34, None),
    (S[2],  "cut",     _b(-0.14, 0.84, 1.13), _b(-0.2, 0.88, 1.11), _b(-0.29, 1.19, 1.065), _b(-0.3, 1.19, 1.065), 35, 2.8),
    (S[3],  "lab",     (0.55, -2.6, 1.45), (0.4, -2.4, 1.43), (-0.35, 0.5, 1.05), (-0.33, 0.5, 1.05), 28, None),
    (S[4],  "flow",    (0.72, -1.0, 1.58), (0.56, -0.95, 1.54), _l(0, 0.014, 0.0), _l(0, 0.014, 0.005), 30, None),
    (S[5],  "coil",    (0.42, -0.5, 1.82), (0.32, -0.46, 1.78), _l(0, 0.016, 0.028), _l(0, 0.016, 0.028), 35, None),
    (S[6],  "leak",    (1.25, -2.0, 1.15), (1.05, -1.9, 1.1), (0.0, 0.35, 0.72), (0.0, 0.35, 0.7), 26, None),
    (S[7],  "feels",   (-0.42, -0.5, 1.82), (-0.34, -0.46, 1.78), _l(0, 0.016, 0.028), _l(0, 0.016, 0.028), 35, None),
    (S[8],  "trip",    (0.62, -0.72, 1.32), (0.52, -0.68, 1.3), _l(0, 0.018, -0.026), _l(0, 0.018, -0.026), 32, None),
    (S[9],  "heart",   (-0.25, -2.0, 1.42), (-0.38, -1.85, 1.4), (-0.55, 0.35, 1.15), (-0.55, 0.35, 1.15), 30, None),
    (S[10], "code",    _b(0.15, -1.95, 1.5), _b(0.05, -1.8, 1.47), _b(-0.12, 0.8, 1.0), _b(-0.12, 0.8, 1.0), 28, None),
    (S[11], "plug",    _b(-0.1, 0.86, 0.98), _b(-0.14, 0.9, 0.99), _b(-0.3, 1.17, 1.03), _b(-0.3, 1.17, 1.03), 35, 2.8),
    (S[12], "never",   _b(-0.65, -1.35, 1.35), _b(-0.55, -1.22, 1.33), _b(0.4, 0.5, 0.85), _b(0.4, 0.5, 0.85), 28, None),
    (S[13], "test",    _b(-0.42, 0.85, 1.12), _b(-0.38, 0.88, 1.1), _b(-0.3, 1.19, 1.065), _b(-0.3, 1.19, 1.065), 35, 2.8),
    (S[14], "hero",    (1.0, -1.85, 1.5), (-0.9, -1.85, 1.5), (0.0, 0.6, 1.28), (0.0, 0.6, 1.28), 28, None),
    (48.6,  "outro",   (-0.55, -2.2, 1.3), (-0.6, -2.05, 1.3), (-0.95, 0.15, 1.0), (-0.95, 0.15, 1.0), 30, None),
]
BATH = {"hook", "danger", "cut", "code", "plug", "never", "test"}
XRAY = {"flow", "coil", "leak", "feels", "trip"}


def _dryer_pose(t):
    f = ease((t - FALL0) / FALL_D) if t >= FALL0 else 0.0
    u = max(0.0, min(1.0, (t - FALL0) / FALL_D))
    p = Vector(D0).lerp(Vector(D1), u) + Vector((0, 0, 0.16 * 4 * u * (1 - u)))
    r = [a + (b - a) * u for a, b in zip(D0R, D1R)]
    if u >= 1.0:                                    # settles with a slow sway under water
        r[2] += 3 * math.sin((t - FALL0) * 1.3)
    return p, r, u, f


def animate(st, t):
    ll, J = st["ll"], st["J"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name == "trip" and W["snaps"] <= t < W["snaps"] + 0.4:
        k = 1 - (t - W["snaps"]) / 0.4
        loc = loc + Vector((0.01 * math.sin(t * 90), 0, 0.007 * math.cos(t * 70))) * k
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length

    # --- bathroom: dryer, cord, splash, outlet state
    B0 = st["B0"]; D = st["D"]
    p, r, u, f = _dryer_pose(t)
    D["root"].location = B0 + p
    D["root"].rotation_euler = Euler([math.radians(a) for a in r])
    bpy.context.view_layer.update()
    cord_end = D["root"].matrix_world @ D["cord_at"]
    ow = st["ow"]
    p0 = ow + Vector((0, -0.022, -0.068))
    p1 = ow + Vector((0.01, -0.05, -0.17))
    mid = (B0 + Vector((-0.14, 0.98, 0.875))).lerp(B0 + Vector((0.04, 0.9, 0.565)), ease(u * 1.6))
    ll.set_cord(st["cord"], [tuple(p0), tuple(p1), tuple(mid), tuple(cord_end)])
    t_hit = FALL0 + FALL_D * 0.8
    for k, o in enumerate(st["drops"]):
        s = (t - t_hit) / 0.7
        ang = 2 * math.pi * k / len(st["drops"]) + 0.4 * math.sin(k * 3.1)
        rad = 0.05 + 0.25 * s * (0.6 + 0.4 * ((k * 7) % 5) / 4)
        o.location = B0 + Vector((0.36 + rad * math.cos(ang), 0.84 + 0.6 * rad * math.sin(ang),
                                  ll.BT_WATER_Z + 0.5 * s * (1 - s) * (1.0 + 0.5 * ((k * 3) % 4) / 3)))
        o.hide_render = not (0.0 < s < 1.0)
    for k, o in enumerate(st["ripples"]):
        s = (t - t_hit - 0.15 * k) / 2.5
        o.location = B0 + Vector((0.38, 0.84, ll.BT_WATER_Z + 0.002))
        sc_ = 0.3 + 3.2 * max(0.0, s)
        o.scale = (sc_, sc_ * 0.8, 1)
        o.hide_render = not (0.0 < s < 1.0)
    tripped_bath = on(t, "cut", 0.0)
    led = not tripped_bath
    tp = 0.0
    if name == "test":                               # reset first (power back), then TEST press trips it again
        tp = ease((t - W["test"] + 0.15) / 0.12) * (1 - ease((t - W["test"] - 0.35) / 0.15))
        tripped_bath = on(t, "test", -0.05)
        led = not tripped_bath
    elif name == "plug":
        tripped_bath = False; led = True
    bg = []
    if name == "cut" and on(t, "outlet", 0.1) and t < W["cut"]:
        bg = ["test", "reset"]
    if name == "test" and on(t, "test", 0.15):
        bg = ["test"]
    ll.set_gfci(st["Gb"], t=t, tripped=1.0 if tripped_bath else 0.0, led=led, test_press=tp, glow=tuple(bg))
    D["heat"].material_slots[0].material = ll.mat("amber_glow" if t < W["cut"] - 0.03 and name in ("hook", "danger", "cut") and u < 0.85 else "dark")
    P = st["plug"]
    P["test"].material_slots[0].material = ll.mat("amber_glow") if name == "plug" and on(t, "backup") else ll._cache["gf_btn"]
    P["reset"].material_slots[0].material = ll.mat("amber_glow") if name == "plug" and on(t, "chunky") else ll._cache["bp_red"]

    # --- lab GFCI state
    kw = dict(t=t, tripped=0.0, led=True, xray=name in XRAY, flow=0.0, leak=0.0, coil_glow=0.0, trip_glow=0.0,
              field=0.0, glow=())
    g = []
    if name == "lab":
        if on(t, "two"):
            g += ["test", "reset"]
    elif name == "flow":
        kw.update(flow=ease((t - W["out"] + 0.3) / 0.4))
    elif name == "coil":
        kw.update(flow=1.0, coil_glow=1.0 if on(t, "coil", 0.1) and t < W["magnetic"] else 0.0,
                  field=ease((t - W["magnetic"]) / 0.5))
    elif name == "leak":
        kw.update(flow=1.0, leak=ease((t - W["leaks"]) / 0.6))
    elif name == "feels":
        kw.update(flow=1.0, leak=1.0, field=1.0, coil_glow=1.0 if on(t, "coil2", 0.1) else 0.0)
    elif name == "trip":
        sn = on(t, "snaps", 0.02)
        kw.update(flow=1.0, leak=1.0, coil_glow=1.0 if not sn else 0.0, trip_glow=1.0 if on(t, "trip") else 0.0,
                  tripped=ease((t - W["snaps"]) / 0.12), led=not sn)
    elif name == "heart":
        kw.update(tripped=1.0, led=False)
    elif name == "hero":
        if t < W["fortieth2"]:
            g += ["test", "reset"]
        kw.update(tripped=1.0 if on(t, "fortieth2") else 0.0, led=not on(t, "fortieth2"))
    elif name == "outro":
        kw.update(tripped=1.0, led=False)
    kw["glow"] = tuple(g)
    ll.set_gfci(st["Gl"], **kw)

    # --- tags
    T = st["tags"]
    vis = {
        "plugged": name == "danger" and on(t, "plugged", 0.1) and t < W["switched"] - 0.05,
        "switched": name == "danger" and on(t, "switched", 0.1),
        "click": name == "cut" and on(t, "cut"),
        "fortieth": name == "cut" and on(t, "fortieth", 0.1),
        "required": name == "code" and on(t, "required", 0.1),
        "since": name == "code" and on(t, "1975", 0.15),
        "backup": name == "plug" and on(t, "backup", 0.1),
        "grab": name == "never" and on(t, "grab", 0.2),
        "unplug": name == "never" and on(t, "water2", 0.1),
        "monthly": name == "test" and on(t, "month", 0.4) and t < W["stays"] - 0.25,
        "stays": name == "test" and on(t, "stays", 0.2),
        "call": name == "test" and on(t, "electrician", 0.1),
        "test": name == "lab" and on(t, "two"), "reset": name == "lab" and on(t, "buttons"),
        "gfci": name == "lab" and on(t, "gfci", 0.1), "gfci2": name == "lab" and on(t, "gfci", 0.1),
        "hot": name == "flow" and on(t, "out", 0.1),
        "neutral": name == "flow" and on(t, "back", 0.1),
        "coil": name == "coil" and on(t, "coil", 0.1) and t < W["magnetic"] - 0.05,
        "cancel": name == "coil" and on(t, "cancel", 0.15),
        "leak": name == "leak" and on(t, "leaks", 0.1),
        "noback": name == "leak" and on(t, "never", 0.1),
        "imb": name == "feels" and on(t, "difference", 0.2),
        "ma": name == "trip" and on(t, "5", 0.1) and t < W["trip"] - 0.05,
        "ma2": name == "trip" and on(t, "5", 0.1) and t < W["trip"] - 0.05,
        "tripcoil": name == "trip" and on(t, "trip", 0.1),
        "open": name == "trip" and on(t, "snaps", 0.05),
        "heart": name == "heart" and on(t, "trip2", 0.2),
        "hero": name == "hero" and on(t, "fortieth2", 0.1),
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()

    # --- Rivet: bathroom bystander / lab presenter
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    if name in BATH:
        rloc = tuple(B0 + Vector({"code": (-0.55, 0.3, 0.0), "never": (0.05, 0.12, 0.0)}.get(name, RIV_BATH)))
        rz = {"code": 15, "never": 50}.get(name, 25)
    else:
        rloc = RIV_LAB; rz = 30
    pose = "stand"
    if name == "hook":
        pose = "duck" if on(t, "bathtub", 0.3) else "stand"
    elif name == "code":
        pose = "present" if on(t, "required", 0.3) else "stand"
    elif name == "never":
        pose = {"shoulder_R": (-85, -12, 0), "elbow_R": (-15, 0, 0), "shoulder_L": (-8, 12, 0), "head": (12, 0, -20)}
        extra["elbow_R"] = (0, 0, 14 * math.sin(t * 9))
    elif name in ("lab", "hero"):
        pose = "present"
    elif name == "heart":
        pose = {"shoulder_R": (-50, 25, 0), "elbow_R": (-110, 0, 0), "shoulder_L": (-8, 12, 0), "head": (8, 0, -15)}
        if on(t, "heart", 0.2):
            pose = "thumbs"
    elif name == "leak":
        pose = "side"
    elif name == "outro":
        pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0); rz = 15
    ll.set_pose(J, pose, extra)
    ll.show(st["rivet"], name in ("code", "never", "lab", "leak", "heart", "hero", "outro"))
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
