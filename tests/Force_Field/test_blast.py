from games.Force_Field.src.particle_system import ParticleSystem


def test_world_blast_pool_expires():
    effects = ParticleSystem()
    for x in range(30):
        effects.blast(x, 2, "rocket")
    assert 0 < len(effects.blasts) <= 12
    assert effects.blasts[-1].x == 29
    for _ in range(60):
        effects.update()
    assert not effects.blasts
