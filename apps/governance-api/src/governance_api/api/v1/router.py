"""Aggregate all v1 route modules into a single router."""

from fastapi import APIRouter

from governance_api.api.v1.routes import admin, agents, audit, gateway, monitoring, policies, tools, workflows

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(agents.router)
api_router.include_router(tools.router)
api_router.include_router(policies.router)
api_router.include_router(workflows.router)
api_router.include_router(audit.router)
api_router.include_router(admin.router)
api_router.include_router(gateway.router)
api_router.include_router(monitoring.router)
