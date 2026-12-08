from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import JSONResponse, FileResponse

from core import config
from functions import *


logger = Logger(config)
router = APIRouter(
    prefix="/reddit",
    tags=["reddit"],
    responses={404: {"description": "Not found"}}
)

@router.get("/fetch-reddit-account-data")
async def fetch_reddit_account_data(
    username: Union[str, None] = Query(None, description="Reddit account username"),
    limit: Union[int, None] = Query(10, le=1000, ge=1, description="Number of results to return (max 1000)"),
    ):
    try:
            
        try:
            limit = int(limit)
        except ValueError:
            limit = 10

        reddit_api = RedditApi(config, logger)
        posts = reddit_api.get_user_posts(username=username, limit=limit)

        dict_posts = []

        for post in posts:
            dict_post = post.__dict__

            dict_post['subreddit'] = post.subreddit.display_name
            dict_post['redditor'] = post.author.name
            dict_post['author'] = post.author.name
            dict_post['datetime'] = str(dt.datetime.fromtimestamp(post.created_utc))
            dict_post['created_utc'] = str(dt.datetime.fromtimestamp(post.created_utc))

            dict_post.pop('_reddit', None)
            dict_posts.append(dict_post)

        post_dates = [str(post['created_utc']) for post in dict_posts]
        post_upvotes = [post['ups'] for post in dict_posts]
        post_comments = [post['num_comments'] for post in dict_posts]
        post_upvote_ratios = [post['upvote_ratio'] for post in dict_posts]
        post_gilded = [post['gilded'] for post in dict_posts]
        post_types = [1 if post['is_self'] else 0 for post in dict_posts]

        total_posts = len(dict_posts)
        total_upvotes = sum(post_upvotes)
        total_comments = sum(post_comments)

        
        subreddit_activity = defaultdict(int)
        for post in dict_posts:
            subreddit_activity[post['subreddit']] += post['ups']


        analytics = {
            'total_posts': total_posts,
            'total_upvotes': total_upvotes,
            'total_comments': total_comments,
            'avg_score': round(total_upvotes / total_posts if total_posts > 0 else 0, 2),
            'avg_upvote_ratio': round(sum(post_upvote_ratios) / total_posts if total_posts > 0 else 0, 2),
            'avg_comments_per_post': round(total_comments / total_posts, 2) if total_posts > 0 else 0,
            'avg_upvotes_per_post': round(total_upvotes / total_posts, 2) if total_posts > 0 else 0,
            'total_gilded': sum(post_gilded),
            'most_active_subreddit': max(subreddit_activity, key=subreddit_activity.get, default=None),
            'highest_upvoted_post_title': max(posts, key=lambda p: p.ups, default=None).permalink if max(posts, key=lambda p: p.ups, default=None) else None,
            'engagement_rate': round((total_comments / total_upvotes) * 100, 2) if total_upvotes > 0 else 0,
            'avg_age_of_posts': round(sum((dt.datetime.now() - dt.datetime.fromtimestamp(post.created_utc)).total_seconds() for post in posts if post.created_utc is not None and isinstance(post.created_utc, (int, float))) / total_posts / 86400, 2) if total_posts > 0 else 0,
            'post_type_distribution': {
                'self_posts': sum(post_types),
                'link_posts': total_posts - sum(post_types)
         
            }
        }

        response_data = {
            'username': username,
            'post_dates': post_dates[::-1],
            'post_upvotes': post_upvotes[::-1],
            'analytics': analytics,
            'overall_performance': [upvotes + comments for upvotes, comments in zip(post_upvotes, post_comments)][::-1],
            'posts': dict_posts,
            'subreddits': list(subreddit_activity.keys()),
            'likes_per_subreddit': list(subreddit_activity.values())
        }

        return response_data

    except Exception as e:
        return {'error': str(e)}
