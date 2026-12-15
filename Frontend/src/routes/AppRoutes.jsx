import { Routes, Route } from "react-router-dom";
import ProtectedRoute from "./ProtectedRoute";

import LandingPage from "../features/landing/pages/LandingPage";
import Login from "../features/auth/pages/Login";
import Register from "../features/auth/pages/Register";
import Dashboard from "../features/monitoring/pages/Dashboard";
import SalesAnalytics from "../features/monitoring/pages/SalesAnalytics";
import AnomalyDashboard from "../features/monitoring/pages/AnomalyDashboard";
import UploadData from "../features/ingestion/pages/UploadData";
import ImportHistory from "../features/ingestion/pages/ImportHistory";
import InvestigationList from "../features/investigation/pages/InvestigationList";
import InvestigationDetails from "../features/investigation/pages/InvestigationDetails";
import Alerts from "../features/alerts/pages/Alerts";

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      <Route path="/" element={<LandingPage />} />

      <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
      <Route path="/upload" element={<ProtectedRoute><UploadData /></ProtectedRoute>} />
      <Route path="/upload/history" element={<ProtectedRoute><ImportHistory /></ProtectedRoute>} />
      <Route path="/analytics" element={<ProtectedRoute><SalesAnalytics /></ProtectedRoute>} />
      <Route path="/anomalies" element={<ProtectedRoute><AnomalyDashboard /></ProtectedRoute>} />
      <Route path="/investigations" element={<ProtectedRoute><InvestigationList /></ProtectedRoute>} />
      <Route path="/investigations/:id" element={<ProtectedRoute><InvestigationDetails /></ProtectedRoute>} />
      <Route path="/alerts" element={<ProtectedRoute><Alerts /></ProtectedRoute>} />
    </Routes>
  );
}

