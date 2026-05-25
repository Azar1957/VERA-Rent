"""eIDAS electronic signature service.

Integrates with Qualified Trust Service Providers (QTSP) for legally binding
electronic signatures per EU Regulation 910/2014.

Supported operations:
- Create signing request
- Store signed documents (PDF) in IRIS
- Verify signature validity

In production, connects to Signicat, Dokobit, or eSignAnyWhere APIs.
"""
import json
import hashlib
import datetime as dt
from db import gset, gget, giter, next_id


SIGNING_STATUSES = ["pending", "sent", "signed", "rejected", "expired"]


def create_signing_request(order_id: int, document_type: str, signers: list[int], pdf_content: bytes = b"") -> dict:
    """Create a new document signing request.

    Args:
        order_id: Related rental order
        document_type: 'rental_agreement' | 'handover_act' | 'return_act'
        signers: list of user IDs who must sign
        pdf_content: PDF bytes (optional, can be set later)
    """
    sig_id = next_id("Signature")
    doc_hash = hashlib.sha256(pdf_content).hexdigest() if pdf_content else ""

    record = {
        "id": sig_id,
        "order_id": order_id,
        "document_type": document_type,
        "status": "pending",
        "signers": signers,
        "signatures_collected": [],
        "document_hash": doc_hash,
        "provider_ref": "",  # QTSP reference
        "created_at": dt.datetime.utcnow().isoformat(),
        "completed_at": None,
    }

    gset("Signature", (str(sig_id),), json.dumps(record, ensure_ascii=False))

    # Store PDF blob separately if provided
    if pdf_content:
        gset("SignaturePDF", (str(sig_id),), pdf_content.hex())

    return record


def get_signing_request(sig_id: int) -> dict | None:
    raw = gget("Signature", (str(sig_id),))
    if not raw:
        return None
    return json.loads(raw)


def sign_document(sig_id: int, user_id: int, signature_data: str = "") -> dict | None:
    """Record a user's signature on a document.

    In production, signature_data comes from the QTSP after QES verification.
    """
    raw = gget("Signature", (str(sig_id),))
    if not raw:
        return None
    record = json.loads(raw)

    if user_id not in record["signers"]:
        raise ValueError("User is not a designated signer")

    already_signed = [s["user_id"] for s in record["signatures_collected"]]
    if user_id in already_signed:
        raise ValueError("User already signed")

    record["signatures_collected"].append({
        "user_id": user_id,
        "signed_at": dt.datetime.utcnow().isoformat(),
        "signature_ref": signature_data or f"sig_{user_id}_{sig_id}",
    })

    # Check if all signers have signed
    if len(record["signatures_collected"]) == len(record["signers"]):
        record["status"] = "signed"
        record["completed_at"] = dt.datetime.utcnow().isoformat()
    else:
        record["status"] = "sent"

    gset("Signature", (str(sig_id),), json.dumps(record, ensure_ascii=False))
    return record


def get_signed_pdf(sig_id: int) -> bytes | None:
    """Retrieve stored signed PDF."""
    raw = gget("SignaturePDF", (str(sig_id),))
    if not raw:
        return None
    return bytes.fromhex(raw)


def list_signatures_for_order(order_id: int) -> list[dict]:
    """List all signing requests for an order."""
    results = []
    for key in giter("Signature"):
        if key.startswith("__"):
            continue
        raw = gget("Signature", (key,))
        if raw:
            rec = json.loads(raw)
            if rec.get("order_id") == order_id:
                results.append(rec)
    return results


def verify_document_integrity(sig_id: int, pdf_content: bytes) -> bool:
    """Verify that PDF content matches the stored hash."""
    record = get_signing_request(sig_id)
    if not record:
        return False
    current_hash = hashlib.sha256(pdf_content).hexdigest()
    return current_hash == record.get("document_hash", "")
