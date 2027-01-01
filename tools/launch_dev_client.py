#!/usr/bin/env python3
"""Launch an isolated client with copied vanilla/Forge libraries and Gearfort allowlisted mods only."""
import gzip
import json
import os
import struct
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
config = json.loads((root / "dev-pack.json").read_text(encoding="utf-8"))
dist = Path(config["source_dist"])
version_name = config.get("version_name", "GTOE")
world = config.get("world", "GearfortDev")
java = Path(config.get("java", "D:/jdk-17.0.20/bin/java.exe"))
lib = dist / "libraries"
v = dist / "versions" / version_name
meta = json.loads((v / f"{version_name}.json").read_text("utf-8-sig"))


def text(value: str) -> bytes:
    raw = value.encode("utf-8")
    return struct.pack(">H", len(raw)) + raw


def tag(value):
    if isinstance(value, dict):
        return 10, b"".join(bytes([k]) + text(n) + b for n, y in value.items() for k, b in [tag(y)]) + b"\0"
    if isinstance(value, str):
        return 8, text(value)
    if isinstance(value, list):
        return 9, struct.pack(">Bi", 8, len(value)) + b"".join(map(text, value))
    if isinstance(value, bool):
        return 1, bytes([value])
    if isinstance(value, tuple):
        return 4, struct.pack(">q", value[0])
    return 3, struct.pack(">i", value)


def create_world():
    folder = Path("saves") / world
    if (folder / "level.dat").is_file():
        return
    dims = {}
    for dim, preset in [("overworld", "overworld"), ("the_nether", "nether"), ("the_end", "end")]:
        source = {"type": "minecraft:the_end"} if preset == "end" else {"type": "minecraft:multi_noise", "preset": "minecraft:" + preset}
        dims["minecraft:" + dim] = {"type": "minecraft:" + dim, "generator": {"type": "minecraft:noise", "settings": "minecraft:" + preset, "biome_source": source}}
    data = dict(
        LevelName=world,
        DataVersion=3465,
        version=19133,
        GameType=1,
        allowCommands=True,
        initialized=False,
        confirmedExperimentalSettings=True,
        Version=dict(Name="1.20.1", Id=3465, Snapshot=False, Series="main"),
        DataPacks=dict(Enabled=["vanilla"], Disabled=[]),
        enabled_features=["minecraft:vanilla"],
        WorldGenSettings=dict(seed=(20261221,), generate_features=True, bonus_chest=False, dimensions=dims),
    )
    folder.mkdir(parents=True, exist_ok=False)
    with gzip.open(folder / "level.dat", "xb") as f:
        f.write(b"\x0a\0\0" + tag({"Data": data})[1])


cp = []
for item in meta["libraries"]:
    allowed = "rules" not in item
    for rule in item.get("rules", []):
        if rule.get("os", {}).get("name", "windows") == "windows":
            allowed = rule["action"] == "allow"
    if allowed and not item["name"].endswith(("windows-arm64", "windows-x86")):
        cp.append(lib / item["downloads"]["artifact"]["path"])
cp.append(v / f"{version_name}.jar")
for path in [java, dist / "assets" / "indexes" / "5.json", *cp]:
    if not path.is_file():
        raise FileNotFoundError(path)
for dirname in ["natives", "tmp", "home"]:
    Path(dirname).mkdir(exist_ok=True)
Path("offline.hosts").write_text("127.0.0.1 localhost\n", encoding="ascii")
params = dict(
    natives_directory=root / "natives",
    launcher_name="GearfortDev",
    launcher_version="1",
    classpath=";".join(map(str, cp)),
    library_directory=lib,
    classpath_separator=";",
    version_name=version_name,
    primary_jar_name=f"{version_name}.jar",
)
args = [
    "-Xms2G",
    "-Xmx6G",
    "-Djava.io.tmpdir=" + str(root / "tmp"),
    "-Duser.home=" + str(root / "home"),
    "-Djdk.net.hosts.file=" + str(root / "offline.hosts"),
    "-Dfml.disableVersionCheck=true",
]
if "--smoke" in sys.argv:
    args.append("-Dgearfort.smoke=true")
for arg in meta["arguments"]["jvm"]:
    if isinstance(arg, str):
        args.append(arg.replace("${", "{").format(**params))
args += [
    meta["mainClass"],
    "--username",
    "GearfortDev",
    "--uuid",
    "9a3095199176318580680855a9f04c07",
    "--accessToken",
    "0",
    "--userType",
    "legacy",
    "--version",
    version_name,
    "--gameDir",
    str(root),
    "--assetsDir",
    str(dist / "assets"),
    "--assetIndex",
    "5",
    "--width",
    "1280",
    "--height",
    "720",
]
game = meta["arguments"]["game"]
args += game[game.index("--launchTarget"):]
if "--menu" not in sys.argv:
    create_world()
    args += ["--quickPlaySingleplayer", world]
Path("java.args").write_text("".join('"' + a.replace("\\", "/") + '"\n' for a in args), encoding="ascii")

mods = sorted(Path("mods").glob("*.jar"))
gearfort = list(Path("mods").glob("gearfort*.jar"))
gtm = list(Path("mods").glob("gtceu-*.jar"))
print(f"GEARFORT_DEV root={root} classpath={len(cp)} mods={len(mods)} gearfort={len(gearfort)} gtm={len(gtm)}", flush=True)
for mod in mods:
    if mod.name.lower().startswith("gtoe"):
        sys.exit(f"Refusing GTOE content in Gearfort profile: {mod.name}")
if "--check" in sys.argv:
    for jar in mods:
        print(f"  mod {jar.name}")
    sys.exit(0 if len(gearfort) == 1 and len(gtm) == 1 else 1)
if len(gearfort) != 1:
    sys.exit("Expected exactly one mods/gearfort*.jar")
if len(gtm) != 1:
    sys.exit("Expected exactly one mods/gtceu-*.jar")
sys.exit(subprocess.call([str(java), "@java.args"]))
