"""Routes for computer vision inspection and AutoML scoring."""
from flask import Blueprint, request, jsonify, g
from auth import login_required, role_required
from service_vision import run_inspection, get_inspection, list_inspections, compare_inspections
from service_automl import predict_damage_risk, store_risk_assessment, get_risk_assessment, train_model_from_history

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


# --- Vision / Inspection ---

@ai_bp.route("/inspect", methods=["POST"])
@login_required
def inspect():
    """Run damage inspection on uploaded photos."""
    data = request.get_json(silent=True) or {}
    equipment_id = data.get("equipment_id")
    order_id = data.get("order_id")
    stage = data.get("stage", "before_rental")
    photo_ids = data.get("photo_ids", [])

    if not equipment_id or not photo_ids:
        return jsonify({"error": "equipment_id and photo_ids required"}), 400

    report = run_inspection(int(equipment_id), int(order_id) if order_id else 0,
                            stage, photo_ids)
    return jsonify(report), 200


@ai_bp.route("/inspect/<int:equipment_id>", methods=["GET"])
@login_required
def inspections_list(equipment_id):
    """List all inspections for equipment."""
    reports = list_inspections(equipment_id)
    return jsonify(reports), 200


@ai_bp.route("/inspect/<int:equipment_id>/<int:inspection_id>", methods=["GET"])
@login_required
def inspection_detail(equipment_id, inspection_id):
    report = get_inspection(equipment_id, inspection_id)
    if not report:
        return jsonify({"error": "not found"}), 404
    return jsonify(report), 200


@ai_bp.route("/inspect/compare", methods=["POST"])
@login_required
def compare():
    """Compare before/after inspections."""
    data = request.get_json(silent=True) or {}
    equipment_id = data.get("equipment_id")
    before_id = data.get("before_inspection_id")
    after_id = data.get("after_inspection_id")

    if not all([equipment_id, before_id, after_id]):
        return jsonify({"error": "equipment_id, before_inspection_id, after_inspection_id required"}), 400

    try:
        result = compare_inspections(int(equipment_id), int(before_id), int(after_id))
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    return jsonify(result), 200


# --- AutoML Risk Scoring ---

@ai_bp.route("/risk", methods=["POST"])
@login_required
def assess_risk():
    """Predict damage risk for a potential rental."""
    data = request.get_json(silent=True) or {}
    renter_id = data.get("renter_id", g.current_user["sub"])
    equipment_type = data.get("equipment_type", "other")
    rental_days = data.get("rental_days", 7)
    rental_month = data.get("rental_month")

    assessment = predict_damage_risk(int(renter_id), equipment_type,
                                      int(rental_days), rental_month)

    order_id = data.get("order_id")
    if order_id:
        store_risk_assessment(int(order_id), assessment)

    return jsonify(assessment), 200


@ai_bp.route("/risk/<int:order_id>", methods=["GET"])
@login_required
def risk_detail(order_id):
    assessment = get_risk_assessment(order_id)
    if not assessment:
        return jsonify({"error": "not found"}), 404
    return jsonify(assessment), 200


@ai_bp.route("/risk/train", methods=["POST"])
@role_required("admin")
def train():
    """Retrain the risk scoring model from historical data."""
    result = train_model_from_history()
    return jsonify(result), 200
