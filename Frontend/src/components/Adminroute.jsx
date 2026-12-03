import { Navigate } from "react-router-dom";
import { useAuth } from "../context/Authcontext.js";

function AdminRoute({ children }) {
  const { currentUser, userError, userLoading } = useAuth();

  if (userLoading) {
    return <div className="loading-state" role="status">Verifying administrator access...</div>;
  }

  if (userError) {
    return <p className="error admin-auth-error" role="alert">{userError}</p>;
  }

  if (!["team_leader", "super_admin"].includes(currentUser?.role)) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
}

export default AdminRoute;
