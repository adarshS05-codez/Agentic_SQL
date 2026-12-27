import DashboardLayout from "../../../layouts/DashboardLayout";
import { useSalesAnalytics } from "../hooks/useMonitoring";
import {
  ResponsiveContainer, BarChart, Bar, AreaChart, Area, LineChart, Line,
  PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip
} from "recharts";
import { Send, Sparkles, AlertCircle, Database } from "lucide-react";
import "../monitoring.scss";

const PIE_COLORS = ["#2563eb", "#16a34a", "#f59e0b", "#7c3aed", "#ec4899", "#06b6d4"];

function formatNumber(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "0";
  return Number(val).toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function CustomTrendTooltip({ active, payload, label, metricLabel }) {
  if (!active || !payload || !payload.length) return null;
  const row = payload[0].payload;
  return (
    <div style={{
      background: "#ffffff",
      border: "1px solid #e6e8ec",
      borderRadius: "10px",
      padding: "10px 14px",
      boxShadow: "0 8px 24px rgba(15,17,23,0.08)",
      fontSize: "12.5px"
    }}>
      <div style={{ fontWeight: 700, color: "#0f1117", marginBottom: "4px" }}>{label}</div>
      <div style={{ color: "#2563eb", fontWeight: 700 }}>
        {metricLabel}: {formatNumber(row.revenue)}
      </div>
      <div style={{ color: "#5e6472", marginTop: "2px" }}>
        Avg: {formatNumber(row.average)} · Records: {row.orders}
      </div>
    </div>
  );
}

function DynamicAgentChart({ chart }) {
  if (!chart?.ok || !chart?.data?.length) return null;
  const { chart_type, x_key, y_key, data, title } = chart;

  return (
    <div style={{ marginTop: "18px", background: "#ffffff", border: "1px solid #e6e8ec", borderRadius: "10px", padding: "16px" }}>
      <div style={{ fontSize: "13px", fontWeight: 700, color: "#0f1117", marginBottom: "12px" }}>
        {title || "Visualization"}
      </div>
      <div style={{ width: "100%", height: 250 }}>
        <ResponsiveContainer width="100%" height="100%">
          {chart_type === "line" ? (
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
              <XAxis dataKey={x_key} tick={{ fontSize: 12, fill: "#6b7280" }} />
              <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} />
              <Tooltip />
              <Line type="monotone" dataKey={y_key} stroke="#2563eb" strokeWidth={2.5} dot={{ r: 3 }} />
            </LineChart>
          ) : chart_type === "pie" ? (
            <PieChart>
              <Pie data={data} dataKey={y_key} nameKey={x_key} cx="50%" cy="50%" outerRadius={85} label>
                {data.map((_, idx) => (
                  <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          ) : (
            <BarChart data={data} barSize={28}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
              <XAxis dataKey={x_key} tick={{ fontSize: 12, fill: "#6b7280" }} />
              <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} />
              <Tooltip />
              <Bar dataKey={y_key} fill="#2563eb" radius={[5, 5, 0, 0]} />
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}

import FormattedMarkdown from "../../../utils/formatMarkdown";

function formatCellValue(val) {
  if (val === null || val === undefined || val === "") return "—";
  if (typeof val === "number") {
    return Number.isInteger(val) ? val.toLocaleString() : val.toLocaleString(undefined, { maximumFractionDigits: 2 });
  }
  return String(val);
}

function formatSqlMultiline(sql) {
  if (!sql) return "";
  return String(sql)
    .replace(/\s+(FROM|WHERE|GROUP BY|HAVING|ORDER BY|LIMIT|LEFT JOIN|RIGHT JOIN|INNER JOIN|JOIN)\s+/gi, "\n$1 ")
    .trim();
}

export default function SalesAnalytics() {
  const {
    trendData, period, setPeriod, selectedMetric, setSelectedMetric,
    chartMode, setChartMode, loading, query, setQuery, asking, aiResponse,
    askError, handleAsk,
  } = useSalesAnalytics();

  const trends = trendData.trends || [];
  const segments = trendData.segment_breakdown || [];
  const metricLabel = (trendData.metric_name || "Value").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  const totalMetric = trends.reduce((acc, t) => acc + (Number(t.revenue) || 0), 0);
  const peakRow = trends.reduce((best, t) => (!best || t.revenue > best.revenue ? t : best), null);
  const sqlRows = aiResponse?.sql_result?.rows || [];
  const sqlCols = aiResponse?.sql_result?.columns || [];

  return (
    <DashboardLayout title="AI SQL & Analytics">
      <div className="page-header">
        <h1>AI SQL & Analytics</h1>
        <p>LangGraph Supervisor routes your question across Profiling, DuckDB SQL, Anomaly, and Visualization specialists.</p>
      </div>

      {/* Supervisor Natural Language Query Box */}
      <div className="section-card" style={{ background: "#ffffff", border: "1px solid #bfdbfe", boxShadow: "0 2px 10px rgba(37,99,235,0.06)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "10px" }}>
          <Sparkles size={18} color="#2563eb" />
          <h2 style={{ fontSize: "15.5px", fontWeight: 700, margin: 0, color: "#0f1117" }}>
            Ask Cereon Multi-Agent Analyst
          </h2>
        </div>
        <p style={{ fontSize: "13px", color: "#5e6472", marginBottom: "14px" }}>
          Try: <em>"How many rows are in my dataset?"</em>, <em>"Total revenue by product_category with a bar chart"</em>, or <em>"Check for unusual outliers"</em>.
        </p>

        <form onSubmit={handleAsk} style={{ display: "flex", gap: "10px" }}>
          <input
            type="text"
            placeholder="Ask a natural-language question about your dataset..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            style={{
              flex: 1,
              padding: "10px 14px",
              border: "1px solid #d1d5db",
              borderRadius: "8px",
              fontSize: "13.5px",
            }}
          />
          <button type="submit" className="btn-solid" disabled={asking || !query.trim()}>
            {asking ? "Routing..." : <><Send size={14} /> Ask</>}
          </button>
        </form>

        {askError && (
          <div style={{ color: "#dc2626", fontSize: "13px", marginTop: "10px", display: "flex", alignItems: "center", gap: "6px" }}>
            <AlertCircle size={14} /> {askError}
          </div>
        )}

        {aiResponse && (
          <div style={{
            marginTop: "20px",
            background: "#f8f9fb",
            border: "1px solid #e6e8ec",
            borderRadius: "12px",
            padding: "18px"
          }}>
            {aiResponse.selected_agents?.length > 0 && (
              <div style={{ display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "12px" }}>
                {aiResponse.selected_agents.map((ag) => (
                  <span key={ag} style={{
                    fontSize: "11px",
                    fontWeight: 700,
                    padding: "3px 9px",
                    borderRadius: "999px",
                    background: "#bef264",
                    color: "#365314",
                    textTransform: "uppercase"
                  }}>
                    {ag.replace("_", " ")}
                  </span>
                ))}
              </div>
            )}

            <div style={{ marginBottom: "12px" }}>
              <FormattedMarkdown text={aiResponse.explanation} />
            </div>

            {aiResponse.sql_result?.sql && (
              <div style={{
                padding: "10px 14px",
                borderRadius: "8px",
                background: "#ffffff",
                border: "1px solid #e6e8ec",
                marginBottom: "12px"
              }}>
                <div style={{ display: "flex", alignItems: "center", gap: "6px", marginBottom: "6px", fontSize: "11px", fontWeight: 700, textTransform: "uppercase", color: "#6b7280" }}>
                  <Database size={13} color="#2563eb" />
                  <span>Executed SQL Query</span>
                </div>
                <pre style={{
                  margin: 0,
                  fontSize: "12.5px",
                  lineHeight: "1.55",
                  fontFamily: "monospace",
                  color: "#1f2937",
                  whiteSpace: "pre-wrap",
                  overflowX: "auto",
                }}>
                  {formatSqlMultiline(aiResponse.sql_result.sql)}
                </pre>
              </div>
            )}

            <DynamicAgentChart chart={aiResponse.chart} />

            {sqlRows.length > 0 && (
              <div className="table-wrap" style={{ marginTop: "16px" }}>
                <table>
                  <thead>
                    <tr>
                      {sqlCols.map((c) => <th key={c}>{c}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {sqlRows.slice(0, 12).map((row, idx) => (
                      <tr key={idx}>
                        {sqlCols.map((c) => (
                          <td key={c}>{formatCellValue(row[c])}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {aiResponse.recommendations?.length > 0 && (
              <div style={{ marginTop: "16px" }}>
                <div style={{ fontSize: "11.5px", fontWeight: 700, textTransform: "uppercase", color: "#4b5563", marginBottom: "6px" }}>
                  Recommended Actions:
                </div>
                <ul style={{ paddingLeft: "18px", fontSize: "13px", color: "#374151" }}>
                  {aiResponse.recommendations.map((rec, i) => (
                    <li key={i} style={{ marginBottom: "4px" }}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Dataset Trend Chart */}
      <div className="section-card">
        <div className="section-card__header" style={{ flexWrap: "wrap", gap: "12px" }}>
          <div>
            <h2>Performance Trend — {metricLabel}</h2>
            <p style={{ fontSize: "12.5px", color: "#6b7280", margin: "2px 0 0" }}>
              {trendData.date_column
                ? `Grouped by "${trendData.date_column}" (${period})`
                : "Upload a dataset with date & numeric columns"}
            </p>
          </div>

          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
            {trendData.available_metrics?.length > 1 && (
              <select
                value={selectedMetric}
                onChange={(e) => setSelectedMetric(e.target.value)}
                style={{
                  padding: "5px 10px",
                  borderRadius: "6px",
                  border: "1px solid #e6e8ec",
                  fontSize: "12.5px",
                  fontWeight: 600,
                  background: "#ffffff",
                  color: "#0f1117",
                }}
              >
                {trendData.available_metrics.map((m) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            )}

            <div style={{ display: "flex", gap: "4px", background: "#f5f6f8", padding: "3px", borderRadius: "8px" }}>
              {["daily", "weekly", "monthly"].map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPeriod(p)}
                  style={{
                    fontSize: "12px",
                    fontWeight: 600,
                    padding: "4px 10px",
                    borderRadius: "6px",
                    textTransform: "capitalize",
                    background: period === p ? "#ffffff" : "transparent",
                    color: period === p ? "#2563eb" : "#5e6472",
                    boxShadow: period === p ? "0 1px 2px rgba(0,0,0,0.06)" : "none",
                  }}
                >
                  {p}
                </button>
              ))}
            </div>

            <div style={{ display: "flex", gap: "4px", background: "#f5f6f8", padding: "3px", borderRadius: "8px" }}>
              {["area", "bar"].map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setChartMode(mode)}
                  style={{
                    fontSize: "12px",
                    fontWeight: 600,
                    padding: "4px 10px",
                    borderRadius: "6px",
                    textTransform: "capitalize",
                    background: chartMode === mode ? "#111318" : "transparent",
                    color: chartMode === mode ? "#ffffff" : "#5e6472",
                  }}
                >
                  {mode}
                </button>
              ))}
            </div>
          </div>
        </div>

        {trends.length > 0 && (
          <div style={{ display: "flex", gap: "20px", flexWrap: "wrap", padding: "0 4px 16px", borderBottom: "1px solid #f0f1f4", marginBottom: "16px" }}>
            <div>
              <div style={{ fontSize: "11px", fontWeight: 600, color: "#949ba8", textTransform: "uppercase" }}>Total {metricLabel}</div>
              <div style={{ fontSize: "20px", fontWeight: 800, color: "#0f1117" }}>{formatNumber(totalMetric)}</div>
            </div>
            {peakRow && (
              <div>
                <div style={{ fontSize: "11px", fontWeight: 600, color: "#949ba8", textTransform: "uppercase" }}>Peak ({peakRow.period})</div>
                <div style={{ fontSize: "20px", fontWeight: 800, color: "#2563eb" }}>{formatNumber(peakRow.revenue)}</div>
              </div>
            )}
            <div>
              <div style={{ fontSize: "11px", fontWeight: 600, color: "#949ba8", textTransform: "uppercase" }}>Data Points</div>
              <div style={{ fontSize: "20px", fontWeight: 800, color: "#16a34a" }}>{trends.length}</div>
            </div>
          </div>
        )}

        {loading ? (
          <div className="loader-wrap"><div className="spinner" /></div>
        ) : trends.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📈</div>
            <h3>No trend data available</h3>
            <p>Upload a dataset containing date and numeric values to see time-series trends.</p>
          </div>
        ) : (
          <div className="chart-wrap" style={{ padding: "8px 0 0" }}>
            <ResponsiveContainer width="100%" height={300}>
              {chartMode === "area" ? (
                <AreaChart data={trends} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                  <defs>
                    <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2563eb" stopOpacity={0.22} />
                      <stop offset="95%" stopColor="#2563eb" stopOpacity={0.01} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
                  <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={(v) => v >= 1000 ? `${(v / 1000).toFixed(1)}k` : v} />
                  <Tooltip content={<CustomTrendTooltip metricLabel={metricLabel} />} />
                  <Area type="monotone" dataKey="revenue" stroke="#2563eb" strokeWidth={2.5} fill="url(#trendGrad)" activeDot={{ r: 5 }} />
                </AreaChart>
              ) : (
                <BarChart data={trends} barSize={28} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
                  <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={(v) => v >= 1000 ? `${(v / 1000).toFixed(1)}k` : v} />
                  <Tooltip content={<CustomTrendTooltip metricLabel={metricLabel} />} cursor={{ fill: "rgba(37,99,235,0.05)" }} />
                  <Bar dataKey="revenue" fill="#2563eb" radius={[6, 6, 0, 0]} />
                </BarChart>
              )}
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Segment Breakdown Chart */}
      {segments.length > 0 && (
        <div className="section-card">
          <div className="section-card__header">
            <div>
              <h2>Top Segments by {(trendData.segment_column || "Category").replace(/_/g, " ")}</h2>
              <p style={{ fontSize: "12.5px", color: "#6b7280", margin: "2px 0 0" }}>
                Total {metricLabel} grouped by {trendData.segment_column}
              </p>
            </div>
          </div>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={segments} layout="vertical" margin={{ top: 4, right: 24, left: 20, bottom: 4 }} barSize={20}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={(v) => v >= 1000 ? `${(v / 1000).toFixed(1)}k` : v} />
                <YAxis type="category" dataKey="label" width={110} tick={{ fontSize: 12, fill: "#0f1117", fontWeight: 600 }} axisLine={false} tickLine={false} />
                <Tooltip formatter={(val) => [formatNumber(val), metricLabel]} />
                <Bar dataKey="value" fill="#2563eb" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
