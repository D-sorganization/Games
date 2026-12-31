"""Sound manager for Force Field game."""

from __future__ import annotations

import pygame as pg

from games.shared.sound_manager_base import SoundManagerBase


class SoundManager(SoundManagerBase):
    """Manages sound effects and music for Force Field."""

    def __init__(self) -> None:
        super().__init__()
        if hasattr(pg.mixer, "set_reserved"):
            pg.mixer.set_reserved(2)

    def play_sound(self, name: str) -> None:
        if not self.sound_enabled or name not in self.sounds:
            return
        if name not in (
            "windup",
            "enemy_shoot",
            "bay_bee",
            "wee_oh",
        ) and not name.startswith("phrase_"):
            super().play_sound(name)
            return
        if not hasattr(pg.mixer, "Channel") or not pg.mixer.get_init():
            return
        if name in ("windup", "enemy_shoot"):
            self.alert(name, (1.0, 1.0))
            return
        alert, voice = pg.mixer.Channel(0), pg.mixer.Channel(1)
        if not (alert.get_busy() or voice.get_busy()):
            voice.play(self.sounds[name])

    def alert(self, name: str, volumes: tuple[float, float]) -> None:
        """Give combat warnings priority over voices without panning other effects."""
        if not self.sound_enabled or name not in self.sounds or not pg.mixer.get_init():
            return
        alert, voice = pg.mixer.Channel(0), pg.mixer.Channel(1)
        voice.stop()
        alert.play(self.sounds[name], maxtime=240)
        alert.set_volume(*volumes)

    def get_game_name(self) -> str:
        """Return the game name for asset loading."""
        return "Force_Field"

    # Map logical names to filenames
    SOUND_FILES = {
        "bank": "bank.wav",
        "beat": "beat.wav",
        "shoot_bubble": "bubble.wav",
        "shoot_disco": "disco.wav",
        "shoot_duck": "duck.wav",
        "shoot_pizza": "pizza.wav",
        "shoot_plunger": "plunger.wav",
        "pop": "pop.wav",
        "shoot_popcorn": "popcorn.wav",
        "bay_bee": "bay_bee.wav",
        "wee_oh": "wee_oh.wav",
        "buzz": "buzz.wav",
        "swarm": "swarm.wav",
        "poot": "poot.wav",
        "cough": "cough.wav",
        "shoot_snot": "stream-sounds-sample-420906.mp3",
        "shoot_lightning": "bfg-laser-89662.mp3",
        "shoot_magnet": "bfg-laser-89662.mp3",
        "shoot_prism": "sci-fi-weapon-laser-shot-04-316416.mp3",
        "shoot_bands": "pistol-shot-233473.mp3",
        "shoot_diaper": "poot.wav",
        "shoot_slimer": "stream-sounds-sample-420906.mp3",
        "shoot_c4": "gun-reload-2-395177.mp3",
        "shoot": "shoot.wav",
        "shoot_pistol": "pistol-shot-233473.mp3",
        "reload_pistol": "gun-reload-2-395177.mp3",
        "shoot_rifle": "shoot_rifle.wav",
        "reload_rifle": "gun-reload-2-395177.mp3",
        "shoot_shotgun": "shotgun-firing-3-14483.mp3",
        "reload_shotgun": "realistic-shotgun-cocking-sound-38640.mp3",
        "shoot_minigun": "pistol-shot-233473.mp3",  # Fast re-use of pistol sound
        "shoot_plasma": "bfg-laser-89662.mp3",  # BFG Sound
        "shoot_stormtrooper": "sci-fi-weapon-laser-shot-04-316416.mp3",
        "shoot_laser": "sci-fi-weapon-laser-shot-04-316416.mp3",
        "shoot_flamethrower": "shoot.wav",
        "windup": "sci-fi-weapon-laser-shot-04-316416.mp3",
        "field_hit": "bfg-laser-89662.mp3",
        "enemy_shoot": "enemy_shoot.wav",
        "ambient": "music_loop.wav",  # New spooky background
        "bomb": "bomb.wav",
        "scream": "cartoon-scream-1-6835.mp3",  # Cartoon scream
        "death": "death.wav",
        "heartbeat": "heartbeat.wav",
        "player_hit": "player_hit.wav",
        "phrase_cool": "phrase_cool.wav",
        "phrase_awesome": "phrase_awesome.wav",
        "phrase_brutal": "phrase_brutal.wav",
        "boom_real": "boom-356126.mp3",
        "game_over1": "game-over-417465.mp3",
        "game_over2": "game-over-deep-male-voice-clip-352695.mp3",
        "scream_real": "pathetic-screaming-sound-effect-312867.mp3",
        "water": "stream-sounds-sample-420906.mp3",
        "laugh": "possessed-laugh-94851.mp3",
        "breath": "normal-breath-loop-400151.mp3",
        "oww": "oww.wav",  # Using generated wav backup as MP3 failed
        "groan": "male-groan-of-pain-357971.mp3",
        "music_intro": "creepy-untuned-music-box-427400.mp3",
        "music_loop": "creepy-halloween-bell-trap-melody-247720.mp3",
        "music_drums": "creepy-drum-ambience-443142.mp3",
        "music_horror": "scary-horror-theme-song-382733.mp3",
        "music_piano": "creepy-piano-for-scary-stories-158423.mp3",
        "music_action": "horror-thriller-action-247745.mp3",
        "music_wind": "creepy-wind-410541.mp3",
        "beast": "beast-408442.mp3",
    }
