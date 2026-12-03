function Pagination({ pagination, onPageChange }) {
  if (!pagination || pagination.total === 0) {
    return null;
  }

  const firstItem = (pagination.page - 1) * pagination.page_size + 1;
  const lastItem = Math.min(
    pagination.page * pagination.page_size,
    pagination.total
  );
  const pageCount = Math.max(pagination.total_pages, 1);

  return (
    <nav className="pagination" aria-label="Pagination">
      <span>
        Showing {firstItem}-{lastItem} of {pagination.total}
      </span>
      <div className="pagination-controls">
        <button
          type="button"
          onClick={() => onPageChange(pagination.page - 1)}
          disabled={pagination.page <= 1}
          aria-label="Previous page"
        >
          Previous
        </button>
        <span aria-live="polite">
          Page {pagination.page} of {pageCount}
        </span>
        <button
          type="button"
          onClick={() => onPageChange(pagination.page + 1)}
          disabled={pagination.page >= pagination.total_pages}
          aria-label="Next page"
        >
          Next
        </button>
      </div>
    </nav>
  );
}

export default Pagination;
