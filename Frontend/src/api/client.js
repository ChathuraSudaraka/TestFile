const API_BASE = (import.meta.env.VITE_API_BASE || '/api').replace(/\/+$/, '')
const ENGINE_BASE = (import.meta.env.VITE_ENGINE_BASE || '/engine-api').replace(/\/+$/, '')

export const SOURCES = [
  { id: 'redtube', label: 'RedTube' },
  { id: 'eporner', label: 'Eporner' },
  { id: 'xvideos', label: 'XVideos' },
  { id: 'pornhub', label: 'Pornhub' },
  { id: 'xhamster', label: 'xHamster' },
  { id: 'letsjerktv', label: 'LetsJerkTV' },
]

function formatViews(val) {
  if (val === undefined || val === null || val === '') return ''
  if (typeof val === 'string') return val
  if (val >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M`
  if (val >= 1_000) return `${(val / 1_000).toFixed(1)}K`
  return String(val)
}

function formatDuration(val) {
  if (val === undefined || val === null || val === '') return ''
  if (typeof val === 'string') return val
  const total = Math.max(0, Math.floor(Number(val) || 0))
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = total % 60
  if (h > 0) return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  return `${m}:${String(s).padStart(2, '0')}`
}

async function getJson(base, path, options = {}) {
  const res = await fetch(`${base}${path}`, options)
  if (!res.ok) {
    let detail = ''
    try {
      const errData = await res.json()
      detail = errData?.detail ? ` (${typeof errData.detail === 'string' ? errData.detail : JSON.stringify(errData.detail)})` : ''
    } catch {
      // ignore
    }
    throw new Error(`API error ${res.status}${detail}`)
  }
  return res.json()
}

/* ---------------- VIDEO CATEGORIES & FEEDS ---------------- */

export async function fetchCategories(source = 'redtube') {
  if (source === 'letsjerktv') {
    const data = await getJson(API_BASE, '/letsjerktv/categories?page=1')
    const list = Array.isArray(data?.categories) ? data.categories : []
    return list
      .filter((c) => c && c.category_name)
      .map((c) => ({
        id: c.category_name.toLowerCase(),
        name: c.category_name,
        count: c.video_count || '',
      }))
  }

  if (source === 'xvideos') {
    const data = await getJson(API_BASE, '/xvideos/categories')
    const list = Array.isArray(data) ? data : []
    const ignore = new Set(['All tags', 'Straight', 'Gay', 'Trans'])
    return list
      .filter((name) => typeof name === 'string' && name.trim() && !ignore.has(name) && /^[\x20-\x7E]+$/.test(name))
      .map((name) => ({ id: name.toLowerCase(), name }))
  }

  // RedTube categories work natively for RedTube and serve as clean category tags for Eporner, Pornhub, xHamster
  const data = await getJson(API_BASE, '/redtube/categories')
  const list = data?.categories || []
  return list
    .filter((item) => item && item.category)
    .map((item) => ({
      id: String(item.id ?? item.category),
      name: item.category,
    }))
}

export async function fetchVideos({ source = 'redtube', query = '', category = '', page = 1 } = {}) {
  const safePage = Math.max(1, Number(page) || 1)
  const cleanQuery = query.trim()
  const cleanCategory = category.trim()

  if (source === 'eporner') {
    const params = new URLSearchParams({
      per_page: '24',
      page: String(safePage),
      order: 'latest',
    })
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ')
    if (q) params.set('query', q)
    const data = await getJson(API_BASE, `/eporner/search?${params.toString()}`)
    const videos = Array.isArray(data?.videos) ? data.videos : []
    return {
      items: videos.map((v, idx) => ({
        id: v.id || `ep-${safePage}-${idx}`,
        title: v.title || 'Untitled',
        thumb: v.default_thumb?.src || v.thumbs?.[0]?.src || '',
        duration: v.length_min || '',
        views: formatViews(v.views),
        rating: v.rate ? `${v.rate}` : '',
        url: v.url || '',
        embedUrl: v.embed || '',
        source: 'Eporner',
      })),
      page: safePage,
      totalPages: data?.total_pages || null,
      hasMore: videos.length >= 24,
    }
  }

  if (source === 'xvideos') {
    let data
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ')
    if (q) {
      const params = new URLSearchParams({
        search_query: q,
        p: String(safePage - 1),
      })
      data = await getJson(API_BASE, `/xvideos/search?${params.toString()}`)
    } else {
      const params = new URLSearchParams({ page: String(safePage) })
      data = await getJson(API_BASE, `/xvideos/feed?${params.toString()}`)
    }
    const videos = Array.isArray(data) ? data : []
    return {
      items: videos.map((v, idx) => ({
        id: v.video_url || `xv-${safePage}-${idx}`,
        title: v.name || 'Untitled',
        thumb: v.thumbnail_url || '',
        duration: v.duration || '',
        views: formatViews(v.views),
        rating: '',
        url: v.video_url || '',
        embedUrl: v.embed_url || '',
        source: 'XVideos',
      })),
      page: safePage,
      totalPages: null,
      hasMore: videos.length > 0,
    }
  }

  if (source === 'pornhub') {
    const q = cleanQuery || cleanCategory || 'trending'
    const params = new URLSearchParams({
      q,
      page: String(safePage),
    })
    if (cleanCategory) params.set('category', cleanCategory.toLowerCase())
    const data = await getJson(API_BASE, `/pornhub/search?${params.toString()}`)
    const videos = Array.isArray(data?.videos) ? data.videos : []
    return {
      items: videos.map((v, idx) => ({
        id: String(v.video_id || `ph-${safePage}-${idx}`),
        title: v.title || 'Untitled',
        thumb: v.thumb || v.default_thumb || '',
        duration: formatDuration(v.duration),
        views: formatViews(v.views),
        rating: v.rating ? `${Math.round(Number(v.rating))}%` : '',
        url: v.url || '',
        embedUrl: v.video_id ? `https://www.pornhub.com/embed/${v.video_id}` : '',
        source: 'Pornhub',
      })),
      page: safePage,
      totalPages: null,
      hasMore: videos.length >= 10,
    }
  }

  if (source === 'xhamster') {
    let data
    if (cleanQuery) {
      const params = new URLSearchParams({ query: cleanQuery, page: String(safePage) })
      data = await getJson(API_BASE, `/xhamster/search?${params.toString()}`)
    } else if (cleanCategory) {
      const slug = cleanCategory.toLowerCase().replace(/\s+/g, '-')
      const params = new URLSearchParams({ category: slug, page: String(safePage) })
      data = await getJson(API_BASE, `/xhamster/category-results?${params.toString()}`)
    } else {
      const params = new URLSearchParams({ page: String(safePage) })
      data = await getJson(API_BASE, `/xhamster/videos?${params.toString()}`)
    }
    const videos = Array.isArray(data) ? data : Array.isArray(data?.videos) ? data.videos : []
    return {
      items: videos.map((v, idx) => ({
        id: String(v.id || v.page_url || `xh-${safePage}-${idx}`),
        title: v.title || 'Untitled',
        thumb: v.thumb_url || v.image_url || v.thumb || '',
        duration: formatDuration(v.duration),
        views: formatViews(v.views),
        rating: v.rating ? `${v.rating}%` : '',
        url: v.page_url || v.url || '',
        embedUrl: v.id ? `https://xhamster.com/embed/${v.id}` : '',
        source: 'xHamster',
      })),
      page: safePage,
      totalPages: null,
      hasMore: videos.length > 0,
    }
  }

  if (source === 'letsjerktv') {
    let data
    if (cleanQuery) {
      const params = new URLSearchParams({ query: cleanQuery, page: String(safePage) })
      data = await getJson(API_BASE, `/letsjerktv/search?${params.toString()}`)
    } else if (cleanCategory) {
      const slug = cleanCategory.toLowerCase().replace(/\s+/g, '-')
      const params = new URLSearchParams({ category: slug, page: String(safePage) })
      data = await getJson(API_BASE, `/letsjerktv/category-videos?${params.toString()}`)
    } else {
      const params = new URLSearchParams({ page: String(safePage) })
      data = await getJson(API_BASE, `/letsjerktv/feed?${params.toString()}`)
    }
    const videos = Array.isArray(data?.videos) ? data.videos : Array.isArray(data) ? data : []
    return {
      items: videos.map((v, idx) => ({
        id: v.video_link || `lj-${safePage}-${idx}`,
        title: v.title || 'Untitled',
        thumb: v.thumbnail || '',
        duration: v.duration || '',
        views: v.quality || '',
        rating: v.rating || '',
        url: v.video_link || '',
        embedUrl: '',
        source: 'LetsJerkTV',
      })),
      page: safePage,
      totalPages: null,
      hasMore: videos.length > 0,
    }
  }

  // Default: RedTube
  const params = new URLSearchParams({ page: String(safePage) })
  if (cleanQuery) params.set('search', cleanQuery)
  if (cleanCategory) params.set('category', cleanCategory)
  const data = await getJson(API_BASE, `/redtube/search?${params.toString()}`)
  const rawVideos = Array.isArray(data?.videos) ? data.videos : []
  return {
    items: rawVideos.map((entry, idx) => {
      const v = entry?.video || entry || {}
      return {
        id: String(v.video_id || `rt-${safePage}-${idx}`),
        title: v.title || 'Untitled',
        thumb: v.default_thumb || v.thumb || v.thumbs?.[0]?.src || '',
        duration: v.duration || '',
        views: formatViews(v.views),
        rating: v.rating ? `${v.rating}%` : '',
        url: v.url || '',
        embedUrl: v.embed_url || '',
        source: 'RedTube',
      }
    }),
    page: safePage,
    totalPages: null,
    hasMore: rawVideos.length >= 20,
  }
}

/* ---------------- PORNPICS (PHOTOS) ---------------- */

export async function fetchPhotoTags() {
  const data = await getJson(API_BASE, '/pornpics/tags')
  if (Array.isArray(data)) return data
  if (data && typeof data === 'object') return Object.values(data).filter((x) => typeof x === 'string')
  return []
}

function normalizePhotoItems(data) {
  const raw = Array.isArray(data)
    ? data
    : Array.isArray(data?.images)
      ? data.images
      : Array.isArray(data?.galleries)
        ? data.galleries
        : Array.isArray(data?.results)
          ? data.results
          : []
  return raw
    .map((item, idx) => {
      if (typeof item === 'string') {
        return { id: `img-${idx}`, title: `Image #${idx + 1}`, image: item, url: item }
      }
      const image = item.image || item.src || item.thumb || item.thumbnail || item.image_url || item.img || ''
      const url = item.url || item.gallery_url || item.link || image
      return {
        id: item.id || url || `img-${idx}`,
        title: item.title || item.name || item.alt || `Gallery #${idx + 1}`,
        image,
        url,
      }
    })
    .filter((x) => x.image || x.url)
}

export async function fetchPhotosByTag(tag) {
  const slug = tag.trim().toLowerCase().replace(/\s+/g, '-')
  const data = await getJson(API_BASE, `/pornpics/tag-image-links?tag=${encodeURIComponent(slug)}`)
  return normalizePhotoItems(data)
}

export async function searchPhotos(query) {
  const data = await getJson(API_BASE, `/pornpics/search?query=${encodeURIComponent(query.trim())}`)
  return normalizePhotoItems(data)
}

/* ---------------- SEXSTORIES (STORIES) ---------------- */

export async function fetchStoryGenres() {
  const data = await getJson(API_BASE, '/sexstories/genres')
  const list = Array.isArray(data) ? data : Array.isArray(data?.genres) ? data.genres : []
  return list.map((g, idx) =>
    typeof g === 'string'
      ? { id: `g-${idx}`, name: g }
      : { id: String(g.id || g.name || idx), name: g.name || g.genre || g.title || String(g) }
  )
}

function normalizeStories(data) {
  const list = Array.isArray(data?.stories) ? data.stories : Array.isArray(data) ? data : []
  return list.map((s, idx) => ({
    id: s.story_url || s.url || `story-${idx}`,
    title: s.title || 'Untitled Story',
    author: s.author || s.author_name || '',
    category: s.category || s.genre || '',
    date: s.date || s.published || '',
    summary: s.summary || s.description || s.excerpt || '',
    url: s.story_url || s.url || '',
  }))
}

export async function fetchStoriesHome() {
  const data = await getJson(API_BASE, '/sexstories/home')
  return normalizeStories(data)
}

export async function searchStories({ keywords = '', genre = '', page = 1 } = {}) {
  const params = new URLSearchParams({ page: String(page) })
  if (keywords.trim()) params.set('keywords', keywords.trim())
  if (genre.trim()) params.set('genre', genre.trim())
  const data = await getJson(API_BASE, `/sexstories/search?${params.toString()}`)
  return normalizeStories(data)
}

export async function fetchStoryDetail(storyUrl) {
  return getJson(API_BASE, `/sexstories/story?story_url=${encodeURIComponent(storyUrl)}`)
}

/* ---------------- PERFORMERS (PORNSTAR / BOOBPEDIA / FREEONES) ---------------- */

export async function fetchPerformerProfile(provider, name) {
  const q = name.trim()
  if (!q) throw new Error('Please enter a performer name')
  if (provider === 'boobpedia') {
    return getJson(API_BASE, `/boobpedia/pornstar-information?name=${encodeURIComponent(q)}`)
  }
  if (provider === 'freeones') {
    return getJson(API_BASE, `/freeones/model-information?model_name=${encodeURIComponent(q)}`)
  }
  return getJson(API_BASE, `/pornstar/pornstar-data?name=${encodeURIComponent(q)}`)
}

/* ---------------- ENGINE SERVICE (PORT 8005) ---------------- */

export async function fetchEngineAnalytics() {
  return getJson(ENGINE_BASE, '/scraper/analytics')
}

export async function fetchEngineProjects() {
  return getJson(ENGINE_BASE, '/scraper/fetch-projects')
}

export async function fetchEngineTasks() {
  return getJson(ENGINE_BASE, '/tasks/fetch-tasks')
}

export async function createEngineProject(projectName, keywords) {
  const params = new URLSearchParams({
    project_name: projectName.trim(),
    keywords: keywords.trim(),
  })
  return getJson(ENGINE_BASE, `/scraper/create-project?${params.toString()}`, {
    method: 'POST',
  })
}

export async function fetchKeywordInfo(query) {
  const params = new URLSearchParams({ query: query.trim(), max_pages: '2' })
  return getJson(ENGINE_BASE, `/keywords/keyword-information?${params.toString()}`)
}

export async function fetchTopPerformers() {
  return getJson(ENGINE_BASE, '/pornstar-calculation/fetch-top-50-daily-gain')
}
