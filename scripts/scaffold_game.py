#!/usr/bin/env python3
"""Zero-dependency multi-engine game project scaffolder for the game-maker skill."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict


def sanitize_names(raw_name: str) -> Dict[str, str]:
    cleaned = re.sub(r"[^A-Za-z0-9\s_-]+", "", raw_name).strip()
    words = [w for w in re.split(r"[\s_-]+", cleaned) if w]
    if not words:
        words = ["My", "Game"]
    pascal = "".join(w[:1].upper() + w[1:] for w in words)
    if not pascal[0].isalpha():
        pascal = "Game" + pascal
    snake = "_".join(w.lower() for w in words)
    if not snake[0].isalpha():
        snake = "game_" + snake
    upper = pascal.upper()
    title = " ".join(w[:1].upper() + w[1:] for w in words)
    slug = "-".join(w.lower() for w in words)
    return {
        "pascal": pascal,
        "snake": snake,
        "upper": upper,
        "title": title,
        "slug": slug,
    }


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.replace("\r\n", "\n"), encoding="utf-8")


def scaffold_browser_2d_single(out: Path, names: Dict[str, str]) -> None:
    title = names["title"]
    storage_key = f"{names['snake']}_high_score"
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <style>
    :root {{
      --bg: #0f172a;
      --surface: #1e293b;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --danger: #fb7185;
      --gold: #fbbf24;
    }}
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: var(--bg);
      color: var(--text);
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      display: grid;
      place-items: center;
    }}
    #shell {{
      position: relative;
      width: min(100vw, 960px);
      aspect-ratio: 16 / 9;
      background: #020617;
      border: 2px solid #334155;
      border-radius: 12px;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
    }}
    canvas {{
      width: 100%;
      height: 100%;
      display: block;
    }}
    .hud {{
      position: absolute;
      inset: 0;
      pointer-events: none;
      padding: 14px 18px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      font-weight: 700;
      text-shadow: 0 2px 6px rgba(0, 0, 0, 0.75);
    }}
    .hud-actions {{
      display: flex;
      gap: 8px;
      pointer-events: auto;
    }}
    .pill {{
      background: rgba(15, 23, 42, 0.78);
      border: 1px solid #334155;
      color: var(--text);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 13px;
      cursor: pointer;
    }}
    .overlay {{
      position: absolute;
      inset: 0;
      background: rgba(2, 6, 23, 0.78);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 12px;
      text-align: center;
      padding: 24px;
    }}
    .overlay.hidden {{
      display: none;
    }}
    .overlay h1 {{
      margin: 0;
      font-size: clamp(28px, 5vw, 48px);
      letter-spacing: 0.04em;
    }}
    .overlay p {{
      margin: 0;
      color: var(--muted);
      max-width: 520px;
    }}
    .btn {{
      margin-top: 8px;
      background: var(--accent);
      color: #082f49;
      border: none;
      border-radius: 10px;
      padding: 12px 28px;
      font-size: 16px;
      font-weight: 800;
      cursor: pointer;
    }}
  </style>
</head>
<body>
  <div id="shell">
    <canvas id="game" width="960" height="540"></canvas>
    <div class="hud">
      <div>
        <span id="scoreLabel">SCORE 0</span>
        <span style="margin-left:14px;color:var(--gold)" id="bestLabel">BEST 0</span>
        <span style="margin-left:14px;color:var(--danger)" id="livesLabel">HP 3</span>
      </div>
      <div class="hud-actions">
        <button class="pill" id="muteBtn" type="button">SFX ON (M)</button>
        <button class="pill" id="pauseBtn" type="button">PAUSE (P)</button>
      </div>
    </div>

    <div class="overlay" id="overlay">
      <h1 id="overlayTitle">{title}</h1>
      <p id="overlayDesc">Collect golden orbs, dodge crimson hazards, and chase your high score.</p>
      <p style="font-size:13px">WASD / Arrows Move &nbsp;|&nbsp; Space Dash &nbsp;|&nbsp; P Pause &nbsp;|&nbsp; R Restart &nbsp;|&nbsp; M Mute</p>
      <button class="btn" id="startBtn" type="button">PLAY</button>
    </div>
  </div>

  <script>
    (() => {{
      const LOGICAL_W = 960;
      const LOGICAL_H = 540;
      const FIXED_DT = 1 / 60;
      const STORAGE_KEY = "{storage_key}";

      const canvas = document.getElementById("game");
      const ctx = canvas.getContext("2d");
      const overlay = document.getElementById("overlay");
      const overlayTitle = document.getElementById("overlayTitle");
      const overlayDesc = document.getElementById("overlayDesc");
      const startBtn = document.getElementById("startBtn");
      const muteBtn = document.getElementById("muteBtn");
      const pauseBtn = document.getElementById("pauseBtn");
      const scoreLabel = document.getElementById("scoreLabel");
      const bestLabel = document.getElementById("bestLabel");
      const livesLabel = document.getElementById("livesLabel");

      function resizeCanvas() {{
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = LOGICAL_W * dpr;
        canvas.height = LOGICAL_H * dpr;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }}
      resizeCanvas();
      window.addEventListener("resize", resizeCanvas);

      class SfxEngine {{
        constructor() {{
          this.ctx = null;
          this.muted = false;
        }}
        unlock() {{
          if (!this.ctx) {{
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            if (AudioCtx) this.ctx = new AudioCtx();
          }}
          if (this.ctx && this.ctx.state === "suspended") {{
            this.ctx.resume().catch(() => {{}});
          }}
        }}
        toggleMute() {{
          this.muted = !this.muted;
          muteBtn.textContent = this.muted ? "SFX OFF (M)" : "SFX ON (M)";
        }}
        tone(freqStart, freqEnd, duration, type = "triangle", gainPeak = 0.14) {{
          if (this.muted || !this.ctx) return;
          const now = this.ctx.currentTime;
          const osc = this.ctx.createOscillator();
          const gain = this.ctx.createGain();
          osc.type = type;
          osc.frequency.setValueAtTime(freqStart, now);
          osc.frequency.exponentialRampToValueAtTime(Math.max(40, freqEnd), now + duration);
          gain.gain.setValueAtTime(gainPeak, now);
          gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
          osc.connect(gain);
          gain.connect(this.ctx.destination);
          osc.start(now);
          osc.stop(now + duration);
        }}
        pickup() {{ this.tone(520, 980, 0.12, "triangle", 0.16); }}
        dash() {{ this.tone(240, 620, 0.09, "sawtooth", 0.09); }}
        hit() {{ this.tone(180, 55, 0.22, "square", 0.15); }}
        gameover() {{ this.tone(320, 90, 0.45, "sawtooth", 0.14); }}
      }}

      const sfx = new SfxEngine();
      const keys = new Set();

      let phase = "TITLE";
      let score = 0;
      let best = Number(localStorage.getItem(STORAGE_KEY) || 0);
      let lives = 3;
      let shake = 0;
      let hitStop = 0;
      let spawnTimer = 0;
      let orbTimer = 0;
      let elapsed = 0;

      const player = {{ x: LOGICAL_W / 2, y: LOGICAL_H / 2, r: 16, speed: 300, dashCd: 0, iFrames: 0 }};
      let hazards = [];
      let orbs = [];
      let particles = [];

      function updateHud() {{
        scoreLabel.textContent = `SCORE ${{score}}`;
        bestLabel.textContent = `BEST ${{best}}`;
        livesLabel.textContent = `HP ${{lives}}`;
      }}

      function showOverlay(titleText, descText, buttonText) {{
        overlayTitle.textContent = titleText;
        overlayDesc.textContent = descText;
        startBtn.textContent = buttonText;
        overlay.classList.remove("hidden");
      }}

      function burst(x, y, color, count = 12) {{
        for (let i = 0; i < count; i++) {{
          const angle = (Math.PI * 2 * i) / count + Math.random() * 0.4;
          const speed = 80 + Math.random() * 160;
          particles.push({{
            x, y,
            vx: Math.cos(angle) * speed,
            vy: Math.sin(angle) * speed,
            life: 0.35 + Math.random() * 0.25,
            maxLife: 0.6,
            r: 3 + Math.random() * 3,
            color
          }});
        }}
      }}

      function spawnOrb() {{
        orbs.push({{
          x: 60 + Math.random() * (LOGICAL_W - 120),
          y: 70 + Math.random() * (LOGICAL_H - 130),
          r: 11,
          pulse: Math.random() * Math.PI * 2
        }});
      }}

      function spawnHazard() {{
        const side = Math.floor(Math.random() * 4);
        let x = 0, y = 0;
        if (side === 0) {{ x = Math.random() * LOGICAL_W; y = -20; }}
        else if (side === 1) {{ x = LOGICAL_W + 20; y = Math.random() * LOGICAL_H; }}
        else if (side === 2) {{ x = Math.random() * LOGICAL_W; y = LOGICAL_H + 20; }}
        else {{ x = -20; y = Math.random() * LOGICAL_H; }}
        const dx = player.x - x;
        const dy = player.y - y;
        const len = Math.hypot(dx, dy) || 1;
        const speed = 120 + Math.min(elapsed * 4, 180) + Math.random() * 45;
        hazards.push({{ x, y, vx: (dx / len) * speed, vy: (dy / len) * speed, r: 14 }});
      }}

      function resetGame() {{
        score = 0;
        lives = 3;
        shake = 0;
        hitStop = 0;
        spawnTimer = 0.5;
        orbTimer = 0.2;
        elapsed = 0;
        player.x = LOGICAL_W / 2;
        player.y = LOGICAL_H / 2;
        player.dashCd = 0;
        player.iFrames = 0;
        hazards = [];
        orbs = [];
        particles = [];
        spawnOrb();
        spawnOrb();
        updateHud();
        phase = "PLAYING";
        overlay.classList.add("hidden");
      }}

      function togglePause() {{
        if (phase === "PLAYING") {{
          phase = "PAUSED";
          showOverlay("PAUSED", "Take a breather. Press P or Escape to resume.", "RESUME");
        }} else if (phase === "PAUSED") {{
          phase = "PLAYING";
          overlay.classList.add("hidden");
          lastTime = performance.now();
        }}
      }}

      window.addEventListener("keydown", (e) => {{
        sfx.unlock();
        if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(e.code)) {{
          e.preventDefault();
        }}
        keys.add(e.code);
        if (e.code === "KeyM") sfx.toggleMute();
        if (e.code === "KeyP" || e.code === "Escape") togglePause();
        if (e.code === "KeyR") resetGame();
        if (e.code === "Enter" && (phase === "TITLE" || phase === "GAME_OVER")) resetGame();
        if (e.code === "Space" && phase === "TITLE") resetGame();
      }});
      window.addEventListener("keyup", (e) => keys.delete(e.code));
      document.addEventListener("visibilitychange", () => {{
        if (document.hidden && phase === "PLAYING") togglePause();
        lastTime = performance.now();
      }});

      startBtn.addEventListener("click", () => {{
        sfx.unlock();
        if (phase === "PAUSED") togglePause();
        else resetGame();
      }});
      muteBtn.addEventListener("click", () => {{ sfx.unlock(); sfx.toggleMute(); }});
      pauseBtn.addEventListener("click", () => {{ sfx.unlock(); togglePause(); }});

      function step(dt) {{
        if (hitStop > 0) {{
          hitStop = Math.max(0, hitStop - dt);
          return;
        }}
        elapsed += dt;
        shake = Math.max(0, shake - dt * 28);
        player.dashCd = Math.max(0, player.dashCd - dt);
        player.iFrames = Math.max(0, player.iFrames - dt);

        let ix = 0, iy = 0;
        if (keys.has("KeyA") || keys.has("ArrowLeft")) ix -= 1;
        if (keys.has("KeyD") || keys.has("ArrowRight")) ix += 1;
        if (keys.has("KeyW") || keys.has("ArrowUp")) iy -= 1;
        if (keys.has("KeyS") || keys.has("ArrowDown")) iy += 1;
        const mag = Math.hypot(ix, iy);
        if (mag > 0) {{ ix /= mag; iy /= mag; }}

        let moveSpeed = player.speed;
        if (keys.has("Space") && player.dashCd <= 0 && mag > 0) {{
          moveSpeed = player.speed * 3.1;
          player.dashCd = 0.65;
          player.iFrames = Math.max(player.iFrames, 0.16);
          sfx.dash();
          burst(player.x, player.y, "#38bdf8", 8);
        }}

        player.x = Math.max(player.r, Math.min(LOGICAL_W - player.r, player.x + ix * moveSpeed * dt));
        player.y = Math.max(player.r, Math.min(LOGICAL_H - player.r, player.y + iy * moveSpeed * dt));

        spawnTimer -= dt;
        if (spawnTimer <= 0) {{
          spawnHazard();
          spawnTimer = Math.max(0.38, 1.35 - elapsed * 0.025);
        }}
        orbTimer -= dt;
        if (orbTimer <= 0 && orbs.length < 4) {{
          spawnOrb();
          orbTimer = 2.1;
        }}

        for (let i = orbs.length - 1; i >= 0; i--) {{
          const o = orbs[i];
          o.pulse += dt * 5;
          if (Math.hypot(player.x - o.x, player.y - o.y) < player.r + o.r + 6) {{
            orbs.splice(i, 1);
            score += 10;
            if (score > best) {{
              best = score;
              localStorage.setItem(STORAGE_KEY, String(best));
            }}
            updateHud();
            sfx.pickup();
            burst(o.x, o.y, "#fbbf24", 12);
          }}
        }}

        for (let i = hazards.length - 1; i >= 0; i--) {{
          const h = hazards[i];
          h.x += h.vx * dt;
          h.y += h.vy * dt;
          if (h.x < -80 || h.x > LOGICAL_W + 80 || h.y < -80 || h.y > LOGICAL_H + 80) {{
            hazards.splice(i, 1);
            continue;
          }}
          if (player.iFrames <= 0 && Math.hypot(player.x - h.x, player.y - h.y) < player.r * 0.78 + h.r * 0.75) {{
            hazards.splice(i, 1);
            lives -= 1;
            player.iFrames = 0.85;
            hitStop = 0.045;
            shake = 9;
            updateHud();
            burst(player.x, player.y, "#fb7185", 16);
            if (lives <= 0) {{
              sfx.gameover();
              phase = "GAME_OVER";
              showOverlay("GAME OVER", `Score: ${{score}}  |  Best: ${{best}}  —  Press R or click Play Again.`, "PLAY AGAIN");
            }} else {{
              sfx.hit();
            }}
          }}
        }}

        for (let i = particles.length - 1; i >= 0; i--) {{
          const p = particles[i];
          p.x += p.vx * dt;
          p.y += p.vy * dt;
          p.life -= dt;
          if (p.life <= 0) particles.splice(i, 1);
        }}
      }}

      function render() {{
        ctx.save();
        if (shake > 0) {{
          ctx.translate((Math.random() - 0.5) * shake * 2, (Math.random() - 0.5) * shake * 2);
        }}
        ctx.fillStyle = "#091022";
        ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);

        ctx.strokeStyle = "rgba(56, 189, 248, 0.08)";
        ctx.lineWidth = 1;
        for (let x = 0; x <= LOGICAL_W; x += 48) {{
          ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, LOGICAL_H); ctx.stroke();
        }}
        for (let y = 0; y <= LOGICAL_H; y += 48) {{
          ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(LOGICAL_W, y); ctx.stroke();
        }}

        for (const o of orbs) {{
          const rr = o.r + Math.sin(o.pulse) * 2;
          ctx.fillStyle = "#fbbf24";
          ctx.beginPath(); ctx.arc(o.x, o.y, rr, 0, Math.PI * 2); ctx.fill();
        }}

        for (const h of hazards) {{
          ctx.fillStyle = "#fb7185";
          ctx.beginPath();
          ctx.moveTo(h.x, h.y - h.r);
          ctx.lineTo(h.x + h.r, h.y);
          ctx.lineTo(h.x, h.y + h.r);
          ctx.lineTo(h.x - h.r, h.y);
          ctx.closePath();
          ctx.fill();
        }}

        if (player.iFrames <= 0 || Math.floor(player.iFrames * 16) % 2 === 0) {{
          ctx.fillStyle = "#38bdf8";
          ctx.beginPath(); ctx.arc(player.x, player.y, player.r, 0, Math.PI * 2); ctx.fill();
          ctx.strokeStyle = "#e0f2fe";
          ctx.lineWidth = 3;
          ctx.stroke();
        }}

        for (const p of particles) {{
          ctx.globalAlpha = Math.max(0, p.life / p.maxLife);
          ctx.fillStyle = p.color;
          ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
        }}
        ctx.globalAlpha = 1;
        ctx.restore();
      }}

      let lastTime = performance.now();
      let accumulator = 0;
      function frame(now) {{
        const rawDt = (now - lastTime) / 1000;
        lastTime = now;
        const dt = Math.min(Math.max(rawDt, 0), 0.05);
        if (phase === "PLAYING") {{
          accumulator += dt;
          while (accumulator >= FIXED_DT) {{
            step(FIXED_DT);
            accumulator -= FIXED_DT;
          }}
        }}
        render();
        requestAnimationFrame(frame);
      }}

      updateHud();
      requestAnimationFrame(frame);
    }})();
  </script>
</body>
</html>
"""
    write_file(out / "index.html", html)


def scaffold_browser_2d_modular(out: Path, names: Dict[str, str]) -> None:
    title = names["title"]
    slug = names["slug"]
    write_file(
        out / "package.json",
        json.dumps(
            {
                "name": slug,
                "private": True,
                "version": "0.1.0",
                "type": "module",
                "scripts": {"dev": "vite", "build": "tsc --noEmit && vite build", "preview": "vite preview"},
                "devDependencies": {"typescript": "^5.6.0", "vite": "^6.0.0"},
            },
            indent=2,
        )
        + "\n",
    )
    write_file(
        out / "tsconfig.json",
        json.dumps(
            {
                "compilerOptions": {
                    "target": "ES2022",
                    "module": "ESNext",
                    "moduleResolution": "bundler",
                    "strict": True,
                    "noEmit": True,
                    "isolatedModules": True,
                    "skipLibCheck": True,
                },
                "include": ["src"],
            },
            indent=2,
        )
        + "\n",
    )
    write_file(
        out / "index.html",
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <link rel="stylesheet" href="./src/style.css" />
</head>
<body>
  <div id="app">
    <canvas id="game" width="960" height="540"></canvas>
    <div id="hud">
      <span id="score">SCORE 0</span>
      <span id="best">BEST 0</span>
    </div>
    <div id="overlay">
      <h1>{title}</h1>
      <p>WASD / Arrows Move | P Pause | R Restart | M Mute</p>
      <button id="startBtn" type="button">PLAY</button>
    </div>
  </div>
  <script type="module" src="./src/main.ts"></script>
</body>
</html>
""",
    )
    write_file(
        out / "src" / "style.css",
        """html, body {
  margin: 0;
  padding: 0;
  height: 100%;
  overflow: hidden;
  background: #0f172a;
  color: #f8fafc;
  font-family: system-ui, sans-serif;
  display: grid;
  place-items: center;
}
#app {
  position: relative;
  width: min(100vw, 960px);
  aspect-ratio: 16 / 9;
}
canvas { width: 100%; height: 100%; display: block; background: #020617; border-radius: 10px; }
#hud { position: absolute; top: 12px; left: 16px; right: 16px; display: flex; justify-content: space-between; pointer-events: none; font-weight: 700; }
#overlay { position: absolute; inset: 0; background: rgba(2, 6, 23, 0.78); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; }
#overlay.hidden { display: none; }
button { padding: 10px 24px; border: none; border-radius: 8px; background: #38bdf8; color: #082f49; font-weight: 800; cursor: pointer; }
""",
    )
    write_file(
        out / "src" / "game" / "audio.ts",
        """export class SfxEngine {
  private ctx: AudioContext | null = null;
  public muted = false;

  unlock(): void {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (AudioCtx) this.ctx = new AudioCtx();
    }
    if (this.ctx && this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => undefined);
    }
  }

  playTone(fromHz: number, toHz: number, duration = 0.12, type: OscillatorType = "triangle"): void {
    if (this.muted || !this.ctx) return;
    const now = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(fromHz, now);
    osc.frequency.exponentialRampToValueAtTime(Math.max(40, toHz), now + duration);
    gain.gain.setValueAtTime(0.14, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.start(now);
    osc.stop(now + duration);
  }
}
""",
    )
    write_file(
        out / "src" / "game" / "engine.ts",
        f"""import {{ SfxEngine }} from "./audio";

export type GamePhase = "TITLE" | "PLAYING" | "PAUSED" | "GAME_OVER";

export class GameEngine {{
  private readonly width = 960;
  private readonly height = 540;
  private readonly fixedDt = 1 / 60;
  private readonly storageKey = "{names['snake']}_best";
  private readonly ctx: CanvasRenderingContext2D;
  private readonly keys = new Set<string>();
  private readonly sfx = new SfxEngine();

  private phase: GamePhase = "TITLE";
  private score = 0;
  private best = Number(localStorage.getItem(this.storageKey) || 0);
  private px = 480;
  private py = 270;
  private lastTime = performance.now();
  private accumulator = 0;

  constructor(
    canvas: HTMLCanvasElement,
    private readonly onHud: (score: number, best: number, phase: GamePhase) => void
  ) {{
    const context = canvas.getContext("2d");
    if (!context) throw new Error("2D context unavailable");
    this.ctx = context;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = this.width * dpr;
    canvas.height = this.height * dpr;
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    window.addEventListener("keydown", (e) => {{
      this.sfx.unlock();
      if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(e.code)) e.preventDefault();
      this.keys.add(e.code);
      if (e.code === "KeyM") this.sfx.muted = !this.sfx.muted;
      if (e.code === "KeyP" || e.code === "Escape") this.togglePause();
      if (e.code === "KeyR") this.resetGame();
    }});
    window.addEventListener("keyup", (e) => this.keys.delete(e.code));
    document.addEventListener("visibilitychange", () => {{
      if (document.hidden && this.phase === "PLAYING") this.togglePause();
      this.lastTime = performance.now();
    }});
    this.onHud(this.score, this.best, this.phase);
    requestAnimationFrame(this.loop);
  }}

  resetGame(): void {{
    this.sfx.unlock();
    this.score = 0;
    this.px = this.width / 2;
    this.py = this.height / 2;
    this.phase = "PLAYING";
    this.sfx.playTone(420, 680, 0.1);
    this.onHud(this.score, this.best, this.phase);
  }}

  togglePause(): void {{
    if (this.phase === "PLAYING") this.phase = "PAUSED";
    else if (this.phase === "PAUSED") {{
      this.phase = "PLAYING";
      this.lastTime = performance.now();
    }}
    this.onHud(this.score, this.best, this.phase);
  }}

  private step(dt: number): void {{
    let ix = 0, iy = 0;
    if (this.keys.has("KeyA") || this.keys.has("ArrowLeft")) ix -= 1;
    if (this.keys.has("KeyD") || this.keys.has("ArrowRight")) ix += 1;
    if (this.keys.has("KeyW") || this.keys.has("ArrowUp")) iy -= 1;
    if (this.keys.has("KeyS") || this.keys.has("ArrowDown")) iy += 1;
    const mag = Math.hypot(ix, iy);
    if (mag > 0) {{
      this.px = Math.max(18, Math.min(this.width - 18, this.px + (ix / mag) * 280 * dt));
      this.py = Math.max(18, Math.min(this.height - 18, this.py + (iy / mag) * 280 * dt));
    }}
  }}

  private render(): void {{
    this.ctx.fillStyle = "#091022";
    this.ctx.fillRect(0, 0, this.width, this.height);
    this.ctx.fillStyle = "#38bdf8";
    this.ctx.beginPath();
    this.ctx.arc(this.px, this.py, 18, 0, Math.PI * 2);
    this.ctx.fill();
  }}

  private readonly loop = (now: number): void => {{
    const dt = Math.min(Math.max((now - this.lastTime) / 1000, 0), 0.05);
    this.lastTime = now;
    if (this.phase === "PLAYING") {{
      this.accumulator += dt;
      while (this.accumulator >= this.fixedDt) {{
        this.step(this.fixedDt);
        this.accumulator -= this.fixedDt;
      }}
    }}
    this.render();
    requestAnimationFrame(this.loop);
  }};
}}
""",
    )
    write_file(
        out / "src" / "main.ts",
        """import { GameEngine } from "./game/engine";

const canvas = document.getElementById("game") as HTMLCanvasElement;
const scoreEl = document.getElementById("score") as HTMLElement;
const bestEl = document.getElementById("best") as HTMLElement;
const overlay = document.getElementById("overlay") as HTMLElement;
const startBtn = document.getElementById("startBtn") as HTMLButtonElement;

const engine = new GameEngine(canvas, (score, best, phase) => {
  scoreEl.textContent = `SCORE ${score}`;
  bestEl.textContent = `BEST ${best}`;
  overlay.classList.toggle("hidden", phase === "PLAYING");
});

startBtn.addEventListener("click", () => engine.resetGame());
""",
    )


def scaffold_browser_3d(out: Path, names: Dict[str, str]) -> None:
    title = names["title"]
    slug = names["slug"]
    write_file(
        out / "package.json",
        json.dumps(
            {
                "name": slug,
                "private": True,
                "version": "0.1.0",
                "type": "module",
                "scripts": {"dev": "vite", "build": "tsc --noEmit && vite build", "preview": "vite preview"},
                "dependencies": {"three": "^0.170.0"},
                "devDependencies": {"@types/three": "^0.170.0", "typescript": "^5.6.0", "vite": "^6.0.0"},
            },
            indent=2,
        )
        + "\n",
    )
    write_file(
        out / "tsconfig.json",
        json.dumps(
            {
                "compilerOptions": {
                    "target": "ES2022",
                    "module": "ESNext",
                    "moduleResolution": "bundler",
                    "strict": True,
                    "noEmit": True,
                    "isolatedModules": True,
                    "skipLibCheck": True,
                },
                "include": ["src"],
            },
            indent=2,
        )
        + "\n",
    )
    write_file(
        out / "index.html",
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <link rel="stylesheet" href="./src/style.css" />
</head>
<body>
  <div id="hud">
    <span id="score">SCORE 0</span>
    <span id="best">BEST 0</span>
  </div>
  <div id="overlay">
    <h1>{title}</h1>
    <p>WASD Move | P Pause | R Restart | M Mute</p>
    <button id="startBtn" type="button">PLAY</button>
  </div>
  <script type="module" src="./src/main.ts"></script>
</body>
</html>
""",
    )
    write_file(
        out / "src" / "style.css",
        """html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #0f172a; font-family: system-ui, sans-serif; color: #f8fafc; }
canvas { display: block; width: 100%; height: 100%; }
#hud { position: fixed; top: 14px; left: 20px; right: 20px; display: flex; justify-content: space-between; pointer-events: none; font-weight: 700; text-shadow: 0 2px 8px rgba(0,0,0,0.7); }
#overlay { position: fixed; inset: 0; background: rgba(2, 6, 23, 0.72); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; }
#overlay.hidden { display: none; }
button { padding: 12px 28px; border: none; border-radius: 10px; background: #38bdf8; color: #082f49; font-weight: 800; cursor: pointer; }
""",
    )
    write_file(
        out / "src" / "game" / "audio.ts",
        """export class SfxEngine {
  private ctx: AudioContext | null = null;
  public muted = false;

  unlock(): void {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (AudioCtx) this.ctx = new AudioCtx();
    }
    if (this.ctx && this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => undefined);
    }
  }

  blip(fromHz: number, toHz: number, duration = 0.1): void {
    if (this.muted || !this.ctx) return;
    const now = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(fromHz, now);
    osc.frequency.exponentialRampToValueAtTime(Math.max(40, toHz), now + duration);
    gain.gain.setValueAtTime(0.14, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
    osc.connect(gain);
    gain.connect(this.ctx.destination);
    osc.start(now);
    osc.stop(now + duration);
  }
}
""",
    )
    write_file(
        out / "src" / "main.ts",
        f"""import * as THREE from "three";
import {{ SfxEngine }} from "./game/audio";

const STORAGE_KEY = "{names['snake']}_best";
const sfx = new SfxEngine();
const keys = new Set<string>();

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b1224);
scene.fog = new THREE.FogExp2(0x0b1224, 0.032);

const camera = new THREE.PerspectiveCamera(62, window.innerWidth / window.innerHeight, 0.1, 150);
camera.position.set(0, 7.5, 11);

const renderer = new THREE.WebGLRenderer({{ antialias: true }});
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);

scene.add(new THREE.HemisphereLight(0x93c5fd, 0x1e293b, 0.8));
const sun = new THREE.DirectionalLight(0xffffff, 1.4);
sun.position.set(10, 18, 8);
sun.castShadow = true;
scene.add(sun);

const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(36, 36),
  new THREE.MeshStandardMaterial({{ color: 0x1e293b, roughness: 0.9 }})
);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

const player = new THREE.Mesh(
  new THREE.BoxGeometry(1, 1, 1),
  new THREE.MeshStandardMaterial({{ color: 0x38bdf8, roughness: 0.35 }})
);
player.position.set(0, 0.5, 0);
player.castShadow = true;
scene.add(player);

const overlay = document.getElementById("overlay") as HTMLElement;
const startBtn = document.getElementById("startBtn") as HTMLButtonElement;
const scoreEl = document.getElementById("score") as HTMLElement;
const bestEl = document.getElementById("best") as HTMLElement;

let phase: "TITLE" | "PLAYING" | "PAUSED" = "TITLE";
let score = 0;
let best = Number(localStorage.getItem(STORAGE_KEY) || 0);
bestEl.textContent = `BEST ${{best}}`;

function resetGame(): void {{
  sfx.unlock();
  score = 0;
  player.position.set(0, 0.5, 0);
  phase = "PLAYING";
  scoreEl.textContent = `SCORE ${{score}}`;
  overlay.classList.add("hidden");
  sfx.blip(380, 680, 0.12);
}}

startBtn.addEventListener("click", resetGame);
window.addEventListener("keydown", (e) => {{
  sfx.unlock();
  keys.add(e.code);
  if (e.code === "KeyM") sfx.muted = !sfx.muted;
  if (e.code === "KeyR") resetGame();
  if (e.code === "KeyP" || e.code === "Escape") {{
    phase = phase === "PLAYING" ? "PAUSED" : "PLAYING";
    overlay.classList.toggle("hidden", phase === "PLAYING");
  }}
}});
window.addEventListener("keyup", (e) => keys.delete(e.code));
window.addEventListener("resize", () => {{
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
}});

let last = performance.now();
function animate(now: number): void {{
  const dt = Math.min(Math.max((now - last) / 1000, 0), 0.05);
  last = now;
  if (phase === "PLAYING") {{
    let ix = 0, iz = 0;
    if (keys.has("KeyA") || keys.has("ArrowLeft")) ix -= 1;
    if (keys.has("KeyD") || keys.has("ArrowRight")) ix += 1;
    if (keys.has("KeyW") || keys.has("ArrowUp")) iz -= 1;
    if (keys.has("KeyS") || keys.has("ArrowDown")) iz += 1;
    const mag = Math.hypot(ix, iz);
    if (mag > 0) {{
      player.position.x = Math.max(-16, Math.min(16, player.position.x + (ix / mag) * 8 * dt));
      player.position.z = Math.max(-16, Math.min(16, player.position.z + (iz / mag) * 8 * dt));
    }}
  }}
  const targetCam = new THREE.Vector3(player.position.x, player.position.y + 7.5, player.position.z + 11);
  camera.position.lerp(targetCam, 1 - Math.exp(-6 * dt));
  camera.lookAt(player.position);
  renderer.render(scene, camera);
  requestAnimationFrame(animate);
}}
requestAnimationFrame(animate);
""",
    )


def scaffold_godot(out: Path, names: Dict[str, str]) -> None:
    title = names["title"]
    (out / "assets" / "sprites").mkdir(parents=True, exist_ok=True)
    (out / "assets" / "audio").mkdir(parents=True, exist_ok=True)

    def key_event(keycode: int) -> str:
        return (
            f'Object(InputEventKey,"resource_local_to_scene":false,"resource_name":"",'
            f'"device":-1,"window_id":0,"alt_pressed":false,"shift_pressed":false,'
            f'"ctrl_pressed":false,"meta_pressed":false,"pressed":false,"keycode":{keycode},'
            f'"physical_keycode":{keycode},"key_label":0,"unicode":0,"echo":false,"script":null)'
        )

    input_actions = {
        "move_left": [65, 4194319],    # A, Left
        "move_right": [68, 4194321],   # D, Right
        "move_up": [87, 4194320],      # W, Up
        "move_down": [83, 4194322],    # S, Down
        "jump": [32],                  # Space
        "action": [32, 74],            # Space, J
        "pause": [80, 4194305],        # P, Escape
        "restart": [82],               # R
    }
    input_lines = []
    for action, codes in input_actions.items():
        events_str = ", ".join(key_event(c) for c in codes)
        input_lines.append(f'{action}={{\n"deadzone": 0.2,\n"events": [{events_str}]\n}}')

    project_godot = f"""; Engine configuration file.
config_version=5

[application]

config/name="{title}"
run/main_scene="res://scenes/main.tscn"
config/features=PackedStringArray("4.3", "GL Compatibility")

[autoload]

GameState="*res://scripts/game_state.gd"

[display]

window/size/viewport_width=1280
window/size/viewport_height=720
window/stretch/mode="canvas_items"
window/stretch/aspect="keep"

[input]

{chr(10).join(input_lines)}

[rendering]

renderer/rendering_method="gl_compatibility"
"""
    write_file(out / "project.godot", project_godot)

    write_file(
        out / "scenes" / "main.tscn",
        """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")
""",
    )

    write_file(
        out / "scripts" / "game_state.gd",
        """extends Node

enum Phase { TITLE, PLAYING, PAUSED, GAME_OVER }

signal score_changed(value: int)
signal phase_changed(new_phase: Phase)

const SAVE_PATH := "user://save.cfg"

var phase: Phase = Phase.TITLE
var score: int = 0
var best_score: int = 0
var muted: bool = false


func _ready() -> void:
\tload_best()


func set_phase(next_phase: Phase) -> void:
\tphase = next_phase
\tphase_changed.emit(phase)


func add_score(amount: int) -> void:
\tscore += amount
\tif score > best_score:
\t\tbest_score = score
\t\tsave_best()
\tscore_changed.emit(score)


func reset_run() -> void:
\tscore = 0
\tscore_changed.emit(score)
\tset_phase(Phase.PLAYING)


func save_best() -> void:
\tvar cfg := ConfigFile.new()
\tcfg.set_value("stats", "best_score", best_score)
\tcfg.save(SAVE_PATH)


func load_best() -> void:
\tvar cfg := ConfigFile.new()
\tif cfg.load(SAVE_PATH) == OK:
\t\tbest_score = int(cfg.get_value("stats", "best_score", 0))
""",
    )

    write_file(
        out / "scripts" / "main.gd",
        f"""extends Node2D

const VIEW_SIZE := Vector2(1280.0, 720.0)
const PLAYER_SPEED := 320.0

var player_pos: Vector2 = VIEW_SIZE * 0.5
var hud_label: Label
var overlay_label: Label
var start_button: Button
var sfx_pool: Array[AudioStreamPlayer] = []
var sfx_index: int = 0


func _ready() -> void:
\t_build_hud()
\t_build_sfx_pool()
\tGameState.score_changed.connect(_on_score_changed)
\tGameState.phase_changed.connect(_on_phase_changed)
\tGameState.set_phase(GameState.Phase.TITLE)


func _build_hud() -> void:
\tvar layer := CanvasLayer.new()
\tadd_child(layer)

\thud_label = Label.new()
\thud_label.position = Vector2(20, 16)
\thud_label.text = "SCORE 0 | BEST %d" % GameState.best_score
\tlayer.add_child(hud_label)

\toverlay_label = Label.new()
\toverlay_label.position = Vector2(460, 260)
\toverlay_label.text = "{title}\\nWASD/Arrows Move | P Pause | R Restart"
\tlayer.add_child(overlay_label)

\tstart_button = Button.new()
\tstart_button.position = Vector2(560, 340)
\tstart_button.size = Vector2(160, 48)
\tstart_button.text = "PLAY"
\tstart_button.pressed.connect(_start_game)
\tlayer.add_child(start_button)


func _build_sfx_pool() -> void:
\tfor i in range(6):
\t\tvar player := AudioStreamPlayer.new()
\t\tadd_child(player)
\t\tsfx_pool.append(player)


func play_sfx(path: String) -> void:
\tif GameState.muted or not ResourceLoader.exists(path):
\t\treturn
\tvar stream := load(path)
\tif stream is AudioStream:
\t\tvar p := sfx_pool[sfx_index]
\t\tsfx_index = (sfx_index + 1) % sfx_pool.size()
\t\tp.stream = stream
\t\tp.pitch_scale = randf_range(0.94, 1.06)
\t\tp.play()


func _start_game() -> void:
\tplayer_pos = VIEW_SIZE * 0.5
\tGameState.reset_run()
\tplay_sfx("res://assets/audio/click.wav")


func _on_score_changed(_value: int) -> void:
\thud_label.text = "SCORE %d | BEST %d" % [GameState.score, GameState.best_score]


func _on_phase_changed(new_phase: GameState.Phase) -> void:
\tvar show_menu := new_phase != GameState.Phase.PLAYING
\toverlay_label.visible = show_menu
\tstart_button.visible = show_menu
\tif new_phase == GameState.Phase.PAUSED:
\t\toverlay_label.text = "PAUSED — Press P to resume"


func _process(delta: float) -> void:
\tif Input.is_action_just_pressed("restart"):
\t\t_start_game()
\tif Input.is_action_just_pressed("pause"):
\t\tif GameState.phase == GameState.Phase.PLAYING:
\t\t\tGameState.set_phase(GameState.Phase.PAUSED)
\t\telif GameState.phase == GameState.Phase.PAUSED:
\t\t\tGameState.set_phase(GameState.Phase.PLAYING)
\tif GameState.phase != GameState.Phase.PLAYING:
\t\treturn

\tvar clamped_dt := minf(delta, 0.05)
\tvar move := Input.get_vector("move_left", "move_right", "move_up", "move_down")
\tplayer_pos += move * PLAYER_SPEED * clamped_dt
\tplayer_pos.x = clampf(player_pos.x, 24.0, VIEW_SIZE.x - 24.0)
\tplayer_pos.y = clampf(player_pos.y, 24.0, VIEW_SIZE.y - 24.0)
\tif Input.is_action_just_pressed("action"):
\t\tGameState.add_score(1)
\t\tplay_sfx("res://assets/audio/pickup.wav")
\tqueue_redraw()


func _draw() -> void:
\tdraw_rect(Rect2(Vector2.ZERO, VIEW_SIZE), Color("#0b1224"))
\tdraw_circle(player_pos, 20.0, Color("#38bdf8"))
""",
    )


def scaffold_unity(out: Path, names: Dict[str, str]) -> None:
    title = names["title"]
    (out / "Assets" / "Resources" / "Sprites").mkdir(parents=True, exist_ok=True)
    (out / "Assets" / "Resources" / "Audio").mkdir(parents=True, exist_ok=True)

    write_file(
        out / "Packages" / "manifest.json",
        json.dumps(
            {
                "dependencies": {
                    "com.unity.ugui": "2.0.0",
                    "com.unity.modules.audio": "1.0.0",
                    "com.unity.modules.physics": "1.0.0",
                    "com.unity.modules.physics2d": "1.0.0",
                    "com.unity.modules.ui": "1.0.0",
                }
            },
            indent=2,
        )
        + "\n",
    )
    write_file(out / "ProjectSettings" / "ProjectVersion.txt", "m_EditorVersion: 6000.0.23f1\n")
    write_file(
        out / "ProjectSettings" / "EditorBuildSettings.asset",
        """%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!1045 &1
EditorBuildSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 2
  m_Scenes: []
""",
    )

    write_file(
        out / "Assets" / "Scripts" / "GameInput.cs",
        """using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

public static class GameInput
{
    public static Vector2 GetMoveVector()
    {
#if ENABLE_INPUT_SYSTEM
        Keyboard kb = Keyboard.current;
        if (kb == null) return Vector2.zero;
        float x = (kb.dKey.isPressed || kb.rightArrowKey.isPressed ? 1f : 0f)
                - (kb.aKey.isPressed || kb.leftArrowKey.isPressed ? 1f : 0f);
        float y = (kb.wKey.isPressed || kb.upArrowKey.isPressed ? 1f : 0f)
                - (kb.sKey.isPressed || kb.downArrowKey.isPressed ? 1f : 0f);
        return Vector2.ClampMagnitude(new Vector2(x, y), 1f);
#else
        return Vector2.ClampMagnitude(
            new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical")), 1f);
#endif
    }

    public static bool ActionPressed()
    {
#if ENABLE_INPUT_SYSTEM
        return Keyboard.current != null && Keyboard.current.spaceKey.wasPressedThisFrame;
#else
        return Input.GetKeyDown(KeyCode.Space);
#endif
    }

    public static bool PausePressed()
    {
#if ENABLE_INPUT_SYSTEM
        return Keyboard.current != null &&
               (Keyboard.current.pKey.wasPressedThisFrame || Keyboard.current.escapeKey.wasPressedThisFrame);
#else
        return Input.GetKeyDown(KeyCode.P) || Input.GetKeyDown(KeyCode.Escape);
#endif
    }

    public static bool RestartPressed()
    {
#if ENABLE_INPUT_SYSTEM
        return Keyboard.current != null && Keyboard.current.rKey.wasPressedThisFrame;
#else
        return Input.GetKeyDown(KeyCode.R);
#endif
    }

    public static bool MutePressed()
    {
#if ENABLE_INPUT_SYSTEM
        return Keyboard.current != null && Keyboard.current.mKey.wasPressedThisFrame;
#else
        return Input.GetKeyDown(KeyCode.M);
#endif
    }
}
""",
    )

    write_file(
        out / "Assets" / "Scripts" / "GameBootstrap.cs",
        """using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

public static class GameBootstrap
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    public static void EnsureGameExists()
    {
        if (Object.FindFirstObjectByType<GameManager>() != null) return;
        BuildWorld();
    }

    public static GameManager BuildWorld()
    {
        Camera cam = Camera.main;
        if (cam == null)
        {
            GameObject camObj = new GameObject("Main Camera");
            camObj.tag = "MainCamera";
            cam = camObj.AddComponent<Camera>();
            camObj.AddComponent<AudioListener>();
        }
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.05f, 0.09f, 0.17f);
        cam.transform.position = new Vector3(0f, 8f, -10f);
        cam.transform.LookAt(Vector3.zero);

        if (Object.FindFirstObjectByType<Light>() == null)
        {
            GameObject lightObj = new GameObject("Sun");
            Light light = lightObj.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1.2f;
            lightObj.transform.rotation = Quaternion.Euler(50f, -30f, 0f);
        }

        if (Object.FindFirstObjectByType<EventSystem>() == null)
        {
            GameObject es = new GameObject("EventSystem");
            es.AddComponent<EventSystem>();
            es.AddComponent<StandaloneInputModule>();
        }

        GameObject floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
        floor.name = "ArenaFloor";
        floor.transform.localScale = new Vector3(2.4f, 1f, 2.4f);

        GameObject player = GameObject.CreatePrimitive(PrimitiveType.Cube);
        player.name = "Player";
        player.transform.position = new Vector3(0f, 0.5f, 0f);

        GameObject canvasObj = new GameObject("HUDCanvas");
        Canvas canvas = canvasObj.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvasObj.AddComponent<CanvasScaler>();
        canvasObj.AddComponent<GraphicRaycaster>();

        Font font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        if (font == null) font = Resources.GetBuiltinResource<Font>("Arial.ttf");

        GameObject scoreObj = new GameObject("ScoreText");
        scoreObj.transform.SetParent(canvasObj.transform, false);
        Text scoreText = scoreObj.AddComponent<Text>();
        scoreText.font = font;
        scoreText.fontSize = 24;
        scoreText.color = Color.white;
        scoreText.rectTransform.anchorMin = new Vector2(0f, 1f);
        scoreText.rectTransform.anchorMax = new Vector2(0f, 1f);
        scoreText.rectTransform.anchoredPosition = new Vector2(180f, -32f);
        scoreText.rectTransform.sizeDelta = new Vector2(320f, 40f);

        GameObject managerObj = new GameObject("GameManager");
        GameManager manager = managerObj.AddComponent<GameManager>();
        manager.Initialize(player.transform, scoreText);
        return manager;
    }
}
""",
    )

    write_file(
        out / "Assets" / "Scripts" / "GameManager.cs",
        f"""using UnityEngine;
using UnityEngine.UI;

public class GameManager : MonoBehaviour
{{
    public enum Phase {{ Title, Playing, Paused, GameOver }}

    private const string BestKey = "{names['snake']}_best";
    private Transform _player;
    private Text _scoreText;
    private AudioSource _audio;
    private Phase _phase = Phase.Playing;
    private int _score;
    private int _best;
    private bool _muted;

    private void Awake()
    {{
        Time.timeScale = 1f;
        _best = PlayerPrefs.GetInt(BestKey, 0);
        _audio = gameObject.AddComponent<AudioSource>();
    }}

    public void Initialize(Transform player, Text scoreText)
    {{
        _player = player;
        _scoreText = scoreText;
        UpdateHud();
    }}

    public void RestartGame()
    {{
        Time.timeScale = 1f;
        _score = 0;
        _phase = Phase.Playing;
        if (_player != null) _player.position = new Vector3(0f, 0.5f, 0f);
        UpdateHud();
    }}

    private void Update()
    {{
        if (GameInput.MutePressed()) _muted = !_muted;
        if (GameInput.RestartPressed()) RestartGame();
        if (GameInput.PausePressed())
        {{
            _phase = _phase == Phase.Playing ? Phase.Paused : Phase.Playing;
            Time.timeScale = _phase == Phase.Paused ? 0f : 1f;
        }}
        if (_phase != Phase.Playing || _player == null) return;

        float dt = Mathf.Min(Time.deltaTime, 0.05f);
        Vector2 move = GameInput.GetMoveVector();
        Vector3 pos = _player.position + new Vector3(move.x, 0f, move.y) * 7f * dt;
        pos.x = Mathf.Clamp(pos.x, -10f, 10f);
        pos.z = Mathf.Clamp(pos.z, -10f, 10f);
        _player.position = pos;

        if (GameInput.ActionPressed())
        {{
            _score += 10;
            if (_score > _best)
            {{
                _best = _score;
                PlayerPrefs.SetInt(BestKey, _best);
                PlayerPrefs.Save();
            }}
            PlaySfx("Audio/pickup");
            UpdateHud();
        }}
    }}

    private void PlaySfx(string resourcePath)
    {{
        if (_muted || _audio == null) return;
        AudioClip clip = Resources.Load<AudioClip>(resourcePath);
        if (clip != null) _audio.PlayOneShot(clip);
    }}

    private void UpdateHud()
    {{
        if (_scoreText != null)
        {{
            _scoreText.text = "{title} | SCORE " + _score + " | BEST " + _best;
        }}
    }}
}}
""",
    )

    write_file(
        out / "Assets" / "Editor" / "AutoSetupScene.cs",
        """#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

public static class AutoSetupScene
{
    [MenuItem("Tools/Game Maker/Build & Open Main Scene")]
    public static void BuildMainScene()
    {
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        GameBootstrap.BuildWorld();
        Directory.CreateDirectory("Assets/Scenes");
        string scenePath = "Assets/Scenes/Main.unity";
        EditorSceneManager.SaveScene(scene, scenePath);
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(scenePath, true) };
        AssetDatabase.Refresh();
    }
}
#endif
""",
    )


def scaffold_unreal(out: Path, names: Dict[str, str], ue_version: str = "5.9") -> None:
    pascal = names["pascal"]
    upper = names["upper"]
    title = names["title"]
    api = f"{upper}_API"

    (out / "Content" / "Audio").mkdir(parents=True, exist_ok=True)
    (out / "Content" / "Sprites").mkdir(parents=True, exist_ok=True)

    uproject = {
        "FileVersion": 3,
        "EngineAssociation": ue_version,
        "Category": "",
        "Description": f"{title} - generated by game-maker skill",
        "Modules": [{"Name": pascal, "Type": "Runtime", "LoadingPhase": "Default"}],
        "Plugins": [{"Name": "EnhancedInput", "Enabled": True}],
    }
    write_file(out / f"{pascal}.uproject", json.dumps(uproject, indent=2) + "\n")

    write_file(
        out / "Config" / "DefaultEngine.ini",
        f"""[/Script/EngineSettings.GameMapsSettings]
GlobalDefaultGameMode=/Script/{pascal}.{pascal}GameMode

[/Script/Engine.InputSettings]
DefaultPlayerInputClass=/Script/EnhancedInput.EnhancedPlayerInput
DefaultInputComponentClass=/Script/EnhancedInput.EnhancedInputComponent
""",
    )
    write_file(
        out / "Config" / "DefaultGame.ini",
        f"""[/Script/EngineSettings.GeneralProjectSettings]
ProjectName={title}
""",
    )
    write_file(
        out / "Config" / "DefaultInput.ini",
        """[/Script/Engine.InputSettings]
bCaptureMouseOnLaunch=True
bEnableMouseSmoothing=False
""",
    )

    write_file(
        out / "Source" / f"{pascal}.Target.cs",
        f"""using UnrealBuildTool;
using System.Collections.Generic;

public class {pascal}Target : TargetRules
{{
    public {pascal}Target(TargetInfo Target) : base(Target)
    {{
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("{pascal}");
    }}
}}
""",
    )
    write_file(
        out / "Source" / f"{pascal}Editor.Target.cs",
        f"""using UnrealBuildTool;
using System.Collections.Generic;

public class {pascal}EditorTarget : TargetRules
{{
    public {pascal}EditorTarget(TargetInfo Target) : base(Target)
    {{
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("{pascal}");
    }}
}}
""",
    )

    src = out / "Source" / pascal
    write_file(
        src / f"{pascal}.Build.cs",
        f"""using UnrealBuildTool;

public class {pascal} : ModuleRules
{{
    public {pascal}(ReadOnlyTargetRules Target) : base(Target)
    {{
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(new string[]
        {{
            "Core",
            "CoreUObject",
            "Engine",
            "InputCore",
            "EnhancedInput",
            "UMG",
            "Slate",
            "SlateCore",
            "ProceduralMeshComponent"
        }});
    }}
}}
""",
    )
    write_file(src / f"{pascal}.h", "#pragma once\n\n#include \"CoreMinimal.h\"\n")
    write_file(
        src / f"{pascal}.cpp",
        f"""#include "{pascal}.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, {pascal}, "{pascal}");
""",
    )

    write_file(
        src / f"{pascal}GameMode.h",
        f"""#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "{pascal}GameMode.generated.h"

UCLASS()
class {api} A{pascal}GameMode : public AGameModeBase
{{
    GENERATED_BODY()

public:
    A{pascal}GameMode();

protected:
    virtual void BeginPlay() override;

private:
    void BuildProceduralArena();
}};
""",
    )
    write_file(
        src / f"{pascal}GameMode.cpp",
        f"""#include "{pascal}GameMode.h"
#include "{pascal}Character.h"
#include "{pascal}HUD.h"
#include "{pascal}PlayerController.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"

A{pascal}GameMode::A{pascal}GameMode()
{{
    DefaultPawnClass = A{pascal}Character::StaticClass();
    PlayerControllerClass = A{pascal}PlayerController::StaticClass();
    HUDClass = A{pascal}HUD::StaticClass();
}}

void A{pascal}GameMode::BeginPlay()
{{
    Super::BeginPlay();
    BuildProceduralArena();
}}

void A{pascal}GameMode::BuildProceduralArena()
{{
    UWorld* World = GetWorld();
    if (!World) return;

    UStaticMesh* PlaneMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
    if (PlaneMesh)
    {{
        AStaticMeshActor* Floor = World->SpawnActor<AStaticMeshActor>(FVector::ZeroVector, FRotator::ZeroRotator);
        if (Floor && Floor->GetStaticMeshComponent())
        {{
            Floor->SetMobility(EComponentMobility::Movable);
            Floor->GetStaticMeshComponent()->SetStaticMesh(PlaneMesh);
            Floor->SetActorScale3D(FVector(24.0f, 24.0f, 1.0f));
        }}
    }}

    AActor* LightHost = World->SpawnActor<AActor>(FVector(0.0f, 0.0f, 500.0f), FRotator(-45.0f, -35.0f, 0.0f));
    if (LightHost)
    {{
        UDirectionalLightComponent* Sun = NewObject<UDirectionalLightComponent>(LightHost);
        Sun->RegisterComponent();
        LightHost->SetRootComponent(Sun);
        Sun->SetIntensity(3.2f);

        USkyLightComponent* Sky = NewObject<USkyLightComponent>(LightHost);
        Sky->RegisterComponent();
        Sky->SetIntensity(1.0f);
    }}
}}
""",
    )

    write_file(
        src / f"{pascal}PlayerController.h",
        f"""#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "{pascal}PlayerController.generated.h"

UCLASS()
class {api} A{pascal}PlayerController : public APlayerController
{{
    GENERATED_BODY()
}};
""",
    )
    write_file(
        src / f"{pascal}PlayerController.cpp",
        f"""#include "{pascal}PlayerController.h"
""",
    )

    write_file(
        src / f"{pascal}Character.h",
        f"""#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputActionValue.h"
#include "{pascal}Character.generated.h"

class UInputAction;
class UInputMappingContext;
class UStaticMeshComponent;

UCLASS()
class {api} A{pascal}Character : public ACharacter
{{
    GENERATED_BODY()

public:
    A{pascal}Character();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Score")
    int32 Score = 0;

protected:
    virtual void BeginPlay() override;
    virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

    UPROPERTY(VisibleAnywhere, Category = "Visuals")
    TObjectPtr<UStaticMeshComponent> BodyMesh;

    UPROPERTY()
    TObjectPtr<UInputMappingContext> DefaultMappingContext;

    UPROPERTY()
    TObjectPtr<UInputAction> MoveAction;

    UPROPERTY()
    TObjectPtr<UInputAction> JumpAction;

    UPROPERTY()
    TObjectPtr<UInputAction> RestartAction;

private:
    void BuildEnhancedInputAssets();
    void HandleMove(const FInputActionValue& Value);
    void HandleRestart();
}};
""",
    )
    write_file(
        src / f"{pascal}Character.cpp",
        f"""#include "{pascal}Character.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

A{pascal}Character::A{pascal}Character()
{{
    PrimaryActorTick.bCanEverTick = true;
    BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
    BodyMesh->SetupAttachment(RootComponent);
    BodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -40.0f));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
    if (CubeMesh.Succeeded())
    {{
        BodyMesh->SetStaticMesh(CubeMesh.Object);
    }}
}}

void A{pascal}Character::BuildEnhancedInputAssets()
{{
    if (DefaultMappingContext) return;
    DefaultMappingContext = NewObject<UInputMappingContext>(this, TEXT("IMC_Default"));
    MoveAction = NewObject<UInputAction>(this, TEXT("IA_Move"));
    MoveAction->ValueType = EInputActionValueType::Axis2D;
    JumpAction = NewObject<UInputAction>(this, TEXT("IA_Jump"));
    JumpAction->ValueType = EInputActionValueType::Boolean;
    RestartAction = NewObject<UInputAction>(this, TEXT("IA_Restart"));
    RestartAction->ValueType = EInputActionValueType::Boolean;

    FEnhancedActionKeyMapping& Forward = DefaultMappingContext->MapKey(MoveAction, EKeys::W);
    Forward.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this));

    FEnhancedActionKeyMapping& Back = DefaultMappingContext->MapKey(MoveAction, EKeys::S);
    Back.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this));
    Back.Modifiers.Add(NewObject<UInputModifierNegate>(this));

    DefaultMappingContext->MapKey(MoveAction, EKeys::D);
    FEnhancedActionKeyMapping& Left = DefaultMappingContext->MapKey(MoveAction, EKeys::A);
    Left.Modifiers.Add(NewObject<UInputModifierNegate>(this));

    DefaultMappingContext->MapKey(JumpAction, EKeys::SpaceBar);
    DefaultMappingContext->MapKey(RestartAction, EKeys::R);
}}

void A{pascal}Character::BeginPlay()
{{
    Super::BeginPlay();
    BuildEnhancedInputAssets();

    if (APlayerController* PC = Cast<APlayerController>(Controller))
    {{
        if (ULocalPlayer* LP = PC->GetLocalPlayer())
        {{
            if (UEnhancedInputLocalPlayerSubsystem* Sub = LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
            {{
                Sub->AddMappingContext(DefaultMappingContext, 0);
            }}
        }}
    }}
}}

void A{pascal}Character::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{{
    Super::SetupPlayerInputComponent(PlayerInputComponent);
    BuildEnhancedInputAssets();

    if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent))
    {{
        EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &A{pascal}Character::HandleMove);
        EIC->BindAction(JumpAction, ETriggerEvent::Started, this, &ACharacter::Jump);
        EIC->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
        EIC->BindAction(RestartAction, ETriggerEvent::Started, this, &A{pascal}Character::HandleRestart);
    }}
}}

void A{pascal}Character::HandleMove(const FInputActionValue& Value)
{{
    const FVector2D Axis = Value.Get<FVector2D>().GetSafeNormal();
    if (!Controller) return;
    AddMovementInput(GetActorForwardVector(), Axis.Y);
    AddMovementInput(GetActorRightVector(), Axis.X);
}}

void A{pascal}Character::HandleRestart()
{{
    if (UWorld* World = GetWorld())
    {{
        UGameplayStatics::OpenLevel(this, FName(*World->GetName()), false);
    }}
}}
""",
    )

    write_file(
        src / f"{pascal}HUD.h",
        f"""#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "{pascal}HUD.generated.h"

UCLASS()
class {api} A{pascal}HUD : public AHUD
{{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
}};
""",
    )
    write_file(
        src / f"{pascal}HUD.cpp",
        f"""#include "{pascal}HUD.h"
#include "{pascal}Character.h"
#include "Engine/Canvas.h"

void A{pascal}HUD::DrawHUD()
{{
    Super::DrawHUD();
    if (!Canvas) return;

    int32 Score = 0;
    if (A{pascal}Character* Char = Cast<A{pascal}Character>(GetOwningPawn()))
    {{
        Score = Char->Score;
    }}
    const FString Text = FString::Printf(TEXT("{title} | SCORE: %d | WASD Move | Space Jump | R Restart"), Score);
    DrawText(Text, FLinearColor::White, 24.0f, 20.0f);
}}
""",
    )

    write_file(
        out / "Content" / "Python" / "setup_level.py",
        f"""\"\"\"Optional Unreal Editor script to spawn starter geometry in the active level.\"\"\"
import unreal

editor_actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cube_mesh = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
floor = editor_actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, -25))
if floor and cube_mesh:
    floor.static_mesh_component.set_static_mesh(cube_mesh)
    floor.set_actor_scale3d(unreal.Vector(24.0, 24.0, 0.5))
    floor.set_actor_label("{pascal}_Floor")
""",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a playable game project for Browser, Godot, Unity, or Unreal.")
    parser.add_argument(
        "--engine",
        required=True,
        choices=["browser-2d", "browser-3d", "godot", "unity", "unreal"],
        help="Target engine.",
    )
    parser.add_argument("--name", required=True, help="Game display name.")
    parser.add_argument("--out", required=True, help="Output directory.")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--single-file", action="store_true", help="Single self-contained HTML file (browser-2d default).")
    mode_group.add_argument("--modular", action="store_true", help="Vite + TypeScript multi-module scaffold (browser-2d).")
    parser.add_argument("--ue-version", default="5.9", help="Unreal Engine version for .uproject (default: 5.9).")
    args = parser.parse_args()

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    names = sanitize_names(args.name)

    if args.engine == "browser-2d":
        if args.modular:
            scaffold_browser_2d_modular(out, names)
        else:
            scaffold_browser_2d_single(out, names)
    elif args.engine == "browser-3d":
        scaffold_browser_3d(out, names)
    elif args.engine == "godot":
        scaffold_godot(out, names)
    elif args.engine == "unity":
        scaffold_unity(out, names)
    elif args.engine == "unreal":
        scaffold_unreal(out, names, ue_version=args.ue_version)

    print(f"Scaffolded {args.engine} project '{names['title']}' at {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
