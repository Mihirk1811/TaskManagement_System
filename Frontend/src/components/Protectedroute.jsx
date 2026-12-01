
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/Authcontext.js";
import AuthError from "./Autherror";

const ProtectedRoute = ({ children }) => {
  const {
    isAuthenticated,
    userLoading,
    userError,
    logout,
    retryUserVerification,
  } = useAuth();
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (userLoading) {
    return <div className="loading-state" role="status">Verifying your account...</div>;
  }

  if (userError) {
    return (
      <AuthError
        message={userError}
        onRetry={retryUserVerification}
        onSignOut={logout}
      />
    );
  }

  return children;
};

export default ProtectedRoute;
