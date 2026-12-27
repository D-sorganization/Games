"""Boundary, roof and sub-cell terrain checks in both sight query implementations."""

import random

import pytest

from games.Force_Field.src import foundry, terrain
from games.Force_Field.src.map import Map


@pytest.fixture
def clear() -> Map:
    arena = Map(40)
    for row in arena.grid[1:-1]:
        row[1:-1] = [0] * 38
    return arena


def test_sights_exactly_at_corner_are_closed(clear: Map) -> None:
    for i, j in ((4, 5), (5, 4)):
        clear.grid[j][i] = 1
        assert not terrain.has_line_of_sight(4.5, 4.5, 6.5, 6.5, clear)
        clear.grid[j][i] = 0
        assert terrain.has_line_of_sight(4.5, 4.5, 6.5, 6.5, clear)


def test_short_graze_cannot_skip_a_cliff(clear: Map) -> None:
    land = clear.terrain = terrain.Terrain(clear, 2)
    land.z.fill(0)
    land.z[4, 5] = 2
    assert not terrain.has_line_of_sight(4.9, 4.85, 5.1, 5.05, clear)
    assert terrain.has_line_of_sight(4.9, 4.85, 5.1, 5.25, clear)


def test_native_queries_match_reference(
    clear: Map, monkeypatch: pytest.MonkeyPatch
) -> None:
    native = terrain.native
    if native is None:
        pytest.skip("Optional native span extension is absent")
    rng = random.Random(17)
    clear.terrain = terrain.Terrain(clear, 2)
    foundry.build(clear)
    for i in range(4000):
        a, b, c, d = (rng.uniform(2, 38) for _ in range(4))
        if i % 3 == 1:
            c, d = a, rng.uniform(1, 34)
        if i % 3 == 2:
            c, d = rng.uniform(14, 26), 20.5
        for backend in (native, None):
            monkeypatch.setattr(terrain, "native", backend)
            visible = terrain.has_line_of_sight(a, b, c, d, clear, i % 3 == 2)
            if backend is not None:
                expected = visible
            else:
                assert visible == expected, (a, b, c, d)
