const API_BASE = (import.meta.env.VITE_API_BASE || '/api').replace(/\/+$/, '')
const ENGINE_BASE = (import.meta.env.VITE_ENGINE_BASE || '/engine-api').replace(/\/+$/, '')

export const INDIVIDUAL_SOURCES = [
  { id: 'eporner', label: 'Eporner' },
  { id: 'xvideos', label: 'XVideos' },
  { id: 'xnxx', label: 'XNXX' },
  { id: 'hqporner', label: 'HQPorner' },
  { id: 'egooners', label: 'Egooners' },
  { id: 'redgifs', label: 'RedGifs' },
  { id: 'redtube', label: 'RedTube' },
  { id: 'pornhub', label: 'Pornhub' },
  { id: 'xhamster', label: 'xHamster' },
  { id: 'erome', label: 'Erome' },
  { id: 'motherless', label: 'Motherless' },
  { id: 'barelist', label: 'Barelist' },
  { id: 'spankbang', label: 'SpankBang' },
  { id: 'tnaflix', label: 'TNAFlix' },
  { id: 'letsjerktv', label: 'LetsJerkTV' },
]

export const SOURCES = [{ id: 'all', label: 'All Sources' }, ...INDIVIDUAL_SOURCES]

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
  const { timeoutMs = 45000, ...fetchOpts } = options
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const res = await fetch(`${base}${path}`, {
      ...fetchOpts,
      signal: fetchOpts.signal || controller.signal,
    })
    if (!res.ok) {
      let detail = ''
      try {
        const errData = await res.json()
        detail = errData?.detail
          ? ` (${typeof errData.detail === 'string' ? errData.detail : JSON.stringify(errData.detail)})`
          : ''
      } catch {
        // ignore
      }
      throw new Error(`API error ${res.status}${detail}`)
    }
    return res.json()
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw new Error('Request timed out (server may be waking up). Please tap Retry.')
    }
    throw err
  } finally {
    clearTimeout(timer)
  }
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

  if (source === 'redgifs') {
    try {
      const data = await getJson(API_BASE, '/redgifs/tags?trending=true')
      const list = Array.isArray(data?.items) ? data.items : []
      const mapped = list
        .map((t) => (typeof t === 'string' ? t : t?.name))
        .filter(Boolean)
        .map((name) => ({ id: name.toLowerCase(), name }))
      if (mapped.length > 0) return mapped
    } catch {
      // fall through
    }
  }

  if (source === 'tnaflix') {
    try {
      const data = await getJson(API_BASE, '/tnaflix/categories')
      const list = Array.isArray(data) ? data : []
      const mapped = list
        .filter((c) => c && c.title)
        .map((c) => ({ id: c.title.toLowerCase(), name: c.title }))
      if (mapped.length > 0) return mapped
    } catch {
      // fall through
    }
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
  try {
    const data = await getJson(API_BASE, '/redtube/categories')
    const list = data?.categories || []
    const mapped = list
      .filter((item) => item && item.category)
      .map((item) => ({
        id: String(item.id ?? item.category),
        name: item.category,
      }))
    if (mapped.length > 0) return mapped
  } catch {
    // Fall back to XVideos categories when RedTube is unavailable (e.g. cloud IP block)
  }

  const fallback = await getJson(API_BASE, '/xvideos/categories')
  const fbList = Array.isArray(fallback) ? fallback : []
  const ignore = new Set(['All tags', 'Straight', 'Gay', 'Trans'])
  return fbList
    .filter((name) => typeof name === 'string' && name.trim() && !ignore.has(name) && /^[\x20-\x7E]+$/.test(name))
    .map((name) => ({ id: name.toLowerCase(), name }))
}

function interleaveUniqueVideos(lists) {
  const seen = new Set()
  const merged = []
  const maxLen = Math.max(0, ...lists.map((l) => l.length))
  for (let i = 0; i < maxLen; i++) {
    for (const list of lists) {
      const item = list[i]
      if (!item) continue
      const key = item.url || item.id
      if (seen.has(key)) continue
      seen.add(key)
      merged.push(item)
    }
  }
  return merged
}

export async function fetchVideos({
  source = 'all',
  query = '',
  category = '',
  page = 1,
  onPartial,
} = {}) {
  const safePage = Math.max(1, Number(page) || 1)
  const cleanQuery = query.trim()
  const cleanCategory = category.trim()

  if (source === 'all') {
    const collected = new Map()
    let anyHasMore = false

    const emit = () => {
      if (!onPartial) return
      const lists = Array.from(collected.values())
      if (lists.length === 0) return
      onPartial({
        items: interleaveUniqueVideos(lists),
        page: safePage,
        totalPages: null,
        hasMore: anyHasMore,
      })
    }

    await Promise.allSettled(
      INDIVIDUAL_SOURCES.map((s) =>
        fetchSingleSourceVideos({
          source: s.id,
          query: cleanQuery,
          category: cleanCategory,
          page: safePage,
        }).then((res) => {
          if (Array.isArray(res?.items) && res.items.length > 0) {
            // Keep up to 16 items per source in combined feed so mobile DOM stays light & fast
            collected.set(s.id, res.items.slice(0, 16))
            if (res.hasMore) anyHasMore = true
            emit()
          }
          return res
        })
      )
    )

    const merged = interleaveUniqueVideos(Array.from(collected.values()))
    return {
      items: merged,
      page: safePage,
      totalPages: null,
      hasMore: anyHasMore,
    }
  }

  return fetchSingleSourceVideos({
    source,
    query: cleanQuery,
    category: cleanCategory,
    page: safePage,
  })
}

async function fetchSingleSourceVideos({ source = 'redtube', query = '', category = '', page = 1 } = {}) {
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

  if (source === 'xnxx') {
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ') || 'trending'
    const params = new URLSearchParams({
      query: q,
      mode: cleanQuery || cleanCategory ? 'default' : 'hits',
      page_number: String(safePage),
    })
    const data = await getJson(API_BASE, `/xnxx/search?${params.toString()}`)
    const posts = Array.isArray(data?.results?.posts)
      ? data.results.posts
      : Array.isArray(data?.posts)
        ? data.posts
        : []
    return {
      items: posts.map((v, idx) => {
        const videoUrl = v.video_url || ''
        const idMatch = videoUrl.match(/\/video-([a-zA-Z0-9]+)/)
        const embedUrl = idMatch ? `https://www.xnxx.com/embedframe/${idMatch[1]}` : ''
        return {
          id: videoUrl || `xn-${safePage}-${idx}`,
          title: v.title || 'Untitled',
          thumb: v.image_url || '',
          duration: v.duration || v.resolution || '',
          views: formatViews(v.views),
          rating: v.rating || '',
          url: videoUrl,
          embedUrl,
          source: 'XNXX',
        }
      }),
      page: safePage,
      totalPages: null,
      hasMore: posts.length > 0,
    }
  }

  if (source === 'redgifs') {
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ')
    let data
    if (q) {
      const params = new URLSearchParams({
        media_type: 'gif',
        search_text: q,
        count: '24',
        page: String(safePage),
      })
      data = await getJson(API_BASE, `/redgifs/search?${params.toString()}`)
    } else {
      const params = new URLSearchParams({
        count: '24',
        page: String(safePage),
        media_type: 'g',
      })
      data = await getJson(API_BASE, `/redgifs/feed?${params.toString()}`)
    }
    const items = Array.isArray(data?.items) ? data.items : []
    return {
      items: items.map((v, idx) => {
        const id = v.id || `rg-${safePage}-${idx}`
        const urls = v.urls || {}
        const tagTitle = Array.isArray(v.tags) && v.tags.length > 0 ? v.tags.slice(0, 4).join(' • ') : ''
        return {
          id: `rg-${id}`,
          title: v.title || tagTitle || (v.username ? `@${v.username}` : 'RedGifs Clip'),
          thumb: urls.poster || urls.thumbnail || '',
          duration: formatDuration(v.duration),
          views: formatViews(v.views),
          rating: v.likes ? `${formatViews(v.likes)} ♥` : '',
          url: urls.web_url || (v.id ? `https://www.redgifs.com/watch/${v.id}` : ''),
          embedUrl: v.id ? `https://www.redgifs.com/ifr/${v.id}` : '',
          source: 'RedGifs',
        }
      }),
      page: safePage,
      totalPages: null,
      hasMore: items.length >= 12,
    }
  }

  if (source === 'tnaflix') {
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ')
    let data
    if (q) {
      const params = new URLSearchParams({ query: q, page: String(safePage) })
      data = await getJson(API_BASE, `/tnaflix/search?${params.toString()}`)
    } else {
      const params = new URLSearchParams({ page: String(safePage - 1), feed_type: 'new' })
      data = await getJson(API_BASE, `/tnaflix/feed?${params.toString()}`)
    }
    const videos = Array.isArray(data) ? data : Array.isArray(data?.videos) ? data.videos : []
    return {
      items: videos.map((v, idx) => {
        const videoUrl = v.url || ''
        const idMatch = videoUrl.match(/video(\d+)/i) || videoUrl.match(/\/(\d+)(?:\/|$)/)
        const embedUrl = idMatch ? `https://player.tnaflix.com/video/${idMatch[1]}` : ''
        return {
          id: videoUrl || `tf-${safePage}-${idx}`,
          title: v.title || 'Untitled',
          thumb: v.thumbnail || v.thumbnail_trailer || '',
          duration: v.duration || '',
          views: formatViews(v.views),
          rating: v.likes && v.likes !== 'N/A' ? String(v.likes) : '',
          url: videoUrl,
          embedUrl,
          source: 'TNAFlix',
        }
      }),
      page: safePage,
      totalPages: null,
      hasMore: videos.length > 0,
    }
  }

  if (source === 'egooners') {
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ')
    let data
    if (q) {
      const params = new URLSearchParams({ query: q, page: String(safePage), per_page: '24' })
      data = await getJson(API_BASE, `/egooners/search?${params.toString()}`)
    } else {
      const params = new URLSearchParams({ page: String(safePage), per_page: '24' })
      data = await getJson(API_BASE, `/egooners/feed?${params.toString()}`)
    }
    const videos = Array.isArray(data?.videos) ? data.videos : []
    return {
      items: videos.map((v, idx) => ({
        id: v.video_url || `eg-${safePage}-${idx}`,
        title: v.title || 'Untitled',
        thumb: v.thumbnail || '',
        duration: '',
        views: '',
        rating: '',
        url: v.video_url || '',
        embedUrl: '',
        source: 'Egooners',
      })),
      page: safePage,
      totalPages: null,
      hasMore: videos.length >= 24,
    }
  }

  if (source === 'hqporner') {
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ')
    let data
    if (q) {
      const params = new URLSearchParams({ query: q, page: String(safePage) })
      data = await getJson(API_BASE, `/hqporner/search?${params.toString()}`)
    } else {
      const params = new URLSearchParams({ page: String(safePage) })
      data = await getJson(API_BASE, `/hqporner/feed?${params.toString()}`)
    }
    const videos = Array.isArray(data?.videos) ? data.videos : Array.isArray(data) ? data : []
    return {
      items: videos.map((v, idx) => ({
        id: v.video_url || `hq-${safePage}-${idx}`,
        title: v.title || 'Untitled',
        thumb: v.thumbnail || '',
        duration: v.duration || '',
        views: '',
        rating: '',
        url: v.video_url || '',
        embedUrl: '',
        source: 'HQPorner',
      })),
      page: safePage,
      totalPages: null,
      hasMore: videos.length > 0,
    }
  }

  if (source === 'spankbang') {
    const params = new URLSearchParams({ section: 'trending', page: String(safePage) })
    const data = await getJson(API_BASE, `/spankbang/feed?${params.toString()}`)
    const videos = Array.isArray(data?.videos) ? data.videos : Array.isArray(data) ? data : []
    return {
      items: videos.map((v, idx) => {
        const videoUrl = v.video_url || ''
        const idMatch = videoUrl.match(/spankbang\.com\/([a-zA-Z0-9]+)\/video/)
        const embedUrl = idMatch ? `https://spankbang.com/${idMatch[1]}/embed/` : ''
        return {
          id: videoUrl || `sb-${safePage}-${idx}`,
          title: v.title || 'Untitled',
          thumb: v.thumbnail && v.thumbnail !== 'N/A' ? v.thumbnail : '',
          duration: v.duration && v.duration !== 'N/A' ? v.duration : '',
          views: v.views && v.views !== 'N/A' ? formatViews(v.views) : '',
          rating: v.like_percentage && v.like_percentage !== 'N/A' ? v.like_percentage : '',
          url: videoUrl,
          embedUrl,
          source: 'SpankBang',
        }
      }),
      page: safePage,
      totalPages: null,
      hasMore: videos.length > 0,
    }
  }

  if (source === 'erome') {
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ')
    let data
    if (q) {
      const params = new URLSearchParams({ query: q, page_number: String(safePage) })
      data = await getJson(API_BASE, `/erome/search?${params.toString()}`)
    } else {
      const params = new URLSearchParams({ feed_type: 'hot', page_number: String(safePage - 1) })
      data = await getJson(API_BASE, `/erome/home?${params.toString()}`)
    }
    const albums = Array.isArray(data) ? data : []
    return {
      items: albums.map((a, idx) => {
        const rawLink = a.album_link || ''
        const url = rawLink.startsWith('http')
          ? rawLink
          : rawLink
            ? `https://www.erome.com${rawLink.startsWith('/') ? '' : '/'}${rawLink}`
            : ''
        return {
          id: url || `er-${safePage}-${idx}`,
          title: a.title || 'Untitled Album',
          thumb: a.thumbnail || '',
          duration: a.video_amount ? `${a.video_amount} vids` : '',
          views: formatViews(a.views),
          rating: a.likes ? `${formatViews(a.likes)} ♥` : '',
          url,
          embedUrl: '',
          source: 'Erome',
        }
      }),
      page: safePage,
      totalPages: null,
      hasMore: albums.length > 0,
    }
  }

  if (source === 'motherless') {
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ') || 'trending'
    const params = new URLSearchParams({
      search_query: q,
      media_type: 'videos',
      page: String(safePage),
    })
    const data = await getJson(API_BASE, `/motherless/search?${params.toString()}`)
    const videos = Array.isArray(data) ? data : []
    return {
      items: videos.map((v, idx) => ({
        id: v.url || `ml-${safePage}-${idx}`,
        title: v.title || 'Untitled',
        thumb: v.thumbnail || '',
        duration: v.duration || '',
        views: formatViews(v.views),
        rating: '',
        url: v.url || '',
        embedUrl: '',
        source: 'Motherless',
      })),
      page: safePage,
      totalPages: null,
      hasMore: videos.length > 0,
    }
  }

  if (source === 'barelist') {
    const q = [cleanCategory, cleanQuery].filter(Boolean).join(' ')
    let data
    if (q) {
      const params = new URLSearchParams({ query: q, search_type: 'videos' })
      data = await getJson(API_BASE, `/barelist/search?${params.toString()}`)
    } else {
      data = await getJson(API_BASE, '/barelist/feed')
    }
    const rawList = Array.isArray(data)
      ? data
      : Array.isArray(data?.videos)
        ? data.videos
        : Array.isArray(data?.results)
          ? data.results
          : []
    const items = rawList
      .filter((v) => v && (v.gallery_url || v.video_url || v.url))
      .map((v, idx) => {
        const url = v.gallery_url || v.video_url || v.url || ''
        const thumb = v.poster && v.poster !== 'N/A' ? v.poster : v.thumbnail || ''
        return {
          id: url || `bl-${safePage}-${idx}`,
          title: v.title || v.video_title || v.model || 'Untitled',
          thumb,
          duration: v.duration || '',
          views: '',
          rating: v.likes && v.likes !== 'N/A' ? String(v.likes) : '',
          url,
          embedUrl: '',
          source: 'Barelist',
        }
      })
    return {
      items,
      page: safePage,
      totalPages: null,
      hasMore: false,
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

/* ---------------- LETSJERKTV EMBED RESOLVER ---------------- */

export async function fetchLetsJerkEmbed(videoUrl) {
  const data = await getJson(
    API_BASE,
    `/letsjerktv/video-information?video_url=${encodeURIComponent(videoUrl)}`
  )
  return data?.embed_url || data?.iframe_src || ''
}

export async function fetchEgoonersMedia(videoUrl) {
  const data = await getJson(
    API_BASE,
    `/egooners/video-info?video_url=${encodeURIComponent(videoUrl)}`
  )
  return {
    embedUrl: data?.embed_url || '',
    videoUrl: data?.video_mp4_url || '',
  }
}

export async function fetchHqpornerEmbed(videoUrl) {
  const data = await getJson(
    API_BASE,
    `/hqporner/video-info?video_url=${encodeURIComponent(videoUrl)}`
  )
  return data?.embed_url || ''
}

export async function fetchEromeMedia(albumUrl) {
  const match = albumUrl.match(/\/a\/([^/?#]+)/)
  const albumId = match ? match[1] : albumUrl
  const data = await getJson(API_BASE, `/erome/album?album_id=${encodeURIComponent(albumId)}`)
  const firstMp4 = Array.isArray(data?.video_sources) ? data.video_sources[0] : ''
  return firstMp4 ? { videoUrl: firstMp4 } : null
}

export async function fetchMotherlessMedia(videoUrl) {
  const match = videoUrl.match(/motherless\.com\/([^/?#]+)/)
  const videoId = match ? match[1] : videoUrl
  const data = await getJson(API_BASE, `/motherless/video?video_id=${encodeURIComponent(videoId)}`)
  const urls = data?.video_urls ? Object.values(data.video_urls) : []
  return urls[0] ? { videoUrl: urls[0] } : null
}

export async function fetchBarelistMedia(videoUrl) {
  const data = await getJson(
    API_BASE,
    `/barelist/video-information?video_id=${encodeURIComponent(videoUrl)}`
  )
  return data?.raw_video_mp4_url ? { videoUrl: data.raw_video_mp4_url } : null
}

/* ---------------- COMBINED PHOTOS (PIMPANDHOST + PORNPICS + AUNTMIA) ---------------- */

function fixImageUrl(url) {
  if (!url || typeof url !== 'string') return ''
  const trimmed = url.trim()
  if (!trimmed) return ''
  if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) return trimmed
  if (trimmed.startsWith('//')) return `https:${trimmed}`
  return `https://${trimmed}`
}

export async function fetchPhotoTags() {
  try {
    const data = await getJson(API_BASE, '/pornpics/tags')
    if (Array.isArray(data)) return data
    if (data && typeof data === 'object') return Object.values(data).filter((x) => typeof x === 'string')
  } catch {
    // ignore if tags endpoint unavailable
  }
  return ['Amateur', 'Anal', 'Asian', 'Babe', 'Big Tits', 'Blonde', 'Brunette', 'Latina', 'MILF', 'Teen']
}

function normalizePhotoItems(data, sourceLabel = 'Photos') {
  const raw = Array.isArray(data)
    ? data
    : Array.isArray(data?.media)
      ? data.media
      : Array.isArray(data?.urls)
        ? data.urls
        : Array.isArray(data?.posts)
          ? data.posts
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
        const img = fixImageUrl(item)
        return {
          id: `${sourceLabel}-${img || idx}`,
          title: `Image #${idx + 1}`,
          image: img,
          url: img,
          source: sourceLabel,
        }
      }
      const image = fixImageUrl(
        item.image || item.src || item.thumb || item.thumbnail || item.image_url || item.img || ''
      )
      const url = fixImageUrl(item.href || item.url || item.gallery_url || item.link || image)
      return {
        id: `${sourceLabel}-${item.id || image || url || idx}`,
        title: item.title || item.image_name || item.name || item.alt || `Gallery #${idx + 1}`,
        image,
        url,
        source: sourceLabel,
      }
    })
    .filter((x) => x.image)
}

function mergeUniquePhotos(lists) {
  const seen = new Set()
  const merged = []
  for (const list of lists) {
    for (const item of list) {
      if (!item.image || seen.has(item.image)) continue
      seen.add(item.image)
      merged.push(item)
    }
  }
  return merged
}

export async function fetchPhotosHome() {
  const results = await Promise.allSettled([
    getJson(API_BASE, '/pimpandhost/category-media?category=Amateur&page=1&per_page=24').then((d) =>
      normalizePhotoItems(d, 'PimpAndHost')
    ),
    getJson(API_BASE, '/pimpandhost/gifs?page=1&per_page=18').then((d) =>
      normalizePhotoItems(d, 'PimpAndHost GIF')
    ),
    getJson(API_BASE, '/auntmia/feed').then((d) => normalizePhotoItems(d, 'AuntMia')),
    getJson(API_BASE, '/motherless/images?image_type=recent&page=1').then((d) =>
      normalizePhotoItems(d, 'Motherless')
    ),
    getJson(API_BASE, '/erome/home?feed_type=hot&page_number=0').then((d) =>
      normalizePhotoItems(
        (Array.isArray(d) ? d : []).map((a) => ({
          id: a.album_link,
          title: a.title,
          image: a.thumbnail,
          url: a.album_link?.startsWith('http')
            ? a.album_link
            : a.album_link
              ? `https://www.erome.com${a.album_link.startsWith('/') ? '' : '/'}${a.album_link}`
              : '',
        })),
        'Erome'
      )
    ),
  ])
  const lists = results.filter((r) => r.status === 'fulfilled').map((r) => r.value)
  return mergeUniquePhotos(lists)
}

export async function fetchPhotosByTag(tag) {
  const clean = tag.trim()
  const slug = clean.toLowerCase().replace(/\s+/g, '-')
  const compact = clean.toLowerCase().replace(/\s+/g, '')
  const pimpCat = clean.charAt(0).toUpperCase() + clean.slice(1)

  const results = await Promise.allSettled([
    getJson(
      API_BASE,
      `/pimpandhost/category-media?category=${encodeURIComponent(pimpCat)}&page=1&per_page=24`
    ).then((d) => normalizePhotoItems(d, 'PimpAndHost')),
    getJson(API_BASE, `/pornpics/tag-image-links?tag=${encodeURIComponent(slug)}`).then((d) =>
      normalizePhotoItems(d, 'PornPics')
    ),
    getJson(API_BASE, `/auntmia/search-by-category?category=${encodeURIComponent(compact)}`).then(
      (d) => normalizePhotoItems(d, 'AuntMia')
    ),
    getJson(
      API_BASE,
      `/motherless/search?search_query=${encodeURIComponent(clean)}&media_type=images&page=1`
    ).then((d) => normalizePhotoItems(d, 'Motherless')),
    getJson(API_BASE, `/erome/search?query=${encodeURIComponent(clean)}&page_number=1`).then((d) =>
      normalizePhotoItems(
        (Array.isArray(d) ? d : []).map((a) => ({
          id: a.album_link,
          title: a.title,
          image: a.thumbnail,
          url: a.album_link?.startsWith('http')
            ? a.album_link
            : a.album_link
              ? `https://www.erome.com${a.album_link.startsWith('/') ? '' : '/'}${a.album_link}`
              : '',
        })),
        'Erome'
      )
    ),
  ])
  const lists = results.filter((r) => r.status === 'fulfilled').map((r) => r.value)
  return mergeUniquePhotos(lists)
}

export async function searchPhotos(query) {
  const clean = query.trim()
  const pimpCat = clean.charAt(0).toUpperCase() + clean.slice(1)
  const compact = clean.toLowerCase().replace(/\s+/g, '')

  const results = await Promise.allSettled([
    getJson(
      API_BASE,
      `/pimpandhost/category-media?category=${encodeURIComponent(pimpCat)}&page=1&per_page=24`
    ).then((d) => normalizePhotoItems(d, 'PimpAndHost')),
    getJson(API_BASE, `/pornpics/search?query=${encodeURIComponent(clean)}`).then((d) =>
      normalizePhotoItems(d, 'PornPics')
    ),
    getJson(API_BASE, `/auntmia/search-by-category?category=${encodeURIComponent(compact)}`).then(
      (d) => normalizePhotoItems(d, 'AuntMia')
    ),
    getJson(
      API_BASE,
      `/motherless/search?search_query=${encodeURIComponent(clean)}&media_type=images&page=1`
    ).then((d) => normalizePhotoItems(d, 'Motherless')),
    getJson(API_BASE, `/erome/search?query=${encodeURIComponent(clean)}&page_number=1`).then((d) =>
      normalizePhotoItems(
        (Array.isArray(d) ? d : []).map((a) => ({
          id: a.album_link,
          title: a.title,
          image: a.thumbnail,
          url: a.album_link?.startsWith('http')
            ? a.album_link
            : a.album_link
              ? `https://www.erome.com${a.album_link.startsWith('/') ? '' : '/'}${a.album_link}`
              : '',
        })),
        'Erome'
      )
    ),
  ])
  const lists = results.filter((r) => r.status === 'fulfilled').map((r) => r.value)
  return mergeUniquePhotos(lists)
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
  const seen = new Set()
  return list
    .map((s, idx) => ({
      id: s.story_url || s.url || `story-${idx}`,
      title: s.title || 'Untitled Story',
      author: s.author || s.author_name || '',
      category: s.category || s.genre || '',
      date: s.date || s.published || '',
      summary: s.summary || s.description || s.excerpt || '',
      url: s.story_url || s.url || '',
    }))
    .filter((s) => {
      if (seen.has(s.id)) return false
      seen.add(s.id)
      return true
    })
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
