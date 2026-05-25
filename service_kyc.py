"""KYC/KYB verification service.

In production this integrates with European identity verification providers
(Onfido, Sumsub, IDnow, etc.). This module provides the interface and
stores verification results in ^UserKYC global.
"""
import json
import datetime as dt
from db import gset, gget, next_id


KYC_STATUSES = ["pending", "in_review", "approved", "rejected", "expired"]


def submit_kyc(user_id: int, data: dict) -> dict:
    """Submit KYC/KYB verification request.

    data should contain:
      - document_type: 'passport' | 'id_card' | 'driver_license'
      - document_number: str
      - country: ISO country code
      - company_name: (for KYB)
      - company_reg_number: (for KYB)
    """
    kyc_id = next_id("UserKYC")
    record = {
        "id": kyc_id,
        "user_id": user_id,
        "status": "in_review",
        "document_type": data.get("document_type", ""),
        "document_number": data.get("document_number", ""),
        "country": data.get("country", ""),
        "company_name": data.get("company_name", ""),
        "company_reg_number": data.get("company_reg_number", ""),
        "submitted_at": dt.datetime.utcnow().isoformat(),
        "reviewed_at": None,
        "reviewer_notes": "",
        "provider_ref": "",  # external provider reference ID
    }
    gset("UserKYC", (str(user_id), str(kyc_id)), json.dumps(record, ensure_ascii=False))
    return record


def get_kyc_status(user_id: int) -> dict | None:
    """Get the latest KYC record for user."""
    from db import giter
    latest = None
    for key in giter("UserKYC", (str(user_id),)):
        raw = gget("UserKYC", (str(user_id), key))
        if raw:
            latest = json.loads(raw)
    return latest


def approve_kyc(user_id: int, kyc_id: int, notes: str = "") -> dict | None:
    """Admin approves KYC."""
    return _update_kyc_status(user_id, kyc_id, "approved", notes)


def reject_kyc(user_id: int, kyc_id: int, notes: str = "") -> dict | None:
    """Admin rejects KYC."""
    return _update_kyc_status(user_id, kyc_id, "rejected", notes)


def _update_kyc_status(user_id: int, kyc_id: int, status: str, notes: str) -> dict | None:
    raw = gget("UserKYC", (str(user_id), str(kyc_id)))
    if not raw:
        return None
    record = json.loads(raw)
    record["status"] = status
    record["reviewed_at"] = dt.datetime.utcnow().isoformat()
    record["reviewer_notes"] = notes
    gset("UserKYC", (str(user_id), str(kyc_id)), json.dumps(record, ensure_ascii=False))

    # Update user's kyc_status field
    from models import update_user
    update_user(user_id, {"kyc_status": status})

    return record


def simulate_provider_callback(user_id: int, kyc_id: int, result: str = "approved") -> dict | None:
    """Simulate an external KYC provider webhook callback (for dev/testing)."""
    if result == "approved":
        return approve_kyc(user_id, kyc_id, "Auto-approved by provider")
    else:
        return reject_kyc(user_id, kyc_id, f"Provider rejected: {result}")
