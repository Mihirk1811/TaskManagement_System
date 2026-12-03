import api from "./api";

export const getCurrentUser = async () => {
  const response = await api.get("/users/me");
  return response.data;
};

export const getAssignableUsers = async () => {
  const firstPage = await api.get("/users/assignees", {
    params: { page: 1, page_size: 100 },
  });
  const remainingPages = await Promise.all(
    Array.from(
      { length: Math.max(firstPage.data.total_pages - 1, 0) },
      (_, index) =>
        api.get("/users/assignees", {
          params: { page: index + 2, page_size: 100 },
        })
    )
  );

  return [
    ...firstPage.data.items,
    ...remainingPages.flatMap((response) => response.data.items),
  ];
};

export const updateProfile = async (profileData) => {
  const response = await api.patch("/users/me", profileData);
  return response.data;
};

export const changePassword = async (passwordData) => {
  const response = await api.post("/users/me/password", passwordData);
  return response.data;
};
