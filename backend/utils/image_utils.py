"""Image preprocessing utilities for low-cost AI inference."""
from pathlib import Path
from PIL import Image, ImageOps


def compress_image(input_path: str, max_size=(640, 640), quality: int = 70) -> str:
    """
    Compress and normalize the uploaded image in-place.

    Why 640x640?
    - YOLO small models work well at this size.
    - It reduces CPU/GPU time, memory usage, and storage cost.
    """
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {input_path}")

    with Image.open(path) as img:
        # Fix rotated phone-camera images using EXIF orientation.
        img = ImageOps.exif_transpose(img)

        # JPEG cannot store alpha channel, so convert safely.
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        elif img.mode == "L":
            img = img.convert("RGB")

        # Keep aspect ratio while limiting large images.
        img.thumbnail(max_size)

        output_path = path.with_suffix(".jpg")
        img.save(output_path, "JPEG", quality=quality, optimize=True)

    # If original was png/webp/etc, remove it after creating normalized jpg.
    if output_path != path:
        try:
            path.unlink()
        except OSError:
            pass

    return str(output_path)
