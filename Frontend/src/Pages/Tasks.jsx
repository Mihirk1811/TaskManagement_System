
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  getTasks,
  deleteTask,
  patchTask,
} from "../Services/taskservice";
import { getCurrentUser } from "../Services/userservice";
import { getApiErrorMessage } from "../Services/api";
import Pagination from "../components/Pagination";
import PriorityBadge from "../components/PriorityBadge";

function Tasks() {
  const [page, setPage] = useState(1);
  const [reload, setReload] = useState(0);
  const [tasks, setTasks] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [currentUserId, setCurrentUserId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [pendingTaskId, setPendingTaskId] = useState(null);

  const handleDelete = async (taskId) => {
    setError("");
    setLoading(true);
    setPendingTaskId(taskId);
    try {
      await deleteTask(taskId);
      if (tasks.length === 1 && page > 1) {
        setPage((previousPage) => previousPage - 1);
      } else {
        setReload((previousReload) => previousReload + 1);
      }
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, "Unable to delete task"));
    } finally {
      setPendingTaskId(null);
    }
  };

  const handlePageChange = (nextPage) => {
    setLoading(true);
    setPage(nextPage);
  };

  const handleToggleCompleted = async (task) => {
    setError("");
    setPendingTaskId(task.id);
    try {
      const updatedTask = await patchTask(task.id, {
        completed: !task.completed,
      });
      setTasks((previousTasks) =>
        previousTasks.map((previousTask) =>
          previousTask.id === task.id ? updatedTask : previousTask
        )
      );
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, "Unable to update task"));
    } finally {
      setPendingTaskId(null);
    }
  };

  useEffect(() => {
    let cancelled = false;

    Promise.all([
      getTasks({ page, scope: "dashboard_mine" }),
      getCurrentUser(),
    ])
      .then(([data, currentUser]) => {
        if (!cancelled) {
          setTasks(data.items);
          setPagination(data);
          setCurrentUserId(currentUser.id);
        }
      })
      .catch((requestError) => {
        if (!cancelled) {
          setError(
            requestError.response?.data?.detail || "Unable to fetch tasks"
          );
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [page, reload]);

  if (loading) {
    return <div className="loading-state" role="status">Loading tasks...</div>;
  }

  return (
    <div className="tasks-container">
      <header className="tasks-page-heading">
        <div>
          <p className="eyebrow">PERSONAL WORKSPACE</p>
          <h1>My Tasks</h1>
          <p>Keep track of work assigned to you and tasks you created.</p>
        </div>
        <Link className="dashboard-action" to="/create-task" state={{ from: "/tasks" }}>
          <span aria-hidden="true">+</span>
          Create task
        </Link>
      </header>

      {error && <p className="error" role="alert">{error}</p>}

      {tasks.length === 0 ? (
        <div className="task-page-empty" role="status">
          <span className="task-empty-icon" aria-hidden="true">✓</span>
          <h2>No tasks yet</h2>
          <p>Your tasks will show up here once they're assigned or created.</p>
          <Link className="dashboard-action" to="/create-task" state={{ from: "/tasks" }}>
            Create your first task
          </Link>
        </div>
      ) : (
        <div className="task-list">
          {tasks.map((task) => (
            <article className="task-card" key={task.id}>
              <div className="task-card-heading">
                <h2>{task.title}</h2>
                <PriorityBadge priority={task.priority} />
              </div>
              <div className="task-card-badges">
                <span className={`task-status${task.completed ? " is-complete" : ""}`}>
                  {task.completed ? "Completed" : "In progress"}
                </span>
                {task.deadline && (
                  <span className="task-deadline">Due {task.deadline}</span>
                )}
              </div>
              <p className="task-card-description">{task.description || "No description provided."}</p>
              <p className="task-card-assignment">
                <span>Assigned to</span>
                <strong>{task.assignee?.name || "Unassigned"}</strong>
              </p>
              <div className="task-card-actions">
                <button
                  type="button"
                  onClick={() => handleToggleCompleted(task)}
                  disabled={pendingTaskId === task.id}
                >
                  {pendingTaskId === task.id
                    ? "Saving..."
                    : task.completed
                      ? "Reopen task"
                      : "Mark complete"}
                </button>
                {task.owner_id === currentUserId && (
                  <button
                    className="task-delete-button"
                    type="button"
                    onClick={() => handleDelete(task.id)}
                    disabled={pendingTaskId === task.id}
                  >
                    {pendingTaskId === task.id ? "Saving..." : "Delete task"}
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      )}

      <Pagination pagination={pagination} onPageChange={handlePageChange} />
    </div>
  );
}

export default Tasks;
