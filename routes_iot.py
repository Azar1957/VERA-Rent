"""Routes for GPS/IoT telemetry and geofencing."""
from flask import Blueprint, request, jsonify, g
from auth import login_required, role_required
from service_iot import (
    create_geofence, get_geofences, deactivate_geofence, check_geofence,
    record_telemetry, get_latest_telemetry, get_telemetry_history,
    get_engine_hours_for_rental, get_violations,
)

iot_bp = Blueprint("iot", __name__, url_prefix="/api/iot")


# --- Geofences ---

@iot_bp.route("/geofence", methods=["POST"])
@role_required("owner")
def create_fence():
    data = request.get_json(silent=True) or {}
    equipment_id = data.get("equipment_id")
    if not equipment_id:
        return jsonify({"error": "equipment_id required"}), 400

    record = create_geofence(
        equipment_id=int(equipment_id),
        order_id=data.get("order_id", 0),
        center_lat=float(data.get("center_lat", 0)),
        center_lon=float(data.get("center_lon", 0)),
        radius_km=float(data.get("radius_km", 50)),
        label=data.get("label", ""),
    )
    return jsonify(record), 201


@iot_bp.route("/geofence/<int:equipment_id>", methods=["GET"])
@login_required
def list_fences(equipment_id):
    fences = get_geofences(equipment_id)
    return jsonify(fences), 200


@iot_bp.route("/geofence/<int:equipment_id>/<int:gf_id>/deactivate", methods=["POST"])
@role_required("owner")
def deactivate(equipment_id, gf_id):
    record = deactivate_geofence(equipment_id, gf_id)
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@iot_bp.route("/geofence/check", methods=["POST"])
@login_required
def check_fence():
    data = request.get_json(silent=True) or {}
    equipment_id = data.get("equipment_id")
    lat = data.get("lat")
    lon = data.get("lon")
    if not all([equipment_id, lat is not None, lon is not None]):
        return jsonify({"error": "equipment_id, lat, lon required"}), 400
    result = check_geofence(int(equipment_id), float(lat), float(lon))
    return jsonify(result), 200


# --- Telemetry ---

@iot_bp.route("/telemetry", methods=["POST"])
@login_required
def ingest():
    """Ingest telemetry data point from IoT device."""
    data = request.get_json(silent=True) or {}
    equipment_id = data.get("equipment_id")
    if not equipment_id:
        return jsonify({"error": "equipment_id required"}), 400
    record = record_telemetry(int(equipment_id), data)
    return jsonify(record), 201


@iot_bp.route("/telemetry/<int:equipment_id>/latest", methods=["GET"])
@login_required
def latest(equipment_id):
    data = get_latest_telemetry(equipment_id)
    if not data:
        return jsonify({"error": "no telemetry data"}), 404
    return jsonify(data), 200


@iot_bp.route("/telemetry/<int:equipment_id>/history", methods=["GET"])
@login_required
def history(equipment_id):
    limit = request.args.get("limit", 100, type=int)
    data = get_telemetry_history(equipment_id, limit)
    return jsonify(data), 200


@iot_bp.route("/telemetry/<int:equipment_id>/engine-hours", methods=["GET"])
@login_required
def engine_hours(equipment_id):
    start = request.args.get("start", "")
    end = request.args.get("end", "")
    if not start or not end:
        return jsonify({"error": "start and end timestamps required"}), 400
    data = get_engine_hours_for_rental(equipment_id, start, end)
    return jsonify(data), 200


# --- Violations ---

@iot_bp.route("/violations/<int:equipment_id>", methods=["GET"])
@login_required
def violations(equipment_id):
    data = get_violations(equipment_id)
    return jsonify(data), 200
