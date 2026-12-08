import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { SOURCES } from '../api/client'

export default function Navbar({
  source,
  onSourceChange,
  onToggleSidebar,
  bookmarkCount = 0,
}) {
  const [searchInput, setSearchInput] = useState('')
  const [mobileSearchOpen, setMobileSearchOpen] = useState(false)
  const navigate = useNavigate()

  const handleSubmit = (e) => {
    e.preventDefault()
    const q = searchInput.trim()
    if (!q) return
    setMobileSearchOpen(false)
    navigate(`/search?q=${encodeURIComponent(q)}&page=1`)
  }

  return (
    <>
      <header className="vesper-header">
        <div className="header-left">
          <button
            type="button"
            className="icon-btn"
            aria-label="Toggle navigation sidebar"
            onClick={onToggleSidebar}
          >
            <span className="material-symbols-outlined">menu</span>
          </button>

          <Link to="/" className="brand-link">
            <div className="brand-icon">
              <span className="material-symbols-outlined filled">play_circle</span>
            </div>
            <span className="brand-name">Vesper</span>
            <span className="badge-18">18+</span>
          </Link>
        </div>

        <form className="header-search" onSubmit={handleSubmit}>
          <span className="material-symbols-outlined header-search-icon">search</span>
          <input
            type="search"
            aria-label="Search videos"
            placeholder="Search videos, categories, or tags..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
          />
        </form>

        <div className="header-right">
          <button
            type="button"
            className="icon-btn mobile-search-btn"
            aria-label={mobileSearchOpen ? 'Close search' : 'Search videos'}
            onClick={() => setMobileSearchOpen((v) => !v)}
          >
            <span className="material-symbols-outlined">
              {mobileSearchOpen ? 'close' : 'search'}
            </span>
          </button>

          <select
            className="source-select-pill"
            aria-label="Select video source"
            value={source}
            onChange={(e) => onSourceChange(e.target.value)}
          >
            {SOURCES.map((s) => (
              <option key={s.id} value={s.id}>
                {s.label}
              </option>
            ))}
          </select>

          <Link to="/bookmarks" className="icon-btn" aria-label="Bookmarks" title="Bookmarks">
            <span className="material-symbols-outlined">bookmark</span>
            {bookmarkCount > 0 && <span className="icon-btn-dot" />}
          </Link>

          <Link
            to="/engine"
            className="btn-primary header-engine-btn"
            style={{ height: 40, padding: '0 14px' }}
          >
            <span className="material-symbols-outlined" style={{ fontSize: 18 }}>
              analytics
            </span>
            <span>Engine</span>
          </Link>
        </div>
      </header>

      {mobileSearchOpen && (
        <form className="mobile-search-bar" onSubmit={handleSubmit}>
          <input
            type="search"
            autoFocus
            aria-label="Search videos"
            placeholder="Search videos, categories, or tags..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
          />
          <button type="submit" className="btn-primary" style={{ height: 40, padding: '0 14px' }}>
            Search
          </button>
        </form>
      )}
    </>
  )
}
