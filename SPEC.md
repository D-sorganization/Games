# SPEC.md — Repository Specification Document

## 1. Identity

| Field                   | Value                                                |
| ----------------------- | ---------------------------------------------------- |
| **Repository Name**     | `Games`                                              |
| **GitHub URL**          | `https://github.com/D-sorganization/Games`           |
| **Owner**               | D-sorganization                                      |
| **Primary Language(s)** | Python 3.10+ (Pygame), JavaScript (Three.js for web) |
| **License**             | MIT                                                  |
| **Current Version**     | N/A                                                  |
| **Spec Version**        | 1.1.38                                               |
| **Last Spec Update**    | 2026-07-27                                           |

## 2. Purpose & Mission

Games is Jules' unified gaming platform providing a collection of complete, playable games written in Python/Pygame and web-based technologies. It delivers a central launcher interface that orchestrates multiple game implementations (Force Field, Duum, Tetris, Wizard of Wor, Peanut Butter Panic, Zombie Survival, QuatGolf) with shared rendering infrastructure, consistent input handling, and comprehensive test coverage for both game-specific logic and cross-game rendering systems.

Recent maintenance keeps CI and developer hooks fail-closed on Windows and self-hosted runners: the anti-phantom guard uses `gh pr view --json files` for compatibility with older GitHub CLI builds, Python formatting is enforced through Black as the single formatter, and CI tool installation tolerates corrupted shared runner packages by reinstalling required versions explicitly.

## 3. Goals & Non-Goals

### Goals

- Implement multiple complete, playable games spanning different genres (FPS, roguelike, puzzle, arcade, 3D)
- Provide unified launcher with game discovery, selection, and execution management
- Build shared rendering infrastructure supporting 2D rasterization and 3D geometric algorithms
- Achieve per-game test coverage with integration tests for central launcher
- Deliver consistent user experience across platform-native (Pygame) and web-based (Three.js) implementations
- Enable C++ performance optimization via ctypes bindings for compute-intensive algorithms
- Support headless testing on Linux via xvfb (X11 virtual framebuffer)

### Non-Goals

- Not a general-purpose game engine framework (single-purpose gaming platform)
- Not designed for game distribution, publishing, or monetization
- Not a game asset pipeline or art tool
- Not intended for commercial game development workflows

## 4. Architecture Overview

### System Context

Games is a standalone entertainment application within the D-sorganization fleet with no dependencies on other fleet repositories. It depends on Pygame 2.6.1 for core rendering and input, OpenCV for image processing, and optionally provides Three.js-based web game implementations. Three.js is not vendored in the source tree; any future browser-side usage should resolve the dependency externally. The system is self-contained with all game logic, shared utilities, and test infrastructure included.

The canonical architecture map, system context, container boundaries, and feature traceability are maintained in [`docs/architecture/C4.md`](docs/architecture/C4.md) and enforced by `scripts/architecture_map_contract.py` per Epic #1594.

### Module Map

```
Games/
├── src/games/                      # Main game implementations
│   ├── Force_Field/               # FPS with raycasting engine
│   │   ├── engine/                # Raycasting renderer and physics
│   │   ├── src/                   # Orchestration, loop dispatch, and runtime modules
│   │   ├── maps/                  # Level data
│   │   └── entities/              # Player, enemies, projectiles
│   ├── Duum/                       # Doom-inspired roguelike
│   │   ├── levels/                # Procedural level generation
│   │   ├── monsters/              # Enemy AI and behavior
│   │   └── weapons/               # Weapon systems
│   ├── Tetris/                    # Enhanced Tetris implementation
│   │   ├── pieces/                # Tetromino definitions and rotations
│   │   ├── board/                 # Game board state and logic
│   │   └── scoring/               # Scoring and level progression
│   ├── Wizard_of_Wor/             # Arcade game remake
│   │   ├── wizard_of_wor/         # Game package
│   │   │   ├── game.py            # WizardOfWorGame (thin orchestrator, SRP)
│   │   │   ├── render_mixin.py    # RenderMixin – all draw_* methods (SRP)
│   │   │   ├── audio_mixin.py     # AudioMixin + SoundBoard – audio wiring (SRP)
│   │   │   ├── collision_manager.py # CollisionManager – spatial-grid collision (SRP)
│   │   │   ├── dungeon.py         # Procedural maze generation
│   │   │   ├── enemy.py           # Enemy AI and patterns
│   │   │   ├── player.py          # Player entity
│   │   │   ├── bullet.py          # Projectile system
│   │   │   ├── radar.py           # HUD radar
│   │   │   └── effects.py         # Visual effect system
│   │   └── tests/                 # Per-component unit tests
│   ├── Peanut_Butter_Panic/       # Platformer game
│   │   ├── levels/                # Level design and tiling
│   │   ├── physics/               # Platform collision and gravity
│   │   └── enemies/               # Enemy types and patterns
│   ├── Zombie_Survival/           # Web-based 3D game
│   │   ├── client/                # Three.js client code (JavaScript)
│   │   ├── server/                # Python backend for multiplayer
│   │   └── models/                # 3D model definitions
│   ├── QuatGolf/                  # Quaternion-based golf game (in progress)
│   │   ├── physics/               # Quaternion rotation mechanics
│   │   ├── courses/               # Golf course definitions
│   │   └── ai/                    # AI player logic
│   └── shared/                    # Shared infrastructure
│       ├── renderers/             # Base rendering interfaces, color management
│       ├── cpp_bindings/          # ctypes bindings to C++ libraries
│       ├── geometry/              # Shared geometric algorithms
│       ├── input/                 # Input handling abstractions
│       └── config/                # Global game configuration
├── tests/                         # Comprehensive test suite
│   ├── unit/                      # Unit tests per game
│   ├── integration/               # Launcher and cross-game integration
│   ├── shared/                    # Shared infrastructure tests
│   └── e2e/                       # End-to-end playability tests
├── web/                           # Web game implementations
│   ├── zombie-survival/           # Three.js Zombie Survival
│   └── shared/                    # Web-specific shared utilities
├── .github/workflows/             # CI/CD pipelines
│   ├── ci-standard.yml            # Python quality gate, tests, security scan, Rust gate
│   └── cpp-ci.yml                 # C++ format check (clang-format) + cmake/ctest pipeline
├── .clang-format                  # C++ style config (Google-based, 100 cols)
└── docs/                          # Documentation and design docs
```

### Key Components

| Component             | Location                             | Purpose                                                                                                                                                                                |
| --------------------- | ------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FPS Shared Base       | `src/games/shared/fps_game_base.py`  | Shared constructor and gameplay utilities for FPS titles (Duum, Force Field, Zombie Survival), including common initialization flow and common event handlers                          |
| Game Launcher         | `src/games/`                         | Central entry point, game discovery, selection UI, execution orchestration                                                                                                             |
| Force Field Engine    | `src/games/Force_Field/engine/`      | Raycasting renderer, 3D-to-2D projection, collision detection                                                                                                                          |
| Force Field Runtime   | `src/games/Force_Field/src/`         | Thin game facade plus extracted loop, session, combat, gameplay, screen-flow, and HUD view helper subsystems                                                                           |
| Duum Screen Flow      | `src/games/Duum/src/`                | Thin Duum game facade with delegated per-screen event handling, extracted loop dispatch, gameplay updates, ambient-state management, HUD view helpers, and weapon-system orchestration |
| Zombie Gameplay Flow  | `src/games/Zombie_Survival/src/`     | Thin Zombie Survival game facade with delegated screen handling, extracted gameplay updates, loop dispatch, ambient-state management, and HUD view helpers                             |
| Duum Level Generation | `src/games/Duum/levels/`             | Procedural dungeon generation, room connectivity                                                                                                                                       |
| Tetris Logic          | `src/games/Tetris/`                  | Piece mechanics, board state, gravity, line clearing                                                                                                                                   |
| Shared Renderers      | `src/games/shared/renderers/`        | Common rendering abstractions, 2D drawing, sprite management                                                                                                                           |
| Shared Combat Manager | `src/games/shared/combat_manager.py` | Shared hitscan and explosion logic with a request-based shot-resolution contract                                                                                                       |
| C++ Bindings          | `src/games/shared/cpp_bindings/`     | ctypes interface to compiled performance-critical code                                                                                                                                 |
| QuatEngine C++        | `src/games/shared/cpp/`              | Header-only C++17 engine modules: math, core, game, AI, renderer, input, loader                                                                                                        |
| C++ CI Pipeline       | `.github/workflows/cpp-ci.yml`       | clang-format style gate + cmake/ctest build matrix (GCC 12, Clang 17)                                                                                                                  |
| Input Handler         | `src/games/shared/input/`            | Unified keyboard/controller input abstraction                                                                                                                                          |
| Three.js Client       | `web/zombie-survival/`               | Browser-based 3D rendering for Zombie Survival                                                                                                                                         |

## 5. Desired Functionality

### Core Features

Breach uses depth-tested meshes for the ten crew members, scout cats, monsters, guardians and 29 weapons. Both cameras share weapon geometry, with a separate depth pass for the player. The simulation stays at 60 Hz.

Breach retains the active framebuffer until the new world resolution has a valid render target.

Force Field uses SDL to present the completed frame without rebinding the offscreen 3D graphics context. Windowed Linux regression tests run with Xvfb and xauth.

Breach and both Foundry scenery settings have two connected storeys. Stairs reach a gallery above a crystal cave with flowing water, lava or void streams. Gunfire, projectiles and C4 can destroy orange barricades. The return portal remembers the floor. Projectiles, blast damage, drones and
gas respect the solid deck. A runner can land on a rail, then jump or step off.
The deployment screen prepares the current sector and sprites without advancing combat.

Force Field uses bounded 60 Hz simulation steps, normalized keyboard movement
and distinct enemy spawn cells, with the safest cells preferred.
The replay verifies dash, shield, six-second return, shot occlusion and optional low ceiling clearance against per-tick hashes across display refresh rates.

The Controls screen applies reduced motion to all editions. It preserves
vertical traversal, combat timing and directional warnings. The mission
report shows sector and run times, excluding deployment and pauses.

Boozer clouds linger for six seconds. Ignition and remote blasts require field energy.
Force Field supports first-person and wall-aware shoulder views with V or the view button in setup and pause.
All three editions show the field lattice and pulse during energy protection. Each weapon has its own recoil curve. Laser beams originate at the visible muzzle.
Aim assist defaults on and respects cover. A or left stick click toggles it in the briefing.
All editions use animated gates and supply art. Explosions and bees move in world space.

All editions clip enemies and weapon effects against the visible wall height at each ray. Tall monsters remain visible above cover. Zoom and quality settings preserve their ground contact.
Gates, supplies, companions and effects follow the same horizon and respect foreground cover. World labels shift onto visible sections or hide when obstructed.
Crew poses use a shared foot pivot and weapon mount. Zoom preserves movement phase.
The shoulder pass frames the crew between the status panel and the sight.
The contact shadow stays at ground level during jumps. Both first-person passes
leave space for the ammunition readout during recoil.
Each crew atlas includes a portrait, two strides and nine other body poses.
Run `PYTHONPATH=src python -m games.Force_Field.contact_sheet` to inspect all ten rigs.
Secondary fire recovers after 45 ticks. Shielded detonations still require 36 ticks of energy.
Enemy alerts take priority over crew speech. Hits briefly hold the weapon kick without pausing play.
All editions share the field visor, local radar and a six-second return countdown. Checkpoints read
legacy sector numbers or version 1 JSON. Run the packaged game with `--smoke-test`
to exercise all three editions in a temporary save directory without opening a window.
Third-person weapons pivot with the crew member’s grip during movement, reload and recoil.
In Controls (F2), press P or RB or click On pickup to cycle between Don't switch (default),
New weapons, and New and better (higher base damage per hit). Duplicates only refill ammo.
Space or A skips the portal flight to the results screen. Press again to start the next sector.
Force Field renders at 1280 × 720 with one ray per column by default. F11 adjusts quality in all editions. F9 also works in Solo. GPU and CPU terrain use the same slow-frame threshold to reduce the scene resolution without scaling the HUD. Choosing Ultra resets the adjustment.
Breach draws depth-tested projectile trails and attack flashes. Fast rounds use substeps.
Force Field offers Breach, Classic and Terrain Classic from one title screen.
Up, Down or Tab selects an edition and Enter confirms. Terrain Classic starts
with CPU-rendered stepped terrain and hazards. It must never initialize a
graphics context in this setting. Left, Right or clicking Scenery cycles
between Stepped CPU, Foundry GPU and Foundry CPU. A GPU scenery request
without a device falls back to Stepped. In Breach the fallback retains the
Foundry layout, using the software depth pass and pre-rendered enemy sprites.
Classic remains flat. M selects eight-direction enemy animation or the legacy
artwork on the two sprite editions. The shipped sprite sheets use six stride
poses and distinct attack and windup frames from each creature’s live rig.
All three editions run locally in Pygame and share sector checkpoints.

The gallery collision volumes drive both renders, movement, camera clearance
and projectile checks. Footprints slide at corners. Camera sweeps and knockback check the path
between samples for walls, raised ground and roof posts. Occlusion includes the upper deck
and near silhouettes. Lighting responds to destroyed cover. Weather and muzzle
feedback do not consume gameplay randomness. Enemies that stall use cached
dry routes. Loot and hostiles use distinct reachable cells.

P in the briefing cycles through a comedy kit, an assault kit, every weapon
and the previous custom kit. Quackshot banks off walls, Pizza Wheel strikes
on both legs, Kettle Pop scatters kernels, Bubble Bath traps and detonates,
Disco Fever pulses on the beat and Plunge Line reels targets or the shooter.
Tap the mapped next-weapon control to cycle or hold it to open a paged wheel.
The wheel freezes combat and excludes selection time from the sector clock.
Pause shows the equipped weapon, remapped controls and a Solo exploration chart.

| #   | Feature                         | Status | Description                                                                                                                             |
| --- | ------------------------------- | ------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| F1  | Force Field FPS with Raycasting | ✅     | First-person shooter with 2D raycasting engine, texture mapping, enemy spawning, collision detection                                    |
| F2  | Duum (Doom Reimagining)         | ✅     | Roguelike dungeon crawler with procedural levels, monster AI, weapon variety, scoring system                                            |
| F3  | Enhanced Tetris                 | ✅     | Classic Tetris with pieces, gravity, line clearing, increasing difficulty, score tracking, hold piece                                   |
| F4  | Wizard of Wor Remake            | ✅     | Arcade-style maze game with procedural mazes, enemy patterns, collectible items, lives system                                           |
| F5  | Peanut Butter Panic             | ✅     | Side-scrolling platformer with physics, platforms, enemies, collectibles, level progression                                             |
| F6  | Zombie Survival (Web 3D)        | ✅     | Web-based 3D game using Three.js, multiplayer-ready backend, spawn waves, survival mechanics                                            |
| F7  | QuatGolf (Quaternion Golf)      | 🔄     | Golf game with quaternion-based ball rotation physics, procedural courses, AI opponents                                                 |
| F8  | Unified Launcher                | ✅     | Central game selection interface, launch management, window handling, game exit/resume                                                  |
| F9  | Shared Rendering Infrastructure | ✅     | Common rendering abstractions supporting 2D drawing, sprite management, color/texture handling, and immutable raycaster render contexts |

Force Field uses mouse look, wheel and D-pad weapon selection, E dash, Shift sprint, Tab cycling,
X shield and focus-loss pause. Rebindings persist locally. Save Level
records a starting sector, restored with L during mission setup.
Open Controls with F2 or Back during the briefing, or via Pause. Tab or Y
switches device tabs. Space or X starts guided mapping. R resets that tab.
The numeric keypad uses 8/2 to move, 4/6 to strafe, 7/9 to turn, Enter to
fire, + for secondary, 0 to jump, 1 to crouch and / to pause.

S or LB selects Solo or Squad. T, keypad * or the right stick button cycles
leaders. F1 through F10 select directly. Each runner owns their health, lives, weapons and ammunition.
Enemies target the nearest visible runner. Reload beside a downed runner to revive them.
Nine runners hunt independently by default. Defence holds a perimeter and Regroup follows the leader.
The live ranking credits the original shooter across swaps and levels, resetting on a new run.
While paused, select a ranked row or press F1–F10 to transfer control without advancing time.

Choose an ordered loadout in the mission briefing. The pistol is always packed.
The briefing offers ten playable characters with individual portraits and animated shoulder view.
Each character has a matching first-person arm. All twenty-nine weapons have shoulder models. Dieter’s cats roam independently.
The Force Field intro keeps the production credits, clip and original story.
Use arrows or a controller hat to navigate setup. While paused, Left and
Right adjust mouse sensitivity. The launcher works from a source checkout.
Space jumps over low bolts and crowds. Ctrl crouches below high bolts. X shields.
The standalone Force Field build includes the same intro, campaign data,
audio, and art at their package-relative paths.

Force Field adds gel that immobilizes enemies for five seconds and ignites
on the next damaging hit, remotely triggered sticky charges, a blower and a pole saw.

Dieter’s three scouts mark visible threats and periodically repel nearby enemies. Scouts are nonblocking. A close scent mark grants 50% more incoming damage for 360 ticks.
Each Force Field sector ends with a guardian barrage. G drops an escape rift with a six-second return window.
The Hive Launcher fires seekers or a ballistic hive that releases nine drones on impact.
William defaults to the Snot Rocket and Diaper Cannon. Snot immobilizes groups through toxic damage.
Alternate fire ignites the shooter’s landed diapers under field protection.
All editions generate a fresh maze per sector. The first thirteen pair distinct panoramas and walls. Later sectors remix the architecture, light and surface materials.
Breach adds stepped ridges, catwalks and exposed banks. A fall into water, lava or space triggers field rescue after 24 ticks. Unshielded damage is 12, 35 or 25 respectively. Classic keeps the level floor.

Force Field falls back to a connected loop maze after twenty rejected layouts. Blocked rifts preserve their charge.

### API / Interface Contract

**Game Launcher (Main Entry Point):**

```python
from src.games import GameLauncher

launcher = GameLauncher()
launcher.run()  # Opens launcher window, game selection UI
```

Shared `run_game()` launchers always call `pygame.quit()` during cleanup. Normal
game exits then raise `SystemExit`; unexpected construction or runtime errors
are logged with their traceback and re-raised unchanged so callers receive a
non-zero failure instead of a masked successful exit.

**Individual Game API (for testing/programmatic use):**

```python
from src.games.Tetris import TetrisGame
from src.games.shared.config import GameConfig

config = GameConfig()
game = TetrisGame(config)
game.initialize()
game.run()  # Blocking call until game exits
result = game.get_result()  # Score, completion status, etc.
```

**Shared Renderer Interface:**

```python
from src.games.shared.renderers import Renderer

renderer = Renderer(width=1024, height=768)
renderer.draw_sprite(sprite, x, y)
renderer.draw_rect(x, y, w, h, color)
renderer.present()
```

**Input Handler:**

```python
from src.games.shared.input import InputHandler

input_handler = InputHandler()
if input_handler.is_key_pressed("UP"):
    # Move player up
```

**Shared Combat Resolution:**

```python
from games.shared.combat_manager import ShotResolutionRequest

request = ShotResolutionRequest(
    player=player,
    raycaster=raycaster,
    bots=bots,
    damage_texts=damage_texts,
    show_damage=show_damage,
)
damage_texts = combat_manager.check_shot_hit(request)
```

## 6. Data & Configuration

### Input Data

| Input             | Format      | Source                     | Schema                                    |
| ----------------- | ----------- | -------------------------- | ----------------------------------------- |
| Game Config       | YAML        | `src/games/shared/config/` | Resolution, FPS, game-specific parameters |
| Level Definitions | Binary/JSON | `src/games/[game]/levels/` | Level geometry, entity spawns, tile maps  |
| Sprite Sheets     | PNG         | `assets/sprites/`          | Texture atlases for game entities         |
| Game State        | JSON        | Runtime/saved games        | Game progress, scores, player data        |

### Output Data

| Output           | Format    | Destination                  | Description                              |
| ---------------- | --------- | ---------------------------- | ---------------------------------------- |
| Game Result      | JSON      | Launcher memory / `results/` | Final score, completion status, playtime |
| Test Reports     | JSON/HTML | `htmlcov/`                   | Coverage reports and test results        |
| Performance Logs | CSV       | `logs/perf_[timestamp].csv`  | FPS, render time, update time per frame  |

### Configuration

- **Environment variables**: `GAMES_HEADLESS` (run without display), `GAMES_CONFIG` (override config path)
- **Config files**: `src/games/shared/config/base.yaml` contains global settings (resolution, FPS, audio)
- **Game-specific**: Each game subdirectory may have game-specific config files
- **Key settings**: Screen resolution (default 1024x768), target FPS (60), vsync enabled, fullscreen toggle

## 7. Testing Specification

### Testing Strategy

Games employs a test pyramid with unit tests for individual game logic components, integration tests for launcher functionality and game-to-game transitions, and end-to-end tests validating full game playability. Minimum 25% coverage on shared infrastructure due to its critical role. Tests marked with slow/integration can be filtered. Linux CI uses xvfb for headless display, Windows CI uses native display.

### Test Organization

| Category    | Location             | Framework | Markers                    |
| ----------- | -------------------- | --------- | -------------------------- |
| Unit        | `tests/unit/`        | pytest    | `@pytest.mark.unit`        |
| Integration | `tests/integration/` | pytest    | `@pytest.mark.integration` |
| E2E         | `tests/e2e/`         | pytest    | `@pytest.mark.slow`        |
| Shared      | `tests/shared/`      | pytest    | `@pytest.mark.integration` |

### Coverage Requirements

| Scope                 | Minimum | Current | Enforced By                |
| --------------------- | ------- | ------- | -------------------------- |
| Overall               | 50%     | TBD     | CI (`--cov-fail-under=50`) |
| Shared infrastructure | 25%     | TBD     | CI manual check            |

### Required Test Scenarios

- [ ] Unit test: Tetris piece rotation produces expected shapes for all piece types
- [ ] Unit test: Piece collision detection correctly identifies blocking tiles
- [ ] Unit test: Board line-clear logic removes complete rows and shifts down
- [ ] Unit test: Force Field raycasting produces valid screen columns from map geometry
- [x] Unit test: Force Field top-level loop dispatches intro, gameplay, and clock-tick behavior through `src/games/Force_Field/src/game_loop.py`
- [ ] Unit test: Input handler correctly converts key events to game-specific actions
- [ ] Integration test: Launcher successfully discovers and lists all game modules
- [ ] Integration test: Game launch from launcher succeeds with no window errors
- [x] Integration test: Shared game launcher preserves construction and runtime exceptions after Pygame cleanup
- [x] Unit test: Workflow inline Python contains no bare `except:`, and the PR-Comment-Responder queue load distinguishes a missing queue from a corrupt one, reporting the latter
- [ ] Integration test: Game exit returns control to launcher without memory leaks
- [ ] E2E test: Tetris game runs for 60 seconds, displays score, accepts input
- [ ] E2E test: Force Field loads map, renders, and responds to movement input
- [ ] E2E test: Duum level generation produces navigable dungeon with connected rooms
- [ ] E2E test: Shared renderer renders sprites without corruption at 1024x768 resolution

## 8. Quality Standards

### Code Quality Tools

| Tool       | Version | Purpose                    | Blocking?         |
| ---------- | ------- | -------------------------- | ----------------- |
| ruff       | Latest  | Linting and import sorting | Yes               |
| mypy       | Latest  | Type checking              | Yes               |
| pytest     | Latest  | Testing framework          | Yes               |
| pytest-cov | Latest  | Coverage reporting         | Yes               |
| black      | Latest  | Code formatting            | No (ruff handles) |

### Design Principles

- **TDD**: Yes — new game features and shared components use test-driven development
- **Design by Contract (DbC)**: No — but assertions validate input bounds for collision/physics
- **DRY**: Yes — shared rendering, input, and physics modules prevent duplication across games
- **Orthogonality**: Yes — each game is self-contained; shared infrastructure is dependency-free

### CI/CD Pipeline

| Workflow                   | Trigger | Purpose                                            | Blocking? |
| -------------------------- | ------- | -------------------------------------------------- | --------- |
| `ci-standard.yml`          | Push/PR | Type check, lint, unit/integration tests, coverage | Yes       |
| `e2e-ubuntu.yml`           | Push/PR | E2E tests with xvfb on Ubuntu                      | Yes       |
| `coverage-integration.yml` | PR      | Codecov integration                                | Yes       |
| `spec-check.yml`           | Push/PR | Verify SPEC.md matches code                        | Yes       |

PR CI now prefers the local self-hosted runner fleet and falls back to
GitHub-hosted runners when the fleet is unavailable. These CI checks remain
merge-blocking without requiring PR review approval.

#### Retired Supersession Automation

The Jules Supersede Check is retired (#891): pushes and manual dispatch must
not start its automatic PR-closure and branch-deletion behavior. No reusable
workflow may call the retired entrypoint. Offline workflow-contract tests enforce
these constraints and preserve the primary CI push/PR triggers. Other Jules
workflows are outside this retirement slice; the cleanup hold remains in force.

The Jules Issue Mention Handler is retired (#891): @jules issue comments no longer launch Jules sessions.

## 9. Dependencies

### Runtime Dependencies

| Package       | Version | Purpose                                    |
| ------------- | ------- | ------------------------------------------ |
| pygame        | 2.6.1   | Core game rendering and input handling     |
| numpy         | Latest  | Numerical computations (physics, geometry) |
| opencv-python | Latest  | Image processing for sprites and textures  |

### Development Dependencies

| Package     | Version | Purpose                                  |
| ----------- | ------- | ---------------------------------------- |
| pytest      | Latest  | Testing framework                        |
| pytest-cov  | Latest  | Coverage reporting                       |
| pytest-xvfb | Latest  | Virtual framebuffer for headless testing |
| mypy        | Latest  | Type checking                            |
| ruff        | Latest  | Linting                                  |
| black       | Latest  | Formatting                               |

### Fleet Dependencies

| Repo | Relationship | Description                                            |
| ---- | ------------ | ------------------------------------------------------ |
| None | N/A          | Standalone package with no internal fleet dependencies |

## 10. Deployment & Operations

### How to Run

```bash
# Prerequisites
# - Python 3.10+ installed
# - SDL2 development libraries (for Pygame)
# - On Linux: xvfb (for headless testing)

# Installation
git clone https://github.com/D-sorganization/Games
cd Games
pip install -e .
pip install -e ".[dev]"  # For development and testing

# Running Launcher
python -m src.games  # Opens launcher window

# Running Individual Game (programmatic)
python -c "from src.games.Tetris import TetrisGame; g = TetrisGame(); g.run()"

# Running Tests
pytest tests/unit/ -v
pytest tests/integration/ -v -m integration
pytest tests/e2e/ -v -m slow  # Slower E2E tests
pytest tests/ --cov=src/games --cov-report=html

# Headless Testing (Linux)
export DISPLAY=:99
Xvfb :99 -screen 0 1024x768x24 &
pytest tests/ -v
```

### Docker Deployment

**Dockerfile**: Standard Python 3.11-slim image with SDL2 support for Pygame rendering.

```bash
# Build image
docker build -t games:latest .

# Run container
docker run -it --rm games:latest
```

**docker-compose.yml**: Multi-service orchestration (single service for now).

```bash
# Run with docker-compose
docker-compose up --build
```

### Build Artifacts

| Artifact         | Format        | Destination                            |
| ---------------- | ------------- | -------------------------------------- |
| Game Executable  | Python module | Runnable via `python -m src.games`     |
| Docker Image     | Container     | Built from Dockerfile                  |
| Test Coverage    | HTML          | `htmlcov/index.html`                   |
| Performance Logs | CSV           | `logs/perf_[timestamp].csv` (optional) |

## 11. Roadmap & Open Issues

### Current Phase

Active development. Core games (F1-F6, F8-F9) fully implemented and tested. F7 (QuatGolf) in progress with quaternion physics implementation. Shared rendering infrastructure stable. Focus on test coverage expansion and performance optimization.

### Completed (2026-04-06)

- **Force Field orchestrator split** (issue #715): Reduced `src/games/Force_Field/src/game.py` to a thin orchestrator by extracting session lifecycle, combat actions, gameplay runtime, and screen-flow responsibilities into focused modules. Added screen-flow tests covering intro transitions, map-select launch flow, and key-binding selection.
- **Force Field game-loop extraction** (issue #715): Moved the top-level state dispatch loop into `src/games/Force_Field/src/game_loop.py`, leaving `Game.run()` as a facade entry point and adding focused tests for intro timing, paused gameplay behavior, damage-flash decay, and frame clock ticking.

### Completed (2026-04-02)

- **run_assessment.py refactor** (issue #680): Extracted `file_discovery()`, `analyze_module()`, `calculate_scores()`, and `generate_report()` from the monolithic 394-line `run_assessment()` function. Each helper follows SRP; `run_assessment()` is now a thin orchestrator. 35 new unit tests cover every extracted function.

### Completed (2026-03-31)

- **Collision detection optimization** (issue #681): Wizard of Wor collision detection replaced O(n²) brute-force with O(n) spatial-grid approach; significant FPS improvement at high entity counts.

### Planned Work

| Priority | Item                                                            | Issue/PR | Target Date |
| -------- | --------------------------------------------------------------- | -------- | ----------- |
| P1       | Complete QuatGolf quaternion physics and course generation      | TBD      | Q2 2026     |
| P1       | Expand unit test coverage to 70% overall                        | TBD      | Q2 2026     |
| P2       | Add networked multiplayer support to Zombie Survival            | TBD      | Q3 2026     |
| P2       | Implement save/load game state for all games                    | TBD      | Q3 2026     |
| P3       | Performance optimization for raycasting engine (target 120 FPS) | TBD      | Q4 2026     |

### Known Limitations

- Force Field Classic retains raycasting. Breach uses OpenGL 3.3 triangle meshes with a software fallback.
- Procedural level generation may produce unsolvable mazes in rare cases (< 1%)
- Web-based Zombie Survival requires separate Node.js server for multiplayer features
- Game launcher not responsive during gameplay (single-threaded event loop)
- Save game feature not yet implemented (all progress lost on exit)
- Linux CI tests require xvfb; native display support limited to X11 (no Wayland)

## 12. Change Log

| Date       | Version | Changes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ---------- | ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-11-05 | RM#2567 | Remove the legacy `.agent/` tree (RM#2567, three sequential PRs) and add `tests/test_no_legacy_agent_tree.py` so nothing is tracked under `.agent/` again.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| 2026-10-11 | RM#1989 | Fork PR code kept off the self-hosted fleet: job-level same-repo guards, privileged-event head checkouts removed or same-repo gated, vendored `fork_pr_runner_guard` wired into the runner-guard CI (Repository_Management#1989).                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| 2026-09-10 | #1599   | Adopt maintainable Mermaid C4 architecture-map contract and automated CI verification.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 2026-08-29 | 1.1.38  | Follow-up to `#854`: added `PR-Comment-Responder.yml` to the `cancel-in-progress` exception allowlist in `lint-workflow-files.yml`. That workflow deliberately sets `cancel-in-progress: false` because it read-modify-writes a shared queue file, so any PR touching it failed the workflow-lint gate; setting the flag to `true` instead would reintroduce exactly the truncation #854 fixed. Pinned the exemption and the setting together with a test so neither half can drift.                                                                                                                                                                                       |
| 2026-08-29 | 1.1.37  | Addresses issue `#854`: replaced the bare `except:` guarding the PR-Comment-Responder queue load, which turned any read failure (truncated file, permission error, full disk) into a silent reset that overwrote the real backlog with an empty queue. `FileNotFoundError` still starts an empty queue; `json.JSONDecodeError` now emits a `::warning::` naming the file before resetting, so the loss is visible in the run output. Added `tests/test_workflow_python_hygiene.py`, a static contract over the inline Python in every workflow -- which the runtime lint gates never see -- banning bare `except:` repo-wide and pinning the queue-load handler structure. |
| 2026-07-27 | 1.1.36  | Documented the shared `run_game()` failure contract: Pygame cleanup always runs, normal exits retain `SystemExit`, and unexpected construction or runtime exceptions are logged and re-raised rather than being masked as successful exits.                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 2026-04-16 | 1.1.33  | Refactor(#775): Split oversized modules by responsibility — `combat_system.py` (650→440 LOC) extracts AoE/explosion handlers into `combat_system_explosions.py` via `_CombatSystemExplosionsMixin`; `raycaster.py` (893→580 LOC) extracts wall-column dispatch into `raycaster_wall_dispatch.py` via `_RaycasterWallDispatch` mixin; `raycaster_rendering.py` (671→331 LOC) extracts floor/ceiling/sky and minimap rendering into `raycaster_environment.py`. All public APIs preserved; `_PerRayLists` re-exported from `raycaster.py` for backward compat.                                                                                                               |
| 2026-04-14 | 1.1.32  | Refactor(#746): P1 remediation — decomposed oversized functions (>40 LOC) across 6 files (`raycaster.py`, `enemy.py`, `tetris.py`, `analyze_completist_data.py`, `mypy_fixers.py`, `mypy_autofix_agent.py`) into focused helpers ≤30 LOC; added `_PerRayLists` dataclass for zero-overhead per-ray data bundling; added 42 TDD tests for all newly extracted helpers.                                                                                                                                                                                                                                                                                                      |
| 2026-04-14 | 1.1.31  | Refactor(#744): split 3 monolithic scripts into focused modules — `mypy_autofix_agent.py` (731→262 LOC) extracts fix strategies and data types into `mypy_fixers.py`; `run_assessment.py` (628→163 LOC) extracts 15 per-category analysis functions into `assessment_modules.py`; `combat_manager.py` (624→231 LOC) extracts explosion helpers into `combat_explosions.py` and shot visual helpers into `combat_visuals.py`. All public APIs preserved.                                                                                                                                                                                                                    |
| 2026-04-14 | 1.1.28  | Raised statement coverage toward 80% by adding 8 test files (126+ tests): Zombie Survival atmosphere_manager, weapon_system, screen_event_handler, renderer, and game delegation; Duum renderer and screen_event_handler extensions; Force Field combat_actions. Addresses issue #738.                                                                                                                                                                                                                                                                                                                                                                                     |
| 2026-04-14 | 1.1.26  | Removed tracked coverage artifact directories (`cov_test3/`, `cov_annot2/`, `cov.json`) from git history and added coverage output patterns to `.gitignore` to prevent future accidental commits. Addresses issue #766.                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-04-14 | 1.1.25  | Extracted `raycaster_textures` module from the monolithic `raycaster.py` to reduce file size and improve separation of concerns; decomposed oversized rendering functions into focused single-responsibility helpers. Addresses issue #741.                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 2026-04-12 | 1.1.24  | Expanded raycaster branch coverage tests and applied Black formatting fixes across 7 files to satisfy the quality-gate CI check.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 2026-04-11 | 1.1.20  | Partially addressed issue `#736` by extracting shared FPS defaults and controls across Duum, Force Field, and Zombie Survival into `games.shared` modules, plus deduplicating Duum world-particle setup. This adds `FPS_SHARED_CONSTANTS`, shared input binding profiles, and a shared `WorldParticle` import in Duum particle setup.                                                                                                                                                                                                                                                                                                                                      |
| 2026-04-11 | 1.1.21  | Partially addressed issue `#737` by decomposing `MonsterStyleRenderer.render` into smaller helper methods for body, head, arms, and legs rendering, reducing function size and preserving behavior.                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| 2026-04-11 | 1.1.23  | Addresses issue `#743` by decomposing the top 5 oversized Python functions into thin orchestrators with single-responsibility helpers: `Force_Field/src/renderer.py::render_game` (108→24 LOC), `Force_Field/src/renderer.py::_render_portal` (105→30 LOC), `scripts/analyze_completist_data.py::generate_report` (106→15 LOC), `Tetris/tetris.py::TetrisGame.run` (102→27 LOC), and `Wizard_of_Wor/wizard_of_wor/enemy.py::Enemy.update` (96→21 LOC). Frame-step ordering preserved; added 8 unit tests for the new completist report helpers.                                                                                                                            |
| 2026-04-11 | 1.1.22  | Extracted shared FPS constructor initialization into `FPSGameBase` and rewired the Duum, Force Field, and Zombie Survival constructors through the shared setup path.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2026-04-11 | 1.1.19  | Refactored Force Field input handling to narrow direct game-object dependency chains behind handler accessors and action helpers, with focused regression coverage for pause and cheat-input behavior.                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 2026-04-11 | 1.1.18  | Introduced immutable parameter objects for the raycaster sprite, textured wall, and minimap render helpers, updated the raycaster wrappers to pass those render contexts, and added validation coverage for the new bundles.                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 2026-04-10 | 1.1.16  | Partially addressed issue `#721` by extracting Duum weapon/combat orchestration out of `src/games/Duum/src/game.py` into `weapon_system.py`, keeping `Game` as the public façade, and adding focused weapon-system plus delegation tests around the new seam.                                                                                                                                                                                                                                                                                                                                                                                                              |
| 2026-04-10 | 1.1.15  | Partially addressed issue `#721` by extracting Force Field and Duum HUD rendering out of their respective `ui_renderer.py` files into `ui_hud_views.py` modules, keeping `UIRenderer` as the public façade, and adding seam tests around the new HUD delegation points. Force Field `ui_renderer.py` reduced from 556 → 260 lines; Duum from 594 → 254 lines.                                                                                                                                                                                                                                                                                                              |
| 2026-04-10 | 1.1.14  | Partially addressed issue `#721` by extracting Zombie Survival HUD rendering out of `src/games/Zombie_Survival/src/ui_renderer.py` into `ui_hud_views.py`, keeping `UIRenderer` as the public façade, and adding seam tests around the new HUD delegation points.                                                                                                                                                                                                                                                                                                                                                                                                          |
| 2026-04-10 | 1.1.13  | Partially addressed issue `#721` by extracting Zombie Survival session/level progression out of `src/games/Zombie_Survival/src/game.py` into `progression_flow.py`, delegating full-game start, level start, game-over, and portal-completion transitions through a focused helper module, and adding seam tests around the extracted progression behavior.                                                                                                                                                                                                                                                                                                                |
| 2026-04-07 | 1.1.8   | Partially addressed issue `#721` by splitting Zombie Survival menu, pause/config, and progression rendering out of `src/games/Zombie_Survival/src/ui_renderer.py` into dedicated helper modules (`ui_menu_views.py`, `ui_overlay_views.py`, `ui_progress_views.py`), keeping `UIRenderer` as the public façade, and adding targeted delegation tests around the extracted seams.                                                                                                                                                                                                                                                                                           |
| 2026-04-07 | 1.1.7   | Partially addressed issue `#721` by splitting Duum menu, pause/config, and progression rendering out of `src/games/Duum/src/ui_renderer.py` into dedicated helper modules (`ui_menu_views.py`, `ui_overlay_views.py`, `ui_progress_views.py`), keeping `UIRenderer` as the public façade, and adding targeted delegation tests around the extracted seams.                                                                                                                                                                                                                                                                                                                 |
| 2026-04-07 | 1.1.6   | Partially addressed issue `#721` by splitting Force Field menu, pause/config, and progression rendering into dedicated helper modules (`ui_menu_views.py`, `ui_overlay_views.py`, `ui_progress_views.py`), keeping `UIRenderer` as the public façade, and adding targeted delegation tests around the extracted seams.                                                                                                                                                                                                                                                                                                                                                     |
| 2026-04-06 | 1.1.5   | Completed the Force Field orchestrator split by extracting the top-level state dispatcher into `src/games/Force_Field/src/game_loop.py`, documenting the runtime subsystem explicitly, and adding targeted loop tests for intro timing, gameplay updates, and frame clock ticking.                                                                                                                                                                                                                                                                                                                                                                                         |
| 2026-04-06 | 1.1.4   | Split the Force Field orchestrator into focused `game_session`, `combat_actions`, `gameplay_runtime`, and `screen_flow` modules, reducing `game.py` to a thin coordinator and adding screen-flow coverage for intro, setup, and key-config transitions.                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-04-06 | 1.1.3   | Narrowed the shared combat-manager hitscan interface to a request-based shot-resolution contract and documented the shared combat component explicitly.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-04-02 | 1.1.2   | Refactored `scripts/run_assessment.py` (issue #680): extracted `file_discovery`, `analyze_module`, `calculate_scores`, `generate_report` from monolithic function; added 35 unit tests; `run_assessment()` is now a thin orchestrator.                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 2026-03-31 | 1.1.1   | Added self-hosted runner fallback behavior to PR CI documentation and normalized C++ headers/tests to satisfy the blocking clang-format check                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 2026-03-28 | 1.0.0   | Initial specification document                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| 2026-03-30 | 1.1.0   | A-N Assessment remediation: added DbC precondition validation to `game_launcher.py` (calculate_game_rects, handle_keyboard_navigation, draw_ui), `run_tests.py` (get_test_environment, run_game_tests), and scripts (analyze_completist_data, generate_assessment_summary, create_issues_from_assessment, mypy_autofix_agent). Added docstrings to MockRect methods in conftest.py. Added .env to .gitignore (infrastructure fix). Addresses issue #658.                                                                                                                                                                                                                   |

- 2026-09-14: Downgraded non-existent workflow action versions to @v4/@v5 across workflows (#863).
- 2026-11-16: Removed the retired vendored `.gaai/` agent-governance tree and added `tests/test_gaai_removed_2725.py` to keep it and its launcher scripts from returning (Repository_Management #2725). No runtime or game behaviour changes.
