import { useState } from 'react'
import { fetchPerformerProfile } from '../api/client'

const PROVIDERS = [
  { id: 'pornstar', label: 'Pornstar Data' },
  { id: 'boobpedia', label: 'Boobpedia' },
  { id: 'freeones', label: 'FreeOnes' },
]

function findImage(obj) {
  if (!obj || typeof obj !== 'object') return ''
  for (const key of ['image', 'avatar', 'photo', 'thumbnail', 'profile_image', 'picture']) {
    if (typeof obj[key] === 'string' && obj[key].startsWith('http')) return obj[key]
  }
  for (const val of Object.values(obj)) {
    if (val && typeof val === 'object' && !Array.isArray(val)) {
      const nested = findImage(val)
      if (nested) return nested
    }
  }
  return ''
}

function flattenEntries(obj, prefix = '') {
  if (!obj || typeof obj !== 'object') return []
  const rows = []
  for (const [key, val] of Object.entries(obj)) {
    if (val === null || val === undefined || val === '') continue
    const label = prefix ? `${prefix}.${key}` : key
    if (typeof val === 'string' || typeof val === 'number' || typeof val === 'boolean') {
      rows.push({ label, value: String(val) })
    } else if (Array.isArray(val)) {
      if (val.length > 0 && val.every((x) => typeof x !== 'object')) {
        rows.push({ label, value: val.join(', ') })
      }
    } else if (typeof val === 'object') {
      rows.push(...flattenEntries(val, label))
    }
  }
  return rows.slice(0, 40)
}

export default function PerformersPage() {
  const [provider, setProvider] = useState('pornstar')
  const [name, setName] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleLookup = async (e) => {
    e.preventDefault()
    if (!name.trim()) return
    setLoading(true)
    setError('')
    setData(null)
    try {
      const res = await fetchPerformerProfile(provider, name)
      setData(res)
    } catch (err) {
      setError(err.message || 'Profile lookup failed')
    } finally {
      setLoading(false)
    }
  }

  const image = data ? findImage(data) : ''
  const entries = data ? flattenEntries(data) : []

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Performers Profile</h1>
          <p className="page-subtitle">Lookup performer info via Pornstar Data, Boobpedia, or FreeOnes</p>
        </div>

        <div className="source-tabs">
          {PROVIDERS.map((p) => (
            <button
              key={p.id}
              type="button"
              className={`source-tab${provider === p.id ? ' active' : ''}`}
              onClick={() => setProvider(p.id)}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <form onSubmit={handleLookup} className="inline-form" style={{ marginBottom: 20 }}>
        <input
          type="search"
          className="cat-filter-input"
          placeholder="Enter performer name (e.g. Lana Rhoades)..."
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <button type="submit" className="btn-primary" disabled={loading}>
          {loading ? 'Searching...' : 'Lookup'}
        </button>
      </form>

      {error && <div className="state-box error">{error}</div>}

      {!loading && !error && !data && (
        <div className="state-box">Type a performer name above and click Lookup to fetch profile details.</div>
      )}

      {data && (
        <div className="panel performer-layout">
          {image && (
            <div className="performer-avatar">
              <img src={image} alt={name} />
            </div>
          )}
          <div style={{ flex: 1, minWidth: 0 }}>
            <h2 className="section-heading" style={{ marginTop: 0 }}>
              {name} ({PROVIDERS.find((p) => p.id === provider)?.label})
            </h2>
            {entries.length > 0 ? (
              <div className="kv-grid">
                {entries.map((row) => (
                  <div key={row.label} className="kv-item">
                    <span className="kv-key">{row.label}</span>
                    <span className="kv-val">
                      {row.value.startsWith('http') ? (
                        <a href={row.value} target="_blank" rel="noreferrer" className="ext-link">
                          {row.value}
                        </a>
                      ) : (
                        row.value
                      )}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <pre className="json-box">{JSON.stringify(data, null, 2)}</pre>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
