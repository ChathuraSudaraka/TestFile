import { useEffect, useState } from 'react'
import {
  createEngineProject,
  fetchEngineAnalytics,
  fetchEngineProjects,
  fetchEngineTasks,
  fetchKeywordInfo,
  fetchTopPerformers,
} from '../api/client'

export default function EnginePage() {
  const [analytics, setAnalytics] = useState(null)
  const [projects, setProjects] = useState([])
  const [tasks, setTasks] = useState([])
  const [topPerformers, setTopPerformers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Keyword analyzer state
  const [kwQuery, setKwQuery] = useState('')
  const [kwResult, setKwResult] = useState(null)
  const [kwLoading, setKwLoading] = useState(false)
  const [kwError, setKwError] = useState('')

  // New project form state
  const [projName, setProjName] = useState('')
  const [projKeywords, setProjKeywords] = useState('')
  const [projMsg, setProjMsg] = useState('')

  const loadDashboard = async () => {
    setLoading(true)
    setError('')
    try {
      const [a, p, t] = await Promise.all([
        fetchEngineAnalytics(),
        fetchEngineProjects(),
        fetchEngineTasks(),
      ])
      setAnalytics(a)
      setProjects(Array.isArray(p?.projects) ? p.projects : Array.isArray(p) ? p : [])
      setTasks(Array.isArray(t?.tasks) ? t.tasks : Array.isArray(t) ? t : [])
      fetchTopPerformers()
        .then((res) => {
          const list = Array.isArray(res) ? res : Array.isArray(res?.data) ? res.data : []
          setTopPerformers(list.slice(0, 15))
        })
        .catch(() => setTopPerformers([]))
    } catch (err) {
      setError(err.message || 'Engine service (port 8005) unreachable')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDashboard()
  }, [])

  const handleAnalyzeKeyword = async (e) => {
    e.preventDefault()
    if (!kwQuery.trim()) return
    setKwLoading(true)
    setKwError('')
    setKwResult(null)
    try {
      const res = await fetchKeywordInfo(kwQuery)
      setKwResult(res)
    } catch (err) {
      setKwError(err.message || 'Keyword analysis failed')
    } finally {
      setKwLoading(false)
    }
  }

  const handleCreateProject = async (e) => {
    e.preventDefault()
    if (!projName.trim() || !projKeywords.trim()) return
    setProjMsg('Creating project...')
    try {
      await createEngineProject(projName, projKeywords)
      setProjName('')
      setProjKeywords('')
      setProjMsg('Project created!')
      loadDashboard()
    } catch (err) {
      setProjMsg(`Error: ${err.message}`)
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Engine Analytics (Port 8005)</h1>
          <p className="page-subtitle">Scraper stats, projects, tasks & keyword intelligence</p>
        </div>
        <button type="button" className="page-btn" onClick={loadDashboard}>
          Refresh
        </button>
      </div>

      {error && <div className="state-box error">{error}</div>}
      {loading && <div className="state-box">Loading Engine dashboard...</div>}

      {!loading && analytics && (
        <div className="stats-grid">
          <div className="stat-card">
            <span className="stat-label">Active Scrapers</span>
            <strong className="stat-value">{analytics.active_scrapers ?? 0}</strong>
          </div>
          <div className="stat-card">
            <span className="stat-label">Data Collected</span>
            <strong className="stat-value">{analytics.data_collected ?? 0}</strong>
          </div>
          <div className="stat-card">
            <span className="stat-label">Success Rate</span>
            <strong className="stat-value">{analytics.success_rate ?? 0}%</strong>
          </div>
          <div className="stat-card">
            <span className="stat-label">Projects / Tasks</span>
            <strong className="stat-value">
              {projects.length} / {tasks.length}
            </strong>
          </div>
        </div>
      )}

      <div className="engine-grid">
        {/* Keyword Trends */}
        <section className="panel">
          <h2 className="section-heading" style={{ marginTop: 0 }}>
            Keyword Analyzer
          </h2>
          <form onSubmit={handleAnalyzeKeyword} className="inline-form" style={{ marginBottom: 12 }}>
            <input
              type="search"
              className="cat-filter-input"
              placeholder="Analyze keyword (e.g. amateur)..."
              value={kwQuery}
              onChange={(e) => setKwQuery(e.target.value)}
            />
            <button type="submit" className="btn-primary" disabled={kwLoading}>
              {kwLoading ? 'Analyzing...' : 'Analyze'}
            </button>
          </form>
          {kwError && <p className="error-text">{kwError}</p>}
          {kwResult && <pre className="json-box">{JSON.stringify(kwResult, null, 2)}</pre>}
        </section>

        {/* Create Scraper Project */}
        <section className="panel">
          <h2 className="section-heading" style={{ marginTop: 0 }}>
            Create Scraper Project
          </h2>
          <form onSubmit={handleCreateProject} className="stack-form">
            <input
              type="text"
              className="cat-filter-input"
              style={{ maxWidth: '100%' }}
              placeholder="Project name (letters/numbers/underscores)"
              value={projName}
              onChange={(e) => setProjName(e.target.value)}
            />
            <input
              type="text"
              className="cat-filter-input"
              style={{ maxWidth: '100%' }}
              placeholder="Keywords (comma separated)"
              value={projKeywords}
              onChange={(e) => setProjKeywords(e.target.value)}
            />
            <button type="submit" className="btn-primary">
              Create Project
            </button>
            {projMsg && <span className="page-subtitle">{projMsg}</span>}
          </form>
        </section>
      </div>

      {/* Projects & Tasks */}
      <div className="engine-grid" style={{ marginTop: 18 }}>
        <section className="panel">
          <h2 className="section-heading" style={{ marginTop: 0 }}>
            Scraper Projects ({projects.length})
          </h2>
          {projects.length === 0 ? (
            <p className="page-subtitle">No scraper projects yet. Create one above.</p>
          ) : (
            <pre className="json-box">{JSON.stringify(projects, null, 2)}</pre>
          )}
        </section>

        <section className="panel">
          <h2 className="section-heading" style={{ marginTop: 0 }}>
            Recent Tasks ({tasks.length})
          </h2>
          {tasks.length === 0 ? (
            <p className="page-subtitle">No running or completed tasks yet.</p>
          ) : (
            <pre className="json-box">{JSON.stringify(tasks, null, 2)}</pre>
          )}
        </section>
      </div>

      {topPerformers.length > 0 && (
        <section className="panel" style={{ marginTop: 18 }}>
          <h2 className="section-heading" style={{ marginTop: 0 }}>
            Top Daily Gain Performers
          </h2>
          <pre className="json-box">{JSON.stringify(topPerformers, null, 2)}</pre>
        </section>
      )}
    </div>
  )
}
