import VideoCard from './VideoCard'

export default function VideoGrid({
  items,
  loading,
  error,
  onRetry,
  onSelect,
  bookmarkedIds,
  onToggleBookmark,
}) {
  if (loading) {
    return (
      <div className="video-grid">
        {Array.from({ length: 12 }).map((_, i) => (
          <div className="skeleton-card" key={i}>
            <div className="skeleton-thumb" />
            <div className="skeleton-line" />
            <div className="skeleton-line short" />
          </div>
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <div className="state-box error">
        <p>Failed to load videos: {error}</p>
        {onRetry && (
          <button type="button" className="btn-primary" onClick={onRetry}>
            Retry
          </button>
        )}
      </div>
    )
  }

  if (!items || items.length === 0) {
    return (
      <div className="state-box">
        <p>No videos found for this filter. Try another keyword or source.</p>
      </div>
    )
  }

  return (
    <div className="video-grid">
      {items.map((video) => (
        <VideoCard
          key={video.id}
          video={video}
          onSelect={onSelect}
          isBookmarked={bookmarkedIds ? bookmarkedIds.has(video.id) : false}
          onToggleBookmark={onToggleBookmark}
        />
      ))}
    </div>
  )
}
