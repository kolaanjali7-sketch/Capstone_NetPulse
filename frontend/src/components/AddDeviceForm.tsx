import { useState } from "react";
import { DeviceCreate, DeviceService } from "../services/deviceService";
import { Device } from "../types";

interface AddDeviceFormProps {
  deviceService: DeviceService;
  onDeviceAdded: (device: Device) => void;
  onClose: () => void;
}

export function AddDeviceForm({ deviceService, onDeviceAdded, onClose }: AddDeviceFormProps) {
  const [formData, setFormData] = useState<DeviceCreate>({
    device_id: "",
    name: "",
    device_type: "router",
    ip_address: "",
    status: "online",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({});

  const validateForm = (): boolean => {
    const errors: Record<string, string> = {};

    if (!formData.device_id.trim()) errors.device_id = "Device ID is required";
    if (!formData.name.trim()) errors.name = "Device name is required";
    if (!formData.ip_address.trim()) errors.ip_address = "IP address is required";

    // Simple IPv4 validation
    const ipRegex = /^(\d{1,3}\.){3}\d{1,3}$/;
    if (formData.ip_address && !ipRegex.test(formData.ip_address)) {
      errors.ip_address = "Invalid IPv4 address format";
    }

    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>
  ) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
    // Clear validation error for this field
    if (validationErrors[name]) {
      setValidationErrors((prev) => {
        const updated = { ...prev };
        delete updated[name];
        return updated;
      });
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!validateForm()) return;

    setLoading(true);
    try {
      const newDevice = await deviceService.createDevice(formData);
      onDeviceAdded(newDevice);
      // Reset form
      setFormData({
        device_id: "",
        name: "",
        device_type: "router",
        ip_address: "",
        status: "online",
      });
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "Failed to create device";
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Add Device</h2>
          <button className="close-btn" onClick={onClose} disabled={loading}>
            ✕
          </button>
        </div>

        {error && <div className="form-error">{error}</div>}

        <form onSubmit={handleSubmit} className="device-form">
          <div className="form-group">
            <label htmlFor="device_id">Device ID *</label>
            <input
              id="device_id"
              name="device_id"
              type="text"
              value={formData.device_id}
              onChange={handleChange}
              placeholder="e.g., RTR-106"
              disabled={loading}
              className={validationErrors.device_id ? "error" : ""}
            />
            {validationErrors.device_id && (
              <span className="field-error">{validationErrors.device_id}</span>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="name">Device Name *</label>
            <input
              id="name"
              name="name"
              type="text"
              value={formData.name}
              onChange={handleChange}
              placeholder="e.g., Chennai-Edge-Router"
              disabled={loading}
              className={validationErrors.name ? "error" : ""}
            />
            {validationErrors.name && (
              <span className="field-error">{validationErrors.name}</span>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="device_type">Device Type *</label>
            <select
              id="device_type"
              name="device_type"
              value={formData.device_type}
              onChange={handleChange}
              disabled={loading}
            >
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="server">Server</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="ip_address">IP Address *</label>
            <input
              id="ip_address"
              name="ip_address"
              type="text"
              value={formData.ip_address}
              onChange={handleChange}
              placeholder="e.g., 192.168.80.10"
              disabled={loading}
              className={validationErrors.ip_address ? "error" : ""}
            />
            {validationErrors.ip_address && (
              <span className="field-error">{validationErrors.ip_address}</span>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="status">Initial Status</label>
            <select
              id="status"
              name="status"
              value={formData.status || "online"}
              onChange={handleChange}
              disabled={loading}
            >
              <option value="online">Online</option>
              <option value="offline">Offline</option>
            </select>
          </div>

          <div className="form-actions">
            <button
              type="button"
              className="cancel-btn"
              onClick={onClose}
              disabled={loading}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="submit-btn"
              disabled={loading}
            >
              {loading ? "Adding..." : "Add Device"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
