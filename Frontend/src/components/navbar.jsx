import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/Authcontext.js";

function Navbar() {
  const {
    currentUser,
    isAuthenticated,
    isAdmin,
    logout,
    userLoading,
    userError,
  } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const profileMenuRef = useRef(null);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const [theme, setTheme] = useState(
    () => localStorage.getItem("taskflow-theme") === "dark" ? "dark" : "light"
  );
  const isGuestPage = ["/login", "/admin/login", "/register"].includes(
    location.pathname
  );
  const hideOnAuthPage = isGuestPage;
  const showAuthenticatedLinks =
    isAuthenticated && !isGuestPage && !userLoading && !userError;
  const createTaskReturnTo =
    location.pathname === "/create-task"
      ? location.state?.from || (isAdmin ? "/admin/tasks" : "/tasks")
      : `${location.pathname}${location.search}${location.hash}`;
  const userName = currentUser?.name?.trim() || "User";
  const userInitial = userName.charAt(0).toLocaleUpperCase();
  const userRole = currentUser?.role === "super_admin"
    ? "Main administrator"
    : currentUser?.role === "team_leader"
      ? "Team leader"
      : "Member";
  const brandDestination = showAuthenticatedLinks
    ? currentUser?.role === "super_admin"
      ? "/admin"
      : "/dashboard"
    : "/login";

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("taskflow-theme", theme);
  }, [theme]);

  useEffect(() => {
    if (!profileMenuOpen) {
      return undefined;
    }

    const handlePointerDown = (event) => {
      if (!profileMenuRef.current?.contains(event.target)) {
        setProfileMenuOpen(false);
      }
    };
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setProfileMenuOpen(false);
      }
    };

    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [profileMenuOpen]);

  const handleLogout = () => {
    setProfileMenuOpen(false);
    logout();
    navigate("/login", { replace: true });
  };

  const handleProfileNavigation = () => {
    setProfileMenuOpen(false);
  };

  if (hideOnAuthPage) {
    return null;
  }

  return (
    <header className={`site-header${isAuthenticated ? " app-sidebar" : ""}`}>
      <nav
        className={`site-nav${isAuthenticated ? " sidebar-nav" : ""}`}
        aria-label="Main navigation"
      >
        <Link
          className="brand"
          to={brandDestination}
          aria-label="Taskflow home"
        >
          <span className="brand-icon" aria-hidden="true">T</span>
          <span>Taskflow</span>
        </Link>

        <div className="nav-links">
          {showAuthenticatedLinks ? (
            <>
              <NavLink
                className="nav-create"
                to="/create-task"
                state={{ from: createTaskReturnTo }}
                aria-label="Create task"
                title="Create task"
                data-tooltip="Create task"
              >
                <span className="nav-create-icon" aria-hidden="true">+</span>
              </NavLink>
              <NavLink to="/dashboard" aria-label="Dashboard" title="Dashboard">
                <span className="nav-short" aria-hidden="true">D</span>
                <span className="nav-label">Dashboard</span>
              </NavLink>
              <NavLink to="/tasks" aria-label="My tasks" title="My tasks">
                <span className="nav-short" aria-hidden="true">M</span>
                <span className="nav-label">My tasks</span>
              </NavLink>
              {isAdmin && (
                <>
                  <NavLink to="/assigned-to" aria-label="Assigned to" title="Assigned to">
                    <span className="nav-short" aria-hidden="true">A</span>
                    <span className="nav-label">Assigned to</span>
                  </NavLink>
                  <NavLink to="/admin" end aria-label="Team workspace" title="Team workspace">
                    <span className="nav-short" aria-hidden="true">T</span>
                    <span className="nav-label">Team workspace</span>
                  </NavLink>
                  <NavLink to="/admin/tasks" aria-label="Team tasks" title="Team tasks">
                    <span className="nav-short" aria-hidden="true">W</span>
                    <span className="nav-label">Team tasks</span>
                  </NavLink>
                </>
              )}
            </>
          ) : !isAuthenticated ? (
            <>
              <NavLink to="/login">Log in</NavLink>
              <NavLink to="/register">Create account</NavLink>
            </>
          ) : null}
        </div>
        <div className="nav-tools">
          <button
            className="theme-toggle"
            type="button"
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            onClick={() =>
              setTheme((currentTheme) =>
                currentTheme === "dark" ? "light" : "dark"
              )
            }
          >
            <span aria-hidden="true">{theme === "dark" ? "☀" : "☾"}</span>
          </button>
          {showAuthenticatedLinks && currentUser && (
            <div className="profile-menu-wrapper" ref={profileMenuRef}>
              <button
                className="profile-trigger"
                type="button"
                aria-label={`Account menu for ${userName}`}
                aria-haspopup="menu"
                aria-expanded={profileMenuOpen}
                aria-controls="profile-menu"
                onClick={() => setProfileMenuOpen((open) => !open)}
              >
                <span className="user-avatar nav-avatar" aria-hidden="true">
                  {userInitial}
                </span>
                <span className="profile-trigger-details">
                  <span className="profile-trigger-name">Hello! {userName}</span>
                  <span className="profile-trigger-role">{userRole}</span>
                </span>
                <span className="profile-trigger-chevron" aria-hidden="true">
                  {profileMenuOpen ? "⌃" : "⌄"}
                </span>
              </button>
              {profileMenuOpen && (
                <div className="profile-dropdown" id="profile-menu" role="menu">
                  <Link
                    to="/profile"
                    role="menuitem"
                    onClick={handleProfileNavigation}
                  >
                    Profile
                  </Link>
                  <Link
                    to="/privacy-policy"
                    role="menuitem"
                    onClick={handleProfileNavigation}
                  >
                    Privacy Policy
                  </Link>
                  <button
                    type="button"
                    role="menuitem"
                    onClick={handleLogout}
                  >
                    Sign out
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </nav>
    </header>
  );
}

export default Navbar;