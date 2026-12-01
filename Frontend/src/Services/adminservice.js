import api from "./api";

export const getAdminUsers = async () => {
  const response = await api.get("/admin/users");
  return response.data;
};

export const getAdminTasks = async () => {
  const response = await api.get("/admin/tasks");
  return response.data;
};

export const createAssignedTask = async (taskData) => {
  const response = await api.post("/admin/tasks", taskData);
  return response.data;
};

export const createTaskForAllUsers = async (taskData) => {
  const response = await api.post("/admin/tasks/assign-all", taskData);
  return response.data;
};

export const assignTask = async (taskId, assigneeId) => {
  const response = await api.patch(`/admin/tasks/${taskId}/assignee`, {
    assignee_id: assigneeId,
  });
  return response.data;
};

export const removeAdminTask = async (taskId) => {
  const response = await api.delete(`/admin/tasks/${taskId}`);
  return response.data;
};

export const updateUserRole = async (userId, role) => {
  const response = await api.patch(`/admin/users/${userId}/role`, {
    role,
  });
  return response.data;
};

export const removeAdminUser = async (userId) => {
  const response = await api.delete(`/admin/users/${userId}`);
  return response.data;
};
