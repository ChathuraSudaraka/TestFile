export default function VideoCard({ video, onSelect }) {
  return (
    <button type="button" className="video-card" onClick={() => onSelect(video)}>
      <div className="thumb-wrap">
        {video.thumb ? (
          <img src={video.thumb} alt={video.title} loading="lazy" />
        ) : (
          <div className="thumb-placeholder">No preview</div>
        )}
        {video.source && <span className="source-badge">{video.source}</span>}
        {video.duration && <span className="duration-badge">{video.duration}</span>}
      </div>
      <div className="video-info">
        <div className="video-title" title={video.title}>
          {video.title}
        </div>
        <div className="video-meta">
          {video.views && <span>{video.views} views</span>}
          {video.rating && <span>★ {video.rating}</span>}
        </div>
      </div>
    </button>
  )
}
