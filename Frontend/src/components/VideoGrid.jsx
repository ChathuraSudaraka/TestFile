import { useEffect, useState } from 'react'
import VideoCard from './VideoCard'

const INITIAL_BATCH = 18

export default function VideoGrid({
  items,
  loading,
  error,
  onRetry,
  onSelect,
  bookmarkedIds,
  onToggleBookmark,
}) {
  const [visibleCount, setVisibleCount] = useState(INITIAL_BATCH)

  useEffect(() => {
    setVisibleCount(INITIAL_BATCH)
  }, [items?.length === 0])

  if (loading && (!items || items.length === 0)) {
    return (
      <div className="video-grid">
        {Array.from({ length: 9 }).map((_, i) => (
          <div className="skeleton-card" key={i}>
            <div className="skeleton-thumb" />
            <div className="skeleton-line" />
            <div className="skeleton-line short" />
          </div>
        ))}
      </div>
    )
  }

  if (error && (!items || items.length === 0)) {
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

  const visibleItems = items.slice(0, visibleCount)
  const remaining = items.length - visibleItems.length

  return (
    <>
      <div className="video-grid">
        {visibleItems.map((video) => (
          <VideoCard
            key={video.id}
            video={video}
            onSelect={onSelect}
            isBookmarked={bookmarkedIds ? bookmarkedIds.has(video.id) : false}
            onToggleBookmark={onToggleBookmark}
          />
        ))}
      </div>

      {remaining > 0 && (
        <div className="load-more-wrap">
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setVisibleCount((c) => c + INITIAL_BATCH)}
          >
            Show {Math.min(INITIAL_BATCH, remaining)} more ({remaining} left on this page)
          </button>
        </div>
      )}
    </>
  )
}
