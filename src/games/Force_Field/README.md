# Force Field

A Jasper Production

![Breach and Classic](../../../docs/force-field/breach-title-1280.png)

Choose **Breach** for the illustrated sci-fi arena or **Classic** for the original
night sky, retro weapons and status bars. Both editions share the same campaign.

## Play on desktop

From the Games repository root, use Python 3.11 or 3.12 with a virtual environment.

```sh
python -m pip install -e .
python src/games/Force_Field/force_field.py
```

On Windows you can also open **Play Games.bat** and select Force Field.
Watch the intro or press Space to skip. Select an edition with the mouse or
arrow keys, then press Enter. Adjust the mission settings and press Enter again.

Clear every hostile and enter the cyan portal. You start with a pistol and
one random weapon. Pick up gear to expand your arsenal. Losing a life respawns
you with brief protection. With no lives left, Space starts a fresh run.

**Hive Launcher (H)** fires seeking bee drones. Hold fire for a stream of stings.
Right-click to lob a hive that bursts into nine drones when it lands or hits
a wall or enemy. The launch raises the field and requires shield energy.

## Default controls

| Action | Input |
| --- | --- |
| Move and aim | WASD and mouse, or arrows to look |
| Sprint and dash | Hold Shift to sprint. E or middle click dashes through crowds |
| Primary and secondary fire | Left and right mouse buttons |
| Switch weapons | Mouse wheel, Tab or number shortcuts |
| Reload and zoom | R and Z |
| Shield | Hold X. Release to recharge |
| Jump and crouch | Space and left Ctrl. On a pad use A and left stick click, with Y to shield |
| Melee and bomb | Q and F |
| Map and render quality | M and F9 |
| Pause and rebind | Esc, then Controls |

Try F9 if the frame rate dips. Movement, reloads and combat run on a fixed
60 Hz simulation with bounded catch-up. Save Level remembers the sector number.
Press L in setup to select it again from the same working directory. A new run
generates a fresh map and loadout.

## Build a standalone copy

Use a clean virtual environment with the game dependencies above. Build on
the OS where you want to play. From the repository root, run

```sh
python -m pip install pyinstaller
python -m PyInstaller "src/games/Force_Field/Force Field.spec"
```

Open **Force Field** in `dist` (**Force Field.exe** on Windows). The game
includes its own interpreter, artwork, sounds, intro, and campaign data.
Keep it in a writable folder so you can save your progress.
