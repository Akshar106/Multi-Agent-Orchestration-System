"""
Hybrid Retrieval
================
Finds the candidate apps for a message. Recall matters more than precision here:
the LLM makes the final call, but it can only choose from what retrieval returns.

Three signals, merged with reciprocal-rank fusion (RRF):
  dense    the best cosine similarity between the message and any one of an
           app's texts (summary, tasks, examples) — the best match, never an
           average, so one strong match is not diluted by weaker ones
  lexical  BM25 over each app's words — catches app names, acronyms and IU
           shorthand that a small embedding model doesn't know
  alias    the message names the app or its shorthand ("Duo", "W2", "AdRx")

Multi-task messages are also split into clauses and every clause adds its own
top candidates, so the third task in a long message still gets one.
Apps the user's role may not use are removed before ranking.
"""

import os
import re
import hashlib
from dataclasses import dataclass

import numpy as np

from .catalog import Catalog, ROLES

STOPWORDS = {
    "a", "about", "after", "also", "am", "an", "and", "any", "are", "as", "at", "be", "by",
    "can", "check", "could", "did", "do", "does", "for", "from", "get", "go", "had", "has",
    "have", "help", "how", "i", "id", "if", "im", "in", "into", "is", "it", "its", "ive",
    "just", "like", "me", "my", "need", "no", "not", "now", "of", "on", "or", "our", "out",
    "please", "see", "should", "so", "some", "that", "the", "then", "there", "this", "to",
    "too", "up", "very", "want", "was", "we", "were", "what", "when", "where", "which",
    "who", "will", "with", "would", "yes", "you", "your",
}

_JOINERS    = re.compile(r"(?<=[a-z0-9])[-.'’/](?=[a-z0-9])")
_TOKENS     = re.compile(r"[a-z0-9]+")
_CLAUSES    = re.compile(r"[.?!;\n]+|,|\b(?:and|also|then|plus|as well as|after that)\b", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    """Lowercase word tokens; joins "W-2" → "w2", "BUY.IU" → "buyiu", "I'm" → "im"."""
    return _TOKENS.findall(_JOINERS.sub("", text.lower()))


def split_clauses(text: str) -> list[str]:
    parts = [p.strip() for p in _CLAUSES.split(text) if p and p.strip()]
    return [p for p in parts if any(t not in STOPWORDS for t in tokenize(p))]


@dataclass
class Candidate:
    app_id:   str
    score:    float   # fused RRF score — the ranking
    dense:    float   # best cosine similarity to any of the app's texts
    lexical:  float   # BM25
    alias:    bool    # the message names the app or its shorthand
    evidence: str     # the app text that matched best


class Embedder:
    """Sentence embeddings, L2-normalised so a dot product is cosine similarity."""

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer
        self.model_name = model_name
        try:
            # Use the local copy when there is one, so startup doesn't depend on huggingface.co.
            self.model = SentenceTransformer(model_name, local_files_only=True)
        except Exception:
            self.model = SentenceTransformer(model_name)

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = self.model.encode(texts, normalize_embeddings=True,
                                    show_progress_bar=False, batch_size=64)
        return np.asarray(vectors, dtype=np.float32)


class BM25:
    """Okapi BM25 with the weights precomputed — the corpus is one document per app."""

    def __init__(self, docs: list[list[str]], k1: float = 1.2, b: float = 0.75):
        self.vocab = {t: i for i, t in enumerate(sorted({t for d in docs for t in d}))}
        tf = np.zeros((len(docs), len(self.vocab)), dtype=np.float32)
        for row, doc in enumerate(docs):
            for t in doc:
                tf[row, self.vocab[t]] += 1
        df     = (tf > 0).sum(axis=0)
        idf    = np.log(1 + (len(docs) - df + 0.5) / (df + 0.5))
        length = tf.sum(axis=1, keepdims=True)
        norm   = k1 * (1 - b + b * length / length.mean())
        self.weights = (idf * tf * (k1 + 1) / (tf + norm)).astype(np.float32)

    def scores(self, tokens: list[str]) -> np.ndarray:
        cols = [self.vocab[t] for t in set(tokens) if t in self.vocab]
        if not cols:
            return np.zeros(self.weights.shape[0], dtype=np.float32)
        return self.weights[:, cols].sum(axis=1)


class HybridRetriever:
    RRF_K = 60

    def __init__(self, catalog: Catalog, embedder: Embedder,
                 k: int = 8, max_candidates: int = 16, cache_dir: str | None = None):
        self.catalog        = catalog
        self.embedder       = embedder
        self.k              = k
        self.max_candidates = max_candidates
        self.app_ids        = list(catalog.apps)

        # Dense: every text of every app, grouped by app so reduceat gives a per-app max.
        texts, owners = [], []
        for idx, app in enumerate(catalog):
            for text in [f"{app.name}: {app.summary}", *app.tasks, *app.examples]:
                texts.append(text)
                owners.append(idx)
        self.doc_texts  = texts
        self.doc_owner  = np.asarray(owners)
        self.app_starts = np.searchsorted(self.doc_owner, np.arange(len(self.app_ids)))
        self.doc_vecs   = self._embed_cached(texts, cache_dir)

        # Lexical: one bag of words per app; names and aliases count twice.
        bags = []
        for app in catalog:
            words = (tokenize(app.name) + [t for a in app.aliases for t in tokenize(a)]) * 2
            for text in [app.summary, *app.tasks, *app.examples]:
                words += tokenize(text)
            bags.append([w for w in words if w not in STOPWORDS])
        self.bm25 = BM25(bags)

        self.aliases = [
            (idx, tuple(tokenize(alias)))
            for idx, app in enumerate(catalog)
            for alias in [app.name, *app.aliases]
            if tokenize(alias)
        ]
        self.vocabulary = set(self.bm25.vocab) | STOPWORDS
        self.allowed = {
            role: np.array([app.allows(role) for app in catalog]) for role in ROLES
        }

    # ------------------------------------------------------------------
    def _embed_cached(self, texts: list[str], cache_dir: str | None) -> np.ndarray:
        if not cache_dir:
            return self.embedder.encode(texts)
        key  = hashlib.sha256((self.embedder.model_name + "\n" + "\n".join(texts)).encode()).hexdigest()[:16]
        path = os.path.join(cache_dir, f"catalog-embeddings-{key}.npy")
        if os.path.exists(path):
            return np.load(path)
        vectors = self.embedder.encode(texts)
        os.makedirs(cache_dir, exist_ok=True)
        np.save(path, vectors)
        return vectors

    def has_known_words(self, text: str) -> bool:
        return any(t in self.vocabulary for t in tokenize(text))

    def _alias_hits(self, tokens: list[str]) -> np.ndarray:
        hits = np.zeros(len(self.app_ids), dtype=bool)
        for idx, alias in self.aliases:
            n = len(alias)
            if any(tuple(tokens[i:i + n]) == alias for i in range(len(tokens) - n + 1)):
                hits[idx] = True
        return hits

    def _rank(self, text: str, vector: np.ndarray, role: str) -> list[Candidate]:
        tokens   = tokenize(text)
        sims     = self.doc_vecs @ vector
        dense    = np.maximum.reduceat(sims, self.app_starts)
        lexical  = self.bm25.scores([t for t in tokens if t not in STOPWORDS])
        alias    = self._alias_hits(tokens)
        allowed  = self.allowed.get(role, np.ones(len(self.app_ids), dtype=bool))

        def ranks(values: np.ndarray) -> np.ndarray:
            order = np.argsort(-values, kind="stable")
            r = np.empty_like(order)
            r[order] = np.arange(1, len(values) + 1)
            return r

        dense_rank, lexical_rank = ranks(dense), ranks(lexical)
        fused = (1 / (self.RRF_K + dense_rank)
                 + np.where(lexical > 0, 1 / (self.RRF_K + lexical_rank), 0.0)
                 + np.where(alias, 1 / self.RRF_K, 0.0))

        out = []
        for idx in np.argsort(-fused, kind="stable"):
            if not allowed[idx]:
                continue
            start = self.app_starts[idx]
            end   = self.app_starts[idx + 1] if idx + 1 < len(self.app_starts) else len(sims)
            best  = start + int(np.argmax(sims[start:end]))
            out.append(Candidate(
                app_id=self.app_ids[idx], score=float(fused[idx]), dense=float(dense[idx]),
                lexical=float(lexical[idx]), alias=bool(alias[idx]), evidence=self.doc_texts[best],
            ))
        return out

    def retrieve(self, text: str, role: str, k: int | None = None) -> list[Candidate]:
        """Top-k apps for one piece of text."""
        return self.retrieve_many([text], role, k)[0]

    def retrieve_many(self, texts: list[str], role: str, k: int | None = None) -> list[list[Candidate]]:
        """Top-k apps for each text, embedded in one batch."""
        if not texts:
            return []
        vectors = self.embedder.encode(texts)
        return [self._rank(t, v, role)[: k or self.k] for t, v in zip(texts, vectors)]

    def candidates(self, message: str, role: str) -> tuple[list[Candidate], list[str]]:
        """
        Candidates for a whole message: its own top-k plus the top 3 of every
        clause, capped at max_candidates. Returns (candidates, clauses).
        """
        clauses = split_clauses(message)
        if len(clauses) < 2:
            clauses = [message]
        texts   = [message] + (clauses if len(clauses) > 1 else [])
        vectors = self.embedder.encode(texts)

        chosen = self._rank(message, vectors[0], role)[: self.k]
        seen   = {c.app_id for c in chosen}
        for text, vector in zip(texts[1:], vectors[1:]):
            for c in self._rank(text, vector, role)[:3]:
                if c.app_id not in seen:
                    chosen.append(c)
                    seen.add(c.app_id)
        return chosen[: self.max_candidates], clauses
