import { useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { SOURCES } from '../api/client'

export default function Navbar({ source, onSourceChange }) {
  const [searchInput, setSearchInput] = useState('')
  const navigate = useNavigate()
  const { pathname } = useLocation()

  const isVideoRoute =
    pathname === '/' ||
    pathname.startsWith('/categories') ||
    pathname.startsWith('/category') ||
    pathname.startsWith('/search')

  const handleSubmit = (e) => {
    e.preventDefault()
    const q = searchInput.trim()
    if (!q) return
    navigate(`/search?q=${encodeURIComponent(q)}&page=1`)
  }

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="brand">
          <span className="brand-dot" />
          DataLink
        </Link>

        <nav className="nav-links">
          <NavLink to="/" end className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            Videos
          </NavLink>
          <NavLink to="/categories" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            Categories
          </NavLink>
          <NavLink to="/photos" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            Photos
          </NavLink>
          <NavLink to="/stories" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            Stories
          </NavLink>
          <NavLink to="/performers" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            Performers
          </NavLink>
          <NavLink to="/engine" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            Engine
          </NavLink>
        </nav>

        <form className="nav-search" onSubmit={handleSubmit}>
          <input
            type="search"
            placeholder="Search videos..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
          />
          <button type="submit" className="btn-primary">
            Search
          </button>
        </form>
      </div>

      {isVideoRoute && (
        <div className="source-bar">
          <div className="source-bar-inner">
            <span className="source-bar-label">Video Source:</span>
            <div className="source-tabs" role="tablist" aria-label="Video Source">
              {SOURCES.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  className={`source-tab${source === s.id ? ' active' : ''}`}
                  onClick={() => onSourceChange(s.id)}
                >
                  {s.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </header>
  )
}
