"""Enhanced multi-factor rating service.

Implements the detailed rating specification:
- Acc (accuracy/care): CV score 70% + owner score 20% + insurance factor 10%
- Fin (financial discipline): base 70, +2 per clean rental, -10*days_overdue
- Perf (contract performance): base 80, +1 per clean rental, penalties for violations
- K_stability = min(1.2, 0.5 + total_rents/100)
- Final = (0.4*Acc + 0.3*Fin + 0.3*Perf) * K_stability, clamped [0, 100]

Uses sliding window of last 50 rentals for averages.
"""

import json
import datetime as dt
from db import gset, gget, gkill, giter, next_id

MAX_HISTORY_WINDOW = 50


def _now() -> str:
    return dt.datetime.utcnow().isoformat()


# ---------------------------------------------------------------------------
# Globals structure:
# ^ReputationStats(user_id, "Acc") = JSON {sum, count}
# ^ReputationStats(user_id, "Fin") = JSON {sum, count}
# ^ReputationStats(user_id, "Perf") = JSON {sum, count}
# ^ReputationCache(user_id) = JSON {overall_score, updated_at, stability_factor, acc, fin, perf}
# ^ReputationAudit(user_id, timestamp) = JSON {old_score, new_score, reason, order_id}
# ^RentRatingHistory(user_id, seq) = JSON {acc, fin, perf, order_id, date}
# ---------------------------------------------------------------------------


def _get_stats(user_id: int, metric: str) -> dict:
    """Get aggregated stats for a metric (Acc/Fin/Perf)."""
    raw = gget("ReputationStats", (str(user_id), metric))
    if raw is None:
        return {"sum": 0.0, "count": 0}
    return json.loads(raw)


def _set_stats(user_id: int, metric: str, stats: dict):
    gset("ReputationStats", (str(user_id), metric), json.dumps(stats))


def _get_cache(user_id: int) -> dict | None:
    raw = gget("ReputationCache", (str(user_id),))
    if raw is None:
        return None
    return json.loads(raw)


def _set_cache(user_id: int, cache: dict):
    gset("ReputationCache", (str(user_id),), json.dumps(cache))


def _get_history_count(user_id: int) -> int:
    """Get number of entries in rating history."""
    raw = gget("RentRatingHistory", (str(user_id), "__count"))
    return int(raw) if raw else 0


def _add_history_entry(user_id: int, entry: dict) -> int:
    """Add entry to history, return new seq number."""
    count = _get_history_count(user_id) + 1
    gset("RentRatingHistory", (str(user_id), str(count)), json.dumps(entry))
    gset("RentRatingHistory", (str(user_id), "__count"), str(count))
    return count


def _get_oldest_in_window(user_id: int, current_count: int) -> dict | None:
    """Get the entry that falls outside the sliding window."""
    oldest_seq = current_count - MAX_HISTORY_WINDOW
    if oldest_seq < 1:
        return None
    raw = gget("RentRatingHistory", (str(user_id), str(oldest_seq)))
    if raw:
        return json.loads(raw)
    return None


def get_stability_factor(total_rents: int) -> float:
    """K_stability = min(1.2, 0.5 + total_rents / 100)"""
    k = 0.5 + (total_rents / 100.0)
    return min(1.2, k)


def calculate_acc_score(cv_score: float = 85.0, owner_score: float = 80.0,
                        damage_penalty: float = 0.0) -> float:
    """
    Acc for a single order.
    cv_score: 0-100 from computer vision comparison
    owner_score: 0-100 from owner at return
    damage_penalty: 0 (none), 40 (light), 80 (serious), 100 (total loss)
    """
    insurance_factor = max(0, 100 - damage_penalty)
    acc = 0.7 * cv_score + 0.2 * owner_score + 0.1 * insurance_factor
    return round(max(0, min(100, acc)), 2)


def calculate_fin_score(current_fin: float = 70.0, days_overdue: int = 0,
                        has_debt: bool = False) -> float:
    """
    Financial discipline for a single order.
    Base = current rolling average or 70 for new users.
    +2 if no overdue, -10*days if overdue, -30 if active debt.
    """
    if days_overdue > 0:
        fin = current_fin - (days_overdue * 10)
    else:
        fin = current_fin + 2
    if has_debt:
        fin = fin - 30
    return round(max(0, min(100, fin)), 2)


def calculate_perf_score(current_perf: float = 80.0, return_overdue_days: int = 0,
                         geo_violations: int = 0, contract_violations: int = 0) -> float:
    """
    Performance/contract compliance for a single order.
    -5 per day late return, -20 per geo violation, -30 per contract violation.
    +1 if no violations.
    """
    if return_overdue_days == 0 and geo_violations == 0 and contract_violations == 0:
        perf = current_perf + 1
    else:
        perf = current_perf - (return_overdue_days * 5) - (geo_violations * 20) - (contract_violations * 30)
    return round(max(0, min(100, perf)), 2)


def recalculate_overall(user_id: int, total_rents: int = None) -> dict:
    """Recalculate overall rating from aggregated stats."""
    acc_stats = _get_stats(user_id, "Acc")
    fin_stats = _get_stats(user_id, "Fin")
    perf_stats = _get_stats(user_id, "Perf")

    # Compute averages
    avg_acc = acc_stats["sum"] / acc_stats["count"] if acc_stats["count"] > 0 else 50.0
    avg_fin = fin_stats["sum"] / fin_stats["count"] if fin_stats["count"] > 0 else 70.0
    avg_perf = perf_stats["sum"] / perf_stats["count"] if perf_stats["count"] > 0 else 80.0

    # Use total_rents from profile if not provided
    if total_rents is None:
        total_rents = max(acc_stats["count"], fin_stats["count"], perf_stats["count"])

    # Weighted base score
    base_score = 0.4 * avg_acc + 0.3 * avg_fin + 0.3 * avg_perf

    # Stability factor
    k = get_stability_factor(total_rents)

    # Final score clamped to [0, 100]
    final_score = round(min(100, max(0, base_score * k)), 2)

    cache = {
        "user_id": user_id,
        "overall_score": final_score,
        "components": {
            "accuracy": round(avg_acc, 2),
            "financial": round(avg_fin, 2),
            "performance": round(avg_perf, 2),
        },
        "stability_factor": round(k, 4),
        "num_rentals": total_rents,
        "updated_at": _now(),
    }
    _set_cache(user_id, cache)
    return cache


def update_rating_after_rental(user_id: int, order_id: int,
                               cv_score: float = 85.0,
                               owner_score: float = 80.0,
                               damage_penalty: float = 0.0,
                               days_overdue_payment: int = 0,
                               has_debt: bool = False,
                               return_overdue_days: int = 0,
                               geo_violations: int = 0,
                               contract_violations: int = 0) -> dict:
    """
    Main entry point: called when a rental is completed.
    Calculates per-order scores, updates sliding window stats, recalculates overall.
    """
    # Get current averages for Fin and Perf (used as base)
    fin_stats = _get_stats(user_id, "Fin")
    perf_stats = _get_stats(user_id, "Perf")
    current_fin = fin_stats["sum"] / fin_stats["count"] if fin_stats["count"] > 0 else 70.0
    current_perf = perf_stats["sum"] / perf_stats["count"] if perf_stats["count"] > 0 else 80.0

    # Calculate per-order scores
    new_acc = calculate_acc_score(cv_score, owner_score, damage_penalty)
    new_fin = calculate_fin_score(current_fin, days_overdue_payment, has_debt)
    new_perf = calculate_perf_score(current_perf, return_overdue_days, geo_violations, contract_violations)

    # Get old cache for audit
    old_cache = _get_cache(user_id)
    old_score = old_cache["overall_score"] if old_cache else 50.0

    # Update sliding window: if count >= MAX_HISTORY_WINDOW, subtract oldest
    acc_stats = _get_stats(user_id, "Acc")
    current_count = _get_history_count(user_id)

    if acc_stats["count"] >= MAX_HISTORY_WINDOW:
        oldest = _get_oldest_in_window(user_id, current_count + 1)
        if oldest:
            acc_stats["sum"] -= oldest.get("acc", 0)
            acc_stats["count"] -= 1
            fin_stats["sum"] -= oldest.get("fin", 0)
            fin_stats["count"] -= 1
            perf_stats["sum"] -= oldest.get("perf", 0)
            perf_stats["count"] -= 1

    # Add new scores
    acc_stats["sum"] += new_acc
    acc_stats["count"] += 1
    fin_stats["sum"] += new_fin
    fin_stats["count"] += 1
    perf_stats["sum"] += new_perf
    perf_stats["count"] += 1

    _set_stats(user_id, "Acc", acc_stats)
    _set_stats(user_id, "Fin", fin_stats)
    _set_stats(user_id, "Perf", perf_stats)

    # Add to history
    _add_history_entry(user_id, {
        "acc": new_acc, "fin": new_fin, "perf": new_perf,
        "order_id": order_id, "date": _now()
    })

    # Get total rents (all-time, not just window)
    total_rents = current_count + 1

    # Recalculate
    result = recalculate_overall(user_id, total_rents)

    # Audit log if change > 1 point
    if abs(result["overall_score"] - old_score) > 1:
        audit = {
            "old_score": old_score,
            "new_score": result["overall_score"],
            "reason": "PostRent",
            "order_id": order_id,
            "timestamp": _now(),
        }
        gset("ReputationAudit", (str(user_id), _now()), json.dumps(audit))

    return result


def get_current_rating(user_id: int) -> dict:
    """Get current rating from cache, or initialize if new user."""
    cache = _get_cache(user_id)
    if cache:
        return cache
    # Initialize for new user
    return {
        "user_id": user_id,
        "overall_score": 50.0,
        "components": {
            "accuracy": 50.0,
            "financial": 70.0,
            "performance": 80.0,
        },
        "stability_factor": 0.5,
        "num_rentals": 0,
        "updated_at": _now(),
    }


def get_rating_audit(user_id: int) -> list[dict]:
    """Get audit trail for a user's rating changes."""
    results = []
    for key in giter("ReputationAudit", (str(user_id),)):
        raw = gget("ReputationAudit", (str(user_id), key))
        if raw:
            results.append(json.loads(raw))
    return results
