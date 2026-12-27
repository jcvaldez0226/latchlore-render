"""011 How fast is an airbag? Hook, crash and payoff with Rivet as the crash-test driver: car interior (dash,
steering wheel with an airbag module, booster seat in the back) and an outdoor crash-test pad with a generic sedan
and a concrete barrier. Explanation in the Latch Lab: crash computer + severity meter, giant cutaway airbag module
(igniter, propellant, filter, ports, nitrogen particles, see-through bag with vents) and a 1/25 s vs 1/5 s timeline.
Slow motion is labeled. No human."""
import os, math
import bpy
from mathutils import Vector, Euler

S = [0.0, 1.483, 2.831, 7.416, 10.102, 15.515, 18.684, 23.169, 25.567, 27.632, 29.245, 32.445, 35.493, 39.098, 40.926, 47.0]
W = {"airbag": 0.72, "blink": 2.07, "crash": 3.34, "sensors": 4.46, "measure": 4.66, "slowing": 6.26,
     "computer": 7.53, "decides": 7.81, "bad": 9.17, "unbelted": 10.30, "driver": 10.94, "wall": 12.88, "10": 13.50,
     "12": 13.94, "electric": 16.11, "signal": 16.34, "fires": 16.91, "tiny": 17.46, "igniter": 17.70,
     "chemical": 19.35, "charge": 19.65, "burst": 20.67, "nitrogen": 21.05, "gas": 21.43, "fills": 21.85, "bag": 22.49,
     "full": 23.28, "twentyfifth": 24.04, "blink2": 25.60, "fifth": 26.44, "full2": 27.72, "goal": 28.64,
     "vents": 29.39, "escape": 30.27, "body": 31.16, "presses": 31.41, "soaks": 32.81, "hit": 33.49,
     "bouncing": 34.27, "speed": 35.58, "chest": 36.78, "10in": 37.46, "inches": 37.78, "wheel": 38.44,
     "kids": 39.28, "back": 40.04, "blink3": 41.02, "airbag3": 41.92, "follow": 43.20}
SC = 6.0                                  # lab airbag module scale
MD = Vector((0.35, 0.55, 1.05))           # lab module root
ACU = Vector((-1.05, 0.35, 0.0))          # crash computer pedestal (floor)
BARS = Vector((2.3, 2.3, 1.8))          # timeline board center
RIV_LAB = (-1.75, 0.2, 0.0)
SEAT_RIV = (0.0, 0.1, -0.325)             # Rivet root in the car (interior local)
YHIT = 8.0 - 2.33                         # sedan root y (track local) when the bumper touches the barrier
N_PART = 46


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def _t(x, y, z):
    from ll import TR_LOC
    return (TR_LOC[0] + x, TR_LOC[1] + y, TR_LOC[2] + z)


def _c(x, y, z):
    from ll import CI_LOC
    return (CI_LOC[0] + x, CI_LOC[1] + y, CI_LOC[2] + z)


def _m(x, y, z):                          # module local -> world
    p = MD + Vector((x, y, z)) * SC; return (p.x, p.y, p.z)


def _rnd(k, s):
    return (math.sin(k * 12.9898 + s * 78.233) * 43758.5453) % 1.0


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.8, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "sunset", 0.8)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    # --- Latch Lab: module on 3 legs, crash computer + severity meter, timeline board
    ll.build_latch_lab(F, sign=False)
    ll.lab_lights((0.0, 0.6, 1.3), 380)
    st["M"] = M = ll.build_airbag_module("abm", loc=tuple(MD), scale=SC, font_path=F)
    for k in range(3):
        a = math.radians(90 + k * 120)
        top = Vector(_m(0.08 * math.cos(a), 0.08 * math.sin(a), 0.0))
        bot = Vector((top.x + 0.25 * math.cos(a), top.y + 0.25 * math.sin(a), 0.0))
        mid = (top + bot) / 2; d = top - bot
        o = ll.cyl("leg", 0.025, d.length, "steel", loc=tuple(mid))
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    ll.cyl("leg_base", 0.5, 0.03, "dark", loc=(MD.x, MD.y, 0.015), bevel=0.01)
    for c in M["bag"].children:
        c.material_slots[0].material = ll.mat("amber_soft")
    pm = ll.mat("cyan_glow")
    st["parts"] = [ll.ball("n2", 0.0024, pm, parent=M["root"]) for _ in range(N_PART)]
    # crash computer (ACU) on a pedestal, open top with board, sensor cube with a proof mass, cable to the module
    ll.box("acu_ped", (0.5, 0.5, 0.8), "navy", bevel=0.02, loc=(ACU.x, ACU.y, 0.4))
    ll.box("acu_case", (0.46, 0.34, 0.12), "steel", bevel=0.015, loc=(ACU.x, ACU.y, 0.86))
    ll.box("acu_board", (0.4, 0.28, 0.01), ll._flatmat("pcb", "#0E3A2E", 0.5), loc=(ACU.x, ACU.y, 0.925))
    ll.box("acu_chip", (0.09, 0.09, 0.015), "glass_dark", loc=(ACU.x - 0.09, ACU.y, 0.935))
    st["acu_led"] = ll.box("acu_led", (0.03, 0.03, 0.012), "dark", loc=(ACU.x - 0.09, ACU.y - 0.08, 0.935))
    ll.box("acu_sens", (0.1, 0.1, 0.08), "xray", loc=(ACU.x + 0.09, ACU.y, 0.97))
    st["mass"] = ll.ball("acu_mass", 0.022, "amber_glow", loc=(ACU.x + 0.09, ACU.y, 0.97))
    for sx in (-1, 1):
        ll.cyl("acu_spring", 0.006, 0.025, "steel", along="y", loc=(ACU.x + 0.09, ACU.y + sx * 0.035, 0.97))
    st["cable_pts"] = [Vector((ACU.x + 0.23, ACU.y, 0.88)), Vector((ACU.x + 0.5, ACU.y, 0.25)),
                       Vector((MD.x, MD.y, 0.25)), Vector(_m(0, 0, -0.114)), Vector(_m(0, 0, 0.026))]
    ll.build_cord([tuple(p) for p in st["cable_pts"][:4]], "acu_cable", radius=0.012)
    st["pulse"] = ll.ball("pulse", 0.03, "amber_glow")
    # severity meter (vertical bar) left of the computer
    mx = Vector((ACU.x + 0.52, ACU.y + 0.05, 0.0)); st["mx"] = mx
    ll.box("mtr_back", (0.24, 0.05, 1.0), "dark", bevel=0.01, loc=(mx.x, mx.y + 0.03, 1.0))
    for sx in (-1, 1):
        ll.box("mtr_side", (0.02, 0.06, 1.0), "steel", loc=(mx.x + sx * 0.12, mx.y, 1.0))
    ll.box("mtr_post", (0.06, 0.06, 0.5), "steel", loc=(mx.x, mx.y + 0.03, 0.25))
    st["fill"] = ll.box("mtr_fill", (0.18, 0.04, 1.0), "amber_glow", loc=(mx.x, mx.y, 0.5))
    ll.box("mtr_line", (0.3, 0.07, 0.015), "white_glow", loc=(mx.x, mx.y, 0.5 + 0.62))
    # timeline board: 40 ms vs 200 ms
    ll.box("tl_board", (1.4, 0.05, 0.62), "navy", bevel=0.02, loc=(BARS.x, BARS.y + 0.05, BARS.z))
    ll.box("tl_frame", (1.46, 0.04, 0.68), "steel", loc=(BARS.x, BARS.y + 0.08, BARS.z))
    st["bar_a"] = ll.box("tl_bar_a", (1.0, 0.03, 0.1), "amber_glow", loc=(BARS.x - 0.55, BARS.y, BARS.z + 0.12))
    st["bar_b"] = ll.box("tl_bar_b", (1.0, 0.03, 0.1), "white_glow", loc=(BARS.x - 0.55, BARS.y, BARS.z - 0.12))
    for k in range(6):
        ll.box("tl_tick", (0.008, 0.03, 0.5), "steel", loc=(BARS.x - 0.55 + k * 0.2, BARS.y + 0.01, BARS.z))
    # --- crash track + sedan, car interior
    st["T"] = ll.build_crash_track(F)
    st["car"] = ll.build_sedan(loc=_t(0, YHIT - 9, 0))
    sens = ll.mat("dark")
    st["sens"] = [ll.ball("sensor", 0.07, sens, parent=st["car"]["root"], loc=(sx * 0.9, 1.85, 0.62)) for sx in (-1, 1)]
    for p, tgt, pw in [((-5, -4, 6), (0, 4, 0.8), 900), ((6, -2, 4), (0, 5, 0.8), 400)]:
        ll.area("t_light", _t(*p), _t(*tgt), 6, pw, (1.0, 0.96, 0.9))
    st["C"] = C = ll.build_car_interior(F)
    ll.area("c_key", _c(-0.5, -2.4, 1.3), _c(0.0, -0.3, 0.95), 1.2, 140, (1.0, 0.95, 0.88))
    ll.area("c_cab", _c(-0.4, -0.1, 1.41), _c(-0.4, -0.1, 0.4), 0.8, 25, (1.0, 0.96, 0.9))
    ll.area("c_fill", _c(1.6, -1.0, 1.6), _c(0.0, -0.2, 0.9), 1.4, 60, (0.8, 0.88, 1.0))
    ll.area("c_top", _c(-0.4, 0.3, 2.4), _c(-0.4, 0.3, 0.5), 1.4, 90, (1.0, 0.97, 0.92))
    ll.area("c_rear", _c(-1.8, 1.0, 1.4), _c(-0.6, 1.0, 0.7), 1.2, 90, (1.0, 0.8, 0.55))
    st["barrier2"] = ll.build_barrier("ci_barrier", loc=_c(-0.4, -6.0, -0.3), font_path=F)
    st["rivet"], st["J"] = ll.build_rivet("seated", loc=_c(*SEAT_RIV), rot_z=0, font_path=F)
    st["eyes"] = [o for o in st["rivet"].children_recursive if o.name.split(".")[0] == "eye"]
    st["eye_mat"] = {o.name: o.material_slots[0].material for o in st["eyes"]}

    tags = st["tags"] = {}

    def tag(key, body, size, m, pos):
        tags[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    tag("slowmo", "SLOW MOTION", 0.05, "white_glow", _c(-0.55, -0.62, 1.32))
    tag("slowmo2", "SLOW MOTION", 0.08, "white_glow", _m(0.0, -0.05, 0.36))
    tag("sensors", "CRASH SENSORS", 0.2, "amber_soft", _t(-1.0, YHIT + 1.6, 1.55))
    tag("slowing", "SLOWING DOWN", 0.17, "white_glow", _t(-1.0, YHIT + 1.6, 1.3))
    tag("computer", "CRASH COMPUTER", 0.11, "amber_soft", (ACU.x + 0.05, ACU.y - 0.2, 1.42))
    tag("severity", "CRASH SEVERITY", 0.085, "white_glow", (st["mx"].x, st["mx"].y - 0.05, 1.62))
    tag("deploy", "DEPLOY!", 0.13, "amber_soft", (st["mx"].x + 0.02, st["mx"].y - 0.08, 1.3))
    tag("unbelted", "UNBELTED DRIVER", 0.26, "white_glow", _t(-1.6, YHIT + 0.2, 2.55))
    tag("solid", "SOLID WALL", 0.3, "amber_soft", _t(-1.6, YHIT + 0.2, 2.2))
    tag("mph", "10-12 MPH", 0.38, "amber_soft", _t(-1.6, YHIT + 0.2, 2.2))
    tag("kmh", "(16-19 KM/H)", 0.18, "white_glow", _t(-1.6, YHIT + 0.2, 1.88))
    tag("signal", "ELECTRIC SIGNAL", 0.07, "amber_soft", (MD.x + 0.28, MD.y - 0.3, 0.55))
    tag("igniter", "IGNITER", 0.09, "amber_soft", _m(0.0, -0.06, 0.075))
    tag("charge", "CHEMICAL CHARGE", 0.065, "amber_soft", _m(0.0, -0.06, 0.085))
    tag("n2", "NITROGEN GAS", 0.12, "cyan_glow", _m(0.0, -0.1, 0.262))
    tag("full", "FULL IN 1/25 SECOND", 0.16, "amber_soft", _m(0.0, -0.18, 0.3))
    tag("ms", "(ABOUT 40 MILLISECONDS)", 0.08, "white_glow", _m(0.0, -0.18, 0.279))
    tag("bag_a", "AIRBAG: 1/25 S", 0.11, "amber_soft", (BARS.x - 0.2, BARS.y - 0.06, BARS.z + 0.23))
    tag("bag_b", "BLINK: 1/5 S", 0.11, "white_glow", (BARS.x - 0.05, BARS.y - 0.06, BARS.z - 0.23))
    tag("vents", "VENTS", 0.15, "amber_soft", _m(0.0, -0.1, 0.305))
    tag("escape", "GAS ESCAPES", 0.11, "cyan_glow", _m(0.0, -0.1, 0.287))
    tag("goal", "NOT THE GOAL", 0.06, "amber_soft", _c(0.15, -0.45, 1.3))
    tag("soak", "SOAKS UP THE HIT", 0.06, "amber_soft", _c(0.15, -0.45, 1.3))
    tag("inches", "AT LEAST 10 IN", 0.06, "amber_soft", _c(0.15, -0.3, 1.27))
    tag("cm", "(25 CM)", 0.04, "white_glow", _c(0.15, -0.3, 1.2))
    tag("kids", "KIDS IN BACK", 0.09, "amber_soft", _c(-0.72, 0.85, 1.43))
    tag("blink", "FASTER THAN A BLINK", 0.28, "amber_soft", _t(1.2, YHIT - 0.4, 2.3))
    st["arrow_in"] = ll.arrow("arr_in", _c(0.12, -0.04, 1.02), _c(0.12, -0.46, 1.02), "amber_glow", r=0.008, head=0.04)
    st["arrow_in2"] = ll.arrow("arr_in2", _c(0.12, -0.46, 1.02), _c(0.12, -0.04, 1.02), "amber_glow", r=0.008, head=0.04)
    st["arrow_slow"] = ll.arrow("arr_slow", _t(1.4, YHIT + 1.2, 1.1), _t(1.4, YHIT - 0.8, 1.1), "white_glow", r=0.04, head=0.25)
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


# (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0],  "hook",    _c(0.42, -1.5, 1.38), _c(0.38, -1.38, 1.36), _c(0.0, -0.2, 1.05), _c(0.0, -0.2, 1.05), 30, None),
    (S[1],  "blink",   _c(0.95, -1.0, 1.18), _c(0.9, -0.92, 1.17), _c(0.0, -0.22, 1.12), _c(0.0, -0.22, 1.12), 32, 2.8),
    (S[2],  "crash",   _t(-6.5, YHIT - 4.0, 1.6), _t(-6.2, YHIT - 3.2, 1.5), _t(0.0, YHIT + 0.5, 0.7), _t(0.0, YHIT + 1.4, 0.7), 28, None),
    (4.25,  "sensors", _t(-3.6, YHIT + 0.4, 1.35), _t(-3.3, YHIT + 0.6, 1.3), _t(-0.7, YHIT + 1.7, 0.95), _t(-0.7, YHIT + 1.7, 0.95), 30, None),
    (S[3],  "computer", (-0.6, -2.1, 1.4), (-0.7, -1.95, 1.38), (-0.95, 0.35, 1.0), (-0.95, 0.35, 1.0), 28, None),
    (S[4],  "wall",    _t(-6.2, YHIT - 1.6, 1.7), _t(-5.6, YHIT - 1.0, 1.65), _t(-0.6, YHIT + 1.0, 1.2), _t(-0.6, YHIT + 1.0, 1.2), 26, None),
    (S[5],  "signal",  (0.95, -0.5, 1.15), (0.88, -0.45, 1.18), (MD.x, MD.y, 1.0), (MD.x, MD.y, 1.12), 30, None),
    (S[6],  "gas",     (0.45, -1.15, 1.42), (0.45, -2.5, 1.75), (MD.x, MD.y, 1.2), (MD.x, MD.y, 1.6), 30, None),
    (S[7],  "full",    (1.4, -2.7, 1.7), (1.0, -2.8, 1.7), (MD.x, MD.y, 1.65), (MD.x, MD.y, 1.65), 28, None),
    (S[8],  "bars",    (BARS.x - 0.5, 0.25, 1.62), (BARS.x - 0.45, 0.4, 1.62), (BARS.x - 0.45, BARS.y, 1.45), (BARS.x - 0.45, BARS.y, 1.45), 30, None),
    (S[9],  "goal",    _c(1.3, -0.75, 1.08), _c(1.2, -0.7, 1.06), _c(0.0, -0.3, 1.02), _c(0.0, -0.3, 1.02), 30, None),
    (S[10], "vents",   (0.0, -2.5, 1.85), (0.15, -2.4, 1.85), (MD.x, MD.y, 1.75), (MD.x, MD.y, 1.75), 30, None),
    (S[11], "soak",    _c(1.3, -0.5, 1.1), _c(1.2, -0.6, 1.08), _c(0.0, -0.3, 1.02), _c(0.0, -0.3, 1.02), 32, None),
    (S[12], "inches",  _c(1.35, -0.3, 1.14), _c(1.25, -0.32, 1.12), _c(0.0, -0.2, 1.04), _c(0.0, -0.2, 1.04), 32, None),
    (S[13], "kids",    _c(-2.3, -0.4, 1.3), _c(-2.15, -0.3, 1.28), _c(-0.45, 0.65, 0.9), _c(-0.45, 0.65, 0.9), 28, None),
    (S[14], "hero",    _t(4.2, YHIT - 3.6, 1.6), _t(3.7, YHIT - 3.3, 1.58), _t(1.3, YHIT - 0.2, 1.15), _t(1.3, YHIT - 0.2, 1.15), 28, None),
    (43.1,  "outro",   _t(3.6, YHIT - 3.6, 1.45), _t(3.4, YHIT - 3.3, 1.45), _t(1.5, YHIT - 0.5, 1.0), _t(1.5, YHIT - 0.5, 1.0), 30, None),
]
INSIDE = {"hook", "blink", "goal", "soak", "inches", "kids"}
TRACK = {"crash", "sensors", "wall", "hero", "outro"}
LAB = {"computer", "signal", "gas", "full", "bars", "vents"}
XRAY = {"signal", "gas", "full", "vents"}


def _car_y(t, name):
    """Sedan root y (track local) and nose pitch (deg)."""
    if name in ("crash", "sensors"):
        th, v = W["crash"], 7.0
    elif name == "wall":
        th, v = W["wall"], 5.0
    else:
        return YHIT, 0.0
    if t < th:
        return YHIT - v * (th - t), 0.0
    u = t - th
    return YHIT - 0.25 * math.sin(min(u, 0.6) / 0.6 * math.pi) * math.exp(-u * 2), -2.5 * math.sin(min(u, 0.5) / 0.5 * math.pi)


def _bag_state(t, name):
    """(inflate, deflate, wobble) for the interior bag."""
    if name == "hook":
        f = ease((t - W["airbag"] + 0.15) / 0.5)
        return f, 0.0, 0.04 * math.sin(t * 30) * math.exp(-max(0.0, t - W["airbag"] - 0.35) * 5) * (f > 0)
    if name == "blink":
        return 1.0, 0.0, 0.0
    if name == "goal":
        return 1.0, 0.15 * ease((t - W["goal"]) / 0.5), 0.0
    if name == "soak":
        return 1.0, 0.2 + 0.8 * ease((t - W["soaks"]) / 1.6), 0.0
    return 0.0, 0.0, 0.0


def _mod_bag(t, name):
    if name in ("signal",):
        return 0.0, 0.0
    if name == "gas":
        return ease((t - W["nitrogen"]) / (W["bag"] - W["nitrogen"])), 0.0
    if name == "full":
        return 1.0, 0.0
    if name == "vents":
        return 1.0, ease((t - W["escape"]) / 2.0)
    return 0.0, 0.0


def animate(st, t):
    ll, J, M = st["ll"], st["J"], st["M"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    th = {"crash": W["crash"], "sensors": W["crash"], "wall": W["wall"]}.get(name)
    if th and th <= t < th + 0.45:
        k = 1 - (t - th) / 0.45
        loc = loc + Vector((0.05 * math.sin(t * 80), 0, 0.035 * math.cos(t * 65))) * k
    if name == "hook" and W["airbag"] <= t < W["airbag"] + 0.3:
        k = 1 - (t - W["airbag"]) / 0.3
        loc = loc + Vector((0.012 * math.sin(t * 90), 0, 0.008 * math.cos(t * 70))) * k
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length

    # --- sedan on the track
    from ll import TR_LOC
    cy, pitch = _car_y(t, name)
    car = st["car"]["root"]
    car.location = (TR_LOC[0], TR_LOC[1] + cy, 0.0)
    car.rotation_euler = (math.radians(pitch), 0, 0)
    lit = name == "sensors" and on(t, "sensors", 0.1)
    for o in st["sens"]:
        o.material_slots[0].material = ll.mat("amber_glow" if lit else "dark")
    ll.show(st["arrow_slow"], name == "sensors" and on(t, "slowing", 0.15))

    # --- interior airbag + wheel cover flaps
    C = st["C"]
    f, d, wb = _bag_state(t, name)
    ll.set_bag(C["bag"], f, wobble=wb, deflate=d)
    op = min(1.0, f * 3)
    C["wparts"]["cover_u"].rotation_euler = (math.radians(-100 * op), 0, 0)
    C["wparts"]["cover_d"].rotation_euler = (math.radians(100 * op), 0, 0)
    ll.show(st["barrier2"], False)

    # --- lab module: bag, igniter, pellets, pulse, particles
    mf, md = _mod_bag(t, name)
    ll.set_bag(M["bag"], mf, deflate=md, full=(0.16, 0.16, 0.1), z0=0.045)
    ign = (name == "signal" and on(t, "fires", 0.02)) or (name == "gas" and t < W["chemical"])
    M["ign_tip"].material_slots[0].material = ll.mat("amber_glow" if ign else "dark")
    burn = name == "gas" and on(t, "chemical", 0.1) and t < W["bag"] + 0.3
    spent = (name == "gas" and t >= W["bag"] + 0.3) or name in ("full", "vents")
    pel = ll.mat("amber_glow") if burn else (ll.mat("dark") if spent else ll._cache["ab_pel"])
    for o in M["pellets"]:
        o.material_slots[0].material = pel
    P = st["cable_pts"]
    pulse_on = name == "signal" and W["signal"] - 0.05 <= t < W["fires"]
    st["pulse"].hide_render = not pulse_on
    if pulse_on:
        u = (t - W["signal"] + 0.05) / (W["fires"] - W["signal"] + 0.05) * (len(P) - 1)
        k = min(int(u), len(P) - 2)
        st["pulse"].location = P[k].lerp(P[k + 1], u - k)
    from ll import AB_INF
    bag = M["bag"]
    for k, o in enumerate(st["parts"]):
        a = math.radians(30 * (k % 12)); dly = 0.5 * _rnd(k, 1)
        port = Vector((AB_INF * math.cos(a), AB_INF * math.sin(a), 0.031))
        inner = Vector((_rnd(k, 2) * 2 - 1, _rnd(k, 3) * 2 - 1, _rnd(k, 4) * 2 - 1))
        if inner.length > 1:
            inner.normalize()
        inner *= 0.75
        vis = False
        if name == "gas" and on(t, "burst", 0.0):
            u = ease((t - W["burst"] - dly) / 0.7)
            vis = t >= W["burst"] + dly
            tg = Vector(bag.location) + Vector((inner.x * bag.scale[0], inner.y * bag.scale[1], inner.z * bag.scale[2])) \
                if not bag.hide_render else port * 1.6
            o.location = port.lerp(tg, u)
        elif name in ("full", "vents"):
            vis = True
            jig = Vector((math.sin(t * 3 + k), math.cos(t * 2.6 + k * 1.7), math.sin(t * 2.2 + k * 0.7))) * 0.08
            p = Vector(bag.location) + Vector(((inner.x + jig.x) * bag.scale[0], (inner.y + jig.y) * bag.scale[1],
                                               (inner.z + jig.z) * bag.scale[2]))
            if name == "vents" and k % 2 == 0:
                u = (t - W["vents"] - 0.12 * (k // 2)) / 1.2
                if u > 0:
                    sx = 1 if k % 4 == 0 else -1
                    vent = Vector(bag.location) + Vector((sx * 0.985 * bag.scale[0], 0.25 * bag.scale[1], -0.1 * bag.scale[2]))
                    out = vent + Vector((sx * 0.08, 0.0, 0.02))
                    p = p.lerp(vent, ease(min(u, 1.0))) if u < 1 else vent.lerp(out, min(u - 1, 1.0))
                    vis = u < 2.0
            o.location = p
        o.hide_render = not vis

    # --- lab computer: proof mass shift, meter fill, LED
    m_on = name == "computer"
    st["mass"].location = (ACU.x + 0.09 - (0.025 * ease((t - W["computer"]) / 0.4) if m_on else 0.0), ACU.y, 0.97)
    lvl = 0.05 + 0.75 * ease((t - W["decides"]) / (W["bad"] - W["decides"] + 0.3)) if m_on else 0.05
    st["fill"].scale = (1, 1, max(lvl, 0.01)); st["fill"].location = (st["mx"].x, st["mx"].y, 0.5 + lvl / 2)
    st["acu_led"].material_slots[0].material = ll.mat("amber_glow" if (m_on and on(t, "bad", 0.0)) else "dark")
    # timeline bars (length in m; 1/25 s -> 0.3, 1/5 s -> 1.5)
    ga = 0.2 * ease((t - start - 0.1) / 0.25) if name == "bars" else 0.0
    gb = 1.0 * ease((t - W["blink2"]) / (W["fifth"] - W["blink2"] + 0.4)) if name == "bars" else 0.0
    for o, g, z in ((st["bar_a"], ga, 0.12), (st["bar_b"], gb, -0.12)):
        o.scale = (max(g, 1e-3), 1, 1); o.location = (BARS.x - 0.55 + g / 2, BARS.y, BARS.z + z)
        o.hide_render = g < 0.005

    # --- tags
    T = st["tags"]
    vis = {
        "slowmo": name == "hook" and on(t, "airbag", 0.2),
        "slowmo2": name == "gas" and on(t, "nitrogen", 0.1) and t < W["gas"],
        "sensors": name == "sensors" and on(t, "sensors", 0.1),
        "slowing": name == "sensors" and on(t, "slowing", 0.1),
        "computer": name == "computer" and on(t, "computer", 0.1),
        "severity": name == "computer" and on(t, "decides", 0.1),
        "deploy": name == "computer" and on(t, "bad", 0.0),
        "unbelted": name == "wall" and on(t, "unbelted", 0.1),
        "solid": name == "wall" and on(t, "wall", 0.1) and t < W["10"] - 0.1,
        "mph": name == "wall" and on(t, "10", 0.1), "kmh": name == "wall" and on(t, "10", 0.1),
        "signal": name == "signal" and on(t, "signal", 0.1),
        "igniter": name == "signal" and on(t, "tiny", 0.1),
        "charge": name == "gas" and on(t, "chemical", 0.1) and t < W["nitrogen"] - 0.05,
        "n2": name == "gas" and on(t, "gas", 0.15),
        "full": name == "full" and on(t, "twentyfifth", 0.2), "ms": name == "full" and on(t, "twentyfifth", 0.2),
        "bag_a": name == "bars", "bag_b": name == "bars" and on(t, "blink2", 0.1),
        "vents": name == "vents" and on(t, "vents", 0.1),
        "escape": name == "vents" and on(t, "escape", 0.1),
        "goal": name == "goal" and on(t, "goal", 0.3),
        "soak": name == "soak" and on(t, "soaks", 0.1),
        "inches": name == "inches" and on(t, "10in", 0.1), "cm": name == "inches" and on(t, "10in", 0.1),
        "kids": name == "kids" and on(t, "kids", 0.1),
        "blink": name == "hero" and on(t, "blink3", 0.1),
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()
    ll.show(st["arrow_in"], name == "inches" and on(t, "chest", 0.1))
    ll.show(st["arrow_in2"], name == "inches" and on(t, "chest", 0.1))

    # --- Rivet: driver / lab presenter / track
    from ll import CI_LOC
    seated = dict(ll.RIVET_POSES["seated"])
    drive = dict(seated); drive.update({"shoulder_R": (-80, -4, 0), "elbow_R": (-18, 0, 0), "shoulder_L": (-80, 4, 0), "elbow_L": (-18, 0, 0)})
    extra = {}
    rz = 0.0
    if name in INSIDE:
        rloc = _c(*SEAT_RIV); pose = dict(drive)
        if f > 0.05 or name in ("goal", "soak"):
            pose.update({"shoulder_R": (-25, -28, 0), "elbow_R": (-30, 0, 0), "shoulder_L": (-25, 28, 0), "elbow_L": (-30, 0, 0)})
        if name == "inches":
            pose.update({"shoulder_R": (-58, -6, 0), "elbow_R": (-38, 0, 0), "shoulder_L": (-58, 6, 0), "elbow_L": (-38, 0, 0)})
        if name == "hook":
            lean = 14 * ease((t - W["airbag"]) / 0.4)
            pose["chest"] = (lean, 0, 0); pose["head"] = (lean * 0.6, 0, 0)
        elif name == "goal":
            lean = 6 + 10 * ease((t - start) / 1.5)
            pose["chest"] = (lean, 0, 0); pose["head"] = (lean * 0.5, 0, 0)
        elif name == "soak":
            u = ease((t - W["soaks"]) / 1.0) - 0.7 * ease((t - W["bouncing"]) / 1.0)
            pose["chest"] = (16 + 12 * u, 0, 0); pose["head"] = (10 + 8 * u, 0, 0)
        elif name == "kids":
            pose["head"] = (0, 0, 70 * ease((t - start) / 0.6)); pose["chest"] = (0, 0, 15 * ease((t - start) / 0.6))
            pose["shoulder_L"] = (-20, 60, 0); pose["elbow_L"] = (-40, 0, 0)
    elif name in LAB:
        rloc = RIV_LAB; rz = 25.0
        pose = "present" if name in ("computer", "full", "bars") else "stand"
        if name == "bars":
            rloc = (BARS.x - 0.85, 2.0, 0.0); rz = 20.0
        extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    else:
        rloc = _t(1.6, YHIT - 0.6, 0.0); rz = 20.0
        pose = "thumbs" if name == "hero" else ("wave" if name == "outro" else "stand")
        if name == "outro":
            extra = {"elbow_R": (0, 18 * math.sin(t * 7), 0)}
    ll.set_pose(J, pose, extra)
    ll.show(st["rivet"], name in INSIDE or name in ("computer", "full", "bars", "hero", "outro"))
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
    blink = (name == "blink" and W["blink"] <= t < W["blink"] + 0.2) or (name == "bars" and W["blink2"] <= t < W["blink2"] + 0.2)
    for o in st["eyes"]:
        o.material_slots[0].material = ll.mat("dark") if blink else st["eye_mat"][o.name]
