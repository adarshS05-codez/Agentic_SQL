import DashboardLayout from "../../../layouts/DashboardLayout";
import { useAnomalies } from "../hooks/useMonitoring";
import "../monitoring.scss";

export default function AnomalyDashboard() {
  const { anomalies, loading, running, investigatingId, runDetection, handleInvestigate } = useAnomalies();

  return (
    <DashboardLayout title="Anomalies">
      <div className="page-header">
        <h1>Anomaly Detection</h1>
        <p>Unusual statistical patterns and PyOD multivariate outliers in your dataset</p>
      </div>

      <div className="detection-bar">
        <div>
          <h3 style={{ fontSize: "14px", fontWeight: 600, color: "#0f1117", marginBottom: "4px" }}>
            Automated Tabular Outlier Detection
          </h3>
          <p style={{ margin: 0 }}>
            Runs dual-engine detection (PyOD multivariate outlier scoring + statistical IQR range detection).
          </p>
        </div>
        <button className="btn-solid" onClick={runDetection} disabled={running}>
          {running ? "Analyzing..." : "Run Detection"}
        </button>
      </div>

      {loading ? (
        <div className="loader-wrap"><div className="spinner" /></div>
      ) : anomalies.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">🔍</div>
          <h3>No anomalies detected</h3>
          <p>Either no dataset has been uploaded, or no statistical outliers were found.</p>
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Metric</th>
                <th>Observed</th>
                <th>Expected</th>
                <th>Deviation</th>
                <th>Severity</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {anomalies.map((a) => (
                <tr key={a.id} className="anomaly-row">
                  <td>{a.metric_name}</td>
                  <td>{Number(a.observed_value).toLocaleString()}</td>
                  <td>{Number(a.expected_value).toLocaleString()}</td>
                  <td>
                    <span className={`deviation ${a.deviation_percentage < 0 ? "negative" : "positive"}`}>
                      {a.deviation_percentage > 0 ? "+" : ""}{Number(a.deviation_percentage).toFixed(1)}%
                    </span>
                  </td>
                  <td><span className={`severity-badge ${a.severity.toLowerCase()}`}>{a.severity}</span></td>
                  <td><span className={`status-badge ${a.status}`}>{a.status}</span></td>
                  <td>
                    <button
                      className="btn-solid"
                      style={{ fontSize: "12px", padding: "5px 12px" }}
                      disabled={investigatingId === a.id}
                      onClick={() => handleInvestigate(a.id)}
                    >
                      {investigatingId === a.id ? "Analyzing..." : "Investigate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </DashboardLayout>
  );
}
