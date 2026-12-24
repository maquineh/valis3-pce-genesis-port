"""Stream just the compiler inputs into a disposable offline build container."""
import argparse
from pathlib import Path
import subprocess
import tarfile
import tempfile


def build(sgdk, image):
    root = Path(__file__).resolve().parents[1]
    out = root / "build/sgdk_cd"
    out.mkdir(parents=True, exist_ok=True)
    # Sending one archive avoids a Windows VM filesystem round trip per header,
    # and snapshots the inputs used to validate and then assemble each scene.
    with tempfile.TemporaryFile() as stream:
        with tarfile.open(fileobj=stream, mode="w") as archive:
            for path in ("game/src", "game/sgdk.mk", "build/sgdk_scenes",
                         "build/extracted/retail_audio/manifest.json",
                         "tools/sgdk_scene_modules.py", "tools/verify_sgdk_iso.py",
                         "tools/build_sgdk_cd.sh"):
                archive.add(root / path, arcname="repo/" + path)
            archive.add(sgdk / "inc", arcname="opt/sgdk/inc")
            for name in ("src/dma.c", "src/vdp.c"):
                archive.add(sgdk / name, arcname="opt/sgdk/" + name)
            for header in (sgdk / "res").glob("*.h"):
                archive.add(header, arcname="opt/sgdk/res/" + header.name)
        stream.seek(0)
        subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--mount",
                        f"type=bind,source={out},target=/out", image, "sh", "-ec",
                        "tar -xf - -C / && sh /repo/tools/build_sgdk_cd.sh"],
                       stdin=stream, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sgdk", type=Path)
    parser.add_argument("image")
    args = parser.parse_args()
    build(args.sgdk, args.image)
