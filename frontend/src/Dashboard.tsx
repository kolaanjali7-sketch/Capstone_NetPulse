import { useEffect, useState } from "react";
import { Device } from "./types";
import { deviceService, FetchDevicesParams } from "./services/deviceService";
import { AddDeviceForm } from "./components/AddDeviceForm";
import { SearchFilters } from "./components/SearchFilters";

export function Dashboard() {
  const [allDevices, setAllDevices] = useState<Device[]>([]);
  const [filteredDevices, setFilteredDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showAddForm, setShowAddForm] = useState(false);
  
  // Filter state
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<"" | "online" | "offline">("");
  const [deviceType, setDeviceType] = useState<"" | "router" | "switch" | "server">("");

  // Fetch devices whenever filters change
  useEffect(() => {
    fetchDevices();
  }, [search, status, deviceType]);

  const fetchDevices = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const params: FetchDevicesParams = {};
      if (search) params.search = search;
      if (status) params.status = status;
      if (deviceType) params.device_type = deviceType;
      
      const data = await deviceService.fetchDevices(params);
      setFilteredDevices(data);
      
      // Also fetch all devices for summary cards (without filters)
      if (!search && !status && !deviceType) {
        setAllDevices(data);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load devices");
      setFilteredDevices([]);
    } finally {
      setLoading(false);
    }
  };

  const fetchAllDevices = async () => {
    try {
      const data = await deviceService.fetchDevices();
      setAllDevices(data);
    } catch (err) {
      console.error("Failed to fetch all devices:", err);
    }
  };

  const handleDeviceAdded = (newDevice: Device) => {
    setShowAddForm(false);
    // Refresh both lists
    fetchAllDevices();
    fetchDevices();
  };

  const handleClearFilters = () => {
    setSearch("");
    setStatus("");
    setDeviceType("");
  };

  // Calculate summary from ALL devices (not filtered)
  const online = allDevices.filter((d) => d.status === "online").length;
  const offline = allDevices.filter((d) => d.status === "offline").length;

  return (
    <div className="container">
      <div className="header">
        <h1>NetPulse</h1>
        <button 
          className="add-device-btn" 
          onClick={() => setShowAddForm(true)}
          disabled={loading}
        >
          + Add Device
        </button>
      </div>
      
      {showAddForm && (
        <AddDeviceForm
          onDeviceAdded={handleDeviceAdded}
          onClose={() => setShowAddForm(false)}
        />
      )}

      {error && <div className="error">Error: {error}</div>}

      <div className="summary-cards">
        <div className="card">
          <h2>Total Devices</h2>
          <div className="number">{allDevices.length}</div>
        </div>
        <div className="card">
          <h2>Online</h2>
          <div className="number" style={{ color: "#28a745" }}>
            {online}
          </div>
        </div>
        <div className="card">
          <h2>Offline</h2>
          <div className="number" style={{ color: "#dc3545" }}>
            {offline}
          </div>
        </div>
      </div>

      <SearchFilters
        search={search}
        status={status}
        deviceType={deviceType}
        onSearchChange={setSearch}
        onStatusChange={setStatus}
        onDeviceTypeChange={setDeviceType}
        onClearFilters={handleClearFilters}
      />

      {loading ? (
        <div className="loading">Loading devices...</div>
      ) : filteredDevices.length === 0 ? (
        <div style={{ textAlign: "center", padding: "40px", color: "#666" }}>
          No devices found
        </div>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Device ID</th>
              <th>Name</th>
              <th>Type</th>
              <th>IP Address</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {filteredDevices.map((device) => (
              <tr key={device.device_id}>
                <td>{device.device_id}</td>
                <td>{device.name}</td>
                <td>{device.device_type}</td>
                <td>{device.ip_address}</td>
                <td
                  className={
                    device.status === "online"
                      ? "status-online"
                      : "status-offline"
                  }
                >
                  {device.status}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
