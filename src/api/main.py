"""FastAPI main application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.storage.database import Database


# Global database instance
db: Database = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global db

    # Startup
    db = Database("sqlite+aiosqlite:///./data/meta_mcp.db", echo=False)
    await db.init_db()

    # Make db available to routes via dependency injection
    app.state.db = db

    yield

    # Shutdown
    await db.close()


# Create FastAPI app
app = FastAPI(
    title="Meta-MCP API",
    description="API for Meta-MCP: MCP Tools Manager",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency to get database instance
def get_db() -> Database:
    """Get database instance."""
    return app.state.db


# Include routers
from src.api.routes import settings, mcp_servers, tools, dashboard, logs

app.include_router(settings.router, prefix="/api", tags=["settings"])
app.include_router(mcp_servers.router, prefix="/api", tags=["mcp-servers"])
app.include_router(tools.router, prefix="/api", tags=["tools"])
app.include_router(dashboard.router, prefix="/api", tags=["dashboard"])
app.include_router(logs.router, prefix="/api", tags=["logs"])


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Meta-MCP API",
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}
