"""AutoML scoring service for dynamic deposit calculation.

Uses IRIS built-in AutoML capabilities or a local scikit-learn model
to predict the probability of equipment damage before a rental begins.

Features used for prediction:
- Renter's historical accuracy score (Acc)
- Renter's financial score (Fin)
- Renter's performance score (Perf)
- Number of past rentals
- Equipment type
- Rental duration (days)
- Season (month)

Output: risk score 0.0-1.0, used to scale deposit amount.
"""
import json
import datetime as dt
import math
from db import gset, gget, next_id

# Try sklearn for local model; fall back to rule-based scoring
try:
    import numpy as np
    from sklearn.ensemble import GradientBoostingClassifier
    import pickle
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

MODEL_FILE = "models/deposit_scorer.pkl"
_model = None


def _load_model():
    global _model
    if _model is None and SKLEARN_AVAILABLE:
        try:
            with open(MODEL_FILE, "rb") as f:
                _model = pickle.load(f)
        except Exception:
            _model = None
    return _model


# Equipment type risk multipliers (based on domain expertise)
EQUIPMENT_RISK = {
    "excavator": 1.2,
    "crane": 1.5,
    "bulldozer": 1.3,
    "loader": 1.1,
    "dump_truck": 1.0,
    "concrete_mixer": 0.9,
    "generator": 0.7,
    "compressor": 0.6,
    "scaffolding": 0.5,
    "other": 1.0,
}

# Season risk (winter = higher risk for outdoor equipment)
SEASON_RISK = {
    1: 1.3, 2: 1.3, 3: 1.1, 4: 1.0, 5: 0.9, 6: 0.9,
    7: 0.9, 8: 0.9, 9: 1.0, 10: 1.1, 11: 1.2, 12: 1.3,
}


def predict_damage_risk(renter_id: int, equipment_type: str,
                        rental_days: int, rental_month: int = None) -> dict:
    """Predict probability of equipment damage for a potential rental.

    Returns risk assessment with recommended deposit scaling.
    """
    from models import get_reputation

    rep = get_reputation(renter_id)
    acc = rep.get("acc", 50) if rep else 50
    fin = rep.get("fin", 50) if rep else 50
    perf = rep.get("perf", 50) if rep else 50
    num_rentals = rep.get("num_rentals", 0) if rep else 0

    if rental_month is None:
        rental_month = dt.datetime.utcnow().month

    model = _load_model()

    if model is not None:
        return _predict_with_model(model, acc, fin, perf, num_rentals,
                                   equipment_type, rental_days, rental_month)
    else:
        return _predict_rule_based(acc, fin, perf, num_rentals,
                                   equipment_type, rental_days, rental_month)


def _predict_with_model(model, acc, fin, perf, num_rentals,
                        equipment_type, rental_days, rental_month) -> dict:
    """Use trained ML model for prediction."""
    equip_risk = EQUIPMENT_RISK.get(equipment_type, 1.0)
    season_risk = SEASON_RISK.get(rental_month, 1.0)

    features = np.array([[acc, fin, perf, num_rentals, equip_risk,
                          rental_days, season_risk]])

    risk_prob = float(model.predict_proba(features)[0][1])
    deposit_multiplier = _risk_to_deposit_multiplier(risk_prob)

    return {
        "risk_score": round(risk_prob, 4),
        "risk_level": _classify_risk(risk_prob),
        "deposit_multiplier": deposit_multiplier,
        "factors": {
            "renter_acc": acc,
            "renter_fin": fin,
            "renter_perf": perf,
            "renter_experience": num_rentals,
            "equipment_risk": equip_risk,
            "season_risk": season_risk,
            "rental_duration_days": rental_days,
        },
        "model_type": "ml",
    }


def _predict_rule_based(acc, fin, perf, num_rentals,
                        equipment_type, rental_days, rental_month) -> dict:
    """Rule-based risk scoring (fallback when no ML model available)."""
    equip_risk = EQUIPMENT_RISK.get(equipment_type, 1.0)
    season_risk = SEASON_RISK.get(rental_month, 1.0)

    # Base risk from renter scores (lower scores = higher risk)
    renter_risk = 1.0 - (0.4 * acc + 0.3 * fin + 0.3 * perf) / 100.0

    # Experience discount (more rentals = lower risk)
    experience_factor = max(0.5, 1.0 - (num_rentals / 100.0))

    # Duration factor (longer rentals = slightly higher risk)
    duration_factor = 1.0 + math.log1p(rental_days) * 0.05

    # Combined risk score
    raw_risk = renter_risk * equip_risk * season_risk * experience_factor * duration_factor
    risk_score = min(1.0, max(0.0, raw_risk))

    deposit_multiplier = _risk_to_deposit_multiplier(risk_score)

    return {
        "risk_score": round(risk_score, 4),
        "risk_level": _classify_risk(risk_score),
        "deposit_multiplier": deposit_multiplier,
        "factors": {
            "renter_acc": acc,
            "renter_fin": fin,
            "renter_perf": perf,
            "renter_experience": num_rentals,
            "equipment_risk": equip_risk,
            "season_risk": season_risk,
            "rental_duration_days": rental_days,
        },
        "model_type": "rule_based",
    }


def _classify_risk(score: float) -> str:
    if score < 0.2:
        return "low"
    elif score < 0.5:
        return "medium"
    elif score < 0.75:
        return "high"
    else:
        return "critical"


def _risk_to_deposit_multiplier(risk_score: float) -> float:
    """Convert risk score to deposit multiplier.

    Low risk  → 0.5x deposit
    Med risk  → 1.0x deposit
    High risk → 1.5x deposit
    Critical  → 2.0x deposit
    """
    return round(0.5 + risk_score * 1.5, 2)


def store_risk_assessment(order_id: int, assessment: dict) -> dict:
    """Store a risk assessment in IRIS for audit trail."""
    assessment["order_id"] = order_id
    assessment["assessed_at"] = dt.datetime.utcnow().isoformat()
    gset("RiskAssessment", (str(order_id),), json.dumps(assessment, ensure_ascii=False))
    return assessment


def get_risk_assessment(order_id: int) -> dict | None:
    raw = gget("RiskAssessment", (str(order_id),))
    return json.loads(raw) if raw else None


def train_model_from_history() -> dict:
    """Train/retrain the deposit scoring model from historical rental data.

    This would typically be called periodically or triggered by admin.
    Uses completed orders with known damage outcomes.

    Returns training metrics.
    """
    if not SKLEARN_AVAILABLE:
        return {"error": "scikit-learn not available", "status": "skipped"}

    from models import _list_all

    orders = [o for o in _list_all("RentalOrder") if o.get("status") == "completed"]
    if len(orders) < 20:
        return {"error": "insufficient data", "count": len(orders), "status": "skipped"}

    # Build training data
    X, y = [], []
    for order in orders:
        rating = order.get("renter_rating")
        if not rating:
            continue

        from models import get_reputation
        rep = get_reputation(order["renter_id"])
        if not rep:
            continue

        from models import get_equipment
        equip = get_equipment(order["equipment_id"])
        equip_type = equip.get("type", "other") if equip else "other"

        equip_risk = EQUIPMENT_RISK.get(equip_type, 1.0)
        # Approximate rental duration
        rental_days = 7  # default

        created = order.get("created_at", "")
        month = int(created[5:7]) if len(created) >= 7 else 6
        season_risk = SEASON_RISK.get(month, 1.0)

        X.append([rep["acc"], rep["fin"], rep["perf"], rep["num_rentals"],
                  equip_risk, rental_days, season_risk])
        # Label: 1 if damage occurred (acc rating < 70)
        y.append(1 if rating.get("acc", 100) < 70 else 0)

    X = np.array(X)
    y = np.array(y)

    model = GradientBoostingClassifier(n_estimators=100, max_depth=4, random_state=42)
    model.fit(X, y)

    # Save model
    import os
    os.makedirs("models", exist_ok=True)
    with open(MODEL_FILE, "wb") as f:
        pickle.dump(model, f)

    global _model
    _model = model

    accuracy = float(model.score(X, y))
    return {
        "status": "trained",
        "samples": len(y),
        "accuracy": round(accuracy, 4),
        "model_file": MODEL_FILE,
    }
