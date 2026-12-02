"""Package a standalone static installer from the current ESP-IDF build."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

from firmware_images import read_build

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[1] / "build"
SITE = BUILD / "web-flasher"
TOOLS_VERSION = "10.5.2"
TOOLS_SHA512 = "i5qsHv1bnrb/9gmKEN7qIaDTMOMy6OctrgFVXStrU2s79erY2Z7IKydveNk0eDhQTarfwyR4eXspOUIF6kYawg=="


def install_web_tools():
    url = f"https://registry.npmjs.org/esp-web-tools/-/esp-web-tools-{TOOLS_VERSION}.tgz"
    with urlopen(url, timeout=60) as response:
        archive = response.read()
    if hashlib.sha512(archive).digest() != base64.b64decode(TOOLS_SHA512):
        raise ValueError("ESP Web Tools package checksum mismatch")
    vendor = SITE / "vendor"
    vendor.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as package:
        for member in package.getmembers():
            path = Path(member.name)
            if member.isfile() and (path.parent == Path("package/dist/web")
                                    or member.name == "package/LICENSE"):
                (vendor / path.name).write_bytes(package.extractfile(member).read())


def package():
    version, _, images = read_build(BUILD)
    install_web_tools()
    directory = SITE / "firmware"
    directory.mkdir(exist_ok=True)
    parts = []
    for offset, source in images:
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()[:16]
        asset = directory / f"{source.stem}-{digest}.bin"
        asset.write_bytes(data)
        parts.append({"path": asset.relative_to(SITE).as_posix(), "offset": int(offset, 0)})
    manifest = {"name": "HEX-Bridge", "version": version, "new_install_prompt_erase": True,
                "builds": [{"chipFamily": "ESP32", "parts": parts}]}
    payload = json.dumps(manifest, indent=2)
    name = f"manifest-{hashlib.sha256(payload.encode()).hexdigest()[:16]}.json"
    (SITE / name).write_text(payload, "utf-8")
    template = (HERE / "web/index.html").read_text("utf-8")
    (SITE / "index.html").write_text(template.replace("@VERSION@", version)
                                     .replace("@MANIFEST@", name), "utf-8")
    print(SITE)


if __name__ == "__main__":
    package()
