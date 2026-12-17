"""Checking, saving and thumbnailing uploaded images."""

import io
import uuid
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from . import config

ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}

# Refuse absurdly large images (e.g. a tiny file that decodes to 50,000 x 50,000 pixels).
Image.MAX_IMAGE_PIXELS = 40_000_000


class InvalidImageError(ValueError):
    pass


@dataclass
class SavedImage:
    image_name: str
    thumbnail_name: str


def open_image(data: bytes) -> Image.Image:
    """Return a Pillow image, or raise InvalidImageError if the bytes aren't a supported image.

    We open the file with Pillow instead of trusting its extension or content type,
    because both are chosen by whoever uploads it.
    """
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise InvalidImageError("Image is too large (max 10 MB)")
    try:
        Image.open(io.BytesIO(data)).verify()  # checks the file structure
        image = Image.open(io.BytesIO(data))  # verify() leaves the image unusable, so reopen
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise InvalidImageError("File is not a valid image")
    if image.format not in ALLOWED_FORMATS:
        raise InvalidImageError("Image must be PNG, JPEG or WebP")
    # Phone photos are often stored sideways with a rotation tag. Apply it.
    return ImageOps.exif_transpose(image)


def save_image(image: Image.Image) -> SavedImage:
    """Save the full image and a thumbnail as WebP files with random names."""
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stem = uuid.uuid4().hex  # random, so users can't guess or overwrite each other's files
    image_name, thumbnail_name = f"{stem}.webp", f"{stem}_thumb.webp"

    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA" if "transparency" in image.info else "RGB")

    image.save(config.UPLOAD_DIR / image_name, "WEBP", quality=90)

    thumb = image.copy()
    thumb.thumbnail((config.THUMBNAIL_WIDTH, config.THUMBNAIL_WIDTH * 4))  # keeps the aspect ratio
    thumb.save(config.UPLOAD_DIR / thumbnail_name, "WEBP", quality=80)

    return SavedImage(image_name, thumbnail_name)


def delete_files(*names: str) -> None:
    for name in names:
        Path(config.UPLOAD_DIR / name).unlink(missing_ok=True)
