export default function Pagination({ page, totalPages, hasMore, onPageChange }) {
  return (
    <div className="pagination">
      <button
        type="button"
        className="page-btn"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
      >
        ← Previous
      </button>
      <span className="page-indicator">
        Page {page}
        {totalPages ? ` of ${totalPages.toLocaleString()}` : ''}
      </span>
      <button
        type="button"
        className="page-btn"
        disabled={!hasMore}
        onClick={() => onPageChange(page + 1)}
      >
        Next →
      </button>
    </div>
  )
}
