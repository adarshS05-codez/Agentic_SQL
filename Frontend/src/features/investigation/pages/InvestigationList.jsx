import { useNavigate } from "react-router-dom";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useInvestigationList } from "../hooks/useInvestigations";
import "../investigation.scss";

export default function InvestigationList() {
  const { items, loading, deletingId, deleteInvestigation } = useInvestigationList();
  const navigate = useNavigate();

  const handleDelete = async (inv) => {
    if (!window.confirm(`Delete investigation report #${inv.id}?`)) return;
    try {
      await deleteInvestigation(inv.id);
    } catch {
      alert("Could not delete report. Please try again.");
    }
  };

  return (
    <DashboardLayout title="Investigations">
      <div className="page-header">
        <h1>Investigations</h1>
        <p>AI-generated analysis reports for detected business rule issues</p>
      </div>

      {loading ? (
        <div className="loader-wrap"><div className="spinner" /></div>
      ) : items.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">🔬</div>
          <h3>No investigations yet</h3>
          <p>Go to Anomalies and click Investigate on any flagged record.</p>
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>CSV File</th>
                <th>Record / Issue</th>
                <th>Status</th>
                <th>Created</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((inv) => (
                <tr key={inv.id}>
                  <td>{inv.id}</td>
                  <td style={{ fontWeight: 500, color: "#111827", fontSize: "13px" }}>
                    {inv.dataset_name || "—"}
                  </td>
                  <td>
                    <div style={{ fontWeight: 600, color: "#0f1117", fontSize: "13px" }}>
                      {inv.record_key || `Anomaly #${inv.anomaly_id}`}
                    </div>
                    {inv.issue_title && (
                      <div style={{ fontSize: "12px", color: "#6b7280" }}>{inv.issue_title}</div>
                    )}
                  </td>
                  <td>
                    <span className={`status-badge ${inv.investigation_status}`}>
                      {inv.investigation_status}
                    </span>
                  </td>
                  <td style={{ color: "#6b7280", fontSize: "13px" }}>
                    {new Date(inv.created_at).toLocaleDateString("en-IN")}
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                      <button
                        className="btn-outline"
                        style={{ fontSize: "12.5px", padding: "5px 12px" }}
                        onClick={() => navigate(`/investigations/${inv.id}`)}
                      >
                        View Report
                      </button>
                      <button
                        className="btn-outline"
                        style={{
                          fontSize: "12.5px",
                          padding: "5px 10px",
                          color: "#dc2626",
                          borderColor: "#fecaca",
                        }}
                        disabled={deletingId === inv.id}
                        onClick={() => handleDelete(inv)}
                      >
                        {deletingId === inv.id ? "Deleting..." : "Delete"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </DashboardLayout>
  );
}
