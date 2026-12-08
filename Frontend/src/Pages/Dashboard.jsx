
import { memo, useCallback, useEffect, useMemo, useState } from "react";
import { getTasks, patchTask } from "../Services/taskservice";
import { Link } from "react-router-dom";
import { CalendarDays, Plus } from "lucide-react";
import { getApiErrorMessage } from "../Services/api";
import { useAuth } from "../context/Authcontext.js";
import PriorityBadge from "../components/PriorityBadge";

const TaskActivityPanel = memo(function TaskActivityPanel({
  title,
  tasks,
  currentUser,
  viewAllPath,
  emptyMessage,
  onToggleCompleted,
  pendingTaskId,
}) {
  const [filter, setFilter] = useState("all");
  const taskCounts = useMemo(
    () => ({
      all: tasks.length,
      pending: tasks.filter((task) => !task.completed).length,
      completed: tasks.filter((task) => task.completed).length,
    }),
    [tasks]
  );
  const filteredTasks = useMemo(
    () =>
      tasks.filter((task) => {
        if (filter === "pending") {
          return !task.completed;
        }
        if (filter === "completed") {
          return task.completed;
        }
        return true;
      }),
    [filter, tasks]
  );
  const filterLabel = filter === "pending" ? "in progress" : filter;

  return (
    <section className="activity-panel" aria-label={title}>
      <div className="activity-heading">
        <div>
          <p className="eyebrow">TASKS</p>
          <h2>{title}</h2>
        </div>
        <Link to={viewAllPath}>View all</Link>
      </div>
      <div className="task-filter-tabs" role="group" aria-label={`${title} status filter`}>
        {[
          ["all", "All"],
          ["pending", "In progress"],
          ["completed", "Completed"],
        ].map(([value, label]) => {
          return (
            <button
              className={filter === value ? "is-selected" : ""}
              type="button"
              key={value}
              aria-pressed={filter === value}
              onClick={() => setFilter(value)}
            >
              {label} ({taskCounts[value]})
            </button>
          );
        })}
      </div>
      {tasks.length === 0 ? (
        <div className="task-empty-state" role="status">
          <span className="task-empty-icon" aria-hidden="true">✓</span>
          <div>
            <h3>Nothing on your list yet</h3>
            <p>{emptyMessage}</p>
          </div>
        </div>
      ) : filteredTasks.length === 0 ? (
        <div className="task-empty-state" role="status">
          <span className="task-empty-icon" aria-hidden="true">✓</span>
          <div>
            <h3>No {filterLabel} tasks</h3>
            <p>Try another filter to see more of your work.</p>
          </div>
        </div>
      ) : (
        <div className="activity-list">
          {filteredTasks.map((task) => {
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
                <button
                  className={`task-checkbox${task.completed ? " is-checked" : ""}`}
                  type="button"
                  aria-label={task.completed ? `Reopen ${task.title}` : `Mark ${task.title} complete`}
                  aria-pressed={task.completed}
                  disabled={pendingTaskId === task.id}
                  onClick={() => onToggleCompleted(task)}
                >
                  {task.completed && (
                    <svg viewBox="0 0 16 16" aria-hidden="true">
                      <path d="m3 8 3.2 3.2L13 4.5" />
                    </svg>
                  )}
                </button>
                <div className="activity-details">
                  <h3>{task.title}</h3>
                  {task.description && <p>{task.description}</p>}
                  <p className="activity-assignment">
                    {task.assignee_id
                      ? `${assigner} assigned to ${recipient}.`
                      : `Created by ${assigner}; not assigned yet.`}
                  </p>
                </div>
                <div className="activity-meta">
                  <PriorityBadge priority={task.priority} />
                  {task.deadline && (
                    <span className="activity-deadline">{task.deadline}</span>
                  )}
                  <span className={`task-status${task.completed ? " is-complete" : ""}`}>
                    {task.completed ? "Completed" : "In progress"}
                  </span>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
});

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
  const [pendingTaskId, setPendingTaskId] = useState(null);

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

  const handleToggleCompleted = useCallback(async (task) => {
    setError("");
    setPendingTaskId(task.id);
    try {
      const updatedTask = await patchTask(task.id, {
        completed: !task.completed,
      });
      setTasks((previousTasks) =>
        previousTasks.map((item) => item.id === task.id ? updatedTask : item)
      );
      setTaskSummary((previousSummary) => {
        const completedDelta = updatedTask.completed ? 1 : -1;
        return {
          ...previousSummary,
          completed: previousSummary.completed + completedDelta,
          pending: previousSummary.pending - completedDelta,
        };
      });
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, "Unable to update task"));
    } finally {
      setPendingTaskId(null);
    }
  }, []);

  const { total, completed, pending } = taskSummary;
  const today = new Intl.DateTimeFormat(undefined, {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(new Date());
  const myTasks = useMemo(
    () =>
      tasks
        .filter(
          (task) =>
            task.assignee_id === currentUser?.id ||
            (task.owner_id === currentUser?.id &&
              (task.assignee_id === null || task.assignee_id === undefined))
        )
        .slice(0, 6),
    [tasks, currentUser?.id]
  );
  const teamTasks = useMemo(
    () =>
      tasks
        .filter(
          (task) =>
            task.owner_id === currentUser?.id &&
            task.assignee_id !== null &&
            task.assignee_id !== undefined &&
            task.assignee_id !== currentUser?.id
        )
        .slice(0, 6),
    [tasks, currentUser?.id]
  );

  return (
    <div className="dashboard">
      <div className="dashboard-heading">
        <div className="dashboard-welcome">
          <p className="eyebrow">YOUR WORKSPACE</p>
          <h1>Welcome back, {currentUser?.name || "there"}!</h1>
          <p>Here's what's happening with your work today.</p>
          <span className="dashboard-date">
            <CalendarDays size={16} aria-hidden="true" />
            {today}
          </span>
        </div>
        <Link
          className="dashboard-action"
          to="/create-task"
          state={{ from: "/dashboard" }}
        >
          <Plus size={18} strokeWidth={2.5} aria-hidden="true" />
          <span>New task</span>
        </Link>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p role="status">Updating your dashboard...</p>}

      <div className="stats">

        <div className="stat-card">
          <span className="stat-card-icon total-icon" aria-hidden="true">✓</span>
          <div>
            <h3>Total Tasks</h3>
            <h2>{total}</h2>
          </div>
        </div>

        <div className="stat-card">
          <span className="stat-card-icon pending-icon" aria-hidden="true">◷</span>
          <div>
            <h3>In Progress</h3>
            <h2>{pending}</h2>
          </div>
        </div>

        <div className="stat-card">
          <span className="stat-card-icon completed-icon" aria-hidden="true">✓</span>
          <div>
            <h3>Completed Tasks</h3>
            <h2>{completed}</h2>
          </div>
        </div>

      </div>

      <TaskActivityPanel
        title="My tasks"
        tasks={myTasks}
        currentUser={currentUser}
        viewAllPath="/tasks"
        emptyMessage="No tasks have been created or assigned to you yet."
        onToggleCompleted={handleToggleCompleted}
        pendingTaskId={myTasks.some((task) => task.id === pendingTaskId) ? pendingTaskId : null}
      />

      {isAdmin && (
        <TaskActivityPanel
          title="Team tasks assigned"
          tasks={teamTasks}
          currentUser={currentUser}
          viewAllPath="/admin/tasks#all-tasks"
          emptyMessage="You haven't assigned any tasks to teammates yet."
          onToggleCompleted={handleToggleCompleted}
          pendingTaskId={teamTasks.some((task) => task.id === pendingTaskId) ? pendingTaskId : null}
        />
      )}

    </div>
  );
}

export default Dashboard;
