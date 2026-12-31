"""Articulated meshes. Local +X is right, +Y forward, +Z up. Sizes are radii."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

Vec = tuple[float, float, float]
UP = (0.0, 0.0, 1.0)
RIGHT = (1.0, 0.0, 0.0)
FORWARD = (0.0, 1.0, 0.0)


@lru_cache(maxsize=512)
def pigment(color: int) -> Vec:
    return (color >> 16) / 255, ((color >> 8) & 255) / 255, (color & 255) / 255


def scaled(v: Vec, k: float) -> Vec:
    return v[0] * k, v[1] * k, v[2] * k


def cross(a: Vec, b: Vec) -> Vec:
    x, y, z = a
    i, j, k = b
    return y * k - z * j, z * i - x * k, x * j - y * i


class Pose:
    """A local joint frame writing into its parent's instance stream."""

    def __init__(
        self,
        parts: list[Any],
        center: Vec,
        i: Vec = RIGHT,
        j: Vec = FORWARD,
        k: Vec = UP,
    ):
        self.parts, self.center = parts, center
        self.i, self.j, self.k = i, j, k

    def vector(self, x: float, y: float, z: float) -> Vec:
        i, j, k = self.i, self.j, self.k
        return (
            i[0] * x + j[0] * y + k[0] * z,
            i[1] * x + j[1] * y + k[1] * z,
            i[2] * x + j[2] * y + k[2] * z,
        )

    def point(self, x: float, y: float, z: float) -> Vec:
        a, b, c = self.vector(x, y, z)
        return a + self.center[0], b + self.center[1], c + self.center[2]

    def joint(
        self,
        x: float,
        y: float,
        z: float,
        yaw: float = 0,
        pitch: float = 0,
        roll: float = 0,
        scale: float = 1,
    ) -> Pose:
        c, s = math.cos(yaw), math.sin(yaw)
        u, v = math.cos(pitch), math.sin(pitch)
        a, b = math.cos(roll), math.sin(roll)
        return Pose(
            self.parts,
            self.point(x, y, z),
            self.vector(
                (c * a - s * v * b) * scale, (s * a + c * v * b) * scale, -u * b * scale
            ),
            self.vector(-s * u * scale, c * u * scale, v * scale),
            self.vector(
                (c * b + s * v * a) * scale, (s * b - c * v * a) * scale, u * a * scale
            ),
        )

    def part(
        self,
        x: float,
        y: float,
        z: float,
        w: float,
        d: float,
        h: float,
        color: int,
        shape: int = 0,
        taper: float = 0,
        glow: float = 0,
    ) -> None:
        self.parts.append(
            (
                *self.point(x, y, z),
                *scaled(self.i, w),
                *scaled(self.j, d),
                *scaled(self.k, h),
                *pigment(color),
                shape,
                taper,
                glow,
            )
        )

    def link(
        self,
        a: Vec,
        b: Vec,
        r: float,
        color: int,
        taper: float = 0,
        shape: int = 2,
        glow: float = 0,
    ) -> None:
        """Turn a bone, barrel or horn to the segment between two sockets."""
        x, y, z = a
        dx, dy, dz = b[0] - x, b[1] - y, b[2] - z
        length = math.hypot(dx, dy, dz)
        if length < 1e-6:
            return
        k = (dx / length, dy / length, dz / length)
        i = cross(k, UP if abs(k[2]) < 0.96 else RIGHT)
        i = scaled(i, 1 / math.hypot(*i))
        j = cross(k, i)
        center = self.point(x + dx * 0.5, y + dy * 0.5, z + dz * 0.5)
        bone = Pose(
            self.parts, center, self.vector(*i), self.vector(*j), self.vector(*k)
        )
        bone.part(0, 0, 0, r, r, length * 0.5, color, shape, taper, glow)


def shell(n: int) -> Any:
    """Indexed rings with paired seam samples to form planar bevel faces."""
    vertices = []
    indices: list[int] = []
    for j in range(n // 2 + 1):
        t = math.pi * (j / n * 2 - 0.5)
        for i in range(n):
            a = math.tau * i / n
            vertices.append(
                (math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), math.sin(t))
            )
            if j:
                p = j * n + i
                q = j * n + (i + 1) % n
                indices.extend((p - n, q - n, q, p - n, q, p))
    return np.array(vertices, dtype="f4"), np.array(indices, dtype="i4")


class Cast:
    """Share a single instance stream across actors and two distance bands."""

    def __init__(self, ctx: Any, root: Path):
        self.shader = ctx.program(
            vertex_shader=(root / "actor.vert").read_text(),
            fragment_shader=(root / "actor.frag").read_text(),
        )
        self.stream = ctx.buffer(reserve=72 * 512, dynamic=True)
        self.meshes = []
        for count in (16, 8):
            v, idx = shell(count)
            self.meshes.append(
                ctx.vertex_array(
                    self.shader,
                    [
                        (ctx.buffer(v), "3f", "unit"),
                        (
                            self.stream,
                            "3f 3f 3f 3f 3f 3f /i",
                            "base",
                            "axisX",
                            "axisY",
                            "axisZ",
                            "paint",
                            "style",
                        ),
                    ],
                    ctx.buffer(idx),
                )
            )
        self.last_pose: Any = None
        self.last_image: Any = None
        self.last_rect: Any = None
        self.slope = 1.7
        self.bands: list[list[Any]] = [[], []]

    def actor(
        self, p: Any, x: float, y: float, z: float, angle: float, size: float
    ) -> Pose | None:
        dx, dy = x - p.x, y - p.y
        a, b = math.cos(p.angle), math.sin(p.angle)
        distance = a * dx + b * dy
        if distance < 0.08 or abs(
            a * dy - b * dx
        ) > distance * self.slope + size * math.hypot(self.slope, 1):
            return None
        c, s = math.cos(angle) * size, math.sin(angle) * size
        return Pose(
            self.bands[int(distance > 3.45 * size)],
            (x, y, z),
            (-s, c, 0),
            (c, s, 0),
            (0, 0, size),
        )

    def draw(self, world: Any, game: Any) -> None:
        self.slope = 1 / world.shader["view"].value[2]
        for band in self.bands:
            band.clear()
        land = game.game_map.terrain
        for scout in game.sector.scouts.cats:
            pose = self.actor(
                game.player,
                scout.x,
                scout.y,
                land.floor(scout.x, scout.y),
                scout.angle,
                0.46,
            )
            if pose:
                cat(pose, scout, land.clock)
        from .bestiary import build

        for b in game.entity_manager.get_active_enemies():
            size = float(b.type_data.get("scale", 1))
            pose = self.actor(
                game.player, b.x, b.y, land.floor(b.x, b.y), b.angle, size
            )
            if pose:
                timer = game.sector.timer if b is game.sector.guard else b.attack_timer
                build(pose, b, land.clock, timer, pose.parts is self.bands[1])
        from .midway_models import rounds
        from .performers import team

        rounds(self, game)
        team(self, game)
        for key in ("eye", "view", "shift", "lamps", "tints"):
            self.shader[key].write(world.shader[key].read())
        for mesh, band in zip(self.meshes, self.bands, strict=True):
            if band:
                self.submit(mesh, band)

    def submit(self, mesh: Any, band: list[Any]) -> None:
        data = np.asarray(band, dtype="f4")
        if self.stream.size < data.nbytes:
            self.stream.orphan(data.nbytes * 2)
        self.stream.write(data)
        mesh.render(instances=len(band))

    def compose(self, world: Any, screen: Any, parts: list[Any], flash: float) -> None:
        import pygame as pg

        # A new resize always allocates a fresh surface. Never reuse across
        # cameras, animation changes or even a one-frame lighting impulse.
        key = (world.hands, flash, parts)
        if key == self.last_pose:
            screen.blit(self.last_image, self.last_rect, self.last_rect)
            return
        self.shader["eye"].value = (0.0, 0.0, 0.0)
        self.shader["view"].value = (0.0, 1.0, -1.125, 2.0)
        self.shader["shift"].value = 0.0
        lamps = np.zeros((4, 4), dtype="f4")
        lamps[0] = (0.06, 0.65, 0.03, flash)
        self.shader["lamps"].write(lamps)
        self.shader["tints"].write(world.shader["tints"].read())
        # Scene colour and linear depth are already on CPU for the HUD.
        world.frame.clear()
        self.submit(self.meshes[0], parts)
        world.frame.read_into(world.raw, components=4)
        # Only upscale and blend the occupied part of the transparent pass.
        area = world.hands.get_bounding_rect()
        rect = pg.Rect([v * world.scale for v in area])
        self.last_pose = key
        self.last_rect = rect
        self.last_image = world.hands if world.scale == 1 else world.overlay
        if world.scale != 1 and rect:
            pg.transform.scale(
                world.hands.subsurface(area), rect.size, world.overlay.subsurface(rect)
            )
        screen.blit(self.last_image, rect, rect)


def cat(root: Pose, scout: Any, tick: int) -> None:
    """Four-beat gait, haunches, counter-swinging tail and expressive ears."""
    coat, mask = {
        "Pixel": (0x443331, 0xF59133),
        "Friday": (0xFFEEE0, 0x958A88),
        "Jarvis": (0xC7A47C, 0x412C28),
    }[scout.name]
    phase = scout.stride if scout.moving else 0.0
    beat = math.sin(phase)
    body = root.joint(0, 0, 0.366 + 0.026 * abs(beat), pitch=0.055 * beat)
    body.part(0, 0, 0, 0.148, 0.36, 0.158, coat)
    body.part(0, -0.22, 0.01, 0.17, 0.19, 0.18, coat)
    if scout.name == "Pixel":
        body.part(0.085, -0.12, 0.081, 0.11, 0.18, 0.105, mask)
        body.part(-0.11, 0.09, -0.01, 0.09, 0.13, 0.118, mask)
    head = body.joint(
        0, 0.296, 0.165, yaw=0.16 * math.sin(0.044 * tick), pitch=-0.08 * beat
    )
    head.part(0, 0, 0, 0.177, 0.15, 0.161, coat)
    head.part(0, 0.088, -0.024, 0.139, 0.108, 0.128, mask)
    for sign in (-1, 1):
        head.part(0.068 * sign, 0.17, 0.015, 0.044, 0.024, 0.039, 0x20161B)
        for i in (-1, 0, 1):
            head.link(
                (0.06 * sign, 0.207, -0.05),
                (0.218 * sign, 0.16, -0.05 + i * 0.04),
                0.0026,
                0xFFF7DD,
                -0.72,
            )
        head.part(0.102 * sign, 0, 0.146, 0.065, 0.05, 0.108, mask, 2, -0.88)
        head.part(0.102 * sign, 0.034, 0.151, 0.043, 0.022, 0.068, 0xE88F87, 2, -0.8)
        head.part(0.068 * sign, 0.179, 0.013, 0.034, 0.019, 0.029, 0x60FAFF, glow=0.3)
        head.part(0.068 * sign, 0.195, 0.013, 0.012, 0.009, 0.023, 0x100F18)
        head.part(0.04 * sign, 0.18, -0.057, 0.058, 0.044, 0.045, 0xF7EEE0)
        for hip in (-1, 1):
            x = 0.102 * sign
            y = hip * 0.21
            swing = sign * hip * beat
            paw = (
                x,
                y + 0.103 * swing,
                0.04 + max(0.0, sign * hip * math.cos(phase) * 0.074) * scout.moving,
            )
            knee = (x, y - 0.057 * hip + 0.06 * swing, 0.205)
            root.link((x, y, 0.36), knee, 0.071, coat, -0.27, 0)
            root.link(knee, paw, 0.039, mask, -0.16)
            root.part(*paw, 0.05, 0.077, 0.043, mask)
    head.part(0, 0.223, -0.036, 0.029, 0.022, 0.018, 0x321D21)
    body.part(0, 0.227, 0.057, 0.158, 0.045, 0.161, 0x32DDD9, glow=0.5)
    body.part(0, 0.324, -0.046, 0.045, 0.026, 0.049, 0xFFD056, glow=0.45)
    root.part(0, 0, 0.012, 0.226, 0.465, 0.012, 0x161B31)
    tip = (0.0, -0.31, 0.39)
    for i in range(1, 8):
        end = (
            0.135 * math.sin(i * 0.31 + tick * 0.04) * i / 7,
            -0.31 - 0.058 * i,
            0.39 + 0.05 * i + 0.018 * math.sin(tick * 0.05 + i),
        )
        root.link(tip, end, 0.037, mask)
        root.part(*end, 0.037, 0.037, 0.037, mask)
        tip = end
