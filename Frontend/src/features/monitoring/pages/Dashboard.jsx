import { Link, useNavigate } from "react-router-dom";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useDashboardOverview } from "../hooks/useMonitoring";
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip
} from "recharts";
import {
  TrendingUp, ShoppingCart, DollarSign, XCircle, AlertCircle,
  BarChart2, AlertTriangle, Upload, Database, Package, Percent, IndianRupee, Hash
} from "lucide-react";
import "../monitoring.scss";

function getKpiIcon(label) {
  const l = String(label || "").toLowerCase();
  if (l.includes("percent") || l.includes("pct") || l.includes("rate")) return <Percent size={18} />;
  if (l.includes("quantity") || l.includes("qty") || l.includes("unit") && !l.includes("price")) return <Package size={18} />;
  if (l.includes("price") || l.includes("amount") || l.includes("tax") || l.includes("fee") || l.includes("revenue") || l.includes("sales") || l.includes("discount") || l.includes("cost")) {
    return <IndianRupee size={18} />;
  }
  return <Hash size={18} />;
}

function isCurrencyMetric(label) {
  const l = String(label || "").toLowerCase();
  return !l.includes("percent") && !l.includes("pct") && (
    l.includes("price") || l.includes("amount") || l.includes("tax") ||
    l.includes("fee") || l.includes("revenue") || l.includes("sales") ||
    l.includes("discount") || l.includes("cost")
  );
}

function isPercentMetric(label) {
  const l = String(label || "").toLowerCase();
  return l.includes("percent") || l.includes("pct") || l.includes("rate");
}

function fmtOverviewVal(val) {
  if (val === null || val === undefined || val === "") return "—";
  if (typeof val === "number") {
    return Number.isInteger(val) ? val.toLocaleString("en-IN") : val.toLocaleString("en-IN", { maximumFractionDigits: 2 });
  }
  return String(val);
}

function severityBadgeClass(sev) {
  const s = String(sev || "info").toLowerCase();
  if (s === "critical" || s === "high") return "critical";
  if (s === "warning" || s === "medium") return "warning";
  return "info";
}

export default function Dashboard() {
  const { kpis, anomalies, trends, loading, error, hasData } = useDashboardOverview();
  const navigate = useNavigate();

  const trendRows = (trends?.trends || []).slice(-10);
  const trendMetricLabel = (trends?.metric_name || "Metric").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  return (
    <DashboardLayout title="Dashboard">
      <div className="page-header">
        <h1>Business Overview</h1>
        <p>Key metrics and anomaly monitoring across your uploaded dataset</p>
      </div>

      {loading && (
        <div className="loader-wrap"><div className="spinner" /></div>
      )}

      {error && (
        <div className="alert-box error">{error}</div>
      )}

      {!loading && !error && hasData && (
        <>
          {/* Quick Actions (Screenshot 2 style) */}
          <div className="quick-actions-grid">
            <button type="button" className="quick-action-card mint" onClick={() => navigate("/upload")}>
              <div className="quick-action-card__icon"><Upload size={18} color="#16a34a" /></div>
              <div>
                <h3>Import Dataset</h3>
                <p>Profile CSV & clarify schema</p>
              </div>
            </button>
            <button type="button" className="quick-action-card sky" onClick={() => navigate("/analytics")}>
              <div className="quick-action-card__icon"><Database size={18} color="#2563eb" /></div>
              <div>
                <h3>Ask SQL AI Analyst</h3>
                <p>DuckDB SQL + charts in seconds</p>
              </div>
            </button>
            <button type="button" className="quick-action-card peach" onClick={() => navigate("/anomalies")}>
              <div className="quick-action-card__icon"><AlertTriangle size={18} color="#ea580c" /></div>
              <div>
                <h3>Inspect Anomalies ({anomalies.length})</h3>
                <p>Business rule checks + root-cause reports</p>
              </div>
            </button>
          </div>

          {/* Universal Dynamic KPI Grid */}
          <div className="kpi-grid">
            {kpis.kpi_metrics && kpis.kpi_metrics.length > 0 ? (
              kpis.kpi_metrics.map((m, idx) => {
                const isPct = isPercentMetric(m.label);
                const isCurr = isCurrencyMetric(m.label);
                const prefix = isCurr ? "₹" : "";
                const mainVal = isPct ? m.average : m.total;
                const mainSuffix = isPct ? "%" : "";
                const subLabel = isPct
                  ? `Range: ${m.min ?? 0}% – ${m.max ?? 0}%`
                  : `Avg: ${prefix}${typeof m.average === "number" ? m.average.toLocaleString("en-IN", { maximumFractionDigits: 2 }) : m.average}`;

                return (
                  <div className="kpi-card" key={idx}>
                    <div className={`kpi-card__icon ${idx % 3 === 0 ? "blue" : (idx % 3 === 1 ? "green" : "amber")}`}>
                      {getKpiIcon(m.label)}
                    </div>
                    <div className="kpi-card__label">
                      {m.label} {isPct ? "(Avg)" : "(Total)"}
                    </div>
                    <div className="kpi-card__value">
                      {prefix}{typeof mainVal === "number" ? mainVal.toLocaleString("en-IN", { maximumFractionDigits: 2 }) : mainVal}{mainSuffix}
                    </div>
                    <div className="kpi-card__sub">
                      {subLabel}
                      {m.min !== undefined && m.max !== undefined && !isPct ? ` · Min ${prefix}${Number(m.min).toLocaleString("en-IN")} / Max ${prefix}${Number(m.max).toLocaleString("en-IN")}` : ""}
                    </div>
                  </div>
                );
              })
            ) : (
              <>
                <div className="kpi-card">
                  <div className="kpi-card__icon blue"><DollarSign size={18} /></div>
                  <div className="kpi-card__label">Total Revenue</div>
                  <div className="kpi-card__value">₹{Number(kpis.total_revenue || 0).toLocaleString("en-IN")}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-card__icon green"><ShoppingCart size={18} /></div>
                  <div className="kpi-card__label">Total Orders</div>
                  <div className="kpi-card__value">{(kpis.total_orders || 0).toLocaleString()}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-card__icon blue"><TrendingUp size={18} /></div>
                  <div className="kpi-card__label">Avg Order Value</div>
                  <div className="kpi-card__value">₹{Number(kpis.average_order_value || 0).toLocaleString("en-IN")}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-card__icon amber"><XCircle size={18} /></div>
                  <div className="kpi-card__label">Cancellation Rate</div>
                  <div className="kpi-card__value">{Number(kpis.cancellation_rate || 0).toFixed(1)}%</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-card__icon red"><AlertCircle size={18} /></div>
                  <div className="kpi-card__label">Payment Failure</div>
                  <div className="kpi-card__value">{Number(kpis.payment_failure_rate || 0).toFixed(1)}%</div>
                </div>
              </>
            )}
          </div>

          {/* Trend Chart */}
          {trendRows.length > 0 && (
            <div className="section-card">
              <div className="section-card__header" style={{ marginBottom: "14px" }}>
                <div>
                  <h2>{trendMetricLabel} Trend</h2>
                  <p style={{ fontSize: "12px", color: "#6b7280", marginTop: "2px" }}>
                    Recent {trendRows.length} periods
                  </p>
                </div>
                <Link to="/analytics" className="btn-ghost" style={{ fontSize: "12px" }}>
                  Open Analytics →
                </Link>
              </div>
              <div style={{ width: "100%", height: 220 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trendRows} margin={{ top: 8, right: 10, left: -12, bottom: 0 }}>
                    <defs>
                      <linearGradient id="overviewTrendGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#2563eb" stopOpacity={0.22} />
                        <stop offset="95%" stopColor="#2563eb" stopOpacity={0.02} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
                    <XAxis dataKey="period" tick={{ fontSize: 11, fill: "#6b7280" }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fontSize: 11, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={(v) => (v >= 1000 ? `${(v / 1000).toFixed(1)}k` : v)} />
                    <Tooltip formatter={(val) => [fmtOverviewVal(val), trendMetricLabel]} />
                    <Area type="monotone" dataKey="revenue" stroke="#2563eb" strokeWidth={2.5} fill="url(#overviewTrendGrad)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Recent Flagged Records Section */}
          {anomalies.length > 0 && (
            <div className="section-card">
              <div className="section-card__header">
                <h2>Recent Orders Requiring Attention</h2>
                <Link to="/anomalies" className="btn-ghost" style={{ fontSize: "12.5px" }}>
                  View all ({anomalies.length}) →
                </Link>
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Record / Order ID</th>
                      <th>Issue</th>
                      <th>Actual</th>
                      <th>Expected</th>
                      <th>Severity</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {anomalies.slice(0, 5).map((a) => (
                      <tr key={a.id}>
                        <td style={{ fontWeight: 600, color: "#0f1117" }}>
                          {a.record_key || a.metric_name}
                        </td>
                        <td>
                          <div style={{ fontWeight: 600, fontSize: "13px", color: "#111827" }}>
                            {a.issue_title || a.issue_type || a.metric_name}
                          </div>
                          {a.description && (
                            <div style={{ fontSize: "12px", color: "#6b7280", maxWidth: "340px" }}>
                              {a.description}
                            </div>
                          )}
                        </td>
                        <td style={{ fontWeight: 600 }}>{fmtOverviewVal(a.observed_value)}</td>
                        <td>{fmtOverviewVal(a.expected_value)}</td>
                        <td>
                          <span className={`severity-badge ${severityBadgeClass(a.severity)}`}>
                            {a.severity}
                          </span>
                        </td>
                        <td>
                          <span className={`status-badge ${a.status}`}>{a.status}</span>
                        </td>
                        <td>
                          <button
                            className="btn-outline"
                            style={{ fontSize: "12px", padding: "4px 10px" }}
                            onClick={() => navigate("/anomalies")}
                          >
                            Review
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}

      {!loading && !error && !hasData && (
        <div className="empty-state">
          <div className="empty-icon">📊</div>
          <h3>No dataset loaded</h3>
          <p>Upload your CSV or Excel file to see business metrics and automated anomaly detection.</p>
          <div style={{ marginTop: "16px" }}>
            <Link to="/upload" className="btn-solid">Upload Dataset</Link>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
