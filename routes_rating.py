"""Reputation / rating routes – enhanced multi-factor system."""
from flask import Blueprint, request, jsonify, g
from auth import login_required, role_required
from service_rating import (
    get_current_rating, recalculate_overall, update_rating_after_rental,
    get_rating_audit,
)

rating_bp = Blueprint("rating", __name__, url_prefix="/api/rating")


@rating_bp.route("/<int:user_id>", methods=["GET"])
def get_user_rating(user_id):
    """Public endpoint: get any user's rating."""
    rating = get_current_rating(user_id)
    return jsonify(rating), 200


@rating_bp.route("/me", methods=["GET"])
@login_required
def my_rating():
    """Get current user's rating with full details."""
    rating = get_current_rating(g.current_user["sub"])
    return jsonify(rating), 200


@rating_bp.route("/<int:user_id>/recalculate", methods=["POST"])
@role_required("admin")
def recalc(user_id):
    """Admin-only: force recalculate a user's rating."""
    result = recalculate_overall(user_id)
    return jsonify(result), 200


@rating_bp.route("/<int:user_id>/audit", methods=["GET"])
@login_required
def audit_trail(user_id):
    """Get rating change audit trail. Admin or own user only."""
    uid = g.current_user["sub"]
    if uid != user_id and g.current_user["role"] != "admin":
        return jsonify({"error": "forbidden"}), 403
    trail = get_rating_audit(user_id)
    return jsonify(trail), 200


@rating_bp.route("/<int:user_id>/submit", methods=["POST"])
@role_required("owner")
def submit_rating(user_id):
    """
    Owner submits rating data after rental completion.
    Body: {
      "order_id": int,
      "cv_score": float (0-100),       -- from CV module or default 85
      "owner_score": float (0-100),     -- owner's assessment of equipment care
      "damage_penalty": float,          -- 0, 40, 80, or 100
      "days_overdue_payment": int,      -- days payment was late
      "has_debt": bool,                 -- active debt flag
      "return_overdue_days": int,       -- days equipment returned late
      "geo_violations": int,            -- number of geo-fence violations
      "contract_violations": int        -- number of contract violations
    }
    """
    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")
    if not order_id:
        return jsonify({"error": "order_id required"}), 400

    result = update_rating_after_rental(
        user_id=user_id,
        order_id=int(order_id),
        cv_score=float(data.get("cv_score", 85.0)),
        owner_score=float(data.get("owner_score", 80.0)),
        damage_penalty=float(data.get("damage_penalty", 0.0)),
        days_overdue_payment=int(data.get("days_overdue_payment", 0)),
        has_debt=bool(data.get("has_debt", False)),
        return_overdue_days=int(data.get("return_overdue_days", 0)),
        geo_violations=int(data.get("geo_violations", 0)),
        contract_violations=int(data.get("contract_violations", 0)),
    )
    return jsonify(result), 200
