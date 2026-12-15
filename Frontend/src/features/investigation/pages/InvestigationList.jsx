import { useNavigate } from "react-router-dom";
import DashboardLayout from "../../../layouts/DashboardLayout";
import { useInvestigationList } from "../hooks/useInvestigations";
import "../investigation.scss";

export default function InvestigationList() {
  const { items, loading } = useInvestigationList();
  const navigate = useNavigate();

  return (
    <DashboardLayout title="Investigations">
      <div className="page-header">
        <h1>Investigations</h1>
        <p>AI-generated analysis reports for detected anomalies</p>
      </div>

      {loading ? (
        <div className="loader-wrap"><div className="spinner" /></div>
      ) : items.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">🔬</div>
          <h3>No investigations yet</h3>
          <p>Go to Anomalies and click Investigate on any detected anomaly.</p>
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Anomaly ID</th>
                <th>Status</th>
                <th>Created</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((inv) => (
                <tr key={inv.id}>
                  <td>{inv.id}</td>
                  <td>{inv.anomaly_id}</td>
                  <td>
                    <span className={`status-badge ${inv.investigation_status}`}>
                      {inv.investigation_status}
                    </span>
                  </td>
                  <td style={{ color: "#6b7280", fontSize: "13px" }}>
                    {new Date(inv.created_at).toLocaleDateString("en-IN")}
                  </td>
                  <td>
                    <button
                      className="btn-outline"
                      style={{ fontSize: "12.5px", padding: "5px 12px" }}
                      onClick={() => navigate(`/investigations/${inv.id}`)}
                    >
                      View Report
                    </button>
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
