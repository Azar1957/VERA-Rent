"""Computer Vision service for equipment damage detection.

Compares before/after rental photos to detect and classify damage.
Uses a CNN-based classifier (ONNX runtime for inference).

Damage types: scratch, dent, crack, chip
Severity levels: light, medium, critical
Equipment zones: bucket, tracks, cabin, boom, frame, hydraulics, other

In production, load a trained ONNX model. This module provides the full
interface with a simulation fallback for development.
"""
import json
import datetime as dt
import hashlib
import random
from db import gset, gget, giter, next_id

# Try to import ONNX runtime; fall back to simulation
try:
    import onnxruntime as ort
    ONNX_AVAILABLE = True
except ImportError:
    ONNX_AVAILABLE = False

DAMAGE_TYPES = ["scratch", "dent", "crack", "chip", "deformation", "paint_loss"]
SEVERITY_LEVELS = ["none", "light", "medium", "critical"]
EQUIPMENT_ZONES = ["bucket", "tracks", "cabin", "boom", "frame", "hydraulics", "blade", "tires", "other"]

# Path to ONNX model (set via env or config)
MODEL_PATH = "models/damage_detector.onnx"
_session = None


def _get_model_session():
    """Lazy-load ONNX inference session."""
    global _session
    if _session is None and ONNX_AVAILABLE:
        try:
            _session = ort.InferenceSession(MODEL_PATH)
        except Exception:
            _session = None
    return _session


def analyze_image(image_data: bytes) -> dict:
    """Analyze a single image for damage detection.

    Returns dict with detected damages and their metadata.
    In production, runs CNN inference. In dev, returns simulated results.
    """
    session = _get_model_session()

    if session is not None:
        return _run_onnx_inference(session, image_data)
    else:
        return _simulate_analysis(image_data)


def _run_onnx_inference(session, image_data: bytes) -> dict:
    """Run actual ONNX model inference on image data.

    Expected model input: preprocessed image tensor [1, 3, 224, 224]
    Expected model output: damage classification + bounding boxes
    """
    import numpy as np
    from PIL import Image
    import io

    # Preprocess image
    img = Image.open(io.BytesIO(image_data)).convert("RGB").resize((224, 224))
    arr = np.array(img).astype(np.float32) / 255.0
    arr = np.transpose(arr, (2, 0, 1))  # HWC -> CHW
    arr = np.expand_dims(arr, axis=0)    # Add batch dim

    input_name = session.get_inputs()[0].name
    outputs = session.run(None, {input_name: arr})

    # Parse model outputs (format depends on trained model)
    # Expected: [damage_probs, zone_probs, severity_probs, bbox_coords]
    damage_probs = outputs[0][0] if len(outputs) > 0 else []
    zone_probs = outputs[1][0] if len(outputs) > 1 else []
    severity_probs = outputs[2][0] if len(outputs) > 2 else []

    detections = []
    for i, prob in enumerate(damage_probs):
        if prob > 0.5 and i < len(DAMAGE_TYPES):
            zone_idx = int(np.argmax(zone_probs)) if len(zone_probs) > 0 else 0
            sev_idx = int(np.argmax(severity_probs)) if len(severity_probs) > 0 else 1
            detections.append({
                "damage_type": DAMAGE_TYPES[i],
                "confidence": float(prob),
                "zone": EQUIPMENT_ZONES[zone_idx] if zone_idx < len(EQUIPMENT_ZONES) else "other",
                "severity": SEVERITY_LEVELS[sev_idx] if sev_idx < len(SEVERITY_LEVELS) else "light",
            })

    return {
        "damages_detected": len(detections) > 0,
        "detections": detections,
        "overall_condition": _calculate_condition_score(detections),
    }


def _simulate_analysis(image_data: bytes) -> dict:
    """Simulate damage analysis for development/testing."""
    # Use image hash to produce deterministic but varied results
    h = hashlib.md5(image_data).hexdigest()
    seed = int(h[:8], 16)
    rng = random.Random(seed)

    num_damages = rng.choices([0, 0, 0, 1, 1, 2, 3], k=1)[0]
    detections = []
    for _ in range(num_damages):
        detections.append({
            "damage_type": rng.choice(DAMAGE_TYPES),
            "confidence": round(rng.uniform(0.55, 0.98), 2),
            "zone": rng.choice(EQUIPMENT_ZONES),
            "severity": rng.choice(["light", "medium", "critical"]),
        })

    return {
        "damages_detected": len(detections) > 0,
        "detections": detections,
        "overall_condition": _calculate_condition_score(detections),
        "simulated": True,
    }


def _calculate_condition_score(detections: list) -> float:
    """Calculate 0-100 condition score based on detections."""
    if not detections:
        return 100.0
    severity_penalty = {"light": 5, "medium": 15, "critical": 35}
    total_penalty = sum(severity_penalty.get(d["severity"], 10) for d in detections)
    return max(0.0, round(100.0 - total_penalty, 2))


def compare_before_after(before_images: list[bytes], after_images: list[bytes]) -> dict:
    """Compare sets of before/after images to detect new damage.

    Returns comparison report with new damages found after rental.
    """
    before_results = [analyze_image(img) for img in before_images]
    after_results = [analyze_image(img) for img in after_images]

    before_score = sum(r["overall_condition"] for r in before_results) / max(len(before_results), 1)
    after_score = sum(r["overall_condition"] for r in after_results) / max(len(after_results), 1)

    # Collect all damages from after that weren't in before
    before_damages = set()
    for r in before_results:
        for d in r["detections"]:
            before_damages.add((d["damage_type"], d["zone"]))

    new_damages = []
    for r in after_results:
        for d in r["detections"]:
            key = (d["damage_type"], d["zone"])
            if key not in before_damages:
                new_damages.append(d)

    return {
        "before_condition_avg": round(before_score, 2),
        "after_condition_avg": round(after_score, 2),
        "condition_delta": round(after_score - before_score, 2),
        "new_damages": new_damages,
        "new_damage_count": len(new_damages),
        "accuracy_score": round(after_score, 2),  # Used for Acc rating factor
    }


def run_inspection(equipment_id: int, order_id: int, stage: str,
                   photo_ids: list[int]) -> dict:
    """Run full inspection on uploaded photos and store results.

    Args:
        equipment_id: Equipment being inspected
        order_id: Related rental order
        stage: 'before_rental' | 'after_rental'
        photo_ids: List of photo IDs to analyze

    Returns inspection report stored in ^EquipmentDamage
    """
    from service_photos import get_photo_data

    images = []
    for pid in photo_ids:
        data = get_photo_data(pid)
        if data:
            images.append(data)

    # Analyze all images
    analyses = [analyze_image(img) for img in images]

    all_damages = []
    for a in analyses:
        all_damages.extend(a["detections"])

    condition_scores = [a["overall_condition"] for a in analyses]
    avg_condition = sum(condition_scores) / max(len(condition_scores), 1)

    inspection_id = next_id("EquipmentDamage")
    report = {
        "id": inspection_id,
        "equipment_id": equipment_id,
        "order_id": order_id,
        "stage": stage,
        "photo_ids": photo_ids,
        "damages": all_damages,
        "damage_count": len(all_damages),
        "condition_score": round(avg_condition, 2),
        "inspected_at": dt.datetime.utcnow().isoformat(),
    }

    # Store in ^EquipmentDamage(equipment_id, inspection_id)
    gset("EquipmentDamage", (str(equipment_id), str(inspection_id)),
         json.dumps(report, ensure_ascii=False))

    return report


def get_inspection(equipment_id: int, inspection_id: int) -> dict | None:
    raw = gget("EquipmentDamage", (str(equipment_id), str(inspection_id)))
    return json.loads(raw) if raw else None


def list_inspections(equipment_id: int) -> list[dict]:
    results = []
    for key in giter("EquipmentDamage", (str(equipment_id),)):
        raw = gget("EquipmentDamage", (str(equipment_id), key))
        if raw:
            results.append(json.loads(raw))
    return results


def compare_inspections(equipment_id: int, before_id: int, after_id: int) -> dict:
    """Compare two stored inspections for the same equipment."""
    before = get_inspection(equipment_id, before_id)
    after = get_inspection(equipment_id, after_id)

    if not before or not after:
        raise ValueError("Inspection(s) not found")

    before_damage_keys = set((d["damage_type"], d["zone"]) for d in before.get("damages", []))
    new_damages = [d for d in after.get("damages", [])
                   if (d["damage_type"], d["zone"]) not in before_damage_keys]

    return {
        "equipment_id": equipment_id,
        "before_inspection_id": before_id,
        "after_inspection_id": after_id,
        "before_condition": before.get("condition_score", 100),
        "after_condition": after.get("condition_score", 100),
        "condition_delta": round(
            after.get("condition_score", 100) - before.get("condition_score", 100), 2),
        "new_damages": new_damages,
        "new_damage_count": len(new_damages),
        "accuracy_score": after.get("condition_score", 100),
    }
