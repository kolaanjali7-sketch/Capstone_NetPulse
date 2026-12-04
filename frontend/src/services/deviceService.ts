import { Device, DeviceAnalytics } from "../types";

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

class DeviceService {
  private baseUrl = "/devices";

  async fetchAnalytics(): Promise<DeviceAnalytics> {
    const response = await fetch("/analytics/devices");
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    return response.json();
  }

  async fetchDevices(params?: FetchDevicesParams): Promise<Device[]> {
    try {
      const queryParams = new URLSearchParams();
      if (params?.search) queryParams.append("search", params.search);
      if (params?.status) queryParams.append("status", params.status);
      if (params?.device_type) queryParams.append("device_type", params.device_type);
      if (params?.limit) queryParams.append("limit", params.limit.toString());
      if (params?.offset !== undefined) queryParams.append("offset", params.offset.toString());

      const url = queryParams.toString()
        ? `${this.baseUrl}?${queryParams.toString()}`
        : this.baseUrl;

      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      const data = await response.json();
      return Array.isArray(data) ? data : [];
    } catch (error) {
      console.error("Failed to fetch devices:", error);
      throw error;
    }
  }

  async createDevice(device: DeviceCreate): Promise<Device> {
    try {
      const response = await fetch(this.baseUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(device),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        const errorMessage =
          errorData?.detail || `HTTP ${response.status}: ${response.statusText}`;
        throw new Error(errorMessage);
      }

      const data = await response.json();
      return data as Device;
    } catch (error) {
      console.error("Failed to create device:", error);
      throw error;
    }
  }
}

export const deviceService = new DeviceService();
