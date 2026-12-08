import { useEffect, useMemo, useState } from 'react'
import { fetchPhotosByTag, fetchPhotoTags, searchPhotos } from '../api/client'

export default function PhotosPage() {
  const [tags, setTags] = useState([])
  const [tagFilter, setTagFilter] = useState('')
  const [activeTag, setActiveTag] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const [photos, setPhotos] = useState([])
  const [loadingTags, setLoadingTags] = useState(true)
  const [loadingPhotos, setLoadingPhotos] = useState(false)
  const [error, setError] = useState('')
  const [selectedPhoto, setSelectedPhoto] = useState(null)

  useEffect(() => {
    let active = true
    setLoadingTags(true)
    fetchPhotoTags()
      .then((list) => {
        if (active) setTags(list)
      })
      .catch((err) => {
        if (active) setError(err.message || 'Failed to load photo tags')
      })
      .finally(() => {
        if (active) setLoadingTags(false)
      })
    return () => {
      active = false
    }
  }, [])

  const visibleTags = useMemo(() => {
    const q = tagFilter.trim().toLowerCase()
    const list = q ? tags.filter((t) => t.toLowerCase().includes(q)) : tags
    return list.slice(0, 60)
  }, [tags, tagFilter])

  const loadTag = async (tag) => {
    setActiveTag(tag)
    setLoadingPhotos(true)
    setError('')
    try {
      const items = await fetchPhotosByTag(tag)
      setPhotos(items)
    } catch (err) {
      setError(err.message || 'Failed to load photos')
      setPhotos([])
    } finally {
      setLoadingPhotos(false)
    }
  }

  const handleSearch = async (e) => {
    e.preventDefault()
    const q = searchQuery.trim()
    if (!q) return
    setActiveTag(`Search: ${q}`)
    setLoadingPhotos(true)
    setError('')
    try {
      const items = await searchPhotos(q)
      setPhotos(items)
    } catch (err) {
      setError(err.message || 'Search failed')
      setPhotos([])
    } finally {
      setLoadingPhotos(false)
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Photos (PornPics)</h1>
          <p className="page-subtitle">
            {loadingTags ? 'Loading tags...' : `${tags.length.toLocaleString()} photo tags available`}
          </p>
        </div>

        <form onSubmit={handleSearch} className="inline-form">
          <input
            type="search"
            className="cat-filter-input"
            placeholder="Search photo galleries..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          <button type="submit" className="btn-primary">
            Search
          </button>
        </form>
      </div>

      <div className="panel" style={{ marginBottom: 20 }}>
        <div className="panel-header">
          <strong>Browse by Tag</strong>
          <input
            type="search"
            className="cat-filter-input"
            style={{ maxWidth: 240 }}
            placeholder="Filter tags..."
            value={tagFilter}
            onChange={(e) => setTagFilter(e.target.value)}
          />
        </div>
        <div className="tag-cloud">
          {visibleTags.map((tag) => (
            <button
              key={tag}
              type="button"
              className={`cat-pill${activeTag === tag ? ' active' : ''}`}
              onClick={() => loadTag(tag)}
            >
              {tag}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="state-box error">{error}</div>}

      {loadingPhotos && <div className="state-box">Loading photos...</div>}

      {!loadingPhotos && !error && !activeTag && (
        <div className="state-box">Pick a tag above or search to load photo galleries.</div>
      )}

      {!loadingPhotos && !error && activeTag && photos.length === 0 && (
        <div className="state-box">No photos returned for "{activeTag}". Try another tag.</div>
      )}

      {!loadingPhotos && photos.length > 0 && (
        <>
          <h2 className="section-heading">
            {activeTag} ({photos.length})
          </h2>
          <div className="photo-grid">
            {photos.map((p) => (
              <button
                key={p.id}
                type="button"
                className="photo-card"
                onClick={() => setSelectedPhoto(p)}
              >
                <img src={p.image} alt={p.title} loading="lazy" />
              </button>
            ))}
          </div>
        </>
      )}

      {selectedPhoto && (
        <div className="modal-backdrop" onClick={() => setSelectedPhoto(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>{selectedPhoto.title}</h3>
              <button
                type="button"
                className="modal-close"
                onClick={() => setSelectedPhoto(null)}
              >
                ×
              </button>
            </div>
            <div style={{ background: '#000', textAlign: 'center', maxHeight: '72vh', overflow: 'auto' }}>
              <img
                src={selectedPhoto.image}
                alt={selectedPhoto.title}
                style={{ maxWidth: '100%', maxHeight: '70vh', objectFit: 'contain' }}
              />
            </div>
            <div className="modal-footer">
              <span>PornPics</span>
              {selectedPhoto.url && (
                <a href={selectedPhoto.url} target="_blank" rel="noreferrer" className="btn-primary">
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
