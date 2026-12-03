import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { registerUser } from "../Services/authservice";
import { getApiErrorMessage } from "../Services/api";

function Register() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();

  const handleRegister = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await registerUser({ name, email, password });
      navigate("/login", { state: { registered: true } });
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, "Registration failed"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="login-container auth-screen">
      <form className="login-form auth-card auth-card-register" onSubmit={handleRegister}>
        <header className="auth-heading">
          <h1>Create account</h1>
          <p>Join Taskflow and start organizing your work.</p>
        </header>

        <label htmlFor="register-name">Full name</label>
        <div className="auth-input-shell">
          <svg className="auth-input-icon" viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="12" cy="8" r="3.2" />
            <path d="M5 20a7 7 0 0 1 14 0" />
          </svg>
          <input
            id="register-name"
            className="auth-input"
            type="text"
            autoComplete="name"
            minLength={3}
            placeholder="First and last name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
          />
        </div>

        <label htmlFor="register-email">Email</label>
        <div className="auth-input-shell">
          <svg className="auth-input-icon" viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3.5" y="5" width="17" height="14" rx="2" />
            <path d="m4.5 7 7.5 6 7.5-6" />
          </svg>
          <input
            id="register-email"
            className="auth-input"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>

        <label htmlFor="register-password">Password</label>
        <div className="auth-input-shell">
          <svg className="auth-input-icon" viewBox="0 0 24 24" aria-hidden="true">
            <rect x="4" y="10" width="16" height="11" rx="2" />
            <path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" />
          </svg>
          <input
            id="register-password"
            className="auth-input"
            type={showPassword ? "text" : "password"}
            autoComplete="new-password"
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

        {error && <p className="error" role="alert">{error}</p>}

        <button type="submit" disabled={submitting} aria-busy={submitting}>
          {submitting ? "Creating account..." : "Register"}
        </button>

        <footer className="auth-footer">
          <p>
            Already have an account? <Link to="/login">Sign in</Link>
          </p>
        </footer>
      </form>
    </main>
  );
}

export default Register;