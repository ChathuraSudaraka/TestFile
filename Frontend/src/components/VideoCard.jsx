import { memo, useState } from 'react'

function VideoCard({ video, onSelect, isBookmarked, onToggleBookmark }) {
  const [imgBroken, setImgBroken] = useState(false)
  const pillText = [video.source, video.duration].filter(Boolean).join(' · ')

  const handleBookmarkClick = (e) => {
    e.stopPropagation()
    if (onToggleBookmark) onToggleBookmark(video)
  }

  return (
    <article
      className="video-card"
      role="button"
      tabIndex={0}
      onClick={() => onSelect(video)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          onSelect(video)
        }
      }}
    >
      <div className="thumb-wrap">
        {video.thumb && !imgBroken ? (
          <img
            src={video.thumb}
            alt={video.title}
            loading="lazy"
            decoding="async"
            referrerPolicy="no-referrer"
            onError={() => setImgBroken(true)}
          />
        ) : (
          <div className={`thumb-fallback thumb-fallback-${(video.source || 'default').toLowerCase()}`}>
            <span className="thumb-fallback-label">{video.source || 'Video'}</span>
          </div>
        )}
        <div className="thumb-gradient" />

        <div className="thumb-top-row">
          {pillText ? (
            <span className="media-pill">
              <span className="media-pill-dot" />
              {pillText}
            </span>
          ) : (
            <span />
          )}

          {onToggleBookmark && (
            <button
              type="button"
              aria-label={isBookmarked ? 'Remove bookmark' : 'Bookmark video'}
              className={`card-bookmark-btn${isBookmarked ? ' saved' : ''}`}
              onClick={handleBookmarkClick}
            >
              <span
                className={`material-symbols-outlined${isBookmarked ? ' filled' : ''}`}
                style={{ fontSize: 18 }}
              >
                bookmark
              </span>
            </button>
          )}
        </div>

        <div className="play-trigger-wrap">
          <span className="play-trigger">
            <span className="material-symbols-outlined filled" style={{ fontSize: 26 }}>
              play_arrow
            </span>
          </span>
        </div>
      </div>

      <div className="video-info">
        <h3 className="video-title" title={video.title}>
          {video.title}
        </h3>

        <div className="video-meta-row">
          <div className="video-meta">
            {video.views && <span>{video.views} views</span>}
            {video.rating && <span>★ {video.rating}</span>}
          </div>
          {video.source && <span className="video-source-tag">#{video.source}</span>}
        </div>
      </div>
    </article>
  )
}

export default memo(VideoCard)
