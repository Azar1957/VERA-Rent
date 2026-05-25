"""GPS/IoT telemetry integration service.

Integrates with equipment telemetry providers (RecovR, TrackUnit, Momentum IoT)
for real-time monitoring:
- GPS location tracking
- Geofence violation detection
- Engine hours / fuel consumption
- Telemetry data storage in ^Telemetry global

Geofence: Circular zone defined by center (lat, lon) + radius (km).
"""
import json
import math
import datetime as dt
from db import gset, gget, giter, next_id


# -----------------------------------------------------------------------
# Geofence management
# -----------------------------------------------------------------------

def create_geofence(equipment_id: int, order_id: int,
                    center_lat: float, center_lon: float, radius_km: float,
                    label: str = "") -> dict:
    """Create a geofence for equipment during a rental."""
    gf_id = next_id("Geofence")
    record = {
        "id": gf_id,
        "equipment_id": equipment_id,
        "order_id": order_id,
        "center_lat": center_lat,
        "center_lon": center_lon,
        "radius_km": radius_km,
        "label": label or f"Zone-{gf_id}",
        "active": True,
        "created_at": dt.datetime.utcnow().isoformat(),
    }
    gset("Geofence", (str(equipment_id), str(gf_id)),
         json.dumps(record, ensure_ascii=False))
    return record


def get_geofences(equipment_id: int) -> list[dict]:
    results = []
    for key in giter("Geofence", (str(equipment_id),)):
        raw = gget("Geofence", (str(equipment_id), key))
        if raw:
            results.append(json.loads(raw))
    return results


def deactivate_geofence(equipment_id: int, gf_id: int) -> dict | None:
    raw = gget("Geofence", (str(equipment_id), str(gf_id)))
    if not raw:
        return None
    record = json.loads(raw)
    record["active"] = False
    gset("Geofence", (str(equipment_id), str(gf_id)),
         json.dumps(record, ensure_ascii=False))
    return record


def check_geofence(equipment_id: int, lat: float, lon: float) -> dict:
    """Check if a GPS position is within all active geofences for equipment."""
    fences = get_geofences(equipment_id)
    violations = []
    for gf in fences:
        if not gf.get("active"):
            continue
        dist = _haversine(lat, lon, gf["center_lat"], gf["center_lon"])
        if dist > gf["radius_km"]:
            violations.append({
                "geofence_id": gf["id"],
                "label": gf["label"],
                "distance_km": round(dist, 2),
                "radius_km": gf["radius_km"],
                "exceeded_by_km": round(dist - gf["radius_km"], 2),
            })
    return {
        "equipment_id": equipment_id,
        "lat": lat,
        "lon": lon,
        "within_bounds": len(violations) == 0,
        "violations": violations,
        "checked_at": dt.datetime.utcnow().isoformat(),
    }


# -----------------------------------------------------------------------
# Telemetry data ingestion
# -----------------------------------------------------------------------

def record_telemetry(equipment_id: int, data: dict) -> dict:
    """Record a telemetry data point from IoT device.

    Expected data fields:
    - lat, lon: GPS coordinates
    - engine_hours: cumulative engine hours
    - fuel_level: 0-100%
    - speed_kmh: current speed
    - provider: 'recovr' | 'trackunit' | 'momentum' | 'manual'
    """
    ts = dt.datetime.utcnow().isoformat()
    tel_id = next_id("Telemetry")

    record = {
        "id": tel_id,
        "equipment_id": equipment_id,
        "timestamp": ts,
        "lat": data.get("lat", 0.0),
        "lon": data.get("lon", 0.0),
        "engine_hours": data.get("engine_hours", 0),
        "fuel_level": data.get("fuel_level"),
        "speed_kmh": data.get("speed_kmh", 0),
        "provider": data.get("provider", "manual"),
    }

    # Store by equipment + timestamp for time-series queries
    gset("Telemetry", (str(equipment_id), ts),
         json.dumps(record, ensure_ascii=False))

    # Check geofences
    if data.get("lat") and data.get("lon"):
        fence_check = check_geofence(equipment_id, data["lat"], data["lon"])
        if not fence_check["within_bounds"]:
            _store_violation(equipment_id, fence_check)
            record["geofence_violation"] = True
            record["violations"] = fence_check["violations"]

    return record


def get_latest_telemetry(equipment_id: int) -> dict | None:
    """Get the most recent telemetry data point."""
    latest_key = None
    for key in giter("Telemetry", (str(equipment_id),)):
        latest_key = key  # iterate to last
    if not latest_key:
        return None
    raw = gget("Telemetry", (str(equipment_id), latest_key))
    return json.loads(raw) if raw else None


def get_telemetry_history(equipment_id: int, limit: int = 100) -> list[dict]:
    """Get telemetry history for equipment."""
    results = []
    for key in giter("Telemetry", (str(equipment_id),)):
        raw = gget("Telemetry", (str(equipment_id), key))
        if raw:
            results.append(json.loads(raw))
    return results[-limit:]


def get_engine_hours_for_rental(equipment_id: int, start_ts: str, end_ts: str) -> dict:
    """Calculate engine hours used during a rental period."""
    history = get_telemetry_history(equipment_id, limit=10000)
    relevant = [t for t in history if start_ts <= t["timestamp"] <= end_ts]

    if not relevant:
        return {"equipment_id": equipment_id, "hours_used": 0, "data_points": 0}

    first_hours = relevant[0].get("engine_hours", 0)
    last_hours = relevant[-1].get("engine_hours", 0)

    return {
        "equipment_id": equipment_id,
        "hours_used": round(last_hours - first_hours, 1),
        "start_engine_hours": first_hours,
        "end_engine_hours": last_hours,
        "data_points": len(relevant),
        "period_start": start_ts,
        "period_end": end_ts,
    }


# -----------------------------------------------------------------------
# Geofence violations
# -----------------------------------------------------------------------

def _store_violation(equipment_id: int, fence_check: dict):
    """Store geofence violation for Perf rating calculation."""
    v_id = next_id("GeofenceViolation")
    record = {
        "id": v_id,
        "equipment_id": equipment_id,
        "violations": fence_check["violations"],
        "lat": fence_check["lat"],
        "lon": fence_check["lon"],
        "timestamp": fence_check["checked_at"],
    }
    gset("GeofenceViolation", (str(equipment_id), str(v_id)),
         json.dumps(record, ensure_ascii=False))


def get_violations(equipment_id: int) -> list[dict]:
    results = []
    for key in giter("GeofenceViolation", (str(equipment_id),)):
        raw = gget("GeofenceViolation", (str(equipment_id), key))
        if raw:
            results.append(json.loads(raw))
    return results


def count_violations_for_order(equipment_id: int, start_ts: str, end_ts: str) -> int:
    """Count geofence violations during a rental period (affects Perf score)."""
    violations = get_violations(equipment_id)
    return sum(1 for v in violations if start_ts <= v.get("timestamp", "") <= end_ts)


# -----------------------------------------------------------------------
# Haversine formula
# -----------------------------------------------------------------------

def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in km between two GPS coordinates."""
    R = 6371.0  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c
