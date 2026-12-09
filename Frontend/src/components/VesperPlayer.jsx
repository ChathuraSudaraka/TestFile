import { useEffect, useRef, useState } from 'react'

function fmtTime(sec) {
  if (!Number.isFinite(sec) || sec < 0) return '0:00'
  const total = Math.floor(sec)
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = total % 60
  if (h > 0) return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  return `${m}:${String(s).padStart(2, '0')}`
}

const SPEEDS = [0.5, 1, 1.25, 1.5, 2]

export default function VesperPlayer({ sources = [], poster = '', onStreamError }) {
  const containerRef = useRef(null)
  const videoRef = useRef(null)
  const hideTimerRef = useRef(null)

  const [sourceIndex, setSourceIndex] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [buffering, setBuffering] = useState(true)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [muted, setMuted] = useState(false)
  const [volume, setVolume] = useState(1)
  const [speedIdx, setSpeedIdx] = useState(1)
  const [showControls, setShowControls] = useState(true)
  const [isFullscreen, setIsFullscreen] = useState(false)

  const activeSource = sources[sourceIndex] || sources[0]

  useEffect(() => {
    setSourceIndex(0)
    setCurrentTime(0)
    setDuration(0)
    setBuffering(true)
  }, [sources])

  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement))
    }
    document.addEventListener('fullscreenchange', onFsChange)
    return () => document.removeEventListener('fullscreenchange', onFsChange)
  }, [])

  const revealControls = () => {
    setShowControls(true)
    if (hideTimerRef.current) clearTimeout(hideTimerRef.current)
    hideTimerRef.current = setTimeout(() => {
      if (videoRef.current && !videoRef.current.paused) {
        setShowControls(false)
      }
    }, 2600)
  }

  const togglePlay = () => {
    const v = videoRef.current
    if (!v) return
    if (v.paused) {
      v.play().catch(() => {})
    } else {
      v.pause()
    }
    revealControls()
  }

  const skip = (delta) => {
    const v = videoRef.current
    if (!v) return
    v.currentTime = Math.max(0, Math.min(v.duration || 0, v.currentTime + delta))
    revealControls()
  }

  const handleSeek = (e) => {
    const v = videoRef.current
    if (!v) return
    const next = Number(e.target.value)
    v.currentTime = next
    setCurrentTime(next)
  }

  const toggleMute = () => {
    const v = videoRef.current
    if (!v) return
    v.muted = !v.muted
    setMuted(v.muted)
  }

  const handleVolume = (e) => {
    const v = videoRef.current
    if (!v) return
    const val = Number(e.target.value)
    v.volume = val
    v.muted = val === 0
    setVolume(val)
    setMuted(val === 0)
  }

  const cycleSpeed = () => {
    const next = (speedIdx + 1) % SPEEDS.length
    setSpeedIdx(next)
    if (videoRef.current) videoRef.current.playbackRate = SPEEDS[next]
  }

  const handleQualityChange = (e) => {
    const nextIdx = Number(e.target.value)
    const v = videoRef.current
    const resumeAt = v ? v.currentTime : 0
    const wasPlaying = v ? !v.paused : true
    setSourceIndex(nextIdx)
    setBuffering(true)
    setTimeout(() => {
      const el = videoRef.current
      if (!el) return
      el.currentTime = resumeAt
      el.playbackRate = SPEEDS[speedIdx]
      if (wasPlaying) el.play().catch(() => {})
    }, 80)
  }

  const togglePip = async () => {
    try {
      if (document.pictureInPictureElement) {
        await document.exitPictureInPicture()
      } else if (videoRef.current && videoRef.current.requestPictureInPicture) {
        await videoRef.current.requestPictureInPicture()
      }
    } catch {
      // ignore unsupported PiP
    }
  }

  const toggleFullscreen = async () => {
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen()
      } else if (containerRef.current?.requestFullscreen) {
        await containerRef.current.requestFullscreen()
      } else if (videoRef.current?.webkitEnterFullscreen) {
        videoRef.current.webkitEnterFullscreen()
      }
    } catch {
      // ignore
    }
  }

  const handleVideoError = () => {
    if (sourceIndex + 1 < sources.length) {
      setSourceIndex((i) => i + 1)
    } else if (onStreamError) {
      onStreamError()
    }
  }

  if (!activeSource?.url) return null

  const pct = duration > 0 ? Math.min(100, (currentTime / duration) * 100) : 0

  return (
    <div
      ref={containerRef}
      className="vesper-player"
      onMouseMove={revealControls}
      onTouchStart={revealControls}
    >
      <video
        ref={videoRef}
        src={activeSource.url}
        poster={poster || undefined}
        playsInline
        autoPlay
        preload="metadata"
        onClick={togglePlay}
        onPlay={() => {
          setPlaying(true)
          revealControls()
        }}
        onPause={() => {
          setPlaying(false)
          setShowControls(true)
        }}
        onWaiting={() => setBuffering(true)}
        onPlaying={() => setBuffering(false)}
        onCanPlay={() => setBuffering(false)}
        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) => {
          setDuration(e.currentTarget.duration || 0)
          e.currentTarget.playbackRate = SPEEDS[speedIdx]
        }}
        onError={handleVideoError}
      />

      {buffering && (
        <div className="vp-center-indicator">
          <div className="vp-spinner" />
        </div>
      )}

      {!playing && !buffering && (
        <button
          type="button"
          className="vp-big-play"
          aria-label="Play video"
          onClick={togglePlay}
        >
          <span className="material-symbols-outlined filled" style={{ fontSize: 34 }}>
            play_arrow
          </span>
        </button>
      )}

      <div className={`vp-controls${showControls ? ' visible' : ''}`}>
        <div className="vp-progress-wrap">
          <input
            type="range"
            min={0}
            max={duration || 0}
            step={0.5}
            value={currentTime}
            onChange={handleSeek}
            className="vp-seek"
            aria-label="Seek"
            style={{
              background: `linear-gradient(to right, var(--primary) ${pct}%, rgba(255,255,255,0.22) ${pct}%)`,
            }}
          />
        </div>

        <div className="vp-bar">
          <div className="vp-group">
            <button type="button" className="vp-btn" onClick={togglePlay} aria-label="Play or pause">
              <span className="material-symbols-outlined filled">
                {playing ? 'pause' : 'play_arrow'}
              </span>
            </button>
            <button type="button" className="vp-btn" onClick={() => skip(-10)} aria-label="Back 10s">
              <span className="material-symbols-outlined">replay_10</span>
            </button>
            <button type="button" className="vp-btn" onClick={() => skip(10)} aria-label="Forward 10s">
              <span className="material-symbols-outlined">forward_10</span>
            </button>

            <button type="button" className="vp-btn" onClick={toggleMute} aria-label="Mute">
              <span className="material-symbols-outlined">
                {muted || volume === 0 ? 'volume_off' : 'volume_up'}
              </span>
            </button>
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={muted ? 0 : volume}
              onChange={handleVolume}
              className="vp-volume"
              aria-label="Volume"
            />

            <span className="vp-time mono">
              {fmtTime(currentTime)} / {fmtTime(duration)}
            </span>
          </div>

          <div className="vp-group">
            <button type="button" className="vp-chip mono" onClick={cycleSpeed} title="Playback speed">
              {SPEEDS[speedIdx]}x
            </button>

            {sources.length > 1 && (
              <select
                className="vp-chip mono"
                value={sourceIndex}
                onChange={handleQualityChange}
                aria-label="Video quality"
              >
                {sources.map((s, idx) => (
                  <option key={s.label + idx} value={idx}>
                    {s.label}
                  </option>
                ))}
              </select>
            )}

            <button type="button" className="vp-btn" onClick={togglePip} aria-label="Picture in picture">
              <span className="material-symbols-outlined">picture_in_picture_alt</span>
            </button>

            <button type="button" className="vp-btn" onClick={toggleFullscreen} aria-label="Fullscreen">
              <span className="material-symbols-outlined">
                {isFullscreen ? 'fullscreen_exit' : 'fullscreen'}
              </span>
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
