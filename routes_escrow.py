"""Escrow payment routes."""
from flask import Blueprint, request, jsonify, g
from auth import login_required, role_required
from service_escrow import (
    create_escrow, get_escrow, get_escrow_by_order,
    fund_escrow, activate_escrow, release_escrow,
    dispute_escrow, refund_escrow, calculate_dynamic_deposit,
)
from models import get_reputation

escrow_bp = Blueprint("escrow", __name__, url_prefix="/api/escrow")


@escrow_bp.route("", methods=["POST"])
@login_required
def create():
    """Create escrow for an order."""
    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")
    amount = data.get("amount")
    currency = data.get("currency", "EUR")
    owner_id = data.get("owner_id")

    if not order_id or not amount or not owner_id:
        return jsonify({"error": "order_id, amount, owner_id required"}), 400

    # Calculate dynamic deposit based on renter rating
    base_deposit = data.get("deposit", amount * 0.2)
    rep = get_reputation(g.current_user["sub"])
    rating_score = rep.get("final_score", 50) if rep else 50
    deposit = calculate_dynamic_deposit(rating_score, base_deposit)

    record = create_escrow(
        order_id=int(order_id),
        renter_id=g.current_user["sub"],
        owner_id=int(owner_id),
        amount=float(amount),
        currency=currency,
        deposit=deposit,
    )
    return jsonify(record), 201


@escrow_bp.route("/order/<int:order_id>", methods=["GET"])
@login_required
def by_order(order_id):
    record = get_escrow_by_order(order_id)
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@escrow_bp.route("/<int:escrow_id>/fund", methods=["POST"])
@login_required
def fund(escrow_id):
    data = request.get_json(silent=True) or {}
    record = fund_escrow(escrow_id, data.get("provider_ref", ""))
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@escrow_bp.route("/<int:escrow_id>/activate", methods=["POST"])
@role_required("owner")
def activate(escrow_id):
    record = activate_escrow(escrow_id)
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@escrow_bp.route("/<int:escrow_id>/release", methods=["POST"])
@role_required("owner", "admin")
def release(escrow_id):
    record = release_escrow(escrow_id)
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@escrow_bp.route("/<int:escrow_id>/dispute", methods=["POST"])
@login_required
def dispute(escrow_id):
    data = request.get_json(silent=True) or {}
    record = dispute_escrow(escrow_id, data.get("reason", ""))
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@escrow_bp.route("/<int:escrow_id>/refund", methods=["POST"])
@role_required("admin")
def refund(escrow_id):
    record = refund_escrow(escrow_id)
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200
