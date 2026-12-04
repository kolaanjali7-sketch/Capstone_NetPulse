from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.db.database import DatabaseSession
from app.models import DeviceAnalytics
from app.repositories.analytics_repository import get_device_analytics

router = APIRouter()


@router.get("/analytics/devices", response_model=DeviceAnalytics, dependencies=[Depends(get_current_user)])
def device_analytics(session: DatabaseSession) -> DeviceAnalytics:
    return get_device_analytics(session)
