# game-maker skill

An autonomous, multi-engine **Agent Skill** that turns a short prompt (e.g., *"make a vampire survivors clone with ducks"*, *"make a 2D platformer in Godot"*, *"make a Unity arena shooter"*, *"make a stealth game in Unreal"*) into a complete, polished, validated game.

## Supported Engines

| Target | Engine Version | Default Architecture |
| :--- | :--- | :--- |
| **Browser 2D** | HTML5 Canvas + Web Audio | Single self-contained `index.html` (or `--modular` Vite + TypeScript) |
| **Browser 3D** | Vite + TypeScript + Three.js | Lit 3D scene with procedural textures, shadows, follow/FPS camera |
| **Godot** | Godot 4.3+ (GDScript) | `config_version=5`, `format=3` `.tscn`, autoload `GameState`, input map |
| **Unity** | Unity 6 / 2022.3 LTS (C#) | Zero-Inspector-wiring `GameBootstrap` + `EditorSceneManager` scene builder |
| **Unreal Engine** | UE 5.4 – 5.9+ (C++, default `5.9`) | `BuildSettingsVersion.Latest`, Enhanced Input in C++, procedural `BasicShapes` world |

## Layout

```text
game-maker/
├── SKILL.md                          # Trigger frontmatter & 7-step autonomous loop
├── references/
│   ├── browser.md                    # HTML5 Canvas 2D, Three.js 3D & live QA protocol
│   ├── godot.md                      # Godot 4.3+ GDScript & banned Godot 3 APIs
│   ├── unity.md                      # Zero-wiring Unity 6 / 2022.3 architecture
│   ├── unreal.md                     # UE 5.4-5.9+ C++, UHT rules & Enhanced Input
│   └── game-feel-and-genres.md       # 10-point juice rubric & genre tuning recipes
└── scripts/
    ├── scaffold_game.py              # Zero-dependency project scaffolder (5 targets)
    ├── gen_assets.py                 # Pure-Python WAV SFX + RGBA PNG sprite generator
    └── validate_game.py              # Engine-aware static & CLI QA validator
```

## Installation

### Claude Code / Claude Desktop
```bash
git clone https://github.com/Dalum-01/game-maker-skill.git ~/.claude/skills/game-maker
```
(Or clone into a single project at `.claude/skills/game-maker`.)

### Antigravity
Copy/clone into `~/.gemini/skills/game-maker`, or register with `save_skill`.

## Scripts (Python 3 stdlib only)

```bash
# Scaffold a project
python3 scripts/scaffold_game.py --engine <browser-2d|browser-3d|godot|unity|unreal> --name "My Game" --out ./my-game

# Generate cohesive WAV SFX + PNG pixel-art sprites
python3 scripts/gen_assets.py --out ./my-game/assets --palette neon

# Validate project structure, syntax, engine invariants, and assets
python3 scripts/validate_game.py --engine <browser|godot|unity|unreal> --path ./my-game
```

## Usage

Just ask naturally:
- *"Make a brick-breaker game with powerups and synth audio."*
- *"Make a 2D metroidvania in Godot."*
- *"Make a 3D cyber arena survival shooter in Unity."*
- *"Make a vault stealth heist prototype in Unreal Engine 5.9."*
