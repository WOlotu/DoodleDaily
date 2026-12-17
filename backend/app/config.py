import os
from pathlib import Path

# Where uploaded images are stored. Tests point this at a temporary folder.
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
THUMBNAIL_WIDTH = 400
