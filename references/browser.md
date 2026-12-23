# Browser Games Reference (HTML5 Canvas 2D & Three.js 3D)

Use this guide when `--engine` is `browser-2d` or `browser-3d`.

## Packaging Choice

- **`browser-2d` single-file (`index.html`, default)**: Best for arcade,
  platformers, survivors-likes, shmups, endless runners, and puzzle games. Zero
  build step, opens offline anywhere, renders cleanly as an interactive preview.
- **`browser-2d --modular` (Vite + TypeScript)**: Use when the user asks for a
  multi-file architecture, complex RPG/strategy simulation, or npm packages.
- **`browser-3d` (Vite + TypeScript + `three`)**: Best for 3D FPS, third-person
  action, voxel worlds, racing, and physics sandboxes.

## Architecture Essentials

### Viewport & HiDPI Canvas (2D)
- Set `html, body { margin: 0; padding: 0; overflow: hidden; height: 100%; }` so
  arrow keys and space never scroll the page.
- Call `e.preventDefault()` on `Arrow*` and `Space` during gameplay.
- Scale the canvas by `Math.min(window.devicePixelRatio || 1, 2)` while keeping
  a fixed logical coordinate system (e.g., `960x540`) letterboxed or cover-fit.
- Use `context.imageSmoothingEnabled = false` for crisp pixel art.

### Loop & Timing
- Drive rendering via `requestAnimationFrame`.
- **Always clamp delta time**: `const dt = Math.min((now - last) / 1000, 0.05);`
- For physics-sensitive games (platformers, pinball, fast collisions), step
  simulation with a fixed accumulator (`FIXED_DT = 1 / 60`).
- Auto-pause cleanly on `document.addEventListener('visibilitychange', ...)`
  when `document.hidden` is true, and reset `last` timestamp on resume so tabs
  never teleport entities.

### Explicit State Machine
```ts
type GamePhase = 'TITLE' | 'PLAYING' | 'PAUSED' | 'GAME_OVER' | 'VICTORY';
```
- `TITLE`: Animated live background preview behind crisp title, 1-line premise,
  controls hint, and prominent Play button (`Enter` / `Space` / click starts).
- `PLAYING`: Full HUD (score, lives/HP, wave/level, mute icon, pause hint).
- `PAUSED`: Toggle on `Escape` or `P`, dim overlay, Resume + Restart buttons.
- `GAME_OVER` / `VICTORY`: Final score, high score (`localStorage`), run stats,
  and zero-latency Restart (`R` / `Enter` / button).
- `resetGame()` MUST reset timers, velocities, held-input latches, particle
  arrays, entity lists, camera shake, and score idempotently.

## Procedural Web Audio (`SfxEngine`)

- Lazily instantiate `AudioContext` on the first pointer/key event.
- Always call `if (ctx.state === 'suspended') ctx.resume();` inside the gesture
  handler — browsers mute audio created before interaction.
- Synthesize distinct envelopes (triangle/square/sawtooth pitch sweeps + filtered
  noise bursts) for jump, shoot, hit, pickup, explode, gameover, and victory.
- Provide a toggleable mute flag wired to `M` and a corner HUD button.

## Three.js 3D Blueprint (`browser-3d`)

- Renderer: `new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' })`,
  `renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))`,
  `renderer.shadowMap.enabled = true`, `renderer.shadowMap.type = THREE.PCFSoftShadowMap`,
  `renderer.toneMapping = THREE.ACESFilmicToneMapping`.
- Lighting baseline: `THREE.HemisphereLight` for sky/ground bounce + angled
  `THREE.DirectionalLight` with tuned shadow frustum covering the playable arena
  + subtle `THREE.FogExp2` matching background sky color for depth readability.
- Procedural textures: Paint stripes, grids, wood grain, or stone tiles onto an
  offscreen `<canvas>` and wrap with `new THREE.CanvasTexture(canvas)` — zero
  external image requests.
- Controls:
  - First-person: Pointer Lock on canvas click with clean fallback hint if
    released (`ESC`), clamped pitch `[-1.45, 1.45]`.
  - Third-person / arena: Smooth damped follow camera looking slightly ahead of
    player velocity.
- Collision: Keep simple analytical AABB (`THREE.Box3`) or cylinder/sphere tests
  for crisp, predictable gameplay without heavy physics bundle bloat.
- HUD: Crisp HTML/CSS overlay (`pointer-events: none` wrapper, `auto` on
  buttons) stacked cleanly above the canvas.

## Mandatory Browser QA Protocol

1. Run `python3 "<skill_dir>/scripts/validate_game.py" --engine browser --path <dir>`.
   It runs `node --check` on inline/external JS (and `tsc --noEmit` if installed
   for modular projects), validates local links, and verifies clamped `dt`,
   `requestAnimationFrame`, restart handling, and `AudioContext.resume()`.
2. For modular Vite projects, run `npm install && npm run build` when Node/npm
   access allows.
3. Live playtest (using browser/DevTools tools when available):
   - Serve locally (e.g., `python3 -m http.server`) or open the self-contained
     `index.html`.
   - Confirm zero `console.error` and zero `pageerror` exceptions.
   - Verify the canvas has non-zero bounding box and non-blank pixels.
   - Capture Title screen screenshot.
   - Trigger Start (`Enter`/`Space`/click), hold movement & action keys, confirm
     score/position/state visibly changes, trigger Pause (`P`) and Restart (`R`).
   - Capture active Gameplay screenshot and verify readability, HUD alignment,
     contrast, and lack of clipping or scrollbars.
