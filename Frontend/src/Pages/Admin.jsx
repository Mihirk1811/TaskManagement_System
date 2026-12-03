import { useCallback, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { getApiErrorMessage } from "../Services/api";
import { getLocalDateInputValue } from "../Services/date";
import {
  assignTask,
  createAssignedTask,
  createTaskForAllUsers,
  getAdminTasks,
  getAdminUsers,
  removeAdminTask,
  removeAdminUser,
  updateUserRole,
} from "../Services/adminservice";
import { getAssignableUsers } from "../Services/userservice";
import { useAuth } from "../context/Authcontext.js";
import ConfirmDialog from "../components/ConfirmDialog";
import Pagination from "../components/Pagination";
import PriorityBadge from "../components/PriorityBadge";

function Admin() {
  const { currentUser } = useAuth();
  const { pathname, hash } = useLocation();
  const minimumDeadline = getLocalDateInputValue();
  const showingTasks = pathname === "/admin/tasks";
  const [userPage, setUserPage] = useState(1);
  const [taskPage, setTaskPage] = useState(1);
  const [refreshKey, setRefreshKey] = useState(0);
  const [users, setUsers] = useState([]);
  const [assignableUsers, setAssignableUsers] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [userPagination, setUserPagination] = useState(null);
  const [taskPagination, setTaskPagination] = useState(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [deadline, setDeadline] = useState("");
  const [priority, setPriority] = useState("medium");
  const [recipient, setRecipient] = useState("");
  const [assigneeEdits, setAssigneeEdits] = useState({});
  const [usersLoaded, setUsersLoaded] = useState(false);
  const [tasksLoaded, setTasksLoaded] = useState(false);
  const [loadedUserPage, setLoadedUserPage] = useState(null);
  const [loadedTaskPage, setLoadedTaskPage] = useState(null);
  const [assignableUsersLoaded, setAssignableUsersLoaded] = useState(false);
  const [loadedForTasksPage, setLoadedForTasksPage] = useState(null);
  const [pendingAction, setPendingAction] = useState("");
  const [feedback, setFeedback] = useState({
    showingTasks: null,
    error: "",
    notice: "",
  });
  const [confirmation, setConfirmation] = useState(null);
  const error = feedback.showingTasks === showingTasks ? feedback.error : "";
  const notice = feedback.showingTasks === showingTasks ? feedback.notice : "";
  const setError = useCallback(
    (message) =>
      setFeedback((previous) => ({ ...previous, showingTasks, error: message })),
    [showingTasks]
  );
  const setNotice = useCallback(
    (message) =>
      setFeedback((previous) => ({ ...previous, showingTasks, notice: message })),
    [showingTasks]
  );

  useEffect(() => {
    let cancelled = false;

    Promise.allSettled([
      getAdminUsers({ page: userPage }),
      showingTasks
        ? getAdminTasks({ page: taskPage })
        : Promise.resolve(null),
    ])
      .then(([usersResult, tasksResult]) => {
        if (!cancelled) {
          const loadErrors = [];

          if (usersResult.status === "fulfilled") {
            const result = usersResult.value;
            const lastPage = Math.max(result.total_pages, 1);
            if (userPage > lastPage) {
              setUserPage(lastPage);
            } else {
              setUsers(result.items);
              setUserPagination(result);
              setUsersLoaded(true);
              setLoadedUserPage(userPage);
            }
          } else {
            setUsersLoaded(false);
            setLoadedUserPage(userPage);
            loadErrors.push(
              getApiErrorMessage(usersResult.reason, "Unable to load team members")
            );
          }

          if (tasksResult.status === "fulfilled") {
            if (tasksResult.value) {
              const result = tasksResult.value;
              const lastPage = Math.max(result.total_pages, 1);
              if (taskPage > lastPage) {
                setTaskPage(lastPage);
              } else {
                setTasks(result.items);
                setTaskPagination(result);
                setTasksLoaded(true);
                setLoadedTaskPage(taskPage);
              }
            } else {
              setTasks([]);
              setTasksLoaded(true);
            }
          } else {
            setTasksLoaded(false);
            setLoadedTaskPage(taskPage);
            loadErrors.push(
              getApiErrorMessage(tasksResult.reason, "Unable to load team tasks")
            );
          }

          if (loadErrors.length > 0) {
            setError(loadErrors.join(" "));
          }
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoadedForTasksPage(showingTasks);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [showingTasks, setError, userPage, taskPage, refreshKey]);

  useEffect(() => {
    let cancelled = false;

    getAssignableUsers()
      .then((result) => {
        if (!cancelled) {
          setAssignableUsers(result);
        }
      })
      .catch((requestError) => {
        if (!cancelled) {
          setError(
            getApiErrorMessage(
              requestError,
              "Unable to load assignable team members"
            )
          );
        }
      })
      .finally(() => {
        if (!cancelled) {
          setAssignableUsersLoaded(true);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [setError]);

  useEffect(() => {
    if (showingTasks && hash === "#all-tasks" && loadedForTasksPage === true) {
      document.getElementById("all-tasks")?.scrollIntoView({
        block: "start",
      });
    }
  }, [showingTasks, hash, loadedForTasksPage]);

  const handleCreateTask = async (event) => {
    event.preventDefault();
    setError("");
    setNotice("");
    setPendingAction("create");

    try {
      if (recipient === "all") {
        const createdTasks = await createTaskForAllUsers({
          title,
          description: description || null,
          deadline: deadline || null,
          priority,
        });
        setRefreshKey((previousKey) => previousKey + 1);
        setNotice(`Created and assigned ${createdTasks.length} task copies.`);
      } else {
        const assigneeId =
          recipient === "me" ? currentUser.id : Number(recipient);
        const task = await createAssignedTask({
          title,
          description: description || null,
          deadline: deadline || null,
          priority,
          assignee_id: assigneeId,
        });
        setRefreshKey((previousKey) => previousKey + 1);
        setNotice(`Task assigned to ${task.assignee?.name || "the selected user"}.`);
      }

      setTitle("");
      setDescription("");
      setDeadline("");
      setPriority("medium");
      setRecipient("");
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, "Unable to create task"));
    } finally {
      setPendingAction("");
    }
  };

  const handleUserPageChange = (nextPage) => {
    setError("");
    setUserPage(nextPage);
  };

  const handleTaskPageChange = (nextPage) => {
    setError("");
    setTaskPage(nextPage);
  };

  const handleAssignTask = async (task) => {
    setError("");
    setNotice("");
    setPendingAction(`assign-${task.id}`);
    const selected = assigneeEdits[task.id] ?? String(task.assignee_id || "");

    try {
      const updatedTask = await assignTask(
        task.id,
        selected ? Number(selected) : null
      );
      setTasks((previousTasks) =>
        previousTasks.map((item) =>
          item.id === task.id ? updatedTask : item
        )
      );
      setNotice(
        selected
          ? `Assignment saved for ${updatedTask.assignee?.name || "the selected user"}.`
          : "Task is now unassigned."
      );
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, "Unable to assign task"));
    } finally {
      setPendingAction("");
    }
  };

  const handleRoleChange = async (user) => {
    const role = user.role === "team_leader" ? "member" : "team_leader";
    setError("");
    setNotice("");
    setPendingAction(`role-${user.id}`);

    try {
      const updatedUser = await updateUserRole(user.id, role);
      setUsers((previousUsers) =>
        previousUsers.map((item) =>
          item.id === updatedUser.id ? updatedUser : item
        )
      );
      setRefreshKey((previousKey) => previousKey + 1);
      setNotice(
        `${updatedUser.name} is ${
          role === "team_leader" ? "now a team leader" : "now a member"
        }.`
      );
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, "Unable to update team role"));
    } finally {
      setPendingAction("");
    }
  };

  const handleDeleteUser = (user) => {
    setConfirmation({ kind: "user", item: user });
  };

  const handleDeleteTask = (task) => {
    setConfirmation({ kind: "task", item: task });
  };

  const handleConfirmAction = async () => {
    if (!confirmation) {
      return;
    }

    const { kind, item } = confirmation;
    const isUser = kind === "user";
    const actionId = isUser ? `user-${item.id}` : `delete-${item.id}`;
    setError("");
    setNotice("");
    setPendingAction(actionId);
    try {
      if (isUser) {
        const result = await removeAdminUser(item.id);
        setUsers((previousUsers) =>
          previousUsers.filter((user) => user.id !== item.id)
        );
        setAssignableUsers((previousUsers) =>
          previousUsers.filter((user) => user.id !== item.id)
        );
        setTasks((previousTasks) =>
          previousTasks.map((task) => {
            const ownerWasRemoved = task.owner_id === item.id;
            const assigneeWasRemoved = task.assignee_id === item.id;
            return {
              ...task,
              owner_id: ownerWasRemoved ? currentUser.id : task.owner_id,
              owner: ownerWasRemoved ? currentUser : task.owner,
              assignee_id: assigneeWasRemoved ? null : task.assignee_id,
              assignee: assigneeWasRemoved ? null : task.assignee,
            };
          })
        );
        setNotice(
          `${item.name} was removed. ${result.tasks_preserved} related task(s) were preserved.`
        );
      } else {
        await removeAdminTask(item.id);
        setTasks((previousTasks) =>
          previousTasks.filter((task) => task.id !== item.id)
        );
        setNotice("Task deleted.");
      }
      setRefreshKey((previousKey) => previousKey + 1);
      setConfirmation(null);
    } catch (requestError) {
      setConfirmation(null);
      setError(
        getApiErrorMessage(
          requestError,
          isUser ? "Unable to remove user" : "Unable to delete task"
        )
      );
    } finally {
      setPendingAction("");
    }
  };

  const teamMembers = assignableUsers;
  const teamLeaderCount = userPagination?.team_leader_count || 0;
  const memberCount = userPagination?.member_count || 0;
  const completedTaskCount = taskPagination?.completed_count || 0;
  const inProgressTaskCount = taskPagination?.in_progress_count || 0;
  const loading =
    loadedForTasksPage !== showingTasks ||
    loadedUserPage !== userPage ||
    (showingTasks &&
      (loadedTaskPage !== taskPage || !assignableUsersLoaded));
  if (loading) {
    return (
      <div className="loading-state" role="status">
        {showingTasks ? "Loading team tasks..." : "Loading team workspace..."}
      </div>
    );
  }

  return (
    <main className="admin-page">
      <section className="admin-heading">
        <div>
          <p className="eyebrow">{showingTasks ? "TASK MANAGEMENT" : "TEAM ACCESS"}</p>
          <h1>{showingTasks ? "Team tasks" : "Team workspace"}</h1>
          <p>
            {showingTasks
              ? "Create tasks, assign work, and review every team task."
              : "View team members and manage their team access."}
          </p>
        </div>
        {currentUser?.role === "super_admin" && (
          <span className="manager-badge">Main administrator</span>
        )}
      </section>

      {error && <p className="error admin-message" role="alert">{error}</p>}
      {notice && <p className="success-message admin-message" role="status">{notice}</p>}

      {!showingTasks ? (
        <section className="admin-stats" aria-label="Workspace overview">
          <article className="admin-stat">
            <span>Total members</span>
            <strong>
              {usersLoaded ? userPagination?.total ?? 0 : "Unavailable"}
            </strong>
          </article>
          <article className="admin-stat">
            <span>Team leaders</span>
            <strong>{usersLoaded ? teamLeaderCount : "Unavailable"}</strong>
          </article>
          <article className="admin-stat">
            <span>Members</span>
            <strong>{usersLoaded ? memberCount : "Unavailable"}</strong>
          </article>
        </section>
      ) : (
        <section className="admin-stats" aria-label="Task overview">
          <article className="admin-stat">
            <span>All tasks</span>
            <strong>
              {tasksLoaded ? taskPagination?.total ?? 0 : "Unavailable"}
            </strong>
          </article>
          <article className="admin-stat">
            <span>Completed tasks</span>
            <strong>{tasksLoaded ? completedTaskCount : "Unavailable"}</strong>
          </article>
          <article className="admin-stat">
            <span>In progress</span>
            <strong>{tasksLoaded ? inProgressTaskCount : "Unavailable"}</strong>
          </article>
        </section>
      )}

      {showingTasks && (
        <section className="admin-panel">
        <div className="section-title">
          <div>
            <p className="eyebrow">DISTRIBUTE WORK</p>
            <h2>Create a task</h2>
          </div>
        </div>
        <form className="admin-task-form" onSubmit={handleCreateTask}>
          <label>
            Task title
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="e.g. Prepare the weekly report"
              required
            />
          </label>
          <label>
            Description
            <textarea
              rows="3"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Add context or instructions"
            />
          </label>
          <label>
            Deadline
            <input
              type="date"
              min={minimumDeadline}
              value={deadline}
              onChange={(event) => setDeadline(event.target.value)}
            />
          </label>
          <label>
            Priority
            <select
              value={priority}
              onChange={(event) => setPriority(event.target.value)}
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </label>
          <label>
            Assign to
            <select
              value={recipient}
              onChange={(event) => setRecipient(event.target.value)}
              required
            >
              <option value="" disabled>Select a team member</option>
              <option value="me">Me (you)</option>
              <option value="all">Everyone else (one copy per person)</option>
              {teamMembers.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.name} {user.email ? `(${user.email})` : ""}
                </option>
              ))}
            </select>
          </label>
          <div className="form-footer">
            <p>Each person gets an individual task and assignment email.</p>
            <button type="submit" disabled={pendingAction === "create"}>
              {pendingAction === "create" ? "Assigning..." : "Create and assign"}
            </button>
          </div>
        </form>
        </section>
      )}

      {!showingTasks && (
        <section className="admin-panel">
        <div className="section-title">
          <div>
            <p className="eyebrow">TEAM ACCESS</p>
            <h2>Team members</h2>
          </div>
          <span className="section-count">
            {userPagination?.total ?? 0} accounts
          </span>
        </div>
        {currentUser?.role === "super_admin" && (
          <p className="section-hint">
            Promote members to team leaders or remove accounts. The main administrator is protected.
          </p>
        )}
        <div className="user-list">
          {users.map((user) => (
            <article className="user-row" key={user.id}>
              <div className="user-avatar" aria-hidden="true">
                {user.name.slice(0, 1).toUpperCase()}
              </div>
              <div className="user-info">
                <strong>{user.name}</strong>
                <span>{user.email || "No email address"}</span>
              </div>
              <div className="user-actions">
                {user.role === "super_admin" ? (
                  <span className="role-badge manager-badge">Main admin</span>
                ) : user.role === "team_leader" ? (
                  <span className="role-badge admin-badge">Team leader</span>
                ) : (
                  <span className="role-badge member-badge">Member</span>
                )}
                {currentUser?.role === "super_admin" &&
                  user.role !== "super_admin" && (
                  <>
                    <button
                      className="subtle-button"
                      type="button"
                      disabled={pendingAction === `role-${user.id}`}
                      onClick={() => handleRoleChange(user)}
                    >
                      {pendingAction === `role-${user.id}`
                        ? "Saving..."
                        : user.role === "team_leader"
                          ? "Make member"
                          : "Make team leader"}
                    </button>
                    <button
                      className="danger-button"
                      type="button"
                      disabled={pendingAction === `user-${user.id}`}
                      onClick={() => handleDeleteUser(user)}
                    >
                      {pendingAction === `user-${user.id}`
                        ? "Removing..."
                        : "Remove account"}
                    </button>
                  </>
                )}
              </div>
            </article>
          ))}
        </div>
        <Pagination
          pagination={userPagination}
          onPageChange={handleUserPageChange}
        />
        </section>
      )}

      {showingTasks && (
        <section className="admin-panel all-tasks-section" id="all-tasks">
        <div className="section-title">
          <div>
            <p className="eyebrow">WORK OVERVIEW</p>
            <h2>All tasks</h2>
          </div>
          <span className="section-count">
            {taskPagination?.total ?? 0} tasks
          </span>
        </div>
        {tasks.length === 0 ? (
          <p className="empty-state">
            {error
              ? "Team tasks are unavailable."
              : "No tasks yet. Create the first team task above."}
          </p>
        ) : (
          <div className="admin-task-list">
            <div className="admin-task-table-header">
              <span>Task</span>
              <span>Created by</span>
              <span>Assigned to</span>
              <span>Actions</span>
            </div>
            {tasks.map((task) => {
              const selected =
                assigneeEdits[task.id] ?? String(task.assignee_id || "");
              return (
                <article className="admin-task-row" key={task.id}>
                  <div className="admin-task-details">
                    <span className={`task-status${task.completed ? " is-complete" : ""}`}>
                      {task.completed ? "Completed" : "In progress"}
                    </span>
                    <h3>{task.title}</h3>
                    <PriorityBadge priority={task.priority} />
                    <p>{task.description || "No description"}</p>
                    {task.deadline && (
                      <span className="task-meta">
                        Deadline {task.deadline}
                      </span>
                    )}
                  </div>
                  <div className="admin-task-person">
                    <span className="admin-task-person-label">Created by</span>
                    <strong>
                      {task.owner?.name || `User ${task.owner_id}`}
                    </strong>
                  </div>
                  <div className="admin-task-person">
                    <span className="admin-task-person-label">Assigned to</span>
                    <strong>{task.assignee?.name || "Unassigned"}</strong>
                  </div>
                  <div className="admin-task-actions">
                    <label>
                      Assignee
                      <select
                        value={selected}
                        onChange={(event) =>
                          setAssigneeEdits((previous) => ({
                            ...previous,
                            [task.id]: event.target.value,
                          }))
                        }
                      >
                        <option value="">Unassigned</option>
                        {currentUser && (
                          <option value={currentUser.id}>Me (you)</option>
                        )}
                        {assignableUsers
                          .filter((user) => user.id !== task.owner_id)
                          .map((user) => (
                            <option key={user.id} value={user.id}>
                              {user.name}
                            </option>
                          ))}
                      </select>
                    </label>
                    <button
                      type="button"
                      disabled={pendingAction === `assign-${task.id}`}
                      onClick={() => handleAssignTask(task)}
                    >
                      {pendingAction === `assign-${task.id}` ? "Saving..." : "Save"}
                    </button>
                    <button
                      className="danger-button"
                      type="button"
                      disabled={pendingAction === `delete-${task.id}`}
                      onClick={() => handleDeleteTask(task)}
                    >
                      {pendingAction === `delete-${task.id}` ? "Deleting..." : "Delete"}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
        <Pagination
          pagination={taskPagination}
          onPageChange={handleTaskPageChange}
        />
        </section>
      )}
      {confirmation && (
        <ConfirmDialog
          title={confirmation.kind === "user" ? "Remove account?" : "Delete task?"}
          message={
            confirmation.kind === "user"
              ? `Permanently remove ${confirmation.item.name}? Their tasks will be preserved and reassigned as needed.`
              : `Delete "${confirmation.item.title}" for everyone?`
          }
          confirmLabel={confirmation.kind === "user" ? "Yes, remove" : "Yes, delete"}
          isBusy={
            pendingAction ===
            `${confirmation.kind === "user" ? "user" : "delete"}-${confirmation.item.id}`
          }
          onConfirm={handleConfirmAction}
          onCancel={() => setConfirmation(null)}
        />
      )}
    </main>
  );
}

export default Admin;
