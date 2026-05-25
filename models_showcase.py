"""Showcase (Витрина) models – extended equipment with images, specs, geo-search.

Global layout:
─────────────
^Equipment(id)         = JSON {owner_id, title, category, description, ...full specs...}
^EquipmentImages(equip_id, image_id) = JSON {file_path, angle, sort_order, is_main, width, height, upload_date, cv_score}
^EqCatPrice(category, price_day, equip_id) = ""   -- index for category+price search
^EqGeohash(geohash6, equip_id) = ""               -- geo-spatial index
^EqWordIndex(word, equip_id) = weight              -- full-text inverted index
^EqYear(year, equip_id) = ""                       -- year filter index
^EqActive(equip_id) = ""                           -- active equipment index
"""

import json
import math
import datetime as dt
from typing import Optional

from db import gset, gget, gkill, giter, next_id


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CATEGORIES = [
    "excavator", "loader", "bulldozer", "crane", "dump_truck",
    "vibroplate", "aerial_platform", "generator", "concrete_mixer",
    "roller", "grader", "telehandler", "mini_excavator", "other"
]

ENGINE_TYPES = ["diesel", "electric", "hybrid", "hydrogen"]

ANGLE_TYPES = ["front", "rear", "left", "right", "cabin", "bucket", "panel", "tires", "label", "other"]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now() -> str:
    return dt.datetime.utcnow().isoformat()


def _store(global_name: str, subscripts: tuple, data: dict):
    gset(global_name, subscripts, json.dumps(data, ensure_ascii=False))


def _load(global_name: str, subscripts: tuple) -> dict | None:
    raw = gget(global_name, subscripts)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None


def _delete(global_name: str, subscripts: tuple):
    gkill(global_name, subscripts)


# ---------------------------------------------------------------------------
# Geohash utilities
# ---------------------------------------------------------------------------

BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"


def encode_geohash(lat: float, lon: float, precision: int = 6) -> str:
    """Encode lat/lon to geohash string with given precision."""
    lat_range = [-90.0, 90.0]
    lon_range = [-180.0, 180.0]
    geohash = []
    bits = [16, 8, 4, 2, 1]
    bit = 0
    ch = 0
    even = True

    while len(geohash) < precision:
        if even:
            mid = (lon_range[0] + lon_range[1]) / 2
            if lon > mid:
                ch |= bits[bit]
                lon_range[0] = mid
            else:
                lon_range[1] = mid
        else:
            mid = (lat_range[0] + lat_range[1]) / 2
            if lat > mid:
                ch |= bits[bit]
                lat_range[0] = mid
            else:
                lat_range[1] = mid
        even = not even
        if bit < 4:
            bit += 1
        else:
            geohash.append(BASE32[ch])
            bit = 0
            ch = 0

    return "".join(geohash)


def geohash_neighbors(geohash: str) -> list:
    """Get all 8 neighbors + self for a geohash (simplified)."""
    # For search radius we return the geohash itself and its neighbors
    # Simplified: decode center, offset by cell size, re-encode
    # For production use a proper library; here we approximate
    return [geohash]  # Simplified – in production expand to 9 cells


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in km."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


# ---------------------------------------------------------------------------
# Full-text index helpers
# ---------------------------------------------------------------------------

STOP_WORDS = {"и", "в", "на", "с", "по", "для", "от", "до", "из", "к", "о", "а", "но",
              "the", "a", "an", "in", "on", "at", "for", "to", "of", "is", "it", "and", "or",
              "der", "die", "das", "ein", "eine", "und", "in", "von", "zu", "mit", "für"}


def _tokenize(text: str) -> list:
    """Simple tokenizer: lowercase, split by non-alpha, filter short/stop words."""
    import re
    words = re.findall(r'[a-zA-Zа-яА-ЯёЁäöüÄÖÜß0-9]+', text.lower())
    return [w for w in words if len(w) >= 3 and w not in STOP_WORDS]


def _index_text(equip_id: int, text: str):
    """Add words from text to inverted index."""
    tokens = _tokenize(text)
    for token in set(tokens):
        weight = tokens.count(token)
        gset("EqWordIndex", (token, str(equip_id)), str(weight))


def _remove_text_index(equip_id: int, text: str):
    """Remove words from inverted index for given equipment."""
    tokens = _tokenize(text)
    for token in set(tokens):
        try:
            gkill("EqWordIndex", (token, str(equip_id)))
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Equipment CRUD (extended for Showcase)
# ---------------------------------------------------------------------------

def create_equipment_showcase(owner_id: int, data: dict) -> dict:
    """Create equipment with full showcase fields."""
    eid = next_id("Equipment")
    
    lat = float(data.get("lat", 0.0))
    lon = float(data.get("lon", 0.0))
    geohash6 = encode_geohash(lat, lon, 6) if (lat != 0 or lon != 0) else ""
    
    equip = {
        "id": eid,
        "owner_id": owner_id,
        "title": data.get("title", "")[:100],
        "category": data.get("category", "other"),
        "engine_type": data.get("engine_type", "diesel"),
        "description": data.get("description", "")[:5000],
        "year": int(data.get("year", 0)),
        "hours": int(data.get("hours", 0)),
        "weight_kg": int(data.get("weight_kg", 0)),
        "power_kw": int(data.get("power_kw", 0)),
        "depth_capacity": float(data.get("depth_capacity", 0)),
        "has_gps": bool(data.get("has_gps", False)),
        "has_telematics": bool(data.get("has_telematics", False)),
        "certificates": data.get("certificates", []),
        # Pricing
        "price_hour": float(data.get("price_hour", 0)),
        "price_day": float(data.get("price_day", 0)),
        "price_week": float(data.get("price_week", 0)),
        "price_month": float(data.get("price_month", 0)),
        "deposit": float(data.get("deposit", 0)),
        "delivery": data.get("delivery", "negotiable"),  # included / separate / negotiable
        "delivery_radius_km": int(data.get("delivery_radius_km", 100)),
        # Location
        "location": data.get("location", ""),
        "lat": lat,
        "lon": lon,
        "geohash6": geohash6,
        # Status
        "status": data.get("status", "draft"),  # draft / active / paused / archived
        "is_active": False,  # becomes True on publish
        # Extras
        "video_url": data.get("video_url", ""),
        "features": data.get("features", ""),
        "special_conditions": data.get("special_conditions", ""),
        "insurance_included": bool(data.get("insurance_included", False)),
        # Meta
        "main_image": "",
        "image_count": 0,
        "view_count": 0,
        "created_at": _now(),
        "updated_at": _now(),
        # Legacy compatibility
        "type": data.get("category", data.get("type", "other")),
        "hourly_rate": float(data.get("price_hour", data.get("hourly_rate", 0))),
        "daily_rate": float(data.get("price_day", data.get("daily_rate", 0))),
        "monthly_rate": float(data.get("price_month", data.get("monthly_rate", 0))),
        "photos": [],
    }
    
    _store("Equipment", (str(eid),), equip)
    
    # Build indexes
    _update_indexes(equip)
    
    return equip


def update_equipment_showcase(equip_id: int, updates: dict) -> dict | None:
    """Update equipment with index maintenance."""
    equip = _load("Equipment", (str(equip_id),))
    if not equip:
        return None
    
    # Remove old indexes
    _remove_indexes(equip)
    
    # Apply updates (protect certain fields)
    protected = {"id", "owner_id", "created_at"}
    for k, v in updates.items():
        if k not in protected:
            equip[k] = v
    
    equip["updated_at"] = _now()
    
    # Recalculate geohash if location changed
    if "lat" in updates or "lon" in updates:
        lat = float(equip.get("lat", 0))
        lon = float(equip.get("lon", 0))
        equip["geohash6"] = encode_geohash(lat, lon, 6) if (lat != 0 or lon != 0) else ""
    
    # Legacy compatibility
    if "category" in updates:
        equip["type"] = updates["category"]
    if "price_day" in updates:
        equip["daily_rate"] = float(updates["price_day"])
    if "price_hour" in updates:
        equip["hourly_rate"] = float(updates["price_hour"])
    if "price_month" in updates:
        equip["monthly_rate"] = float(updates["price_month"])
    
    _store("Equipment", (str(equip_id),), equip)
    
    # Rebuild indexes
    _update_indexes(equip)
    
    return equip


def publish_equipment(equip_id: int) -> dict | None:
    """Publish equipment (make active on showcase)."""
    equip = _load("Equipment", (str(equip_id),))
    if not equip:
        return None
    
    # Check minimum requirements
    if equip.get("image_count", 0) < 3:
        return None  # Need at least 3 images
    
    equip["status"] = "active"
    equip["is_active"] = True
    equip["updated_at"] = _now()
    _store("Equipment", (str(equip_id),), equip)
    
    # Update active index
    gset("EqActive", (str(equip_id),), "1")
    
    return equip


def get_equipment_showcase(equip_id: int) -> dict | None:
    """Get equipment with images."""
    equip = _load("Equipment", (str(equip_id),))
    if not equip or not isinstance(equip, dict):
        return None
    
    # Increment view count
    equip["view_count"] = equip.get("view_count", 0) + 1
    _store("Equipment", (str(equip_id),), equip)
    
    # Load images
    equip["images"] = list_equipment_images(equip_id)
    
    return equip


def list_equipment_showcase(
    category: str = "",
    min_price: float = 0,
    max_price: float = 0,
    min_year: int = 0,
    location: str = "",
    lat: float = 0,
    lon: float = 0,
    radius_km: int = 0,
    search_query: str = "",
    sort_by: str = "created_at",
    sort_order: str = "desc",
    has_gps: Optional[bool] = None,
    has_telematics: Optional[bool] = None,
    offset: int = 0,
    limit: int = 20,
    owner_id: int = 0,
    status: str = "",
) -> dict:
    """Advanced search with filtering, sorting, pagination."""
    
    # Get all equipment (in production would use indexes)
    all_items = []
    for key in giter("Equipment"):
        if key.startswith("__"):
            continue
        item = _load("Equipment", (key,))
        if item:
            all_items.append(item)
    
    # Filter
    filtered = []
    for eq in all_items:
        # Owner filter (for "my equipment")
        if owner_id and eq.get("owner_id") != owner_id:
            continue
        
        # Status filter
        if status:
            if eq.get("status") != status:
                continue
        elif not owner_id:
            # Public view: only active
            if not eq.get("is_active", False) and eq.get("status") != "available":
                # Legacy compatibility: "available" status = active
                if eq.get("status") != "available":
                    continue
        
        # Category filter
        if category and eq.get("category", eq.get("type", "")) != category:
            continue
        
        # Price filter
        price = eq.get("price_day", eq.get("daily_rate", 0))
        if min_price and price < min_price:
            continue
        if max_price and price > max_price:
            continue
        
        # Year filter
        if min_year and eq.get("year", 0) < min_year:
            continue
        
        # Location text filter
        if location and location.lower() not in eq.get("location", "").lower():
            continue
        
        # Geo filter (radius)
        if radius_km > 0 and lat != 0 and lon != 0:
            eq_lat = eq.get("lat", 0)
            eq_lon = eq.get("lon", 0)
            if eq_lat == 0 and eq_lon == 0:
                continue
            dist = haversine_km(lat, lon, eq_lat, eq_lon)
            if dist > radius_km:
                continue
            eq["_distance_km"] = round(dist, 1)
        
        # Boolean filters
        if has_gps is not None and eq.get("has_gps") != has_gps:
            continue
        if has_telematics is not None and eq.get("has_telematics") != has_telematics:
            continue
        
        # Full-text search
        if search_query:
            query_tokens = _tokenize(search_query)
            text = f"{eq.get('title', '')} {eq.get('description', '')} {eq.get('category', '')} {eq.get('type', '')} {eq.get('location', '')}"
            eq_tokens = _tokenize(text)
            if not all(any(qt in et for et in eq_tokens) for qt in query_tokens):
                continue
        
        filtered.append(eq)
    
    # Sort
    sort_key_map = {
        "price_asc": lambda x: x.get("price_day", x.get("daily_rate", 0)),
        "price_desc": lambda x: -x.get("price_day", x.get("daily_rate", 0)),
        "year_desc": lambda x: -x.get("year", 0),
        "year_asc": lambda x: x.get("year", 0),
        "created_at": lambda x: x.get("created_at", ""),
        "views": lambda x: -x.get("view_count", 0),
        "distance": lambda x: x.get("_distance_km", 99999),
    }
    
    if sort_by in sort_key_map:
        reverse = sort_order == "desc" and sort_by not in ("price_asc", "price_desc", "year_desc", "year_asc", "distance")
        filtered.sort(key=sort_key_map[sort_by], reverse=reverse)
    else:
        filtered.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    total = len(filtered)
    items = filtered[offset:offset + limit]
    
    # Add images preview (main image only for list)
    for item in items:
        if not item.get("main_image"):
            images = list_equipment_images(item["id"])
            if images:
                item["main_image"] = images[0].get("url", images[0].get("file_path", ""))
    
    return {
        "items": items,
        "total": total,
        "offset": offset,
        "limit": limit,
        "has_more": (offset + limit) < total,
    }


def compare_equipment(ids: list) -> list:
    """Get multiple equipment items for comparison."""
    results = []
    for eid in ids[:4]:  # Max 4 items
        eq = get_equipment_showcase(eid)
        if eq:
            results.append(eq)
    return results


# ---------------------------------------------------------------------------
# Image management
# ---------------------------------------------------------------------------

def add_equipment_image(equip_id: int, image_data: dict) -> dict | None:
    """Add image metadata to equipment."""
    equip = _load("Equipment", (str(equip_id),))
    if not equip:
        return None
    
    image_id = next_id("EquipmentImages")
    
    # Determine if this should be main image
    existing_images = list_equipment_images(equip_id)
    is_main = len(existing_images) == 0
    
    image = {
        "id": image_id,
        "equipment_id": equip_id,
        "file_path": image_data.get("file_path", ""),
        "url": image_data.get("url", ""),
        "angle": image_data.get("angle", "other"),
        "sort_order": image_data.get("sort_order", len(existing_images)),
        "is_main": is_main,
        "width": image_data.get("width", 0),
        "height": image_data.get("height", 0),
        "original_filename": image_data.get("original_filename", ""),
        "file_size": image_data.get("file_size", 0),
        "upload_date": _now(),
        "cv_score": image_data.get("cv_score", 0),
    }
    
    _store("EquipmentImages", (str(equip_id), str(image_id)), image)
    
    # Update equipment image count and main image
    equip["image_count"] = len(existing_images) + 1
    if is_main:
        equip["main_image"] = image.get("url", image.get("file_path", ""))
    
    # Update photos list for legacy compatibility
    photos = equip.get("photos", [])
    photos.append(image.get("url", image.get("file_path", "")))
    equip["photos"] = photos
    
    _store("Equipment", (str(equip_id),), equip)
    
    return image


def delete_equipment_image(equip_id: int, image_id: int) -> bool:
    """Delete image from equipment."""
    image = _load("EquipmentImages", (str(equip_id), str(image_id)))
    if not image:
        return False
    
    _delete("EquipmentImages", (str(equip_id), str(image_id)))
    
    # Update equipment
    equip = _load("Equipment", (str(equip_id),))
    if equip:
        equip["image_count"] = max(0, equip.get("image_count", 1) - 1)
        
        # If deleted main image, set new main
        if image.get("is_main"):
            remaining = list_equipment_images(equip_id)
            if remaining:
                remaining[0]["is_main"] = True
                _store("EquipmentImages", (str(equip_id), str(remaining[0]["id"])), remaining[0])
                equip["main_image"] = remaining[0].get("url", remaining[0].get("file_path", ""))
            else:
                equip["main_image"] = ""
        
        # Update photos list
        url = image.get("url", image.get("file_path", ""))
        photos = equip.get("photos", [])
        if url in photos:
            photos.remove(url)
        equip["photos"] = photos
        
        _store("Equipment", (str(equip_id),), equip)
    
    return True


def reorder_equipment_images(equip_id: int, image_orders: list) -> list:
    """Reorder images. image_orders = [{id: X, sort_order: Y, is_main: bool}, ...]"""
    equip = _load("Equipment", (str(equip_id),))
    if not equip:
        return []
    
    for item in image_orders:
        img_id = item.get("id")
        image = _load("EquipmentImages", (str(equip_id), str(img_id)))
        if image:
            image["sort_order"] = item.get("sort_order", image["sort_order"])
            image["is_main"] = item.get("is_main", False)
            _store("EquipmentImages", (str(equip_id), str(img_id)), image)
            
            if item.get("is_main"):
                equip["main_image"] = image.get("url", image.get("file_path", ""))
    
    _store("Equipment", (str(equip_id),), equip)
    return list_equipment_images(equip_id)


def list_equipment_images(equip_id: int) -> list:
    """List all images for equipment, sorted by sort_order."""
    images = []
    for key in giter("EquipmentImages", (str(equip_id),)):
        img = _load("EquipmentImages", (str(equip_id), key))
        if img:
            images.append(img)
    images.sort(key=lambda x: x.get("sort_order", 0))
    return images


# ---------------------------------------------------------------------------
# Index management
# ---------------------------------------------------------------------------

def _update_indexes(equip: dict):
    """Create/update all indexes for equipment."""
    eid = str(equip["id"])
    
    # Category + Price index
    category = equip.get("category", equip.get("type", "other"))
    price = int(equip.get("price_day", equip.get("daily_rate", 0)))
    gset("EqCatPrice", (category, str(price).zfill(10), eid), "")
    
    # Year index
    year = equip.get("year", 0)
    if year:
        gset("EqYear", (str(year), eid), "")
    
    # Geohash index
    geohash = equip.get("geohash6", "")
    if geohash:
        gset("EqGeohash", (geohash, eid), "")
    
    # Active index
    if equip.get("is_active") or equip.get("status") == "available":
        gset("EqActive", (eid,), "1")
    
    # Full-text index
    text = f"{equip.get('title', '')} {equip.get('description', '')} {equip.get('location', '')} {equip.get('features', '')}"
    _index_text(equip["id"], text)


def _remove_indexes(equip: dict):
    """Remove all indexes for equipment."""
    eid = str(equip["id"])
    
    category = equip.get("category", equip.get("type", "other"))
    price = int(equip.get("price_day", equip.get("daily_rate", 0)))
    
    try:
        gkill("EqCatPrice", (category, str(price).zfill(10), eid))
    except Exception:
        pass
    
    year = equip.get("year", 0)
    if year:
        try:
            gkill("EqYear", (str(year), eid))
        except Exception:
            pass
    
    geohash = equip.get("geohash6", "")
    if geohash:
        try:
            gkill("EqGeohash", (geohash, eid))
        except Exception:
            pass
    
    try:
        gkill("EqActive", (eid,))
    except Exception:
        pass
    
    text = f"{equip.get('title', '')} {equip.get('description', '')} {equip.get('location', '')} {equip.get('features', '')}"
    _remove_text_index(equip["id"], text)
