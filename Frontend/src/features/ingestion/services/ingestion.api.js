import api from "../../../services/api";

export const ingestionApi = {
  upload: (formData) =>
    api.post("/api/ingestion/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  history: () => api.get("/api/ingestion/history"),
  batchDetail: (batchId) => api.get(`/api/ingestion/${batchId}`),
  getSchema: (batchId) => api.get(`/api/schemas/${batchId}`),
  confirmSchema: (batchId, answers) =>
    api.post(`/api/schemas/${batchId}/confirm`, { answers }),
};
