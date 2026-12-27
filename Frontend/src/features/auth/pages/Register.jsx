import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { User, Mail, Lock, Eye, EyeOff, CheckCircle2, Circle, ArrowRight } from "lucide-react";
import { authApi } from "../services/auth.api";
import AuthShowcase from "../components/AuthShowcase";
import "../auth.scss";

function getPasswordChecks(pwd, username, email) {
  const emailLocal = String(email || "").split("@")[0].trim().toLowerCase();
  const nameParts = String(username || "").trim().toLowerCase().split(/\s+/).filter((p) => p.length >= 4);
  const pwdLow = pwd.toLowerCase();
  const hasPersonalInfo =
    (emailLocal.length >= 4 && pwdLow.includes(emailLocal)) ||
    nameParts.some((p) => pwdLow.includes(p));

  return [
    { key: "len", label: "8+ characters", met: pwd.length >= 8 },
    { key: "upper", label: "Uppercase (A-Z)", met: /[A-Z]/.test(pwd) },
    { key: "lower", label: "Lowercase (a-z)", met: /[a-z]/.test(pwd) },
    { key: "num", label: "Number (0-9)", met: /\d/.test(pwd) },
    { key: "spec", label: "Special (@#$!%*)", met: /[!@#$%^&*(),.?":{}|<>\-_+=]/.test(pwd) },
    { key: "safe", label: "No spaces / name", met: pwd.length > 0 && !/\s/.test(pwd) && !hasPersonalInfo },
  ];
}

export default function Register() {
  const [form, setForm] = useState({ username: "", email: "", password: "", confirmPassword: "" });
  const [showPwd, setShowPwd] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const checks = getPasswordChecks(form.password, form.username, form.email);
  const score = checks.filter((c) => c.met).length;
  const isStrong = score === checks.length;
  const passwordsMatch = !form.confirmPassword || form.password === form.confirmPassword;

  const strengthMeta =
    score <= 2 ? { text: "Weak — use a stronger password", color: "#dc2626", pct: Math.max(18, Math.round((score / 6) * 100)) } :
    score <= 5 ? { text: "Fair — almost strong", color: "#d97706", pct: Math.round((score / 6) * 100) } :
    { text: "Strong password", color: "#16a34a", pct: 100 };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!isStrong) {
      setError("Please create a stronger password that meets all 6 security rules.");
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
          <h1 className="auth-left__title">Create account</h1>
          <p className="auth-left__sub">
            Start validating datasets and running natural-language SQL with <strong>Cereon AI</strong>.
          </p>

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
                <button
                  type="button"
                  className="toggle-pwd"
                  onClick={() => setShowPwd((v) => !v)}
                  aria-label="Toggle password visibility"
                >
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
                    <span>{score}/6</span>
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
                <p style={{ fontSize: "12px", color: "#dc2626", marginTop: "4px", paddingLeft: "6px" }}>
                  Passwords do not match.
                </p>
              )}
            </div>

            <button type="submit" className="btn-primary" disabled={loading || !isStrong || !passwordsMatch}>
              {loading ? "Creating account..." : <>Create account <ArrowRight size={14} style={{ verticalAlign: "middle", marginLeft: 4 }} /></>}
            </button>
          </form>

          <p className="auth-footer">
            Already have an account? <Link to="/login">Sign in</Link>
          </p>
        </div>

        <div style={{ textAlign: "center", fontSize: "11.5px", color: "#94a3b8" }}>
          Protected with bcrypt hashing &amp; 7-day session tokens
        </div>
      </div>

      <AuthShowcase initialIndex={1} />
    </div>
  );
}
