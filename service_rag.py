"""RAG (Retrieval-Augmented Generation) chatbot service.

Provides intelligent Q&A about equipment specifications using:
- Vector embeddings stored in IRIS (EMBEDDING type)
- Semantic search over equipment descriptions
- LLM-based answer generation (OpenAI API or local model)

Architecture:
1. Equipment descriptions are vectorized and stored in ^Embeddings
2. User query is vectorized → cosine similarity search → top-K results
3. Retrieved context + query → LLM generates answer
"""
import json
import math
import datetime as dt
from db import gset, gget, giter, next_id
from config import Config

# Try OpenAI for embeddings and chat; fall back to simple TF-IDF
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

import os
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_DIM = 1536


# -----------------------------------------------------------------------
# Embedding generation
# -----------------------------------------------------------------------

def generate_embedding(text: str) -> list[float]:
    """Generate embedding vector for text.

    Uses OpenAI embeddings API if available, otherwise falls back to
    a simple bag-of-words hash-based pseudo-embedding for development.
    """
    if OPENAI_AVAILABLE and OPENAI_API_KEY:
        return _openai_embedding(text)
    else:
        return _fallback_embedding(text)


def _openai_embedding(text: str) -> list[float]:
    """Generate embedding via OpenAI API."""
    client = openai.OpenAI(api_key=OPENAI_API_KEY)
    response = client.embeddings.create(input=text, model=EMBEDDING_MODEL)
    return response.data[0].embedding


def _fallback_embedding(text: str, dim: int = 128) -> list[float]:
    """Simple hash-based pseudo-embedding for development without OpenAI.

    NOT suitable for production – just provides consistent vectors for testing.
    """
    import hashlib
    tokens = text.lower().split()
    vector = [0.0] * dim
    for token in tokens:
        h = hashlib.md5(token.encode()).hexdigest()
        for i in range(dim):
            byte_val = int(h[(i * 2) % 32:(i * 2) % 32 + 2], 16)
            vector[i] += (byte_val - 128) / 128.0
    # Normalize
    magnitude = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [v / magnitude for v in vector]


# -----------------------------------------------------------------------
# Vector storage and search
# -----------------------------------------------------------------------

def index_equipment(equipment_id: int, text: str):
    """Generate embedding for equipment description and store it."""
    embedding = generate_embedding(text)
    record = {
        "equipment_id": equipment_id,
        "text": text[:2000],  # truncate for storage
        "embedding": embedding,
        "indexed_at": dt.datetime.utcnow().isoformat(),
    }
    gset("Embeddings", (str(equipment_id),), json.dumps(record))


def index_all_equipment():
    """Index all equipment in the catalog."""
    from models import list_equipment
    all_eq = list_equipment()
    indexed = 0
    for eq in all_eq:
        text = f"{eq.get('title', '')} | Type: {eq.get('type', '')} | " \
               f"{eq.get('description', '')} | Location: {eq.get('location', '')}"
        index_equipment(eq["id"], text)
        indexed += 1
    return {"indexed": indexed}


def semantic_search(query: str, top_k: int = 5) -> list[dict]:
    """Search equipment by semantic similarity to query."""
    query_embedding = generate_embedding(query)
    results = []

    for key in giter("Embeddings"):
        if key.startswith("__"):
            continue
        raw = gget("Embeddings", (key,))
        if not raw:
            continue
        record = json.loads(raw)
        stored_embedding = record.get("embedding", [])
        if not stored_embedding:
            continue

        score = _cosine_similarity(query_embedding, stored_embedding)
        results.append({
            "equipment_id": record["equipment_id"],
            "text": record["text"],
            "score": round(score, 4),
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if len(a) != len(b):
        # Different dims (fallback vs openai) – return 0
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a)) or 1.0
    mag_b = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (mag_a * mag_b)


# -----------------------------------------------------------------------
# Chat / Answer generation
# -----------------------------------------------------------------------

def chat(query: str, history: list[dict] = None, top_k: int = 5) -> dict:
    """RAG chat: retrieve relevant equipment info, then generate answer."""
    # 1. Retrieve relevant context
    search_results = semantic_search(query, top_k=top_k)
    context = "\n".join([f"- {r['text']}" for r in search_results])

    # 2. Generate answer
    if OPENAI_AVAILABLE and OPENAI_API_KEY:
        answer = _openai_chat(query, context, history)
    else:
        answer = _fallback_chat(query, context, search_results)

    return {
        "query": query,
        "answer": answer,
        "sources": search_results,
        "timestamp": dt.datetime.utcnow().isoformat(),
    }


def _openai_chat(query: str, context: str, history: list[dict] = None) -> str:
    """Generate answer using OpenAI Chat API."""
    client = openai.OpenAI(api_key=OPENAI_API_KEY)

    system_prompt = (
        "You are VERA-Rent assistant, helping users find and understand "
        "construction equipment available for rent. Answer based on the "
        "provided equipment catalog context. Be concise and helpful. "
        "If the information is not in the context, say so."
    )

    messages = [{"role": "system", "content": system_prompt}]

    if history:
        for msg in history[-5:]:  # last 5 messages for context
            messages.append(msg)

    messages.append({
        "role": "user",
        "content": f"Context from equipment catalog:\n{context}\n\nUser question: {query}"
    })

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=messages,
        max_tokens=500,
        temperature=0.3,
    )
    return response.choices[0].message.content


def _fallback_chat(query: str, context: str, results: list[dict]) -> str:
    """Simple template-based response when no LLM is available."""
    if not results:
        return "No relevant equipment found for your query. Please try rephrasing."

    answer = f"Based on our catalog, here are relevant results for '{query}':\n\n"
    for r in results[:3]:
        answer += f"• {r['text']} (relevance: {r['score']})\n"
    answer += "\nFor detailed specifications, please check the equipment detail pages."
    return answer


# -----------------------------------------------------------------------
# Chat history storage
# -----------------------------------------------------------------------

def save_chat_session(user_id: int, session_id: str, messages: list[dict]):
    """Store chat session for continuity."""
    record = {
        "user_id": user_id,
        "session_id": session_id,
        "messages": messages,
        "updated_at": dt.datetime.utcnow().isoformat(),
    }
    gset("ChatSession", (str(user_id), session_id), json.dumps(record, ensure_ascii=False))


def get_chat_session(user_id: int, session_id: str) -> dict | None:
    raw = gget("ChatSession", (str(user_id), session_id))
    return json.loads(raw) if raw else None
