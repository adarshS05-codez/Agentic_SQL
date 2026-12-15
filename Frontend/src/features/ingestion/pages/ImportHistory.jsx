import { Link } from "react-router-dom";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useImportHistory } from "../hooks/useIngestion";
import "../ingestion.scss";

const statusClass = { completed: "completed", pending: "pending", failed: "failed" };

export default function ImportHistory() {
  const { batches, loading } = useImportHistory();

  return (
    <DashboardLayout title="Import History">
      <div className="page-header">
        <h1>Import History</h1>
        <p>All your previous data uploads</p>
      </div>

      {loading ? (
        <div className="loader-wrap"><div className="spinner" /></div>
      ) : batches.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">📂</div>
          <h3>No imports yet</h3>
          <p><Link to="/upload" style={{ color: "#2563eb" }}>Upload your first file</Link> to get started.</p>
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>File</th>
                <th>Total</th>
                <th>Accepted</th>
                <th>Rejected</th>
                <th>Status</th>
                <th>Uploaded</th>
              </tr>
            </thead>
            <tbody>
              {batches.map((b) => (
                <tr key={b.id}>
                  <td style={{ fontWeight: 500 }}>{b.file_name}</td>
                  <td>{b.total_rows}</td>
                  <td style={{ color: "#16a34a" }}>{b.successful_rows}</td>
                  <td style={{ color: b.rejected_rows > 0 ? "#dc2626" : "inherit" }}>{b.rejected_rows}</td>
                  <td>
                    <span className={`status-badge ${statusClass[b.status] || b.status}`}>
                      {b.status}
                    </span>
                  </td>
                  <td style={{ color: "#6b7280", fontSize: "13px" }}>
                    {new Date(b.uploaded_at).toLocaleDateString("en-IN", {
                      day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit"
                    })}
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
