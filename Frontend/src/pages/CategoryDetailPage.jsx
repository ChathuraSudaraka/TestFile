import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { fetchVideos } from '../api/client'
import VideoGrid from '../components/VideoGrid'
import Pagination from '../components/Pagination'

export default function CategoryDetailPage({
  source,
  onSelectVideo,
  bookmarkedIds,
  onToggleBookmark,
}) {
  const { name } = useParams()
  const categoryName = decodeURIComponent(name || '')
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Math.max(1, Number(searchParams.get('page')) || 1)

  const [items, setItems] = useState([])
  const [totalPages, setTotalPages] = useState(null)
  const [hasMore, setHasMore] = useState(true)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    setItems([])
    fetchVideos({
      source,
      category: categoryName,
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
  }, [source, categoryName, page, reloadKey])

  const handlePageChange = (nextPage) => {
    setSearchParams({ page: String(nextPage) })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div>
      <div className="breadcrumb">
        <Link to="/">Home</Link>
        <span>/</span>
        <Link to="/categories">Categories</Link>
        <span>/</span>
        <span>{categoryName}</span>
      </div>

      <div className="page-header">
        <div>
          <h1 className="page-title">{categoryName}</h1>
          <p className="page-subtitle">Category results • Page {page}</p>
        </div>
        <Link to="/categories" className="cat-pill">
          ← All Categories
        </Link>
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
    </div>
  )
}
