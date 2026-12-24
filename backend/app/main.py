from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.core.security import MaxBodySizeMiddleware, SecurityHeadersMiddleware
from app.db.database import init_db
from app.routes import conversation_routes, chat_routes, document_routes, session_routes

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} [{settings.APP_ENV}]")
    init_db()
    yield
    logger.info("Shutting down.")


_docs_enabled = settings.APP_ENV.lower() != "production"

app = FastAPI(
    title="Agentic RAG API",
    description="Conversation-centric Agentic RAG platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if _docs_enabled else None,
    redoc_url="/redoc" if _docs_enabled else None,
    openapi_url="/openapi.json" if _docs_enabled else None,
)

# The last middleware added runs first, so CORS headers also reach 413 responses.
app.add_middleware(MaxBodySizeMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,  # auth uses a bearer token, not cookies
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

prefix = settings.API_V1_PREFIX
app.include_router(session_routes.router, prefix=prefix)
app.include_router(conversation_routes.router, prefix=prefix)
app.include_router(chat_routes.router, prefix=prefix)
app.include_router(document_routes.router, prefix=prefix)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}


def main():
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )


if __name__ == "__main__":
    main()