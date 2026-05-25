"""Photo upload routes."""
import base64
from flask import Blueprint, request, jsonify, g, Response
from auth import login_required
from service_photos import (
    upload_photo, get_photo_metadata, get_photo_data,
    list_photos_for_equipment, list_photos_for_order,
)

photos_bp = Blueprint("photos", __name__, url_prefix="/api/photos")


@photos_bp.route("", methods=["POST"])
@login_required
def upload():
    """Upload a photo. Accepts JSON with base64 data or multipart form."""
    # Try JSON first
    data = request.get_json(silent=True)
    if data:
        equipment_id = data.get("equipment_id")
        if not equipment_id:
            return jsonify({"error": "equipment_id required"}), 400
        photo_bytes = base64.b64decode(data.get("photo_base64", ""))
        if not photo_bytes:
            return jsonify({"error": "photo_base64 required"}), 400
        record = upload_photo(
            equipment_id=int(equipment_id),
            order_id=data.get("order_id"),
            stage=data.get("stage", "listing"),
            photo_data=photo_bytes,
            filename=data.get("filename", ""),
            metadata=data.get("metadata"),
        )
        return jsonify(record), 201

    # Multipart form
    file = request.files.get("photo")
    if not file:
        return jsonify({"error": "photo file required"}), 400
    equipment_id = request.form.get("equipment_id")
    if not equipment_id:
        return jsonify({"error": "equipment_id required"}), 400

    record = upload_photo(
        equipment_id=int(equipment_id),
        order_id=int(request.form["order_id"]) if request.form.get("order_id") else None,
        stage=request.form.get("stage", "listing"),
        photo_data=file.read(),
        filename=file.filename or "",
        metadata={},
    )
    return jsonify(record), 201


@photos_bp.route("/<int:photo_id>", methods=["GET"])
def metadata(photo_id):
    meta = get_photo_metadata(photo_id)
    if not meta:
        return jsonify({"error": "not found"}), 404
    return jsonify(meta), 200


@photos_bp.route("/<int:photo_id>/download", methods=["GET"])
def download(photo_id):
    data = get_photo_data(photo_id)
    if not data:
        return jsonify({"error": "not found"}), 404
    return Response(data, mimetype="image/jpeg",
                    headers={"Content-Disposition": f"attachment; filename=photo_{photo_id}.jpg"})


@photos_bp.route("/equipment/<int:equipment_id>", methods=["GET"])
def by_equipment(equipment_id):
    stage = request.args.get("stage")
    photos = list_photos_for_equipment(equipment_id, stage)
    return jsonify(photos), 200


@photos_bp.route("/order/<int:order_id>", methods=["GET"])
@login_required
def by_order(order_id):
    photos = list_photos_for_order(order_id)
    return jsonify(photos), 200
