import os
import json
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from ..models.models import KnowledgeArticle
from ..services.embedding_service import embed_text
from ..config import settings
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "data")
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data"))
INDEX_PATH = os.path.join(DATA_DIR, "knowledge.faiss")
MAPPING_PATH = os.path.join(DATA_DIR, "knowledge_mapping.json")


def list_articles(db: Session) -> List[KnowledgeArticle]:
    return db.query(KnowledgeArticle).order_by(KnowledgeArticle.created_at.desc()).all()


def get_article(db: Session, article_id: int) -> KnowledgeArticle:
    return db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()


def add_article(db: Session, title: str, content: str, category, source: str | None = None) -> KnowledgeArticle:
    # normalize category (accept string or enum)
    from ..models.models import Category as ModelCategory
    if isinstance(category, str):
        try:
            category = ModelCategory(category)
        except Exception:
            category = ModelCategory.OTHER
    elif category is None:
        category = ModelCategory.OTHER
    art = KnowledgeArticle(title=title, content=content, category=category, source=source)
    db.add(art)
    db.commit()
    db.refresh(art)
    return art


def build_index(db: Session):
    try:
        import faiss
    except Exception as e:
        raise RuntimeError("faiss is required to build the index") from e

    articles = list_articles(db)
    if not articles:
        # write empty mapping/index
        if os.path.exists(INDEX_PATH):
            os.remove(INDEX_PATH)
        with open(MAPPING_PATH, "w", encoding="utf-8") as f:
            json.dump([], f)
        return

    vectors = []
    ids = []
    for a in articles:
        text = f"{a.title}\n\n{a.content}"
        vec = embed_text(text)
        vectors.append(vec)
        ids.append(a.id)

    mat = np.vstack(vectors).astype("float32")
    dim = mat.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(mat)
    faiss.write_index(index, INDEX_PATH)
    with open(MAPPING_PATH, "w", encoding="utf-8") as f:
        json.dump(ids, f)


def _load_index():
    try:
        import faiss
    except Exception:
        raise RuntimeError("faiss is required for search")
    if not os.path.exists(INDEX_PATH) or not os.path.exists(MAPPING_PATH):
        raise RuntimeError("FAISS index or mapping not found; please run the seed/rebuild script")
    index = faiss.read_index(INDEX_PATH)
    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        ids = json.load(f)
    return index, ids


def search_similar(embedding: np.ndarray, top_k: int = 3) -> List[Dict[str, Any]]:
    index, ids = _load_index()
    import numpy as np
    vec = np.array(embedding, dtype="float32").reshape(1, -1)
    scores, idxs = index.search(vec, top_k)
    results = []
    for score, idx in zip(scores[0], idxs[0]):
        if idx < 0 or idx >= len(ids):
            continue
        results.append({"db_id": ids[int(idx)], "score": float(score)})
    return results
