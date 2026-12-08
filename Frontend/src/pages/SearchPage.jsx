import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { fetchVideos } from '../api/client'
import VideoGrid from '../components/VideoGrid'
import Pagination from '../components/Pagination'

export default function SearchPage({
  source,
  onSelectVideo,
  bookmarkedIds,
  onToggleBookmark,
}) {
  const [searchParams, setSearchParams] = useSearchParams()
  const query = searchParams.get('q') || ''
  const page = Math.max(1, Number(searchParams.get('page')) || 1)

  const [input, setInput] = useState(query)
  const [items, setItems] = useState([])
  const [totalPages, setTotalPages] = useState(null)
  const [hasMore, setHasMore] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    setInput(query)
  }, [query])

  useEffect(() => {
    if (!query.trim()) {
      setItems([])
      setLoading(false)
      setError('')
      return
    }
    let active = true
    setLoading(true)
    setError('')
    setItems([])
    fetchVideos({
      source,
      query,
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
  }, [source, query, page, reloadKey])

  const handleSubmit = (e) => {
    e.preventDefault()
    const q = input.trim()
    if (!q) return
    setSearchParams({ q, page: '1' })
  }

  const handlePageChange = (nextPage) => {
    setSearchParams({ q: query, page: String(nextPage) })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">
            {query ? `Search: "${query}"` : 'Search Videos'}
          </h1>
          <p className="page-subtitle">
            {query ? `Showing page ${page}` : 'Enter a keyword to search across the selected source'}
          </p>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <input
            type="search"
            className="cat-filter-input"
            placeholder="Type keyword..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="btn-primary">
            Search
          </button>
        </form>
      </div>

      {!query.trim() ? (
        <div className="state-box">
          Enter a keyword above to search videos.
        </div>
      ) : (
        <>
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
      )}
    </div>
  )
}
