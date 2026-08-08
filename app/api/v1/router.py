from fastapi import APIRouter

from app.api.v1.endpoints.analyze import router as analyze_router
from app.api.v1.endpoints.competitors import router as competitors_router
from app.api.v1.endpoints.crawler import router as crawler_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.version import router as version_router
from app.api.v1.endpoints.orchestrate import router as orchestrate_router
from app.api.v1.endpoints.blog import router as blog_router

api_router = APIRouter()
api_router.include_router(crawler_router)
api_router.include_router(competitors_router)
api_router.include_router(analyze_router)
api_router.include_router(orchestrate_router)
api_router.include_router(health_router)
api_router.include_router(version_router)
api_router.include_router(blog_router)
