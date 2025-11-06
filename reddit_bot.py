import praw
import os
from typing import Optional

class RedditBot:
    def __init__(self):
        """Initialize the Reddit bot with PRAW"""
        self.reddit = None
        self.setup_reddit_instance()
    
    def setup_reddit_instance(self):
        """Setup Reddit instance using PRAW"""
        try:
            self.reddit = praw.Reddit(
                client_id="",  # Add your client ID here
                client_secret="",  # Add your client secret here
                user_agent="RedditBot/1.0 by YourUsername",  # Update with your username
                username="",  # Add your Reddit username (optional)
                password=""   # Add your Reddit password (optional)
            )
            
            # Test the connection
            if self.reddit:
                print("Reddit instance created successfully!")
                # Check if we're authenticated
                try:
                    user = self.reddit.user.me()
                    if user:
                        print(f"Authenticated as: {user.name}")
                    else:
                        print("Running in read-only mode (no authentication)")
                except Exception as e:
                    print(f"Authentication check failed: {e}")
                    print("Running in read-only mode")
                    
        except Exception as e:
            print(f"Error setting up Reddit instance: {e}")
    
    def get_subreddit_posts(self, subreddit_name: str, limit: int = 10, sort_type: str = "hot"):
        """
        Get posts from a specific subreddit
        
        Args:
            subreddit_name (str): Name of the subreddit
            limit (int): Number of posts to retrieve
            sort_type (str): Sort type - 'hot', 'new', 'top', 'rising'
        """
        if not self.reddit:
            print("Reddit instance not available")
            return []
        
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            posts = []
            
            if sort_type == "hot":
                submissions = subreddit.hot(limit=limit)
            elif sort_type == "new":
                submissions = subreddit.new(limit=limit)
            elif sort_type == "top":
                submissions = subreddit.top(limit=limit)
            elif sort_type == "rising":
                submissions = subreddit.rising(limit=limit)
            else:
                print(f"Invalid sort type: {sort_type}")
                return []
            
            for submission in submissions:
                post_data = {
                    'title': submission.title,
                    'score': submission.score,
                    'id': submission.id,
                    'url': submission.url,
                    'author': str(submission.author) if submission.author else '[deleted]',
                    'created_utc': submission.created_utc,
                    'num_comments': submission.num_comments,
                    'selftext': submission.selftext[:200] + '...' if len(submission.selftext) > 200 else submission.selftext
                }
                posts.append(post_data)
            
            return posts
            
        except Exception as e:
            print(f"Error retrieving posts from r/{subreddit_name}: {e}")
            return []
    
    def search_posts(self, query: str, subreddit_name: Optional[str] = None, limit: int = 10):
        """
        Search for posts containing specific keywords
        
        Args:
            query (str): Search query
            subreddit_name (str): Specific subreddit to search in (optional)
            limit (int): Number of results to return
        """
        if not self.reddit:
            print("Reddit instance not available")
            return []
        
        try:
            if subreddit_name:
                subreddit = self.reddit.subreddit(subreddit_name)
                search_results = subreddit.search(query, limit=limit)
            else:
                search_results = self.reddit.subreddit("all").search(query, limit=limit)
            
            posts = []
            for submission in search_results:
                post_data = {
                    'title': submission.title,
                    'score': submission.score,
                    'id': submission.id,
                    'url': submission.url,
                    'subreddit': str(submission.subreddit),
                    'author': str(submission.author) if submission.author else '[deleted]',
                    'created_utc': submission.created_utc,
                    'num_comments': submission.num_comments
                }
                posts.append(post_data)
            
            return posts
            
        except Exception as e:
            print(f"Error searching for posts: {e}")
            return []
    
    def get_post_comments(self, post_id: str, limit: int = 10):
        """
        Get comments from a specific post
        
        Args:
            post_id (str): Reddit post ID
            limit (int): Number of comments to retrieve
        """
        if not self.reddit:
            print("Reddit instance not available")
            return []
        
        try:
            submission = self.reddit.submission(id=post_id)
            submission.comments.replace_more(limit=0)  # Remove "more comments" objects
            
            comments = []
            for comment in submission.comments[:limit]:
                comment_data = {
                    'id': comment.id,
                    'author': str(comment.author) if comment.author else '[deleted]',
                    'body': comment.body,
                    'score': comment.score,
                    'created_utc': comment.created_utc
                }
                comments.append(comment_data)
            
            return comments
            
        except Exception as e:
            print(f"Error retrieving comments for post {post_id}: {e}")
            return []

def main():
    """Main function to demonstrate the Reddit bot functionality"""
    print("Initializing Reddit Bot...")
    bot = RedditBot()
    
    if not bot.reddit:
        print("Failed to initialize Reddit connection. Please check your credentials.")
        return
    
    # Example usage - uncomment and modify as needed
    
    # # Get hot posts from a subreddit
    # print("\n--- Getting hot posts from r/python ---")
    # posts = bot.get_subreddit_posts("python", limit=5)
    # for i, post in enumerate(posts, 1):
    #     print(f"{i}. {post['title']} (Score: {post['score']})")
    
    # # Search for posts
    # print("\n--- Searching for Python-related posts ---")
    # search_results = bot.search_posts("machine learning", limit=3)
    # for i, post in enumerate(search_results, 1):
    #     print(f"{i}. {post['title']} in r/{post['subreddit']} (Score: {post['score']})")
    
    # # Get comments from a specific post (replace with actual post ID)
    # # print("\n--- Getting comments from a post ---")
    # # comments = bot.get_post_comments("post_id_here", limit=5)
    # # for i, comment in enumerate(comments, 1):
    # #     print(f"{i}. {comment['author']}: {comment['body'][:100]}...")
    
    print("Reddit bot setup complete! Add your credentials and uncomment example code to test.")

if __name__ == "__main__":
    main()