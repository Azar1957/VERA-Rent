"""Generate and upload demo placeholder images for showcase equipment.

Creates colored placeholder images with equipment info text for each sample item.
"""

import sys
import os
import io
sys.path.insert(0, os.path.dirname(__file__))

from PIL import Image, ImageDraw, ImageFont
from app import create_app
from models_showcase import list_equipment_showcase, add_equipment_image
from service_showcase_images import ensure_media_dir, PREVIEW_SIZE, THUMB_SIZE, FULL_SIZE
from db import gset, gget, next_id
import json

# Color schemes per category
CATEGORY_COLORS = {
    "excavator": {"bg": (255, 193, 7), "fg": (0, 0, 0), "accent": (245, 158, 11)},
    "loader": {"bg": (59, 130, 246), "fg": (255, 255, 255), "accent": (37, 99, 235)},
    "crane": {"bg": (239, 68, 68), "fg": (255, 255, 255), "accent": (220, 38, 38)},
    "bulldozer": {"bg": (234, 88, 12), "fg": (255, 255, 255), "accent": (194, 65, 12)},
    "dump_truck": {"bg": (107, 114, 128), "fg": (255, 255, 255), "accent": (75, 85, 99)},
    "vibroplate": {"bg": (16, 185, 129), "fg": (255, 255, 255), "accent": (5, 150, 105)},
    "telehandler": {"bg": (139, 92, 246), "fg": (255, 255, 255), "accent": (124, 58, 237)},
    "mini_excavator": {"bg": (245, 158, 11), "fg": (0, 0, 0), "accent": (217, 119, 6)},
    "generator": {"bg": (20, 184, 166), "fg": (255, 255, 255), "accent": (13, 148, 136)},
    "other": {"bg": (156, 163, 175), "fg": (0, 0, 0), "accent": (107, 114, 128)},
}

ANGLE_LABELS = {
    "front": "FRONT VIEW",
    "rear": "REAR VIEW",
    "left": "LEFT SIDE",
    "right": "RIGHT SIDE",
    "cabin": "CABIN",
    "bucket": "BUCKET / ATTACHMENT",
}

CATEGORY_ICONS = {
    "excavator": "EXCAVATOR",
    "loader": "WHEEL LOADER",
    "crane": "CRANE",
    "bulldozer": "BULLDOZER",
    "dump_truck": "DUMP TRUCK",
    "vibroplate": "VIBROPLATE",
    "telehandler": "TELEHANDLER",
    "mini_excavator": "MINI EXCAVATOR",
    "generator": "GENERATOR",
}


def create_placeholder_image(
    width: int,
    height: int,
    title: str,
    category: str,
    angle: str,
    equip_id: int,
    price_day: float = 0,
) -> Image.Image:
    """Create a colored placeholder image with equipment info."""
    colors = CATEGORY_COLORS.get(category, CATEGORY_COLORS["other"])
    bg = colors["bg"]
    fg = colors["fg"]
    accent = colors["accent"]

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)

    # Draw diagonal stripes pattern
    for i in range(-height, width + height, 40):
        draw.line([(i, 0), (i + height, height)], fill=accent, width=2)

    # Draw center rectangle
    margin = 60
    rect = [margin, margin, width - margin, height - margin]
    draw.rectangle(rect, fill=bg, outline=fg, width=3)

    # Load font
    try:
        font_large = ImageFont.truetype("arial.ttf", 36)
        font_medium = ImageFont.truetype("arial.ttf", 24)
        font_small = ImageFont.truetype("arial.ttf", 18)
    except (OSError, IOError):
        font_large = ImageFont.load_default()
        font_medium = font_large
        font_small = font_large

    # Draw category icon text
    cat_text = CATEGORY_ICONS.get(category, category.upper())
    bbox = draw.textbbox((0, 0), cat_text, font=font_large)
    tw = bbox[2] - bbox[0]
    draw.text(((width - tw) / 2, margin + 30), cat_text, fill=fg, font=font_large)

    # Draw title
    title_short = title[:35] + "..." if len(title) > 35 else title
    bbox = draw.textbbox((0, 0), title_short, font=font_medium)
    tw = bbox[2] - bbox[0]
    draw.text(((width - tw) / 2, height / 2 - 30), title_short, fill=fg, font=font_medium)

    # Draw angle label
    angle_text = ANGLE_LABELS.get(angle, angle.upper())
    bbox = draw.textbbox((0, 0), angle_text, font=font_medium)
    tw = bbox[2] - bbox[0]
    draw.text(((width - tw) / 2, height / 2 + 10), angle_text, fill=fg, font=font_medium)

    # Draw ID and price
    info_text = f"ID: {equip_id}"
    if price_day:
        info_text += f" | EUR {price_day}/day"
    bbox = draw.textbbox((0, 0), info_text, font=font_small)
    tw = bbox[2] - bbox[0]
    draw.text(((width - tw) / 2, height - margin - 50), info_text, fill=fg, font=font_small)

    # Draw VERA-Rent watermark
    wm = "VERA-Rent.com | DEMO"
    bbox = draw.textbbox((0, 0), wm, font=font_small)
    tw = bbox[2] - bbox[0]
    draw.text(((width - tw) / 2, height - margin - 25), wm, fill=fg, font=font_small)

    return img


def save_image_set(img: Image.Image, equip_id: int, image_id: int) -> dict:
    """Save full, preview, and thumbnail versions of the image."""
    media_path = ensure_media_dir(equip_id)
    bucket = str(equip_id % 1000)
    rel_base = f"equipment/{bucket}/{equip_id}"

    # Full size
    full_img = img.copy()
    full_img.thumbnail(FULL_SIZE, Image.Resampling.LANCZOS)
    full_path = os.path.join(media_path, f"{image_id}.webp")
    full_img.save(full_path, "webp", quality=85, method=4)

    # Preview
    preview_img = img.copy()
    preview_img.thumbnail(PREVIEW_SIZE, Image.Resampling.LANCZOS)
    preview_path = os.path.join(media_path, f"{image_id}_preview.webp")
    preview_img.save(preview_path, "webp", quality=80, method=4)

    # Thumbnail
    thumb_img = img.copy()
    thumb_img.thumbnail(THUMB_SIZE, Image.Resampling.LANCZOS)
    thumb_path = os.path.join(media_path, f"{image_id}_thumb.webp")
    thumb_img.save(thumb_path, "webp", quality=75, method=4)

    return {
        "file_path": f"{rel_base}/{image_id}.webp",
        "preview_path": f"{rel_base}/{image_id}_preview.webp",
        "thumb_path": f"{rel_base}/{image_id}_thumb.webp",
        "width": full_img.size[0],
        "height": full_img.size[1],
        "file_size": os.path.getsize(full_path),
    }


def generate_photos():
    """Generate placeholder photos for all showcase equipment."""
    app = create_app()
    with app.app_context():
        result = list_equipment_showcase(limit=50)
        items = result.get("items", [])

        if not items:
            print("No equipment found. Run seed_showcase.py first.")
            return

        angles = ["front", "rear", "left", "right", "cabin", "bucket"]
        total_images = 0

        for eq in items:
            eid = eq["id"]
            title = eq.get("title", "Equipment")
            category = eq.get("category", eq.get("type", "other"))
            price = eq.get("price_day", eq.get("daily_rate", 0))

            print(f"  Equipment ID {eid}: {title[:30]}...")

            for idx, angle in enumerate(angles):
                # Create placeholder image
                img = create_placeholder_image(
                    width=1600,
                    height=1200,
                    title=title,
                    category=category,
                    angle=angle,
                    equip_id=eid,
                    price_day=price,
                )

                # Save to filesystem
                image_id = next_id("EquipmentImages")
                file_info = save_image_set(img, eid, image_id)

                # Build URLs
                base_url = "http://localhost:5000"
                file_info["url"] = f"{base_url}/api/v1/showcase/media/{file_info['file_path']}"
                file_info["thumb_url"] = f"{base_url}/api/v1/showcase/media/{file_info['thumb_path']}"
                file_info["preview_url"] = f"{base_url}/api/v1/showcase/media/{file_info['preview_path']}"

                # Save metadata
                image_data = {
                    **file_info,
                    "angle": angle,
                    "sort_order": idx,
                    "original_filename": f"demo_{angle}.webp",
                }

                image = add_equipment_image(eid, image_data)
                if image:
                    total_images += 1
                    print(f"    [{idx+1}/6] {angle} -> OK (img_id: {image['id']})")
                else:
                    print(f"    [{idx+1}/6] {angle} -> FAILED")

            # Update equipment record with correct image count and main image
            raw = gget("Equipment", (str(eid),))
            if raw:
                eq_data = json.loads(raw)
                eq_data["image_count"] = 6
                eq_data["status"] = "available"
                eq_data["is_active"] = True
                # Set main image URL
                bucket = str(eid % 1000)
                first_img_id = None
                from db import giter
                for key in giter("EquipmentImages", (str(eid),)):
                    first_img_id = key
                    break
                if first_img_id:
                    img_raw = gget("EquipmentImages", (str(eid), first_img_id))
                    if img_raw:
                        img_data = json.loads(img_raw)
                        eq_data["main_image"] = img_data.get("url", img_data.get("file_path", ""))
                gset("Equipment", (str(eid),), json.dumps(eq_data, ensure_ascii=False))
                gset("EqActive", (str(eid),), "1")

            print(f"    -> 6 images saved for equipment {eid}")

        print(f"\n=== Done! {total_images} images generated for {len(items)} equipment items ===")
        print("   Open http://localhost:3000/showcase to see the photos")


if __name__ == "__main__":
    generate_photos()
