"""Normalize bounded image assets; never copy arbitrary source files into builds."""
from io import BytesIO
from PIL import Image, UnidentifiedImageError

MAX_IMAGE_BYTES = 4 * 1024 * 1024

def normalize_icon(raw: bytes) -> bytes:
    if len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds 4 MiB")
    try:
        with Image.open(BytesIO(raw), formats=["PNG", "JPEG"]) as source:
            if source.width > 2048 or source.height > 2048 or source.width < 32 or source.height < 32:
                raise ValueError("Use a 32–2048 pixel image")
            source.thumbnail((512, 512), Image.Resampling.LANCZOS)
            image = Image.new("RGBA", (512,512))
            image.paste(source.convert("RGBA"), ((512-source.width)//2, (512-source.height)//2))
            out = BytesIO()
            image.save(out, format="PNG")
            return out.getvalue()
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid PNG or JPEG image") from exc
