#!/usr/bin/env python3
"""Turn a folder of photos into web-ready images for the site.

For each photo it:
  * rotates it upright using the camera's orientation flag,
  * converts it to sRGB so colours look the same in every browser,
  * saves a large copy (long edge <= --max) and a small copy (<= --small),
  * drops every piece of metadata (GPS location, camera serials, etc.),
  * reports the size, orientation, capture date and camera in a manifest.

The originals are never modified.

Usage:
  python3 tools/process_batch.py SOURCE_DIR --slug lisbon-2026 [--max 2400] [--small 1200]

Writes docs/photos/<slug>/<slug>-NN.jpg (+ -sm.jpg) and prints the manifest
as JSON (also saved to docs/photos/<slug>/manifest.json).
"""
import argparse
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageCms, ImageOps, ExifTags

try:  # iPhone HEIC files, if the plugin is installed
    import pillow_heif  # type: ignore

    pillow_heif.register_heif_opener()
except Exception:  # pragma: no cover
    pass

ROOT = Path(__file__).resolve().parent.parent
EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp", ".heic", ".heif"}
SRGB = ImageCms.createProfile("sRGB")
TAGS = {v: k for k, v in ExifTags.TAGS.items()}


def exif_info(img):
    """Capture date and camera, read before the metadata is discarded."""
    taken = camera = None
    try:
        exif = img.getexif()
        sub = exif.get_ifd(0x8769)  # Exif sub-IFD holds DateTimeOriginal
        raw = sub.get(TAGS["DateTimeOriginal"]) or exif.get(TAGS["DateTime"])
        if raw:
            d, t = str(raw).split(" ", 1)
            taken = d.replace(":", "-") + "T" + t
        make = " ".join(str(exif.get(TAGS["Make"]) or "").replace("\x00", " ").split())
        model = " ".join(str(exif.get(TAGS["Model"]) or "").replace("\x00", " ").split())
        if model:
            camera = model if make and model.startswith(make.split()[0]) else f"{make} {model}".strip()
    except Exception:
        pass
    return taken, camera


def to_srgb(img):
    icc = img.info.get("icc_profile")
    if icc:
        try:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            img = ImageCms.profileToProfile(img, src, SRGB, outputMode="RGB")
        except Exception:
            img = img.convert("RGB")
    if img.mode != "RGB":
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (238, 238, 234))
            bg.paste(img, mask=img.split()[-1])
            img = bg
        else:
            img = img.convert("RGB")
    return img


def fit(img, long_edge):
    w, h = img.size
    scale = long_edge / max(w, h)
    if scale >= 1:
        return img
    return img.resize((round(w * scale), round(h * scale)), Image.LANCZOS)


def orientation(w, h):
    r = w / h
    if r > 2.0:
        return "panorama"
    if r > 1.1:
        return "landscape"
    if r < 0.9:
        return "portrait"
    return "square"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--max", type=int, default=2400)
    ap.add_argument("--small", type=int, default=1200)
    ap.add_argument("--quality", type=int, default=84)
    ap.add_argument("--start", type=int, default=1, help="first number in file names")
    ap.add_argument("--keep-order", action="store_true", help="keep file-name order instead of sorting by capture date")
    ap.add_argument("--bw", action="store_true", help="convert colour photos to black and white")
    a = ap.parse_args()

    src = Path(a.source)
    files = [p for p in src.iterdir() if p.suffix.lower() in EXTS and not p.name.startswith(".")]
    if not files:
        sys.exit(f"No photos found in {src}")

    items = []
    for p in files:
        with Image.open(p) as im:
            taken, camera = exif_info(im)
        items.append((taken or "", p.name.lower(), p, taken, camera))
    if not a.keep_order:
        items.sort(key=lambda t: (t[0] == "", t[0], t[1]))
    else:
        items.sort(key=lambda t: t[1])

    out_dir = ROOT / "docs" / "photos" / a.slug
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for n, (_, _, p, taken, camera) in enumerate(items, start=a.start):
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im)
            im = to_srgb(im)
            if a.bw:
                im = ImageOps.grayscale(im).convert("RGB")
            big = fit(im, a.max)
            small = fit(im, a.small)
        name = f"{a.slug}-{n:02d}"
        # Saving without exif= / icc_profile= discards all metadata, GPS included.
        big.save(out_dir / f"{name}.jpg", "JPEG", quality=a.quality, progressive=True, optimize=True)
        if small.size != big.size:
            small.save(out_dir / f"{name}-sm.jpg", "JPEG", quality=a.quality - 2, progressive=True, optimize=True)
        w, h = big.size
        manifest.append({
            "file": f"{a.slug}/{name}",
            "w": w,
            "h": h,
            "orientation": orientation(w, h),
            "taken": taken,
            "camera": camera,
            "source": p.name,
            "caption": "",
            "alt": "",
        })

    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
