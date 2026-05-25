"""Image processing service for Showcase module.

Handles: upload, WebP conversion, resize, watermark, EXIF rotation.
"""

import os
import uuid
import datetime as dt
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ExifTags

MEDIA_DIR = os.path.join(os.path.dirname(__file__), "media", "equipment")
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "heic"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
MAX_IMAGES_PER_EQUIPMENT = 12
MIN_IMAGES_PER_EQUIPMENT = 3
THUMB_SIZE = (400, 400)
PREVIEW_SIZE = (1024, 1024)
FULL_SIZE = (1920, 1920)
WATERMARK_TEXT = "VERA-Rent.com"


def ensure_media_dir(equip_id: int) -> str:
    """Create media directory for equipment and return path."""
    bucket = str(equip_id % 1000)
    path = os.path.join(MEDIA_DIR, bucket, str(equip_id))
    os.makedirs(path, exist_ok=True)
    return path


def get_file_extension(filename: str) -> str:
    """Extract file extension."""
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def fix_exif_rotation(img: Image.Image) -> Image.Image:
    """Auto-rotate image based on EXIF orientation tag."""
    try:
        exif = img._getexif()
        if exif is None:
            return img
        orientation_key = None
        for key, val in ExifTags.TAGS.items():
            if val == "Orientation":
                orientation_key = key
                break
        if orientation_key is None or orientation_key not in exif:
            return img
        orientation = exif[orientation_key]
        if orientation == 3:
            img = img.rotate(180, expand=True)
        elif orientation == 6:
            img = img.rotate(270, expand=True)
        elif orientation == 8:
            img = img.rotate(90, expand=True)
    except Exception:
        pass
    return img


def add_watermark(img: Image.Image, text: str = WATERMARK_TEXT, equip_id: int = 0) -> Image.Image:
    """Add semi-transparent watermark text to image."""
    watermark = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(watermark)
    
    wm_text = f"{text} | ID:{equip_id}" if equip_id else text
    
    # Use default font with appropriate size
    font_size = max(16, img.size[0] // 40)
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except (OSError, IOError):
        font = ImageFont.load_default()
    
    bbox = draw.textbbox((0, 0), wm_text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    x = img.size[0] - text_width - 20
    y = img.size[1] - text_height - 20
    
    # Semi-transparent white text with shadow
    draw.text((x + 1, y + 1), wm_text, fill=(0, 0, 0, 80), font=font)
    draw.text((x, y), wm_text, fill=(255, 255, 255, 128), font=font)
    
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    
    result = Image.alpha_composite(img, watermark)
    return result.convert("RGB")


def process_and_save_image(
    file_stream,
    equip_id: int,
    image_id: int,
    original_filename: str = "",
) -> dict:
    """Process uploaded image: rotate, resize, convert to WebP, add watermark.
    
    Returns dict with file paths and dimensions.
    """
    media_path = ensure_media_dir(equip_id)
    
    # Open image
    img = Image.open(file_stream)
    img = fix_exif_rotation(img)
    
    # Convert RGBA to RGB for WebP
    if img.mode in ("RGBA", "P"):
        background = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
        img = background
    elif img.mode != "RGB":
        img = img.convert("RGB")
    
    original_width, original_height = img.size
    
    # Save full-size WebP with watermark
    full_img = img.copy()
    full_img.thumbnail(FULL_SIZE, Image.Resampling.LANCZOS)
    full_img = add_watermark(full_img, equip_id=equip_id)
    full_path = os.path.join(media_path, f"{image_id}.webp")
    full_img.save(full_path, "webp", quality=85, method=4)
    
    # Save preview (1024x1024)
    preview_img = img.copy()
    preview_img.thumbnail(PREVIEW_SIZE, Image.Resampling.LANCZOS)
    preview_path = os.path.join(media_path, f"{image_id}_preview.webp")
    preview_img.save(preview_path, "webp", quality=80, method=4)
    
    # Save thumbnail (400x400)
    thumb_img = img.copy()
    thumb_img.thumbnail(THUMB_SIZE, Image.Resampling.LANCZOS)
    thumb_path = os.path.join(media_path, f"{image_id}_thumb.webp")
    thumb_img.save(thumb_path, "webp", quality=75, method=4)
    
    # Relative paths for storage
    bucket = str(equip_id % 1000)
    rel_base = f"equipment/{bucket}/{equip_id}"
    
    return {
        "file_path": f"{rel_base}/{image_id}.webp",
        "thumb_path": f"{rel_base}/{image_id}_thumb.webp",
        "preview_path": f"{rel_base}/{image_id}_preview.webp",
        "width": full_img.size[0],
        "height": full_img.size[1],
        "original_width": original_width,
        "original_height": original_height,
        "file_size": os.path.getsize(full_path),
        "original_filename": original_filename,
    }


def delete_image_files(equip_id: int, image_id: int):
    """Delete all image files for given image."""
    media_path = ensure_media_dir(equip_id)
    for suffix in ["", "_preview", "_thumb"]:
        path = os.path.join(media_path, f"{image_id}{suffix}.webp")
        if os.path.exists(path):
            os.remove(path)
