"""Rental order routes – book, confirm, return, complete."""
from flask import Blueprint, request, jsonify, g
from auth import login_required, role_required
from config import Config
from models import (
    create_rental_order, get_rental_order, update_order_status,
    list_orders_for_user, complete_order, get_equipment,
    get_reputation,
)

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


@orders_bp.route("", methods=["POST"])
@role_required("renter")
def book():
    """Renter creates a booking request."""
    data = request.get_json(silent=True) or {}
    equipment_id = data.get("equipment_id")
    if not equipment_id:
        return jsonify({"error": "equipment_id required"}), 400

    # Check renter rating threshold
    rep = get_reputation(g.current_user["sub"])
    if rep and rep.get("final_score", 50) < Config.MIN_RATING_THRESHOLD:
        return jsonify({"error": "Your rating is too low to book equipment"}), 403

    try:
        order = create_rental_order(g.current_user["sub"], int(equipment_id), data)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify(order), 201


@orders_bp.route("/<int:order_id>", methods=["GET"])
@login_required
def detail(order_id):
    order = get_rental_order(order_id)
    if not order:
        return jsonify({"error": "not found"}), 404
    uid = g.current_user["sub"]
    if uid not in (order["renter_id"], order["owner_id"]) and g.current_user["role"] != "admin":
        return jsonify({"error": "forbidden"}), 403
    return jsonify(order), 200


@orders_bp.route("", methods=["GET"])
@login_required
def list_mine():
    uid = g.current_user["sub"]
    role_filter = request.args.get("as", g.current_user["role"])
    orders = list_orders_for_user(uid, role_filter)
    return jsonify(orders), 200


@orders_bp.route("/<int:order_id>/confirm", methods=["POST"])
@role_required("owner")
def confirm(order_id):
    """Owner confirms/rejects a booking."""
    order = get_rental_order(order_id)
    if not order:
        return jsonify({"error": "not found"}), 404
    if order["owner_id"] != g.current_user["sub"]:
        return jsonify({"error": "forbidden"}), 403
    if order["status"] != "pending":
        return jsonify({"error": "order not pending"}), 400

    action = (request.get_json(silent=True) or {}).get("action", "confirm")
    new_status = "confirmed" if action == "confirm" else "cancelled"
    updated = update_order_status(order_id, new_status)
    return jsonify(updated), 200


@orders_bp.route("/<int:order_id>/activate", methods=["POST"])
@role_required("owner")
def activate(order_id):
    """Owner marks equipment as handed over – order becomes active."""
    order = get_rental_order(order_id)
    if not order:
        return jsonify({"error": "not found"}), 404
    if order["owner_id"] != g.current_user["sub"]:
        return jsonify({"error": "forbidden"}), 403
    if order["status"] != "confirmed":
        return jsonify({"error": "order not confirmed"}), 400
    updated = update_order_status(order_id, "active")
    return jsonify(updated), 200


@orders_bp.route("/<int:order_id>/return", methods=["POST"])
@role_required("renter")
def return_equipment(order_id):
    """Renter signals return of equipment."""
    order = get_rental_order(order_id)
    if not order:
        return jsonify({"error": "not found"}), 404
    if order["renter_id"] != g.current_user["sub"]:
        return jsonify({"error": "forbidden"}), 403
    if order["status"] != "active":
        return jsonify({"error": "order not active"}), 400
    updated = update_order_status(order_id, "returned")
    return jsonify(updated), 200


@orders_bp.route("/<int:order_id>/complete", methods=["POST"])
@role_required("owner")
def complete(order_id):
    """Owner completes order after accepting return, provides rating."""
    order = get_rental_order(order_id)
    if not order:
        return jsonify({"error": "not found"}), 404
    if order["owner_id"] != g.current_user["sub"]:
        return jsonify({"error": "forbidden"}), 403
    if order["status"] != "returned":
        return jsonify({"error": "order not in returned state"}), 400

    data = request.get_json(silent=True) or {}
    renter_rating = data.get("renter_rating")  # {acc: 0-100, fin: 0-100, perf: 0-100}
    updated = complete_order(order_id, renter_rating=renter_rating)
    return jsonify(updated), 200
