import { useState } from "react";
import { useAuth } from "../context/Authcontext.js";
import { getApiErrorMessage } from "../Services/api";
import { changePassword, updateProfile } from "../Services/userservice";

function Profile() {
  const { currentUser, updateCurrentUser } = useAuth();
  const [name, setName] = useState(currentUser?.name || "");
  const [email, setEmail] = useState(currentUser?.email || "");
  const [bio, setBio] = useState(currentUser?.bio || "");
  const [editing, setEditing] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileError, setProfileError] = useState("");
  const [profileMessage, setProfileMessage] = useState("");
  const [passwordFormOpen, setPasswordFormOpen] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [savingPassword, setSavingPassword] = useState(false);
  const [passwordError, setPasswordError] = useState("");
  const [passwordMessage, setPasswordMessage] = useState("");

  const handleProfileSubmit = async (event) => {
    event.preventDefault();
    setProfileError("");
    setProfileMessage("");
    setSavingProfile(true);

    try {
      const updatedUser = await updateProfile({
        name,
        email,
        bio: bio.trim() || null,
      });
      updateCurrentUser(updatedUser);
      setName(updatedUser.name);
      setEmail(updatedUser.email || "");
      setBio(updatedUser.bio || "");
      setEditing(false);
      setProfileMessage("Your profile has been updated.");
    } catch (requestError) {
      setProfileError(
        getApiErrorMessage(requestError, "Unable to update your profile")
      );
    } finally {
      setSavingProfile(false);
    }
  };

  const handleCancelProfileEdit = () => {
    setName(currentUser?.name || "");
    setEmail(currentUser?.email || "");
    setBio(currentUser?.bio || "");
    setProfileError("");
    setEditing(false);
  };

  const handlePasswordSubmit = async (event) => {
    event.preventDefault();
    setPasswordError("");
    setPasswordMessage("");

    if (newPassword !== confirmPassword) {
      setPasswordError("The new password and confirmation do not match.");
      return;
    }

    setSavingPassword(true);
    try {
      await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordFormOpen(false);
      setPasswordMessage("Your password has been changed.");
    } catch (requestError) {
      setPasswordError(
        getApiErrorMessage(requestError, "Unable to change your password")
      );
    } finally {
      setSavingPassword(false);
    }
  };

  const handleCancelPasswordChange = () => {
    setCurrentPassword("");
    setNewPassword("");
    setConfirmPassword("");
    setPasswordError("");
    setPasswordFormOpen(false);
  };

  const initial = currentUser?.name?.trim().charAt(0).toLocaleUpperCase() || "U";

  return (
    <main className="profile-page">
      <header className="profile-heading">
        <div>
          <p className="eyebrow">ACCOUNT</p>
          <h1>Your profile</h1>
          <p>Manage your personal information and password.</p>
        </div>
      </header>

      <section className="profile-panel">
        <div className="profile-card-heading">
          <div className="profile-identity">
            <span className="profile-avatar" aria-hidden="true">{initial}</span>
            <div>
              <h2>{currentUser?.name}</h2>
              <p>{currentUser?.email}</p>
            </div>
          </div>
          {!editing && (
            <button
              className="subtle-button"
              type="button"
              onClick={() => {
                setProfileError("");
                setProfileMessage("");
                setEditing(true);
              }}
            >
              Edit profile
            </button>
          )}
        </div>

        {profileMessage && (
          <p className="success-message" role="status">{profileMessage}</p>
        )}
        {profileError && <p className="error" role="alert">{profileError}</p>}

        {editing ? (
          <form className="profile-form" onSubmit={handleProfileSubmit}>
            <label htmlFor="profile-name">Name</label>
            <input
              id="profile-name"
              autoComplete="name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              required
            />

            <label htmlFor="profile-email">Email</label>
            <input
              id="profile-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />

            <label htmlFor="profile-bio">Bio</label>
            <textarea
              id="profile-bio"
              rows="4"
              maxLength={500}
              value={bio}
              onChange={(event) => setBio(event.target.value)}
            />
            <span className="profile-character-count">{bio.length}/500</span>

            <div className="profile-actions">
              <button type="submit" disabled={savingProfile}>
                {savingProfile ? "Saving..." : "Save changes"}
              </button>
              <button
                className="subtle-button"
                type="button"
                onClick={handleCancelProfileEdit}
                disabled={savingProfile}
              >
                Cancel
              </button>
            </div>
          </form>
        ) : (
          <div className="profile-bio">
            <h3>Bio</h3>
            <p>{currentUser?.bio || "Add a short bio to tell your team about yourself."}</p>
          </div>
        )}
      </section>

      <section className="profile-panel password-panel">
        <div className="profile-card-heading">
          <div>
            <h2>Password</h2>
            <p>Keep your account secure with a unique password.</p>
          </div>
          {!passwordFormOpen && (
            <button
              className="subtle-button"
              type="button"
              onClick={() => {
                setPasswordError("");
                setPasswordMessage("");
                setPasswordFormOpen(true);
              }}
            >
              Change password
            </button>
          )}
        </div>

        {passwordMessage && (
          <p className="success-message" role="status">{passwordMessage}</p>
        )}
        {passwordError && <p className="error" role="alert">{passwordError}</p>}

        {passwordFormOpen && (
          <form className="profile-form" onSubmit={handlePasswordSubmit}>
            <label htmlFor="current-password">Current password</label>
            <input
              id="current-password"
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(event) => setCurrentPassword(event.target.value)}
              required
            />

            <label htmlFor="new-password">New password</label>
            <input
              id="new-password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              maxLength={128}
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              required
            />

            <label htmlFor="confirm-password">Confirm new password</label>
            <input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              maxLength={128}
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              required
            />

            <div className="profile-actions">
              <button type="submit" disabled={savingPassword}>
                {savingPassword ? "Saving..." : "Update password"}
              </button>
              <button
                className="subtle-button"
                type="button"
                onClick={handleCancelPasswordChange}
                disabled={savingPassword}
              >
                Cancel
              </button>
            </div>
          </form>
        )}
      </section>
    </main>
  );
}

export default Profile;
