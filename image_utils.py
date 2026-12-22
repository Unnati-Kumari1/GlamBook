from pathlib import Path
from uuid import uuid4

import streamlit as st
from PIL import Image, UnidentifiedImageError


# ==================================================
# IMAGE UPLOAD CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"

PARLOUR_DIR = UPLOAD_DIR / "parlours"
SERVICE_DIR = UPLOAD_DIR / "services"

ALLOWED_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

# Default display size for parlour and service photos.
DEFAULT_IMAGE_WIDTH = 240


# ==================================================
# SAVE IMAGE
# ==================================================

def save_image(uploaded_file, category):
    """
    Validate and save an uploaded image.

    category must be either 'parlour' or 'service'.
    Returns (relative_path, message).
    """

    if uploaded_file is None:
        return None, "Please select an image."

    if category not in ("parlour", "service"):
        return None, "Invalid image category."

    if uploaded_file.size > MAX_FILE_SIZE:
        return None, "Image size must be 5 MB or less."

    try:
        uploaded_file.seek(0)

        # Verify that the uploaded content is a real image.
        with Image.open(uploaded_file) as image:
            image_format = image.format
            image.verify()

        if image_format not in ALLOWED_FORMATS:
            return None, "Only JPG, PNG and WEBP images are allowed."

        # Reopen after verify(), then save a normalized image.
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as image:
            image.load()

            folder = PARLOUR_DIR if category == "parlour" else SERVICE_DIR
            folder.mkdir(parents=True, exist_ok=True)

            filename = f"{uuid4().hex}{ALLOWED_FORMATS[image_format]}"
            destination = folder / filename

            # Convert unsupported modes safely for JPEG.
            if image_format == "JPEG" and image.mode not in ("RGB", "L"):
                image = image.convert("RGB")

            image.save(destination, format=image_format)

        relative_path = destination.relative_to(BASE_DIR)
        return str(relative_path), "Image uploaded successfully."

    except (UnidentifiedImageError, OSError, ValueError):
        return None, "The selected file is not a valid image."
    except Exception:
        return None, "Image upload failed. Please try another image."


# ==================================================
# DISPLAY SAVED IMAGE
# ==================================================

def display_image(image_path, caption=None, width=DEFAULT_IMAGE_WIDTH):
    """
    Display a saved image at a controlled width.

    By default, parlour and service photos display at 240 px wide.
    Pass a different width when a specific size is needed.
    Returns False if no valid saved image is available.
    """

    if not image_path:
        return False

    try:
        candidate = (BASE_DIR / image_path).resolve()
        upload_root = UPLOAD_DIR.resolve()

        # Prevent paths outside the uploads folder from being opened.
        if upload_root not in candidate.parents:
            return False

        if not candidate.is_file():
            return False

        st.image(
            str(candidate),
            caption=caption,
            width=width,
        )
        return True

    except (OSError, ValueError):
        return False