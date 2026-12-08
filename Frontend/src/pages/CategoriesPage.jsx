import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchCategories } from '../api/client'

export default function CategoriesPage({ source }) {
  const [categories, setCategories] = useState([])
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    fetchCategories(source)
      .then((list) => {
        if (active) setCategories(list)
      })
      .catch((err) => {
        if (active) setError(err.message || 'Failed to load categories')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [source])

  const filtered = useMemo(() => {
    const q = filter.trim().toLowerCase()
    if (!q) return categories
    return categories.filter((c) => c.name.toLowerCase().includes(q))
  }, [categories, filter])

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Categories</h1>
          <p className="page-subtitle">
            {loading ? 'Loading categories...' : `${filtered.length} categories available`}
          </p>
        </div>
        <input
          type="search"
          className="cat-filter-input"
          placeholder="Filter categories..."
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
      </div>

      {loading && (
        <div className="state-box">Loading categories from API...</div>
      )}

      {error && (
        <div className="state-box error">Failed to load categories: {error}</div>
      )}

      {!loading && !error && filtered.length === 0 && (
        <div className="state-box">No matching categories found.</div>
      )}

      {!loading && !error && filtered.length > 0 && (
        <div className="categories-grid">
          {filtered.map((cat) => (
            <Link
              key={cat.id}
              to={`/category/${encodeURIComponent(cat.name)}`}
              className="category-card"
            >
              <span>{cat.name}</span>
              <span className="category-arrow">→</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
