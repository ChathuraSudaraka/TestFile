import { useEffect, useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { SOURCES, fetchCategories } from '../api/client'

const NAV_ITEMS = [
  { to: '/', label: 'Home Feed', icon: 'home', end: true },
  { to: '/search', label: 'Search', icon: 'search' },
  { to: '/categories', label: 'Categories', icon: 'category' },
  { to: '/photos', label: 'Photo Galleries', icon: 'photo_library' },
  { to: '/stories', label: 'Stories', icon: 'auto_stories' },
  { to: '/performers', label: 'Performers', icon: 'person_search' },
  { to: '/bookmarks', label: 'Bookmarks', icon: 'bookmark' },
  { to: '/engine', label: 'Engine', icon: 'analytics' },
]

export default function Sidebar({
  collapsed,
  mobileOpen,
  onCloseMobile,
  source,
  onSourceChange,
}) {
  const [popularCats, setPopularCats] = useState([])

  useEffect(() => {
    let active = true
    fetchCategories(source)
      .then((list) => {
        if (active) setPopularCats(list.slice(0, 8))
      })
      .catch(() => {
        if (active) setPopularCats([])
      })
    return () => {
      active = false
    }
  }, [source])

  return (
    <>
      <div
        className={`sidebar-backdrop${mobileOpen ? ' visible' : ''}`}
        onClick={onCloseMobile}
      />
      <aside
        aria-label="Primary navigation"
        className={`vesper-sidebar no-scrollbar${collapsed ? ' collapsed' : ''}${
          mobileOpen ? ' mobile-open' : ''
        }`}
      >
        <nav className="sidebar-nav" aria-label="Main sections">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={onCloseMobile}
              title={item.label}
              className={({ isActive }) => `sidebar-link${isActive ? ' active' : ''}`}
            >
              <span className="material-symbols-outlined">{item.icon}</span>
              <span className="sidebar-label">{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-section">
          <h2 className="sidebar-heading">Video Sources</h2>
          <div className="sidebar-source-list">
            {SOURCES.map((s) => (
              <button
                key={s.id}
                type="button"
                className={`sidebar-source-btn${source === s.id ? ' active' : ''}`}
                onClick={() => {
                  onSourceChange(s.id)
                  onCloseMobile()
                }}
              >
                <span>{s.label}</span>
                <span className="status-dot" />
              </button>
            ))}
          </div>
        </div>

        {popularCats.length > 0 && (
          <div className="sidebar-section">
            <h2 className="sidebar-heading">Popular Categories</h2>
            <div className="sidebar-pills">
              {popularCats.map((cat) => (
                <Link
                  key={cat.id}
                  to={`/category/${encodeURIComponent(cat.name)}`}
                  onClick={onCloseMobile}
                  className="sidebar-chip"
                >
                  {cat.name}
                </Link>
              ))}
            </div>
          </div>
        )}
      </aside>
    </>
  )
}
