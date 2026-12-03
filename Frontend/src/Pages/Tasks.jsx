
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

      <h1>My Tasks</h1>
      <Link className="dashboard-action" to="/create-task" state={{ from: "/tasks" }}>
        Create task
      </Link>

      {error && <p className="error" role="alert">{error}</p>}

      {tasks.length === 0 ? (
        <p>No tasks yet.</p>
      ) : (

        <div className="task-list">

          {tasks.map((task) => (

            <div className="task-card" key={task.id}>

              <h3>{task.title}</h3>
              <PriorityBadge priority={task.priority} />

              <p>{task.description}</p>
              {task.deadline && <p>Deadline: {task.deadline}</p>}

              <span className={`task-status${task.completed ? " is-complete" : ""}`}>
                {task.completed ? "Completed" : "Pending"}
              </span>

              <p>
                Assigned to: {task.assignee?.name || "Unassigned"}
              </p>

              <button
                onClick={() => handleToggleCompleted(task)}
                disabled={pendingTaskId === task.id}
              >
                {pendingTaskId === task.id
                  ? "Saving..."
                  : task.completed
                    ? "Reopen"
                    : "Mark complete"}
              </button>

              {task.owner_id === currentUserId && (
                <button
                  onClick={() => handleDelete(task.id)}
                  disabled={pendingTaskId === task.id}
                >
                  {pendingTaskId === task.id ? "Saving..." : "Delete"}
                </button>
              )}

            </div>

          ))}

        </div>

      )}

      <Pagination pagination={pagination} onPageChange={handlePageChange} />
    </div>
  );
}

export default Tasks;
