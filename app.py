"""VERA-Rent Portal – main Flask application."""
from flask import Flask, jsonify
from config import Config


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    # Register blueprints
    from routes_auth import auth_bp
    from routes_equipment import equipment_bp
    from routes_orders import orders_bp
    from routes_rating import rating_bp
    from routes_kyc import kyc_bp
    from routes_eidas import eidas_bp
    from routes_escrow import escrow_bp
    from routes_photos import photos_bp
    from routes_ai import ai_bp
    from routes_iot import iot_bp
    from routes_genai import genai_bp
    from routes_showcase import showcase_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(equipment_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(rating_bp)
    app.register_blueprint(kyc_bp)
    app.register_blueprint(eidas_bp)
    app.register_blueprint(escrow_bp)
    app.register_blueprint(photos_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(iot_bp)
    app.register_blueprint(genai_bp)
    app.register_blueprint(showcase_bp)

    # --- Core endpoints ---

    @app.route("/")
    def index():
        return jsonify({
            "service": "VERA-Rent Portal",
            "version": "1.0.0",
            "endpoints": {
                "auth": "/api/auth",
                "equipment": "/api/equipment",
                "showcase": "/api/v1/showcase",
                "orders": "/api/orders",
                "rating": "/api/rating",
                "kyc": "/api/kyc",
                "signing": "/api/signing",
                "escrow": "/api/escrow",
                "photos": "/api/photos",
                "ai": "/api/ai",
                "iot": "/api/iot",
                "genai": "/api/genai",
                "health": "/health",
            }
        })

    @app.route("/health")
    def health():
        try:
            from db import get_connection
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            cursor.close()
            iris_ok = result and result[0] == 1
        except Exception:
            iris_ok = False

        status = "healthy" if iris_ok else "degraded"
        return jsonify({"status": status, "iris_connected": iris_ok}), 200 if iris_ok else 503

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "not found"}), 404

    @app.errorhandler(500)
    def internal(_):
        return jsonify({"error": "internal server error"}), 500

    return app


if __name__ == "__main__":
    app = create_app()
    print("Starting VERA-Rent Portal v1.0.0...")
    print(f"Listening on {Config.APP_HOST}:{Config.APP_PORT}")
    app.run(host=Config.APP_HOST, port=Config.APP_PORT, debug=Config.DEBUG)
