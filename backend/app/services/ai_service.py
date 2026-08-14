import json
from typing import Any, Dict
from sqlalchemy.orm import Session
from ..config import settings
from ..services.embedding_service import embed_text
from ..services import knowledge_service
from ..models.models import Incident
from ..schemas import schemas
import traceback


SYSTEM_PROMPT = (
    "You are an assistant helping a technical support engineer. "
    "Analyze the incident and the provided knowledge base articles and return a JSON object with the following fields: "
    "summary, category, priority, likely_cause, confidence (0-1), investigation_steps (list of short steps), suggested_resolution. "
    "Use the knowledge articles as context and do not invent facts contradicted by them. "
    "Category and priority should be one of: NETWORK, SOFTWARE, HARDWARE, DATABASE, SECURITY, ACCESS, EMAIL, OTHER. "
    "Priority should be LOW, MEDIUM, or HIGH. "
    "Return only valid JSON with the specified fields."
)


def _validate_ai_output(data: Dict[str, Any]) -> bool:
    # basic validation
    required = ["summary", "category", "priority", "likely_cause", "confidence", "investigation_steps", "suggested_resolution"]
    for k in required:
        if k not in data:
            return False
    # confidence
    try:
        c = float(data["confidence"])
        if c < 0 or c > 1:
            return False
    except Exception:
        return False
    # investigation_steps list
    if not isinstance(data["investigation_steps"], list) or not all(isinstance(x, str) for x in data["investigation_steps"]):
        return False
    # category/priority allowed
    if data["category"] not in {c.value for c in schemas.Category}:
        return False
    if data["priority"] not in {p.value for p in schemas.Priority}:
        return False
    return True


def analyze_incident(db: Session, incident: Incident, force: bool = False) -> Dict[str, Any]:
    # Return cached if exists and not forced
    if incident.ai_analysis and not force:
        return {"incident_id": incident.id, "analysis": incident.ai_analysis, "relevant_knowledge": [], "cached": True}

    if not settings.GEMINI_API_KEY:
        raise RuntimeError("AI not configured: GEMINI_API_KEY is missing")

    # create embedding for incident
    try:
        emb = embed_text(f"{incident.title}\n\n{incident.description}")
    except Exception as e:
        raise RuntimeError(f"Embedding failure: {e}")

    # retrieve top 3 knowledge articles
    try:
        hits = knowledge_service.search_similar(emb, top_k=3)
    except Exception as e:
        raise RuntimeError(f"Knowledge retrieval failure: {e}")

    # load full articles
    articles = []
    for h in hits:
        art = knowledge_service.get_article(db, h["db_id"]) if isinstance(h, dict) else None
        if art:
            articles.append({"id": art.id, "title": art.title, "category": art.category.name, "source": art.source, "content": art.content, "score": h["score"]})

    # build prompt
    retrieved_text = "\n\n".join([f"Article: {a['title']}\nCategory: {a['category']}\nSource: {a['source']}\nContent:\n{a['content']}" for a in articles])
    user_prompt = (
        f"Incident Title: {incident.title}\n\nIncident Description:\n{incident.description}\n\nRelevant knowledge:\n{retrieved_text}\n\nRespond with JSON only."
    )

    # call Gemini
    try:
        # official google-genai SDK usage (single integration path)
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=schemas.AIAnalysis,
            ),
        )

        # parsed is the structured Pydantic result provided by the SDK
        parsed = getattr(response, "parsed", None)
        if parsed is None:
            raise RuntimeError("AI returned no parsed structured output")

        # normalize parsed to a plain dict if it's a Pydantic model
        try:
            if hasattr(parsed, "model_dump"):
                parsed = parsed.model_dump()
            elif not isinstance(parsed, dict):
                parsed = dict(parsed)
        except Exception:
            raise RuntimeError("AI returned parsed output in an unsupported format")

    except Exception as e:
        tb = traceback.format_exc()
        # log full traceback for developers but do not return it to API clients
        try:
            import logging

            logging.error(tb)
        except Exception:
            pass
        raise RuntimeError(f"AI provider call failed: {e}")

    # validate
    if not _validate_ai_output(parsed):
        raise RuntimeError("AI returned invalid structured output")

    # store
    incident.ai_analysis = parsed
    incident.ai_generated_summary = parsed.get("summary")
    db.add(incident)
    db.commit()
    db.refresh(incident)

    # prepare relevant_knowledge response
    rel = []
    for a in articles:
        rel.append({"id": a["id"], "title": a["title"], "category": a["category"], "source": a["source"], "similarity_score": float(a["score"])})

    return {"incident_id": incident.id, "analysis": parsed, "relevant_knowledge": rel, "cached": False}
