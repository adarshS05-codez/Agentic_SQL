import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Mail, Lock, Eye, EyeOff, ArrowRight } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import AuthShowcase from "../components/AuthShowcase";
import "../auth.scss";

export default function Login() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [showPwd, setShowPwd] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(form);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid email or password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-split">
      <div className="auth-left">
        <div className="auth-left__nav">
          <Link to="/" className="auth-left__logo">
            <img
              src="/cereon-logo.jpg"
              alt="Cereon"
              style={{ width: 34, height: 34, borderRadius: 9, objectFit: "cover", border: "1px solid #e6e8ec" }}
            />
            <span className="logo-text">Cereon</span>
          </Link>
          <Link to="/" className="auth-left__back">← Home</Link>
        </div>

        <div className="auth-left__body">
          <h1 className="auth-left__title">Welcome back!</h1>
          <p className="auth-left__sub">
            Simplify your data workflow and uncover insights faster with <strong>Cereon AI</strong>.
          </p>

          {error && <div className="auth-alert">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label>Work Email</label>
              <div className="input-wrap">
                <Mail size={15} className="input-icon" />
                <input
                  type="email"
                  placeholder="you@company.com"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label>Password</label>
              <div className="input-wrap">
                <Lock size={15} className="input-icon" />
                <input
                  type={showPwd ? "text" : "password"}
                  placeholder="Enter your password"
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  required
                />
                <button
                  type="button"
                  className="toggle-pwd"
                  onClick={() => setShowPwd((v) => !v)}
                  aria-label="Toggle password visibility"
                >
                  {showPwd ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </div>

            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? "Signing in..." : <>Login <ArrowRight size={14} style={{ verticalAlign: "middle", marginLeft: 4 }} /></>}
            </button>
          </form>

          <p className="auth-footer">
            Not a member? <Link to="/register">Register now</Link>
          </p>
        </div>

        <div style={{ textAlign: "center", fontSize: "11.5px", color: "#94a3b8" }}>
          Protected with bcrypt hashing &amp; 7-day session tokens
        </div>
      </div>

      <AuthShowcase initialIndex={0} />
    </div>
  );
}
