import { Navigate } from "react-router-dom";
import { useAuth } from "../context/Authcontext.js";
import AuthError from "./Autherror";

function GuestRoute({ children }) {
  const {
    isAuthenticated,
    isAdmin,
    userError,
    userLoading,
    logout,
    retryUserVerification,
  } = useAuth();

  if (userLoading) {
    return <div className="loading-state" role="status">Verifying your account...</div>;
  }

  if (isAuthenticated && userError) {
    return (
      <AuthError
        message={userError}
        onRetry={retryUserVerification}
        onSignOut={logout}
      />
    );
  }

  if (isAuthenticated) {
    return <Navigate to={isAdmin ? "/admin" : "/dashboard"} replace />;
  }

  return children;
}

export default GuestRoute;
