"""Package the successful ESP-IDF build. Developer entry point: release.cmd."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from firmware_images import read_build

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[1] / "build"


def package():
    version, args, sources = read_build(BUILD)

    work = HERE / ".pack"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as temp:
        stage = Path(temp)
        payload = stage / "firmware"
        payload.mkdir()
        images = []
        for offset, source in sources:
            data = source.read_bytes()
            (payload / source.name).write_bytes(data)
            images.append(dict(file=source.name, offset=offset,
                               sha256=hashlib.sha256(data).hexdigest()))
        manifest = dict(version=version, args=args, images=images)
        (payload / "manifest.json").write_text(json.dumps(manifest, indent=2), "utf-8")
        name = f"HEX-Bridge-Updater-{version}"
        subprocess.run([sys.executable, "-m", "PyInstaller", "--onefile", "--windowed",
                        "--name", name, "--collect-all", "esptool",
                        "--add-data", f"{payload};firmware", "--specpath", str(stage),
                        "--distpath", str(stage), "--workpath", str(work / "cache"),
                        str(HERE / "updater.py")], check=True)
        exe = stage / (name + ".exe")
        subprocess.run([exe, "--self-test"], cwd=stage, check=True, timeout=120)
        release = HERE / "release"
        release.mkdir(exist_ok=True)
        exe.replace(release / exe.name)
        print(release / exe.name)


if __name__ == "__main__":
    package()
