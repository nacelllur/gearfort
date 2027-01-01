#!/usr/bin/env python3
"""Assemble an isolated dev client from the Gearfort allowlist and local Forge runtime libraries."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys
import zipfile

MODULE = Path(__file__).resolve().parents[1]
DEFAULT_DIST = Path(r"D:/opencode gtoecore/dist/GTOE-Playable-20261220/.minecraft")
DEFAULT_MOD_JAR = MODULE / "build" / "libs" / "gearfort-1.20.1-0.1.0.jar"
DEFAULT_OUT = MODULE / "build" / "dev-client"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", type=Path, default=DEFAULT_DIST)
    parser.add_argument("--mod-jar", type=Path, default=DEFAULT_MOD_JAR)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    manifest_path = MODULE / "pack" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    dist = args.dist.resolve()
    out = args.out.resolve()
    mod_jar = args.mod_jar.resolve()

    if not (dist / "versions" / "GTOE" / "GTOE.json").is_file():
        print(f"missing local vanilla/Forge runtime libraries profile: {dist / 'versions' / 'GTOE' / 'GTOE.json'}", file=sys.stderr)
        return 1
    if not mod_jar.is_file():
        print(f"missing Gearfort jar: {mod_jar}\nRun the Gradle jar build first.", file=sys.stderr)
        return 1
    if mod_jar.name.lower().startswith("gtoe"):
        print("refusing to include GTOE mod jar in Gearfort dev pack", file=sys.stderr)
        return 1

    if out.exists():
        shutil.rmtree(out)
    (out / "mods").mkdir(parents=True)
    versions = out / "versions" / "Gearfort"
    versions.mkdir(parents=True)
    for name in ["assets", "libraries"]:
        source = dist / name
        target = out / name
        if target.exists(): shutil.rmtree(target)
        shutil.copytree(source, target, copy_function=shutil.copy2)
    source_profile = dist / "versions" / "GTOE"
    shutil.copy2(source_profile / "GTOE.json", versions / "Gearfort.json")
    shutil.copy2(source_profile / "GTOE.jar", versions / "Gearfort.jar")
    with zipfile.ZipFile(versions / "Gearfort.jar") as runtime_jar:
        names = runtime_jar.namelist()
        if any(name.endswith("mods.toml") for name in names) or any(name.startswith("com/gtoecore/") for name in names):
            print("refusing runtime jar with mod metadata or GTOE classes", file=sys.stderr)
            return 1
    for name in ["natives", "tmp", "home", "saves"]:
        (out / name).mkdir(exist_ok=True)

    copied = []
    for entry in manifest["mods"]:
        name = entry["file"]
        if name.lower().startswith("gtoe"):
            print(f"manifest contains forbidden GTOE mod: {name}", file=sys.stderr)
            return 1
        src = dist / "mods" / name
        if not src.is_file():
            print(f"missing required mod: {src}", file=sys.stderr)
            return 1
        actual = sha256(src)
        expected = entry["sha256"].lower()
        if actual != expected:
            print(f"hash mismatch for {name}: expected {expected}, got {actual}", file=sys.stderr)
            return 1
        shutil.copy2(src, out / "mods" / name)
        copied.append(name)

    shutil.copy2(mod_jar, out / "mods" / mod_jar.name)
    copied.append(mod_jar.name)
    shutil.copy2(MODULE / "pack" / "options.txt", out / "options.txt")
    (out / "assets" / "indexes").mkdir(parents=True, exist_ok=True)
    index_cache = Path(r"C:/Users/23737/.gradle/caches/forge_gradle/assets/indexes/5.json")
    if not index_cache.is_file():
        index_cache = dist / "assets" / "indexes" / "5.json"
    shutil.copy2(index_cache, out / "assets" / "indexes" / "5.json")
    (out / "mods" / "README.txt").write_text("Gearfort allowlisted mods only. Do not add GTOE content here.\n", encoding="utf-8")

    for sub in ["config", "defaultconfigs", "resourcepacks", "shaderpacks"]:
        src = MODULE / "pack" / sub
        if src.exists():
            shutil.copytree(src, out / sub, dirs_exist_ok=True)

    config = {
        "schema": "gearfort-dev-client/1",
        "source_dist": out.as_posix(),
        "version_name": "Gearfort",
        "world": "GearfortDev",
        "java": "D:/jdk-17.0.20/bin/java.exe",
        "gearfort_jar": mod_jar.name,
        "mods": copied,
    }
    version_json = versions / "Gearfort.json"
    version_data = json.loads(version_json.read_text(encoding="utf-8-sig"))
    version_data["id"] = "Gearfort"
    version_data["assets"] = "5"
    version_json.write_text(json.dumps(version_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.copy2(MODULE / "tools" / "launch_dev_client.py", out / "launch.py")
    (out / "dev-pack.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"dev client assembled: {out}; host Forge runtime copied without profile mods/config")
    print(f"mods: {len(copied)} ({', '.join(copied)})")
    print(f"gearfort jar sha256: {sha256(mod_jar)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
