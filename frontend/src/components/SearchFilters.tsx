interface SearchFiltersProps {
  search: string;
  status: "" | "online" | "offline";
  deviceType: "" | "router" | "switch" | "server";
  onSearchChange: (value: string) => void;
  onStatusChange: (value: "" | "online" | "offline") => void;
  onDeviceTypeChange: (value: "" | "router" | "switch" | "server") => void;
  onClearFilters: () => void;
}

export function SearchFilters({
  search,
  status,
  deviceType,
  onSearchChange,
  onStatusChange,
  onDeviceTypeChange,
  onClearFilters,
}: SearchFiltersProps) {
  const hasActiveFilters = search || status || deviceType;

  return (
    <div className="filters-section">
      <div className="filters-grid">
        <div className="filter-group">
          <input
            type="text"
            placeholder="Search devices by name or IP..."
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            className="search-input"
          />
        </div>

        <div className="filter-group">
          <select
            value={status}
            onChange={(e) => onStatusChange(e.target.value as "" | "online" | "offline")}
            className="filter-select"
          >
            <option value="">All Status</option>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
          </select>
        </div>

        <div className="filter-group">
          <select
            value={deviceType}
            onChange={(e) => onDeviceTypeChange(e.target.value as "" | "router" | "switch" | "server")}
            className="filter-select"
          >
            <option value="">All Device Types</option>
            <option value="router">Router</option>
            <option value="switch">Switch</option>
            <option value="server">Server</option>
          </select>
        </div>

        {hasActiveFilters && (
          <button
            className="clear-filters-btn"
            onClick={onClearFilters}
          >
            Clear Filters
          </button>
        )}
      </div>
    </div>
  );
}
