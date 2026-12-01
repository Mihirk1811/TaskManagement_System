function ConfirmDialog({
  title,
  message,
  confirmLabel,
  isBusy,
  onConfirm,
  onCancel,
}) {
  const handleKeyDown = (event) => {
    if (event.key === "Escape" && !isBusy) {
      onCancel();
    }
  };

  return (
    <div className="confirm-overlay">
      <section
        className="confirm-dialog"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="confirm-dialog-title"
        aria-describedby="confirm-dialog-message"
        onKeyDown={handleKeyDown}
      >
        <h2 id="confirm-dialog-title">{title}</h2>
        <p id="confirm-dialog-message">{message}</p>
        <div className="confirm-actions">
          <button
            className="subtle-button"
            type="button"
            disabled={isBusy}
            onClick={onCancel}
            autoFocus
          >
            No
          </button>
          <button
            className="danger-button"
            type="button"
            disabled={isBusy}
            onClick={onConfirm}
          >
            {isBusy ? "Working..." : confirmLabel}
          </button>
        </div>
      </section>
    </div>
  );
}

export default ConfirmDialog;
