
import { useEffect, useState } from "react";
import { AuthContext } from "./Authcontext.js";
import { getCurrentUser } from "../Services/userservice";
import { getApiErrorMessage } from "../Services/api";

function AuthProvider({ children }) {
  const [token, setToken] = useState(
    () =>
      localStorage.getItem("access_token") ||
      sessionStorage.getItem("access_token")
  );
  const [currentUser, setCurrentUser] = useState(null);
  const [userLoading, setUserLoading] = useState(Boolean(token));
  const [userError, setUserError] = useState("");
  const [verificationAttempt, setVerificationAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;

    if (!token) {
      return undefined;
    }

    getCurrentUser()
      .then((user) => {
        if (!cancelled) {
          setCurrentUser(user);
        }
      })
      .catch((error) => {
        if (!cancelled) {
          setCurrentUser(null);
          if (error.response?.status === 401) {
            localStorage.removeItem("access_token");
            sessionStorage.removeItem("access_token");
            setToken(null);
            setUserLoading(false);
            setUserError("");
          } else {
            setUserError(
              getApiErrorMessage(error, "Unable to verify your account")
            );
          }
        }
      })
      .finally(() => {
        if (!cancelled) {
          setUserLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [token, verificationAttempt]);

  const login = (accessToken, rememberMe = false) => {
    const storage = rememberMe ? localStorage : sessionStorage;
    const otherStorage = rememberMe ? sessionStorage : localStorage;
    otherStorage.removeItem("access_token");
    storage.setItem("access_token", accessToken);
    setCurrentUser(null);
    setUserLoading(true);
    setUserError("");
    setToken(accessToken);
  };

  const logout = () => {
    localStorage.removeItem("access_token");
    sessionStorage.removeItem("access_token");
    setToken(null);
    setCurrentUser(null);
    setUserLoading(false);
    setUserError("");
  };

  const updateCurrentUser = (user) => {
    setCurrentUser(user);
  };

  const retryUserVerification = () => {
    if (!token) {
      return;
    }

    setUserError("");
    setUserLoading(true);
    setVerificationAttempt((attempt) => attempt + 1);
  };

  const isAuthenticated = Boolean(token);
  const isAdmin = ["team_leader", "super_admin"].includes(
    currentUser?.role
  );

  return (
    <AuthContext.Provider
      value={{
        token,
        currentUser,
        userLoading,
        userError,
        login,
        logout,
        updateCurrentUser,
        retryUserVerification,
        isAuthenticated,
        isAdmin,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export { AuthProvider };
