import { useState } from "react";
import { Link } from "react-router-dom";
import { getApiErrorMessage } from "../Services/api";
import { requestPasswordReset } from "../Services/authservice";

function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setMessage("");
    setSubmitting(true);

    try {
      const response = await requestPasswordReset(email);
      setMessage(response.message);
    } catch (requestError) {
      setError(
        getApiErrorMessage(requestError, "Unable to request a password reset")
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="login-container">
      <form className="login-form" onSubmit={handleSubmit}>
        <h1>Forgot password?</h1>
        <p>Enter your account email and we’ll send a password reset link if it exists.</p>

        <label htmlFor="forgot-password-email">Email</label>
        <input
          id="forgot-password-email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          required
        />

        {error && <p className="error" role="alert">{error}</p>}
        {message && <p className="success-message" role="status">{message}</p>}

        <button type="submit" disabled={submitting} aria-busy={submitting}>
          {submitting ? "Sending..." : "Send reset link"}
        </button>
        <p>
          <Link to="/login">Back to login</Link>
        </p>
      </form>
    </main>
  );
}

export default ForgotPassword;
