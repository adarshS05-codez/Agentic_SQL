import { useParams, Link } from "react-router-dom";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useInvestigationDetails } from "../hooks/useInvestigations";
import "../investigation.scss";

export default function InvestigationDetails() {
  const { id } = useParams();
  const { data, loading, running, runInvestigation } = useInvestigationDetails(id);

  if (loading) return <DashboardLayout title="Investigation"><div className="loader-wrap"><div className="spinner" /></div></DashboardLayout>;
  if (!data) return <DashboardLayout title="Investigation"><div className="empty-state"><h3>Investigation not found</h3></div></DashboardLayout>;

  const evidence = data.collected_evidence || {};
  const recommendations = data.recommendations || [];
  const selectedAgents = evidence.selected_agents || [];
  const anomCtx = evidence.anomaly_context || null;
  const anomSummary = evidence.anomaly_summary || null;
  const detectedRows = anomSummary?.anomalies || [];

  return (
    <DashboardLayout title="Investigation Report">
      <div className="page-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "12px" }}>
        <div>
          <h1>Investigation #{data.id}</h1>
          <p>
            Anomaly #{data.anomaly_id} ·{" "}
            <span className={`status-badge ${data.investigation_status}`}>
              {data.investigation_status}
            </span>
          </p>
        </div>
        <Link to="/investigations" className="btn-outline" style={{ fontSize: "13px" }}>
          ← All Investigations
        </Link>
      </div>

      <div className="run-btn-wrap">
        {data.investigation_status !== "completed" && (
          <button className="btn-solid" onClick={runInvestigation} disabled={running}>
            {running ? "Investigating..." : "Run AI Investigation"}
          </button>
        )}
      </div>

      <div className="investigation-report">
        {Object.keys(evidence).length > 0 && (
          <div className="report-section">
            <h3>Evidence Collected</h3>

            {selectedAgents.length > 0 && (
              <div className="agent-pills">
                {selectedAgents.map((ag) => (
                  <span key={ag}>{ag.replace("_", " ")}</span>
                ))}
              </div>
            )}

            {anomCtx && (
              <div className="evidence-grid">
                <div className="evidence-cell">
                  <div className="label">Metric</div>
                  <div className="value">{anomCtx.metric_name}</div>
                </div>
                <div className="evidence-cell">
                  <div className="label">Observed Value</div>
                  <div className="value">{Number(anomCtx.observed_value).toLocaleString()}</div>
                </div>
                <div className="evidence-cell">
                  <div className="label">Expected Median</div>
                  <div className="value">{Number(anomCtx.expected_value).toLocaleString()}</div>
                </div>
                <div className="evidence-cell">
                  <div className="label">Deviation</div>
                  <div className="value" style={{ color: anomCtx.deviation_percentage >= 0 ? "#dc2626" : "#16a34a" }}>
                    {anomCtx.deviation_percentage > 0 ? "+" : ""}{Number(anomCtx.deviation_percentage).toFixed(2)}%
                  </div>
                </div>
                <div className="evidence-cell">
                  <div className="label">Severity</div>
                  <div className="value">
                    <span className={`severity-badge ${(anomCtx.severity || "medium").toLowerCase()}`}>
                      {anomCtx.severity}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {anomCtx?.description && (
              <p style={{ fontSize: "13px", color: "#4b5563", marginBottom: "14px" }}>
                <strong>Summary:</strong> {anomCtx.description}
              </p>
            )}

            {evidence.sql && (
              <div className="sql-snippet">
                <strong>DuckDB SQL:</strong> {evidence.sql}
              </div>
            )}

            {detectedRows.length > 0 && (
              <div className="table-wrap" style={{ marginTop: "12px" }}>
                <table>
                  <thead>
                    <tr>
                      <th>Metric</th>
                      <th>Method</th>
                      <th>Observed</th>
                      <th>Expected</th>
                      <th>Severity</th>
                      <th>Finding</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detectedRows.map((item, idx) => (
                      <tr key={idx}>
                        <td style={{ fontWeight: 600 }}>{item.metric_name}</td>
                        <td style={{ fontSize: "12.5px", color: "#5e6472" }}>{item.method || "Statistical"}</td>
                        <td>{item.observed_value !== undefined ? Number(item.observed_value).toLocaleString() : "—"}</td>
                        <td>{item.expected_value !== undefined ? Number(item.expected_value).toLocaleString() : "—"}</td>
                        <td>
                          {item.severity && (
                            <span className={`severity-badge ${item.severity.toLowerCase()}`}>
                              {item.severity}
                            </span>
                          )}
                        </td>
                        <td style={{ fontSize: "12.5px", color: "#374151" }}>{item.description || "Outlier detected"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {data.explanation && (
          <div className="report-section">
            <h3>AI Root-Cause Explanation</h3>
            <p style={{ whiteSpace: "pre-line" }}>{data.explanation}</p>
          </div>
        )}

        {recommendations.length > 0 && (
          <div className="report-section">
            <h3>Recommended Actions</h3>
            <ul className="recommendation-list">
              {recommendations.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </div>
        )}

        {data.investigation_status === "pending" && (
          <div className="empty-state" style={{ padding: "32px" }}>
            <h3>Investigation not run yet</h3>
            <p>Click "Run AI Investigation" to analyze this anomaly.</p>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
