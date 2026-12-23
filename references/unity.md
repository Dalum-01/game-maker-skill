# Unity Reference (Unity 6 / 2022.3 LTS, C#)

Use this guide when `--engine` is `unity`.

## Why Zero-Inspector-Wiring Matters

Hand-written `.unity` YAML scenes and `.meta` GUIDs are brittle and commonly
break on first open. **Never hand-write a complex `.unity` YAML file.**

Instead, ship a **self-assembling C# project** that runs cleanly the instant
the user opens the folder in Unity Hub and hits **Play**:

1. **`Assets/Scripts/GameBootstrap.cs`** uses
   `[RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]`
   to verify if a `GameManager` exists. If the active scene is empty, it
   builds the Camera, Directional Light (3D) or Orthographic Camera (2D),
   `EventSystem`, `Canvas` HUD, `AudioSource` pool, Arena/Level, Player, and
   `GameManager` purely in code — **zero missing Inspector references**.
2. **`Assets/Editor/AutoSetupScene.cs`** adds the menu command
   `Tools/Game Maker/Build & Open Main Scene`, using `EditorSceneManager` to
   materialize and save a real `Assets/Scenes/Main.unity` via Unity's own API
   (also callable from CLI `-executeMethod AutoSetupScene.BuildMainScene`).

## Dual Input Compatibility (`GameInput.cs`)

Projects may open with either the **New Input System** (`ENABLE_INPUT_SYSTEM`)
or the **Legacy Input Manager**. Route all player input through a static
`GameInput` helper wrapped in `#if ENABLE_INPUT_SYSTEM ... #else ... #endif`
so the project compiles cleanly under both configurations without manual Player
Settings edits.

## Asset & Resource Safety

- Place generated assets from `gen_assets.py` under:
  - `Assets/Resources/Sprites/<name>.png`
  - `Assets/Resources/Audio/<name>.wav`
- Load via `Resources.Load<Texture2D>("Sprites/player")` (omit extension!) or
  `Resources.Load<AudioClip>("Audio/jump")`.
- **Always provide a procedural fallback** (`CreateSolidTexture` /
  `CreateToneClip`) if `Resources.Load` returns `null`, so a missing asset can
  never crash with a `NullReferenceException`.
- Keep UI font lookup safe across Unity 2022.3 LTS and Unity 6:
  ```csharp
  static Font GetDefaultFont()
  {
      Font font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
      if (font == null) font = Resources.GetBuiltinResource<Font>("Arial.ttf");
      return font;
  }
  ```

## Strict C# Rules

1. **One primary `MonoBehaviour` / `ScriptableObject` / `EditorWindow` per file,
   class name MUST exactly match the `.cs` filename.**
2. Wrap editor-only scripts under `Assets/Editor/` or `#if UNITY_EDITOR`.
3. Use `FixedUpdate` for `Rigidbody` / `Rigidbody2D` physics and `Update` for
   input polling, timers, and visual interpolation.
4. Clamp `Time.deltaTime` where appropriate (`Mathf.Min(Time.deltaTime, 0.05f)`).
5. Never call `FindObjectOfType` / `FindFirstObjectByType` inside `Update()`.
   Cache references in `Awake()`/`Start()` or via explicit singletons.
6. Persist high scores with `PlayerPrefs.GetInt` / `PlayerPrefs.SetInt` +
   `PlayerPrefs.Save()`.
7. Reset gameplay via an idempotent `RestartGame()` (or
   `SceneManager.LoadScene(active.buildIndex)` when a saved scene exists, and
   clean entity reset when bootstrapped dynamically).
8. Always add `Time.timeScale = 1f;` inside `Awake()` and `RestartGame()` so
   pausing never leaves the next run frozen.
9. Use `unscaledDeltaTime` for hit-stop coroutines, pause animations, and UI
   transitions.

## Validation & CLI Checks

1. Run `python3 "<skill_dir>/scripts/validate_game.py" --engine unity --path <dir>`.
   Checks `Assets/`, `Packages/manifest.json`, `ProjectSettings/ProjectVersion.txt`,
   balanced C# braces, `MonoBehaviour` filename matching, `Resources.Load` paths
   under `Assets/Resources/`, and presence of bootstrap/scene entry point.
2. If Unity CLI is installed locally, optionally run:
   ```bash
   Unity -batchmode -nographics -quit -projectPath <dir> \
     -executeMethod AutoSetupScene.BuildMainScene -logFile -
   ```
