import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import type { Student } from "../context/AuthContext";
import type { ReactNode } from "react";
interface ProtectedRouteProps {
  children: ReactNode;
  allowedRoles?: Student["role"][];
}
export default function ProtectedRoute({
  children,
  allowedRoles,
}: ProtectedRouteProps) {
  const { student, loading } = useAuth();
  if (loading) {
    return <div className="auth-loading">Loading ICSE ExamMate...</div>;
  }
  if (!student) {
    return <Navigate to="/login" replace />;
  }
  if (allowedRoles && !allowedRoles.includes(student.role)) {
    return (
      <Navigate
        to={student.role === "student" ? "/" : "/admin"}
        replace
      />
    );
  }
  return <>{children}</>;
}