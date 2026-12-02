"""Read the ESP-IDF programming layout shared by both USB installers."""
import json
from pathlib import Path
import re


def read_build(build: Path):
    build = build.resolve()
    project = json.loads((build / "project_description.json").read_text("utf-8"))
    flash = json.loads((build / "flasher_args.json").read_text("utf-8"))
    version = project["project_version"]
    if (project["project_name"] != "hex-bridge" or project["target"] != "esp32"
            or flash["extra_esptool_args"]["chip"] != "esp32"
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", version)):
        raise ValueError("Unexpected project, chip or version")

    # Review layout changes before either installer writes additional partitions.
    roles = [flash[k] for k in ("bootloader", "partition-table", "app")]
    if (flash["flash_files"] != {r["offset"]: r["file"] for r in roles}
            or any(str(r["encrypted"]).lower() != "false" for r in roles)):
        raise ValueError("Unsupported flash layout or encryption")
    images = []
    for role in roles:
        source = (build / role["file"]).resolve()
        source.relative_to(build)
        if not source.stat().st_size:
            raise ValueError(f"Empty image: {source}")
        images.append((role["offset"], source))
    return version, flash["write_flash_args"], images
