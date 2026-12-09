import { useEffect, useState } from 'react'
import {
  fetchEgoonersMedia,
  fetchEromeMedia,
  fetchLetsJerkEmbed,
  fetchMotherlessMedia,
  fetchTnaflixMedia,
} from '../api/client'
import VesperPlayer from './VesperPlayer'

const DOMAIN_LOCKED_SOURCES = new Set(['xHamster', 'HQPorner'])

export default function VideoModal({ video, onClose }) {
  const [resolvedEmbed, setResolvedEmbed] = useState('')
  const [streamSources, setStreamSources] = useState([])
  const [albumImages, setAlbumImages] = useState([])
  const [viewMode, setViewMode] = useState('video') // 'video' | 'photos' | 'embed'
  const [streamFailed, setStreamFailed] = useState(false)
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
    setAlbumImages([])
    setViewMode('video')
    setStreamFailed(false)
    setLoadingPlayer(false)

    if (!video) {
      setStreamSources([])
      return
    }

    if (Array.isArray(video.streamSources) && video.streamSources.length > 0) {
      setStreamSources(video.streamSources)
      return
    }

    setStreamSources([])

    if (!video.url) return

    if (video.source === 'Egooners') {
      setLoadingPlayer(true)
      fetchEgoonersMedia(video.url)
        .then((res) => {
          if (!active) return
          if (res?.streamSources?.length) setStreamSources(res.streamSources)
          if (res?.embedUrl) setResolvedEmbed(res.embedUrl)
        })
        .catch(() => {})
        .finally(() => {
          if (active) setLoadingPlayer(false)
        })
    } else if (video.source === 'TNAFlix') {
      setLoadingPlayer(true)
      fetchTnaflixMedia(video.url)
        .then((res) => {
          if (active && res?.streamSources?.length) {
            setStreamSources(res.streamSources)
          }
        })
        .catch(() => {})
        .finally(() => {
          if (active) setLoadingPlayer(false)
        })
    } else if (video.source === 'Erome') {
      setLoadingPlayer(true)
      fetchEromeMedia(video.url)
        .then((res) => {
          if (!active) return
          const vids = res?.streamSources || []
          const imgs = res?.images || []
          setStreamSources(vids)
          setAlbumImages(imgs)
          if (vids.length === 0 && imgs.length > 0) {
            setViewMode('photos')
          }
        })
        .catch(() => {})
        .finally(() => {
          if (active) setLoadingPlayer(false)
        })
    } else if (video.source === 'Motherless') {
      setLoadingPlayer(true)
      fetchMotherlessMedia(video.url)
        .then((res) => {
          if (active && res?.streamSources?.length) {
            setStreamSources(res.streamSources)
          }
        })
        .catch(() => {})
        .finally(() => {
          if (active) setLoadingPlayer(false)
        })
    } else if (video.source === 'LetsJerkTV' && !video.embedUrl) {
      setLoadingPlayer(true)
      fetchLetsJerkEmbed(video.url)
        .then((url) => {
          if (active) setResolvedEmbed(url || '')
        })
        .catch(() => {})
        .finally(() => {
          if (active) setLoadingPlayer(false)
        })
    }

    return () => {
      active = false
    }
  }, [video])

  if (!video) return null

  const activeEmbedUrl = video.embedUrl || resolvedEmbed
  const hasDirectStream = streamSources.length > 0 && !streamFailed
  const hasAlbumImages = albumImages.length > 0
  const showPhotos = viewMode === 'photos' && hasAlbumImages
  const useCustomPlayer = !showPhotos && hasDirectStream && viewMode !== 'embed'
  const isDomainLocked = DOMAIN_LOCKED_SOURCES.has(video.source) && !hasDirectStream

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{video.title}</h3>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>

        <div className={showPhotos ? 'modal-album-gallery' : 'modal-player'}>
          {loadingPlayer ? (
            <div className="thumb-placeholder">Loading media...</div>
          ) : showPhotos ? (
            <div className="album-images-grid">
              {albumImages.map((imgUrl, idx) => (
                <a
                  key={imgUrl + idx}
                  href={imgUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="album-image-item"
                >
                  <img
                    src={imgUrl}
                    alt={`${video.title} #${idx + 1}`}
                    loading="lazy"
                    decoding="async"
                    referrerPolicy="no-referrer"
                  />
                </a>
              ))}
            </div>
          ) : useCustomPlayer ? (
            <VesperPlayer
              sources={streamSources}
              poster={video.thumb}
              onStreamError={() => {
                setStreamFailed(true)
                if (activeEmbedUrl) {
                  setViewMode('embed')
                } else if (hasAlbumImages) {
                  setViewMode('photos')
                }
              }}
            />
          ) : isDomainLocked ? (
            <div className="external-watch-box">
              {video.thumb && (
                <img
                  src={video.thumb}
                  alt={video.title}
                  referrerPolicy="no-referrer"
                  className="external-watch-bg"
                />
              )}
              <div className="external-watch-overlay">
                <p>{video.source} blocks embedded players on external sites.</p>
                {video.url && (
                  <a href={video.url} target="_blank" rel="noreferrer" className="btn-primary">
                    <span className="material-symbols-outlined filled" style={{ fontSize: 20 }}>
                      play_arrow
                    </span>
                    Watch on {video.source} ↗
                  </a>
                )}
              </div>
            </div>
          ) : activeEmbedUrl ? (
            <iframe
              src={activeEmbedUrl}
              title={video.title}
              allowFullScreen
              referrerPolicy="no-referrer"
            />
          ) : (
            <div className="external-watch-box">
              {video.thumb && (
                <img
                  src={video.thumb}
                  alt={video.title}
                  referrerPolicy="no-referrer"
                  className="external-watch-bg"
                />
              )}
              <div className="external-watch-overlay">
                <p>Direct playback not available for this item.</p>
                {video.url && (
                  <a href={video.url} target="_blank" rel="noreferrer" className="btn-primary">
                    Open on {video.source} ↗
                  </a>
                )}
              </div>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <span>{video.source}</span>
            {useCustomPlayer && <span className="badge-18">Vesper Player</span>}
            {showPhotos && <span className="badge-18">{albumImages.length} Photos</span>}
            {video.duration && <span>• {video.duration}</span>}
            {video.views && <span>• {video.views} views</span>}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            {hasDirectStream && hasAlbumImages && (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setViewMode(showPhotos ? 'video' : 'photos')}
              >
                {showPhotos
                  ? `Videos (${streamSources.length})`
                  : `Photos (${albumImages.length})`}
              </button>
            )}
            {hasDirectStream && activeEmbedUrl && (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setViewMode(viewMode === 'embed' ? 'video' : 'embed')}
              >
                {viewMode === 'embed' ? 'Vesper Player' : 'Embed Player'}
              </button>
            )}
            {video.url && (
              <a href={video.url} target="_blank" rel="noreferrer" className="btn-primary">
                Open Original ↗
              </a>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
