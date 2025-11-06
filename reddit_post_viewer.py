import praw
import textwrap
from datetime import datetime
from typing import Dict, Any, List

# Try to import configuration
try:
    import config
    USE_CONFIG_FILE = True
except ImportError:
    USE_CONFIG_FILE = False

class RedditPostViewer:
    def __init__(self):
        self.reddit = None
        self.setup_reddit_instance()
    
    def setup_reddit_instance(self):
        """Setup Reddit instance using PRAW"""
        try:
            if USE_CONFIG_FILE:
                client_id = getattr(config, 'CLIENT_ID', "")
                client_secret = getattr(config, 'CLIENT_SECRET', "")
                user_agent = getattr(config, 'USER_AGENT', "RedditPostViewer/1.0")
                username = getattr(config, 'REDDIT_USERNAME', "")
                password = getattr(config, 'REDDIT_PASSWORD', "")
            else:
                client_id = ""  # Add your client ID here
                client_secret = ""  # Add your client secret here
                user_agent = "RedditPostViewer/1.0 by YourUsername"
                username = ""
                password = ""
            
            self.reddit = praw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=user_agent,
                username=username if username else None,
                password=password if password else None
            )
            
            print("✅ Reddit connection established!")
            
        except Exception as e:
            print(f"❌ Error setting up Reddit: {e}")
    
    def clean_subreddit_name(self, name: str) -> str:
        """Remove r/ prefix if present"""
        if name.lower().startswith('r/'):
            return name[2:]
        return name
    
    def format_time(self, timestamp: float) -> str:
        """Format timestamp to readable time"""
        try:
            dt = datetime.fromtimestamp(timestamp)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except:
            return "Unknown time"
    
    def wrap_text(self, text: str, width: int = 80) -> List[str]:
        """Wrap text to specified width"""
        if not text:
            return [""]
        return textwrap.fill(text, width=width, break_long_words=False).split('\n')
    
    def display_post(self, submission) -> None:
        """Display a single post with full formatting"""
        
        print("\n" + "="*100)
        print("🔥 REDDIT POST VIEWER 🔥")
        print("="*100)
        
        # Post Title
        title_wrapped = self.wrap_text(submission.title, 96)
        for line in title_wrapped:
            print(f"📌 {line}")
        
        print("-"*100)
        
        # Post Metadata
        author = str(submission.author) if submission.author else "[deleted]"
        subreddit = str(submission.subreddit)
        score = submission.score
        comments = submission.num_comments
        time_posted = self.format_time(submission.created_utc)
        
        print(f"👤 Author: u/{author}")
        print(f"📍 Subreddit: r/{subreddit}")
        print(f"📊 Score: {score:,} points")
        print(f"💬 Comments: {comments:,}")
        print(f"⏰ Posted: {time_posted}")
        
        # Additional metadata
        if submission.over_18:
            print("🔞 NSFW")
        if submission.spoiler:
            print("⚠️  SPOILER")
        if submission.stickied:
            print("📌 STICKIED")
        if submission.link_flair_text:
            print(f"🏷️  Flair: {submission.link_flair_text}")
        
        print("-"*100)
        
        # Post Content
        if submission.is_self:
            print("📝 POST CONTENT:")
            if submission.selftext:
                content_lines = self.wrap_text(submission.selftext, 94)
                for line in content_lines:
                    print(f"   {line}")
            else:
                print("   [No text content]")
        else:
            print(f"🔗 LINK: {submission.url}")
            
            # Try to identify media type
            url_lower = submission.url.lower()
            if any(ext in url_lower for ext in ['.jpg', '.png', '.gif', '.jpeg', '.webp']):
                print("📷 Type: Image")
            elif any(ext in url_lower for ext in ['.mp4', '.webm', '.mov']):
                print("🎥 Type: Video")
            elif 'youtube.com' in url_lower or 'youtu.be' in url_lower:
                print("📺 Type: YouTube Video")
            elif 'imgur.com' in url_lower:
                print("🖼️  Type: Imgur Content")
            else:
                print("🌐 Type: External Link")
        
        print("="*100)
    
    def display_comments(self, submission, max_comments: int = 20, max_depth: int = 3) -> None:
        """Display comments in a threaded format"""
        
        print("💬 COMMENTS:")
        print("="*100)
        
        # Load comments
        submission.comments.replace_more(limit=0)
        
        def display_comment(comment, depth=0, comment_count=[0]):
            if comment_count[0] >= max_comments or depth > max_depth:
                return
            
            if hasattr(comment, 'body') and comment.body != '[deleted]':
                indent = "  " * depth
                prefix = "├─ " if depth > 0 else "💬 "
                
                # Comment header
                author = str(comment.author) if comment.author else "[deleted]"
                score = comment.score if not comment.score_hidden else "Hidden"
                time_str = self.format_time(comment.created_utc)
                
                print(f"{indent}{prefix}u/{author} • {score} points • {time_str}")
                
                if comment.is_submitter:
                    print(f"{indent}   👑 Original Poster")
                
                # Comment body
                body_lines = self.wrap_text(comment.body, 94 - (depth * 2))
                for line in body_lines:
                    print(f"{indent}   {line}")
                
                print()
                comment_count[0] += 1
                
                # Display replies
                if hasattr(comment, 'replies') and depth < max_depth:
                    for reply in comment.replies[:3]:  # Limit to 3 replies per comment
                        display_comment(reply, depth + 1, comment_count)
        
        # Display top-level comments
        for comment in submission.comments[:max_comments]:
            display_comment(comment, 0)
        
        print("="*100)
    
    def view_post_by_id(self, post_id: str, show_comments: bool = True) -> None:
        """View a specific post by its ID"""
        if not self.reddit:
            print("❌ Reddit not connected")
            return
        
        try:
            print(f"🔍 Loading post {post_id}...")
            submission = self.reddit.submission(id=post_id)
            
            self.display_post(submission)
            
            if show_comments:
                self.display_comments(submission)
                
        except Exception as e:
            print(f"❌ Error loading post: {e}")
    
    def view_posts_from_subreddit(self, subreddit_name: str, sort_type: str = "hot", limit: int = 5) -> None:
        """View posts from a subreddit with option to select one"""
        if not self.reddit:
            print("❌ Reddit not connected")
            return
        
        try:
            clean_name = self.clean_subreddit_name(subreddit_name)
            subreddit = self.reddit.subreddit(clean_name)
            
            print(f"🔍 Loading posts from r/{clean_name}...")
            
            # Get posts
            if sort_type == "hot":
                posts = list(subreddit.hot(limit=limit))
            elif sort_type == "new":
                posts = list(subreddit.new(limit=limit))
            elif sort_type == "top":
                posts = list(subreddit.top(limit=limit))
            else:
                posts = list(subreddit.hot(limit=limit))
            
            if not posts:
                print("❌ No posts found")
                return
            
            # Display post list
            print(f"\n📋 Posts from r/{clean_name} ({sort_type}):")
            print("-" * 80)
            
            for i, post in enumerate(posts, 1):
                author = str(post.author) if post.author else "[deleted]"
                title = post.title[:60] + "..." if len(post.title) > 60 else post.title
                print(f"{i}. {title}")
                print(f"   👤 u/{author} | 📊 {post.score} pts | 💬 {post.num_comments} comments")
                print()
            
            # Let user select a post
            try:
                choice = input(f"Enter post number (1-{len(posts)}) to view in detail, or press Enter to skip: ").strip()
                
                if choice.isdigit():
                    post_num = int(choice)
                    if 1 <= post_num <= len(posts):
                        selected_post = posts[post_num - 1]
                        print(f"\n🔍 Loading full post...")
                        self.display_post(selected_post)
                        
                        show_comments = input("\nShow comments? (y/n, default y): ").strip().lower()
                        if show_comments != 'n':
                            self.display_comments(selected_post)
                    else:
                        print("❌ Invalid post number")
            except ValueError:
                print("❌ Invalid input")
                
        except Exception as e:
            print(f"❌ Error loading subreddit: {e}")

def main():
    """Interactive main function"""
    viewer = RedditPostViewer()
    
    if not viewer.reddit:
        print("❌ Could not connect to Reddit. Check your credentials.")
        return
    
    while True:
        print("\n" + "🔥" * 30)
        print("🔥 REDDIT POST VIEWER 🔥")
        print("🔥" * 30)
        print("1. 📝 View post by ID")
        print("2. 📋 Browse subreddit posts")
        print("3. 🔍 Search and view post")
        print("0. 🚪 Exit")
        
        choice = input("\nChoose option (0-3): ").strip()
        
        if choice == "0":
            print("👋 Goodbye!")
            break
        elif choice == "1":
            post_id = input("Enter Reddit post ID (from URL): ").strip()
            if post_id:
                viewer.view_post_by_id(post_id)
        elif choice == "2":
            subreddit = input("Enter subreddit name: ").strip()
            sort_type = input("Sort by (hot/new/top, default hot): ").strip() or "hot"
            limit = input("Number of posts to show (default 10): ").strip()
            limit = int(limit) if limit.isdigit() else 10
            
            viewer.view_posts_from_subreddit(subreddit, sort_type, limit)
        elif choice == "3":
            subreddit = input("Enter subreddit to search in: ").strip()
            query = input("Enter search terms: ").strip()
            
            if subreddit and query:
                try:
                    clean_name = viewer.clean_subreddit_name(subreddit)
                    subreddit_obj = viewer.reddit.subreddit(clean_name)
                    results = list(subreddit_obj.search(query, limit=10))
                    
                    if results:
                        print(f"\n🔍 Search results for '{query}' in r/{clean_name}:")
                        for i, post in enumerate(results, 1):
                            author = str(post.author) if post.author else "[deleted]"
                            title = post.title[:60] + "..." if len(post.title) > 60 else post.title
                            print(f"{i}. {title}")
                            print(f"   👤 u/{author} | 📊 {post.score} pts")
                        
                        choice = input(f"\nSelect post (1-{len(results)}): ").strip()
                        if choice.isdigit():
                            post_num = int(choice)
                            if 1 <= post_num <= len(results):
                                viewer.display_post(results[post_num - 1])
                                show_comments = input("\nShow comments? (y/n): ").strip().lower()
                                if show_comments != 'n':
                                    viewer.display_comments(results[post_num - 1])
                    else:
                        print("❌ No results found")
                except Exception as e:
                    print(f"❌ Search error: {e}")
        else:
            print("❌ Invalid choice")

if __name__ == "__main__":
    main()