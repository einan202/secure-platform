import { useEffect, useRef, useState } from "react";
import { getEvent, getEvents } from "../services/api";
import { CloseIcon, DownloadIcon, SearchIcon } from "../components/Icons";
import { SecurityEvent } from "../types";
import { useAuth } from "../hooks/useAuth";

const SEVERITY: Record<string, { label: string; key: string }> = {
  HIGH: { label: "High", key: "high" },
  MEDIUM: { label: "Medium", key: "medium" },
  LOW: { label: "Low", key: "low" },
};

const FILTERS: [string, string][] = [
  ["ALL", "All"],
  ["HIGH", "High"],
  ["MEDIUM", "Medium"],
  ["LOW", "Low"],
];

const formatTime = (timestamp: string) =>
  new Date(timestamp).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });

function SeverityPill({ severity }: { severity: string }) {
  const s = SEVERITY[severity] ?? { label: severity, key: "low" };
  return <span className={`pill pill-${s.key}`}>{s.label}</span>;
}

export default function EventsPage() {
  const { user } = useAuth();
  // Viewers get no IPs, raw data or export. The API withholds the IPs itself.
  const fullAccess = user?.role === "admin" || user?.role === "analyst";
  const [search, setSearch] = useState("");
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [selectedEvent, setSelectedEvent] = useState<SecurityEvent | null>(null);
  // The row to give keyboard focus back to when the detail panel closes.
  const openedFrom = useRef<string | null>(null);

  const [events, setEvents] = useState<SecurityEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getEvents()
      .then(setEvents)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const closeEvent = () => setSelectedEvent(null);

  // Escape closes the detail panel.
  useEffect(() => {
    if (!selectedEvent) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setSelectedEvent(null);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [selectedEvent]);

  // After the panel closes, keyboard users continue from the row they opened.
  useEffect(() => {
    if (selectedEvent || !openedFrom.current) return;
    document.querySelector<HTMLElement>(`[data-event-id="${openedFrom.current}"] .row-button`)?.focus();
    openedFrom.current = null;
  }, [selectedEvent]);

  const openEvent = (id: string) => {
    openedFrom.current = id;
    setError("");
    getEvent(id)
      .then(setSelectedEvent)
      .catch((err: Error) => setError(err.message));
  };

  const filtered = events.filter((e) => {
    const matchesSearch =
      e.title.toLowerCase().includes(search.toLowerCase()) ||
      e.description.toLowerCase().includes(search.toLowerCase()) ||
      e.assetHostname.toLowerCase().includes(search.toLowerCase());
    const matchesSeverity = severityFilter === "ALL" || e.severity === severityFilter;
    return matchesSearch && matchesSeverity;
  });

  const exportEvents = () => {
    const blob = new Blob([JSON.stringify(filtered, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "penguwave_events_export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1 className="page-title">Security Events</h1>
          <p className="page-subtitle">Review and investigate security events across your infrastructure.</p>
        </div>
        {fullAccess && (
          <button className="btn" onClick={exportEvents}>
            <DownloadIcon />
            Export Events (JSON)
          </button>
        )}
      </header>

      {error && <p role="alert" className="alert">{error}</p>}

      <section className="panel">
        <div className="panel-toolbar">
          <div className="segmented" role="group" aria-label="Severity">
            {FILTERS.map(([value, label]) => (
              <button
                key={value}
                type="button"
                aria-pressed={severityFilter === value}
                onClick={() => setSeverityFilter(value)}
              >
                {value !== "ALL" && <span className={`dot dot-${SEVERITY[value].key}`} aria-hidden="true" />}
                {label}
              </button>
            ))}
          </div>
          <div className="search">
            <SearchIcon />
            <input
              className="input"
              type="search"
              aria-label="Search events"
              placeholder="Search events..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        {search && (
          <p className="panel-note">
            Showing results for: <strong>{search}</strong> ({filtered.length} events)
          </p>
        )}

        {loading ? (
          <div className="empty">Loading events…</div>
        ) : (
          !error &&
          filtered.length === 0 && (
            <div className="empty">
              <p className="empty-title">No events found.</p>
              <p>Try another search or severity.</p>
            </div>
          )
        )}

        {filtered.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Severity</th>
                  <th>Title</th>
                  <th>Asset</th>
                  {fullAccess && <th>Source IP</th>}
                  <th>Time</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((event) => (
                  <tr
                    key={event.id}
                    data-event-id={event.id}
                    className={`row-link${selectedEvent?.id === event.id ? " is-selected" : ""}`}
                    onClick={() => openEvent(event.id)}
                  >
                    <td>
                      <SeverityPill severity={event.severity} />
                    </td>
                    <td className="cell-title">
                      {/* Keyboard and screen-reader entry point. Its click bubbles to the row, which opens the details. */}
                      <button type="button" className="row-button" aria-haspopup="true" aria-expanded={selectedEvent?.id === event.id}>
                        {event.title}
                      </button>
                    </td>
                    <td className="cell-mono">{event.assetHostname}</td>
                    {fullAccess && <td className="cell-mono">{event.sourceIp}</td>}
                    <td className="cell-muted">{formatTime(event.timestamp)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selectedEvent && (
        <aside className="drawer" aria-label="Event details">
          <div className="drawer-header">
            <div>
              <h2 className="drawer-title">{selectedEvent.title}</h2>
              <div className="drawer-meta">
                <SeverityPill severity={selectedEvent.severity} />
                <span>{formatTime(selectedEvent.timestamp)}</span>
              </div>
            </div>
            <button className="btn btn-icon" onClick={closeEvent} aria-label="Close" autoFocus>
              <CloseIcon />
            </button>
          </div>

          <div className="drawer-body">
            <section>
              <h3 className="section-label">Description</h3>
              {/* Rendered as text: event content can be attacker controlled. */}
              <p className="description">{selectedEvent.description}</p>
            </section>

            <dl className="details-list">
              <dt>Asset</dt>
              <dd className="cell-mono">{selectedEvent.assetHostname}</dd>
              {fullAccess && (
                <>
                  <dt>Asset IP</dt>
                  <dd className="cell-mono">{selectedEvent.assetIp}</dd>
                  <dt>Source IP</dt>
                  <dd className="cell-mono">{selectedEvent.sourceIp}</dd>
                </>
              )}
              <dt>Event ID</dt>
              <dd className="cell-mono">{selectedEvent.id}</dd>
              <dt>Tags</dt>
              <dd className="tags">
                {selectedEvent.tags.map((tag) => (
                  <span key={tag} className="tag">
                    {tag}
                  </span>
                ))}
              </dd>
            </dl>

            {fullAccess && (
              <details className="raw">
                <summary>Raw Event Data</summary>
                <pre>{JSON.stringify(selectedEvent, null, 2)}</pre>
              </details>
            )}
          </div>
        </aside>
      )}
    </div>
  );
}
