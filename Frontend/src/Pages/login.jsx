
import { useState } from "react";
import { useLocation, useNavigate, Link } from "react-router-dom";

import { loginUser } from "../Services/authservice";
import { useAuth } from "../context/Authcontext.js";
import { getApiErrorMessage } from "../Services/api";
import { getCurrentUser } from "../Services/userservice";

function Login({ adminOnly = false }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const { login, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      const data = await loginUser({
        email,
        password,
      });

      login(data.access_token);
      const user = await getCurrentUser();

      if (adminOnly) {
        if (!["team_leader", "super_admin"].includes(user.role)) {
          logout();
          setError("This account does not have administrator access.");
          return;
        }
      }
      navigate(
        ["team_leader", "super_admin"].includes(user.role)
          ? "/admin"
          : "/dashboard",
        { replace: true }
      );

    } catch (error) {
      logout();
      setError(getApiErrorMessage(error, "Login failed"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login-container">

      <form onSubmit={handleLogin} className="login-form">

        <div className="login-heading-row">
          <div>
            <h1>{adminOnly ? "Admin sign in" : "Welcome back"}</h1>
            <p>
              {adminOnly
                ? "Sign in as the main administrator or a team leader."
                : "Log in to your Taskflow account."}
            </p>
          </div>
          {adminOnly ? (
            <Link className="admin-login-icon" to="/login" aria-label="User login">
              ←
            </Link>
          ) : (
            <Link
              className="admin-login-icon"
              to="/admin/login"
              aria-label="Administrator login"
              title="Administrator login"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M12 3 19 6v5c0 4.5-2.8 8-7 10-4.2-2-7-5.5-7-10V6l7-3Z" />
                <path d="m9 12 2 2 4-4" />
              </svg>
            </Link>
          )}
        </div>
        {location.state?.registered && (
          <p className="success-message" role="status">
            Account created. You can now log in.
          </p>
        )}
        {location.state?.passwordReset && (
          <p className="success-message" role="status">
            Password reset. You can now log in with your new password.
          </p>
        )}

        <label htmlFor="login-email">Email</label>
        <input
          id="login-email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />

        <label htmlFor="login-password">Password</label>
        <input
          id="login-password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />

        <p className="login-forgot-link">
          <Link to="/forgot-password">Forgot password?</Link>
        </p>

        {error && <p className="error" role="alert">{error}</p>}

        <button type="submit" disabled={submitting} aria-busy={submitting}>
          {submitting ? "Signing in..." : "Login"}
        </button>

        <p>
          Don't have an account?
          <Link to="/register"> Register</Link>
        </p>

      </form>

    </div>
  );
}

export default Login;
