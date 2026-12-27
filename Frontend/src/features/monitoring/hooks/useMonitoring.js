import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { monitoringApi } from "../services/monitoring.api";
import { investigationApi } from "../../investigation/services/investigation.api";

export function useDashboardOverview() {
  const [kpis, setKpis] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [trends, setTrends] = useState({ trends: [], segment_breakdown: [], metric_name: "", segment_column: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([
      monitoringApi.overview().catch(() => ({ data: null })),
      monitoringApi.results().catch(() => ({ data: [] })),
      monitoringApi.salesTrends({ period: "daily" }).catch(() => ({ data: null })),
    ])
      .then(([overviewRes, anomRes, trendRes]) => {
        setKpis(overviewRes.data);
        setAnomalies(anomRes.data || []);
        if (trendRes?.data) setTrends(trendRes.data);
      })
      .catch(() => setError("Could not load dashboard data"))
      .finally(() => setLoading(false));
  }, []);

  const hasData = Boolean(
    kpis && (
      kpis.total_records > 0 ||
      kpis.total_orders > 0 ||
      kpis.total_revenue > 0 ||
      (kpis.kpi_metrics && kpis.kpi_metrics.length > 0)
    )
  );

  return { kpis, anomalies, trends, loading, error, hasData };
}

export function useSalesAnalytics() {
  const [trendData, setTrendData] = useState({
    trends: [],
    metric_name: "",
    date_column: "",
    available_metrics: [],
    segment_column: "",
    segment_breakdown: [],
  });
  const [period, setPeriod] = useState("daily");
  const [selectedMetric, setSelectedMetric] = useState("");
  const [chartMode, setChartMode] = useState("area");
  const [loading, setLoading] = useState(true);

  const [query, setQuery] = useState("");
  const [asking, setAsking] = useState(false);
  const [aiResponse, setAiResponse] = useState(null);
  const [askError, setAskError] = useState("");

  useEffect(() => {
    setLoading(true);
    const params = { period };
    if (selectedMetric) params.metric = selectedMetric;

    monitoringApi.salesTrends(params)
      .then((res) => {
        const d = res.data;
        if (Array.isArray(d)) {
          setTrendData((prev) => ({ ...prev, trends: d }));
        } else {
          setTrendData(d || { trends: [], available_metrics: [], segment_breakdown: [] });
          if (!selectedMetric && d?.metric_name) {
            setSelectedMetric(d.metric_name);
          }
        }
      })
      .finally(() => setLoading(false));
  }, [period, selectedMetric]);

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    setAsking(true);
    setAskError("");
    setAiResponse(null);

    try {
      const res = await investigationApi.ask(query.trim());
      setAiResponse(res.data);
    } catch (err) {
      setAskError(err.response?.data?.detail || "Could not analyze question. Please try again.");
    } finally {
      setAsking(false);
    }
  };

  return {
    trendData,
    period,
    setPeriod,
    selectedMetric,
    setSelectedMetric,
    chartMode,
    setChartMode,
    loading,
    query,
    setQuery,
    asking,
    aiResponse,
    askError,
    handleAsk,
  };
}

export function useAnomalies() {
  const [anomalies, setAnomalies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [investigatingId, setInvestigatingId] = useState(null);
  const navigate = useNavigate();

  const load = useCallback(() => {
    monitoringApi.results()
      .then((res) => setAnomalies(res.data || []))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const runDetection = async () => {
    setRunning(true);
    try {
      await monitoringApi.runDetection();
      load();
    } finally {
      setRunning(false);
    }
  };

  const handleInvestigate = async (anomalyId) => {
    setInvestigatingId(anomalyId);
    try {
      const res = await investigationApi.run(anomalyId);
      navigate(`/investigations/${res.data.id}`);
    } catch {
      alert("Could not run investigation report. Please try again.");
    } finally {
      setInvestigatingId(null);
    }
  };

  return {
    anomalies,
    loading,
    running,
    investigatingId,
    runDetection,
    handleInvestigate,
  };
}
