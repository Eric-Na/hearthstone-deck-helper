"""scripts.generate_embeddings

Pre-compute Hearthstone card embeddings and write them to the configured cache.

Usage:
    python scripts/generate_embeddings.py

Options:
    --force   Retrain even if a valid cache exists.

This script:
  1) Downloads required NLTK data (punkt, stopwords, wordnet)
  2) Trains Word2Vec on all cards (name + rules text + keywords + mechanics + tribe)
  3) Saves embeddings to data/card_embeddings.pkl
  4) Prints a few validation similarity checks (name-based lookups; no hardcoded IDs)
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Optional, Tuple

# Ensure project root is on sys.path when running as a script.
# Example: `python scripts/generate_embeddings.py`
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config import DB_PATH, EMBEDDING_CACHE_PATH, EMBEDDING_CACHE_VERSION, EMBEDDING_DIMENSION
from models.database import Database
from services.card_embedder import CardEmbedder


def _download_nltk_data() -> None:
    """Download NLTK data required for preprocessing."""

    try:
        import nltk  # type: ignore
    except Exception:
        return

    for pkg in ("punkt", "stopwords", "wordnet", "omw-1.4"):
        try:
            nltk.download(pkg, quiet=True)
        except Exception:
            # Script should still run; preprocessing will fall back.
            pass


def _pick_card_by_name(db: Database, name: str) -> Optional[Tuple[str, str]]:
    """Return (card_id, card_name) for best DB match by name."""

    q = (name or "").strip()
    if not q:
        return None
    cards = db.get_cards_by_name(q)
    if not cards:
        return None
    ql = q.lower()
    for c in cards:
        if (c.name or "").strip().lower() == ql:
            return (c.id, c.name)
    # fallback: first LIKE result
    c = cards[0]
    return (c.id, c.name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="Retrain even if cache exists")
    args = ap.parse_args()

    _download_nltk_data()

    db = Database(str(DB_PATH))
    try:
        cache_path = Path(EMBEDDING_CACHE_PATH)

        embedder = CardEmbedder(
            db,
            cache_path=cache_path,
            dimension=int(EMBEDDING_DIMENSION),
            cache_version=str(EMBEDDING_CACHE_VERSION),
            auto_train=False,
        )

        if not args.force and cache_path.exists() and embedder.load_embeddings(cache_path):
            print(f"Loaded cached embeddings: {cache_path}")
        else:
            print("Training embeddings...")
            try:
                embedder.train_embeddings(show_progress=True)
            except RuntimeError as e:
                print(f"ERROR: {e}")
                return 1
            embedder.save_embeddings(cache_path)
            print(f"Saved embeddings: {cache_path}")

        st = cache_path.stat()
        print(
            "Stats:",
            {
                "cards": len(embedder.embeddings),
                "dimension": int(EMBEDDING_DIMENSION),
                "cache_version": str(EMBEDDING_CACHE_VERSION),
                "file_bytes": int(st.st_size),
                "file_mb": round(st.st_size / (1024 * 1024), 3),
            },
        )

        # -----------------
        # Validation checks
        # -----------------
        print("\nValidation:")

        fireball = _pick_card_by_name(db, "Fireball")
        arcane_intellect = _pick_card_by_name(db, "Arcane Intellect")
        if fireball and arcane_intellect:
            s = embedder.cosine_similarity(fireball[0], arcane_intellect[0])
            print(f"- {fireball[1]} ↔ {arcane_intellect[1]}: {s:.3f}")
        else:
            print("- Fireball/Arcane Intellect: missing in DB; skipped")

        # Fireball vs "Spell Damage" is interpreted as Fireball vs the best-matching card
        # that has keyword/mechanic containing "spell damage".
        if fireball:
            all_cards = db.get_all_cards()
            best = (None, -1.0)  # (card, score)
            for c in all_cards:
                blob = f"{getattr(c, 'keywords', '')} {getattr(c, 'mechanics', '')}".lower()
                if "spell damage" in blob or "spelldamage" in blob:
                    try:
                        score = embedder.cosine_similarity(fireball[0], c.id)
                    except Exception:
                        continue
                    if score > best[1]:
                        best = (c, score)
            if best[0] is not None:
                print(f"- {fireball[1]} ↔ best 'Spell Damage' card ({best[0].name}): {best[1]:.3f}")
            else:
                print("- Fireball ↔ Spell Damage: no matching cards found; skipped")

        beast_companion = _pick_card_by_name(db, "Beast Companion") or _pick_card_by_name(
            db, "Animal Companion"
        )
        huffer = _pick_card_by_name(db, "Huffer")
        if beast_companion and huffer:
            s = embedder.cosine_similarity(beast_companion[0], huffer[0])
            print(f"- {beast_companion[1]} ↔ {huffer[1]}: {s:.3f}")
        else:
            print("- Beast Companion/Animal Companion ↔ Huffer: missing in DB; skipped")

        # Class clustering sanity check: Fireball's nearest neighbors should skew Mage.
        if fireball:
            top = embedder.find_similar_cards(fireball[0], top_k=10)
            id_to_card = {c.id: c for c in db.get_all_cards()}
            mage_like = 0
            for cid, _ in top:
                c = id_to_card.get(cid)
                if c and (c.card_class or "").strip().lower() == "mage":
                    mage_like += 1
            print(f"- Fireball top-10 similar cards that are Mage: {mage_like}/10")

        return 0
    finally:
        try:
            db.close()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
