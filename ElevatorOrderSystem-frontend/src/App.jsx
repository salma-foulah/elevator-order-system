import "./App.css";
import { Navigate, Route, Routes } from "react-router-dom";

import Login from "./pages/Login";
import PilotDashboard from "./pages/pilot/PilotDashboard";
import PilotOrderDetail from "./pages/pilot/PilotOrderDetail";
import ProductionDashboard from "./pages/production/ProductionDashboard";
import SellerDashboard from "./pages/seller/SellerDashboard";
import ProtectedRoute from "./components/ProtectedRoute";

function App() {
  return (
    <Routes>
      {/* Login */}
      <Route path="/login" element={<Login />} />

      {/* Seller */}
      <Route
        path="/seller"
        element={
          <ProtectedRoute allowedRoles={["SELLER"]}>
            <SellerDashboard />
          </ProtectedRoute>
        }
      />

      {/* Pilot */}
      <Route
        path="/pilot"
        element={
          <ProtectedRoute allowedRoles={["PILOT"]}>
            <PilotDashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/pilot/:id"
        element={
          <ProtectedRoute allowedRoles={["PILOT"]}>
            <PilotOrderDetail />
          </ProtectedRoute>
        }
      />

      {/* Production */}
      <Route
        path="/production"
        element={
          <ProtectedRoute allowedRoles={["PRODUCTION"]}>
            <ProductionDashboard />
          </ProtectedRoute>
        }
      />

      {/* Default */}
      <Route
        path="/"
        element={<Navigate to="/login" replace />}
      />

      {/* Unknown URL */}
      <Route
        path="*"
        element={<Navigate to="/login" replace />}
      />
    </Routes>
  );
}

export default App;