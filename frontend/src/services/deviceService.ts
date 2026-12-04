import { Device, DeviceAnalytics } from "../types";
import { apiRequest } from "./api";

export interface DeviceCreate {
  device_id: string;
  name: string;
  device_type: "router" | "switch" | "server";
  ip_address: string;
  status?: "online" | "offline";
}

export interface FetchDevicesParams {
  search?: string;
  status?: "online" | "offline";
  device_type?: "router" | "switch" | "server";
  limit?: number;
  offset?: number;
}

export class DeviceService {
  constructor(private token: string, private onUnauthorized: () => void) {}

  private request<T>(path: string, options: RequestInit = {}): Promise<T> {
    return apiRequest<T>(path, options, this.token, this.onUnauthorized);
  }

  fetchAnalytics(): Promise<DeviceAnalytics> {
    return this.request("/analytics/devices");
  }

  fetchDevices(params: FetchDevicesParams = {}): Promise<Device[]> {
    const query = new URLSearchParams();
    if (params.search) query.set("search", params.search);
    if (params.status) query.set("status", params.status);
    if (params.device_type) query.set("device_type", params.device_type);
    if (params.limit !== undefined) query.set("limit", String(params.limit));
    if (params.offset !== undefined) query.set("offset", String(params.offset));
    return this.request(`/devices${query.size ? `?${query}` : ""}`);
  }

  createDevice(device: DeviceCreate): Promise<Device> {
    return this.request("/devices", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(device),
    });
  }

  updateStatus(deviceId: string, status: Device["status"]): Promise<Device> {
    return this.request(`/devices/${encodeURIComponent(deviceId)}/status`, {
      method: "PATCH", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
  }
}
