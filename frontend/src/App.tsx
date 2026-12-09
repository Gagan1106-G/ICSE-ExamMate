import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import type { ReactNode } from "react";
import { AuthProvider, useAuth } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./Dashboard";
import TopicLearning from "./pages/TopicLearning";
import AdminDashboard from "./pages/AdminDashboard";
function RoleHomeRedirect() {
  const { student, loading } = useAuth();
  if (loading) {
    return <div className="auth-loading">Loading ICSE ExamMate...</div>;
  }
  return (
    <Navigate
      to={!student ? "/login" : student.role === "student" ? "/" : "/admin"}
      replace
    />
  );
}
function PublicRoute({ children }: { children: ReactNode }) {
  const { student, loading } = useAuth();
  if (loading) {
    return <div className="auth-loading">Loading ICSE ExamMate...</div>;
  }
  if (student) {
    return (
      <Navigate
        to={student.role === "student" ? "/" : "/admin"}
        replace
      />
    );
  }
  return <>{children}</>;
}
function AppRoutes() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <PublicRoute>
            <Login />
          </PublicRoute>
        }
      />
      <Route
        path="/register"
        element={
          <PublicRoute>
            <Register />
          </PublicRoute>
        }
      />
      <Route
        path="/"
        element={
          <ProtectedRoute allowedRoles={["student"]}>
            <Dashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/topics/:topicId/learn"
        element={
          <ProtectedRoute allowedRoles={["student"]}>
            <TopicLearning />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin"
        element={
          <ProtectedRoute allowedRoles={["reviewer", "admin"]}>
            <AdminDashboard />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<RoleHomeRedirect />} />
    </Routes>
  );
}
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}