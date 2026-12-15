# Cereon — Universal AI Data Analyst & Anomaly Detection Platform

AI-powered platform where users upload arbitrary CSV or Excel datasets without a fixed schema, clarify ambiguous column meanings, ask natural-language questions via safe DuckDB SQL, visualize trends, and investigate statistical/ML anomalies using a LangGraph Supervisor multi-agent architecture.

## Tech Stack

- **Frontend**: React 19 + Vite + Recharts + Modular SCSS
- **Backend**: FastAPI + SQLAlchemy 2.0 + PostgreSQL + Alembic
- **Query & Analytics**: DuckDB + `sqlglot` AST SQL guard + Pandas + PyOD (ECOD)
- **AI Orchestration**: LangGraph Supervisor + Specialist Agents (Groq / Gemini / OpenAI)

## Setup

### 1. PostgreSQL
Create the database:
```sql
CREATE DATABASE ecommerce_monitoring;
```

### 2. Backend
```bash
cd Backend
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt
cp .env.example .env        # Add DATABASE_URL, SECRET_KEY, GROQ_API_KEY
alembic upgrade head
python main.py
```
Backend runs at `http://localhost:8000` (API Docs: `http://localhost:8000/docs`).

### 3. Frontend
```bash
cd Frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

## Key Features
- **Schema-Agnostic CSV/XLSX Ingestion**: Preserves original uploaded files untouched, profiles columns, and persists inferred vs. user-confirmed meanings.
- **LangGraph Supervisor Routing**: Routes queries dynamically across Data Profiling, DuckDB SQL Analyst, Anomaly Analysis, and Visualization specialists.
- **Safe Read-Only SQL**: Every generated query is AST-validated (`sqlglot`) to allow single `SELECT` queries on the user's isolated dataset only.
- **Dual Anomaly Detection**: Combines PyOD multivariate ECOD with statistical IQR detection and AI root-cause investigation reports.
