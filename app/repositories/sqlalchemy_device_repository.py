from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceResponse, DeviceStatus


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    @staticmethod
    def _device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse.model_validate({
            "device_id": row.device_id,
            "name": row.name,
            "device_type": row.device_type,
            "ip_address": row.ip_address,
            "status": row.status,
        })

    def add_device(self, device: DeviceResponse) -> None:
        self._session.add(DeviceRow(
            device_id=device.device_id,
            name=device.name,
            device_type=device.device_type,
            ip_address=str(device.ip_address),
            status=device.status,
        ))

    def list_devices(self) -> list[DeviceResponse]:
        rows = self._session.scalars(select(DeviceRow)).all()
        return [self._device(row) for row in rows]

    def list_devices_filtered(
        self,
        status: DeviceStatus | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        query = select(DeviceRow).order_by(DeviceRow.device_id)
        if status is not None:
            query = query.where(DeviceRow.status == status)
        if device_type is not None:
            query = query.where(DeviceRow.device_type == device_type)
        if search is not None:
            query = query.where(DeviceRow.name.ilike(f"%{search}%"))
        if offset > 0:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
        rows = self._session.scalars(query).all()
        return [self._device(row) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        return self._device(row) if row is not None else None

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            raise KeyError(device_id)
        row.status = status
        return self._device(row)

    def save_alert(self, alert: AlertResponse) -> None:
        self._session.add(AlertRow(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=alert.timestamp.isoformat(),
        ))

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [
            AlertResponse.model_validate({
                "device_id": row.device_id,
                "message": row.message,
                "timestamp": row.timestamp,
            })
            for row in rows
        ]
