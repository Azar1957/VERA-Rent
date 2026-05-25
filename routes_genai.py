"""Routes for RAG chatbot and contract generation."""
from flask import Blueprint, request, jsonify, g
from auth import login_required, role_required
from service_rag import chat, index_all_equipment, semantic_search, save_chat_session, get_chat_session
from service_contracts import generate_contract, get_contract, list_contracts_for_order

genai_bp = Blueprint("genai", __name__, url_prefix="/api/genai")


# --- RAG Chatbot ---

@genai_bp.route("/chat", methods=["POST"])
@login_required
def chat_endpoint():
    """Ask the RAG chatbot about equipment."""
    data = request.get_json(silent=True) or {}
    query = data.get("query", "")
    if not query:
        return jsonify({"error": "query required"}), 400

    session_id = data.get("session_id", "")
    history = []
    if session_id:
        session = get_chat_session(g.current_user["sub"], session_id)
        if session:
            history = session.get("messages", [])

    result = chat(query, history=history, top_k=data.get("top_k", 5))

    # Save to session
    if session_id:
        history.append({"role": "user", "content": query})
        history.append({"role": "assistant", "content": result["answer"]})
        save_chat_session(g.current_user["sub"], session_id, history)

    return jsonify(result), 200


@genai_bp.route("/search", methods=["GET"])
def semantic_search_endpoint():
    """Semantic search over equipment catalog."""
    query = request.args.get("q", "")
    if not query:
        return jsonify({"error": "q parameter required"}), 400
    top_k = request.args.get("top_k", 5, type=int)
    results = semantic_search(query, top_k=top_k)
    return jsonify(results), 200


@genai_bp.route("/index", methods=["POST"])
@role_required("admin")
def index_catalog():
    """Re-index all equipment for vector search."""
    result = index_all_equipment()
    return jsonify(result), 200


# --- Contract Generation ---

@genai_bp.route("/contract", methods=["POST"])
@login_required
def create_contract():
    """Generate a contract draft for an order."""
    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")
    document_type = data.get("document_type", "rental_agreement")
    language = data.get("language", "en")

    if not order_id:
        return jsonify({"error": "order_id required"}), 400

    try:
        record = generate_contract(
            int(order_id), document_type, language,
            extra_context=data.get("extra_context")
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify(record), 201


@genai_bp.route("/contract/<int:contract_id>", methods=["GET"])
@login_required
def contract_detail(contract_id):
    record = get_contract(contract_id)
    if not record:
        return jsonify({"error": "not found"}), 404
    return jsonify(record), 200


@genai_bp.route("/contract/order/<int:order_id>", methods=["GET"])
@login_required
def contracts_by_order(order_id):
    records = list_contracts_for_order(order_id)
    return jsonify(records), 200
