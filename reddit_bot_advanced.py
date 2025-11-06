import praw
import os
import sys
from typing import Optional

# Try to import configuration
try:
    import config
    USE_CONFIG_FILE = True
except ImportError:
    USE_CONFIG_FILE = False
    print("Config file not found. Using manual configuration in code.")

class RedditBot:
    def __init__(self):
        """Initialize the Reddit bot with PRAW"""
        self.reddit = None
        self.setup_reddit_instance()
    
    def clean_subreddit_name(self, subreddit_input: str) -> str:
        """Clean and normalize subreddit name input"""
        if not subreddit_input:
            return ""
        
        # Remove 'r/' prefix if present
        if subreddit_input.lower().startswith('r/'):
            return subreddit_input[2:]
        
        # Remove '/r/' prefix if present
        if subreddit_input.lower().startswith('/r/'):
            return subreddit_input[3:]
            
        return subreddit_input
    
    def clean_username(self, username_input: str) -> str:
        """Clean and normalize username input"""
        if not username_input:
            return ""
        
        # Remove 'u/' prefix if present
        if username_input.lower().startswith('u/'):
            return username_input[2:]
        
        # Remove '/u/' prefix if present
        if username_input.lower().startswith('/u/'):
            return username_input[3:]
            
        return username_input
    
    def setup_reddit_instance(self):
        """Setup Reddit instance using PRAW"""
        try:
            # Get credentials from config file or manual entry
            if USE_CONFIG_FILE:
                client_id = getattr(config, 'CLIENT_ID', "")
                client_secret = getattr(config, 'CLIENT_SECRET', "")
                user_agent = getattr(config, 'USER_AGENT', "RedditBot/1.0")
                username = getattr(config, 'REDDIT_USERNAME', "")
                password = getattr(config, 'REDDIT_PASSWORD', "")
            else:
                # Manual configuration - fill these in
                client_id = "CW5HNleFC8ATaZC9qLTTsA"  # Add your client ID here
                client_secret = "1yvOORn-Z_9DqUFYBTVYQHxSBfYHHQ"  # Add your client secret here
                user_agent = "RedditBot/1.0 by greenygreenvegie"  # Update with your username
                username = ""  # Add your Reddit username (optional)
                password = ""   # Add your Reddit password (optional)
            
            self.reddit = praw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=user_agent,
                username=username if username else None,
                password=password if password else None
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
                    print(f"Authentication check: {e}")
                    print("Running in read-only mode")
                    
        except Exception as e:
            print(f"Error setting up Reddit instance: {e}")
            print("Please check your Reddit API credentials.")
    
    def get_subreddit_info(self, subreddit_name: str):
        """Get information about a subreddit"""
        if not self.reddit:
            return None
            
        try:
            clean_name = self.clean_subreddit_name(subreddit_name)
            subreddit = self.reddit.subreddit(clean_name)
            info = {
                'name': subreddit.display_name,
                'title': subreddit.title,
                'subscribers': subreddit.subscribers,
                'description': subreddit.public_description,
                'created_utc': subreddit.created_utc,
                'over18': subreddit.over18
            }
            return info
        except Exception as e:
            print(f"Error getting subreddit info: {e}")
            return None
    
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
            clean_name = self.clean_subreddit_name(subreddit_name)
            subreddit = self.reddit.subreddit(clean_name)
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
                    'selftext': submission.selftext[:200] + '...' if len(submission.selftext) > 200 else submission.selftext,
                    'subreddit': str(submission.subreddit)
                }
                posts.append(post_data)
            
            return posts
            
        except Exception as e:
            clean_name = self.clean_subreddit_name(subreddit_name)
            print(f"Error retrieving posts from r/{clean_name}: {e}")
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
                clean_name = self.clean_subreddit_name(subreddit_name)
                subreddit = self.reddit.subreddit(clean_name)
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
                if hasattr(comment, 'body'):  # Make sure it's a comment and not a MoreComments object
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
    
    def get_user_info(self, username: str):
        """Get information about a Reddit user"""
        if not self.reddit:
            return None
            
        try:
            clean_username = self.clean_username(username)
            user = self.reddit.redditor(clean_username)
            info = {
                'name': user.name,
                'comment_karma': user.comment_karma,
                'link_karma': user.link_karma,
                'created_utc': user.created_utc,
                'is_verified': getattr(user, 'verified', False),
                'has_premium': getattr(user, 'is_gold', False)
            }
            return info
        except Exception as e:
            print(f"Error getting user info: {e}")
            return None

def main():
    """Main function to demonstrate the Reddit bot functionality"""
    print("Initializing Reddit Bot...")
    bot = RedditBot()
    
    if not bot.reddit:
        print("Failed to initialize Reddit connection. Please check your credentials.")
        return
    
    # Interactive menu for testing
    while True:
        print("\n=== Reddit Bot Menu ===")
        print("1. Get subreddit posts")
        print("2. Search for posts")
        print("3. Get subreddit info")
        print("4. Get user info")
        print("5. Get post comments")
        print("0. Exit")
        
        choice = input("\nEnter your choice (0-5): ").strip()
        
        if choice == "0":
            print("Goodbye!")
            break
        elif choice == "1":
            subreddit = input("Enter subreddit name (e.g., 'ahmedabad' or 'r/ahmedabad'): ").strip()
            limit = int(input("Enter number of posts (default 5): ") or 5)
            sort_type = input("Enter sort type (hot/new/top/rising, default hot): ").strip() or "hot"
            
            posts = bot.get_subreddit_posts(subreddit, limit, sort_type)
            clean_subreddit = bot.clean_subreddit_name(subreddit)
            print(f"\n--- {sort_type.title()} posts from r/{clean_subreddit} ---")
            for i, post in enumerate(posts, 1):
                print(f"{i}. {post['title']} (Score: {post['score']}, Comments: {post['num_comments']})")
                
        elif choice == "2":
            query = input("Enter search query: ").strip()
            subreddit = input("Enter subreddit name (leave empty for all, e.g., 'python' or 'r/python'): ").strip() or None
            limit = int(input("Enter number of results (default 5): ") or 5)
            
            results = bot.search_posts(query, subreddit, limit)
            print(f"\n--- Search results for '{query}' ---")
            for i, post in enumerate(results, 1):
                print(f"{i}. {post['title']} in r/{post['subreddit']} (Score: {post['score']})")
                
        elif choice == "3":
            subreddit = input("Enter subreddit name (e.g., 'ahmedabad' or 'r/ahmedabad'): ").strip()
            info = bot.get_subreddit_info(subreddit)
            if info:
                print(f"\n--- r/{info['name']} Info ---")
                print(f"Title: {info['title']}")
                print(f"Subscribers: {info['subscribers']:,}")
                print(f"Description: {info['description']}")
                print(f"NSFW: {info['over18']}")
                
        elif choice == "4":
            username = input("Enter username (e.g., 'spez' or 'u/spez'): ").strip()
            info = bot.get_user_info(username)
            if info:
                print(f"\n--- u/{info['name']} Info ---")
                print(f"Comment Karma: {info['comment_karma']:,}")
                print(f"Link Karma: {info['link_karma']:,}")
                print(f"Verified: {info['is_verified']}")
                print(f"Premium: {info['has_premium']}")
                
        elif choice == "5":
            post_id = input("Enter post ID: ").strip()
            limit = int(input("Enter number of comments (default 5): ") or 5)
            
            comments = bot.get_post_comments(post_id, limit)
            print(f"\n--- Comments from post {post_id} ---")
            for i, comment in enumerate(comments, 1):
                body_preview = comment['body'][:100] + "..." if len(comment['body']) > 100 else comment['body']
                print(f"{i}. {comment['author']} (Score: {comment['score']}): {body_preview}")
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()