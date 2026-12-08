import { useState } from 'react'
import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import VideoModal from './components/VideoModal'
import HomePage from './pages/HomePage'
import CategoriesPage from './pages/CategoriesPage'
import CategoryDetailPage from './pages/CategoryDetailPage'
import SearchPage from './pages/SearchPage'
import PhotosPage from './pages/PhotosPage'
import StoriesPage from './pages/StoriesPage'
import PerformersPage from './pages/PerformersPage'
import EnginePage from './pages/EnginePage'

export default function App() {
  const [source, setSource] = useState('redtube')
  const [selectedVideo, setSelectedVideo] = useState(null)

  return (
    <div className="app-shell">
      <Navbar source={source} onSourceChange={setSource} />

      <main className="main-content">
        <Routes>
          <Route
            path="/"
            element={<HomePage source={source} onSelectVideo={setSelectedVideo} />}
          />
          <Route
            path="/categories"
            element={<CategoriesPage source={source} />}
          />
          <Route
            path="/category/:name"
            element={<CategoryDetailPage source={source} onSelectVideo={setSelectedVideo} />}
          />
          <Route
            path="/search"
            element={<SearchPage source={source} onSelectVideo={setSelectedVideo} />}
          />
          <Route path="/photos" element={<PhotosPage />} />
          <Route path="/stories" element={<StoriesPage />} />
          <Route path="/performers" element={<PerformersPage />} />
          <Route path="/engine" element={<EnginePage />} />
        </Routes>
      </main>

      <VideoModal video={selectedVideo} onClose={() => setSelectedVideo(null)} />
    </div>
  )
}
