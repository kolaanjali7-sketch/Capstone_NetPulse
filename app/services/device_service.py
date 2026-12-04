import structlog

from app.events import create_offline_alert
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary
from app.repositories.contracts import DeviceRepository


logger = structlog.get_logger(__name__)


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        result = DeviceResponse(**device.model_dump())
        self._repository.add_device(result)
        logger.info("device_registered", device_id=result.device_id)
        return result

    def list(
        self,
        status: DeviceStatus | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        return self._repository.list_devices_filtered(
            status=status,
            device_type=device_type,
            search=search,
            limit=limit,
            offset=offset,
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        previous = self.get(device_id)
        updated = self._repository.update_status(device_id, status)
        if previous.status != updated.status:
            logger.info(
                "device_status_changed",
                device_id=device_id,
                previous_status=previous.status,
                new_status=updated.status,
            )
        if previous.status == "online" and updated.status == "offline":
            create_offline_alert(self._repository, device_id)
            logger.info("offline_alert_created", device_id=device_id)
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        counts = {"online": 0, "offline": 0}
        for device in devices:
            counts[device.status] += 1
        return DeviceSummary(
            total_devices=len(devices),
            online_count=counts["online"],
            offline_count=counts["offline"],
            device_types=sorted({device.device_type for device in devices}),
        )
