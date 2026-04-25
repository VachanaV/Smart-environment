"""Hash utilities for duplicate and near-duplicate image detection."""
import hashlib
from PIL import Image

try:
    import imagehash
except ImportError:  # App should still run without optional package.
    imagehash = None


def sha256_hash(file_path: str) -> str:
    """Strict fingerprint: only exact same file content gives same hash."""
    digest = hashlib.sha256()
    with open(file_path, "rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def perceptual_hash(file_path: str) -> str:
    """
    Smart visual fingerprint: similar images have similar hash values.
    Falls back to SHA prefix if imagehash is not installed.
    """
    if imagehash is None:
        return sha256_hash(file_path)[:16]

    with Image.open(file_path) as img:
        return str(imagehash.phash(img))


def phash_distance(hash_a: str | None, hash_b: str | None) -> int | None:
    """Lower distance means images are more visually similar."""
    if not hash_a or not hash_b or imagehash is None:
        return None
    try:
        return imagehash.hex_to_hash(hash_a) - imagehash.hex_to_hash(hash_b)
    except Exception:
        return None
