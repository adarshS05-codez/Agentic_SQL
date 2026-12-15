import { BrowserRouter } from "react-router-dom";
import { AuthProvider } from "./features/auth/auth.context";
import AppRoutes from "./routes/AppRoutes";
import "./index.scss";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}

