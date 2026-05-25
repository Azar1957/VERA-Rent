"""eIDAS document signing routes."""
from flask import Blueprint, request, jsonify, g
from auth import login_required
from service_eidas import (
    create_signing_request, get_signing_request, sign_document,
    list_signatures_for_order,
)

eidas_bp = Blueprint("eidas", __name__, url_prefix="/api/signing")


@eidas_bp.route("", methods=["POST"])
@login_required
def create():
    """Create a signing request for an order."""
    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")
    document_type = data.get("document_type")
    signers = data.get("signers", [])

    if not order_id or not document_type or not signers:
        return jsonify({"error": "order_id, document_type, signers required"}), 400

    record = create_signing_request(int(order_id), document_type, signers)
    return jsonify(record), 201


@eidas_bp.route("/<int:sig_id>", methods=["GET"])
@login_required
def detail(sig_id):
    record = get_signing_request(sig_id)
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@eidas_bp.route("/<int:sig_id>/sign", methods=["POST"])
@login_required
def sign(sig_id):
    """Sign a document."""
    user_id = g.current_user["sub"]
    data = request.get_json(silent=True) or {}
    try:
        record = sign_document(sig_id, user_id, data.get("signature_data", ""))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@eidas_bp.route("/order/<int:order_id>", methods=["GET"])
@login_required
def by_order(order_id):
    records = list_signatures_for_order(order_id)
    return jsonify(records), 200
