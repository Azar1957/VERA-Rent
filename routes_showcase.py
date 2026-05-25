"""Showcase (Витрина) routes – extended equipment CRUD, images, search, compare."""

import os
from flask import Blueprint, request, jsonify, g, send_from_directory
from auth import login_required
from models_showcase import (
    CATEGORIES, ENGINE_TYPES, ANGLE_TYPES,
    create_equipment_showcase, update_equipment_showcase,
    get_equipment_showcase, list_equipment_showcase,
    publish_equipment, compare_equipment,
    add_equipment_image, delete_equipment_image,
    reorder_equipment_images, list_equipment_images,
)
from service_showcase_images import (
    process_and_save_image, delete_image_files,
    ALLOWED_EXTENSIONS, MAX_FILE_SIZE, MAX_IMAGES_PER_EQUIPMENT,
    MEDIA_DIR,
)

showcase_bp = Blueprint("showcase", __name__, url_prefix="/api/v1/showcase")


# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

@showcase_bp.route("/categories", methods=["GET"])
def get_categories():
    """Return available categories, engine types, angle types."""
    return jsonify({
        "categories": CATEGORIES,
        "engine_types": ENGINE_TYPES,
        "angle_types": ANGLE_TYPES,
    })


# ---------------------------------------------------------------------------
# Equipment CRUD
# ---------------------------------------------------------------------------

@showcase_bp.route("/equipment", methods=["POST"])
@login_required
def create():
    """Create new equipment (draft)."""
    data = request.get_json(silent=True) or {}
    eq = create_equipment_showcase(g.current_user["sub"], data)
    return jsonify(eq), 201


@showcase_bp.route("/equipment/<int:equip_id>", methods=["PUT"])
@login_required
def update(equip_id):
    """Update equipment metadata."""
    eq = get_equipment_showcase(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    
    updates = request.get_json(silent=True) or {}
    updates.pop("id", None)
    updates.pop("owner_id", None)
    
    updated = update_equipment_showcase(equip_id, updates)
    if not updated:
        return jsonify({"error": "update failed"}), 500
    return jsonify(updated), 200


@showcase_bp.route("/equipment/<int:equip_id>/publish", methods=["POST"])
@login_required
def publish(equip_id):
    """Publish equipment to showcase (requires >= 3 images)."""
    eq = get_equipment_showcase(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    
    result = publish_equipment(equip_id)
    if not result:
        return jsonify({"error": "Cannot publish. Need at least 3 images."}), 400
    return jsonify(result), 200


@showcase_bp.route("/equipment/<int:equip_id>", methods=["GET"])
def detail(equip_id):
    """Get equipment detail with images."""
    eq = get_equipment_showcase(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    return jsonify(eq), 200


@showcase_bp.route("/equipment", methods=["GET"])
def search():
    """Search equipment with advanced filters."""
    params = {
        "category": request.args.get("category", ""),
        "min_price": float(request.args.get("min_price", 0)),
        "max_price": float(request.args.get("max_price", 0)),
        "min_year": int(request.args.get("min_year", 0)),
        "location": request.args.get("location", ""),
        "lat": float(request.args.get("lat", 0)),
        "lon": float(request.args.get("lon", 0)),
        "radius_km": int(request.args.get("radius_km", 0)),
        "search_query": request.args.get("q", ""),
        "sort_by": request.args.get("sort_by", "created_at"),
        "sort_order": request.args.get("sort_order", "desc"),
        "offset": int(request.args.get("offset", 0)),
        "limit": min(int(request.args.get("limit", 20)), 100),
    }
    
    # Boolean filters
    has_gps = request.args.get("has_gps")
    if has_gps is not None:
        params["has_gps"] = has_gps.lower() in ("true", "1")
    
    has_telematics = request.args.get("has_telematics")
    if has_telematics is not None:
        params["has_telematics"] = has_telematics.lower() in ("true", "1")
    
    result = list_equipment_showcase(**params)
    return jsonify(result), 200


@showcase_bp.route("/my-equipment", methods=["GET"])
@login_required
def my_equipment():
    """List equipment owned by current user."""
    status = request.args.get("status", "")
    result = list_equipment_showcase(
        owner_id=g.current_user["sub"],
        status=status,
        offset=int(request.args.get("offset", 0)),
        limit=min(int(request.args.get("limit", 50)), 100),
    )
    return jsonify(result), 200


# ---------------------------------------------------------------------------
# Image management
# ---------------------------------------------------------------------------

@showcase_bp.route("/equipment/<int:equip_id>/images", methods=["POST"])
@login_required
def upload_image(equip_id):
    """Upload image for equipment (multipart/form-data)."""
    eq = get_equipment_showcase(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    
    # Check image count limit
    existing = list_equipment_images(equip_id)
    if len(existing) >= MAX_IMAGES_PER_EQUIPMENT:
        return jsonify({"error": f"Maximum {MAX_IMAGES_PER_EQUIPMENT} images allowed"}), 400
    
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400
    
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"error": f"Unsupported format. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"}), 400
    
    angle = request.form.get("angle", "other")
    sort_order = int(request.form.get("sort_order", len(existing)))
    
    # Process image
    from db import next_id
    image_id = next_id("EquipmentImages")
    
    try:
        file_info = process_and_save_image(
            file_stream=file.stream,
            equip_id=equip_id,
            image_id=image_id,
            original_filename=file.filename,
        )
    except Exception as e:
        return jsonify({"error": f"Image processing failed: {str(e)}"}), 500
    
    # Build URL
    base_url = request.host_url.rstrip("/")
    file_info["url"] = f"{base_url}/api/v1/showcase/media/{file_info['file_path']}"
    file_info["thumb_url"] = f"{base_url}/api/v1/showcase/media/{file_info['thumb_path']}"
    file_info["preview_url"] = f"{base_url}/api/v1/showcase/media/{file_info['preview_path']}"
    
    # Save metadata
    image_data = {
        **file_info,
        "angle": angle,
        "sort_order": sort_order,
    }
    
    image = add_equipment_image(equip_id, image_data)
    if not image:
        return jsonify({"error": "Failed to save image metadata"}), 500
    
    return jsonify(image), 201


@showcase_bp.route("/equipment/<int:equip_id>/images/<int:img_id>", methods=["DELETE"])
@login_required
def remove_image(equip_id, img_id):
    """Delete an image."""
    eq = get_equipment_showcase(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    
    # Delete files
    delete_image_files(equip_id, img_id)
    
    # Delete metadata
    success = delete_equipment_image(equip_id, img_id)
    if not success:
        return jsonify({"error": "Image not found"}), 404
    
    return jsonify({"deleted": img_id}), 200


@showcase_bp.route("/equipment/<int:equip_id>/images/reorder", methods=["PATCH"])
@login_required
def reorder_images(equip_id):
    """Reorder images / set main image."""
    eq = get_equipment_showcase(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    
    data = request.get_json(silent=True) or {}
    orders = data.get("images", [])
    
    result = reorder_equipment_images(equip_id, orders)
    return jsonify({"images": result}), 200


@showcase_bp.route("/equipment/<int:equip_id>/images", methods=["GET"])
def get_images(equip_id):
    """List all images for equipment."""
    images = list_equipment_images(equip_id)
    return jsonify(images), 200


# ---------------------------------------------------------------------------
# Compare
# ---------------------------------------------------------------------------

@showcase_bp.route("/compare", methods=["POST"])
def compare():
    """Compare multiple equipment items (max 4)."""
    data = request.get_json(silent=True) or {}
    ids = data.get("ids", [])
    if not ids or len(ids) > 4:
        return jsonify({"error": "Provide 1-4 equipment IDs"}), 400
    
    results = compare_equipment(ids)
    return jsonify({"items": results}), 200


# ---------------------------------------------------------------------------
# Media serving (static files)
# ---------------------------------------------------------------------------

@showcase_bp.route("/media/<path:filepath>", methods=["GET"])
def serve_media(filepath):
    """Serve equipment images from media directory."""
    media_root = os.path.join(os.path.dirname(__file__), "media")
    return send_from_directory(media_root, filepath)
