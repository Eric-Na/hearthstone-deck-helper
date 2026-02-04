# pyright: ignore

"""hearthstone_deck_helper.services.card_embedder

Card embedding system for Hearthstone cards.

Approach
--------
We train a Word2Vec model *only* on this project's Hearthstone card corpus.
Each card is represented as a short "document" made from:

- name
- rules text (HTML stripped + tokenized)
- keywords (JSON list)
- mechanics (JSON list)
- tribe

After training Word2Vec, we compute a fixed-size vector for each card by
averaging the word vectors of the card's tokens.

Why Word2Vec?
------------
Word2Vec is fast on CPU and works well for small/medium corpora.
Even with ~7k cards, training is typically fast (<30s) and the resulting
embedding cache is small (<10MB for 128-dim float32 vectors).

Caching
-------
Embeddings are cached to a pickle file for fast startup. Cache metadata
includes version + database fingerprint (mtime/size + card_count) so the
cache invalidates automatically when the card DB changes.

Usage
-----
>>> from models.database import Database
>>> from config import DB_PATH, EMBEDDING_CACHE_PATH
>>> db = Database(str(DB_PATH))
>>> embedder = CardEmbedder(db, cache_path=EMBEDDING_CACHE_PATH)
>>> embedder.cosine_similarity("CS2_029", "CS2_032")
0.71
"""

from __future__ import annotations

import importlib
import json
import os
import pickle
import re
from dataclasses import dataclass
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from models.card import Card  # type: ignore[reportMissingImports]
from models.database import Database  # type: ignore[reportMissingImports]


def _np():
    """Import numpy lazily.

    Keeps module import working even if optional deps are not installed.
    (Training and similarity queries require numpy at runtime.)
    """

    return importlib.import_module("numpy")


_TAG_RE = re.compile(r"<[^>]+>")
_NON_WORD_RE = re.compile(r"[^a-z0-9_]+")


def _l2_normalize(v: Any) -> Any:
    np = _np()
    n = float(np.linalg.norm(v))
    if n <= 0.0:
        return v
    return (v / n).astype(np.float32, copy=False)


@dataclass(frozen=True)
class CachePayload:
    """On-disk cache payload."""

    version: str
    embeddings: Dict[str, Any]
    metadata: Dict[str, Any]


class CardEmbedder:
    """Generate and query vector embeddings for all cards.

    Args:
        database: Project Database instance.
        cache_path: Pickle path to load/save embeddings.
        dimension: Embedding vector size (default: 128).
        cache_version: Cache schema/version string.
        auto_train: If True, trains + saves when cache is missing/invalid.
    """

    def __init__(
        self,
        database: Database,
        cache_path: str | Path | None = None,
        *,
        dimension: int = 128,
        cache_version: str = "1.0",
        auto_train: bool = True,
    ) -> None:
        self.database = database
        self.dimension = int(dimension)
        self.cache_version = str(cache_version)
        self.cache_path = Path(cache_path) if cache_path is not None else None

        self._embeddings: Dict[str, Any] = {}
        self._card_names_by_id: Dict[str, str] = {}

        # Fast similarity helpers
        self._matrix: Optional[Any] = None
        self._id_list: List[str] = []

        # Lazy NLP components
        self._stopwords: Optional[set[str]] = None
        self._lemmatizer: Any = None

        loaded = False
        if self.cache_path is not None:
            loaded = self.load_embeddings(self.cache_path)

        if not loaded and auto_train:
            self.train_embeddings(show_progress=False)
            if self.cache_path is not None:
                self.save_embeddings(self.cache_path)

    # ----------------------------
    # Public API
    # ----------------------------

    @property
    def embeddings(self) -> Dict[str, Any]:
        """Mapping card_id -> embedding (float32, L2-normalized when non-zero)."""

        return self._embeddings

    def get_embedding(self, card_id: str) -> Any:
        """Return embedding vector for a card id.

        Raises:
            KeyError: if card_id has no embedding loaded/trained.
        """

        return self._embeddings[str(card_id)]

    def cosine_similarity(self, card1_id: str, card2_id: str) -> float:
        """Cosine similarity between 2 card embeddings in [-1, 1]."""

        v1 = self.get_embedding(card1_id)
        v2 = self.get_embedding(card2_id)
        np = _np()
        # Stored vectors are normalized (unless zero vector).
        n1 = float(np.linalg.norm(v1))
        n2 = float(np.linalg.norm(v2))
        if n1 <= 0.0 or n2 <= 0.0:
            return 0.0
        return float(np.dot(v1, v2) / (n1 * n2))

    def find_similar_cards(self, card_id: str, top_k: int = 10) -> List[Tuple[str, float]]:
        """Find most similar cards by cosine similarity.

        Returns:
            List[(other_card_id, similarity)], highest similarity first.
        """

        top_k = max(1, int(top_k))
        self._ensure_matrix()
        if self._matrix is None:
            return []

        q = self.get_embedding(card_id)
        np = _np()
        qn = float(np.linalg.norm(q))
        if qn <= 0.0:
            return []

        sims = self._matrix @ (q / qn)
        # Exclude self
        try:
            idx_self = self._id_list.index(str(card_id))
            sims[idx_self] = -1.0
        except ValueError:
            pass

        k = min(top_k, sims.shape[0])
        # argpartition for speed
        idx = np.argpartition(-sims, kth=k - 1)[:k]
        idx = idx[np.argsort(-sims[idx])]
        return [(self._id_list[i], float(sims[i])) for i in idx]

    # ----------------------------
    # Training
    # ----------------------------

    def train_embeddings(self, *, show_progress: bool = False) -> None:
        """Train Word2Vec on the card corpus and build card embeddings."""

        try:
            from gensim.models import Word2Vec
        except Exception as e:  # pragma: no cover
            raise RuntimeError(
                "gensim is required to train embeddings. Install requirements.txt dependencies."
            ) from e

        cards = list(self.database.get_all_cards() or [])
        self._card_names_by_id = {c.id: c.name for c in cards if getattr(c, "id", None)}

        def _progress(it: Iterable[Any], desc: str) -> Iterable[Any]:
            if not show_progress:
                return it
            try:
                from tqdm import tqdm

                return tqdm(it, desc=desc)
            except Exception:
                return it

        corpus: List[List[str]] = []
        for card in _progress(cards, "Extracting features"):
            features = self._extract_features(card)
            tokens = [t for t in features.split() if t]
            corpus.append(tokens)

        # Word2Vec training
        workers = max(1, int(os.cpu_count() or 1))
        model = Word2Vec(
            sentences=corpus,
            vector_size=self.dimension,
            window=5,
            min_count=1,
            workers=workers,
            epochs=10,
            sg=1,  # skip-gram tends to work better on small corpora
            seed=42,
        )

        # Card embeddings (average of token vectors)
        embeddings: Dict[str, Any] = {}
        for card in _progress(cards, "Building card vectors"):
            embeddings[str(card.id)] = self._card_to_vector(card, model)

        # Store + build matrix
        self._embeddings = embeddings
        self._rebuild_matrix()

    # ----------------------------
    # Text feature extraction
    # ----------------------------

    def _extract_features(self, card: Card) -> str:
        """Build a tokenized feature string from a card."""

        features: List[str] = []
        name = (getattr(card, "name", "") or "").strip().lower()
        if name:
            features.append(name)

        text = getattr(card, "text", None)
        if text:
            features.append(self._clean_text(str(text)))

        mechanics = getattr(card, "mechanics", None)
        if mechanics:
            features.extend(self._parse_mechanics(str(mechanics)))

        keywords = getattr(card, "keywords", None)
        if keywords:
            features.extend(self._parse_keywords(str(keywords)))

        tribe = getattr(card, "tribe", None)
        if tribe:
            features.append(str(tribe).strip().lower())

        # Optional, improves clustering by class/type without external data.
        card_class = getattr(card, "card_class", None)
        if card_class:
            features.append(f"class_{str(card_class).strip().lower()}")
        card_type = getattr(card, "card_type", None)
        if card_type:
            features.append(f"type_{str(card_type).strip().lower()}")

        return " ".join([f for f in features if f])

    def _clean_text(self, text: str) -> str:
        """Clean and normalize rules text.

        - strip HTML tags
        - lowercase
        - tokenize
        - remove stopwords
        - lemmatize (WordNet)
        """

        if not text:
            return ""

        t = unescape(str(text))
        t = _TAG_RE.sub(" ", t)
        t = t.replace("\n", " ").replace("\r", " ")
        t = t.lower()
        t = _NON_WORD_RE.sub(" ", t)
        t = re.sub(r"\s+", " ", t).strip()
        if not t:
            return ""

        tokens = self._tokenize(t)
        if not tokens:
            return ""

        sw = self._get_stopwords()
        out: List[str] = []
        for tok in tokens:
            if len(tok) <= 1:
                continue
            if sw and tok in sw:
                continue
            out.append(self._lemmatize(tok))
        return " ".join(out)

    def _parse_mechanics(self, mechanics_json: str) -> List[str]:
        return self._parse_json_token_list(mechanics_json)

    def _parse_keywords(self, keywords_json: str) -> List[str]:
        return self._parse_json_token_list(keywords_json)

    def _parse_json_token_list(self, raw: str) -> List[str]:
        if not raw:
            return []
        raw = raw.strip()
        if not raw:
            return []

        items: List[str] = []
        try:
            v = json.loads(raw)
            if isinstance(v, list):
                items = [str(x) for x in v if x is not None]
            elif isinstance(v, str):
                items = [v]
        except Exception:
            # Very defensive fallback for malformed data
            items = [p.strip() for p in raw.split(",") if p.strip()]

        tokens: List[str] = []
        for item in items:
            tokens.extend(self._tokenize_phrase(item))
        return tokens

    def _tokenize_phrase(self, phrase: str) -> List[str]:
        """Tokenize a short label like 'Spell Damage' into useful tokens."""

        p = (phrase or "").strip().lower()
        if not p:
            return []
        p = _TAG_RE.sub(" ", unescape(p))
        p = _NON_WORD_RE.sub(" ", p)
        p = re.sub(r"\s+", " ", p).strip()
        if not p:
            return []

        words = [w for w in p.split() if w]
        if not words:
            return []

        # Keep both individual words and an underscore compound for multi-word mechanics.
        out = list(words)
        if len(words) >= 2:
            out.append("_".join(words))
        return out

    def _tokenize(self, text: str) -> List[str]:
        if not text:
            return []
        try:
            tok = importlib.import_module("nltk.tokenize").word_tokenize
            return [t for t in tok(text) if t]
        except Exception:
            return [t for t in text.split() if t]

    def _get_stopwords(self) -> set[str] | None:
        if self._stopwords is not None:
            return self._stopwords
        try:
            sw = importlib.import_module("nltk.corpus").stopwords
            self._stopwords = set(sw.words("english"))
        except Exception:
            self._stopwords = set()
        return self._stopwords

    def _lemmatize(self, token: str) -> str:
        if not token:
            return ""
        if self._lemmatizer is None:
            try:
                cls = importlib.import_module("nltk.stem").WordNetLemmatizer
                self._lemmatizer = cls()
            except Exception:
                self._lemmatizer = False
        if self._lemmatizer is False:
            return token
        try:
            return str(self._lemmatizer.lemmatize(token))
        except Exception:
            return token

    # ----------------------------
    # Vectorization
    # ----------------------------

    def _card_to_vector(self, card: Card, model: Any) -> Any:
        """Average Word2Vec vectors for the card tokens."""

        features = self._extract_features(card)
        tokens = [t for t in features.split() if t]
        if not tokens:
            np = _np()
            return np.zeros((self.dimension,), dtype=np.float32)

        np = _np()
        acc = np.zeros((self.dimension,), dtype=np.float32)
        n = 0
        for tok in tokens:
            if tok in model.wv:
                acc += model.wv[tok].astype(np.float32)
                n += 1
        if n <= 0:
            return acc
        acc = acc / float(n)
        return _l2_normalize(acc)

    # ----------------------------
    # Cache
    # ----------------------------

    def save_embeddings(self, filepath: str | Path) -> None:
        """Save embeddings to pickle cache."""

        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        payload: Dict[str, Any] = {
            "version": self.cache_version,
            "embeddings": self._embeddings,
            "metadata": self._build_cache_metadata(),
        }
        with path.open("wb") as f:
            pickle.dump(payload, f, protocol=pickle.HIGHEST_PROTOCOL)

    def load_embeddings(self, filepath: str | Path) -> bool:
        """Load embeddings from pickle cache.

        Returns:
            True if load succeeded and cache metadata matched; else False.
        """

        path = Path(filepath)
        if not path.exists():
            return False

        try:
            with path.open("rb") as f:
                payload = pickle.load(f)
        except Exception:
            return False

        try:
            version = str(payload.get("version") or "")
            embeddings = payload.get("embeddings") or {}
            metadata = payload.get("metadata") or {}
        except Exception:
            return False

        if version != self.cache_version:
            return False
        if not isinstance(embeddings, dict) or not embeddings:
            return False
        if int(metadata.get("dimension") or 0) != self.dimension:
            return False

        if not self._cache_matches_database(metadata):
            return False

        # Basic validation of arrays
        np = _np()
        out: Dict[str, Any] = {}
        for k, v in embeddings.items():
            try:
                arr = np.asarray(v, dtype=np.float32)
                if arr.shape != (self.dimension,):
                    return False
                out[str(k)] = arr
            except Exception:
                return False

        self._embeddings = out
        # Rebuild name index lazily; DB is available.
        try:
            cards = list(self.database.get_all_cards() or [])
            self._card_names_by_id = {c.id: c.name for c in cards if getattr(c, "id", None)}
        except Exception:
            self._card_names_by_id = {}

        self._rebuild_matrix()
        return True

    def _build_cache_metadata(self) -> Dict[str, Any]:
        meta: Dict[str, Any] = {
            "created_at": datetime.utcnow().isoformat() + "Z",
            "dimension": int(self.dimension),
            "normalized": True,
            "card_count": int(len(self._embeddings)),
        }

        # Fingerprint the DB file if available.
        db_path = getattr(self.database, "db_path", None)
        if db_path:
            try:
                p = Path(db_path)
                if p.exists():
                    st = p.stat()
                    meta["db_file_mtime"] = float(st.st_mtime)
                    meta["db_file_size"] = int(st.st_size)
                    meta["db_file"] = str(p)
            except Exception:
                pass

        # Cross-check card count directly from DB (helps detect partial caches).
        try:
            meta["db_card_count"] = int(self.database.get_card_count())
        except Exception:
            pass

        return meta

    def _cache_matches_database(self, metadata: Dict[str, Any]) -> bool:
        # Card count is the most reliable minimal fingerprint.
        try:
            db_count = int(self.database.get_card_count())
            cached_db_count = metadata.get("db_card_count")
            if cached_db_count is not None and int(cached_db_count) != db_count:
                return False
            # If cache doesn't include db_card_count, still require embeddings count match.
            if int(metadata.get("card_count") or 0) != db_count:
                return False
        except Exception:
            # If DB count can't be read, accept.
            pass

        db_path = getattr(self.database, "db_path", None)
        if db_path:
            try:
                p = Path(db_path)
                if p.exists():
                    st = p.stat()
                    cached_mtime = metadata.get("db_file_mtime")
                    cached_size = metadata.get("db_file_size")
                    if cached_mtime is not None and abs(float(cached_mtime) - float(st.st_mtime)) > 1e-6:
                        return False
                    if cached_size is not None and int(cached_size) != int(st.st_size):
                        return False
            except Exception:
                pass

        return True

    # ----------------------------
    # Internal helpers
    # ----------------------------

    def _rebuild_matrix(self) -> None:
        self._id_list = list(self._embeddings.keys())
        if not self._id_list:
            self._matrix = None
            return
        np = _np()
        self._matrix = np.stack([self._embeddings[cid] for cid in self._id_list], axis=0).astype(np.float32)

    def _ensure_matrix(self) -> None:
        if self._matrix is None or len(self._id_list) != len(self._embeddings):
            self._rebuild_matrix()
