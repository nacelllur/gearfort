#!/usr/bin/env python3
"""Stage the locked Gearfort dev-pack JARs into the ignored Gradle libs/ directory."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys

MODULE = Path(__file__).resolve().parents[1]
DEFAULT_DIST = Path(r"D:/opencode gtoecore/dist/GTOE-Playable-20261220/.minecraft")
PACK_MANIFEST = MODULE / "pack" / "manifest.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", type=Path, default=DEFAULT_DIST)
    args = parser.parse_args()

    libs = MODULE / "libs"
    libs.mkdir(exist_ok=True)
    copied = 0
    manifest = json.loads(PACK_MANIFEST.read_text(encoding="utf-8"))
    for entry in manifest["mods"]:
        source_name = entry["file"]
        src = args.dist / "mods" / source_name
        if not src.is_file():
            print(f"missing locked dev-pack mod: {src}", file=sys.stderr)
            return 1
        actual = sha256(src)
        expected = entry["sha256"].lower()
        if actual != expected:
            print(f"hash mismatch for {source_name}: expected {expected}, got {actual}", file=sys.stderr)
            return 1
        dst = libs / source_name
        if not dst.exists() or sha256(dst) != sha256(src):
            shutil.copy2(src, dst)
        print(f"lib {dst.name} {dst.stat().st_size} {sha256(dst)}")
        copied += 1
    print(f"bootstrap_libs OK: {copied} jars in {libs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
