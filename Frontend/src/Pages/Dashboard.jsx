
import { useEffect, useState } from "react";
import { getTasks } from "../Services/taskservice";
import { Link } from "react-router-dom";
import { getApiErrorMessage } from "../Services/api";
import { useAuth } from "../context/Authcontext.js";

function TaskActivityPanel({
  title,
  tasks,
  currentUser,
  viewAllPath,
  emptyMessage,
}) {
  return (
    <section className="activity-panel" aria-label={title}>
      <div className="activity-heading">
        <div>
          <p className="eyebrow">TASKS</p>
          <h2>{title}</h2>
        </div>
        <Link to={viewAllPath}>View all</Link>
      </div>
      {tasks.length === 0 ? (
        <p className="empty-state">{emptyMessage}</p>
      ) : (
        <div className="activity-list">
          {tasks.map((task) => {
            const assigner =
              task.owner_id === currentUser?.id
                ? `${currentUser.name} (you)`
                : task.owner?.name || "A team leader";
            const recipient =
              task.assignee_id === currentUser?.id
                ? "you"
                : task.assignee?.name || "a team member";

            return (
              <article className="activity-item" key={task.id}>
                <span className="activity-marker" aria-hidden="true">T</span>
                <div className="activity-details">
                  <h3>{task.title}</h3>
                  <p>
                    {task.assignee_id
                      ? `${assigner} assigned this task to ${recipient}.`
                      : `Created by ${assigner}; not assigned yet.`}
                  </p>
                </div>
                <span
                  className={`task-status${task.completed ? " is-complete" : ""}`}
                >
                  {task.completed ? "Completed" : "Pending"}
                </span>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}

function Dashboard() {
  const { currentUser, isAdmin } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [taskSummary, setTaskSummary] = useState({
    total: 0,
    completed: 0,
    pending: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    Promise.all([
      getTasks({ pageSize: 1 }),
      getTasks({ pageSize: 6, scope: "dashboard_mine" }),
      isAdmin
        ? getTasks({ pageSize: 6, scope: "dashboard_team" })
        : Promise.resolve({ items: [] }),
    ])
      .then(([summary, mine, team]) => {
        if (!cancelled) {
          setTaskSummary({
            total: summary.total,
            completed: summary.completed_count,
            pending: summary.in_progress_count,
          });
          setTasks([...mine.items, ...team.items]);
        }
      })
      .catch((requestError) => {
        if (!cancelled) {
          setError(getApiErrorMessage(requestError, "Unable to load tasks"));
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
  }, [isAdmin]);

  const { total, completed, pending } = taskSummary;
  const myTasks = tasks
    .filter(
      (task) =>
        task.assignee_id === currentUser?.id ||
        (task.owner_id === currentUser?.id &&
          (task.assignee_id === null || task.assignee_id === undefined))
    )
    .slice(0, 6);
  const teamTasks = tasks
    .filter(
      (task) =>
        task.owner_id === currentUser?.id &&
        task.assignee_id !== null &&
        task.assignee_id !== undefined &&
        task.assignee_id !== currentUser?.id
    )
    .slice(0, 6);

  return (
    <div className="dashboard">
      <div className="dashboard-heading">
        <div>
          <h1>Task dashboard</h1>
          <p>Keep track of work you own and tasks assigned to you.</p>
        </div>
        <Link
          className="dashboard-action"
          to="/create-task"
          state={{ from: "/dashboard" }}
        >
          + New task
        </Link>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p role="status">Updating your dashboard...</p>}

      <div className="stats">

        <div className="stat-card">
          <h3>Total Tasks</h3>
          <h2>{total}</h2>
        </div>

        <div className="stat-card">
          <h3>Completed Tasks</h3>
          <h2>{completed}</h2>
        </div>

        <div className="stat-card">
          <h3>Pending Tasks</h3>
          <h2>{pending}</h2>
        </div>

      </div>

      <TaskActivityPanel
        title="My tasks"
        tasks={myTasks}
        currentUser={currentUser}
        viewAllPath="/tasks"
        emptyMessage="No tasks have been created or assigned to you yet."
      />

      {isAdmin && (
        <TaskActivityPanel
          title="Team tasks assigned"
          tasks={teamTasks}
          currentUser={currentUser}
          viewAllPath="/admin/tasks#all-tasks"
          emptyMessage="You haven't assigned any tasks to teammates yet."
        />
      )}

    </div>
  );
}

export default Dashboard;
