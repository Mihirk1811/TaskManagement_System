import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  createAssignedTask,
  createTaskForAllUsers,
} from "../Services/adminservice";
import { createTask } from "../Services/taskservice";
import { getApiErrorMessage } from "../Services/api";
import { getLocalDateInputValue } from "../Services/date";
import { getAssignableUsers } from "../Services/userservice";
import { useAuth } from "../context/Authcontext.js";

function CreateTask() {
  const { currentUser, isAdmin } = useAuth();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [deadline, setDeadline] = useState("");
  const [priority, setPriority] = useState("medium");
  const [assigneeId, setAssigneeId] = useState("");
  const [assignees, setAssignees] = useState([]);
  const [assigneeStatus, setAssigneeStatus] = useState("idle");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const minimumDeadline = getLocalDateInputValue();
  const assigneesLoading = isAdmin && assigneeStatus === "idle";
  const requestedReturnTo = location.state?.from;
  const returnTo =
    typeof requestedReturnTo === "string" &&
    requestedReturnTo.startsWith("/") &&
    requestedReturnTo !== "/create-task"
      ? requestedReturnTo
      : "/tasks";

  useEffect(() => {
    if (!isAdmin) {
      return undefined;
    }

    let cancelled = false;

    getAssignableUsers()
      .then((users) => {
        if (!cancelled) {
          setAssignees(users);
          setAssigneeStatus("loaded");
        }
      })
      .catch((requestError) => {
        if (!cancelled) {
          setError(
            getApiErrorMessage(requestError, "Unable to load team members")
          );
          setAssigneeStatus("error");
        }
      });

    return () => {
      cancelled = true;
    };
  }, [isAdmin]);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (isAdmin && !assigneeId) {
      setError("Choose a team member, yourself, or everyone.");
      return;
    }

    const assignedUserId =
      assigneeId === "me" ? currentUser?.id : Number(assigneeId);
    if (isAdmin && assigneeId !== "all" && !assignedUserId) {
      setError("Unable to identify the selected assignee. Please try again.");
      return;
    }

    setSubmitting(true);

    try {
      const taskData = {
        title,
        description: description || null,
        deadline: deadline || null,
        priority,
      };

      if (isAdmin) {
        if (assigneeId === "all") {
          await createTaskForAllUsers(taskData);
        } else {
          await createAssignedTask({
            ...taskData,
            assignee_id: assignedUserId,
          });
        }
      } else {
        await createTask(taskData);
      }

      navigate(returnTo, { replace: true });
    } catch (requestError) {
      setError(getApiErrorMessage(requestError, "Unable to create task"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="login-container">
      <form className="login-form create-task-form" onSubmit={handleSubmit}>
        <Link
          className="form-close"
          to={returnTo}
          replace
          aria-label="Close task creation"
          title="Close"
        >
          ×
        </Link>
        <h1>Create a task</h1>
        <p>
          {isAdmin
            ? "Create a task and assign it to yourself or your team."
            : "Add a task to your list."}
        </p>

        <label htmlFor="task-title">Title</label>
        <input
          id="task-title"
          type="text"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          required
        />

        <label htmlFor="task-description">Description</label>
        <textarea
          id="task-description"
          rows="4"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
        />

        <label htmlFor="task-deadline">Deadline</label>
        <input
          id="task-deadline"
          type="date"
          min={minimumDeadline}
          value={deadline}
          onChange={(event) => setDeadline(event.target.value)}
        />

        <label htmlFor="task-priority">Priority</label>
        <select
          id="task-priority"
          value={priority}
          onChange={(event) => setPriority(event.target.value)}
        >
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
        </select>

        {isAdmin && (
          <>
            <label htmlFor="task-assignee">Assign to</label>
            <select
              id="task-assignee"
              value={assigneeId}
              onChange={(event) => setAssigneeId(event.target.value)}
              disabled={assigneesLoading}
              required
            >
              <option value="">
                {assigneesLoading
                  ? "Loading team members..."
                  : "Choose who should get the task"}
              </option>
              <option value="me">Me (you)</option>
              <option value="all">Everyone else (one copy per person)</option>
              {assignees.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.name}
                </option>
              ))}
            </select>
            {!assigneesLoading && assignees.length === 0 && !error && (
              <p className="form-hint">
                No other team members are available. You can still assign this
                task to yourself.
              </p>
            )}
          </>
        )}

        {error && <p className="error" role="alert">{error}</p>}

        <button
          type="submit"
          disabled={
            submitting ||
            (isAdmin && assigneesLoading)
          }
          aria-busy={submitting}
        >
          {submitting ? "Saving..." : "Create task"}
        </button>
        <p>
          <Link to={returnTo} replace>Back</Link>
        </p>
      </form>
    </main>
  );
}

export default CreateTask;