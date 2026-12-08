import { useEffect } from 'react'

export default function VideoModal({ video, onClose }) {
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  if (!video) return null

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{video.title}</h3>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>

        <div className="modal-player">
          {video.embedUrl ? (
            <iframe
              src={video.embedUrl}
              title={video.title}
              allowFullScreen
              referrerPolicy="no-referrer"
            />
          ) : (
            <div className="thumb-placeholder">Embed player not available for this video.</div>
          )}
        </div>

        <div className="modal-footer">
          <div>
            <span>{video.source}</span>
            {video.duration && <span> • {video.duration}</span>}
            {video.views && <span> • {video.views} views</span>}
          </div>
          {video.url && (
            <a href={video.url} target="_blank" rel="noreferrer" className="btn-primary">
              Open Original ↗
            </a>
          )}
        </div>
      </div>
    </div>
  )
}
