import { useEffect, useMemo, useState } from 'react'
import {
  fetchEromeMedia,
  fetchPhotosByTag,
  fetchPhotosHome,
  fetchPhotoTags,
  searchPhotos,
} from '../api/client'

export default function PhotosPage() {
  const [tags, setTags] = useState([])
  const [tagFilter, setTagFilter] = useState('')
  const [activeTag, setActiveTag] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const [photos, setPhotos] = useState([])
  const [loadingTags, setLoadingTags] = useState(true)
  const [loadingPhotos, setLoadingPhotos] = useState(true)
  const [error, setError] = useState('')
  const [selectedPhoto, setSelectedPhoto] = useState(null)
  const [albumImages, setAlbumImages] = useState([])
  const [loadingAlbum, setLoadingAlbum] = useState(false)

  const openPhoto = (photo) => {
    setSelectedPhoto(photo)
    setAlbumImages([])
    setLoadingAlbum(false)
    if (photo.source === 'Erome' && photo.url) {
      setLoadingAlbum(true)
      fetchEromeMedia(photo.url)
        .then((res) => {
          if (Array.isArray(res?.images) && res.images.length > 0) {
            setAlbumImages(res.images)
          }
        })
        .catch(() => {})
        .finally(() => setLoadingAlbum(false))
    }
  }

  const closePhoto = () => {
    setSelectedPhoto(null)
    setAlbumImages([])
    setLoadingAlbum(false)
  }

  const loadAllHome = async () => {
    setActiveTag('')
    setLoadingPhotos(true)
    setError('')
    try {
      const items = await fetchPhotosHome()
      setPhotos(items)
    } catch (err) {
      setError(err.message || 'Failed to load photos')
      setPhotos([])
    } finally {
      setLoadingPhotos(false)
    }
  }

  useEffect(() => {
    let active = true
    setLoadingTags(true)
    fetchPhotoTags()
      .then((list) => {
        if (active) setTags(list)
      })
      .catch(() => {
        if (active) setTags([])
      })
      .finally(() => {
        if (active) setLoadingTags(false)
      })

    loadAllHome()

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
    if (!q) {
      loadAllHome()
      return
    }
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
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">Photo Galleries</h1>
          <p className="page-subtitle">
            {loadingTags
              ? 'Loading tags...'
              : `Combined feed (PimpAndHost, Erome, Motherless, PornPics & AuntMia) • ${tags.length.toLocaleString()} tags`}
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

      <div className="panel">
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
          <button
            type="button"
            className={`cat-pill${!activeTag ? ' active' : ''}`}
            onClick={loadAllHome}
          >
            All Latest
          </button>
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

      {loadingPhotos && <div className="state-box">Loading photos from all available sources...</div>}

      {!loadingPhotos && !error && photos.length === 0 && (
        <div className="state-box">
          No photos returned for "{activeTag || 'Latest'}". Try another tag or click "All Latest".
        </div>
      )}

      {!loadingPhotos && photos.length > 0 && (
        <>
          <div className="section-bar">
            <h2 className="section-title">{activeTag || 'Latest Photos & GIFs'}</h2>
            <span className="mono" style={{ fontSize: 12, color: 'var(--on-surface-variant)' }}>
              {photos.length} items
            </span>
          </div>
          <div className="photo-grid">
            {photos.map((p) => (
              <button
                key={p.id}
                type="button"
                className="photo-card"
                onClick={() => openPhoto(p)}
              >
                <img
                  src={p.image}
                  alt={p.title}
                  loading="lazy"
                  decoding="async"
                  referrerPolicy="no-referrer"
                />
              </button>
            ))}
          </div>
        </>
      )}

      {selectedPhoto && (
        <div className="modal-backdrop" onClick={closePhoto}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>{selectedPhoto.title}</h3>
              <button type="button" className="modal-close" onClick={closePhoto}>
                ×
              </button>
            </div>

            {albumImages.length > 0 ? (
              <div className="modal-album-gallery">
                <div className="album-images-grid">
                  {albumImages.map((imgUrl, idx) => (
                    <a
                      key={imgUrl + idx}
                      href={imgUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="album-image-item"
                    >
                      <img
                        src={imgUrl}
                        alt={`${selectedPhoto.title} #${idx + 1}`}
                        loading="lazy"
                        decoding="async"
                        referrerPolicy="no-referrer"
                      />
                    </a>
                  ))}
                </div>
              </div>
            ) : (
              <div style={{ background: '#000', textAlign: 'center', maxHeight: '72vh', overflow: 'auto' }}>
                <img
                  src={selectedPhoto.image}
                  alt={selectedPhoto.title}
                  referrerPolicy="no-referrer"
                  style={{ maxWidth: '100%', maxHeight: '70vh', objectFit: 'contain' }}
                />
              </div>
            )}

            <div className="modal-footer">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span>{selectedPhoto.source || 'Photos'}</span>
                {loadingAlbum && <span className="badge-18">Loading album...</span>}
                {albumImages.length > 0 && (
                  <span className="badge-18">{albumImages.length} Photos</span>
                )}
              </div>
              {selectedPhoto.url && (
                <a href={selectedPhoto.url} target="_blank" rel="noreferrer" className="btn-primary">
                  Open Original ↗
                </a>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  )
}
