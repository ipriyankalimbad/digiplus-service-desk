from sentence_transformers import SentenceTransformer
import numpy as np
from ..config import settings

_model = None


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def embed_text(text: str) -> np.ndarray:
    """Return a normalized embedding vector for the given text."""
    model = _get_model()
    vec = model.encode(text, show_progress_bar=False)
    arr = np.array(vec, dtype="float32")
    # normalize for cosine similarity via inner product
    norm = np.linalg.norm(arr)
    if norm > 0:
        arr = arr / norm
    return arr
