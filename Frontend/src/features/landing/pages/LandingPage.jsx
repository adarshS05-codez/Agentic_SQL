import { Link } from "react-router-dom";
import {
  Sparkles, Database, ShieldCheck, BarChart3, Upload,
  GitBranch, AlertTriangle, ArrowRight, FileSpreadsheet,
  Search, Layers, CheckCircle2, Laptop, Shirt, Dumbbell
} from "lucide-react";
import { useAuth } from "../../auth/hooks/useAuth";
import "../landing.scss";

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="landing-page">
      {/* Floating Pill Navbar */}
      <div className="landing-nav-wrap">
        <nav className="landing-nav">
          <Link to="/" className="landing-nav__brand">
            <img
              src="/cereon-logo.jpg"
              alt="Cereon"
              style={{ width: 30, height: 30, borderRadius: 8, objectFit: "cover", border: "1px solid #e6e8ec" }}
            />
            <span>Cereon</span>
          </Link>

          <div className="landing-nav__links">
            <a href="#preview">Workspace</a>
            <a href="#services">Services</a>
            <a href="#workflow">How it works</a>
          </div>

          <div className="landing-nav__actions">
            {user ? (
              <Link to="/dashboard" className="pill-btn-dark">
                Open Dashboard <ArrowRight size={14} />
              </Link>
            ) : (
              <>
                <Link to="/login" className="pill-btn-soft">Sign in</Link>
                <Link to="/register" className="pill-btn-dark">
                  Get started <ArrowRight size={14} />
                </Link>
              </>
            )}
          </div>
        </nav>
      </div>

      {/* SECTION 1: Hero */}
      <section className="hero-section">
        <div className="float-tile t1"><Database size={20} /></div>
        <div className="float-tile t2"><Upload size={20} /></div>
        <div className="float-tile t3"><Sparkles size={20} /></div>
        <div className="float-tile t5"><BarChart3 size={20} /></div>
        <div className="float-tile t6"><ShieldCheck size={20} /></div>
        <div className="float-tile t7"><AlertTriangle size={20} /></div>

        <div className="hero-badge">
          <span className="badge-new">New</span>
          <span>LangGraph Multi-Agent CSV Analyst is live</span>
        </div>

        <h1 className="hero-title">
          Analyze Any CSV From <span className="accent-blue">One Panel</span>
        </h1>

        <p className="hero-subtitle">
          Upload arbitrary datasets without fixed templates. Cereon profiles columns, clarifies ambiguities, runs safe DuckDB SQL, and uncovers anomalies autonomously.
        </p>

        <div className="hero-ctas">
          <Link to={user ? "/dashboard" : "/register"} className="pill-btn-dark">
            {user ? "Go to Dashboard" : "Start for free"}
          </Link>
          <a href="#services" className="pill-btn-soft">
            Explore services <ArrowRight size={14} />
          </a>
        </div>
      </section>

      {/* SECTION 2: Clean SaaS Dashboard Preview (Matches reference dashboards) */}
      <section id="preview" className="preview-section">
        <div className="preview-frame">
          <div className="preview-app">
            <aside className="preview-app__sidebar">
              <div>
                <div className="mini-brand">
                  <img
                    src="/cereon-logo.jpg"
                    alt="Cereon"
                    style={{ width: 24, height: 24, borderRadius: 7, objectFit: "cover", border: "1px solid #e6e8ec" }}
                  />
                  Cereon
                </div>
                <div className="mini-nav">
                  <div className="mini-item active"><Layers size={14} /> Overview</div>
                  <div className="mini-item"><Upload size={14} /> Upload CSV</div>
                  <div className="mini-item"><Search size={14} /> SQL Analyst</div>
                  <div className="mini-item"><AlertTriangle size={14} /> Anomalies</div>
                  <div className="mini-item"><BarChart3 size={14} /> Analytics</div>
                </div>
              </div>
              <div className="ai-pill">AI · Groq + LangGraph</div>
            </aside>

            <div className="preview-app__body">
              <div className="preview-quick-grid">
                <div className="quick-tile mint">
                  <div className="tile-icon"><Upload size={17} color="#16a34a" /></div>
                  <div>
                    <h4>Import Arbitrary CSV</h4>
                    <p>Preserves raw data safely</p>
                  </div>
                </div>
                <div className="quick-tile sky">
                  <div className="tile-icon"><Database size={17} color="#2563eb" /></div>
                  <div>
                    <h4>Ask DuckDB SQL AI</h4>
                    <p>AST-validated read-only SQL</p>
                  </div>
                </div>
                <div className="quick-tile peach">
                  <div className="tile-icon"><AlertTriangle size={17} color="#ea580c" /></div>
                  <div>
                    <h4>Business Rule Validation</h4>
                    <p>Calculation, quantity &amp; date checks</p>
                  </div>
                </div>
              </div>

              <div className="preview-metrics-grid">
                <div className="preview-card">
                  <div className="card-top">
                    <h4>Dataset Metric Summary</h4>
                    <span>Last 6 periods</span>
                  </div>
                  <div className="big-figure">
                    ₹5,01,084
                    <span className="lime-tag">+12%</span>
                  </div>
                  <div className="block-bars">
                    {[
                      { m: "May", h: 32 },
                      { m: "Jun", h: 58 },
                      { m: "Jul", h: 42 },
                      { m: "Aug", h: 86, hi: true },
                      { m: "Sep", h: 64 },
                      { m: "Oct", h: 48 },
                    ].map((b) => (
                      <div className="bar-col" key={b.m}>
                        <div className={`bar-fill${b.hi ? " highlight" : ""}`} style={{ height: `${b.h}%` }} />
                        <span>{b.m}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="preview-card">
                  <div className="card-top">
                    <h4>Top Segments</h4>
                    <span>Auto-grouped</span>
                  </div>
                  <div className="cat-list">
                    <div className="cat-row">
                      <div className="cat-left">
                        <span className="cat-dot" style={{ background: "#eff6ff", color: "#2563eb" }}><Laptop size={14} /></span>
                        <div><strong>Electronics</strong><small>24 orders · Top category</small></div>
                      </div>
                      <span className="cat-delta" style={{ color: "#2563eb" }}>₹2.45L</span>
                    </div>
                    <div className="cat-row">
                      <div className="cat-left">
                        <span className="cat-dot" style={{ background: "#f0fdf4", color: "#16a34a" }}><Shirt size={14} /></span>
                        <div><strong>Clothing</strong><small>19 orders · Steady demand</small></div>
                      </div>
                      <span className="cat-delta" style={{ color: "#16a34a" }}>₹1.58L</span>
                    </div>
                    <div className="cat-row">
                      <div className="cat-left">
                        <span className="cat-dot" style={{ background: "#fff7ed", color: "#ea580c" }}><Dumbbell size={14} /></span>
                        <div><strong>Fitness</strong><small>17 orders · Growing</small></div>
                      </div>
                      <span className="cat-delta" style={{ color: "#ea580c" }}>₹0.98L</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 3: Clean Service Cards */}
      <section id="services" className="services-section">
        <div className="services-section__inner">
          <div className="section-heading">
            <div className="eyebrow">Built-In Services</div>
            <h2>Deterministic precision meets LangGraph intelligence</h2>
            <p>
              Every calculation runs in deterministic Python & DuckDB services — AI agents only plan, route, and explain verified evidence.
            </p>
          </div>

          <div className="services-grid">
            <div className="service-card">
              <div className="service-card__icon blue"><FileSpreadsheet size={22} /></div>
              <h3>Schema Understanding & Clarification</h3>
              <p>
                Automatically profiles delimiters, column types, nulls, and sample values on arbitrary CSVs. Ambiguous columns like <code>amount</code> trigger guided user confirmation and persist in PostgreSQL.
              </p>
              <div className="service-tags">
                <span>Pandas Profiler</span>
                <span>Pydantic Validation</span>
                <span>Raw Upload Preserved</span>
              </div>
            </div>

            <div className="service-card">
              <div className="service-card__icon lime"><Database size={22} /></div>
              <h3>Safe DuckDB SQL Analyst</h3>
              <p>
                Converts plain English questions into read-only DuckDB SQL queries validated via <code>sqlglot</code> AST inspection, strict table isolation, query timeouts, and row caps.
              </p>
              <div className="service-tags">
                <span>DuckDB Engine</span>
                <span>sqlglot AST Guard</span>
                <span>Per-User Isolation</span>
              </div>
            </div>

            <div className="service-card">
              <div className="service-card__icon peach"><AlertTriangle size={22} /></div>
              <h3>Business Rule Validation</h3>
              <p>
                Validates record-level calculations, zero/negative quantities, missing required fields, duplicate records, and date sequences — grouped cleanly per affected order or record.
              </p>
              <div className="service-tags">
                <span>Calculation Checks</span>
                <span>Rule Validation</span>
                <span>Root-Cause Reports</span>
              </div>
            </div>

            <div className="service-card">
              <div className="service-card__icon purple"><GitBranch size={22} /></div>
              <h3>LangGraph Supervisor & Charts</h3>
              <p>
                A lightweight Supervisor routes each question strictly to the minimal specialist(s) required (Profiling, SQL, Anomaly, Visualization) — saving tokens while delivering chart-ready outputs.
              </p>
              <div className="service-tags">
                <span>LangGraph Routing</span>
                <span>Recharts Ready</span>
                <span>Token-Efficient</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 4: 3-Step Workflow & CTA */}
      <section id="workflow" className="workflow-section">
        <div className="section-heading">
          <div className="eyebrow">How It Works</div>
          <h2>From raw spreadsheet to verified insight in 3 steps</h2>
        </div>

        <div className="steps-grid">
          <div className="step-card">
            <span className="step-num">STEP 01</span>
            <h4>Upload any CSV or Excel</h4>
            <p>
              Drop any HR, E-commerce, Finance, or Sales dataset. Original data remains untouched while profiling runs automatically.
            </p>
          </div>
          <div className="step-card">
            <span className="step-num">STEP 02</span>
            <h4>Confirm unclear meanings</h4>
            <p>
              Review AI-inferred column roles and resolve ambiguous columns in one click so every query uses confirmed business definitions.
            </p>
          </div>
          <div className="step-card">
            <span className="step-num">STEP 03</span>
            <h4>Ask, Detect & Visualize</h4>
            <p>
              Ask natural-language questions, inspect SQL-backed Recharts visuals, and trigger automated anomaly investigations.
            </p>
          </div>
        </div>

        <div className="cta-banner">
          <h2>Ready to run your data from one clean panel?</h2>
          <p>
            Start exploring arbitrary datasets with safe DuckDB SQL and token-efficient LangGraph specialists.
          </p>
          <div className="cta-actions">
            <Link to={user ? "/dashboard" : "/register"} className="btn-lime">
              <CheckCircle2 size={16} /> {user ? "Open Workspace" : "Create Free Account"}
            </Link>
            <Link to="/login" className="pill-btn-soft">
              Sign in
            </Link>
          </div>
        </div>
      </section>

      <footer className="landing-footer">
        Cereon Platform · FastAPI + DuckDB + PostgreSQL + LangGraph + React
      </footer>
    </div>
  );
}
