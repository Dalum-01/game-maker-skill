# Godot 4.3+ Reference (GDScript)

Use this guide when `--engine` is `godot`. Target **Godot 4.3+** strictly.

## Banned Godot 3 APIs (Never Emit These)

| Godot 3 (BANNED) | Godot 4.3+ (USE THIS) |
| :--- | :--- |
| `KinematicBody2D` / `KinematicBody3D` | `CharacterBody2D` / `CharacterBody3D` |
| `move_and_slide(velocity)` | Set `velocity = ...`, call `move_and_slide()` with **no arguments** |
| `Spatial` | `Node3D` |
| `export var x` | `@export var x: float = 1.0` |
| `onready var n = $N` | `@onready var n: Node2D = $N` |
| `yield(get_tree().create_timer(1.0), "timeout")` | `await get_tree().create_timer(1.0).timeout` |
| `scene.instance()` | `scene.instantiate()` |
| `connect("pressed", self, "_on_pressed")` | `btn.pressed.connect(_on_pressed)` |
| `rand_range(a, b)` | `randf_range(a, b)` |
| `OS.window_size` | `DisplayServer.window_get_size()` |
| `Particles2D` / `Particles3D` | `CPUParticles2D` / `GPUParticles2D` (or `3D`) |
| `TileMap` (deprecated in 4.3) | `TileMapLayer` (or procedural grid draw) |
| `deg2rad` / `rad2deg` | `deg_to_rad` / `rad_to_deg` |

## Required Project Files

- `project.godot` with `config_version=5`:
  - `[application]`: `config/name`, `run/main_scene="res://scenes/main.tscn"`,
    `config/features=PackedStringArray("4.3", "GL Compatibility")` (compatible
    on every GPU, including integrated/software renderers).
  - `[autoload]`: `GameState="*res://scripts/game_state.gd"`.
  - `[display]`: `window/size/viewport_width=1280`, `viewport_height=720`,
    `stretch/mode="canvas_items"`, `stretch/aspect="keep"`.
  - `[input]`: Declare **every** custom action referenced by
    `Input.is_action_*` (`move_left`, `move_right`, `move_up`, `move_down`,
    `jump`, `action`, `pause`, `restart`). Use valid `Object(InputEventKey,...)`
    resources.
- `scenes/main.tscn` (`format=3`): Keep `.tscn` files minimal and clean.
  Verify every `ExtResource("id")` and `SubResource("id")` matches an exact
  header declaration and every `ext_resource` `path="res://..."` exists on disk.
  Prefer creating dynamic enemies, projectiles, particles, and HUD overlays from
  GDScript rather than hand-authoring massive fragile `.tscn` trees.
- `scripts/game_state.gd`: Autoload singleton holding score, high score
  (persisted via `ConfigFile` at `user://save.cfg`), phase enum, mute flag, and
  signals (`score_changed`, `phase_changed`).
- `scripts/main.gd`: Game loop, entity spawning, collision, camera shake,
  hit-stop, HUD construction (`CanvasLayer` + `Label`/`Button`), audio players
  loading `res://assets/audio/*.wav` (with null-safe `ResourceLoader.exists`),
  and instant restart (`get_tree().reload_current_scene()` or clean reset).

## 2D & 3D Quick-Start Patterns

### 2D Visuals Without Fragile Imports
- Use `gen_assets.py --out <project>/assets` for `.png` sprites and `.wav` SFX.
- Load safely with `if ResourceLoader.exists(path):` and fall back to crisp
  `_draw()` / `Polygon2D` / `ColorRect` silhouettes so the game still renders
  cleanly before Godot finishes its first `.import` pass.

### 3D Games in Godot 4
- Root `Node3D` with:
  - `WorldEnvironment` + `Environment` (`background_mode = BG_COLOR`,
    `ambient_light_source = AMBIENT_SOURCE_COLOR`, gentle tonemap).
  - `DirectionalLight3D` with `shadow_enabled = true`.
  - `CharacterBody3D` player with `CollisionShape3D`, `Camera3D` (or
    `SpringArm3D`), and `MeshInstance3D` primitives (`BoxMesh`, `CapsuleMesh`,
    `CylinderMesh`) with `StandardMaterial3D`.
  - Arena built from `StaticBody3D` + `BoxShape3D` + `MeshInstance3D` (or
    `CSGBox3D` with `use_collision = true`).

## Audio Best Practices
- Check `AudioStreamPlayer.new()` with `ResourceLoader.exists("res://assets/audio/hit.wav")`.
- Pre-create a small pool of `AudioStreamPlayer` nodes (6-8) so rapid pickups
  or shots never cut each other off.
- Slight pitch randomization (`pitch_scale = randf_range(0.92, 1.08)`) makes
  repeated SFX feel much less fatiguing.

## Validation & CLI Checks

1. Run `python3 "<skill_dir>/scripts/validate_game.py" --engine godot --path <dir>`.
   Checks `project.godot` (`config_version=5`, main scene), `.tscn` `format=3`,
   `res://` paths, `ExtResource`/`SubResource` IDs, banned Godot 3 APIs, and
   missing `[input]` actions.
2. If `godot` / `godot4` is installed locally, `validate_game.py` also runs a
   headless check (`godot --headless --path <dir> --quit-after 3`). For manual
   editor launch: `godot --path <dir>`.
