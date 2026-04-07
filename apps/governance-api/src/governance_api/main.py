"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

import uvicorn
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware

from governance_api.api.v1.router import api_router
from governance_api.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # Startup
    await init_db()
    yield
    # Shutdown (nothing to clean up yet)


app = FastAPI(
    title="Agent Governance OS",
    description=(
        "A control plane for enterprise AI agents. "
        "Enforces identity, permissions, scoped tool access, "
        "runtime policy checks, human approvals, traceability, "
        "audit logging, and kill switch controls."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten per environment
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health", tags=["health"])
async def health() -> dict:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse(url="/api/v1/monitoring/dashboard")


def run() -> None:
    uvicorn.run("governance_api.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    run()
