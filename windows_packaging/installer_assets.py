"""Generate the original product icon and a version-bound web-installer include."""
import hashlib
from pathlib import Path
import re
from PIL import Image, ImageDraw
from desktop.version import VERSION

ROOT = Path(__file__).resolve().parent
GENERATED = ROOT / "generated"
REPOSITORY = "https://github.com/Maloyroyorko/Files2Software"

def create_icon(target: Path):
    target.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((8, 8, 248, 248), radius=54, fill="#111827")
    draw.rounded_rectangle((37, 52, 181, 162), radius=16, outline="#FFFFFF", width=12)
    draw.line((45, 80, 173, 80), fill="#FFFFFF", width=9)
    draw.rounded_rectangle((126, 103, 219, 224), radius=18, fill="#38BDF8", outline="#111827", width=7)
    draw.rounded_rectangle((141, 119, 204, 199), radius=6, fill="#111827")
    draw.ellipse((168, 205, 177, 214), fill="#111827")
    image.save(target / "Web2Native.ico", sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])

def payload_info(version: str, setup: Path):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?", version):
        raise ValueError("Invalid distribution version")
    expected = f"Web2Native-Studio-{version}-Setup-x64.exe"
    if setup.name != expected or not setup.is_file() or setup.is_symlink() or setup.stat().st_size == 0:
        raise ValueError("Expected the exact nonempty offline installer")
    with setup.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"version":version,"name":expected,"url":f"{REPOSITORY}/releases/download/v{version}/{expected}",
            "sha256":digest,"bytes":setup.stat().st_size}

def write_payload_include(version, setup, target):
    info = payload_info(version, setup)
    target.mkdir(parents=True, exist_ok=True)
    (target/"payload.iss").write_text(
        '#define AppVersion "' + info["version"] + '"\n'
        '#define PayloadName "' + info["name"] + '"\n'
        '#define PayloadURL "' + info["url"] + '"\n'
        '#define PayloadSHA256 "' + info["sha256"] + '"\n',
        encoding="ascii")
    return info

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("icon", "payload"))
    parser.add_argument("setup", nargs="?", type=Path)
    args = parser.parse_args()
    if args.command == "icon":
        create_icon(GENERATED)
    elif args.setup:
        write_payload_include(VERSION, args.setup, GENERATED)
    else:
        parser.error("payload requires offline installer")
