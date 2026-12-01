import { Link } from "react-router-dom";

function PrivacyPolicy() {
  return (
    <main className="profile-page privacy-page">
      <header className="profile-heading">
        <p className="eyebrow">TASKFLOW</p>
        <h1>Privacy overview</h1>
        <p>How this workspace uses account and task information.</p>
      </header>

      <section className="profile-panel">
        <h2>Information in this workspace</h2>
        <p>
          Taskflow stores account names, email addresses, optional bios, and
          task details so team members can manage assigned work.
        </p>

        <h2>Passwords and email</h2>
        <p>
          Passwords are stored as password hashes. The application sends
          transactional emails for account welcomes, task assignments, and
          password recovery using the configured email service.
        </p>

        <h2>Questions</h2>
        <p>
          Contact your workspace administrator if you have questions about
          account information or need help with your profile.
        </p>
        <Link to="/dashboard">Back to dashboard</Link>
      </section>
    </main>
  );
}

export default PrivacyPolicy;
