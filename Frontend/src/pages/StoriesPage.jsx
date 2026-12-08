import { useEffect, useState } from 'react'
import {
  fetchStoriesHome,
  fetchStoryDetail,
  fetchStoryGenres,
  searchStories,
} from '../api/client'

export default function StoriesPage() {
  const [genres, setGenres] = useState([])
  const [stories, setStories] = useState([])
  const [query, setQuery] = useState('')
  const [activeGenre, setActiveGenre] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [readingStory, setReadingStory] = useState(null)
  const [storyBody, setStoryBody] = useState('')
  const [loadingStory, setLoadingStory] = useState(false)

  const loadHome = async () => {
    setLoading(true)
    setError('')
    setActiveGenre('')
    try {
      const list = await fetchStoriesHome()
      setStories(list)
    } catch (err) {
      setError(err.message || 'Failed to load stories')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadHome()
    fetchStoryGenres()
      .then((list) => setGenres(list.slice(0, 24)))
      .catch(() => setGenres([]))
  }, [])

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!query.trim()) {
      loadHome()
      return
    }
    setLoading(true)
    setError('')
    setActiveGenre('')
    try {
      const list = await searchStories({ keywords: query, page: 1 })
      setStories(list)
    } catch (err) {
      setError(err.message || 'Search failed')
    } finally {
      setLoading(false)
    }
  }

  const handleGenreClick = async (genreName) => {
    setActiveGenre(genreName)
    setLoading(true)
    setError('')
    try {
      const list = await searchStories({ genre: genreName, page: 1 })
      setStories(list)
    } catch (err) {
      setError(err.message || 'Failed to load genre')
    } finally {
      setLoading(false)
    }
  }

  const openStory = async (story) => {
    setReadingStory(story)
    setStoryBody('')
    if (!story.url) return
    setLoadingStory(true)
    try {
      const detail = await fetchStoryDetail(story.url)
      const text =
        detail?.story ||
        detail?.content ||
        detail?.text ||
        (typeof detail === 'string' ? detail : JSON.stringify(detail, null, 2))
      setStoryBody(text)
    } catch (err) {
      setStoryBody(`Could not load full story text (${err.message}). Use "Open Original" below.`)
    } finally {
      setLoadingStory(false)
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Stories (SexStories)</h1>
          <p className="page-subtitle">
            {activeGenre ? `Genre: ${activeGenre}` : 'Latest & searchable text stories'}
          </p>
        </div>

        <form onSubmit={handleSearch} className="inline-form">
          <input
            type="search"
            className="cat-filter-input"
            placeholder="Search stories..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="submit" className="btn-primary">
            Search
          </button>
        </form>
      </div>

      {genres.length > 0 && (
        <div className="category-bar">
          <button
            type="button"
            className={`cat-pill${!activeGenre ? ' active' : ''}`}
            onClick={loadHome}
          >
            Latest
          </button>
          {genres.map((g) => (
            <button
              key={g.id}
              type="button"
              className={`cat-pill${activeGenre === g.name ? ' active' : ''}`}
              onClick={() => handleGenreClick(g.name)}
            >
              {g.name}
            </button>
          ))}
        </div>
      )}

      {loading && <div className="state-box">Loading stories...</div>}

      {error && (
        <div className="state-box error">
          <p>{error}</p>
          <button type="button" className="btn-primary" onClick={loadHome}>
            Retry
          </button>
        </div>
      )}

      {!loading && !error && stories.length === 0 && (
        <div className="state-box">No stories found.</div>
      )}

      {!loading && !error && stories.length > 0 && (
        <div className="story-list">
          {stories.map((s) => (
            <button
              key={s.id}
              type="button"
              className="story-card"
              onClick={() => openStory(s)}
            >
              <div className="story-title">{s.title}</div>
              <div className="video-meta">
                {s.author && <span>By {s.author}</span>}
                {s.category && <span>• {s.category}</span>}
                {s.date && <span>• {s.date}</span>}
              </div>
              {s.summary && <p className="story-summary">{s.summary}</p>}
            </button>
          ))}
        </div>
      )}

      {readingStory && (
        <div className="modal-backdrop" onClick={() => setReadingStory(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>{readingStory.title}</h3>
              <button
                type="button"
                className="modal-close"
                onClick={() => setReadingStory(null)}
              >
                ×
              </button>
            </div>
            <div className="story-reader">
              {loadingStory ? 'Loading story...' : storyBody}
            </div>
            <div className="modal-footer">
              <span>{readingStory.author ? `By ${readingStory.author}` : 'SexStories'}</span>
              {readingStory.url && (
                <a href={readingStory.url} target="_blank" rel="noreferrer" className="btn-primary">
                  Open Original ↗
                </a>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
