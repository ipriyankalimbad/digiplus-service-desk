from sqlalchemy.orm import Session
from ..models.models import Incident, IncidentStatus, Category, Priority as ModelPriority
from ..schemas import schemas
from datetime import datetime
import uuid


def generate_incident_number(db: Session) -> str:
    # use short UUID to avoid collisions reliably
    return f"INC-{uuid.uuid4().hex.upper()}"


def create_incident(db: Session, incident_in: schemas.IncidentCreate) -> Incident:
    # normalize priority/category to model enums
    priority_val = ModelPriority(incident_in.priority.value) if hasattr(incident_in.priority, "value") else ModelPriority(incident_in.priority)
    category_val = Category(incident_in.category) if isinstance(incident_in.category, str) else (incident_in.category or Category.OTHER)

    incident = Incident(
        incident_number=generate_incident_number(db),
        title=incident_in.title,
        description=incident_in.description,
        priority=priority_val,
        category=category_val,
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


def get_incident(db: Session, incident_id: int):
    return db.query(Incident).filter(Incident.id == incident_id).first()


def list_incidents(db: Session, skip: int = 0, limit: int = 100, search: str | None = None):
    q = db.query(Incident)
    if search:
        like = f"%{search}%"
        q = q.filter((Incident.title.ilike(like)) | (Incident.description.ilike(like)) | (Incident.incident_number.ilike(like)))
    return q.order_by(Incident.created_at.desc()).offset(skip).limit(limit).all()


def update_incident(db: Session, incident: Incident, updates: schemas.IncidentUpdate):
    data = updates.model_dump(exclude_unset=True)

    # Lifecycle enforcement
    if "status" in data:
        new_status = data.get("status")
        # normalize to IncidentStatus enum
        if isinstance(new_status, str):
            new_status = IncidentStatus(new_status)
        current_status = incident.status if isinstance(incident.status, IncidentStatus) else IncidentStatus(incident.status)


        # Allowed transitions: OPEN -> IN_PROGRESS ; IN_PROGRESS -> RESOLVED
        # Disallowed: OPEN -> RESOLVED (direct), IN_PROGRESS -> OPEN (no reverting), RESOLVED -> any other
        if current_status == IncidentStatus.OPEN and new_status == IncidentStatus.RESOLVED:
            raise ValueError("Invalid transition: OPEN cannot move directly to RESOLVED")
        if current_status == IncidentStatus.IN_PROGRESS and new_status == IncidentStatus.OPEN:
            raise ValueError("Invalid transition: cannot move IN_PROGRESS back to OPEN")
        if current_status == IncidentStatus.RESOLVED and new_status != IncidentStatus.RESOLVED:
            raise ValueError("Invalid transition: RESOLVED incidents cannot be changed")

        # If resolving, require resolution text
        if new_status == IncidentStatus.RESOLVED:
            resolution_text = data.get("resolution") or incident.resolution
            if not resolution_text or not str(resolution_text).strip():
                raise ValueError("Resolving an incident requires a non-empty resolution description")
            # set resolved_at if not already set
            if not incident.resolved_at:
                incident.resolved_at = datetime.utcnow()

    # normalize enum fields coming from schemas to model enums
    if "priority" in data and data.get("priority") is not None:
        incoming = data.get("priority")
        if isinstance(incoming, str):
            data["priority"] = ModelPriority(incoming)
        else:
            # pydantic schema enum: use its value
            data["priority"] = ModelPriority(incoming.value)

    if "category" in data and data.get("category") is not None:
        incoming = data.get("category")
        if isinstance(incoming, str):
            data["category"] = Category(incoming)
        else:
            data["category"] = Category(incoming.value)

    # apply updates
    for key, value in data.items():
        setattr(incident, key, value)
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident
