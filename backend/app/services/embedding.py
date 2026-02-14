"""Local embedding service using sentence-transformers (singleton)."""
from typing import List

_model = None


def get_embedding_model():
    """Singleton loader for sentence-transformers model."""
    global _model
    if _model is None:
        from flask import current_app
        from sentence_transformers import SentenceTransformer
        path = current_app.config.get("EMBEDDING_MODEL_PATH", "all-MiniLM-L6-v2")
        _model = SentenceTransformer(path)
    return _model


def embed(text: str) -> List[float]:
    """Return embedding vector for text (384-dim for MiniLM)."""
    model = get_embedding_model()
    vec = model.encode(text, convert_to_numpy=True)
    return vec.tolist()
