import { useEffect, useMemo, useState } from 'react'
import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import Sidebar from './components/Sidebar'
import VideoModal from './components/VideoModal'
import HomePage from './pages/HomePage'
import CategoriesPage from './pages/CategoriesPage'
import CategoryDetailPage from './pages/CategoryDetailPage'
import SearchPage from './pages/SearchPage'
import PhotosPage from './pages/PhotosPage'
import StoriesPage from './pages/StoriesPage'
import PerformersPage from './pages/PerformersPage'
import EnginePage from './pages/EnginePage'
import BookmarksPage from './pages/BookmarksPage'

const BOOKMARKS_KEY = 'vesper_bookmarks_v1'

function loadBookmarks() {
  try {
    const raw = localStorage.getItem(BOOKMARKS_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export default function App() {
  const [source, setSource] = useState('all')
  const [selectedVideo, setSelectedVideo] = useState(null)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [bookmarks, setBookmarks] = useState(loadBookmarks)

  useEffect(() => {
    try {
      localStorage.setItem(BOOKMARKS_KEY, JSON.stringify(bookmarks))
    } catch {
      // ignore storage quota errors
    }
  }, [bookmarks])

  const bookmarkedIds = useMemo(() => new Set(bookmarks.map((b) => b.id)), [bookmarks])

  const handleToggleBookmark = (video) => {
    setBookmarks((prev) => {
      const exists = prev.some((item) => item.id === video.id)
      if (exists) return prev.filter((item) => item.id !== video.id)
      return [video, ...prev]
    })
  }

  const handleToggleSidebar = () => {
    if (window.innerWidth <= 1024) {
      setMobileMenuOpen((v) => !v)
    } else {
      setSidebarCollapsed((v) => !v)
    }
  }

  return (
    <div className="app-shell">
      <Navbar
        source={source}
        onSourceChange={setSource}
        onToggleSidebar={handleToggleSidebar}
        bookmarkCount={bookmarks.length}
      />

      <div className="workspace-body">
        <Sidebar
          collapsed={sidebarCollapsed}
          mobileOpen={mobileMenuOpen}
          onCloseMobile={() => setMobileMenuOpen(false)}
          source={source}
          onSourceChange={setSource}
        />

        <main className="main-content">
          <Routes>
            <Route
              path="/"
              element={
                <HomePage
                  source={source}
                  onSourceChange={setSource}
                  onSelectVideo={setSelectedVideo}
                  bookmarkedIds={bookmarkedIds}
                  onToggleBookmark={handleToggleBookmark}
                />
              }
            />
            <Route path="/categories" element={<CategoriesPage source={source} />} />
            <Route
              path="/category/:name"
              element={
                <CategoryDetailPage
                  source={source}
                  onSelectVideo={setSelectedVideo}
                  bookmarkedIds={bookmarkedIds}
                  onToggleBookmark={handleToggleBookmark}
                />
              }
            />
            <Route
              path="/search"
              element={
                <SearchPage
                  source={source}
                  onSelectVideo={setSelectedVideo}
                  bookmarkedIds={bookmarkedIds}
                  onToggleBookmark={handleToggleBookmark}
                />
              }
            />
            <Route
              path="/bookmarks"
              element={
                <BookmarksPage
                  bookmarks={bookmarks}
                  onSelectVideo={setSelectedVideo}
                  bookmarkedIds={bookmarkedIds}
                  onToggleBookmark={handleToggleBookmark}
                  onClearBookmarks={() => setBookmarks([])}
                />
              }
            />
            <Route path="/photos" element={<PhotosPage />} />
            <Route path="/stories" element={<StoriesPage />} />
            <Route path="/performers" element={<PerformersPage />} />
            <Route path="/engine" element={<EnginePage />} />
          </Routes>
        </main>
      </div>

      <VideoModal video={selectedVideo} onClose={() => setSelectedVideo(null)} />
    </div>
  )
}
