import { useEffect, useState } from "react";
import { alertsApi } from "../services/alerts.api";

export function useAlerts() {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    alertsApi.list()
      .then((res) => setAlerts(res.data || []))
      .finally(() => setLoading(false));
  }, []);

  const markRead = async (alertId) => {
    await alertsApi.markRead(alertId);
    setAlerts((prev) =>
      prev.map((a) => (a.id === alertId ? { ...a, is_read: true } : a))
    );
  };

  const unread = alerts.filter((a) => !a.is_read).length;

  return { alerts, loading, unread, markRead };
}
