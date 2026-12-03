const priorityLabels = {
  low: "Low",
  medium: "Medium",
  high: "High",
};

function PriorityBadge({ priority = "medium" }) {
  const label = priorityLabels[priority] || priorityLabels.medium;

  return (
    <span className={`priority-badge priority-${priorityLabels[priority] ? priority : "medium"}`}>
      {label}
    </span>
  );
}

export default PriorityBadge;
