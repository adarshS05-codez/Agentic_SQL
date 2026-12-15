import { useEffect, useState } from "react";
import { ingestionApi } from "../services/ingestion.api";

export function useDatasetUpload() {
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [clarifications, setClarifications] = useState({});
  const [customTexts, setCustomTexts] = useState({});
  const [confirming, setConfirming] = useState(false);
  const [confirmedSuccess, setConfirmedSuccess] = useState(false);

  const handleFile = (f) => {
    if (!f) return;
    const allowed = ["text/csv", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"];
    if (!allowed.includes(f.type) && !f.name.match(/\.(csv|xlsx)$/i)) {
      setError("Only CSV and Excel files are accepted.");
      return;
    }
    setFile(f);
    setResult(null);
    setError("");
    setClarifications({});
    setCustomTexts({});
    setConfirmedSuccess(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files[0]);
  };

  const handleUpload = async () => {
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    setUploading(true);
    setError("");
    setConfirmedSuccess(false);

    try {
      const res = await ingestionApi.upload(fd);
      const data = res.data;
      setResult(data);
      setFile(null);

      const initial = {};
      (data.schema?.ambiguous_columns || []).forEach((col) => {
        initial[col.name] = col.clarification_options?.[0] || "Other";
      });
      setClarifications(initial);
    } catch (err) {
      setError(err.response?.data?.detail || "Upload failed. Please check file format and try again.");
    } finally {
      setUploading(false);
    }
  };

  const handleConfirmSchema = async () => {
    if (!result?.batch?.id) return;
    const ambigCols = result.schema?.ambiguous_columns || [];
    const answers = ambigCols.map((col) => ({
      column_name: col.name,
      meaning: clarifications[col.name] || "Other",
      custom_text: customTexts[col.name] || "",
    }));

    setConfirming(true);
    setError("");
    try {
      const res = await ingestionApi.confirmSchema(result.batch.id, answers);
      const updated = res.data;
      setResult((prev) => ({
        ...prev,
        schema: updated,
        semantics: {
          ...prev.semantics,
          column_roles: updated.columns,
          has_ambiguity: updated.clarification_needed,
          clarification_prompt: null,
        },
      }));
      setConfirmedSuccess(true);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not save column meanings.");
    } finally {
      setConfirming(false);
    }
  };

  return {
    file,
    setFile,
    dragging,
    setDragging,
    uploading,
    result,
    error,
    clarifications,
    setClarifications,
    customTexts,
    setCustomTexts,
    confirming,
    confirmedSuccess,
    handleFile,
    handleDrop,
    handleUpload,
    handleConfirmSchema,
  };
}

export function useImportHistory() {
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    ingestionApi.history()
      .then((res) => setBatches(res.data || []))
      .finally(() => setLoading(false));
  }, []);

  return { batches, loading };
}
