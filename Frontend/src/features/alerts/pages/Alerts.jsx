import DashboardLayout from "../../../layouts/DashboardLayout";
import { useAlerts } from "../hooks/useAlerts";
import "../alerts.scss";

export default function Alerts() {
  const { alerts, loading, unread, markRead } = useAlerts();

  return (
    <DashboardLayout title="Alerts">
      <div className="page-header">
        <h1>Alerts {unread > 0 && <span style={{ fontSize: "14px", fontWeight: 500, color: "#6b7280" }}>· {unread} unread</span>}</h1>
        <p>Notifications from anomaly detection</p>
      </div>

      {loading ? (
        <div className="loader-wrap"><div className="spinner" /></div>
      ) : alerts.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">🔔</div>
          <h3>No alerts</h3>
          <p>Alerts appear here when anomalies are detected in your data.</p>
        </div>
      ) : (
        <div className="alerts-list">
          {alerts.map((alert) => (
            <div key={alert.id} className={`alert-item${!alert.is_read ? " unread" : ""}`}>
              <div className={`alert-item__dot ${alert.severity.toLowerCase()}`} />
              <div className="alert-item__body">
                <div className="title">{alert.title}</div>
                {alert.message && <div className="message">{alert.message}</div>}
                <div className="meta">
                  <span className={`severity-badge ${alert.severity.toLowerCase()}`}>
                    {alert.severity}
                  </span>
                  <span className="time">
                    {new Date(alert.created_at).toLocaleDateString("en-IN", {
                      day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"
                    })}
                  </span>
                </div>
              </div>
              {!alert.is_read && (
                <div className="alert-item__action">
                  <button
                    className="btn-ghost"
                    style={{ fontSize: "12.5px", padding: "4px 10px" }}
                    onClick={() => markRead(alert.id)}
                  >
                    Mark read
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </DashboardLayout>
  );
}
