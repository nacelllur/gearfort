#!/usr/bin/env python3
"""Fill ForgeGradle's local vanilla asset cache from an existing MC 1.20.1 install."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys

DEFAULT_SOURCE = Path(r"D:/opencode gtoecore/dist/GTOE-Playable-20261220/.minecraft/assets")
DEFAULT_CACHE = Path(r"C:/Users/23737/.gradle/caches/forge_gradle/assets")
DEFAULT_VERSION_META = Path(r"D:/opencode gtoecore/pr-worktrees/gearfort/modules/gearfort/build/downloadMCMeta/version.json")
INDEX_ID = "5"
EXPECTED_INDEX_SHA1 = "1b84e29fcc834e7046ac40d26402621701a21c62"


def sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-assets", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--cache-assets", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--version-meta", type=Path, default=DEFAULT_VERSION_META)
    parser.add_argument(
        "--client-jar",
        type=Path,
        default=Path(r"C:/Users/23737/.gradle/caches/forge_gradle/minecraft_repo/versions/1.20.1/client.jar"),
    )
    args = parser.parse_args()
    source = args.source_assets
    cache = args.cache_assets
    index_source = source / "indexes" / f"{INDEX_ID}.json"
    if not index_source.is_file():
        print(f"missing Minecraft asset index: {index_source}", file=sys.stderr)
        return 1

    expected_sha1 = EXPECTED_INDEX_SHA1
    if args.version_meta.is_file():
        version = json.loads(args.version_meta.read_text(encoding="utf-8-sig"))
        expected_sha1 = version.get("assetIndex", {}).get("sha1", expected_sha1)
    cache_index = cache / "indexes" / f"{INDEX_ID}.json"
    if cache_index.is_file() and sha1(cache_index) == expected_sha1:
        index_path = cache_index
    else:
        index_path = index_source
    index = json.loads(index_path.read_text(encoding="utf-8"))
    (cache / "indexes").mkdir(parents=True, exist_ok=True)
    index_dest = cache / "indexes" / f"{INDEX_ID}.json"
    if not index_dest.exists() or sha1(index_dest) != expected_sha1:
        shutil.copy2(index_path, index_dest)

    copied = 0
    missing = []
    jar_objects = {}
    if args.client_jar.is_file():
        import zipfile
        with zipfile.ZipFile(args.client_jar) as z:
            for name in z.namelist():
                if not name.startswith("assets/"):
                    continue
                digest = hashlib.sha1(z.read(name)).hexdigest()
                jar_objects[digest] = name

    for logical_name, asset in index["objects"].items():
        digest = asset["hash"]
        source_object = source / "objects" / digest[:2] / digest
        cache_object = cache / "objects" / digest[:2] / digest
        if not source_object.is_file() or sha1(source_object) != digest:
            jar_name = jar_objects.get(digest)
            if jar_name is None or not args.client_jar.is_file():
                # Mojang's translated language assets are fetched on demand and
                # are not present in the official client jar. The profile works
                # without them; keep the required object cache offline-complete.
                if not logical_name.startswith("minecraft/lang/"):
                    missing.append(logical_name)
                continue
            with zipfile.ZipFile(args.client_jar) as z:
                payload = z.read(jar_name)
            if hashlib.sha1(payload).hexdigest() != digest:
                missing.append(logical_name)
                continue
            cache_object.parent.mkdir(parents=True, exist_ok=True)
            cache_object.write_bytes(payload)
            copied += 1
            continue
        if not cache_object.is_file() or sha1(cache_object) != digest:
            cache_object.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_object, cache_object)
            copied += 1

    if missing:
        print("missing or corrupt vanilla assets:", *missing, sep="\n  ", file=sys.stderr)
        return 1
    print(f"vanilla assets ready: index={INDEX_ID} verified={len(index['objects'])} copied={copied} cache={cache}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
