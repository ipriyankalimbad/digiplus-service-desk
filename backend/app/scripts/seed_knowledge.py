import json
import os
from sqlalchemy.orm import Session
from ..database import SessionLocal
from ..services import knowledge_service


def load_seed(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def seed():
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data"))
    seed_path = os.path.join(base, "knowledge_seed.json")
    data = load_seed(seed_path)
    db: Session = SessionLocal()
    try:
        print("Seeding knowledge articles...")
        for item in data:
            knowledge_service.add_article(db, title=item["title"], content=item["content"], category=item.get("category"), source=item.get("source"))
        print("Building FAISS index...")
        knowledge_service.build_index(db)
        print("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
