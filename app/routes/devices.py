from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool

from app.auth import get_current_user, require_admin
from app.db.database import DatabaseSession
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    ProbeResponse,
    StatusUpdate,
)
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import ProbeResult, simulate_device_probe

router = APIRouter()
logger = structlog.get_logger(__name__)


def get_device_service(session: DatabaseSession) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


Service = Annotated[DeviceService, Depends(get_device_service)]


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Device ID already exists"}},
    dependencies=[Depends(require_admin)],
)
def register_device(device: DeviceCreate, service: Service) -> DeviceResponse:
    logger.info("device_registration_requested", device_id=device.device_id)
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse], dependencies=[Depends(get_current_user)])
def list_devices(
    service: Service,
    status_filter: DeviceStatus | None = Query(None, alias="status"),
    device_type: str | None = None,
    search: str | None = None,
    limit: int | None = Query(None, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[DeviceResponse]:
    return service.list(
        status=status_filter,
        device_type=device_type,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/devices/summary", response_model=DeviceSummary, dependencies=[Depends(get_current_user)])
def device_summary(service: Service) -> DeviceSummary:
    return service.get_device_summary()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
    dependencies=[Depends(get_current_user)],
)
def get_device(device_id: str, service: Service) -> DeviceResponse:
    return service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
    dependencies=[Depends(require_admin)],
)
def update_device_status(
    device_id: str, update: StatusUpdate, service: Service
) -> DeviceResponse:
    return service.update_status(device_id, update.status)


@router.get(
    "/devices/{device_id}/probe",
    response_model=ProbeResponse,
    responses={404: {"description": "Device not found"}},
    dependencies=[Depends(get_current_user)],
)
async def probe_device(device_id: str, service: Service) -> ProbeResult:
    await run_in_threadpool(service.get, device_id)
    return await simulate_device_probe(device_id)


@router.get("/alerts", response_model=list[AlertResponse], dependencies=[Depends(get_current_user)])
def list_alerts(service: Service) -> list[AlertResponse]:
    return service.list_alerts()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
