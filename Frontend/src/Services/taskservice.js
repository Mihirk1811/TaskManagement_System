
import api from "./api";

// Get a page of tasks
export const getTasks = async ({
  page = 1,
  pageSize = 20,
  scope = "all",
} = {}) => {
  const response = await api.get("/task/", {
    params: { page, page_size: pageSize, scope },
  });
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

