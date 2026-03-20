import logging
import uuid
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.routes import router as api_router
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.core.exceptions import AssistantError, LLMError, RAGError
from app.engines.rag_engine import RAGEngine
from app.engines.llm_client import LLMClient
from app.models.analysis import ErrorDetail

# ── Logging Setup ─────────────────────────────────────────────────────────────
_settings = get_settings()
setup_logging(_settings.log_level)
logger = logging.getLogger(__name__)

# ── Lifespan (Startup / Shutdown) ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Enterprise lifespan manager for resource initialization.
    """
    settings = get_settings()
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)

    # Initialize RAG Engine
    rag_engine = RAGEngine(settings=settings)
    try:
        rag_engine.load_index()
    except Exception as e:
        logger.warning("FAISS index not loaded at startup: %s. RAG will be unavailable.", e)

    # Initialize LLM Client (Orchestrator)
    llm_client = LLMClient(settings=settings, rag_engine=rag_engine)

    # Attach to app state for dependency injection
    app.state.settings = settings
    app.state.rag_engine = rag_engine
    app.state.llm_client = llm_client

    logger.info("Application startup complete.")
    yield
    logger.info("Application shutting down.")

# ── Application Factory ───────────────────────────────────────────────────────
def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    # Structured Logging Middleware
    @application.middleware("http")
    async def logging_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        start = time.perf_counter()
        response = await call_next(request)
        latency_ms = (time.perf_counter() - start) * 1000
        
        logger.info(
            "Request finished.",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "latency_ms": round(latency_ms, 2)
            }
        )
        
        response.headers["X-Request-ID"] = request_id
        return response

    # Global Exception Handlers
    @application.exception_handler(AssistantError)
    async def assistant_error_handler(request: Request, exc: AssistantError):
        logger.error("Domain Error: %s", exc, extra={"request_id": getattr(request.state, "request_id", "unknown")})
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorDetail(detail=str(exc), error_code="DOMAIN_ERROR").model_dump()
        )

    @application.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        logger.exception("Unhandled exception: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorDetail(detail="An unexpected error occurred.", error_code="INTERNAL_ERROR").model_dump()
        )

    # Include Routes
    application.include_router(api_router, prefix=settings.api_v1_str)

    return application

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
