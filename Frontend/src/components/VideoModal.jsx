import { useEffect, useState } from 'react'
import {
  fetchEgoonersMedia,
  fetchLetsJerkEmbed,
  fetchMotherlessMedia,
  fetchTnaflixMedia,
} from '../api/client'
import VesperPlayer from './VesperPlayer'

const DOMAIN_LOCKED_SOURCES = new Set(['xHamster', 'HQPorner'])

export default function VideoModal({ video, onClose }) {
  const [resolvedEmbed, setResolvedEmbed] = useState('')
  const [streamSources, setStreamSources] = useState([])
  const [preferEmbed, setPreferEmbed] = useState(false)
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
    setPreferEmbed(false)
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
  const useCustomPlayer = hasDirectStream && !preferEmbed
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

        <div className="modal-player">
          {loadingPlayer ? (
            <div className="thumb-placeholder">Loading Vesper player...</div>
          ) : useCustomPlayer ? (
            <VesperPlayer
              sources={streamSources}
              poster={video.thumb}
              onStreamError={() => {
                setStreamFailed(true)
                if (activeEmbedUrl) setPreferEmbed(true)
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
                <p>Direct playback not available for this video.</p>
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
            {video.duration && <span>• {video.duration}</span>}
            {video.views && <span>• {video.views} views</span>}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            {hasDirectStream && activeEmbedUrl && (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setPreferEmbed((v) => !v)}
              >
                {preferEmbed ? 'Vesper Player' : 'Embed Player'}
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
