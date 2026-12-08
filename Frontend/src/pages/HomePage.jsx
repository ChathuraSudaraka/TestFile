import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { fetchCategories, fetchVideos } from '../api/client'
import VideoGrid from '../components/VideoGrid'
import Pagination from '../components/Pagination'

export default function HomePage({ source, onSelectVideo }) {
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
        if (active) setCategories(list.slice(0, 18))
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
    fetchVideos({ source, page })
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

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Latest Videos</h1>
          <p className="page-subtitle">Browse live feed or pick a category below</p>
        </div>
        <Link to="/categories" className="cat-pill">
          All Categories →
        </Link>
      </div>

      {categories.length > 0 && (
        <div className="category-bar">
          {categories.map((cat) => (
            <Link
              key={cat.id}
              to={`/category/${encodeURIComponent(cat.name)}`}
              className="cat-pill"
            >
              {cat.name}
            </Link>
          ))}
        </div>
      )}

      <VideoGrid
        items={items}
        loading={loading}
        error={error}
        onRetry={() => setReloadKey((k) => k + 1)}
        onSelect={onSelectVideo}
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
