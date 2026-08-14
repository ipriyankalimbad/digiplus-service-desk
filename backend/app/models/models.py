from sqlalchemy import Column, Integer, String, Text, DateTime, Enum as SQLEnum, JSON
from sqlalchemy.sql import func
from ..database import Base
import enum


class IncidentStatus(str, enum.Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"


class Priority(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Category(str, enum.Enum):
    NETWORK = "NETWORK"
    SOFTWARE = "SOFTWARE"
    HARDWARE = "HARDWARE"
    DATABASE = "DATABASE"
    SECURITY = "SECURITY"
    ACCESS = "ACCESS"
    EMAIL = "EMAIL"
    OTHER = "OTHER"


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_number = Column(String(50), unique=True, index=True, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(SQLEnum(IncidentStatus, native_enum=False), nullable=False, default=IncidentStatus.OPEN)
    priority = Column(SQLEnum(Priority, native_enum=False), nullable=False, default=Priority.MEDIUM)
    category = Column(SQLEnum(Category, native_enum=False), nullable=True, default=Category.OTHER)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolution = Column(Text, nullable=True)
    ai_analysis = Column(JSON, nullable=True)
    ai_generated_summary = Column(Text, nullable=True)


class KnowledgeArticle(Base):
    __tablename__ = "knowledge_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(SQLEnum(Category, native_enum=False), nullable=False, default=Category.OTHER)
    source = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

