# Game Feel & Genre Starter Recipes

Read this alongside the chosen engine reference doc. Use these concrete tuning
numbers as your baseline so v1 feels tight and rewarding on the very first run.

## Mandatory 10-Point Game-Feel ("Juice") Checklist

Every finished game MUST ship with all 10:

1. **Cohesive 4-6 color palette & strong figure-ground separation**: Background
   low contrast/saturation; player, threats, and pickups high contrast with
   distinct silhouettes (circle vs. spike/diamond vs. square).
2. **Hit-stop (impact freeze)**: `30-60ms` micro-freeze on heavy hits, kills, or
   parries (driven by unscaled time so it never locks).
3. **Directional screen shake with decay**: Small crisp impulse (`3-12px` 2D or
   `0.05-0.25` units 3D) that decays smoothly over `0.1-0.25s`.
4. **Particle bursts**: Spawn 6-18 short-lived particles on jump dust, hit
   sparks, pickups, explosions, and level-up.
5. **Audio cue for every core verb**: Jump, shoot, hit, explode, pickup,
   powerup, menu click, game over, victory — with slight pitch variance.
6. **Telegraphing before danger**: Flash, wind-up pose, aim laser, or ground
   ring `0.35-0.75s` before enemy attacks/hazards trigger.
7. **Minimal, readable HUD**: Top corners only; score/wave/HP/mute clearly
   separated with subtle dark backing or stroke for contrast.
8. **Controls hint on Title screen**: One concise line (e.g.,
   `WASD Move | Space Jump | P Pause | R Restart | M Mute`).
9. **Persistent best score / progress**: Save locally (`localStorage`, `user://`,
   `PlayerPrefs`, or `USaveGame` / `GConfig`).
10. **Zero-latency restart**: Pressing `R` or clicking Play Again resets every
    entity, timer, velocity, and latch in < 100ms.

## Genre Starter Recipes

### 2D Platformer
- **Coyote time**: `0.10s` after walking off a ledge where Jump still works.
- **Jump buffer**: `0.12s` before landing where pressing Jump queues a jump.
- **Variable jump height**: Release Jump while ascending -> multiply upward
  velocity by `0.45-0.55`.
- **Apex hang**: When `|vy| < 60 px/s`, reduce gravity by `30%` for snappy
  air control.
- **Gravity asymmetry**: Fall gravity `1.45x` jump gravity so falling feels
  weighty, never floaty.
- **Forgiving hitboxes**: Make player hurtbox `75%` of sprite size; make hazard
  hurtboxes `70%`; make coin/goal hitboxes `115%`.

### Top-Down Action / Survivors-Like / Twin-Stick
- **Normalized diagonal movement**: Always normalize `(ix, iy)` so diagonal
  speed equals cardinal speed.
- **Invulnerability frames (i-frames)**: `0.6-1.0s` with blink/flash after taking
  damage, plus knockback impulse.
- **Wave director**: Start easy (first 10s teach movement + pickup), ramp spawn
  rate gently every 20-30s, introduce distinct enemy archetypes (chaser, dasher,
  shooter, tank/mini-boss).
- **Magnet pickups**: Pull XP/coins toward player once inside pickup radius
  (`90-140px`) with escalating pull speed.
- **Upgrade choices** (for roguelites): Pause cleanly and offer 3 distinct cards
  (keys `1`/`2`/`3` or click) affecting DPS, speed, area, or survivability.

### Arcade / Shmup / Endless Runner
- **Combo multiplier**: Consecutive hits/pickups within `2.0-3.0s` increment
  multiplier with visible decay bar.
- **Near-miss / graze reward**: Passing close to hazards grants bonus points
  and subtle sparkle + sound.
- **Speed curve**: Logarithmic or capped linear ramp so the game stays
  playable past minute 3 while always escalating tension.
- **Floating score popups**: Rise and fade over `0.6s` on kills/combos.

### Puzzle / Turn-Based / Grid Tactics
- **Preview & undo**: Highlight valid moves/targets on hover; allow `Z` undo or
  instant reset (`R`).
- **Crisp animation**: Short ease-out slide/pop tweens (`0.10-0.18s`), never
  sluggish waits blocking player input.
- **Escalating hand-crafted levels**: Level 1 solves in 1-2 moves (zero-word
  tutorial); introduce one new mechanic per level.

### 3D First- / Third-Person Action / Racing
- **Camera feel**: Smooth exponential damping on follow cameras
  (`1 - exp(-k * dt)`), subtle FOV kick (`+5 to +10 deg`) on sprint/boost.
- **Aim & movement**: Clamp pitch strictly inside `[-80, +80] deg`, normalize
  horizontal input vector projected onto camera basis.
- **Spatial readability**: High-contrast landmarks, arena boundary walls with
  trim color, directional shadows grounding floating meshes onto the floor.
- **Speed cues**: Dust trails, tire/footstep marks, subtle speed lines, or
  engine pitch scaling with velocity.
