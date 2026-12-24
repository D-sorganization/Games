"""Regression tests for shared leader and squad rigs."""

from math import isfinite

from games.Force_Field.src.models import Pose
from games.Force_Field.src.rig import HEIGHTS, POSES


def test_cast():
    from games.Force_Field.src.performers import body

    silhouettes = set()
    for name in HEIGHTS:
        poses = set()
        for state in POSES:
            root = Pose([], (0, 0, 0))
            tip = body(root, name, state, "rifle", 30, 1.2, 0, 0, False)
            assert all(isfinite(x) for row in root.parts for x in row)
            if state == "death":
                assert tip is None
            else:
                assert tip and tip[1] > 0.25
            poses.add(tuple(root.parts))
        assert len(poses) >= 7
        silhouettes.add(frozenset(poses))
    assert len(silhouettes) == len(HEIGHTS)


def test_horizontal_culling():
    from types import SimpleNamespace

    from games.Force_Field.src.models import Cast

    camera = SimpleNamespace(x=0, y=0, angle=0)
    cast = Cast.__new__(Cast)
    cast.bands = [[], []]
    cast.slope = 0.55
    assert cast.actor(camera, 10, 8, 0, 0, 1) is None
    assert cast.actor(camera, 10, 6, 0, 0, 1)
    cast.slope = 1.2
    assert cast.actor(camera, 10, 8, 0, 0, 1)
