#!/usr/bin/env python3
"""Zero-dependency procedural WAV SFX and RGBA PNG sprite generator for game-maker."""

from __future__ import annotations

import argparse
import math
import random
import struct
import sys
import wave
import zlib
from pathlib import Path
from typing import Dict, List, Tuple

SAMPLE_RATE = 22050

PALETTES: Dict[str, Dict[str, Tuple[int, int, int]]] = {
    "neon": {
        "bg": (11, 18, 36),
        "outline": (5, 8, 18),
        "player": (56, 189, 248),
        "player_hi": (224, 242, 254),
        "enemy": (251, 113, 133),
        "enemy_hi": (255, 228, 230),
        "pickup": (251, 191, 36),
        "tile": (30, 41, 59),
        "tile_hi": (71, 85, 105),
    },
    "cozy": {
        "bg": (245, 238, 220),
        "outline": (66, 52, 41),
        "player": (106, 168, 79),
        "player_hi": (217, 234, 211),
        "enemy": (224, 102, 102),
        "enemy_hi": (244, 204, 204),
        "pickup": (246, 178, 107),
        "tile": (180, 155, 125),
        "tile_hi": (215, 196, 168),
    },
    "retro": {
        "bg": (20, 12, 28),
        "outline": (0, 0, 0),
        "player": (95, 205, 228),
        "player_hi": (255, 255, 255),
        "enemy": (217, 87, 99),
        "enemy_hi": (251, 242, 54),
        "pickup": (251, 242, 54),
        "tile": (118, 66, 138),
        "tile_hi": (172, 124, 194),
    },
    "dungeon": {
        "bg": (24, 22, 28),
        "outline": (10, 9, 12),
        "player": (122, 199, 79),
        "player_hi": (222, 248, 204),
        "enemy": (196, 77, 88),
        "enemy_hi": (255, 190, 152),
        "pickup": (244, 211, 94),
        "tile": (78, 74, 89),
        "tile_hi": (122, 118, 138),
    },
    "scifi": {
        "bg": (10, 16, 26),
        "outline": (4, 8, 14),
        "player": (94, 234, 212),
        "player_hi": (204, 251, 241),
        "enemy": (249, 115, 22),
        "enemy_hi": (255, 237, 213),
        "pickup": (167, 139, 250),
        "tile": (51, 65, 85),
        "tile_hi": (100, 116, 139),
    },
}

DEFAULT_SFX = ["jump", "shoot", "hit", "explode", "pickup", "powerup", "click", "gameover", "victory"]
DEFAULT_SPRITES = ["player", "enemy", "projectile", "pickup", "hazard", "tile", "particle"]


def synth_sfx(kind: str, rng: random.Random) -> List[float]:
    def render(duration: float, fn) -> List[float]:
        n = int(SAMPLE_RATE * duration)
        samples: List[float] = []
        phase = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            progress = i / max(1, n - 1)
            freq, amp, wave_type = fn(t, progress)
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            if wave_type == "sine":
                val = math.sin(phase)
            elif wave_type == "square":
                val = 1.0 if math.sin(phase) >= 0.0 else -1.0
            elif wave_type == "triangle":
                val = 2.0 / math.pi * math.asin(math.sin(phase))
            elif wave_type == "saw":
                val = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
            else:
                val = rng.uniform(-1.0, 1.0)
            samples.append(max(-1.0, min(1.0, val * amp)))
        return samples

    if kind == "jump":
        return render(0.18, lambda t, p: (220 + 440 * p, (1.0 - p) * 0.45, "triangle"))
    if kind == "shoot":
        return render(0.12, lambda t, p: (880 - 660 * p, (1.0 - p) * 0.4, "square"))
    if kind == "hit":
        return render(0.16, lambda t, p: (190 - 130 * p, (1.0 - p) ** 1.5 * 0.55, "noise" if p < 0.45 else "square"))
    if kind == "explode":
        return render(0.45, lambda t, p: (90 - 50 * p, (1.0 - p) ** 1.7 * 0.65, "noise"))
    if kind == "pickup":
        return render(0.16, lambda t, p: (560 if p < 0.45 else 880, (1.0 - p) * 0.45, "triangle"))
    if kind == "powerup":
        notes = [392, 523, 659, 784]
        return render(0.36, lambda t, p: (notes[min(3, int(p * 4))], (1.0 - p * 0.6) * 0.4, "triangle"))
    if kind == "click":
        return render(0.06, lambda t, p: (740 - 220 * p, (1.0 - p) * 0.35, "sine"))
    if kind == "gameover":
        notes = [330, 294, 247, 196]
        return render(0.60, lambda t, p: (notes[min(3, int(p * 4))], (1.0 - p * 0.7) * 0.4, "saw"))
    if kind == "victory":
        notes = [523, 659, 784, 1046]
        return render(0.55, lambda t, p: (notes[min(3, int(p * 4))], (1.0 - p * 0.4) * 0.42, "triangle"))
    return render(0.12, lambda t, p: (440, (1.0 - p) * 0.35, "sine"))


def write_wav(path: Path, samples: List[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = struct.pack(f"<{len(samples)}h", *(int(s * 32767) for s in samples))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm)


def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def write_png(path: Path, width: int, height: int, pixels: List[Tuple[int, int, int, int]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        row_start = y * width
        for x in range(width):
            r, g, b, a = pixels[row_start + x]
            raw.extend((r, g, b, a))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    data = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", idat) + png_chunk(b"IEND", b"")
    path.write_bytes(data)


def generate_sprite(kind: str, size: int, pal: Dict[str, Tuple[int, int, int]], rng: random.Random) -> List[Tuple[int, int, int, int]]:
    grid: List[List[Tuple[int, int, int, int]]] = [[(0, 0, 0, 0) for _ in range(size)] for _ in range(size)]
    cx = (size - 1) / 2.0
    cy = (size - 1) / 2.0

    def rgba(rgb: Tuple[int, int, int], alpha: int = 255) -> Tuple[int, int, int, int]:
        return (rgb[0], rgb[1], rgb[2], alpha)

    if kind == "tile":
        for y in range(size):
            for x in range(size):
                border = x == 0 or y == 0 or x == size - 1 or y == size - 1
                bevel = x == 1 or y == 1
                if border:
                    grid[y][x] = rgba(pal["outline"])
                elif bevel:
                    grid[y][x] = rgba(pal["tile_hi"])
                else:
                    speck = (x + y + rng.randint(0, 1)) % 11 == 0
                    grid[y][x] = rgba(pal["tile_hi"] if speck else pal["tile"])
    elif kind == "particle":
        radius = size * 0.45
        for y in range(size):
            for x in range(size):
                dist = math.hypot(x - cx, y - cy)
                if dist <= radius:
                    alpha = int(255 * (1.0 - dist / radius) ** 1.4)
                    grid[y][x] = rgba(pal["player_hi"], alpha)
    elif kind == "pickup":
        radius = size * 0.34
        for y in range(size):
            for x in range(size):
                dist = math.hypot(x - cx, y - cy)
                if dist <= radius:
                    grid[y][x] = rgba(pal["player_hi"] if dist < radius * 0.4 else pal["pickup"])
    elif kind == "projectile":
        for y in range(size):
            for x in range(size):
                dx = abs(x - cx) / (size * 0.16)
                dy = abs(y - cy) / (size * 0.38)
                if dx * dx + dy * dy <= 1.0:
                    grid[y][x] = rgba(pal["player_hi"] if dx < 0.45 else pal["pickup"])
    elif kind == "hazard":
        for y in range(size):
            for x in range(size):
                man = abs(x - cx) + abs(y - cy)
                if man <= size * 0.42:
                    grid[y][x] = rgba(pal["enemy_hi"] if man < size * 0.18 else pal["enemy"])
    else:
        # Symmetrical procedural sprite mask for player/enemy
        half = size // 2
        base_col = pal["player"] if kind == "player" else pal["enemy"]
        hi_col = pal["player_hi"] if kind == "player" else pal["enemy_hi"]
        step = max(1, size // 12)
        for y in range(2, size - 2, step):
            row_weight = 1.0 - abs(y - cy) / (size * 0.55)
            for x in range(2, half, step):
                col_weight = (x / max(1, half)) * 0.65 + row_weight * 0.55
                filled = rng.random() < col_weight
                if filled:
                    color = hi_col if (y < size * 0.42 and rng.random() < 0.45) else base_col
                    for dy in range(step):
                        for dx in range(step):
                            yy = y + dy
                            xx = x + dx
                            if 1 <= yy < size - 1 and 1 <= xx < size - 1:
                                grid[yy][xx] = rgba(color)
                                grid[yy][size - 1 - xx] = rgba(color)

    # Add 1px outline around opaque silhouettes (skip particle/tile)
    if kind not in ("tile", "particle"):
        outline = rgba(pal["outline"])
        out_coords = []
        for y in range(size):
            for x in range(size):
                if grid[y][x][3] > 0:
                    continue
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < size and 0 <= ny < size and grid[ny][nx][3] > 0:
                        out_coords.append((x, y))
                        break
        for x, y in out_coords:
            grid[y][x] = outline

    return [px for row in grid for px in row]


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate procedural WAV SFX and RGBA PNG sprites.")
    parser.add_argument("--out", help="Base output directory (writes audio/ and sprites/ subdirs unless overridden).")
    parser.add_argument("--audio-dir", help="Explicit output directory for WAV files.")
    parser.add_argument("--sprites-dir", help="Explicit output directory for PNG files.")
    parser.add_argument("--sfx", default=",".join(DEFAULT_SFX), help="Comma-separated SFX names.")
    parser.add_argument("--sprites", default=",".join(DEFAULT_SPRITES), help="Comma-separated sprite names.")
    parser.add_argument("--palette", default="neon", choices=sorted(PALETTES.keys()), help="Color palette.")
    parser.add_argument("--size", type=int, default=32, help="Sprite square dimension in pixels.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic PRNG seed.")
    args = parser.parse_args()

    if not args.out and not args.audio_dir and not args.sprites_dir:
        parser.error("Provide --out or --audio-dir / --sprites-dir.")

    audio_dir = Path(args.audio_dir) if args.audio_dir else (Path(args.out) / "audio")
    sprites_dir = Path(args.sprites_dir) if args.sprites_dir else (Path(args.out) / "sprites")
    rng = random.Random(args.seed)
    pal = PALETTES[args.palette]

    sfx_list = [s.strip() for s in args.sfx.split(",") if s.strip()]
    sprite_list = [s.strip() for s in args.sprites.split(",") if s.strip()]

    for name in sfx_list:
        write_wav(audio_dir / f"{name}.wav", synth_sfx(name, rng))
    for name in sprite_list:
        write_png(sprites_dir / f"{name}.png", args.size, args.size, generate_sprite(name, args.size, pal, rng))

    print(f"Generated {len(sfx_list)} WAVs in {audio_dir} and {len(sprite_list)} PNGs in {sprites_dir} (palette={args.palette}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
