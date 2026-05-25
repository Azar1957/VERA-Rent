"""Equipment routes – CRUD + search."""
from flask import Blueprint, request, jsonify, g
from auth import login_required, role_required
from models import (
    create_equipment, get_equipment, update_equipment,
    delete_equipment, list_equipment,
)

equipment_bp = Blueprint("equipment", __name__, url_prefix="/api/equipment")


@equipment_bp.route("", methods=["GET"])
def search():
    filters = {
        "type": request.args.get("type"),
        "location": request.args.get("location"),
        "max_daily_rate": request.args.get("max_daily_rate"),
        "status": request.args.get("status", "available"),
    }
    items = list_equipment(filters)
    return jsonify(items), 200


@equipment_bp.route("/<int:equip_id>", methods=["GET"])
def detail(equip_id):
    eq = get_equipment(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    return jsonify(eq), 200


@equipment_bp.route("", methods=["POST"])
@role_required("owner")
def create():
    data = request.get_json(silent=True) or {}
    eq = create_equipment(g.current_user["sub"], data)
    return jsonify(eq), 201


@equipment_bp.route("/<int:equip_id>", methods=["PUT"])
@role_required("owner")
def update(equip_id):
    eq = get_equipment(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    if eq["owner_id"] != g.current_user["sub"]:
        return jsonify({"error": "forbidden"}), 403
    updates = request.get_json(silent=True) or {}
    updates.pop("id", None)
    updates.pop("owner_id", None)
    updated = update_equipment(equip_id, updates)
    return jsonify(updated), 200


@equipment_bp.route("/<int:equip_id>", methods=["DELETE"])
@role_required("owner")
def remove(equip_id):
    eq = get_equipment(equip_id)
    if not eq:
        return jsonify({"error": "not found"}), 404
    if eq["owner_id"] != g.current_user["sub"]:
        return jsonify({"error": "forbidden"}), 403
    delete_equipment(equip_id)
    return jsonify({"deleted": equip_id}), 200
