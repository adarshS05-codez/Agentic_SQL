import { Fragment, useState } from "react";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useAnomalies } from "../hooks/useMonitoring";
import "../monitoring.scss";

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

function CalculationBreakdown({ calc }) {
  if (!calc) return null;
  const parts = [`${fmtVal(calc.quantity)} × ${fmtVal(calc.unit_price)} = ${fmtVal(calc.subtotal)}`];
  if (calc.has_discount_col) parts.push(`- Discount (${fmtVal(calc.discount)})`);
  if (calc.has_tax_col) parts.push(`+ Tax (${fmtVal(calc.tax)})`);
  if (calc.has_shipping_col) parts.push(`+ Shipping (${fmtVal(calc.shipping_fee)})`);

  return (
    <div className="calc-breakdown">
      <strong>Calculation Breakdown:</strong>
      <span>{parts.join(" ")}</span>
      <span>= <strong>Calculated: {fmtVal(calc.calculated_total)}</strong></span>
      <span>| Recorded: <strong>{fmtVal(calc.recorded_total)}</strong></span>
      <span style={{ color: Math.abs(calc.difference) > 0.5 ? "#dc2626" : "#16a34a", fontWeight: 700 }}>
        (Difference: {fmtDiff(calc.difference)})
      </span>
    </div>
  );
}

export default function AnomalyDashboard() {
  const { anomalies, loading, running, investigatingId, runDetection, handleInvestigate } = useAnomalies();
  const [expandedIds, setExpandedIds] = useState({});

  const toggleExpand = (id) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const datasetName = anomalies[0]?.dataset_name || null;
  const totalChecked = anomalies[0]?.total_rows || 0;
  const recordsWithIssues = anomalies.length;
  const recordsPassed = totalChecked > 0 ? Math.max(0, totalChecked - recordsWithIssues) : 0;
  const totalIssuesFound = anomalies.reduce(
    (sum, a) => sum + (a.issues?.length > 0 ? a.issues.length : 1),
    0
  );

  const hasOrderColumns = anomalies.some(
    (a) => a.record_summary?.quantity !== undefined || a.record_summary?.unit_price !== undefined || a.calculation_breakdown
  );

  return (
    <DashboardLayout title="Orders Requiring Attention">
      <div className="page-header">
        <h1>Orders Requiring Attention</h1>
        <p>
          Business rule validation results for your active dataset
          {datasetName ? ` · ${datasetName}` : ""}.
        </p>
      </div>

      {/* Simplified Business Health Summary Banner */}
      <div className="health-banner">
        <div className="health-banner__top">
          <div>
            <div style={{ fontSize: "14px", fontWeight: 700, color: "#0f1117" }}>
              Validation Summary {datasetName ? `— ${datasetName}` : ""}
            </div>
            <div style={{ fontSize: "12.5px", color: "#6b7280", marginTop: "2px" }}>
              Checks order calculations, quantities, pricing, required fields, duplicates, and date sequences.
            </div>
          </div>
          <button className="btn-solid" onClick={runDetection} disabled={running}>
            {running ? "Validating..." : "Run Validation"}
          </button>
        </div>

        <div className="health-banner__stats">
          <div className="health-stat">
            <div className="stat-num">{totalChecked || "—"}</div>
            <div className="stat-label">Total Records Checked</div>
          </div>
          <div className="health-stat">
            <div className="stat-num danger">{recordsWithIssues}</div>
            <div className="stat-label">Records With Issues</div>
          </div>
          <div className="health-stat">
            <div className="stat-num success">{totalChecked ? recordsPassed : "—"}</div>
            <div className="stat-label">Records Passed</div>
          </div>
          <div className="health-stat">
            <div className="stat-num">{totalIssuesFound}</div>
            <div className="stat-label">Total Issues Found</div>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="loader-wrap"><div className="spinner" /></div>
      ) : anomalies.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">✓</div>
          <h3>No business rule violations found. All records passed validation.</h3>
          <p>Click "Run Validation" after uploading a new dataset to validate all records.</p>
        </div>
      ) : (
        <>
          {/* Summary Issue Cards (one card per affected record) */}
          <div className="issue-cards-grid">
            {anomalies.map((a) => {
              const calc = a.calculation_breakdown;
              const primary = a.issues?.[0] || {};
              const issueCount = a.issues?.length || 1;
              const showExpected = primary.expected_value ?? a.expected_value;
              const showActual = primary.actual_value ?? a.observed_value;
              const showDiff = primary.difference ?? a.difference;

              return (
                <div key={`card-${a.id}`} className="issue-card">
                  <div>
                    <div className="issue-card__head">
                      <span className="issue-card__id">
                        {a.record_key}
                        {issueCount > 1 ? ` · ${issueCount} issues` : ""}
                      </span>
                      <span className={`severity-badge ${severityClass(a.severity)}`}>{a.severity}</span>
                    </div>
                    <div className="issue-card__title">{a.issue_title || a.issue_type}</div>
                    <div className="issue-card__desc">{a.description}</div>
                  </div>

                  <div className="issue-card__metrics">
                    <div>
                      <div className="m-label">Actual</div>
                      <div className="m-val">{fmtVal(showActual)}</div>
                    </div>
                    {showExpected !== null && showExpected !== undefined && (
                      <div>
                        <div className="m-label">Expected</div>
                        <div className="m-val">{fmtVal(showExpected)}</div>
                      </div>
                    )}
                    {showDiff !== null && showDiff !== undefined && (
                      <div>
                        <div className="m-label">Difference</div>
                        <div className="m-val" style={{ color: typeof showDiff === "number" && showDiff !== 0 ? "#dc2626" : "#0f1117" }}>
                          {fmtDiff(showDiff)}
                        </div>
                      </div>
                    )}
                    <div>
                      <div className="m-label">Status</div>
                      <div className="m-val" style={{ textTransform: "capitalize" }}>{a.status}</div>
                    </div>
                  </div>

                  <button
                    type="button"
                    className={a.status === "investigated" ? "btn-outline" : "btn-solid"}
                    style={{ width: "100%", justifyContent: "center" }}
                    disabled={investigatingId === a.id}
                    onClick={() => handleInvestigate(a.id)}
                  >
                    {investigatingId === a.id
                      ? "Investigating..."
                      : a.status === "investigated"
                      ? "View Investigation Details →"
                      : "Investigate →"}
                  </button>
                </div>
              );
            })}
          </div>

          {/* Detailed Full-Width Expandable Table (one row per affected record) */}
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th style={{ width: "36px" }}></th>
                  <th>{hasOrderColumns ? "Order ID" : "Record"}</th>
                  {hasOrderColumns ? (
                    <>
                      <th>Date</th>
                      <th>Quantity</th>
                      <th>Unit Price</th>
                      <th>Discount</th>
                      <th>Recorded Total</th>
                      <th>Calculated Total</th>
                      <th>Difference</th>
                    </>
                  ) : (
                    <>
                      <th>Field</th>
                      <th>Actual Value</th>
                      <th>Expected Value</th>
                      <th>Difference</th>
                    </>
                  )}
                  <th>Issue</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {anomalies.map((a) => {
                  const isExpanded = Boolean(expandedIds[a.id]);
                  const summary = a.record_summary || {};
                  const calc = a.calculation_breakdown;
                  const rawFields = a.record_data || {};
                  const issues = a.issues?.length > 0 ? a.issues : [{
                    issue_type: a.issue_type,
                    title: a.issue_title,
                    severity: a.severity,
                    actual_value: a.observed_value,
                    expected_value: a.expected_value,
                    difference: a.difference,
                    explanation: a.description,
                  }];
                  const primary = issues[0] || {};

                  const recordedTotal = calc?.recorded_total ?? summary.total_amount ?? a.observed_value;
                  const calculatedTotal = calc?.calculated_total ?? null;
                  const diffVal = calc ? calc.difference : (a.difference ?? primary.difference);
                  const discountVal = summary.discount_amount ?? (summary.discount_percent !== undefined ? `${summary.discount_percent}%` : calc?.discount);

                  return (
                    <Fragment key={a.id}>
                      <tr className={`anomaly-row ${isExpanded ? "expanded" : ""}`}>
                        <td>
                          <button
                            type="button"
                            className="expand-btn"
                            onClick={() => toggleExpand(a.id)}
                            title={isExpanded ? "Collapse details" : "Expand details"}
                          >
                            {isExpanded ? "▾" : "▸"}
                          </button>
                        </td>
                        <td style={{ fontWeight: 600, color: "#0f1117" }}>
                          <div>{a.record_key || `Row #${a.row_index || a.id}`}</div>
                          {summary.customer_name && (
                            <div style={{ fontSize: "11.5px", color: "#6b7280", fontWeight: 400 }}>{summary.customer_name}</div>
                          )}
                        </td>

                        {hasOrderColumns ? (
                          <>
                            <td>{fmtVal(summary.date)}</td>
                            <td>{fmtVal(summary.quantity)}</td>
                            <td>{fmtVal(summary.unit_price)}</td>
                            <td>{fmtVal(discountVal)}</td>
                            <td style={{ fontWeight: 600 }}>{fmtVal(recordedTotal)}</td>
                            <td>{calculatedTotal !== null ? fmtVal(calculatedTotal) : "—"}</td>
                            <td>
                              <span className={`deviation ${typeof diffVal === "number" && diffVal < 0 ? "negative" : "positive"}`}>
                                {fmtDiff(diffVal)}
                              </span>
                            </td>
                          </>
                        ) : (
                          <>
                            <td>{a.metric_name}</td>
                            <td style={{ fontWeight: 600 }}>{fmtVal(a.observed_value)}</td>
                            <td>{fmtVal(a.expected_value)}</td>
                            <td>{fmtDiff(diffVal)}</td>
                          </>
                        )}

                        <td>
                          <div style={{ fontWeight: 600, fontSize: "12.5px", color: "#111827" }}>
                            {a.issue_title || a.issue_type}
                          </div>
                          {issues.length > 1 && (
                            <div style={{ fontSize: "11px", color: "#6b7280" }}>
                              +{issues.length - 1} more issue(s)
                            </div>
                          )}
                        </td>
                        <td>
                          <span className={`severity-badge ${severityClass(a.severity)}`}>{a.severity}</span>
                        </td>
                        <td>
                          <span className={`status-badge ${a.status}`}>{a.status}</span>
                        </td>
                        <td>
                          <button
                            className={a.status === "investigated" ? "btn-outline" : "btn-solid"}
                            style={{ fontSize: "12px", padding: "5px 12px" }}
                            disabled={investigatingId === a.id}
                            onClick={() => handleInvestigate(a.id)}
                          >
                            {investigatingId === a.id ? "Analyzing..." : a.status === "investigated" ? "View / Re-run" : "Investigate"}
                          </button>
                        </td>
                      </tr>

                      {isExpanded && (
                        <tr className="expanded-detail-row">
                          <td colSpan={hasOrderColumns ? 13 : 10}>
                            <div className="order-detail-panel">
                              <div className={`flagged-box ${severityClass(a.severity)}`}>
                                <div className="detail-section-title" style={{ color: "#111827", marginBottom: "8px" }}>
                                  Why was this order flagged?
                                </div>
                                {issues.map((iss, idx) => (
                                  <div key={idx} style={{ marginBottom: idx < issues.length - 1 ? "10px" : 0 }}>
                                    <div style={{ fontWeight: 600, fontSize: "13.5px", color: "#0f1117" }}>
                                      • {iss.title || iss.issue_type}
                                    </div>
                                    <div style={{ fontSize: "13px", color: "#374151", marginTop: "2px" }}>
                                      {iss.explanation}
                                    </div>
                                    <div style={{ fontSize: "12px", color: "#4b5563", marginTop: "4px", display: "flex", gap: "16px", flexWrap: "wrap" }}>
                                      <span><strong>Actual:</strong> {fmtVal(iss.actual_value)}</span>
                                      {iss.expected_value !== null && iss.expected_value !== undefined && (
                                        <span><strong>Expected:</strong> {fmtVal(iss.expected_value)}</span>
                                      )}
                                      {iss.difference !== null && iss.difference !== undefined && (
                                        <span><strong>Difference:</strong> {fmtDiff(iss.difference)}</span>
                                      )}
                                    </div>
                                  </div>
                                ))}
                                <CalculationBreakdown calc={calc} />
                              </div>

                              {Object.keys(rawFields).length > 0 && (
                                <div>
                                  <div className="detail-section-title">
                                    Complete Record Details (Row #{a.row_index || summary.row_number || "—"})
                                  </div>
                                  <div className="order-fields-grid">
                                    {Object.entries(rawFields).map(([colName, colVal]) => (
                                      <div key={colName} className="order-field-box">
                                        <div className="field-label">{colName}</div>
                                        <div className="field-val">{fmtVal(colVal)}</div>
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
