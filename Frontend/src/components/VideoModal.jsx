import { useEffect, useState } from 'react'
import {
  fetchBarelistMedia,
  fetchEgoonersMedia,
  fetchEromeMedia,
  fetchHqpornerEmbed,
  fetchLetsJerkEmbed,
  fetchMotherlessMedia,
} from '../api/client'

export default function VideoModal({ video, onClose }) {
  const [resolvedEmbed, setResolvedEmbed] = useState('')
  const [resolvedMp4, setResolvedMp4] = useState('')
  const [loadingPlayer, setLoadingPlayer] = useState(false)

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
    setResolvedMp4('')
    setLoadingPlayer(false)

    if (video && !video.embedUrl && video.url) {
      if (video.source === 'Egooners') {
        setLoadingPlayer(true)
        fetchEgoonersMedia(video.url)
          .then((res) => {
            if (!active) return
            if (res?.embedUrl) setResolvedEmbed(res.embedUrl)
            else if (res?.videoUrl) setResolvedMp4(res.videoUrl)
          })
          .catch(() => {
            if (active) {
              setResolvedEmbed('')
              setResolvedMp4('')
            }
          })
          .finally(() => {
            if (active) setLoadingPlayer(false)
          })
      } else if (video.source === 'LetsJerkTV' || video.source === 'HQPorner') {
        const resolver = video.source === 'LetsJerkTV' ? fetchLetsJerkEmbed : fetchHqpornerEmbed
        setLoadingPlayer(true)
        resolver(video.url)
          .then((url) => {
            if (active) setResolvedEmbed(url || '')
          })
          .catch(() => {
            if (active) setResolvedEmbed('')
          })
          .finally(() => {
            if (active) setLoadingPlayer(false)
          })
      } else if (
        video.source === 'Erome' ||
        video.source === 'Motherless' ||
        video.source === 'Barelist'
      ) {
        const resolver =
          video.source === 'Erome'
            ? fetchEromeMedia
            : video.source === 'Motherless'
              ? fetchMotherlessMedia
              : fetchBarelistMedia
        setLoadingPlayer(true)
        resolver(video.url)
          .then((res) => {
            if (active) setResolvedMp4(res?.videoUrl || '')
          })
          .catch(() => {
            if (active) setResolvedMp4('')
          })
          .finally(() => {
            if (active) setLoadingPlayer(false)
          })
      }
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
          {loadingPlayer ? (
            <div className="thumb-placeholder">Loading video player...</div>
          ) : resolvedMp4 ? (
            <video
              src={resolvedMp4}
              poster={video.thumb || undefined}
              controls
              autoPlay
              playsInline
              style={{ width: '100%', height: '100%', background: '#000' }}
            />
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
