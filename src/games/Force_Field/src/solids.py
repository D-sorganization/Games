"""Collision volumes shared by the gallery mesh, movement and shot tests."""

from __future__ import annotations

from typing import Any, NamedTuple

Point = tuple[float, float, float]
BODY_RADIUS = 0.16
BOOM_RADIUS = 0.14
TOP = 2.95
SOFFIT = 2.72
TOWER_HEIGHT = 1.39


class Box(NamedTuple):
    """Closed axis-aligned solid expressed in world units."""

    origin: Point
    size: Point
    layer: int = 8

    def intersects(self, start: Point, end: Point, margin: float = 0) -> bool:
        """Intersect the entire segment, including grazing or parallel rays."""
        near, far = 0.0, 1.0
        for a, b, base, extent in zip(start, end, self.origin, self.size, strict=True):
            lo, hi = base - margin, base + extent + margin
            if a == b:
                if a < lo or a > hi:
                    return False
                continue
            left, right = (lo - a) / (b - a), (hi - a) / (b - a)
            near, far = max(near, min(left, right)), min(far, max(left, right))
            if near > far:
                return False
        return True


def gallery(center: int, radius: int) -> tuple[Box, ...]:
    """Keep the cave roof walkable all the way to both portals."""
    start = center - radius
    boxes = [
        Box((start, center, SOFFIT), (2 * radius + 1, 2, TOP - SOFFIT)),
        Box((center, center - 2, SOFFIT), (1, 2, TOP - SOFFIT)),
        Box((center, center + 2, SOFFIT), (1, 1, TOP - SOFFIT)),
    ]
    for sign in (-1, 1):
        axis = center + 0.5
        tower = axis + sign * radius
        for y in (center + 0.08, center + 1.78):
            for offset in (-0.55, 0.35):
                boxes.append(Box((tower + offset, y, TOP), (0.2, 0.2, TOWER_HEIGHT)))
        boxes.append(
            Box((tower - 0.7, center - 0.1, TOP + TOWER_HEIGHT), (1.4, 2.2, 0.2))
        )
        for j in range(2, radius):
            x = axis + sign * j
            boxes.append(Box((x - 0.04, center + 0.01, TOP), (0.08, 0.08, 0.35)))
            boxes.append(Box((x - 0.5, center + 0.01, TOP + 0.32), (1, 0.06, 0.05)))
        boxes.append(
            Box((axis + sign * 3.4 - 0.91, center - 0.9, -0.3), (1.82, 3, 3.02), 6)
        )
    return tuple(boxes)


def obstructed(land: Any, start: Point, end: Point, margin: float = 0) -> bool:
    """Reject faraway queries before doing per-structure slab tests."""
    if not land.site:
        return False
    center = len(land.z) // 2
    if (
        max(start[1], end[1]) + margin < center - 2
        or min(start[1], end[1]) - margin > center + 3
    ):
        return False
    return any(box.intersects(start, end, margin) for box in land.solids)


def pier_collision(land: Any, player: Any) -> bool:
    """Stop a fall or low jump into either foundation of the upper deck."""
    if player.upper:
        return False
    c = len(land.z) // 2
    if not c - 1.1 <= player.y <= c + 2.3:
        return False
    foot = (player.x, player.y, 1.0)
    return any(
        box.layer == 6 and box.intersects(foot, foot, BODY_RADIUS)
        for box in land.solids
    )


def tower_collision(
    land: Any, player: Any, previous: tuple[float, float] | None = None
) -> bool:
    """Keep feet on the walkway while checking posts and the canopy overhead."""
    feet = (TOP if player.upper else land.floor(player.x, player.y)) + player.elevation
    if feet + 0.8 < TOP:
        return False
    base = player.x, player.y, feet + BODY_RADIUS + 0.001
    head = player.x, player.y, feet + 0.8 - player.duck_depth - BODY_RADIUS - 0.001
    # Only posts and the canopy project beyond the deck. The approach
    # stairs touch its lip, which must remain a legal final step.
    if not player.upper:
        return any(
            (
                box.origin[2] >= TOP
                and (box.size[2] >= TOWER_HEIGHT or box.origin[2] >= TOP + TOWER_HEIGHT)
            )
            and box.intersects(base, head, BODY_RADIUS)
            for box in land.solids
        )
    if obstructed(land, base, head, BODY_RADIUS):
        return True
    if previous is None:
        return False
    # A diagonal can touch the side of a post without either end inside it.
    return any(
        obstructed(land, (*previous, end[2]), end, BODY_RADIUS) for end in (base, head)
    )


def corners(x: float, y: float, radius: float) -> tuple[tuple[float, float], ...]:
    """Sample all four corners of a footprint narrower than a cell."""
    return (
        (x - radius, y - radius),
        (x - radius, y + radius),
        (x + radius, y - radius),
        (x + radius, y + radius),
    )


def cuts_corner(
    arena: Any,
    x: float,
    y: float,
    u: float,
    v: float,
    radius: float,
    eye: float | None = None,
) -> bool:
    """Check the portion of a diagonal substep missed by endpoint tests.

    For a square moving less than a tile, an intermediate cell is possible
    only if a corner crosses both a row and a column. The exact traversal
    orders those crossings, including a simultaneous touch at a vertex.
    """
    if x == u or y == v:
        return False
    for dx, dy in corners(0, 0, radius):
        if int(x + dx) == int(u + dx) or int(y + dy) == int(v + dy):
            continue
        from .terrain import Terrain
        from .trace import crossings

        land = getattr(arena, "terrain", None)
        for (i, j), _ in crossings((x + dx, y + dy), (u + dx, v + dy)):
            if arena.is_wall(i + 0.5, j + 0.5):
                return True
            if (
                eye is not None
                and isinstance(land, Terrain)
                and land.floor(i + 0.5, j + 0.5) >= eye - 0.06
            ):
                return True
    return False


def camera_blocked(arena: Any, point: Point, previous: Point | None = None) -> bool:
    """Keep the camera near plane away from walls, steps and gallery beams."""
    from .terrain import Terrain

    x, y, eye = point
    land = getattr(arena, "terrain", None)
    terrain = isinstance(land, Terrain)
    for a, b in corners(x, y, BOOM_RADIUS):
        if arena.is_wall(a, b) or (
            isinstance(land, Terrain) and land.floor(a, b) >= eye - 0.06
        ):
            return True
    if previous and cuts_corner(
        arena, previous[0], previous[1], x, y, BOOM_RADIUS, eye
    ):
        return True
    return terrain and obstructed(land, previous or point, point, 0.10)


class Footprint:
    """Expand the shared axis-by-axis wall query by the runner's half-width."""

    def __init__(self, arena: Any) -> None:
        self.arena = arena

    def __getattr__(self, name: str) -> Any:
        """Delegate tile metadata to the underlying map without copying its grid."""
        return getattr(self.arena, name)

    def is_wall(self, x: float, y: float) -> bool:
        """Test a square narrower than a tile against grid-aligned walls."""
        return any(self.arena.is_wall(*point) for point in corners(x, y, BODY_RADIUS))


def upper_support(land: Any, x: float, y: float, elevation: float) -> float:
    """Catch a descending footprint on a rail without snapping a walker up onto it."""
    support = 0.0
    if elevation <= 0 or not land or not land.site:
        return support
    for box in land.solids:
        u, v, z = box.origin
        w, h, t = box.size
        lip = z + t - TOP
        if (
            support < lip <= elevation + 1e-6
            and u - BODY_RADIUS <= x <= u + w + BODY_RADIUS
            and v - BODY_RADIUS <= y <= v + h + BODY_RADIUS
        ):
            support = lip
    return support


def upper_clearance(land: Any, x: float, y: float) -> float:
    """Limit leaps under the tower roof, including its overhanging lip."""
    if not land or not land.site:
        return float("inf")
    axis = len(land.z) // 2 + 0.5
    if abs(abs(x - axis) - land.radius) > 0.7 + BODY_RADIUS:
        return float("inf")
    probe = x, y, TOP + TOWER_HEIGHT
    if obstructed(land, probe, probe, BODY_RADIUS):
        return TOWER_HEIGHT
    return float("inf")


def mobile(arena: Any, x: float, y: float, radius: float = BODY_RADIUS) -> bool:
    """Check the whole footprint before moving, shoving or bouncing an actor."""
    from .terrain import Terrain, unsafe

    if unsafe(arena, x, y) or any(arena.is_wall(*p) for p in corners(x, y, radius)):
        return False
    land = getattr(arena, "terrain", None)
    if isinstance(land, Terrain) and land.site and land.floor(x, y) >= TOP - 0.01:
        eye = (x, y, TOP + 0.5)
        return not obstructed(land, eye, eye, radius)
    return True


def crosses_ridge(
    land: Any,
    start: tuple[float, float],
    end: tuple[float, float],
    feet: float,
    *,
    grounded: bool,
) -> bool:
    """Test intermediate floor cells when a single stride crosses two boundaries.

    Runners may drop, jump a gap, or take a step down onto the next surface.
    Floor-bound enemies must stay on dry ground within one stair of their feet.
    """
    if int(start[0]) == int(end[0]) or int(start[1]) == int(end[1]):
        return False
    from .trace import crossings

    for (i, j), _ in crossings(start, end):
        if (i, j) == (int(end[0]), int(end[1])):
            continue
        if grounded and land.unsafe(i + 0.5, j + 0.5):
            return True
        if land.site:
            rise = land.floor(i + 0.5, j + 0.5) - feet
            if rise > 0.34 or (grounded and rise < -0.34):
                return True
    return False


def walkable(arena: Any, x: float, y: float, u: float, v: float) -> bool:
    """Allow floor-bound actors to take real stairs but never scale their sides."""
    if not mobile(arena, u, v) or cuts_corner(arena, x, y, u, v, BODY_RADIUS):
        return False
    diagonal = x != u and y != v
    if not diagonal and int(x) == int(u) and int(y) == int(v):
        return True
    from .terrain import Terrain

    land = getattr(arena, "terrain", None)
    if not isinstance(land, Terrain):
        return True
    h = land.floor(x, y)
    if diagonal and crosses_ridge(land, (x, y), (u, v), h, grounded=True):
        return False
    if not land.site:
        return True
    next_h = land.floor(u, v)
    if abs(h - next_h) > 0.34:
        return False
    if diagonal and max(h, next_h) >= TOP - 0.01:
        return not obstructed(land, (x, y, h + 0.5), (u, v, next_h + 0.5), BODY_RADIUS)
    return True
