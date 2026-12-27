import { NavLink, Link, useNavigate } from "react-router-dom";
import {
  LayoutDashboard, Upload, BarChart2, AlertTriangle,
  Search, LogOut, Sparkles, Plus
} from "lucide-react";
import { useAuth } from "../features/auth/hooks/useAuth";
import "./dashboard.scss";

const navItems = [
  { to: "/dashboard", icon: LayoutDashboard, label: "Overview" },
  { to: "/upload", icon: Upload, label: "Upload CSV" },
  { to: "/analytics", icon: BarChart2, label: "AI SQL & Analytics" },
  { to: "/anomalies", icon: AlertTriangle, label: "Anomalies" },
  { to: "/investigations", icon: Search, label: "Investigations" },
];

export default function DashboardLayout({ children, title }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="dashboard-layout">
      <aside className="sidebar">
        <Link to="/" className="sidebar__logo">
          <img
            src="/cereon-logo.jpg"
            alt="Cereon"
            style={{ width: 32, height: 32, borderRadius: 8, objectFit: "cover", border: "1px solid #e6e8ec" }}
          />
          <span className="logo-text">Cereon</span>
        </Link>

        <nav className="sidebar__nav">
          <span className="sidebar__section-label">Workspace</span>
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) => `nav-item${isActive ? " active" : ""}`}
            >
              <Icon className="nav-icon" size={16} />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar__footer">
          <div className="ai-status-pill">
            <Sparkles size={13} /> LangGraph + DuckDB
          </div>
          {user && (
            <>
              <div className="user-card" style={{ cursor: "default" }}>
                <div className="avatar">
                  {user.username?.charAt(0).toUpperCase()}
                </div>
                <div className="user-info">
                  <div className="name">{user.username}</div>
                  <div className="email">{user.email}</div>
                </div>
              </div>
              <button type="button" className="logout-btn" onClick={handleLogout}>
                <LogOut size={14} /> Sign out
              </button>
            </>
          )}
        </div>
      </aside>

      <div className="main-content">
        <header className="top-bar">
          <span className="top-bar__title">{title}</span>
          <Link to="/upload" className="top-bar__cta">
            <Plus size={14} /> Import CSV
          </Link>
        </header>
        <main className="page-content">{children}</main>
      </div>
    </div>
  );
}

