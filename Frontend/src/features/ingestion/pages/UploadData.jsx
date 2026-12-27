import { useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Upload, FileText, X, CheckCircle, AlertTriangle, ArrowRight } from "lucide-react";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useDatasetUpload } from "../hooks/useIngestion";
import "../ingestion.scss";

export default function UploadData() {
  const {
    file, setFile, dragging, setDragging, uploading, result, error,
    clarifications, setClarifications, customTexts, setCustomTexts,
    confirming, confirmedSuccess, handleFile, handleDrop, handleUpload, handleConfirmSchema,
  } = useDatasetUpload();
  const inputRef = useRef();
  const navigate = useNavigate();

  const fmt = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const ambiguousCols = result?.schema?.ambiguous_columns || [];
  const columnsList = result?.schema?.columns || result?.semantics?.column_roles || [];

  return (
    <DashboardLayout title="Upload Dataset">
      <div className="page-header">
        <h1>Upload Dataset</h1>
        <p>Drop any CSV or Excel file — original data is preserved while Cereon profiles and clarifies column meanings.</p>
      </div>

      <div
        className={`upload-zone${dragging ? " dragging" : ""}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <div className="upload-icon"><Upload size={22} /></div>
        <h3>Drop your CSV or Excel file here</h3>
        <p>or click to browse your computer</p>
        <span className="file-types">Supports any tabular CSV, XLSX · Max 10MB</span>
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx"
          style={{ display: "none" }}
          onChange={(e) => handleFile(e.target.files[0])}
        />
      </div>

      {file && (
        <div className="selected-file">
          <FileText size={18} color="#2563eb" />
          <span className="file-name">{file.name}</span>
          <span className="file-size">{fmt(file.size)}</span>
          <X size={16} style={{ cursor: "pointer", color: "#9ca3af" }} onClick={() => setFile(null)} />
        </div>
      )}

      {error && <p style={{ color: "#dc2626", fontSize: "13px", marginTop: "10px" }}>{error}</p>}

      {file && (
        <div style={{ marginTop: "16px" }}>
          <button className="btn-solid" onClick={handleUpload} disabled={uploading}>
            {uploading ? "Profiling & Analyzing Schema..." : "Upload & Profile Dataset"}
          </button>
        </div>
      )}

      {result && (
        <div className="upload-result" style={{ marginTop: "24px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", flexWrap: "wrap", gap: "10px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
              <CheckCircle size={20} color="#16a34a" />
              <h2 style={{ fontSize: "16px", fontWeight: 700, margin: 0 }}>
                Dataset Profiled & Schema Saved
              </h2>
            </div>
            {result.semantics?.domain && (
              <span style={{
                background: "#eff6ff",
                color: "#2563eb",
                padding: "4px 12px",
                borderRadius: "20px",
                fontSize: "12.5px",
                fontWeight: 600,
                border: "1px solid #bfdbfe"
              }}>
                Domain: {result.semantics.domain} ({Math.round((result.semantics.domain_confidence || 0.5) * 100)}% match)
              </span>
            )}
          </div>

          <div className="stat-row">
            <div className="stat">
              <div className="stat-value">{result.batch?.total_rows || result.profile?.total_rows || 0}</div>
              <div className="stat-label">Total Rows</div>
            </div>
            <div className="stat success">
              <div className="stat-value">{result.batch?.successful_rows || result.profile?.total_rows || 0}</div>
              <div className="stat-label">Preserved Rows</div>
            </div>
            <div className="stat">
              <div className="stat-value">{result.profile?.total_columns || 0}</div>
              <div className="stat-label">Columns</div>
            </div>
            <div className="stat">
              <div className="stat-value" style={{ color: "#16a34a" }}>
                {result.quality?.quality_score ?? 100}/100
              </div>
              <div className="stat-label">Quality Score</div>
            </div>
          </div>

          {ambiguousCols.length > 0 && (
            <div style={{
              background: "#fffbeb",
              border: "1px solid #fde68a",
              padding: "18px",
              borderRadius: "12px",
              marginTop: "18px",
            }}>
              <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "#92400e", fontWeight: 700, fontSize: "14px", marginBottom: "10px" }}>
                <AlertTriangle size={16} />
                Schema Clarification Needed ({ambiguousCols.length} column{ambiguousCols.length > 1 ? "s" : ""})
              </div>
              <p style={{ fontSize: "13px", color: "#78350f", marginBottom: "14px" }}>
                Physical column types do not guarantee business meaning. Confirm what these columns represent so SQL & AI answers stay accurate:
              </p>

              {ambiguousCols.map((col) => {
                const options = col.clarification_options?.length ? col.clarification_options : ["Revenue", "Order value", "Salary", "Other"];
                const selected = clarifications[col.name] || options[0];

                return (
                  <div key={col.name} style={{
                    background: "#ffffff",
                    border: "1px solid #fde68a",
                    borderRadius: "10px",
                    padding: "14px",
                    marginBottom: "10px"
                  }}>
                    <div style={{ fontSize: "13.5px", fontWeight: 700, color: "#0f1117", marginBottom: "4px" }}>
                      What does <code>{col.name}</code> ({col.physical_type}) represent?
                    </div>
                    {col.sample_values?.length > 0 && (
                      <div style={{ fontSize: "12px", color: "#6b7280", marginBottom: "10px" }}>
                        Samples: {col.sample_values.join(", ")}
                      </div>
                    )}
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                      {options.map((opt) => (
                        <button
                          key={opt}
                          type="button"
                          onClick={() => setClarifications((prev) => ({ ...prev, [col.name]: opt }))}
                          style={{
                            padding: "6px 12px",
                            borderRadius: "999px",
                            fontSize: "12.5px",
                            fontWeight: 600,
                            border: selected === opt ? "1px solid #2563eb" : "1px solid #d1d5db",
                            background: selected === opt ? "#eff6ff" : "#ffffff",
                            color: selected === opt ? "#2563eb" : "#374151",
                          }}
                        >
                          {opt}
                        </button>
                      ))}
                    </div>

                    {selected.toLowerCase() === "other" && (
                      <input
                        type="text"
                        placeholder="Describe exact business meaning (e.g. Expense reimbursement)..."
                        value={customTexts[col.name] || ""}
                        onChange={(e) => setCustomTexts((prev) => ({ ...prev, [col.name]: e.target.value }))}
                        style={{
                          marginTop: "10px",
                          width: "100%",
                          padding: "8px 12px",
                          borderRadius: "8px",
                          border: "1px solid #d1d5db",
                          fontSize: "13px",
                        }}
                      />
                    )}
                  </div>
                );
              })}

              <button
                type="button"
                className="btn-solid"
                onClick={handleConfirmSchema}
                disabled={confirming}
                style={{ marginTop: "6px" }}
              >
                {confirming ? "Saving Confirmation..." : "Confirm & Save Meanings"}
              </button>
            </div>
          )}

          {confirmedSuccess && (
            <div style={{
              marginTop: "14px",
              padding: "12px 16px",
              borderRadius: "10px",
              background: "#f0fdf4",
              border: "1px solid #86efac",
              color: "#166534",
              fontSize: "13px",
              fontWeight: 600,
            }}>
              Column meanings confirmed and persisted! Future AI SQL queries will reuse this verified schema.
            </div>
          )}

          {columnsList.length > 0 && (
            <div style={{ marginTop: "20px" }}>
              <h3 style={{ fontSize: "14px", fontWeight: 700, marginBottom: "10px", color: "#0f1117" }}>
                Schema & Column Meanings
              </h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Column Name</th>
                      <th>Role</th>
                      <th>Meaning</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {columnsList.map((c, i) => (
                      <tr key={i}>
                        <td style={{ fontWeight: 600 }}>{c.name}</td>
                        <td>
                          <span style={{
                            textTransform: "uppercase",
                            fontSize: "11px",
                            padding: "2px 8px",
                            borderRadius: "4px",
                            fontWeight: 600,
                            background: c.inferred_role === "metric" ? "#eff6ff" : (c.inferred_role === "dimension" ? "#f0fdf4" : "#f4f5f7"),
                            color: c.inferred_role === "metric" ? "#2563eb" : (c.inferred_role === "dimension" ? "#16a34a" : "#4b5563")
                          }}>
                            {c.inferred_role}
                          </span>
                        </td>
                        <td style={{ fontSize: "13px", color: "#374151" }}>
                          {c.confirmed_meaning || c.proposed_meaning || c.suggested_label || "—"}
                        </td>
                        <td>
                          <span style={{
                            display: "inline-block",
                            fontSize: "11.5px",
                            fontWeight: 600,
                            padding: "2px 9px",
                            borderRadius: "999px",
                            background: c.status === "confirmed" ? "#dcfce7" : (c.needs_clarification ? "#fef3c7" : "#f1f5f9"),
                            color: c.status === "confirmed" ? "#166534" : (c.needs_clarification ? "#b45309" : "#475569"),
                          }}>
                            {c.status === "confirmed" ? "Verified" : (c.needs_clarification ? "Needs Review" : "Auto-detected")}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div style={{ display: "flex", gap: "12px", marginTop: "24px" }}>
            <button className="btn-solid" onClick={() => navigate("/analytics")}>
              Ask SQL AI Analyst <ArrowRight size={14} />
            </button>
            <button className="btn-outline" onClick={() => navigate("/dashboard")}>
              View Overview
            </button>
          </div>
        </div>
      )}

      <div style={{ marginTop: "24px" }}>
        <Link to="/upload/history" className="btn-ghost" style={{ fontSize: "13.5px" }}>
          View import history →
        </Link>
      </div>
    </DashboardLayout>
  );
}
