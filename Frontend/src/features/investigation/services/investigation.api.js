import api from "../../../services/api";

export const investigationApi = {
  run: (anomalyId) => api.post(`/api/investigations/${anomalyId}/run`),
  detail: (id) => api.get(`/api/investigations/${id}`),
  list: () => api.get("/api/investigations"),
  remove: (id) => api.delete(`/api/investigations/${id}`),
  ask: (query) => api.post("/api/investigations/ask", { query }),
};
