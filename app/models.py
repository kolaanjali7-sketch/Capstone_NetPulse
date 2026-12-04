from datetime import datetime
from ipaddress import IPv4Address
from typing import Literal

from pydantic import BaseModel, ConfigDict, StringConstraints
from typing import Annotated


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "device_id": "RTR-101",
                    "name": "Branch Router",
                    "device_type": "router",
                    "ip_address": "192.168.10.1",
                    "status": "online",
                }
            ]
        }
    )

    device_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus = "online"


class DeviceResponse(BaseModel):
    device_id: str
    name: str
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus


class StatusUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})

    status: DeviceStatus


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class DeviceTypeAnalytics(BaseModel):
    device_type: str
    total: int
    online: int
    offline: int


class DeviceAlertCount(BaseModel):
    device_id: str
    name: str
    alert_count: int


class LatestDeviceAlert(BaseModel):
    id: int
    device_id: str
    name: str
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    by_type: list[DeviceTypeAnalytics]
    by_status: dict[str, int]
    total_alerts: int
    alerts_per_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestDeviceAlert]


class ProbeResponse(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool
