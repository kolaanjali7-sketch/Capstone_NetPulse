export interface Device {
  device_id: string;
  name: string;
  device_type: "router" | "switch" | "server";
  ip_address: string;
  status: "online" | "offline";
}

export interface DeviceAlertCount {
  device_id: string;
  name: string;
  alert_count: number;
}

export interface DeviceAnalytics {
  total_devices: number;
  online_count: number;
  offline_count: number;
  by_type: { device_type: string; total: number; online: number; offline: number }[];
  by_status: Record<string, number>;
  total_alerts: number;
  alerts_per_device: DeviceAlertCount[];
  repeated_alert_devices: DeviceAlertCount[];
  latest_alerts: { id: number; device_id: string; name: string; message: string; timestamp: string }[];
}
