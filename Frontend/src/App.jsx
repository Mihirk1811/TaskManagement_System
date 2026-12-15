
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import { AuthProvider } from "./context/Authcontext.jsx";
import { useAuth } from "./context/Authcontext.js";

import Login from "./Pages/login";
import Register from "./Pages/register";
import ForgotPassword from "./Pages/ForgotPassword";
import ResetPassword from "./Pages/ResetPassword";
import PrivacyPolicy from "./Pages/PrivacyPolicy";
import Dashboard from "./Pages/Dashboard";
import Tasks from "./Pages/Tasks";
import AssignedTo from "./Pages/AssignedTo";
import Profile from "./Pages/Profile";
import CreateTask from "./Pages/Createtask";
import Admin from "./Pages/Admin";

import ProtectedRoute from "./components/Protectedroute";
import GuestRoute from "./components/Guestroute";
import Navbar from "./components/navbar";
import AdminRoute from "./components/Adminroute";
import AIChatWidget from "./components/AIChatWidget";

function DefaultRoute() {
  const { isAuthenticated, currentUser, userLoading } = useAuth();

  if (isAuthenticated && userLoading) {
    return <div className="loading-state" role="status">Verifying your account...</div>;
  }

  return (
    <Navigate
      to={currentUser?.role === "super_admin" ? "/admin" : "/dashboard"}
      replace
    />
  );
}

function AppRoutes() {
  const { isAuthenticated, userLoading, userError } = useAuth();

  return (
    <>
        <Navbar />
        {isAuthenticated && !userLoading && !userError && <AIChatWidget />}
        <div className={`app-content${isAuthenticated ? " has-sidebar" : ""}`}>
          <Routes>
          <Route path="/" element={<DefaultRoute />} />

          <Route
            path="/login"
            element={
              <GuestRoute>
                <Login />
              </GuestRoute>
            }
          />
          <Route
            path="/admin/login"
            element={
              <GuestRoute>
                <Login adminOnly />
              </GuestRoute>
            }
          />

          <Route
            path="/register"
            element={
              <GuestRoute>
                <Register />
              </GuestRoute>
            }
          />

          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/privacy-policy" element={<PrivacyPolicy />} />

          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <Profile />
              </ProtectedRoute>
            }
          />

          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            }
          />

          <Route
            path="/tasks"
            element={
              <ProtectedRoute>
                <Tasks />
              </ProtectedRoute>
            }
          />

          <Route
            path="/assigned-to"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <AssignedTo />
                </AdminRoute>
              </ProtectedRoute>
            }
          />

          <Route
            path="/create-task"
            element={
              <ProtectedRoute>
                <CreateTask />
              </ProtectedRoute>
            }
          />

          <Route
            path="/admin"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <Admin />
                </AdminRoute>
              </ProtectedRoute>
            }
          />

          <Route
            path="/admin/tasks"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <Admin />
                </AdminRoute>
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
    </>
  );
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
