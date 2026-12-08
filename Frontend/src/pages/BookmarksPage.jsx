import VideoGrid from '../components/VideoGrid'

export default function BookmarksPage({
  bookmarks,
  onSelectVideo,
  bookmarkedIds,
  onToggleBookmark,
  onClearBookmarks,
}) {
  return (
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">Bookmarks</h1>
          <p className="page-subtitle">
            {bookmarks.length} saved {bookmarks.length === 1 ? 'video' : 'videos'} in this browser
          </p>
        </div>

        {bookmarks.length > 0 && (
          <button type="button" className="btn-secondary" onClick={onClearBookmarks}>
            <span className="material-symbols-outlined" style={{ fontSize: 17 }}>
              delete
            </span>
            Clear All
          </button>
        )}
      </div>

      {bookmarks.length === 0 ? (
        <div className="state-box">
          No bookmarks yet. Click the bookmark icon on any video card to save it here.
        </div>
      ) : (
        <VideoGrid
          items={bookmarks}
          loading={false}
          error=""
          onSelect={onSelectVideo}
          bookmarkedIds={bookmarkedIds}
          onToggleBookmark={onToggleBookmark}
        />
      )}
    </>
  )
}
