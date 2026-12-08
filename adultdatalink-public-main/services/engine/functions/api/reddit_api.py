import praw
import requests
import time

class RedditApi(object):
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.reddit = praw.Reddit(
            client_id=config.CREDENTIALS['CLIENT_ID'],
            client_secret=config.CREDENTIALS['CLIENT_SECRET'],
            password=config.CREDENTIALS['PASSWORD'],
            user_agent=config.CREDENTIALS['USER_AGENT'],
            username=config.CREDENTIALS['USERNAME'],
        )

    def get_bearer_token(self):
        client_auth = requests.auth.HTTPBasicAuth(self.config.CREDENTIALS['CLIENT_ID'], self.config.CREDENTIALS['CLIENT_SECRET'])
        post_data = {"grant_type": "password", "username": self.config.CREDENTIALS['USERNAME'], "password": self.config.CREDENTIALS['PASSWORD']}
        headers = {"User-Agent": self.config.CREDENTIALS['USER_AGENT']}
        response = requests.post("https://www.reddit.com/api/v1/access_token", auth=client_auth, data=post_data, headers=headers)
        return response.json()

    def submit_post(self, subreddit_name, title, url):
        try:
            self.check_rate_limit()
            subreddit = self.reddit.subreddit(subreddit_name)
            subreddit.submit(title, url=url)
            self.logger.log(message=f"Post titled '{title}' with URL '{url}' successfully submitted to r/{subreddit.display_name}", severity="info")

        except praw.exceptions.APIException as e:
            self.logger.log(message=f"APIException: {e}", severity="error")
        except praw.exceptions.RedditAPIException as e:
            self.logger.log(message=f"RedditAPIException: {e}", severity="error")
        except Exception as e:
            self.logger.log(message=f"An error occurred: {e}", severity="error")

    def check_rate_limit(self):
        rate_limit_info = self.reddit.auth.limits
        if rate_limit_info['remaining'] is None or rate_limit_info['reset_timestamp'] is None:
            self.logger.log(message="Rate limit information is not available. Skipping rate limit check.", severity="info")
            return

        rate_limit_remaining = int(rate_limit_info['remaining'])
        rate_limit_reset_time = int(rate_limit_info['reset_timestamp']) - time.time()
        if rate_limit_remaining == 0:
            self.logger.log(message=f"Rate limit reached. Sleeping for {rate_limit_reset_time} seconds.", severity="warning")
            time.sleep(rate_limit_reset_time)
        else:
            self.logger.log(message=f"Rate limit remaining: {rate_limit_remaining}. Time until reset: {rate_limit_reset_time} seconds.", severity="warning")  

    def approve_posts(self, subreddit_name):
        subreddit = self.reddit.subreddit(subreddit_name)
        for submission in subreddit.mod.unmoderated(limit=None):
            submission.mod.approve()
            print(f'Approved post: {submission.title}')

    def get_user_posts(self, username: str, limit: int):
        user = self.reddit.redditor(username)

        submissions = []
        for submission in user.submissions.new(limit=limit):
            submissions.append(submission)

        self.check_rate_limit()

        return submissions