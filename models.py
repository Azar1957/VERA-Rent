"""Data-access helpers for domain entities stored in IRIS globals.

Global layout
─────────────
^User(id)              = JSON {email, password_hash, role, company, kyc_status, created_at, ...}
^Equipment(id)         = JSON {owner_id, title, type, description, hourly_rate, daily_rate,
                               monthly_rate, location, lat, lon, status, created_at, ...}
^RentalOrder(id)       = JSON {equipment_id, renter_id, owner_id, status, start_date, end_date,
                               deposit, total_price, commission, created_at, ...}
^RentHistory(user_id, date) = order_id
^Reputation(user_id)   = JSON {acc, fin, perf, final_score, num_rentals, updated_at}
"""

import json
import hashlib
import datetime as dt

from db import gset, gget, gkill, giter, next_id


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now() -> str:
    return dt.datetime.utcnow().isoformat()


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _check_password(password: str, password_hash: str) -> bool:
    return _hash_password(password) == password_hash


def _store(global_name: str, entity_id, data: dict):
    gset(global_name, (str(entity_id),), json.dumps(data, ensure_ascii=False))


def _load(global_name: str, entity_id) -> dict | None:
    raw = gget(global_name, (str(entity_id),))
    if raw is None:
        return None
    return json.loads(raw)


def _list_all(global_name: str) -> list[dict]:
    results = []
    for key in giter(global_name):
        if key.startswith("__"):
            continue
        obj = _load(global_name, key)
        if obj:
            results.append(obj)
    return results


# ===================================================================
# USER
# ===================================================================

def create_user(email: str, password: str, role: str, company: str = "") -> dict:
    """role: 'renter' | 'owner' | 'admin'"""
    uid = next_id("User")
    user = {
        "id": uid,
        "email": email,
        "password_hash": _hash_password(password),
        "role": role,
        "company": company,
        "kyc_status": "pending",
        "totp_secret": "",
        "created_at": _now(),
    }
    _store("User", uid, user)
    # email → id index
    gset("UserIdx", (email,), str(uid))
    return _safe_user(user)


def get_user(user_id: int) -> dict | None:
    u = _load("User", user_id)
    return _safe_user(u) if u else None


def get_user_by_email(email: str) -> dict | None:
    uid = gget("UserIdx", (email,))
    if uid is None:
        return None
    return _load("User", int(uid))


def authenticate_user(email: str, password: str) -> dict | None:
    user = get_user_by_email(email)
    if user is None:
        return None
    if not _check_password(password, user.get("password_hash", "")):
        return None
    return _safe_user(user)


def update_user(user_id: int, updates: dict) -> dict | None:
    user = _load("User", user_id)
    if not user:
        return None
    user.update(updates)
    _store("User", user_id, user)
    return _safe_user(user)


def list_users() -> list[dict]:
    return [_safe_user(u) for u in _list_all("User")]


def delete_user(user_id: int):
    user = _load("User", user_id)
    if user:
        gkill("UserIdx", (user["email"],))
        gkill("User", (str(user_id),))


def _safe_user(u: dict) -> dict:
    """Return user dict without password_hash."""
    if u is None:
        return None
    return {k: v for k, v in u.items() if k != "password_hash"}


# ===================================================================
# EQUIPMENT
# ===================================================================

def create_equipment(owner_id: int, data: dict) -> dict:
    eid = next_id("Equipment")
    equip = {
        "id": eid,
        "owner_id": owner_id,
        "title": data.get("title", ""),
        "type": data.get("type", ""),
        "description": data.get("description", ""),
        "hourly_rate": data.get("hourly_rate", 0),
        "daily_rate": data.get("daily_rate", 0),
        "monthly_rate": data.get("monthly_rate", 0),
        "location": data.get("location", ""),
        "lat": data.get("lat", 0.0),
        "lon": data.get("lon", 0.0),
        "status": "available",
        "photos": data.get("photos", []),
        "created_at": _now(),
    }
    _store("Equipment", eid, equip)
    return equip


def get_equipment(equip_id: int) -> dict | None:
    return _load("Equipment", equip_id)


def update_equipment(equip_id: int, updates: dict) -> dict | None:
    equip = _load("Equipment", equip_id)
    if not equip:
        return None
    equip.update(updates)
    _store("Equipment", equip_id, equip)
    return equip


def delete_equipment(equip_id: int):
    gkill("Equipment", (str(equip_id),))


def list_equipment(filters: dict | None = None) -> list[dict]:
    all_eq = _list_all("Equipment")
    if not filters:
        return all_eq
    result = []
    for eq in all_eq:
        match = True
        if "type" in filters and filters["type"] and eq.get("type") != filters["type"]:
            match = False
        if "location" in filters and filters["location"] and filters["location"].lower() not in eq.get("location", "").lower():
            match = False
        if "max_daily_rate" in filters and filters["max_daily_rate"]:
            if eq.get("daily_rate", 0) > float(filters["max_daily_rate"]):
                match = False
        if "status" in filters and filters["status"] and eq.get("status") != filters["status"]:
            match = False
        if match:
            result.append(eq)
    return result


# ===================================================================
# RENTAL ORDER
# ===================================================================

VALID_ORDER_STATUSES = [
    "pending", "confirmed", "active", "returned",
    "completed", "cancelled", "disputed",
]


def create_rental_order(renter_id: int, equipment_id: int, data: dict) -> dict:
    equip = get_equipment(equipment_id)
    if not equip:
        raise ValueError("Equipment not found")
    oid = next_id("RentalOrder")
    order = {
        "id": oid,
        "equipment_id": equipment_id,
        "renter_id": renter_id,
        "owner_id": equip["owner_id"],
        "status": "pending",
        "start_date": data.get("start_date", ""),
        "end_date": data.get("end_date", ""),
        "deposit": data.get("deposit", 0),
        "total_price": data.get("total_price", 0),
        "commission": 0,
        "renter_rating": None,
        "owner_rating": None,
        "created_at": _now(),
    }
    _store("RentalOrder", oid, order)
    # history index
    gset("RentHistory", (str(renter_id), order["created_at"]), str(oid))
    return order


def get_rental_order(order_id: int) -> dict | None:
    return _load("RentalOrder", order_id)


def update_order_status(order_id: int, new_status: str) -> dict | None:
    if new_status not in VALID_ORDER_STATUSES:
        raise ValueError(f"Invalid status: {new_status}")
    order = _load("RentalOrder", order_id)
    if not order:
        return None
    order["status"] = new_status
    _store("RentalOrder", order_id, order)
    return order


def list_orders_for_user(user_id: int, role: str = "renter") -> list[dict]:
    key = "renter_id" if role == "renter" else "owner_id"
    return [o for o in _list_all("RentalOrder") if o.get(key) == user_id]


def complete_order(order_id: int, renter_rating: dict | None = None, owner_rating: dict | None = None) -> dict | None:
    """Finalize order: set completed, store ratings, trigger reputation recalc."""
    order = _load("RentalOrder", order_id)
    if not order:
        return None
    order["status"] = "completed"
    order["completed_at"] = _now()
    if renter_rating:
        order["renter_rating"] = renter_rating
    if owner_rating:
        order["owner_rating"] = owner_rating

    from config import Config
    order["commission"] = round(order.get("total_price", 0) * Config.PLATFORM_COMMISSION_PERCENT / 100, 2)

    _store("RentalOrder", order_id, order)

    # Recalculate renter reputation using enhanced service
    if renter_rating:
        from service_rating import update_rating_after_rental
        update_rating_after_rental(
            user_id=order["renter_id"],
            order_id=order_id,
            cv_score=float(renter_rating.get("cv_score", 85.0)),
            owner_score=float(renter_rating.get("acc", renter_rating.get("owner_score", 80.0))),
            damage_penalty=float(renter_rating.get("damage_penalty", 0.0)),
            days_overdue_payment=int(renter_rating.get("days_overdue_payment", 0)),
            has_debt=bool(renter_rating.get("has_debt", False)),
            return_overdue_days=int(renter_rating.get("return_overdue_days", 0)),
            geo_violations=int(renter_rating.get("geo_violations", 0)),
            contract_violations=int(renter_rating.get("contract_violations", 0)),
        )

    return order


# ===================================================================
# REPUTATION / RATING
# ===================================================================

def get_reputation(user_id: int) -> dict | None:
    """Get reputation – delegates to enhanced service_rating module."""
    from service_rating import get_current_rating
    return get_current_rating(user_id)


def recalculate_reputation(user_id: int) -> dict:
    """Recalculate reputation – delegates to enhanced service_rating module."""
    from service_rating import recalculate_overall
    return recalculate_overall(user_id)
