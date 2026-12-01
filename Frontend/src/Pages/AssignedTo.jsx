import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { getTasks } from "../Services/taskservice";
import { getApiErrorMessage } from "../Services/api";
import { useAuth } from "../context/Authcontext.js";

function AssignedTo() {
  const { currentUser } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    getTasks()
      .then((data) => {
        if (!cancelled) {
          setTasks(data);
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
  }, []);

  const assignedTasks = tasks.filter(
    (task) => task.owner_id === currentUser?.id && task.assignee_id !== null
  );

  if (loading) {
    return <div className="loading-state" role="status">Loading assigned tasks...</div>;
  }

  return (
    <main className="tasks-container">
      <h1>Assigned to</h1>
      <p>Tasks you assigned and the team members responsible for them.</p>
      <Link to="/create-task" state={{ from: "/assigned-to" }}>
        Create task
      </Link>

      {error && <p className="error" role="alert">{error}</p>}

      {assignedTasks.length === 0 ? (
        <p>No tasks assigned to others yet.</p>
      ) : (
        <div className="task-list">
          {assignedTasks.map((task) => (
            <article className="task-card" key={task.id}>
              <h3>{task.title}</h3>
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
    </main>
  );
}

export default AssignedTo;
