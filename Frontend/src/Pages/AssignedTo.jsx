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
      <h1>Assigned to</h1>
      <p>Tasks you assigned and the team members responsible for them.</p>
      <Link className="dashboard-action" to="/create-task" state={{ from: "/assigned-to" }}>
        Create task
      </Link>

      {error && <p className="error" role="alert">{error}</p>}

      {tasks.length === 0 ? (
        <p>No tasks assigned to others yet.</p>
      ) : (
        <div className="task-list">
          {tasks.map((task) => (
            <article className="task-card" key={task.id}>
              <h3>{task.title}</h3>
              <PriorityBadge priority={task.priority} />
              <p>{task.description || "No description"}</p>
              <p>Assigned to: {task.assignee?.name || "Unknown team member"}</p>
              {task.deadline && <p>Deadline: {task.deadline}</p>}
              <span className={`task-status${task.completed ? " is-complete" : ""}`}>
                {task.completed ? "Completed" : "Pending"}
              </span>
            </article>
          ))}
        </div>
      )}
      <Pagination pagination={pagination} onPageChange={handlePageChange} />
    </main>
  );
}

export default AssignedTo;
