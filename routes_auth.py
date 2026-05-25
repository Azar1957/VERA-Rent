"""Auth routes – register, login, 2FA (TOTP)."""
from flask import Blueprint, request, jsonify, g
from models import create_user, authenticate_user, get_user_by_email, get_user, update_user, _load
from auth import generate_token, login_required
from service_totp import generate_totp_secret, get_totp_uri, generate_qr_base64, verify_totp

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip()
    password = data.get("password", "")
    role = data.get("role", "renter")
    company = data.get("company", "")

    if not email or not password:
        return jsonify({"error": "email and password required"}), 400
    if role not in ("renter", "owner"):
        return jsonify({"error": "role must be 'renter' or 'owner'"}), 400
    if get_user_by_email(email):
        return jsonify({"error": "email already registered"}), 409

    user = create_user(email, password, role, company)
    token = generate_token(user)
    return jsonify({"user": user, "token": token}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "")
    password = data.get("password", "")
    totp_code = data.get("totp_code", "")

    user = authenticate_user(email, password)
    if user is None:
        return jsonify({"error": "invalid credentials"}), 401

    # Check if 2FA is enabled
    full_user = _load("User", user["id"])
    if full_user and full_user.get("totp_secret"):
        if not totp_code:
            return jsonify({"error": "2FA code required", "requires_2fa": True}), 401
        if not verify_totp(full_user["totp_secret"], totp_code):
            return jsonify({"error": "invalid 2FA code"}), 401

    token = generate_token(user)
    return jsonify({"user": user, "token": token}), 200


@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    user = get_user(g.current_user["sub"])
    if not user:
        return jsonify({"error": "user not found"}), 404
    return jsonify(user), 200


# --- 2FA TOTP endpoints ---

@auth_bp.route("/2fa/setup", methods=["POST"])
@login_required
def setup_2fa():
    """Generate TOTP secret and QR code for user to scan."""
    user_id = g.current_user["sub"]
    email = g.current_user["email"]

    secret = generate_totp_secret()
    uri = get_totp_uri(secret, email)
    qr_base64 = generate_qr_base64(uri)

    # Store secret (not yet activated until verified)
    update_user(user_id, {"totp_secret_pending": secret})

    return jsonify({
        "secret": secret,
        "uri": uri,
        "qr_code_base64": qr_base64,
        "message": "Scan QR code with authenticator app, then verify with /2fa/verify"
    }), 200


@auth_bp.route("/2fa/verify", methods=["POST"])
@login_required
def verify_2fa():
    """Verify TOTP code to activate 2FA."""
    user_id = g.current_user["sub"]
    data = request.get_json(silent=True) or {}
    code = data.get("code", "")

    full_user = _load("User", user_id)
    if not full_user:
        return jsonify({"error": "user not found"}), 404

    pending_secret = full_user.get("totp_secret_pending", "")
    if not pending_secret:
        return jsonify({"error": "no pending 2FA setup, call /2fa/setup first"}), 400

    if not verify_totp(pending_secret, code):
        return jsonify({"error": "invalid code"}), 400

    # Activate 2FA
    update_user(user_id, {"totp_secret": pending_secret, "totp_secret_pending": ""})
    return jsonify({"message": "2FA activated successfully"}), 200


@auth_bp.route("/2fa/disable", methods=["POST"])
@login_required
def disable_2fa():
    """Disable 2FA (requires current TOTP code)."""
    user_id = g.current_user["sub"]
    data = request.get_json(silent=True) or {}
    code = data.get("code", "")

    full_user = _load("User", user_id)
    if not full_user or not full_user.get("totp_secret"):
        return jsonify({"error": "2FA not enabled"}), 400

    if not verify_totp(full_user["totp_secret"], code):
        return jsonify({"error": "invalid code"}), 400

    update_user(user_id, {"totp_secret": ""})
    return jsonify({"message": "2FA disabled"}), 200
