#!/usr/bin/env python3
"""Engine-aware static & CLI QA validator for projects built with the game-maker skill."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple


class Report:
    def __init__(self) -> None:
        self.items: List[Tuple[str, str]] = []

    def ok(self, msg: str) -> None:
        self.items.append(("PASS", msg))

    def warn(self, msg: str) -> None:
        self.items.append(("WARN", msg))

    def fail(self, msg: str) -> None:
        self.items.append(("FAIL", msg))

    def summary(self) -> int:
        fails = sum(1 for k, _ in self.items if k == "FAIL")
        warns = sum(1 for k, _ in self.items if k == "WARN")
        passes = sum(1 for k, _ in self.items if k == "PASS")
        for status, msg in self.items:
            print(f"[{status}] {msg}")
        verdict = "ALL PASS" if fails == 0 else f"FAILED ({fails} failure(s))"
        print(f"\nSummary: {passes} PASS, {warns} WARN, {fails} FAIL -> {verdict}")
        return 0 if fails == 0 else 1


def strip_c_like(code: str, allow_verbatim_at: bool = False, allow_raw_cpp: bool = False) -> str:
    """Strip comments, string literals, and char literals so brace/directive scans stay accurate."""
    out: List[str] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""

        # Line comment
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and code[i] != "\n":
                i += 1
            continue

        # Block comment
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                if code[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
            continue

        # C++ raw string literal: R"delim(...)delim"
        if allow_raw_cpp and ch == "R" and nxt == '"':
            j = i + 2
            while j < n and code[j] != "(":
                j += 1
            delim = code[i + 2 : j]
            end_marker = ")" + delim + '"'
            end_idx = code.find(end_marker, j + 1)
            if end_idx == -1:
                break
            out.append(" ")
            i = end_idx + len(end_marker)
            continue

        # C# verbatim string literal: @"..." or $@"..." / @$"..."
        if allow_verbatim_at and ((ch == "@" and nxt == '"') or (ch in ("$", "@") and nxt in ("$", "@") and i + 2 < n and code[i + 2] == '"')):
            if ch == "@" and nxt == '"':
                i += 2
            else:
                i += 3
            while i < n:
                if code[i] == '"':
                    if i + 1 < n and code[i + 1] == '"':
                        i += 2
                        continue
                    i += 1
                    break
                if code[i] == "\n":
                    out.append("\n")
                i += 1
            out.append(" ")
            continue

        # Normal string or char literal
        if ch in ('"', "'"):
            quote = ch
            i += 1
            while i < n:
                if code[i] == "\\":
                    i += 2
                    continue
                if code[i] == quote:
                    i += 1
                    break
                if code[i] == "\n":
                    out.append("\n")
                i += 1
            out.append(" ")
            continue

        out.append(ch)
        i += 1
    return "".join(out)


def strip_comments_only(code: str) -> str:
    """Strip C/C++ line and block comments while preserving string literals (for #include checks)."""
    out: List[str] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and code[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                if code[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
            continue
        if ch in ('"', "'"):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                if code[i] == "\\" and i + 1 < n:
                    out.append(code[i : i + 2])
                    i += 2
                    continue
                out.append(code[i])
                if code[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def check_balanced_braces(path: Path, report: Report, allow_verbatim_at: bool = False, allow_raw_cpp: bool = False) -> None:
    raw = path.read_text(encoding="utf-8", errors="replace")
    cleaned = strip_c_like(raw, allow_verbatim_at=allow_verbatim_at, allow_raw_cpp=allow_raw_cpp)
    depth = 0
    for ch in cleaned:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                report.fail(f"Unmatched '}}' in {path}")
                return
    if depth != 0:
        report.fail(f"Unbalanced braces (depth={depth}) in {path}")
    else:
        report.ok(f"Balanced braces: {path.name}")


def validate_browser(root: Path, report: Report) -> None:
    index = root / "index.html"
    if not index.is_file():
        report.fail(f"Missing index.html at {index}")
        return
    report.ok("index.html exists")
    html = index.read_text(encoding="utf-8", errors="replace")

    # Validate package/tsconfig JSON if present
    for cfg in ("package.json", "tsconfig.json"):
        cfg_path = root / cfg
        if cfg_path.is_file():
            try:
                json.loads(cfg_path.read_text(encoding="utf-8"))
                report.ok(f"Valid JSON: {cfg}")
            except json.JSONDecodeError as exc:
                report.fail(f"Invalid JSON in {cfg}: {exc}")

    # Verify local relative src/href links exist
    for attr, ref in re.findall(r'\b(src|href)=["\']([^"\']+)["\']', html, flags=re.IGNORECASE):
        if ref.startswith(("http://", "https://", "//", "data:", "#", "/@vite", "mailto:")):
            continue
        ref_clean = ref.split("?", 1)[0].split("#", 1)[0]
        target = (root / ref_clean.lstrip("./")).resolve()
        if not target.exists():
            report.fail(f"Broken local {attr}='{ref}' in index.html")
        else:
            report.ok(f"Local asset exists: {ref}")

    # Syntax-check inline scripts using node --check
    node_bin = shutil.which("node")
    script_tags = re.findall(r"<script([^>]*)>([\s\S]*?)</script>", html, flags=re.IGNORECASE)
    inline_scripts = [(attrs, body) for attrs, body in script_tags if body.strip()]
    if node_bin and inline_scripts:
        for idx, (attrs, body) in enumerate(inline_scripts, start=1):
            is_module = bool(re.search(r'type\s*=\s*["\']module["\']', attrs, re.I)) or bool(
                re.search(r"^\s*(import|export)\s", body, re.M)
            )
            suffix = ".mjs" if is_module else ".js"
            with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8") as tmp:
                tmp.write(body)
                tmp_path = Path(tmp.name)
            try:
                proc = subprocess.run([node_bin, "--check", str(tmp_path)], capture_output=True, text=True)
                if proc.returncode == 0:
                    report.ok(f"Inline <script> #{idx} JS syntax OK")
                else:
                    detail = (proc.stderr or proc.stdout).strip().splitlines()[:3]
                    report.fail(f"Inline <script> #{idx} JS syntax error: {' | '.join(detail)}")
            finally:
                tmp_path.unlink(missing_ok=True)
    elif not node_bin and inline_scripts:
        report.warn("node not found on PATH; skipped inline JS syntax check")

    # Syntax-check standalone .js/.mjs files if any
    if node_bin:
        for js_file in sorted(root.rglob("*")):
            if "node_modules" in js_file.parts or "dist" in js_file.parts:
                continue
            if js_file.suffix in (".js", ".mjs") and js_file.is_file():
                proc = subprocess.run([node_bin, "--check", str(js_file)], capture_output=True, text=True)
                if proc.returncode == 0:
                    report.ok(f"JS syntax OK: {js_file.relative_to(root)}")
                else:
                    report.fail(f"JS syntax error in {js_file.relative_to(root)}: {proc.stderr.strip()}")

    # Optional tsc check for modular TS projects when node_modules/.bin/tsc exists
    tsc_bin = root / "node_modules" / ".bin" / "tsc"
    if tsc_bin.exists():
        proc = subprocess.run([str(tsc_bin), "--noEmit"], cwd=root, capture_output=True, text=True)
        if proc.returncode == 0:
            report.ok("TypeScript typecheck passed (tsc --noEmit)")
        else:
            report.fail(f"TypeScript errors:\n{proc.stdout.strip() or proc.stderr.strip()}")

    # Gather combined source text for core game-loop invariants
    chunks = [html]
    for src_file in sorted(root.rglob("*")):
        if "node_modules" in src_file.parts or "dist" in src_file.parts:
            continue
        if src_file.suffix in (".ts", ".js", ".mjs") and src_file.is_file():
            chunks.append(src_file.read_text(encoding="utf-8", errors="replace"))
    combined = "\n".join(chunks)

    if "requestAnimationFrame" in combined:
        report.ok("Found requestAnimationFrame game loop")
    else:
        report.warn("No requestAnimationFrame found in browser project")

    if re.search(r"Math\.min\s*\([^\n;]{0,80}0\.0[0-9]|FIXED_DT|fixedDt", combined):
        report.ok("Found clamped dt / fixed-timestep handling")
    else:
        report.warn("No clamped delta time / fixed timestep detected")

    if re.search(r"resetGame|restartGame|restart|KeyR", combined, flags=re.IGNORECASE):
        report.ok("Found restart/reset handling")
    else:
        report.warn("No restart/reset handler detected")

    if "AudioContext" in combined:
        if ".resume(" in combined:
            report.ok("Web Audio AudioContext.resume() present")
        else:
            report.fail("AudioContext used without .resume() user-gesture unlock")


def validate_godot(root: Path, report: Report) -> None:
    proj = root / "project.godot"
    if not proj.is_file():
        report.fail("Missing project.godot")
        return
    txt = proj.read_text(encoding="utf-8", errors="replace")

    if re.search(r"^\s*config_version\s*=\s*5\s*$", txt, flags=re.M):
        report.ok("project.godot uses config_version=5 (Godot 4)")
    else:
        report.fail("project.godot missing config_version=5")

    scene_match = re.search(r'^\s*run/main_scene\s*=\s*"res://([^"]+)"', txt, flags=re.M)
    if scene_match:
        main_scene = root / scene_match.group(1)
        if main_scene.is_file():
            report.ok(f"Main scene exists: res://{scene_match.group(1)}")
        else:
            report.fail(f"run/main_scene points to missing file: res://{scene_match.group(1)}")
    else:
        report.fail("project.godot missing run/main_scene")

    # Parse [input] actions
    declared_actions = set()
    in_input = False
    for line in txt.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_input = stripped == "[input]"
            continue
        if in_input:
            m = re.match(r"^([A-Za-z0-9_]+)\s*=", stripped)
            if m:
                declared_actions.add(m.group(1))
    report.ok(f"Parsed {len(declared_actions)} [input] actions from project.godot")

    # Validate .tscn files
    for tscn in sorted(root.rglob("*.tscn")):
        stxt = tscn.read_text(encoding="utf-8", errors="replace")
        if re.search(r"\[gd_scene[^\]]*format=3", stxt):
            report.ok(f"Godot 4 format=3 scene: {tscn.relative_to(root)}")
        else:
            report.fail(f"Scene is not format=3: {tscn.relative_to(root)}")

        ext_ids = set()
        for m in re.finditer(r'\[ext_resource\b([^\]]*)\]', stxt):
            attrs = m.group(1)
            path_m = re.search(r'path="res://([^"]+)"', attrs)
            id_m = re.search(r'id="([^"]+)"', attrs)
            if id_m:
                ext_ids.add(id_m.group(1))
            if path_m:
                target = root / path_m.group(1)
                if target.is_file():
                    report.ok(f"ext_resource exists: res://{path_m.group(1)}")
                else:
                    report.fail(f"Missing ext_resource in {tscn.name}: res://{path_m.group(1)}")

        sub_ids = set(re.findall(r'\[sub_resource\b[^\]]*id="([^"]+)"', stxt))
        for ref in re.findall(r'ExtResource\(\s*"([^"]+)"\s*\)', stxt):
            if ref not in ext_ids:
                report.fail(f"Undefined ExtResource(\"{ref}\") in {tscn.relative_to(root)}")
        for ref in re.findall(r'SubResource\(\s*"([^"]+)"\s*\)', stxt):
            if ref not in sub_ids:
                report.fail(f"Undefined SubResource(\"{ref}\") in {tscn.relative_to(root)}")

    # Validate .gd files for banned Godot 3 APIs and missing input actions
    banned = [
        (r"\bKinematicBody2D\b", "KinematicBody2D (use CharacterBody2D)"),
        (r"\bKinematicBody3D\b", "KinematicBody3D (use CharacterBody3D)"),
        (r"\bSpatial\b", "Spatial (use Node3D)"),
        (r"\byield\s*\(", "yield(...) (use await)"),
        (r"^\s*export\s+var\b", "export var (use @export var)"),
        (r"^\s*onready\s+var\b", "onready var (use @onready var)"),
        (r"\.instance\s*\(", ".instance() (use .instantiate())"),
    ]
    for gd in sorted(root.rglob("*.gd")):
        gtxt = gd.read_text(encoding="utf-8", errors="replace")
        # Remove comment lines before scanning
        clean_lines = [ln for ln in gtxt.splitlines() if not ln.lstrip().startswith("#")]
        clean_gd = "\n".join(clean_lines)
        gd_ok = True
        for pattern, desc in banned:
            if re.search(pattern, clean_gd, flags=re.M):
                report.fail(f"Banned Godot 3 API in {gd.relative_to(root)}: {desc}")
                gd_ok = False
        if gd_ok:
            report.ok(f"Godot 4 GDScript checks passed: {gd.relative_to(root)}")

        for action in re.findall(r'Input\.is_action(?:_pressed|_just_pressed|_just_released)?\(\s*"([^"]+)"', clean_gd):
            if not action.startswith("ui_") and action not in declared_actions:
                report.fail(f"Undeclared input action '{action}' in {gd.relative_to(root)}")

    godot_bin = shutil.which("godot") or shutil.which("godot4")
    if godot_bin:
        proc = subprocess.run(
            [godot_bin, "--headless", "--path", str(root), "--quit-after", "3"],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            report.ok(f"Godot headless smoke check passed ({godot_bin})")
        else:
            report.fail(f"Godot headless check failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    else:
        report.warn("godot CLI not installed locally; ran static validation only")


def validate_unity(root: Path, report: Report) -> None:
    assets_dir = root / "Assets"
    if not assets_dir.is_dir():
        report.fail("Missing Assets/ directory")
        return
    report.ok("Assets/ directory exists")

    manifest = root / "Packages" / "manifest.json"
    if manifest.is_file():
        try:
            json.loads(manifest.read_text(encoding="utf-8"))
            report.ok("Valid JSON: Packages/manifest.json")
        except json.JSONDecodeError as exc:
            report.fail(f"Invalid Packages/manifest.json: {exc}")
    else:
        report.fail("Missing Packages/manifest.json")

    proj_ver = root / "ProjectSettings" / "ProjectVersion.txt"
    if proj_ver.is_file():
        report.ok("ProjectSettings/ProjectVersion.txt exists")
    else:
        report.fail("Missing ProjectSettings/ProjectVersion.txt")

    has_entry = any(root.rglob("*.unity"))
    resources_dir = assets_dir / "Resources"
    cs_files = sorted(assets_dir.rglob("*.cs"))
    if not cs_files:
        report.fail("No .cs scripts found under Assets/")
        return

    for cs in cs_files:
        check_balanced_braces(cs, report, allow_verbatim_at=True)
        raw = cs.read_text(encoding="utf-8", errors="replace")
        cleaned = strip_c_like(raw, allow_verbatim_at=True)

        if "RuntimeInitializeOnLoadMethod" in cleaned or "EditorSceneManager" in cleaned:
            has_entry = True

        # Check MonoBehaviour / ScriptableObject / EditorWindow class name matches filename
        for cls_name in re.findall(
            r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?:[^{]*\b(?:MonoBehaviour|ScriptableObject|EditorWindow)\b)",
            cleaned,
        ):
            if cls_name != cs.stem:
                report.fail(f"Unity class '{cls_name}' does not match filename '{cs.name}'")
            else:
                report.ok(f"Unity class matches filename: {cs.name}")

        # Check literal Resources.Load paths (warn if optional fallback asset is absent)
        for res_path in re.findall(r'Resources\.Load(?:<[^>]+>)?\(\s*"([^"]+)"\s*\)', raw):
            matches = list(resources_dir.glob(f"{res_path}.*")) if resources_dir.is_dir() else []
            if matches:
                report.ok(f"Resources asset exists: {res_path}")
            else:
                report.warn(f"Resources asset '{res_path}' not yet generated in Assets/Resources/ (ensure procedural fallback)")

    if has_entry:
        report.ok("Runnable entry point found (.unity scene, RuntimeInitializeOnLoadMethod, or EditorSceneManager)")
    else:
        report.fail("No runnable Unity entry point found (missing scene and bootstrap)")


def validate_unreal(root: Path, report: Report) -> None:
    uprojects = sorted(root.glob("*.uproject"))
    if len(uprojects) != 1:
        report.fail(f"Expected exactly 1 .uproject file, found {len(uprojects)}")
        return
    uproj_path = uprojects[0]
    try:
        uproj = json.loads(uproj_path.read_text(encoding="utf-8"))
        report.ok(f"Valid JSON: {uproj_path.name}")
    except json.JSONDecodeError as exc:
        report.fail(f"Invalid .uproject JSON: {exc}")
        return

    engine_assoc = uproj.get("EngineAssociation")
    if engine_assoc:
        report.ok(f"EngineAssociation = {engine_assoc}")
    else:
        report.fail(".uproject missing EngineAssociation")

    modules = uproj.get("Modules") or []
    if not modules:
        report.fail(".uproject has no Modules declared")
        return

    primary_mod = modules[0].get("Name", "")
    if not primary_mod:
        report.fail(".uproject first module missing Name")
        return

    required = [
        root / "Source" / f"{primary_mod}.Target.cs",
        root / "Source" / f"{primary_mod}Editor.Target.cs",
        root / "Source" / primary_mod / f"{primary_mod}.Build.cs",
        root / "Config" / "DefaultEngine.ini",
        root / "Config" / "DefaultGame.ini",
    ]
    for req in required:
        if req.is_file():
            report.ok(f"Required file exists: {req.relative_to(root)}")
        else:
            report.fail(f"Missing required Unreal file: {req.relative_to(root)}")

    src_dir = root / "Source"
    if not src_dir.is_dir():
        report.fail("Missing Source/ directory")
        return

    for cs_file in sorted(src_dir.rglob("*.cs")):
        check_balanced_braces(cs_file, report, allow_verbatim_at=True)

    has_primary_macro = False
    for cpp in sorted(src_dir.rglob("*.cpp")):
        check_balanced_braces(cpp, report, allow_raw_cpp=True)
        raw = cpp.read_text(encoding="utf-8", errors="replace")
        if "IMPLEMENT_PRIMARY_GAME_MODULE" in strip_c_like(raw, allow_raw_cpp=True):
            has_primary_macro = True

    if has_primary_macro:
        report.ok("IMPLEMENT_PRIMARY_GAME_MODULE present")
    else:
        report.fail("Missing IMPLEMENT_PRIMARY_GAME_MODULE in Source/**/*.cpp")

    for hdr in sorted(src_dir.rglob("*.h")):
        check_balanced_braces(hdr, report, allow_raw_cpp=True)
        raw = hdr.read_text(encoding="utf-8", errors="replace")
        cleaned = strip_c_like(raw, allow_raw_cpp=True)
        has_uclass_or_struct = bool(re.search(r"\b(UCLASS|USTRUCT)\s*\(", cleaned))
        has_uenum = bool(re.search(r"\bUENUM\s*\(", cleaned))
        if not (has_uclass_or_struct or has_uenum):
            continue

        no_comments = strip_comments_only(raw)
        includes = re.findall(r'^\s*#\s*include\s+["<]([^">]+)[">]', no_comments, flags=re.M)
        expected_gen = f"{hdr.stem}.generated.h"
        if expected_gen not in includes:
            report.fail(f"UHT header {hdr.relative_to(root)} missing #include \"{expected_gen}\"")
        elif includes[-1] != expected_gen:
            report.fail(
                f"UHT violation in {hdr.relative_to(root)}: \"{expected_gen}\" MUST be the last #include (found \"{includes[-1]}\")"
            )
        else:
            report.ok(f"UHT include order valid: {hdr.name}")

        if has_uclass_or_struct:
            if re.search(r"\bGENERATED_(?:BODY|UCLASS_BODY|USTRUCT_BODY)\s*\(", cleaned):
                report.ok(f"GENERATED_BODY present: {hdr.name}")
            else:
                report.fail(f"UHT violation in {hdr.relative_to(root)}: missing GENERATED_BODY()")

    ubt_bin = shutil.which("UnrealBuildTool") or shutil.which("Build.sh")
    if ubt_bin:
        report.ok(f"UnrealBuildTool detected at {ubt_bin} (run editor target build when ready)")
    else:
        report.warn("UnrealBuildTool not installed locally; ran static UHT/project validation only")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a game project built with game-maker.")
    parser.add_argument(
        "--engine",
        required=True,
        choices=["browser", "browser-2d", "browser-3d", "godot", "unity", "unreal"],
        help="Target engine to validate.",
    )
    parser.add_argument("--path", required=True, help="Project directory path.")
    args = parser.parse_args()

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"[FAIL] Directory does not exist: {root}")
        return 1

    report = Report()
    if args.engine in ("browser", "browser-2d", "browser-3d"):
        validate_browser(root, report)
    elif args.engine == "godot":
        validate_godot(root, report)
    elif args.engine == "unity":
        validate_unity(root, report)
    elif args.engine == "unreal":
        validate_unreal(root, report)

    return report.summary()


if __name__ == "__main__":
    sys.exit(main())
