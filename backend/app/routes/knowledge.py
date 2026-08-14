from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..services import knowledge_service
from ..schemas import schemas

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/", response_model=List[schemas.KnowledgeArticleOut])
def list_knowledge(db: Session = Depends(get_db)):
    items = knowledge_service.list_articles(db)
    return items


@router.get("/{article_id}", response_model=schemas.KnowledgeArticleOut)
def get_knowledge(article_id: int, db: Session = Depends(get_db)):
    art = knowledge_service.get_article(db, article_id)
    if not art:
        raise HTTPException(status_code=404, detail="Article not found")
    return art
