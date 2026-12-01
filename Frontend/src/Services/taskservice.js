
import api from "./api";

// Get all tasks
export const getTasks = async () => {
  const response = await api.get("/task/");
  return response.data;
};

// Create task
export const createTask = async (taskData) => {
  const response = await api.post("/task/", taskData);
  return response.data;
};

// Update task
export const updateTask = async (taskId, taskData) => {
  const response = await api.put(
    `/task/${taskId}`,
    taskData
  );

  return response.data;
};

export const patchTask = async (taskId, taskData) => {
  const response = await api.patch(`/task/${taskId}`, taskData);
  return response.data;
};

// Delete task
export const deleteTask = async (taskId) => {
  const response = await api.delete(
    `/task/${taskId}`
  );

  return response.data;
};

