import api from "../../../services/api";

export const monitoringApi = {
  overview: () => api.get("/api/monitoring/overview"),
  salesTrends: (params) => api.get("/api/monitoring/sales-trends", { params }),
  customChart: (params) => api.get("/api/monitoring/custom-chart", { params }),
  runDetection: () => api.post("/api/monitoring/run-detection"),
  results: () => api.get("/api/monitoring/results"),
};

