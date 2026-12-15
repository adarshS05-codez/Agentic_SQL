import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { User, Mail, Lock, Eye, EyeOff, CheckCircle2, Circle } from "lucide-react";
import { authApi } from "../services/auth.api";
import "../auth.scss";

function getPasswordChecks(pwd) {
  return [
    { key: "len", label: "8+ characters", met: pwd.length >= 8 },
    { key: "upper", label: "Uppercase (A-Z)", met: /[A-Z]/.test(pwd) },
    { key: "lower", label: "Lowercase (a-z)", met: /[a-z]/.test(pwd) },
    { key: "num", label: "Number (0-9)", met: /\d/.test(pwd) },
    { key: "spec", label: "Special (@#$!%*)", met: /[!@#$%^&*(),.?":{}|<>\-_+=]/.test(pwd) },
  ];
}

export default function Register() {
  const [form, setForm] = useState({ username: "", email: "", password: "", confirmPassword: "" });
  const [showPwd, setShowPwd] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const checks = getPasswordChecks(form.password);
  const score = checks.filter((c) => c.met).length;
  const isStrong = score === checks.length;
  const passwordsMatch = !form.confirmPassword || form.password === form.confirmPassword;

  const strengthMeta =
    score <= 2 ? { text: "Weak — use a stronger password", color: "#dc2626", pct: Math.max(20, score * 20) } :
    score <= 4 ? { text: "Fair — almost strong", color: "#d97706", pct: score * 20 } :
    { text: "Strong password", color: "#16a34a", pct: 100 };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!isStrong) {
      setError("Please create a stronger password that meets all 5 security rules.");
      return;
    }
    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);
    try {
      await authApi.register({
        username: form.username.trim(),
        email: form.email.trim(),
        password: form.password,
      });
      navigate("/login");
    } catch (err) {
      const detail = err.response?.data?.detail;
      const msg = Array.isArray(detail) ? detail[0]?.msg : detail;
      setError(msg || "Registration failed. Please check your inputs.");
    } finally {
      setLoading(false);
    }
  };

  const set = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  return (
    <div className="auth-layout">
      <div className="auth-card">
        <div className="auth-card__top">
          <Link to="/" className="auth-card__logo">
            <div className="logo-mark">C</div>
            <span className="logo-text">Cereon</span>
          </Link>
          <Link to="/" className="auth-card__back">← Home</Link>
        </div>

        <h1 className="auth-card__title">Create account</h1>
        <p className="auth-card__sub">Start analyzing datasets with Cereon AI</p>

        {error && <div className="auth-alert">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Full Name</label>
            <div className="input-wrap">
              <User size={15} className="input-icon" />
              <input type="text" placeholder="Adarsh Soni" value={form.username} onChange={set("username")} required />
            </div>
          </div>

          <div className="form-group">
            <label>Work Email</label>
            <div className="input-wrap">
              <Mail size={15} className="input-icon" />
              <input type="email" placeholder="you@company.com" value={form.email} onChange={set("email")} required />
            </div>
          </div>

          <div className="form-group">
            <label>Strong Password</label>
            <div className="input-wrap">
              <Lock size={15} className="input-icon" />
              <input
                type={showPwd ? "text" : "password"}
                placeholder="Create a strong password"
                value={form.password}
                onChange={set("password")}
                required
              />
              <button type="button" className="toggle-pwd" onClick={() => setShowPwd((v) => !v)} aria-label="Toggle password visibility">
                {showPwd ? <EyeOff size={15} /> : <Eye size={15} />}
              </button>
            </div>

            {form.password && (
              <div className="strength-meter">
                <div className="strength-meter__bar">
                  <div className="fill" style={{ width: `${strengthMeta.pct}%`, background: strengthMeta.color }} />
                </div>
                <div className="strength-meter__label" style={{ color: strengthMeta.color }}>
                  <span>{strengthMeta.text}</span>
                  <span>{score}/5</span>
                </div>
                <div className="strength-meter__rules">
                  {checks.map((c) => (
                    <div key={c.key} className={`rule${c.met ? " met" : ""}`}>
                      {c.met ? <CheckCircle2 size={12} /> : <Circle size={12} />}
                      <span>{c.label}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="form-group">
            <label>Confirm Password</label>
            <div className="input-wrap">
              <Lock size={15} className="input-icon" />
              <input
                type={showPwd ? "text" : "password"}
                placeholder="Re-enter password"
                value={form.confirmPassword}
                onChange={set("confirmPassword")}
                required
              />
            </div>
            {!passwordsMatch && (
              <p style={{ fontSize: "12px", color: "#dc2626", marginTop: "4px" }}>Passwords do not match.</p>
            )}
          </div>

          <button type="submit" className="btn-primary" disabled={loading || !isStrong || !passwordsMatch}>
            {loading ? "Creating account..." : "Create account"}
          </button>
        </form>

        <p className="auth-footer">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
