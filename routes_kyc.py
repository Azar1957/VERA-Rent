"""KYC/KYB verification routes."""
from flask import Blueprint, request, jsonify, g
from auth import login_required, role_required
from service_kyc import submit_kyc, get_kyc_status, approve_kyc, reject_kyc

kyc_bp = Blueprint("kyc", __name__, url_prefix="/api/kyc")


@kyc_bp.route("/submit", methods=["POST"])
@login_required
def submit():
    """Submit KYC/KYB verification documents."""
    data = request.get_json(silent=True) or {}
    if not data.get("document_type") or not data.get("document_number"):
        return jsonify({"error": "document_type and document_number required"}), 400

    record = submit_kyc(g.current_user["sub"], data)
    return jsonify(record), 201


@kyc_bp.route("/status", methods=["GET"])
@login_required
def status():
    """Get current KYC status."""
    record = get_kyc_status(g.current_user["sub"])
    if not record:
        return jsonify({"status": "not_submitted"}), 200
    return jsonify(record), 200


@kyc_bp.route("/<int:user_id>/approve", methods=["POST"])
@role_required("admin")
def admin_approve(user_id):
    data = request.get_json(silent=True) or {}
    kyc_id = data.get("kyc_id")
    if not kyc_id:
        return jsonify({"error": "kyc_id required"}), 400
    record = approve_kyc(user_id, int(kyc_id), data.get("notes", ""))
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@kyc_bp.route("/<int:user_id>/reject", methods=["POST"])
@role_required("admin")
def admin_reject(user_id):
    data = request.get_json(silent=True) or {}
    kyc_id = data.get("kyc_id")
    if not kyc_id:
        return jsonify({"error": "kyc_id required"}), 400
    record = reject_kyc(user_id, int(kyc_id), data.get("notes", ""))
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200
