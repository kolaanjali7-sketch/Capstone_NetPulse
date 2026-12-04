import { useEffect, useState } from "react";
import { Device } from "./types";

export function Dashboard() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDevices();
  }, []);

  const fetchDevices = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetch("/devices");
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      setDevices(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load devices");
      setDevices([]);
    } finally {
      setLoading(false);
    }
  };

  const online = devices.filter((d) => d.status === "online").length;
  const offline = devices.filter((d) => d.status === "offline").length;

  if (loading) {
    return <div className="loading">Loading devices...</div>;
  }

  return (
    <div className="container">
      <h1>NetPulse</h1>
      {error && <div className="error">Error: {error}</div>}

      <div className="summary-cards">
        <div className="card">
          <h2>Total Devices</h2>
          <div className="number">{devices.length}</div>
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

      {devices.length === 0 ? (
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
            {devices.map((device) => (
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
