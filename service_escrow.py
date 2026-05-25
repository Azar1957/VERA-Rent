"""Escrow payment service.

Implements conditional fund holding for B2B rental transactions.
In production integrates with LiquidTrust, Adyen, or smart-contract escrow (Paycifi).

Flow:
1. Renter initiates payment → funds held in escrow
2. Equipment handed over → escrow activated
3. Equipment returned without damage → funds released to owner (minus commission)
4. Dispute → funds frozen until resolution
"""
import json
import datetime as dt
from db import gset, gget, giter, next_id
from config import Config


ESCROW_STATUSES = ["created", "funded", "active", "releasing", "released", "disputed", "refunded"]
CURRENCIES = ["EUR", "GBP", "CHF"]


def create_escrow(order_id: int, renter_id: int, owner_id: int,
                  amount: float, currency: str = "EUR", deposit: float = 0) -> dict:
    """Create an escrow hold for a rental order."""
    if currency not in CURRENCIES:
        raise ValueError(f"Unsupported currency: {currency}")

    esc_id = next_id("Escrow")
    commission = round(amount * Config.PLATFORM_COMMISSION_PERCENT / 100, 2)

    record = {
        "id": esc_id,
        "order_id": order_id,
        "renter_id": renter_id,
        "owner_id": owner_id,
        "amount": amount,
        "deposit": deposit,
        "currency": currency,
        "commission": commission,
        "owner_payout": round(amount - commission, 2),
        "status": "created",
        "provider_ref": "",  # external payment provider reference
        "created_at": dt.datetime.utcnow().isoformat(),
        "funded_at": None,
        "released_at": None,
    }
    gset("Escrow", (str(esc_id),), json.dumps(record, ensure_ascii=False))
    # Index by order
    gset("EscrowByOrder", (str(order_id),), str(esc_id))
    return record


def get_escrow(escrow_id: int) -> dict | None:
    raw = gget("Escrow", (str(escrow_id),))
    return json.loads(raw) if raw else None


def get_escrow_by_order(order_id: int) -> dict | None:
    esc_id = gget("EscrowByOrder", (str(order_id),))
    if not esc_id:
        return None
    return get_escrow(int(esc_id))


def fund_escrow(escrow_id: int, provider_ref: str = "") -> dict | None:
    """Mark escrow as funded (payment received from renter)."""
    return _update_escrow(escrow_id, "funded", funded_at=dt.datetime.utcnow().isoformat(),
                          provider_ref=provider_ref)


def activate_escrow(escrow_id: int) -> dict | None:
    """Activate escrow when equipment is handed over."""
    return _update_escrow(escrow_id, "active")


def release_escrow(escrow_id: int) -> dict | None:
    """Release funds to owner after successful return."""
    return _update_escrow(escrow_id, "released", released_at=dt.datetime.utcnow().isoformat())


def dispute_escrow(escrow_id: int, reason: str = "") -> dict | None:
    """Freeze escrow due to dispute."""
    record = _update_escrow(escrow_id, "disputed")
    if record:
        record["dispute_reason"] = reason
        gset("Escrow", (str(escrow_id),), json.dumps(record, ensure_ascii=False))
    return record


def refund_escrow(escrow_id: int) -> dict | None:
    """Refund funds to renter (cancelled order or resolved dispute)."""
    return _update_escrow(escrow_id, "refunded", released_at=dt.datetime.utcnow().isoformat())


def _update_escrow(escrow_id: int, new_status: str, **extra) -> dict | None:
    raw = gget("Escrow", (str(escrow_id),))
    if not raw:
        return None
    record = json.loads(raw)
    record["status"] = new_status
    record.update(extra)
    gset("Escrow", (str(escrow_id),), json.dumps(record, ensure_ascii=False))
    return record


def calculate_dynamic_deposit(renter_rating: float, base_deposit: float) -> float:
    """Calculate deposit based on renter's rating.

    High rating (>80) → 50% of base deposit
    Medium (50-80) → 100% of base deposit
    Low (<50) → 150% of base deposit
    """
    if renter_rating >= 80:
        return round(base_deposit * 0.5, 2)
    elif renter_rating >= 50:
        return round(base_deposit * 1.0, 2)
    else:
        return round(base_deposit * 1.5, 2)
