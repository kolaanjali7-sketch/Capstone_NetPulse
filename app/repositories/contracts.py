from typing import Protocol

from app.models import AlertResponse, DeviceResponse, DeviceStatus


class DeviceRepository(Protocol):
    def add_device(self, device: DeviceResponse) -> None: ...

    def list_devices(self) -> list[DeviceResponse]: ...

    def list_devices_filtered(
        self,
        status: DeviceStatus | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]: ...

    def get_device(self, device_id: str) -> DeviceResponse | None: ...

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse: ...

    def save_alert(self, alert: AlertResponse) -> None: ...

    def list_alerts(self) -> list[AlertResponse]: ...
