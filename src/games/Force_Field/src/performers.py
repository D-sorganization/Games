"""Articulated family crew. Local space is measured up from the soles."""

from __future__ import annotations

from math import cos, hypot, sin, sqrt
from typing import Any

from . import arsenal, rig
from .arsenal import ALLOY, RUBBER, SLEEVES, STEEL
from .models import Pose, Vec

# Hair, trousers, signature trim
LOOK = {
    "Dayna": (0xFFD38A, 0x324360, 0x68DCF6),
    "Jasper": (0xE7B85F, 0x243046, 0xFFB52B),
    "Jens": (0x593E35, 0x514D56, 0xB689FF),
    "Dieter": (0xBA7648, 0x323742, 0x35F3E1),
    "William": (0xFFE082, 0x976839, 0xD67C28),
    "Claire": (0x693729, 0xEFB8CB, 0xFF92C0),
    "Opa": (0xCBA588, 0x4A4742, 0xEFBD65),
    "Oma": (0xFFEACC, 0x415983, 0x94E8E6),
    "Ezri": (0xB56A3A, 0x1D223A, 0xFFE678),
    "Zac": (0x211D26, 0x233C5A, 0x2BF4FF),
}
SKIN = 0xE5A07B
SMALL = {"William", "Ezri", "Claire"}


def face(h: Pose, n: str, t: float, far: bool) -> None:
    hair, _, light = LOOK[n]
    h.part(0, 0, 0, 0.099, 0.093, 0.12, 0xFAC1A3 if n == "Jens" else SKIN, taper=0.14)
    h.part(0, 0.087, -0.021, 0.017, 0.021, 0.018, SKIN)
    beard = n in ("Dieter", "Zac", "Opa")
    if beard:
        h.part(0, 0.031, -0.069, 0.092, 0.081, 0.063, hair)
    h.part(0, 0.112 if beard else 0.084, -0.058, 0.027, 0.011, 0.006, 0x692E2C)
    specs = n in ("Dayna", "Oma", "Opa", "Dieter")
    if specs:
        h.part(0, 0.096, 0, 0.026, 0.004, 0.004, RUBBER)
    if n not in ("Jens", "Opa", "William"):
        h.part(0, -0.018, 0.056, 0.109, 0.104, 0.084, hair)
    if n == "Claire":
        for s in (-1, 1):
            h.part(0.031 * s, -0.005, 0.145, 0.042, 0.023, 0.029, 0xFFFDEB)
    for s in (-1, 1):
        h.part(0.095 * s, 0, -0.016, 0.017, 0.013, 0.026, SKIN)
        if n == "Zac" and s == 1:
            h.part(0.074, 0.004, 0.017, 0.039, 0.095, 0.066, STEEL, 1)
            h.part(0.062, 0.099, 0.017, 0.021, 0.011, 0.02, light, glow=1.0)
            h.part(0.081, -0.083, 0.017, 0.014, 0.016, 0.036, light, 1, glow=0.6)
            continue
        if specs:
            h.part(0.044 * s, 0.093, 0, 0.043, 0.006, 0.031, RUBBER, 1)
            if n != "Dieter":
                h.part(0.044 * s, 0.099, 0, 0.037, 0.004, 0.024, 0xE8B79C, 1)
            h.part(0.093 * s, 0.042, 0, 0.004, 0.055, 0.006, RUBBER)
        if n != "Dieter":
            lid = h.joint(0.043 * s, 0.102 if specs else 0.084, 0, roll=0.19 * s)
            lid.part(0, 0, 0, 0.01, 0.006, 0.014 if cos(t) < 0.991 else 0.003, RUBBER)
            lid.part(0, -0.003, 0.022, 0.019, 0.006, 0.004, hair)
        if n == "Jens":
            h.part(0.08 * s, 0, 0.074, 0.004, 0.006, 0.011, hair)
            continue
        if n == "Opa":
            h.part(0.086 * s, -0.026, 0.037, 0.027, 0.067, 0.066, hair)
            h.part(0, -0.078, 0.038, 0.097, 0.033, 0.061, hair)
        elif n in ("Oma", "Ezri", "Claire", "Dayna"):
            length = {"Dayna": 0.19, "Oma": 0.105, "Claire": 0.116, "Ezri": 0.157}[n]
            for j in range(1 if far else 5):
                a = (j + 0.36) * 0.37 if not far else 1.0
                strand = h.joint(
                    0.094 * s * sin(a),
                    -0.084 * cos(a),
                    0.084 - length,
                    pitch=0.043 * sin(t + j),
                )
                strand.part(
                    0,
                    0,
                    0,
                    0.04,
                    0.039,
                    length,
                    hair if j % 2 else hair - 0x130E07,
                    taper=-0.13,
                )
            h.part(0, -0.077, -0.016, 0.098, 0.039, length * 0.81, hair)
        elif not far:
            for j in range(6):
                tuft = h.joint(
                    0.014 * j * s,
                    -0.025 + 0.028 * cos(j),
                    0.114 + 0.016 * sin(j),
                    roll=s * j * 0.093 - 0.34,
                    pitch=0.029 * j,
                )
                tuft.part(
                    0,
                    0,
                    0,
                    0.018,
                    0.081,
                    0.069 if n != "Dieter" else 0.04,
                    hair if j % 2 else hair - 0x120E0B,
                    taper=-0.65,
                )
        elif n == "William":
            h.part(0, 0, 0.109, 0.079, 0.073, 0.043, hair)


def body(
    root: Pose,
    name: str,
    state: str,
    weapon: str,
    tick: int,
    phase: float,
    kick: float,
    dip: float,
    far: bool,
    aim: float = 0.0,
) -> Vec | None:
    from .crew import GAITS

    shirt = SLEEVES[name]
    _, pants, trim = LOOK[name]
    small = name in SMALL
    dead = state == "death"
    if dead:
        root = root.joint(-0.37, 0, 0.143, roll=1.56)
    speed, sway = GAITS.get(name, (2.0, 4))
    u = phase * speed
    beat = sin(u) if state in ("stride", "dash") else 0.0
    t = tick * 0.067
    duck = state == "crouch"
    leap = state == "jump"
    dash = state == "dash"
    lift = 0.431 - 0.193 * duck - 0.085 * dash - 0.072 * small + 0.022 * abs(beat)
    lean = (
        0.16 * (state == "hit")
        - 0.34 * dash
        - 0.17 * duck
        - 0.09 * (name in ("Oma", "Opa"))
    )
    if state == "shield":
        lean += 0.12
    torso = root.joint(
        beat * sway * 0.002,
        0,
        lift + 0.006 * sin(t),
        yaw=0.067 * beat,
        pitch=lean,
        roll=sway * 0.008 * beat,
    )
    width = 0.152 if name in ("Zac", "Opa", "Dieter") else 0.127
    torso.part(0, 0, 0, 0.124, 0.091, 0.092, pants)
    torso.part(0, 0, 0.139, width, 0.092, 0.202, shirt, taper=0.16)
    torso.part(0, 0, 0.029, 0.129, 0.097, 0.028, RUBBER, 2)
    torso.part(0, 0, 0.306, 0.083, 0.084, 0.038, shirt, 2)
    if name == "Claire":
        torso.part(0, 0, -0.024, 0.173, 0.126, 0.067, trim, 2, -0.25)
    if name == "William":
        for j in range(3):
            torso.part(
                0,
                0,
                0.156 + j * 0.039,
                0.142,
                0.096,
                0.014,
                (trim, pants, RUBBER)[j],
                2,
            )
    if name == "Zac":
        for i in range(5):
            torso.part(
                0, -0.083, 0.066 + i * 0.047, 0.108 - i * 0.009, 0.05, 0.021, STEEL, 1
            )
            torso.part(
                0, -0.133, 0.066 + i * 0.047, 0.029, 0.006, 0.009, trim, 1, glow=0.79
            )
    if not far and name in ("Dieter", "Jasper", "Dayna", "Opa") and weapon != "blower":
        torso.part(0, -0.101, 0.161, 0.081, 0.038, 0.127, STEEL, 1)
        torso.part(0, -0.144, 0.161, 0.055, 0.041, 0.113, trim, 2, glow=0.55)
        for j in range(6):
            torso.part(0, -0.144, 0.058 + j * 0.041, 0.058, 0.047, 0.009, RUBBER, 2)
    if weapon == "blower":
        torso.part(0, -0.132, 0.158, 0.134, 0.082, 0.173, 0xFF6116, 1)
        torso.link((0, -0.175, 0.158), (0, -0.228, 0.158), 0.106, RUBBER)
        for i in range(6):
            torso.joint(0, -0.233, 0.158, roll=i * 0.524).part(
                0, 0, 0, 0.096, 0.007, 0.006, STEEL
            )
    head = torso.joint(
        0,
        0.036,
        0.452 if small else 0.433,
        yaw=0.081 * sin(t * 0.55),
        pitch=-lean * 0.78,
        scale=1.36 if small else 1.08,
    )
    face(head, name, t, far)
    if dead:
        gun = Pose([], (0, 0.1, 0.15))
        tip = None
    else:
        gun = Pose(
            [], (0.107, 0.134 - 0.0019 * kick, 0.239 - 0.076 * dip + 0.002 * kick)
        )
        gun = gun.joint(
            0,
            0,
            0,
            yaw=0.197,
            pitch=aim + kick * 0.006 - 0.48 * dip - lean,
            roll=0.54 * dip,
        )
        mount = Pose(
            root.parts,
            torso.point(*gun.point(0, 0.099, 0) if weapon == "boozer" else gun.center),
            torso.vector(*gun.i),
            torso.vector(*gun.j),
            torso.vector(*gun.k),
        )
        tip = arsenal.equip(mount, weapon, tick, kick / 27, dip, far)
    for s in (-1, 1):
        cyborg = name == "Zac" and s == 1
        skin = ALLOY if cyborg else SKIN
        shoulder = (width * s, 0.0, 0.248)
        reach = 0.087 if weapon in ("c4", "pistol") else 0.17
        if weapon == "boozer":
            hand = gun.point(0.063 * s, 0.22 if s == -1 else 0.111, -0.069)
        else:
            hand = gun.point(0.023 * s, reach if s == -1 else -0.013, 0.009)
        # Solve two equal arm lengths in the plane of the grip and elbow pole.
        dx, dy, dz = (hand[i] - shoulder[i] for i in range(3))
        length = max(0.001, hypot(dx, dy, dz))
        projection = (0.39 * s * dx - dz) / length**2
        a, b, c = 0.39 * s - projection * dx, -projection * dy, -1 - projection * dz
        bend = sqrt(max(0.00036, 0.196**2 - length**2 * 0.25)) / max(
            0.001, hypot(a, b, c)
        )
        elbow = (
            width * s + dx * 0.5 + a * bend,
            dy * 0.5 + b * bend,
            0.248 + dz * 0.5 + c * bend,
        )
        arm = skin if name == "Dieter" else shirt
        torso.link(shoulder, elbow, 0.054, arm, -0.23, 0)
        torso.link(shoulder, elbow, 0.042, arm, -0.13)
        torso.part(*shoulder, 0.059, 0.069, 0.063, STEEL if cyborg else arm)
        torso.part(*elbow, 0.048, 0.047, 0.052, arm)
        bare = name in ("Jasper", "Jens", "Oma", "Ezri", "Dieter", "Zac")
        torso.link(elbow, hand, 0.044, skin if bare else shirt, -0.15)
        torso.part(*hand, 0.044, 0.05, 0.049, skin)
        if not far:
            palm = torso.joint(*hand)
            for f in (-1, 0, 1):
                palm.part(s * 0.031, 0.022 * f, 0.007, 0.018, 0.014, 0.034, skin)
            torso.part(s * 0.081, -0.084, 0.181, 0.019, 0.012, 0.137, RUBBER, 1)
            torso.part(
                s * 0.081, -0.099, 0.164, 0.014, 0.009, 0.043, trim, 1, glow=0.35
            )
            torso.part(s * 0.127, -0.033, 0.029, 0.029, 0.042, 0.043, STEEL, 1)
            torso.part(
                s * (width + 0.056), 0, 0.249, 0.014, 0.045, 0.018, trim, glow=0.4
            )
        x = 0.077 * s
        up = (0.088 * max(0.0, s * cos(u)) if beat else 0.0) + leap * (
            0.146 if s > 0 else 0.05
        )
        foot = (x * 1.18, s * beat * 0.162 - 0.049 * duck, 0.045 + up)
        knee = (
            x * 1.28,
            0.055 + 0.073 * s * beat + 0.125 * duck + 0.067 * dash + 0.11 * leap,
            (lift + up) * 0.49,
        )
        root.link((x, 0, lift), knee, 0.062, pants, -0.16)
        root.part(*knee, 0.056, 0.059, 0.056, pants)
        boot = 0x145641 if name == "Claire" else RUBBER
        root.link(knee, foot, 0.047, boot if name == "Claire" else pants, -0.16)
        shoe = root.joint(*foot, pitch=-up * 2.1)
        shoe.part(0, 0.021, 0, 0.056, 0.097, 0.048, boot)
        if not far:
            shoe.part(0, 0, 0.043, 0.054, 0.052, 0.057, boot, 2)
            shoe.part(0, 0, 0.082, 0.057, 0.054, 0.009, STEEL, 2)
            root.part(x * 1.44, -0.018, lift - 0.068, 0.039, 0.071, 0.053, pants, 1)
            shoe.part(0, 0.021, -0.033, 0.054, 0.088, 0.013, STEEL)
            shoe.part(0, -0.066, 0, 0.027, 0.007, 0.012, trim, 1)
    return tip


def leader(game: Any, world: Any) -> None:
    from . import illumination, motion

    p = game.player
    height = rig.HEIGHTS[game.hero]
    force, dip = arsenal.action(game)
    z = -0.972 + 0.305 * p.elevation
    # Projected sole height for the shoulder pass, separate from the world eye.
    size = round(height * 0.73)
    if not p.falling:
        illumination.footprint(game.screen, 425, 690, size, p.elevation)
    if p.shield_active:
        motion.bubble(game, 425, round(360 - z * 326), size)
    root = Pose([], (-0.660, 2.21, z)).joint(0, 0, 0, yaw=-0.46, scale=height / 461)
    tip = body(
        root,
        game.hero,
        rig.select(p),
        p.current_weapon,
        game.game_map.terrain.clock,
        p.bob_phase,
        force,
        dip,
        False,
        p.pitch * 0.00092,
    )
    world.actors.compose(world, game.screen, root.parts, max(0.0, force * 0.034))
    if tip:
        x, y, z = tip
        motion.discharge(game, round(640 + 720 * x / y), round(360 - 720 * z / y), 0.57)


def team(cast: Any, game: Any) -> None:
    from math import dist

    squad = game.sector.squad
    terrain = game.game_map.terrain
    for m in squad.members.values():
        if squad.leader and dist((m.x, m.y), squad.leader) < 0.75:
            continue
        root = cast.actor(
            game.player,
            m.x,
            m.y,
            terrain.floor(m.x, m.y),
            m.angle,
            0.94 * rig.HEIGHTS[m.name] / 434,
        )
        if root:
            state = ("stride" if m.moving else "idle") if m.body.alive else "death"
            gun = m.fired_gun if m.flash and m.fired_gun else m.gun
            tip = body(
                root,
                m.name,
                state,
                gun,
                terrain.clock,
                squad.ticks * 0.13,
                m.flash * 2,
                0,
                root.parts is cast.bands[1],
            )
            if tip and m.flash > 3:
                x, y = m.aim
                end = (x, y, terrain.floor(x, y) + 0.45)
                Pose(root.parts, (0, 0, 0)).link(tip, end, 0.004, 0x86F5FF, glow=1.0)
                Pose(root.parts, tip).part(
                    0, 0, 0, 0.042, 0.042, 0.042, 0xFFB42A, glow=1.0
                )
