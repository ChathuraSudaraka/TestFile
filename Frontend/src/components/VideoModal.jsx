import { useEffect, useState } from 'react'
import { fetchLetsJerkEmbed } from '../api/client'

export default function VideoModal({ video, onClose }) {
  const [resolvedEmbed, setResolvedEmbed] = useState('')
  const [loadingEmbed, setLoadingEmbed] = useState(false)

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  useEffect(() => {
    let active = true
    setResolvedEmbed('')
    setLoadingEmbed(false)

    if (video && !video.embedUrl && video.source === 'LetsJerkTV' && video.url) {
      setLoadingEmbed(true)
      fetchLetsJerkEmbed(video.url)
        .then((url) => {
          if (active) setResolvedEmbed(url || '')
        })
        .catch(() => {
          if (active) setResolvedEmbed('')
        })
        .finally(() => {
          if (active) setLoadingEmbed(false)
        })
    }

    return () => {
      active = false
    }
  }, [video])

  if (!video) return null

  const activeEmbedUrl = video.embedUrl || resolvedEmbed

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
          {loadingEmbed ? (
            <div className="thumb-placeholder">Loading embed player...</div>
          ) : activeEmbedUrl ? (
            <iframe
              src={activeEmbedUrl}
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
