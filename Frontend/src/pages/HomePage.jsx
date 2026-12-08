import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { SOURCES, fetchCategories, fetchVideos } from '../api/client'
import VideoGrid from '../components/VideoGrid'
import Pagination from '../components/Pagination'

export default function HomePage({
  source,
  onSourceChange,
  onSelectVideo,
  bookmarkedIds,
  onToggleBookmark,
}) {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Math.max(1, Number(searchParams.get('page')) || 1)

  const [categories, setCategories] = useState([])
  const [items, setItems] = useState([])
  const [totalPages, setTotalPages] = useState(null)
  const [hasMore, setHasMore] = useState(true)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let active = true
    fetchCategories(source)
      .then((list) => {
        if (active) setCategories(list.slice(0, 16))
      })
      .catch(() => {
        if (active) setCategories([])
      })
    return () => {
      active = false
    }
  }, [source])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    setItems([])
    fetchVideos({
      source,
      page,
      onPartial: (partial) => {
        if (!active) return
        setItems(partial.items)
        setHasMore(partial.hasMore)
        setLoading(false)
      },
    })
      .then((res) => {
        if (!active) return
        setItems(res.items)
        setTotalPages(res.totalPages)
        setHasMore(res.hasMore)
      })
      .catch((err) => {
        if (!active) return
        setError(err.message || 'Unknown error')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [source, page, reloadKey])

  const handlePageChange = (nextPage) => {
    setSearchParams({ page: String(nextPage) })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const activeSourceLabel = SOURCES.find((s) => s.id === source)?.label || source

  return (
    <>
      {/* Top Horizontal Source Filter Bar */}
      <section aria-label="Source filters" className="filter-bar">
        <div className="filter-pills no-scrollbar">
          {SOURCES.map((s) => (
            <button
              key={s.id}
              type="button"
              className={`cat-pill${source === s.id ? ' active' : ''}`}
              onClick={() => {
                onSourceChange(s.id)
                setSearchParams({ page: '1' })
              }}
            >
              {s.label}
            </button>
          ))}
        </div>
        <Link to="/categories" className="section-link">
          All Categories →
        </Link>
      </section>

      {/* Quick Category Strip */}
      {categories.length > 0 && (
        <div className="category-bar no-scrollbar">
          {categories.map((cat) => (
            <Link
              key={cat.id}
              to={`/category/${encodeURIComponent(cat.name)}`}
              className="sidebar-chip"
            >
              #{cat.name}
            </Link>
          ))}
        </div>
      )}

      {/* Feed Section Header */}
      <div className="section-bar">
        <div>
          <h1 className="page-title">{activeSourceLabel} Feed</h1>
          <p className="page-subtitle">Latest releases • Page {page}</p>
        </div>
        {!loading && items.length > 0 && (
          <span className="mono" style={{ fontSize: 12, color: 'var(--on-surface-variant)' }}>
            {items.length} releases
          </span>
        )}
      </div>

      <VideoGrid
        items={items}
        loading={loading}
        error={error}
        onRetry={() => setReloadKey((k) => k + 1)}
        onSelect={onSelectVideo}
        bookmarkedIds={bookmarkedIds}
        onToggleBookmark={onToggleBookmark}
      />

      {!loading && !error && items.length > 0 && (
        <Pagination
          page={page}
          totalPages={totalPages}
          hasMore={hasMore}
          onPageChange={handlePageChange}
        />
      )}
    </>
  )
}
