import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { createAssignedTask } from "../Services/adminservice";
import { createTask } from "../Services/taskservice";
import { getApiErrorMessage } from "../Services/api";
import { getLocalDateInputValue } from "../Services/date";
import { getAssignableUsers } from "../Services/userservice";
import { useAuth } from "../context/Authcontext.js";

function CreateTask() {
  const { isAdmin } = useAuth();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [deadline, setDeadline] = useState("");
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
      setError("Choose a team member to assign this task to.");
      return;
    }

    setSubmitting(true);

    try {
      const taskData = {
        title,
        description: description || null,
        deadline: deadline || null,
      };

      if (isAdmin) {
        await createAssignedTask({
          ...taskData,
          assignee_id: Number(assigneeId),
        });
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
            ? "Create a task and assign it to a team member."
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

        {isAdmin && (
          <>
            <label htmlFor="task-assignee">Assign to</label>
            <select
              id="task-assignee"
              value={assigneeId}
              onChange={(event) => setAssigneeId(event.target.value)}
              disabled={assigneesLoading || assignees.length === 0}
              required
            >
              <option value="">
                {assigneesLoading
                  ? "Loading team members..."
                  : "Select a team member"}
              </option>
              {assignees.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.name}
                </option>
              ))}
            </select>
            {!assigneesLoading && assignees.length === 0 && !error && (
              <p className="form-hint">
                No team members are available to assign this task to.
              </p>
            )}
          </>
        )}

        {error && <p className="error" role="alert">{error}</p>}

        <button
          type="submit"
          disabled={
            submitting ||
            (isAdmin && (assigneesLoading || assignees.length === 0))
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