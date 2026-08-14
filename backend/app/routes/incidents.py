from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..services.incident_service import create_incident, get_incident, list_incidents, update_incident
from ..schemas import schemas
from ..services import ai_service

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.post("/", response_model=schemas.IncidentOut, status_code=status.HTTP_201_CREATED)
def create(incident_in: schemas.IncidentCreate, db: Session = Depends(get_db)):
    incident = create_incident(db, incident_in)
    return incident


@router.get("/", response_model=List[schemas.IncidentOut])
def list_all(skip: int = 0, limit: int = 100, search: str | None = None, db: Session = Depends(get_db)):
    items = list_incidents(db, skip=skip, limit=limit, search=search)
    return items


@router.get("/{incident_id}", response_model=schemas.IncidentOut)
def retrieve(incident_id: int, db: Session = Depends(get_db)):
    incident = get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.put("/{incident_id}", response_model=schemas.IncidentOut)
def update(incident_id: int, updates: schemas.IncidentUpdate, db: Session = Depends(get_db)):
    incident = get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    try:
        updated = update_incident(db, incident, updates)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return updated


@router.post("/{incident_id}/analyze", response_model=schemas.AnalysisResponse)
def analyze_incident(incident_id: int, force: bool = False, db: Session = Depends(get_db)):
    incident = get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    try:
        result = ai_service.analyze_incident(db, incident, force=force)
    except RuntimeError as e:
        # map common errors to user-friendly messages
        msg = str(e)
        if "GEMINI_API_KEY" in msg or "AI not configured" in msg:
            raise HTTPException(status_code=503, detail="🤖 AI analysis is not configured yet.")
        if "rate limit" in msg.lower() or "429" in msg:
            raise HTTPException(status_code=429, detail="🤖 AI usage limit reached. The incident is still available and can be analyzed later.")
        raise HTTPException(status_code=502, detail=f"🤖 AI analysis is temporarily unavailable. {msg}")
    return result
