from fastapi import APIRouter
from app.api.v1.endpoints.crawler import router as crawler_router
from app.api.v1.endpoints.competitors import router as competitors_router

api_router = APIRouter()
api_router.include_router(crawler_router)
api_router.include_router(competitors_router)
