
import { useState } from "react";
import { useLocation, useNavigate, Link } from "react-router-dom";

import { loginUser } from "../Services/authservice";
import { useAuth } from "../context/Authcontext.js";
import { getApiErrorMessage } from "../Services/api";
import { getCurrentUser } from "../Services/userservice";

function Login({ adminOnly = false }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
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

      login(data.access_token, rememberMe);
      const user = await getCurrentUser();

      if (adminOnly) {
        if (!["team_leader", "super_admin"].includes(user.role)) {
          logout();
          setError("This account does not have administrator access.");
          return;
        }
      }
      navigate(
        user.role === "super_admin" ? "/admin" : "/dashboard",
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
    <main className="login-container auth-screen">
      <form onSubmit={handleLogin} className="login-form auth-card">
        <header className="auth-heading">
          <h1>{adminOnly ? "Admin sign in" : "Welcome back"}</h1>
          <p>
            {adminOnly
              ? "Sign in as the main administrator or a team leader."
              : "Sign in to your account"}
          </p>
        </header>
        {location.state?.registered && (
          <p className="success-message auth-message" role="status">
            Account created. You can now log in.
          </p>
        )}
        {location.state?.passwordReset && (
          <p className="success-message auth-message" role="status">
            Password reset. You can now log in with your new password.
          </p>
        )}

        <label htmlFor="login-email">Email address</label>
        <div className="auth-input-shell">
          <svg className="auth-input-icon" viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3.5" y="5" width="17" height="14" rx="2" />
            <path d="m4.5 7 7.5 6 7.5-6" />
          </svg>
          <input
            id="login-email"
            className="auth-input"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>

        <label htmlFor="login-password">Password</label>
        <div className="auth-input-shell">
          <svg className="auth-input-icon" viewBox="0 0 24 24" aria-hidden="true">
            <rect x="4" y="10" width="16" height="11" rx="2" />
            <path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" />
          </svg>
          <input
            id="login-password"
            className="auth-input"
            type={showPassword ? "text" : "password"}
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
          <button
            className="auth-password-toggle"
            type="button"
            aria-label={showPassword ? "Hide password" : "Show password"}
            aria-pressed={showPassword}
            onClick={() => setShowPassword((visible) => !visible)}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M2.5 12s3.2-5 9.5-5 9.5 5 9.5 5-3.2 5-9.5 5-9.5-5-9.5-5Z" />
              <circle cx="12" cy="12" r="2.3" />
              {showPassword && <path d="m4 4 16 16" />}
            </svg>
          </button>
        </div>

        <div className="auth-options">
          <label className="auth-remember">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={(event) => setRememberMe(event.target.checked)}
            />
            <span className="auth-checkbox-box" aria-hidden="true" />
            <span>Remember me</span>
          </label>
          <Link to="/forgot-password">Forgot password?</Link>
        </div>

        {error && <p className="error" role="alert">{error}</p>}

        <button type="submit" disabled={submitting} aria-busy={submitting}>
          {submitting ? "Signing in..." : "Sign in"}
        </button>

        <footer className="auth-footer">
          {adminOnly ? (
            <p>
              Return to <Link to="/login">user sign in</Link>
            </p>
          ) : (
            <>
              <p>
                New here? <Link to="/register">Create an account</Link>
              </p>
            </>
          )}
        </footer>
      </form>
    </main>
  );
}

export default Login;
