---
name: game-maker
description: >-
  Autonomously design, scaffold, generate assets for, build, polish, and verify
  a complete playable game from a short prompt across Browser (HTML5 Canvas 2D /
  Three.js 3D), Godot 4.3+, Unity (Unity 6 / 2022.3 LTS), and Unreal Engine
  5.4-5.9+. Use whenever the user says "make a game", "build a game", "create a
  platformer/roguelite/shooter/puzzle/RPG/racing game", asks for a game in
  Godot, Unity, Unreal, or the browser, or wants an agent to take a game idea
  all the way to a playable, verified build without hand-holding.
---

# game-maker

Turns a one-line prompt into a complete, runnable, polished, and validated game
without stalling on interviews or leaving half-finished boilerplate.

## Locating Bundled Files

Resolve `<skill_dir>` before running scripts or reading references:

- **Antigravity**: Use the path printed in `[Skill directory: ...]` when this
  skill loads, or fetch bundled files with `get_skill_resources`.
- **Claude Code / Claude Desktop**: Typically `~/.claude/skills/game-maker` or
  `.claude/skills/game-maker`.

All bundled scripts use Python 3 standard library only (`python3`, zero `pip`
installs required).

## The Iron Rules

1. **Zero interview stalls.** Even for a 3-word prompt, lock in theme, palette,
   core verb, controls, win/lose conditions, and scope immediately. Record them
   in `DESIGN.md` (<= 60 lines) and start building. Only pause if an action is
   destructive or blocked by missing credentials/permissions.
2. **Ship a complete playable loop.** Every game MUST include:
   `TITLE -> PLAYING -> PAUSED -> GAME_OVER / VICTORY -> INSTANT RESTART`
   (`R` key or visible button), a readable HUD, a controls hint on screen 1,
   and active audio. Never deliver pseudocode, `TODO` stubs, or loose scripts
   outside a valid project.
3. **Zero broken external dependencies.** Never hotlink remote images, audio,
   or CDNs that might 404 or violate CORS. Synthesize real `.wav` SFX and `.png`
   sprites with `scripts/gen_assets.py`, procedural Web Audio, or built-in
   engine geometry/materials.
4. **Progressive disclosure.** Load **only** the single engine reference guide
   matching the request plus `references/game-feel-and-genres.md`.
5. **Mandatory QA gate.** `scripts/validate_game.py` MUST exit `0` (`ALL PASS`)
   before delivery. For Browser games, also run a live browser/DevTools smoke
   test whenever browser tools are available.

## Engine Routing Table

| Prompt cues | `--engine` target | Read these references |
| :--- | :--- | :--- |
| No engine named, web, HTML5, browser, 2D arcade/puzzle | `browser-2d` (single-file `index.html`; pass `--modular` for Vite+TS multi-module games) | `references/browser.md`, `references/game-feel-and-genres.md` |
| Web 3D, Three.js, WebGL 3D | `browser-3d` (Vite + TypeScript + Three.js) | `references/browser.md`, `references/game-feel-and-genres.md` |
| Godot, GDScript | `godot` (Godot 4.3+, `config_version=5`, `.tscn` `format=3`) | `references/godot.md`, `references/game-feel-and-genres.md` |
| Unity, C# | `unity` (Unity 6 / 2022.3 LTS, zero-wiring `GameBootstrap`) | `references/unity.md`, `references/game-feel-and-genres.md` |
| Unreal, UE5, UE 5.4-5.9, C++ | `unreal` (default `5.9`, `BuildSettingsVersion.Latest`) | `references/unreal.md`, `references/game-feel-and-genres.md` |

## The 7-Step Autonomous Build Loop

### 1. Silent Micro-GDD (`DESIGN.md`)
Write `DESIGN.md` inside the target project folder (<= 60 lines):
- Title, elevator pitch (1 sentence), target engine & packaging mode.
- Core verb & 30-second loop (input -> action -> feedback -> risk/reward).
- Palette (4-6 hex colors: background, ground, player, threat, accent, HUD).
- Controls map (movement, primary action, pause, mute, restart).
- Entities & progression curve (spawns, difficulty ramp, win/lose trigger).
- Audio cues (each action paired with a synthesized SFX).

### 2. Scaffold a Valid Project Tree
Run `scaffold_game.py` so configs, manifests, and boilerplate are structurally
sound from second one:

```bash
# Browser 2D (single self-contained HTML file — instant play)
python3 "<skill_dir>/scripts/scaffold_game.py" --engine browser-2d --name "Star Dash" --out ./star-dash

# Browser 2D modular Vite+TS or 3D Three.js
python3 "<skill_dir>/scripts/scaffold_game.py" --engine browser-2d --modular --name "Star Dash" --out ./star-dash
python3 "<skill_dir>/scripts/scaffold_game.py" --engine browser-3d --name "Orbit Drift" --out ./orbit-drift

# Godot 4.3+
python3 "<skill_dir>/scripts/scaffold_game.py" --engine godot --name "Dungeon Hop" --out ./dungeon-hop

# Unity 6 / 2022.3 LTS
python3 "<skill_dir>/scripts/scaffold_game.py" --engine unity --name "Cyber Arena" --out ./cyber-arena

# Unreal Engine 5.4-5.9+ (defaults to 5.9; pass --ue-version 5.4 if requested)
python3 "<skill_dir>/scripts/scaffold_game.py" --engine unreal --name "Vault Heist" --out ./vault-heist
```

### 3. Generate Real Assets
For Godot, Unity, Unreal, or modular browser projects, generate cohesive `.wav`
SFX and `.png` sprites right into the engine's asset directory (for single-file
browser games, keep audio inside the inline Web Audio `SfxEngine` and draw crisp
canvas art procedurally):

```bash
# Godot
python3 "<skill_dir>/scripts/gen_assets.py" --out ./dungeon-hop/assets --palette dungeon

# Unity (note capitalized Audio/Sprites under Assets/Resources)
python3 "<skill_dir>/scripts/gen_assets.py" \
  --audio-dir ./cyber-arena/Assets/Resources/Audio \
  --sprites-dir ./cyber-arena/Assets/Resources/Sprites \
  --palette neon

# Unreal (WAVs for import or Content/Audio staging)
python3 "<skill_dir>/scripts/gen_assets.py" \
  --audio-dir ./vault-heist/Content/Audio \
  --sprites-dir ./vault-heist/Content/Sprites \
  --palette scifi
```

Palettes: `neon`, `cozy`, `retro`, `dungeon`, `scifi`. Default SFX:
`jump,shoot,hit,explode,pickup,powerup,click,gameover,victory`. Default sprites:
`player,enemy,projectile,pickup,hazard,tile,particle`.

### 4. Build the Core Loop & Systems
Follow the engine reference doc strictly. Every game must implement:
- Clamped delta time / fixed-timestep physics (never frame-rate dependent).
- Responsive controls (normalized diagonals, coyote time & jump buffer for
  platformers, generous pickup hitboxes, fair player hurtboxes).
- Clear entity lifecycle (spawn, collide, damage, die, cleanup/pool).
- Difficulty ramp or level progression + win/lose detection + instant restart.
- Persistent high score / progress (`localStorage`, Godot `user://`, Unity
  `PlayerPrefs`, or Unreal `USaveGame` / config).

### 5. Mandatory Game-Feel ("Juice") Pass
Before validating, run through the 10-point rubric in
`references/game-feel-and-genres.md`:
hit-stop, decaying directional screen shake, particle bursts, audio cue per
verb, attack telegraphing, distinct silhouettes, clean HUD, controls hint on
title screen, high-score persistence, and zero-latency restart.

### 6. Automated Validation & Playtest Loop
Run the validator for the target engine:

```bash
python3 "<skill_dir>/scripts/validate_game.py" --engine <browser|godot|unity|unreal> --path <project_dir>
```

- Fix every `[FAIL]` and re-run until exit code is `0` (`ALL PASS`).
- Review every `[WARN]` and fix genuine issues.
- **Browser games**: Run a live browser/DevTools check (zero `console.error` or
  `pageerror`, non-zero non-blank canvas, real key/mouse inputs advance score/state,
  visual screenshot inspection of Title and active Gameplay).
- **Godot / Unity / Unreal**: When the native CLI (`godot`, `Unity`, UnrealBuildTool)
  is installed locally, `validate_game.py` invokes it automatically (or follow the
  CLI check in the engine's reference doc).

### 7. Crisp Delivery Card
Finish with a tight summary — no fluff:

```text
GAME READY
title:     <Game Title>
engine:    <Browser 2D | Browser 3D | Godot 4.3+ | Unity 6 / 2022.3 | UE 5.9 C++>
path:      <project path>
controls:  <key bindings>
play:      <exact command or editor action to launch>
qa:        validate_game.py ALL PASS (<extra runtime/CLI checks run>)
```

Follow with 3 short, optional expansion ideas (without asking permission to
finish v1).
