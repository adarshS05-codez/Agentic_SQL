import { useParams, Link } from "react-router-dom";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useInvestigationDetails } from "../hooks/useInvestigations";
import FormattedMarkdown from "../../../utils/formatMarkdown";
import "../investigation.scss";

function fmtVal(val) {
  if (val === null || val === undefined || val === "") return "—";
  if (typeof val === "number") {
    return Number.isInteger(val) ? val.toLocaleString() : val.toLocaleString(undefined, { maximumFractionDigits: 2 });
  }
  return String(val);
}

function fmtDiff(val) {
  if (val === null || val === undefined || val === "") return "—";
  if (typeof val === "number") {
    const sign = val > 0 ? "+" : "";
    return `${sign}${val.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
  }
  return String(val);
}

function severityClass(sev) {
  const s = String(sev || "info").toLowerCase();
  if (s === "critical" || s === "high") return "critical";
  if (s === "warning" || s === "medium") return "warning";
  return "info";
}

export default function InvestigationDetails() {
  const { id } = useParams();
  const { data, loading, running, runInvestigation } = useInvestigationDetails(id);

  if (loading) return <DashboardLayout title="Investigation"><div className="loader-wrap"><div className="spinner" /></div></DashboardLayout>;
  if (!data) return <DashboardLayout title="Investigation"><div className="empty-state"><h3>Investigation not found</h3></div></DashboardLayout>;

  const evidence = data.collected_evidence || {};
  const recommendations = data.recommendations || [];
  const selectedAgents = evidence.selected_agents || [];
  const anomCtx = evidence.anomaly_context || null;
  const recordData = evidence.record_data || anomCtx?.record_data || {};
  const calc = evidence.calculation_breakdown || anomCtx?.calculation_breakdown || null;
  const issues = (evidence.issues?.length ? evidence.issues : anomCtx?.issues) || [];
  const anomSummary = evidence.anomaly_summary || null;
  const matchingRows = anomSummary?.matching_rows || [];

  const recordTitle = anomCtx?.record_key || `Anomaly #${data.anomaly_id}`;

  return (
    <DashboardLayout title="Investigation Report">
      <div className="page-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "12px" }}>
        <div>
          <h1>Investigation #{data.id} — {recordTitle}</h1>
          <p>
            {anomCtx?.dataset_name ? `${anomCtx.dataset_name} · ` : ""}
            {anomCtx?.issue_type ? `${anomCtx.issue_type} · ` : ""}
            <span className={`status-badge ${data.investigation_status}`}>
              {data.investigation_status}
            </span>
          </p>
        </div>
        <Link to="/anomalies" className="btn-outline" style={{ fontSize: "13px" }}>
          ← Back to Orders Requiring Attention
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
        {/* 1. Detected Issue & Why It Was Flagged */}
        {(anomCtx || issues.length > 0) && (
          <div className="report-section">
            <h3>Why Was This Record Flagged?</h3>

            {anomCtx && (
              <div className="evidence-grid">
                <div className="evidence-cell">
                  <div className="label">Record / Order</div>
                  <div className="value">{recordTitle}</div>
                </div>
                <div className="evidence-cell">
                  <div className="label">Issue Type</div>
                  <div className="value">{anomCtx.issue_type || "Flagged Issue"}</div>
                </div>
                <div className="evidence-cell">
                  <div className="label">Actual Value</div>
                  <div className="value">{fmtVal(anomCtx.observed_value)}</div>
                </div>
                {anomCtx.expected_value !== null && anomCtx.expected_value !== undefined && (
                  <div className="evidence-cell">
                    <div className="label">Expected Value</div>
                    <div className="value">{fmtVal(anomCtx.expected_value)}</div>
                  </div>
                )}
                {anomCtx.difference !== null && anomCtx.difference !== undefined && (
                  <div className="evidence-cell">
                    <div className="label">Difference</div>
                    <div className="value">{fmtDiff(anomCtx.difference)}</div>
                  </div>
                )}
                <div className="evidence-cell">
                  <div className="label">Severity</div>
                  <div className="value">
                    <span className={`severity-badge ${severityClass(anomCtx.severity)}`}>
                      {anomCtx.severity}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {issues.length > 0 ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "10px", marginBottom: "14px" }}>
                {issues.map((iss, idx) => (
                  <div
                    key={idx}
                    style={{
                      background: "#f8fafc",
                      border: "1px solid #e2e8f0",
                      borderRadius: "8px",
                      padding: "12px 14px",
                    }}
                  >
                    <div style={{ fontWeight: 700, fontSize: "13.5px", color: "#0f1117" }}>
                      {iss.title || iss.issue_type}
                    </div>
                    <div style={{ fontSize: "13px", color: "#374151", marginTop: "4px" }}>
                      {iss.explanation}
                    </div>
                    <div style={{ fontSize: "12px", color: "#4b5563", marginTop: "6px", display: "flex", gap: "16px", flexWrap: "wrap" }}>
                      <span><strong>Actual:</strong> {fmtVal(iss.actual_value)}</span>
                      <span><strong>Expected:</strong> {fmtVal(iss.expected_value)}</span>
                      <span><strong>Difference:</strong> {fmtDiff(iss.difference)}</span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              anomCtx?.description && (
                <p style={{ fontSize: "13.5px", color: "#374151", marginBottom: "12px" }}>
                  {anomCtx.description}
                </p>
              )
            )}

            {calc && (
              <div style={{
                background: "#f8fafc",
                border: "1px solid #e2e8f0",
                borderRadius: "8px",
                padding: "12px 14px",
                fontSize: "13px",
                color: "#111827",
              }}>
                <strong>Calculation Breakdown:</strong>{" "}
                {fmtVal(calc.quantity)} × {fmtVal(calc.unit_price)} = {fmtVal(calc.subtotal)}
                {calc.has_discount_col ? ` - Discount (${fmtVal(calc.discount)})` : ""}
                {calc.has_tax_col ? ` + Tax (${fmtVal(calc.tax)})` : ""}
                {calc.has_shipping_col ? ` + Shipping (${fmtVal(calc.shipping_fee)})` : ""}
                {" = "}
                <strong>Calculated: {fmtVal(calc.calculated_total)}</strong>
                {" | "}
                <strong>Recorded: {fmtVal(calc.recorded_total)}</strong>
                {" "}
                <span style={{ color: Math.abs(calc.difference) > 0.5 ? "#dc2626" : "#16a34a", fontWeight: 700 }}>
                  (Difference: {fmtDiff(calc.difference)})
                </span>
              </div>
            )}
          </div>
        )}

        {/* 2. Complete Original Record Details */}
        {Object.keys(recordData).length > 0 && (
          <div className="report-section">
            <h3>Complete Record Information {anomCtx?.row_index ? `(Row #${anomCtx.row_index})` : ""}</h3>
            <div className="evidence-grid">
              {Object.entries(recordData).map(([colName, colVal]) => (
                <div key={colName} className="evidence-cell">
                  <div className="label">{colName}</div>
                  <div className="value">{fmtVal(colVal)}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 3. AI Root-Cause Explanation */}
        {data.explanation && (
          <div className="report-section">
            <h3>Root-Cause Analysis</h3>
            {selectedAgents.length > 0 && (
              <div className="agent-pills">
                {selectedAgents.map((ag) => (
                  <span key={ag}>{ag.replace("_", " ")}</span>
                ))}
              </div>
            )}
            <FormattedMarkdown text={data.explanation} />
          </div>
        )}

        {/* 4. Supporting Evidence */}
        {(evidence.sql || matchingRows.length > 0) && (
          <div className="report-section">
            <h3>Supporting Evidence</h3>
            {evidence.sql && (
              <div className="sql-snippet">
                <strong>Executed Query:</strong> {evidence.sql}
              </div>
            )}
            {matchingRows.length > 0 && (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      {Object.keys(matchingRows[0]).map((col) => (
                        <th key={col}>{col === "_row" ? "Row #" : col}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {matchingRows.map((row, idx) => (
                      <tr key={idx}>
                        {Object.keys(matchingRows[0]).map((col) => (
                          <td key={col}>{fmtVal(row[col])}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* 5. Recommended Actions */}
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
            <p>Click "Run AI Investigation" to analyze this record.</p>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
