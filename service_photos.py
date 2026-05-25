"""Photo upload service for equipment inspection.

Stores photos in IRIS globals as base64 or references to external storage.
Supports before/after comparison for damage detection.
"""
import json
import datetime as dt
import base64
import hashlib
from db import gset, gget, giter, next_id


def upload_photo(equipment_id: int, order_id: int | None, stage: str,
                 photo_data: bytes, filename: str = "", metadata: dict = None) -> dict:
    """Upload a photo for equipment.

    Args:
        equipment_id: Equipment ID
        order_id: Related order (None for listing photos)
        stage: 'listing' | 'before_rental' | 'after_rental'
        photo_data: Raw image bytes
        filename: Original filename
        metadata: Extra info (angle, description, etc.)
    """
    photo_id = next_id("Photo")
    photo_hash = hashlib.sha256(photo_data).hexdigest()

    record = {
        "id": photo_id,
        "equipment_id": equipment_id,
        "order_id": order_id,
        "stage": stage,
        "filename": filename,
        "hash": photo_hash,
        "size_bytes": len(photo_data),
        "metadata": metadata or {},
        "uploaded_at": dt.datetime.utcnow().isoformat(),
    }

    # Store metadata
    gset("Photo", (str(photo_id),), json.dumps(record, ensure_ascii=False))
    # Store binary data
    gset("PhotoBlob", (str(photo_id),), base64.b64encode(photo_data).decode())
    # Index: equipment → photos
    gset("PhotoIdx", (str(equipment_id), stage, str(photo_id)), str(photo_id))

    return record


def get_photo_metadata(photo_id: int) -> dict | None:
    raw = gget("Photo", (str(photo_id),))
    return json.loads(raw) if raw else None


def get_photo_data(photo_id: int) -> bytes | None:
    raw = gget("PhotoBlob", (str(photo_id),))
    if not raw:
        return None
    return base64.b64decode(raw)


def list_photos_for_equipment(equipment_id: int, stage: str = None) -> list[dict]:
    """List photo metadata for an equipment, optionally filtered by stage."""
    results = []
    stages = [stage] if stage else ["listing", "before_rental", "after_rental"]
    for s in stages:
        for key in giter("PhotoIdx", (str(equipment_id), s)):
            meta = get_photo_metadata(int(key))
            if meta:
                results.append(meta)
    return results


def list_photos_for_order(order_id: int) -> list[dict]:
    """List all photos associated with a specific order."""
    results = []
    for key in giter("Photo"):
        if key.startswith("__"):
            continue
        raw = gget("Photo", (key,))
        if raw:
            rec = json.loads(raw)
            if rec.get("order_id") == order_id:
                results.append(rec)
    return results
