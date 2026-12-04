from fastapi import APIRouter

from app.db.database import DatabaseSession
from app.models import DeviceAnalytics
from app.repositories.analytics_repository import get_device_analytics

router = APIRouter()


@router.get("/analytics/devices", response_model=DeviceAnalytics)
def device_analytics(session: DatabaseSession) -> DeviceAnalytics:
    return get_device_analytics(session)
