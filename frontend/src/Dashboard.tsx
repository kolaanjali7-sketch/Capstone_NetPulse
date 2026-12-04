import { useEffect, useState } from "react";
import { Device, DeviceAnalytics } from "./types";
import { deviceService, FetchDevicesParams } from "./services/deviceService";
import { AddDeviceForm } from "./components/AddDeviceForm";
import { SearchFilters } from "./components/SearchFilters";

export function Dashboard() {
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(true);
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);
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

  useEffect(() => {
    fetchAnalytics();
  }, []);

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
      
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load devices");
      setFilteredDevices([]);
    } finally {
      setLoading(false);
    }
  };

  const fetchAnalytics = async () => {
    try {
      setAnalyticsLoading(true);
      setAnalyticsError(null);
      setAnalytics(await deviceService.fetchAnalytics());
    } catch (err) {
      setAnalytics(null);
      setAnalyticsError(err instanceof Error ? err.message : "Failed to load analytics");
    } finally {
      setAnalyticsLoading(false);
    }
  };

  const handleDeviceAdded = (_newDevice: Device) => {
    setShowAddForm(false);
    // Refresh both lists
    fetchAnalytics();
    fetchDevices();
  };

  const handleClearFilters = () => {
    setSearch("");
    setStatus("");
    setDeviceType("");
  };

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
      {analyticsError && <div className="error" role="alert">Analytics error: {analyticsError}</div>}

      <div className="summary-cards">
        <div className="card">
          <h2>Total Devices</h2>
          <div className="number">{analytics?.total_devices ?? "—"}</div>
        </div>
        <div className="card">
          <h2>Online</h2>
          <div className="number" style={{ color: "#28a745" }}>
            {analytics?.online_count ?? "—"}
          </div>
        </div>
        <div className="card">
          <h2>Offline</h2>
          <div className="number" style={{ color: "#dc3545" }}>
            {analytics?.offline_count ?? "—"}
          </div>
        </div>
      </div>

      {analyticsLoading ? <div className="loading">Loading analytics...</div> : analytics && (
        <div className="analytics-grid">
          <section className="analytics-panel">
            <h2>Device Analytics</h2>
            {analytics.by_type.length === 0 ? <p>No devices yet.</p> : analytics.by_type.map((group) => (
              <div className="device-bar" key={group.device_type}>
                <div className="bar-label"><strong>{group.device_type}</strong><span>{group.online} online / {group.offline} offline</span></div>
                <div className="bar-track" aria-label={`${group.device_type}: ${group.online} online, ${group.offline} offline`}>
                  <div className="bar-online" style={{ width: `${group.online / group.total * 100}%` }} />
                  <div className="bar-offline" style={{ width: `${group.offline / group.total * 100}%` }} />
                </div>
              </div>
            ))}
          </section>
          <section className="analytics-panel">
            <h2>Alert Analytics</h2>
            <p><strong>{analytics.total_alerts}</strong> total alerts &nbsp; | &nbsp; <strong>{analytics.repeated_alert_devices.length}</strong> repeated-alert devices</p>
            <h3>Repeated alerts</h3>
            {analytics.repeated_alert_devices.length === 0 ? <p>No repeated-alert devices.</p> : (
              <div className="table-scroll"><table><thead><tr><th>Device</th><th>Name</th><th>Alerts</th></tr></thead>
                <tbody>{analytics.repeated_alert_devices.map((device) => (
                  <tr key={device.device_id}><td>{device.device_id}</td><td>{device.name}</td><td>{device.alert_count}</td></tr>
                ))}</tbody></table></div>
            )}
            <h3>Latest alert per device</h3>
            {analytics.latest_alerts.length === 0 ? <p>No alerts yet.</p> : (
              <div className="latest-alerts">{analytics.latest_alerts.map((alert) => (
                <article className="alert-card" key={alert.id}>
                  <strong>{alert.name} ({alert.device_id})</strong><p>{alert.message}</p><time dateTime={alert.timestamp}>{new Date(alert.timestamp).toLocaleString()}</time>
                </article>
              ))}</div>
            )}
          </section>
        </div>
      )}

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
}
