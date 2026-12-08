import asyncio
import aiohttp
import json
import sys
import math
import datetime as dt

from typing import Optional, List
# Comprehensive stop words list
STOP_WORDS = {
    "the", "and", "to", "with", "he", "her", "on", "in", "at", "while", "me", "my", "is",
    "of", "a", "for", "i", "she", "his", "this", "that", "it", "as", "by", "you", "from",
    "after", "was", "are", "not", "do", "an", "be", "has", "have", "or", "they", "him",
    "what", "like", "all", "no", "yes", "so", "but", "if", "then", "when", "where",
    "gets", "hot", "sexy", "new", "best", "top", "free", "watch", "video", "porn",
    "xxx", "now", "out", "up", "down", "off", "into", "over", "under", "play", "see",
    "good", "bad", "one", "two", "more", "time", "just", "only", "here", "there",
    "live", "online", "stream", "cam", "webcam", "show", "clip", "scene", "full",
    "movie", "trailer", "teaser", "exclusive", "premium", "hd", "high", "quality",
    "real", "raw", "wild", "crazy", "dirty", "naughty", "nasty", "horny", "wet",
    "hard", "soft", "fast", "slow", "deep", "long", "short", "quick", "easy",
    "fun", "love", "sex", "erotic", "sensual", "passionate", "steamy", "lust",
    "bang", "screw", "ride", "touch", "lick", "kiss", "suck", "fuck", "cum",
    "enjoy", "please", "pleasure", "tease", "strip", "dance", "shake", "spread",
    "open", "close", "take", "give", "make", "go", "come", "back", "front",
    "inside", "outside", "around", "before", "during", "again", "first", "last",
    "always", "never", "ever", "some", "any", "every", "other", "next", "old",
    "young", "great", "awesome", "amazing", "perfect", "beautiful", "gorgeous",
    "pretty", "cute", "sweet", "nice", "cool", "super", "ultra", "mega", "total",
    "daily", "weekly", "monthly", "today", "tonight", "latest", "updated",
    "available", "join", "click", "download", "view", "views", "rated", "stars"
}

INDUSTRY_BOOST_WORDS = {
    "stepmom", "stepdad", "stepsister", "stepbrother", "milf", "teen", "big", "cock",
    "sucks", "fucks", "anal", "pov", "creampie", "blowjob", "hardcore", "amateur",
    "lesbian", "threesome", "gangbang", "public",
    "daddy", "mommy", "cougar", "bbw", "ebony", "latina", "asian", "interracial",
    "squirt", "orgy", "dp", "double", "facial", "cumshot", "busty", "petite",
    "femdom", "bdsm", "roleplay", "taboo", "cheating", "swinger", "vr", "4k",
    "solo", "masturbation", "cuckold", "trans", "gay", "bisexual", "fetish",
    "outdoor", "office", "school", "stepfamily", "mature", "granny", "gilf", "twink",
    "bear", "jock", "chubby", "curvy", "skinny",
    "blonde", "brunette", "redhead", "tattoo", "piercing", "hairy", "shaved",
    "pussy", "ass", "tits", "boobs", "dick", "balls", "clit", "nipples",
    "rimming", "fingering", "fisting", "spanking", "whipping", "bondage", "gag",
    "pegging", "strapon", "dildo", "vibrator", "toy", "plug", "machine", "sybian",
    "bukkake", "gloryhole", "footjob", "handjob", "titjob", "deepthroat", "gagging",
    "swallowing", "spit", "piss", "golden", "shower", "scat", "kinky", "pervert",
    "voyeur", "exhibitionist", "caught", "hidden", "spy", "camgirl", "camguy",
    "cosplay", "uniform", "maid", "nurse", "teacher", "student", "cop", "prison",
    "gym", "beach", "pool", "car", "truck", "bus", "train", "plane", "hotel",
    "party", "club", "bar", "stripper", "escort", "hooker", "wife", "husband",
    "girlfriend", "boyfriend", "ex", "neighbor", "boss", "coworker", "stepson",
    "stepdaughter", "aunt", "uncle", "cousin", "incest", "forbidden", "secret",
    "massage", "oil", "tantric", "yoga", "workout", "sport", "athlete", "cheerleader",
    "8k", "360", "virtual", "augmented", "reality", "animated", "hentai", "cartoon",
    "3d", "cgi", "pornstar", "model", "idol", "celebrity", "parody", "compilation",
    "pmv", "asmr", "audio", "binaural", "hypno", "mind", "control", "breeding",
    "pregnant", "lactating", "milking", "giantess", "shrink", "vore", "monster",
    "alien", "tentacle", "robot", "cyborg", "furry", "anthro", "beast", "pet",
    "latex", "leather", "rubber", "nylon", "pantyhose", "stockings", "heels",
    "lingerie", "bikini", "thong", "panties", "bra", "corset", "garter", "fishnet"
}


DATE_FIELDS = {
    "pornhub": "publish_date",
    "eporner": "added",
    "redgifs": "create_date",
    "xnxx": None,
    "xvideos": None,
    "letsjerktv": None
}

# Parse views into a float
def parse_views(view_str):
    # If already a number, return it as float
    if isinstance(view_str, (int, float)):
        return float(view_str or 0)

    # Convert to string and clean it
    view_str = str(view_str).lower().replace(",", "").strip()
    
    # Check if the string is a valid numeric format
    if not view_str or view_str in ("n/a", "na", "none", ""):
        return None  # Return None for invalid/non-numeric values
    
    multiplier = 1.0
    if "m" in view_str:
        multiplier = 1000000.0
        view_str = view_str.replace("m", "")
    elif "k" in view_str:
        multiplier = 1000.0
        view_str = view_str.replace("k", "")

    try:
        return float(view_str) * multiplier
    except ValueError:
        return None


def extract_keywords(text: Optional[str]) -> List[str]:
    """Extract long-tail keywords from title or keywords field, handling None or non-string inputs."""
    if text is None or not isinstance(text, str) or not text.strip():
        return []
    
    # Split keywords by commas if it's a keyword field, or treat as title
    if ',' in text:
        words = [w.strip().lower() for w in text.split(',') if w.strip()]
    else:
        words = [w.strip().lower() for w in text.split() if w.strip()]
    
    # Remove stop words and single characters
    words = [w for w in words if len(w) > 1 and w not in STOP_WORDS]
    
    # Generate n-grams (2 to 4 words) for long-tail keywords
    keywords = []
    for n in range(2, 5):
        for i in range(len(words) - n + 1):
            phrase = ' '.join(words[i:i+n])
            if len(phrase.split()) == n:  # Ensure exact n-gram length
                keywords.append(phrase)
    
    return keywords

    
def get_rating(video):
    # Try to get 'rate' or 'rating' from the video dictionary
    rating_value = video.get('rate') or video.get('rating', 0.1)
    
    # Handle different rating formats
    if isinstance(rating_value, (int, float)):
        # If it's already a number, ensure it's a float
        return float(rating_value or 0.1)
    elif isinstance(rating_value, str):
        # If it's a string, check if it's a percentage
        rating_str = rating_value.strip()
        if rating_str.endswith('%'):
            # Convert percentage string (e.g., "85%") to float (e.g., 0.85)
            try:
                return float(rating_str.rstrip('%')) / 100.0
            except ValueError:
                return 0.1
        else:
            # Try to convert plain string to float (e.g., "4.5")
            try:
                return float(rating_str or 0.1)
            except ValueError:
                return 0.1
    else:
        # Default to 0.1 if value is neither number nor string
        return 0.1

def calculate_trending_keywords(data):
    if not data or not isinstance(data, list):
        print("No valid data retrieved.")
        return [], {}

    keyword_freq = {}
    keyword_views = {}
    keyword_videos = {}
    keyword_sites = {}  # New: Track sites per keyword
    site_keyword_counts = {}  # New: Track keywords per site
    total_views = 0.0
    total_videos = len(data)
    
    for i, item in enumerate(data):
        title = item["name"]
        views = parse_views(item["views"])
        site = item["site"]
        total_views += views
        keywords = extract_keywords(title)

        unique_keywords = set(keywords)
        for keyword in unique_keywords:
            keyword_freq[keyword] = keyword_freq.get(keyword, 0) + 1
            keyword_views[keyword] = keyword_views.get(keyword, 0) + views
            keyword_videos[keyword] = keyword_videos.get(keyword, []) + [views]
            # Track sites for this keyword
            if keyword not in keyword_sites:
                keyword_sites[keyword] = {}
            keyword_sites[keyword][site] = keyword_sites[keyword].get(site, 0) + 1
            # Track keywords for this site
            if site not in site_keyword_counts:
                site_keyword_counts[site] = {}
            site_keyword_counts[site][keyword] = site_keyword_counts[site].get(keyword, 0) + 1
        
        progress = (i + 1) / total_videos * 100
        sys.stdout.write(f"\rProcessing videos: {i + 1}/{total_videos} ({progress:.1f}%)")
        sys.stdout.flush()
    
    print()

    mean_views = total_views / total_videos if total_videos > 0 else 0.0
    views_variance = sum((parse_views(item["views"]) - mean_views) ** 2 for item in data) / total_videos if total_videos > 0 else 0.0
    views_std_dev = math.sqrt(views_variance) if views_variance > 0 else 1.0

    keyword_stats = []
    for keyword in keyword_freq:
        if keyword_freq[keyword] < 2 or len(keyword.split()) < 2:
            continue
        
        phrase_length = len(keyword.split())
        freq = keyword_freq[keyword]
        total_views_keyword = keyword_views[keyword]
        views_list = keyword_videos[keyword]
        
        mean_views_keyword = total_views_keyword / freq
        variance_keyword = sum((view - mean_views_keyword) ** 2 for view in views_list) / freq if freq > 0 else 0.0
        std_dev_keyword = math.sqrt(variance_keyword) if variance_keyword > 0 else 1.0
        
        specificity_score = math.log(freq + 1) / math.log(total_videos + 1)
        view_consistency = 1.0 / (1.0 + std_dev_keyword / mean_views_keyword) if mean_views_keyword > 0 else 0.0
        
        industry_boost = 1.0 + 0.5 * sum(1 for boost_word in INDUSTRY_BOOST_WORDS if boost_word in keyword.split())
        
        norm_freq = freq / total_videos
        log_views = math.log(total_views_keyword + 1)
        length_boost = math.pow(phrase_length, 1.5)
        momentum_score = (norm_freq * log_views * length_boost * view_consistency * industry_boost) / (1.0 + specificity_score)
        
        keyword_stats.append({
            "keyword": keyword,
            "phrase_length": phrase_length,
            "frequency": freq,
            "total_views": total_views_keyword,
            "mean_views": mean_views_keyword,
            "standard_deviation": std_dev_keyword,
            "specificity_score": specificity_score,
            "view_consistency": view_consistency,
            "industry_boost": industry_boost,
            "momentum_score": momentum_score,
            "sites": keyword_sites[keyword]
        })

    keyword_stats.sort(key=lambda x: x["momentum_score"], reverse=True)
    return keyword_stats, site_keyword_counts




def parse_date(date_str):
    """Parse various date formats into a datetime object."""
    if not date_str:
        return None
    try:
        # Handle ISO formats with or without timezone
        if '+' in date_str or 'T' in date_str:
            return dt.datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        # Handle space-separated format (e.g., "2025-03-27 15:14:26")
        return dt.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return None
