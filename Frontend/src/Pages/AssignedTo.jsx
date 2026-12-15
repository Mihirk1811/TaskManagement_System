import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { getTasks } from "../Services/taskservice";
import { getApiErrorMessage } from "../Services/api";
import Pagination from "../components/Pagination";
import PriorityBadge from "../components/PriorityBadge";

function AssignedTo() {
  const [page, setPage] = useState(1);
  const [tasks, setTasks] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const handlePageChange = (nextPage) => {
    setLoading(true);
    setPage(nextPage);
  };

  useEffect(() => {
    let cancelled = false;

    getTasks({ page, scope: "assigned_by_me" })
      .then((data) => {
        if (!cancelled) {
          setTasks(data.items);
          setPagination(data);
        }
      })
      .catch((requestError) => {
        if (!cancelled) {
          setError(getApiErrorMessage(requestError, "Unable to load assigned tasks"));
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
  }, [page]);

  if (loading) {
    return <div className="loading-state" role="status">Loading assigned tasks...</div>;
  }

  return (
    <main className="tasks-container">
      <header className="tasks-page-heading">
        <div>
          <p className="eyebrow">TEAM WORKSPACE</p>
          <h1>Assigned to</h1>
          <p>Tasks you assigned and the team members responsible for them.</p>
        </div>
        <Link className="dashboard-action" to="/create-task" state={{ from: "/assigned-to" }}>
          <span aria-hidden="true">+</span>
          Create task
        </Link>
      </header>

      {error && <p className="error" role="alert">{error}</p>}

      {tasks.length === 0 ? (
        <div className="task-page-empty" role="status">
          <span className="task-empty-icon" aria-hidden="true">✓</span>
          <h2>No team tasks yet</h2>
          <p>Tasks you assign to teammates will appear here.</p>
          <Link className="dashboard-action" to="/create-task" state={{ from: "/assigned-to" }}>
            Assign a task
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
                <strong>{task.assignee?.name || "Unknown team member"}</strong>
              </p>
            </article>
          ))}
        </div>
      )}
      <Pagination pagination={pagination} onPageChange={handlePageChange} />
    </main>
  );
}

export default AssignedTo;
