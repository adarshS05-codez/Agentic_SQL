import api from "../../../services/api";

export const alertsApi = {
  list: () => api.get("/api/alerts"),
  markRead: (alertId) => api.patch(`/api/alerts/${alertId}/read`),
};

