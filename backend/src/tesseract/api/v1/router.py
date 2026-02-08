"""API v1 router — aggregates all v1 endpoint modules."""

from fastapi import APIRouter

from tesseract.api.v1.profiles import router as profiles_router

api_router = APIRouter()
api_router.include_router(profiles_router, prefix="/profiles", tags=["profiles"])
