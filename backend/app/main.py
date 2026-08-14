from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes.incidents import router as incidents_router
from .routes.knowledge import router as knowledge_router
from .database import Base, engine


def create_app() -> FastAPI:
    app = FastAPI(title="DigiPlus Service Desk (backend)")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(incidents_router)
    app.include_router(knowledge_router)

    @app.on_event("startup")
    def on_startup():
        Base.metadata.create_all(bind=engine)

    return app


app = create_app()
