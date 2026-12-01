
import api from "./api";

export const loginUser = async ({ email, password }) => {
  const credentials = new URLSearchParams({ username: email, password });
  const response = await api.post("/users/token", credentials, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });

  return response.data;
};

export const registerUser = async (userData) => {
  const response = await api.post("/users/register", userData);

  return response.data;
};

export const requestPasswordReset = async (email) => {
  const response = await api.post("/users/forgot-password", { email });
  return response.data;
};

export const resetPassword = async ({ token, new_password }) => {
  const response = await api.post("/users/reset-password", {
    token,
    new_password,
  });
  return response.data;
};
