import { useEffect, useState } from "react";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useSalesAnalytics } from "../hooks/useMonitoring";
import { monitoringApi } from "../services/monitoring.api";
import {
  ResponsiveContainer, BarChart, Bar, AreaChart, Area, LineChart, Line,
  PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ReferenceLine
} from "recharts";
import { Send, Sparkles, AlertCircle, Database, SlidersHorizontal } from "lucide-react";
import "../monitoring.scss";

const CHART_COLORS = ["#2563eb", "#16a34a", "#f59e0b", "#7c3aed", "#ec4899", "#06b6d4", "#0ea5e9", "#f97316"];

function formatNumber(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "0";
  return Number(val).toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function formatAxisTick(v) {
  if (typeof v !== "number") return v;
  if (Math.abs(v) >= 100000) return `${(v / 100000).toFixed(1)}L`;
  if (Math.abs(v) >= 1000) return `${(v / 1000).toFixed(1)}k`;
  return v;
}

function CustomAgentTooltip({ active, payload, label, yLabel }) {
  if (!active || !payload || !payload.length) return null;
  const item = payload[0];
  const titleText = label || item.name || "";
  return (
    <div style={{
      background: "#ffffff",
      border: "1px solid #e6e8ec",
      borderRadius: "10px",
      padding: "10px 14px",
      boxShadow: "0 8px 24px rgba(15,17,23,0.08)",
      fontSize: "12.5px"
    }}>
      {titleText && <div style={{ fontWeight: 700, color: "#0f1117", marginBottom: "4px" }}>{titleText}</div>}
      <div style={{ color: "#2563eb", fontWeight: 700 }}>
        {yLabel || item.name}: {formatNumber(item.value)}
      </div>
    </div>
  );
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
  const [mode, setMode] = useState(chart?.chart_type || "bar");

  useEffect(() => {
    if (chart?.chart_type) setMode(chart.chart_type);
  }, [chart?.chart_type, chart?.title]);

  if (!chart?.ok || !chart?.data?.length) return null;
  const { x_key, y_key, data, title } = chart;
  const yLabel = String(y_key || "Value").replace(/_/g, " ");

  return (
    <div style={{ marginTop: "18px", background: "#ffffff", border: "1px solid #e6e8ec", borderRadius: "12px", padding: "18px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "14px" }}>
        <div style={{ fontSize: "13.5px", fontWeight: 700, color: "#0f1117" }}>
          {title || "Visualization"}
        </div>
        <div style={{ display: "flex", gap: "4px", background: "#f5f6f8", padding: "3px", borderRadius: "8px" }}>
          {[
            { id: "bar", label: "Bar" },
            { id: "area", label: "Area" },
            { id: "line", label: "Line" },
            { id: "pie", label: "Donut" },
          ].map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => setMode(opt.id)}
              style={{
                fontSize: "11.5px",
                fontWeight: 600,
                padding: "4px 10px",
                borderRadius: "6px",
                background: mode === opt.id ? "#111318" : "transparent",
                color: mode === opt.id ? "#ffffff" : "#5e6472",
              }}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      <div style={{ width: "100%", height: 280 }}>
        <ResponsiveContainer width="100%" height="100%">
          {mode === "line" ? (
            <LineChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
              <XAxis dataKey={x_key} tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
              <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} />
              <Line type="monotone" dataKey={y_key} stroke="#2563eb" strokeWidth={2.5} dot={{ r: 3.5, fill: "#2563eb" }} activeDot={{ r: 5 }} />
            </LineChart>
          ) : mode === "area" ? (
            <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="agentAreaGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#2563eb" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#2563eb" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
              <XAxis dataKey={x_key} tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
              <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} />
              <Area type="monotone" dataKey={y_key} stroke="#2563eb" strokeWidth={2.5} fill="url(#agentAreaGrad)" activeDot={{ r: 5 }} />
            </AreaChart>
          ) : mode === "pie" ? (
            <PieChart>
              <Pie
                data={data}
                dataKey={y_key}
                nameKey={x_key}
                cx="50%"
                cy="50%"
                innerRadius={54}
                outerRadius={90}
                paddingAngle={3}
              >
                {data.map((_, idx) => (
                  <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} />
              <Legend verticalAlign="bottom" height={32} wrapperStyle={{ fontSize: "12px" }} />
            </PieChart>
          ) : (
            <BarChart data={data} barSize={32} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
              <XAxis dataKey={x_key} tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
              <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} cursor={{ fill: "rgba(37,99,235,0.05)" }} />
              <Bar dataKey={y_key} radius={[6, 6, 0, 0]}>
                {data.map((_, idx) => (
                  <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}

function CustomChartBuilder() {
  const [xCol, setXCol] = useState("");
  const [yCol, setYCol] = useState("");
  const [agg, setAgg] = useState("sum");
  const [limit, setLimit] = useState(10);
  const [vizType, setVizType] = useState("bar");
  const [payload, setPayload] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    setBusy(true);
    monitoringApi
      .customChart({
        x_col: xCol || undefined,
        y_col: yCol || undefined,
        agg,
        limit,
      })
      .then((res) => {
        if (!active) return;
        const d = res.data;
        setPayload(d);
        if (!xCol && d?.x_col) setXCol(d.x_col);
        if (!yCol && d?.y_col) setYCol(d.y_col);
      })
      .finally(() => {
        if (active) setBusy(false);
      });
    return () => {
      active = false;
    };
  }, [xCol, yCol, agg, limit]);

  const allCols = payload?.all_columns || [];
  const numCols = payload?.numeric_columns || [];
  const rows = payload?.data || [];
  const yLabel = yCol === "__count__" ? "Record Count" : `${agg.toUpperCase()} of ${String(yCol || "Value").replace(/_/g, " ")}`;

  if (!payload && !busy) return null;

  return (
    <div className="section-card">
      <div className="section-card__header" style={{ flexWrap: "wrap", gap: "12px", marginBottom: "16px" }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <SlidersHorizontal size={16} color="#2563eb" />
            <h2 style={{ margin: 0 }}>Custom Chart Builder</h2>
          </div>
          <p style={{ fontSize: "12.5px", color: "#6b7280", margin: "3px 0 0" }}>
            Pick any X-Axis, Y-Axis, aggregation, and chart style from your uploaded dataset
          </p>
        </div>

        <div style={{ display: "flex", gap: "4px", background: "#f5f6f8", padding: "3px", borderRadius: "8px" }}>
          {[
            { id: "bar", label: "Bar" },
            { id: "hbar", label: "Horizontal" },
            { id: "area", label: "Area" },
            { id: "line", label: "Line" },
            { id: "donut", label: "Donut" },
          ].map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setVizType(m.id)}
              style={{
                fontSize: "12px",
                fontWeight: 600,
                padding: "4px 10px",
                borderRadius: "6px",
                background: vizType === m.id ? "#111318" : "transparent",
                color: vizType === m.id ? "#ffffff" : "#5e6472",
              }}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      {/* Power BI-style Field Controls */}
      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))",
        gap: "12px",
        padding: "14px",
        background: "#f8fafc",
        border: "1px solid #e6e8ec",
        borderRadius: "10px",
        marginBottom: "18px",
      }}>
        <div>
          <label style={{ display: "block", fontSize: "11px", fontWeight: 700, color: "#6b7280", textTransform: "uppercase", marginBottom: "5px" }}>
            X-Axis (Group By)
          </label>
          <select
            value={xCol}
            onChange={(e) => setXCol(e.target.value)}
            style={{ width: "100%", padding: "7px 10px", borderRadius: "8px", border: "1px solid #d1d5db", fontSize: "13px", background: "#fff" }}
          >
            {allCols.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        <div>
          <label style={{ display: "block", fontSize: "11px", fontWeight: 700, color: "#6b7280", textTransform: "uppercase", marginBottom: "5px" }}>
            Y-Axis (Metric)
          </label>
          <select
            value={yCol}
            onChange={(e) => setYCol(e.target.value)}
            style={{ width: "100%", padding: "7px 10px", borderRadius: "8px", border: "1px solid #d1d5db", fontSize: "13px", background: "#fff" }}
          >
            {numCols.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
            <option value="__count__">Record Count (Rows)</option>
          </select>
        </div>

        <div>
          <label style={{ display: "block", fontSize: "11px", fontWeight: 700, color: "#6b7280", textTransform: "uppercase", marginBottom: "5px" }}>
            Aggregation
          </label>
          <select
            value={yCol === "__count__" ? "count" : agg}
            disabled={yCol === "__count__"}
            onChange={(e) => setAgg(e.target.value)}
            style={{ width: "100%", padding: "7px 10px", borderRadius: "8px", border: "1px solid #d1d5db", fontSize: "13px", background: "#fff" }}
          >
            <option value="sum">Sum</option>
            <option value="avg">Average</option>
            <option value="count">Count</option>
            <option value="min">Minimum</option>
            <option value="max">Maximum</option>
          </select>
        </div>

        <div>
          <label style={{ display: "block", fontSize: "11px", fontWeight: 700, color: "#6b7280", textTransform: "uppercase", marginBottom: "5px" }}>
            Show Top
          </label>
          <select
            value={limit}
            onChange={(e) => setLimit(Number(e.target.value))}
            style={{ width: "100%", padding: "7px 10px", borderRadius: "8px", border: "1px solid #d1d5db", fontSize: "13px", background: "#fff" }}
          >
            <option value={5}>Top 5</option>
            <option value={10}>Top 10</option>
            <option value={20}>Top 20</option>
            <option value={0}>All</option>
          </select>
        </div>
      </div>

      {busy && rows.length === 0 ? (
        <div className="loader-wrap"><div className="spinner" /></div>
      ) : rows.length === 0 ? (
        <div className="empty-state" style={{ padding: "32px" }}>
          <h3>No data for selected fields</h3>
          <p>Upload a dataset or pick a different X-Axis / Y-Axis combination.</p>
        </div>
      ) : (
        <div style={{ width: "100%", height: 300 }}>
          <ResponsiveContainer width="100%" height="100%">
            {vizType === "donut" ? (
              <PieChart>
                <Pie data={rows} dataKey="value" nameKey="label" cx="50%" cy="50%" innerRadius={58} outerRadius={96} paddingAngle={3}>
                  {rows.map((_, idx) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} />
                <Legend verticalAlign="bottom" height={32} wrapperStyle={{ fontSize: "12px" }} />
              </PieChart>
            ) : vizType === "hbar" ? (
              <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 24, left: 20, bottom: 4 }} barSize={22}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
                <YAxis type="category" dataKey="label" width={130} tick={{ fontSize: 12, fill: "#0f1117", fontWeight: 600 }} axisLine={false} tickLine={false} />
                <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} cursor={{ fill: "rgba(37,99,235,0.05)" }} />
                <Bar dataKey="value" radius={[0, 6, 6, 0]}>
                  {rows.map((_, idx) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            ) : vizType === "line" ? (
              <LineChart data={rows} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
                <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} />
                <Line type="monotone" dataKey="value" stroke="#2563eb" strokeWidth={2.5} dot={{ r: 3.5, fill: "#2563eb" }} activeDot={{ r: 5 }} />
              </LineChart>
            ) : vizType === "area" ? (
              <AreaChart data={rows} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="customAreaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#2563eb" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#2563eb" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
                <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} />
                <Area type="monotone" dataKey="value" stroke="#2563eb" strokeWidth={2.5} fill="url(#customAreaGrad)" activeDot={{ r: 5 }} />
              </AreaChart>
            ) : (
              <BarChart data={rows} barSize={32} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
                <Tooltip content={<CustomAgentTooltip yLabel={yLabel} />} cursor={{ fill: "rgba(37,99,235,0.05)" }} />
                <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                  {rows.map((_, idx) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      )}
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

  const [segmentChartMode, setSegmentChartMode] = useState("bar");
  const trends = trendData.trends || [];
  const segments = trendData.segment_breakdown || [];
  const metricLabel = (trendData.metric_name || "Value").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  const totalMetric = trends.reduce((acc, t) => acc + (Number(t.revenue) || 0), 0);
  const avgTrendMetric = trends.length > 0 ? totalMetric / trends.length : 0;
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
              {["area", "bar", "line"].map((mode) => (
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
                  <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
                  <Tooltip content={<CustomTrendTooltip metricLabel={metricLabel} />} />
                  {avgTrendMetric > 0 && <ReferenceLine y={avgTrendMetric} stroke="#94a3b8" strokeDasharray="4 4" />}
                  <Area type="monotone" dataKey="revenue" stroke="#2563eb" strokeWidth={2.5} fill="url(#trendGrad)" activeDot={{ r: 5 }} />
                </AreaChart>
              ) : chartMode === "line" ? (
                <LineChart data={trends} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
                  <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
                  <Tooltip content={<CustomTrendTooltip metricLabel={metricLabel} />} />
                  {avgTrendMetric > 0 && <ReferenceLine y={avgTrendMetric} stroke="#94a3b8" strokeDasharray="4 4" />}
                  <Line type="monotone" dataKey="revenue" stroke="#2563eb" strokeWidth={2.5} dot={{ r: 3.5, fill: "#2563eb" }} activeDot={{ r: 5 }} />
                </LineChart>
              ) : (
                <BarChart data={trends} barSize={28} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8eaed" vertical={false} />
                  <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 12, fill: "#6b7280" }} axisLine={false} tickLine={false} tickFormatter={formatAxisTick} />
                  <Tooltip content={<CustomTrendTooltip metricLabel={metricLabel} />} cursor={{ fill: "rgba(37,99,235,0.05)" }} />
                  {avgTrendMetric > 0 && <ReferenceLine y={avgTrendMetric} stroke="#94a3b8" strokeDasharray="4 4" />}
                  <Bar dataKey="revenue" fill="#2563eb" radius={[6, 6, 0, 0]} />
                </BarChart>
              )}
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Power BI-Style Custom Chart Builder */}
      <CustomChartBuilder />
    </DashboardLayout>
  );
}
