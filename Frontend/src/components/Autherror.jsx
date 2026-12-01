function AuthError({ message, onRetry, onSignOut }) {
  return (
    <main className="login-container">
      <section className="auth-error-panel" role="alert">
        <h1>Connection problem</h1>
        <p>{message}</p>
        <div className="auth-error-actions">
          <button type="button" onClick={onRetry}>Try again</button>
          <button
            className="secondary-button"
            type="button"
            onClick={onSignOut}
          >
            Sign out
          </button>
        </div>
      </section>
    </main>
  );
}

export default AuthError;
