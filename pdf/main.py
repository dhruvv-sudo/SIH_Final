import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import logging

from routes.v1 import router as v1_router
from routes.routes import RAGAPIRouter
from rag.engine import create_rag_engine
from security import limiter, SecurityHeadersMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize RAG Engine on startup
    logger.info("Initializing RAG engine...")
    app.state.rag_engine = create_rag_engine()
    logger.info("RAG engine initialized successfully.")
    yield
    # Cleanup on shutdown
    logger.info("Shutting down RAG engine...")

app = FastAPI(
    title="DocuMind AI Backend",
    description="API for the DocuMind AI mobile application",
    version="1.0.0",
    lifespan=lifespan,
)

# Setup Rate Limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add Security Headers Middleware
app.add_middleware(SecurityHeadersMiddleware)

# Configure CORS
origins = os.getenv("ALLOW_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include v1 mobile router
app.include_router(v1_router)

# The RAGAPIRouter binds routes directly to the app instance and expects self.rag_engine.
class PatchedRAGAPIRouter(RAGAPIRouter):
    @property
    def rag_engine(self):
        return self.app.state.rag_engine
    
    @rag_engine.setter
    def rag_engine(self, value):
        pass

PatchedRAGAPIRouter(app, rag_engine=None)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
