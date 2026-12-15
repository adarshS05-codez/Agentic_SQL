import { useCallback, useEffect, useState } from "react";
import { investigationApi } from "../services/investigation.api";

export function useInvestigationList() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    investigationApi.list()
      .then((res) => setItems(res.data || []))
      .finally(() => setLoading(false));
  }, []);

  return { items, loading };
}

export function useInvestigationDetails(id) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  const load = useCallback(() => {
    investigationApi.detail(id)
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const runInvestigation = async () => {
    if (!data?.anomaly_id) return;
    setRunning(true);
    try {
      await investigationApi.run(data.anomaly_id);
      load();
    } finally {
      setRunning(false);
    }
  };

  return { data, loading, running, runInvestigation };
}
