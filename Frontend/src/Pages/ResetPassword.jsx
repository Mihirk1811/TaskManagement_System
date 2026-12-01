import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { getApiErrorMessage } from "../Services/api";
import { resetPassword } from "../Services/authservice";

function ResetPassword() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get("token");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (newPassword !== confirmPassword) {
      setError("The new password and confirmation do not match.");
      return;
    }

    setSubmitting(true);
    try {
      await resetPassword({ token, new_password: newPassword });
      navigate("/login", {
        replace: true,
        state: { passwordReset: true },
      });
    } catch (requestError) {
      setError(
        getApiErrorMessage(requestError, "Unable to reset your password")
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="login-container">
      <form className="login-form" onSubmit={handleSubmit}>
        <h1>Reset password</h1>
        <p>Choose a new password for your account.</p>

        {!token ? (
          <>
            <p className="error" role="alert">
              This password reset link is missing or invalid.
            </p>
            <Link to="/forgot-password">Request another reset link</Link>
          </>
        ) : (
          <>
            <label htmlFor="reset-new-password">New password</label>
            <input
              id="reset-new-password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              maxLength={128}
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              required
            />

            <label htmlFor="reset-confirm-password">Confirm new password</label>
            <input
              id="reset-confirm-password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              maxLength={128}
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              required
            />

            {error && <p className="error" role="alert">{error}</p>}

            <button type="submit" disabled={submitting} aria-busy={submitting}>
              {submitting ? "Updating..." : "Reset password"}
            </button>
          </>
        )}
      </form>
    </main>
  );
}

export default ResetPassword;
