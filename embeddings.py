from sentence_transformers import SentenceTransformer
import numpy as np

# Load ONCE (very important)
_EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")

def embed_text(text: str) -> np.ndarray:
    """
    Returns normalized embedding vector for a given text.
    """
    return _EMBEDDER.encode(
        text,
        normalize_embeddings=True
    )
