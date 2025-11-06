import praw
import textwrap
import re
import time
from datetime import datetime
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse

# Try to import configuration
try:
    import config
    USE_CONFIG_FILE = True
except ImportError:
    USE_CONFIG_FILE = False
    print("Config file not found. Using manual configuration in code.")

class RedditViewerEnhanced:
    def __init__(self):
        """Initialize the enhanced Reddit viewer with PRAW"""
        self.reddit = None
        self.setup_reddit_instance()
        self.terminal_width = 100  # Default terminal width for text wrapping
    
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
                client_id = ""  # Add your client ID here
                client_secret = ""  # Add your client secret here
                user_agent = "RedditViewer/1.0 by YourUsername"  # Update with your username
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
    
    def format_timestamp(self, timestamp: float) -> str:
        """Format Unix timestamp to human readable format"""
        try:
            dt = datetime.fromtimestamp(timestamp)
            now = datetime.now()
            diff = now - dt
            
            if diff.days > 0:
                return f"{diff.days} day{'s' if diff.days != 1 else ''} ago"
            elif diff.seconds > 3600:
                hours = diff.seconds // 3600
                return f"{hours} hour{'s' if hours != 1 else ''} ago"
            elif diff.seconds > 60:
                minutes = diff.seconds // 60
                return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
            else:
                return "Just now"
        except:
            return "Unknown time"
    
    def detect_media_type(self, url: str) -> Dict[str, str]:
        """Detect the type of media from URL"""
        if not url:
            return {"type": "unknown", "description": "No URL"}
        
        parsed_url = urlparse(url.lower())
        domain = parsed_url.netloc
        path = parsed_url.path
        
        # Image extensions
        image_exts = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']
        # Video extensions  
        video_exts = ['.mp4', '.webm', '.mov', '.avi', '.mkv']
        
        # Check for direct media files
        if any(path.endswith(ext) for ext in image_exts):
            return {"type": "image", "description": f"Direct image ({path.split('.')[-1].upper()})"}
        elif any(path.endswith(ext) for ext in video_exts):
            return {"type": "video", "description": f"Direct video ({path.split('.')[-1].upper()})"}
        
        # Check for popular media domains
        if 'imgur.com' in domain:
            return {"type": "image", "description": "Imgur image/gallery"}
        elif 'reddit.com' in domain and ('/gallery/' in path or 'i.redd.it' in domain):
            return {"type": "image", "description": "Reddit hosted image/gallery"}
        elif 'youtube.com' in domain or 'youtu.be' in domain:
            return {"type": "video", "description": "YouTube video"}
        elif 'streamable.com' in domain:
            return {"type": "video", "description": "Streamable video"}
        elif 'gfycat.com' in domain or 'redgifs.com' in domain:
            return {"type": "video", "description": "GIF/video"}
        elif 'v.redd.it' in domain:
            return {"type": "video", "description": "Reddit hosted video"}
        elif domain.startswith('i.') and any(ext in path for ext in image_exts):
            return {"type": "image", "description": "Image file"}
        elif 'twitch.tv' in domain:
            return {"type": "video", "description": "Twitch stream/video"}
        elif 'tiktok.com' in domain:
            return {"type": "video", "description": "TikTok video"}
        else:
            return {"type": "link", "description": f"External link ({domain})"}
    
    def wrap_text(self, text: str, width: int = None) -> List[str]:
        """Wrap text to fit terminal width"""
        if width is None:
            width = self.terminal_width - 4  # Account for indentation
        
        if not text:
            return [""]
        
        # Handle existing line breaks
        lines = text.split('\n')
        wrapped_lines = []
        
        for line in lines:
            if len(line) <= width:
                wrapped_lines.append(line)
            else:
                wrapped_lines.extend(textwrap.wrap(line, width=width, break_long_words=False))
        
        return wrapped_lines
    
    def format_post_header(self, post_data: Dict[str, Any]) -> str:
        """Format post header with title, metadata, etc."""
        lines = []
        
        # Title with word wrapping
        title_lines = self.wrap_text(post_data['title'], self.terminal_width - 2)
        lines.append("=" * self.terminal_width)
        for title_line in title_lines:
            lines.append(f"▶ {title_line}")
        lines.append("=" * self.terminal_width)
        
        # Post metadata
        author = post_data.get('author', '[deleted]')
        subreddit = post_data.get('subreddit', 'unknown')
        score = post_data.get('score', 0)
        num_comments = post_data.get('num_comments', 0)
        created = self.format_timestamp(post_data.get('created_utc', 0))
        
        lines.append(f"👤 u/{author} in r/{subreddit}")
        lines.append(f"📊 {score:,} points | 💬 {num_comments:,} comments | ⏰ {created}")
        
        # Flair if present
        if post_data.get('link_flair_text'):
            lines.append(f"🏷️  {post_data['link_flair_text']}")
        
        # NSFW, Spoiler, Stickied tags
        tags = []
        if post_data.get('over_18'):
            tags.append("🔞 NSFW")
        if post_data.get('spoiler'):
            tags.append("⚠️ SPOILER")
        if post_data.get('stickied'):
            tags.append("📌 STICKIED")
        if post_data.get('locked'):
            tags.append("🔒 LOCKED")
        
        if tags:
            lines.append(" | ".join(tags))
        
        lines.append("-" * self.terminal_width)
        
        return "\n".join(lines)
    
    def format_post_content(self, post_data: Dict[str, Any]) -> str:
        """Format post content (text, media info, etc.)"""
        lines = []
        
        # URL and media information
        url = post_data.get('url', '')
        media_info = self.detect_media_type(url)
        
        if url and not post_data.get('is_self'):
            lines.append(f"🔗 Link: {url}")
            lines.append(f"📁 Media Type: {media_info['description']}")
            lines.append("")
        
        # Post text content
        selftext = post_data.get('selftext', '')
        if selftext and selftext.strip():
            lines.append("📝 Post Content:")
            content_lines = self.wrap_text(selftext)
            for content_line in content_lines:
                lines.append(f"   {content_line}")
            lines.append("")
        elif not selftext and not post_data.get('is_self'):
            lines.append("📋 This is a link post (no text content)")
            lines.append("")
        
        return "\n".join(lines)
    
    def format_comment(self, comment_data: Dict[str, Any], level: int = 0) -> str:
        """Format a single comment with proper indentation"""
        lines = []
        
        # Comment indentation
        indent = "  " * level
        marker = "├─" if level > 0 else "💬"
        
        # Comment header
        author = comment_data.get('author', '[deleted]')
        score = comment_data.get('score', 0)
        created = self.format_timestamp(comment_data.get('created_utc', 0))
        
        # Comment metadata line
        header = f"{indent}{marker} u/{author} • {score} points • {created}"
        
        # Add special indicators
        if comment_data.get('is_submitter'):
            header += " • 👑 OP"
        if comment_data.get('stickied'):
            header += " • 📌"
        if comment_data.get('score_hidden'):
            header = header.replace(f"{score} points", "[score hidden]")
        
        lines.append(header)
        
        # Comment body
        body = comment_data.get('body', '[deleted]')
        if body and body != '[deleted]':
            body_lines = self.wrap_text(body, self.terminal_width - (level * 2) - 4)
            for body_line in body_lines:
                lines.append(f"{indent}   {body_line}")
        else:
            lines.append(f"{indent}   [deleted]")
        
        lines.append("")  # Empty line after each comment
        
        return "\n".join(lines)
    
    def get_post_with_comments(self, subreddit_name: str, post_id: str = None, 
                             post_title_search: str = None, limit_comments: int = 50):
        """Get a specific post with its comments"""
        if not self.reddit:
            print("Reddit instance not available")
            return None
        
        try:
            clean_name = self.clean_subreddit_name(subreddit_name)
            subreddit = self.reddit.subreddit(clean_name)
            
            # Get specific post or search for post
            if post_id:
                submission = self.reddit.submission(id=post_id)
            elif post_title_search:
                # Search for post by title
                search_results = list(subreddit.search(post_title_search, limit=5))
                if not search_results:
                    print(f"No posts found matching '{post_title_search}'")
                    return None
                submission = search_results[0]  # Take first result
            else:
                # Get the hottest post
                submission = list(subreddit.hot(limit=1))[0]
            
            # Extract post data
            post_data = {
                'id': submission.id,
                'title': submission.title,
                'author': str(submission.author) if submission.author else '[deleted]',
                'subreddit': str(submission.subreddit),
                'score': submission.score,
                'upvote_ratio': getattr(submission, 'upvote_ratio', None),
                'num_comments': submission.num_comments,
                'created_utc': submission.created_utc,
                'url': submission.url,
                'selftext': submission.selftext,
                'is_self': submission.is_self,
                'over_18': submission.over_18,
                'spoiler': submission.spoiler,
                'stickied': submission.stickied,
                'locked': submission.locked,
                'link_flair_text': submission.link_flair_text,
                'permalink': f"https://reddit.com{submission.permalink}"
            }
            
            # Get comments
            submission.comments.replace_more(limit=0)  # Remove "more comments" objects
            comments_data = []
            
            def process_comment(comment, level=0):
                if hasattr(comment, 'body'):  # Make sure it's actually a comment
                    comment_data = {
                        'id': comment.id,
                        'author': str(comment.author) if comment.author else '[deleted]',
                        'body': comment.body,
                        'score': comment.score,
                        'created_utc': comment.created_utc,
                        'level': level,
                        'is_submitter': comment.is_submitter if hasattr(comment, 'is_submitter') else False,
                        'stickied': getattr(comment, 'stickied', False),
                        'score_hidden': getattr(comment, 'score_hidden', False)
                    }
                    comments_data.append(comment_data)
                    
                    # Process replies (limited depth to avoid too deep nesting)
                    if hasattr(comment, 'replies') and level < 10:
                        for reply in comment.replies[:5]:  # Limit replies per comment
                            process_comment(reply, level + 1)
            
            # Process top-level comments
            for comment in submission.comments[:limit_comments]:
                process_comment(comment, 0)
            
            return {
                'post': post_data,
                'comments': comments_data
            }
            
        except Exception as e:
            print(f"Error retrieving post from r/{clean_name}: {e}")
            return None
    
    def display_post_full(self, subreddit_name: str, post_id: str = None, 
                         post_title_search: str = None, limit_comments: int = 30):
        """Display a full post with comments in RTV-like format"""
        print("Loading post and comments...")
        
        result = self.get_post_with_comments(subreddit_name, post_id, post_title_search, limit_comments)
        
        if not result:
            return
        
        post_data = result['post']
        comments_data = result['comments']
        
        # Clear screen and display post
        print("\n" + "█" * self.terminal_width)
        print("🔥 REDDIT POST VIEWER - Enhanced Mode 🔥")
        print("█" * self.terminal_width + "\n")
        
        # Display post header
        print(self.format_post_header(post_data))
        
        # Display post content
        print(self.format_post_content(post_data))
        
        # Display comments
        if comments_data:
            print("💬 COMMENTS:")
            print("─" * self.terminal_width)
            
            for comment_data in comments_data:
                print(self.format_comment(comment_data, comment_data['level']))
        else:
            print("💬 No comments available or comments failed to load.")
        
        # Footer
        print("─" * self.terminal_width)
        print(f"📎 Permalink: {post_data['permalink']}")
        print("█" * self.terminal_width)
    
    def browse_subreddit_enhanced(self, subreddit_name: str, limit: int = 10, sort_type: str = "hot"):
        """Browse subreddit with enhanced display showing preview of posts"""
        if not self.reddit:
            print("Reddit instance not available")
            return []
        
        try:
            clean_name = self.clean_subreddit_name(subreddit_name)
            subreddit = self.reddit.subreddit(clean_name)
            
            print(f"\n🔥 Browsing r/{clean_name} - {sort_type} posts 🔥")
            print("=" * self.terminal_width)
            
            # Get posts based on sort type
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
            
            posts = []
            for i, submission in enumerate(submissions, 1):
                # Get media type info
                media_info = self.detect_media_type(submission.url)
                
                post_preview = {
                    'index': i,
                    'id': submission.id,
                    'title': submission.title,
                    'author': str(submission.author) if submission.author else '[deleted]',
                    'score': submission.score,
                    'num_comments': submission.num_comments,
                    'created': self.format_timestamp(submission.created_utc),
                    'url': submission.url,
                    'media_type': media_info['description'],
                    'is_self': submission.is_self,
                    'selftext_preview': submission.selftext[:200] + '...' if len(submission.selftext) > 200 else submission.selftext
                }
                posts.append(post_preview)
                
                # Display post preview
                print(f"\n📋 {i}. {submission.title}")
                print(f"   👤 u/{post_preview['author']} | 📊 {post_preview['score']:,} pts | 💬 {post_preview['num_comments']:,} comments | ⏰ {post_preview['created']}")
                print(f"   📁 {post_preview['media_type']}")
                
                if post_preview['is_self'] and post_preview['selftext_preview']:
                    preview_lines = self.wrap_text(post_preview['selftext_preview'], self.terminal_width - 6)
                    for line in preview_lines[:3]:  # Show max 3 lines of preview
                        print(f"   📝 {line}")
                
                print("   " + "─" * (self.terminal_width - 6))
            
            print(f"\n✅ Found {len(posts)} posts in r/{clean_name}")
            return posts
            
        except Exception as e:
            print(f"Error retrieving posts from r/{clean_name}: {e}")
            return []

def main():
    """Main function with interactive menu"""
    print("🚀 Initializing Enhanced Reddit Viewer...")
    viewer = RedditViewerEnhanced()
    
    if not viewer.reddit:
        print("❌ Failed to initialize Reddit connection. Please check your credentials.")
        return
    
    # Interactive menu
    while True:
        print("\n" + "🔥" * 50)
        print("🔥 ENHANCED REDDIT VIEWER 🔥")
        print("🔥" * 50)
        print("1. 📋 Browse subreddit (enhanced preview)")
        print("2. 📖 View specific post with full comments")
        print("3. 🔍 Search for post and view with comments")
        print("4. ⚙️  Settings")
        print("0. 🚪 Exit")
        
        choice = input("\nEnter your choice (0-4): ").strip()
        
        if choice == "0":
            print("👋 Goodbye!")
            break
        elif choice == "1":
            subreddit = input("Enter subreddit name (e.g., 'python' or 'r/python'): ").strip()
            limit = int(input("Enter number of posts (default 10): ") or 10)
            sort_type = input("Enter sort type (hot/new/top/rising, default hot): ").strip() or "hot"
            
            posts = viewer.browse_subreddit_enhanced(subreddit, limit, sort_type)
            
            if posts:
                post_choice = input(f"\nEnter post number (1-{len(posts)}) to view full post, or press Enter to continue: ").strip()
                if post_choice.isdigit():
                    post_num = int(post_choice)
                    if 1 <= post_num <= len(posts):
                        selected_post = posts[post_num - 1]
                        viewer.display_post_full(subreddit, post_id=selected_post['id'])
                
        elif choice == "2":
            subreddit = input("Enter subreddit name: ").strip()
            post_id = input("Enter post ID (get from URL, e.g., '1a2b3c'): ").strip()
            limit_comments = int(input("Enter max comments to load (default 30): ") or 30)
            
            viewer.display_post_full(subreddit, post_id=post_id, limit_comments=limit_comments)
            
        elif choice == "3":
            subreddit = input("Enter subreddit name: ").strip()
            search_query = input("Enter search terms to find post: ").strip()
            limit_comments = int(input("Enter max comments to load (default 30): ") or 30)
            
            viewer.display_post_full(subreddit, post_title_search=search_query, limit_comments=limit_comments)
            
        elif choice == "4":
            print("\n⚙️  Settings:")
            current_width = viewer.terminal_width
            new_width = input(f"Terminal width for text wrapping (current: {current_width}, default 100): ").strip()
            if new_width.isdigit():
                viewer.terminal_width = int(new_width)
                print(f"✅ Terminal width set to {viewer.terminal_width}")
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    main()