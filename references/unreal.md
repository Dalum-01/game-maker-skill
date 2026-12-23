# Unreal Engine 5.4 - 5.9+ Reference (C++)

Use this guide when `--engine` is `unreal`. Default target is **Unreal Engine
5.9** (compatible across **5.4 through 5.9+**).

## Why Pure C++ + Procedural Setup Matters

Hand-authored binary `.uasset` and `.umap` files cannot be safely generated as
text and crash or fail to load in Unreal Editor. **Never fabricate binary
`.uasset` or `.umap` files.**

Instead, ship a **clean, compilable UE 5.4-5.9+ C++ project** that builds and
plays immediately when opened in Unreal Editor (or Rider/Visual Studio) and hit
**Play (PIE)**:

- Valid `<Name>.uproject` (`EngineAssociation`: `"5.9"` by default, configurable
  via `--ue-version`, `EnhancedInput` plugin enabled).
- `Config/DefaultEngine.ini`, `Config/DefaultGame.ini`, `Config/DefaultInput.ini`
  configuring `GlobalDefaultGameMode` and Enhanced Input defaults.
- Forward-compatible build targets:
  ```csharp
  DefaultBuildSettings = BuildSettingsVersion.Latest;
  IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
  ```
- `<Name>.Build.cs` including:
  `Core`, `CoreUObject`, `Engine`, `InputCore`, `EnhancedInput`, `UMG`, `Slate`,
  `SlateCore`, `ProceduralMeshComponent`.
- Module header/cpp implementing `IMPLEMENT_PRIMARY_GAME_MODULE`.
- **Runtime procedural level builder** (inside `GameMode::BeginPlay` or a
  dedicated `ALevelBuilderActor`) using built-in `/Engine/BasicShapes/Cube`,
  `Sphere`, `Cylinder`, and `Plane` static meshes, `UMaterialInstanceDynamic`,
  `UDirectionalLightComponent`, `USkyLightComponent`, and `UExponentialHeightFogComponent`
  so the level is richly lit and playable even in a blank map.
- Optional `Content/Python/setup_level.py` editor script so the user can bake
  the starter layout into a saved `.umap` from Unreal's Python console.

## Strict UHT & Garbage Collection Invariants

Violating any of these breaks Unreal Header Tool (UHT) or crashes at runtime:

1. **`#include "<File>.generated.h"` MUST be the VERY LAST `#include`** in every
   `.h` containing `UCLASS`, `USTRUCT`, or `UENUM`. Never place another `#include`
   below it (even inside `#ifdef`).
2. Put `GENERATED_BODY()` on the first line inside every `UCLASS` / `USTRUCT`.
3. Export public classes with `<UPPERMODULENAME>_API` (e.g., `VAULTHEIST_API`).
4. Mark every owned `UObject*` / `TObjectPtr<T>` member with `UPROPERTY()` so
   Unreal's garbage collector never frees live assets (such as runtime-created
   `UInputMappingContext`, `UInputAction`, or `UMaterialInstanceDynamic`).
5. Use `TObjectPtr<T>` for reflected object properties in headers (`UE5` style)
   and always null-check pointers returned by `ConstructorHelpers`, `GetWorld()`,
   `Cast<T>()`, and `SpawnActor<T>()`.
6. Use `TEXT("...")` for string literals passed to `FString`, `FName`, `UE_LOG`,
   and `Canvas->DrawText`.
7. Never use deprecated `UInputComponent` axis/action mappings as the primary
   input path — use **Enhanced Input** (`UEnhancedInputComponent`,
   `UEnhancedInputLocalPlayerSubsystem`).

## Code-Built Enhanced Input (Zero Missing DataAssets)

Create `UInputMappingContext` and `UInputAction` instances with `NewObject`
during initialization (stored in `UPROPERTY()` members so GC keeps them alive),
map `W/A/S/D`, Arrow keys, `Space`, `LeftMouseButton`, `P`/`Escape`, and `R`
using `UInputModifierSwizzleAxis` and `UInputModifierNegate` where needed, and
register the context via `Subsystem->AddMappingContext(DefaultMappingContext, 0)`.

## HUD, Audio & Restart

- **`AHUD` Canvas Overlay**: Override `DrawHUD()` to render crisp Title, Score,
  Health, Wave/Timer, Controls hint, Pause overlay, and Game Over/Victory panel
  with zero external UMG `.uasset` dependencies.
- **Audio**: Stage synthesized `.wav` files from `gen_assets.py` in
  `Content/Audio/` (ready for one-click import into Sound Waves) and/or build a
  lightweight `USoundWaveProcedural` synthesizer helper in C++ for instant beep/
  hit/pickup feedback before importing WAVs.
- **Instant Restart**: Bind `R` (and Game Over action) to reset game state or
  call `UGameplayStatics::OpenLevel(this, FName(*GetWorld()->GetName()), false)`.
- **High Score Persistence**: Use `GConfig` or a small `USaveGame` subclass
  (`UGameplayStatics::SaveGameToSlot` / `LoadGameFromSlot`).

## Validation & Compile Checks

1. Run `python3 "<skill_dir>/scripts/validate_game.py" --engine unreal --path <dir>`.
   Checks `.uproject` JSON & module declaration, `.Target.cs` / `.Build.cs`,
   `Config/DefaultEngine.ini` + `DefaultGame.ini`, `IMPLEMENT_PRIMARY_GAME_MODULE`,
   balanced braces across `.h`/`.cpp`/`.cs`, and enforces that every `UCLASS`/
   `USTRUCT`/`UENUM` header puts `*.generated.h` as the strict last `#include`
   with `GENERATED_BODY()`.
2. When Unreal Engine is installed locally, build the editor target via UBT:
   ```bash
   # Linux/macOS/Windows paths vary by UE installation
   Build.bat <Name>Editor Win64 Development -Project="<dir>/<Name>.uproject" -WaitMutex -FromMsBuild
   ```
   On opening `<Name>.uproject` in Unreal Editor 5.9, click **Yes** when asked
   to rebuild missing modules, then press **Play**.
