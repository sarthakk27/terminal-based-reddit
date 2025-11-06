#!/usr/bin/env python3
"""
Simple Textual Reddit Browser
Clean, focused Reddit browser with arrow key navigation
"""

import asyncio
import praw
from datetime import datetime, timedelta
import time
import subprocess
import webbrowser
from typing import List, Dict, Any, Optional

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Header, Footer, Button, Input, Static, ListView, ListItem, Label
from textual.binding import Binding
from textual.reactive import reactive
from textual.screen import Screen
from rich.text import Text
from rich.panel import Panel
from rich.console import Console
from rich.markdown import Markdown
import os

# Optional clipboard support
try:
    import pyperclip
    HAS_PYPERCLIP = True
except Exception:
    HAS_PYPERCLIP = False

# Try to import configuration
try:
    import config
    USE_CONFIG_FILE = True
except ImportError:
    USE_CONFIG_FILE = False

class SimpleRedditClient:
    def __init__(self):
        self.reddit = None
        self.setup_reddit()
    
    def setup_reddit(self):
        """Setup Reddit instance"""
        try:
            if USE_CONFIG_FILE and hasattr(config, 'CLIENT_ID') and config.CLIENT_ID:
                client_id = config.CLIENT_ID
                client_secret = config.CLIENT_SECRET
                user_agent = getattr(config, 'USER_AGENT', "TextualReddit/1.0")
            else:
                # Fallback credentials (user needs to set these)
                client_id = ""
                client_secret = ""
                user_agent = "TextualRedditBrowser/1.0 by YourUsername"
            
            if not client_id or not client_secret:
                raise Exception("Reddit credentials not configured. Please set up config.py")
            
            self.reddit = praw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=user_agent
            )
            
            # Test connection
            test_sub = self.reddit.subreddit("python")
            list(test_sub.hot(limit=1))  # Test API call
            
        except Exception as e:
            raise Exception(f"Reddit setup failed: {e}")
    
    def clean_subreddit_name(self, name: str) -> str:
        """Clean subreddit name"""
        name = name.strip()
        if name.lower().startswith('r/'):
            return name[2:]
        if name.lower().startswith('/r/'):
            return name[3:]
        return name
    
    def format_time_ago(self, timestamp: float) -> str:
        """Format timestamp to human readable"""
        try:
            dt = datetime.fromtimestamp(timestamp)
            now = datetime.now()
            diff = now - dt
            
            if diff.days > 0:
                return f"{diff.days}d"
            elif diff.seconds > 3600:
                hours = diff.seconds // 3600
                return f"{hours}h"
            elif diff.seconds > 60:
                minutes = diff.seconds // 60
                return f"{minutes}m"
            else:
                return "now"
        except:
            return "?"
    
    def get_posts(self, subreddit_name: str, sort_type: str = "hot", limit: int = 25) -> List[Dict]:
        """Get posts from subreddit"""
        if not self.reddit:
            return []
        
        try:
            clean_name = self.clean_subreddit_name(subreddit_name)
            
            # Handle special subreddits
            if clean_name in ['front', 'frontpage']:
                subreddit = self.reddit.subreddit('all')  # Use 'all' as fallback
            else:
                subreddit = self.reddit.subreddit(clean_name)
            
            # Get posts based on sort type
            if sort_type == "hot":
                posts = subreddit.hot(limit=limit)
            elif sort_type == "new":
                posts = subreddit.new(limit=limit)
            elif sort_type == "top":
                posts = subreddit.top(limit=limit, time_filter='day')
            elif sort_type == "rising":
                posts = subreddit.rising(limit=limit)
            else:
                posts = subreddit.hot(limit=limit)
            
            results = []
            for post in posts:
                try:
                    results.append({
                        'id': post.id,
                        'title': post.title[:100] + ('...' if len(post.title) > 100 else ''),
                        'author': str(post.author) if post.author else '[deleted]',
                        'subreddit': str(post.subreddit),
                        'score': post.score,
                        'num_comments': post.num_comments,
                        'created_utc': post.created_utc,
                        'url': post.url,
                        'permalink': getattr(post, 'permalink', '') or f"/r/{post.subreddit}/comments/{post.id}",
                        'selftext': post.selftext[:500] + ('...' if len(post.selftext) > 500 else ''),
                        'full_selftext': post.selftext,  # Include full text for detail view
                        'full_title': post.title,  # Include full title
                        'is_self': post.is_self,
                        'over_18': post.over_18,
                        'stickied': post.stickied,
                        'link_flair_text': post.link_flair_text or '',
                        'time_ago': self.format_time_ago(post.created_utc),
                        'submission': post  # Include full submission object for comments
                    })
                except Exception:
                    continue  # Skip problematic posts
            
            return results
            
        except Exception as e:
            return []

class PostDetailScreen(Screen):
    """Enhanced screen for showing post details with full content and comments"""
    
    BINDINGS = [
        Binding("escape,q,backspace", "back", "Back", show=True),
        Binding("j,down", "scroll_down", "Scroll Down", show=True),
        Binding("k,up", "scroll_up", "Scroll Up", show=True),
        Binding("enter", "open_media", "Open Media", show=True),
        Binding("o", "open_link", "Open Link", show=True),
        Binding("r", "refresh_comments", "Refresh Comments", show=True),
    ]
    
    def __init__(self, post: Dict):
        super().__init__()
        self.post = post
        self.comments = []
        self.submission = post.get('submission')
    
    def compose(self) -> ComposeResult:
        """Compose the enhanced post detail screen"""
        yield Header()
        
        with Container():
            yield Static(self._build_post_content(), id="post_content")
        
        yield Footer()
    
    def on_mount(self) -> None:
        """Load comments when screen mounts"""
        self.load_comments()
    
    def _build_post_content(self) -> Panel:
        """Build the complete post content with comments"""
        content_text = Text()
        
        # Title (use full title in detail view)
        title = self.post.get('full_title') or self.post['title']
        content_text.append(f"📰 {title}\n\n", style="bold cyan")
        
        # Meta information
        content_text.append(f"👤 u/{self.post['author']} ", style="yellow")
        content_text.append(f"in r/{self.post['subreddit']}\n", style="green")
        content_text.append(f"📊 {self.post['score']:,} points ", style="magenta")
        content_text.append(f"💬 {self.post['num_comments']:,} comments ", style="blue")
        content_text.append(f"⏰ {self.post['time_ago']}\n", style="dim")
        
        if self.post['link_flair_text']:
            content_text.append(f"🏷️ {self.post['link_flair_text']}\n", style="green")
        
        if self.post['over_18']:
            content_text.append("🔞 NSFW\n", style="red bold")
        
        if self.post['stickied']:
            content_text.append("📌 STICKIED\n", style="green bold")
        
        content_text.append("\n" + "─" * 80 + "\n\n")
        
        # Post content (full body)
        if self.post['is_self']:
            if self.post.get('full_selftext') or self.post['selftext']:
                content_text.append("📝 Post Content:\n", style="bold")
                full_text = self.post.get('full_selftext') or self.post['selftext']
                # Remove truncation from original display
                if full_text.endswith('...'):
                    full_text = full_text[:-3]
                content_text.append(f"{full_text}\n\n")
            else:
                content_text.append("📝 [Text post with no content]\n\n", style="dim")
        else:
            content_text.append(f"🔗 Link: {self.post['url']}\n", style="blue underline")
            
            # Enhanced media type detection
            url = self.post['url'].lower()
            if any(ext in url for ext in ['.jpg', '.png', '.gif', '.jpeg', '.webp', '.bmp', '.svg']):
                content_text.append("📷 Type: Image (Press Enter to open)\n", style="cyan")
            elif any(ext in url for ext in ['.mp4', '.webm', '.mov', '.avi', '.mkv']):
                content_text.append("🎥 Type: Video (Press Enter to open)\n", style="cyan")
            elif 'youtube.com' in url or 'youtu.be' in url:
                content_text.append("📺 Type: YouTube Video (Press Enter to open)\n", style="cyan")
            elif 'imgur.com' in url:
                content_text.append("🖼️ Type: Imgur (Press Enter to open)\n", style="cyan")
            elif 'reddit.com/gallery/' in url:
                content_text.append("🖼️ Type: Reddit Gallery (Press Enter to open)\n", style="cyan")
            elif 'v.redd.it' in url:
                content_text.append("📹 Type: Reddit Video (Press Enter to open)\n", style="cyan")
            else:
                content_text.append("🌐 Type: External Link (Press 'o' to open)\n", style="cyan")
            
            content_text.append("\n")
        
        # Comments section
        content_text.append("─" * 80 + "\n")
        content_text.append("💬 COMMENTS:\n\n", style="bold blue")
        
        if self.comments:
            self._add_comments_to_text(content_text, self.comments)
        else:
            content_text.append("Loading comments...\n", style="dim italic")
        
        return Panel(content_text, title=f"Post: {self.post['title'][:50]}{'...' if len(self.post['title']) > 50 else ''}", border_style="cyan")
    
    def _add_comments_to_text(self, content_text: Text, comments: List, level: int = 0):
        """Recursively add comments to the text display"""
        indent = "  " * level
        
        for comment in comments[:20]:  # Limit to first 20 comments to avoid overwhelming
            if hasattr(comment, 'body') and comment.body != '[deleted]':
                # Comment header
                author = str(comment.author) if comment.author else '[deleted]'
                score = getattr(comment, 'score', 0)
                time_ago = self._format_comment_time(comment.created_utc)
                
                content_text.append(f"{indent}┌─ ", style="dim")
                content_text.append(f"u/{author}", style="yellow")
                content_text.append(f" • {score:+} pts • {time_ago}\n", style="dim")
                
                # Comment body (limit length for readability)
                body = comment.body
                if len(body) > 300:
                    body = body[:300] + "..."
                
                # Add comment text with proper indentation
                for line in body.split('\n'):
                    content_text.append(f"{indent}│ {line}\n", style="white")
                
                content_text.append(f"{indent}└─\n", style="dim")
                
                # Add replies (limited depth)
                if hasattr(comment, 'replies') and comment.replies and level < 2:
                    self._add_comments_to_text(content_text, comment.replies, level + 1)
            
            elif hasattr(comment, 'body'):
                # Deleted comment
                content_text.append(f"{indent}[deleted comment]\n", style="dim italic")
    
    def _format_comment_time(self, created_utc: float) -> str:
        """Format comment timestamp"""
        try:
            now = datetime.now()
            comment_time = datetime.fromtimestamp(created_utc)
            diff = now - comment_time
            
            if diff.days > 0:
                return f"{diff.days}d ago"
            elif diff.seconds > 3600:
                return f"{diff.seconds // 3600}h ago"
            elif diff.seconds > 60:
                return f"{diff.seconds // 60}m ago"
            else:
                return "just now"
        except:
            return "unknown"
    
    def load_comments(self):
        """Load comments for the post"""
        try:
            if self.submission:
                # Force load all comments
                self.submission.comments.replace_more(limit=None)
                self.comments = list(self.submission.comments)
                
                # Update the display
                post_content = self.query_one("#post_content", Static)
                post_content.update(self._build_post_content())
            else:
                self.notify("No submission data available for comments")
        except Exception as e:
            self.notify(f"Error loading comments: {e}")
    
    def action_back(self):
        """Go back to post list"""
        self.app.pop_screen()
    
    def action_scroll_down(self):
        """Scroll down"""
        self.scroll_down()
    
    def action_scroll_up(self):
        """Scroll up"""
        self.scroll_up()
    
    def action_open_media(self):
        """Open media using system default application"""
        url = self.post['url']
        try:
            webbrowser.open(url)
            self.notify(f"Opening: {url}")
        except Exception as e:
            self.notify(f"Failed to open media: {e}")
    
    def action_open_link(self):
        """Open external link in browser"""
        url = self.post['url']
        try:
            webbrowser.open(url)
            self.notify(f"Opening link: {url}")
        except Exception as e:
            self.notify(f"Failed to open link: {e}")
    
    def action_refresh_comments(self):
        """Refresh comments"""
        self.notify("Refreshing comments...")
        self.load_comments()

class MainBrowser(Screen):
    """Main browser screen"""
    
    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", priority=True),
        Binding("ctrl+c", "quit", "Quit", priority=True),
        Binding("q", "quit", "Quit", show=True),
        Binding("Q", "force_quit", "Force Quit", show=True),
        Binding("r,f5", "refresh", "Refresh", show=True),
        Binding("ctrl+r", "refresh", "Refresh", show=True),
        Binding("m,pageup", "page_up", "Page Up", show=True),
        Binding("n,pagedown", "page_down", "Page Down", show=True),
        Binding("ctrl+n,slash", "new_subreddit", "New Subreddit", show=True),
        Binding("/", "new_subreddit", "New Subreddit", show=True),
        Binding("s", "change_sort", "Sort", show=True),
        Binding("j,down", "next_post", "Next Post", show=True),
        Binding("k,up", "prev_post", "Previous Post", show=True),
        Binding("enter,space,l", "view_post", "View Post", show=True),
        Binding("h,left", "back", "Back", show=True),
        Binding("?", "help", "Help", show=True),
        Binding("g", "g_key", "g key (gg to top)", show=False),
        Binding("G", "jump_bottom", "Jump to bottom", show=True),
        Binding("1", "sort_1", "Sort 1", show=False),
        Binding("2", "sort_2", "Sort 2", show=False),
        Binding("3", "sort_3", "Sort 3", show=False),
        Binding("4", "sort_4", "Sort 4", show=False),
        Binding("5", "sort_5", "Sort 5", show=False),
        Binding("6", "sort_6", "Sort 6", show=False),
        Binding("7", "sort_7", "Sort 7", show=False),
        Binding("u", "login", "Login", show=True),
        Binding("y", "copy_permalink", "Copy Permalink", show=True),
        Binding("Y", "copy_link", "Copy Link", show=True),
        Binding("f2", "theme_prev", "Theme Prev", show=True),
        Binding("f3", "theme_next", "Theme Next", show=True),
    ]

    # For detecting 'gg' (press g twice)
    last_g_time = reactive(0.0)
    
    def __init__(self, reddit_client: SimpleRedditClient):
        super().__init__()
        self.reddit_client = reddit_client
        self.posts = []
        self.current_subreddit = "python"
        self.current_sort = "hot"
        self.selected_index = 0
        self.time_filter = "day"
    
    def compose(self) -> ComposeResult:
        """Compose the main screen"""
        yield Header()
        
        with Container():
            with Horizontal():
                # Sidebar
                with Vertical(classes="sidebar"):
                    yield Static("🔥 Quick Access", classes="sidebar-title")
                    yield Button("🏠 r/all", id="btn_all", classes="sidebar-btn")
                    yield Button("🐍 r/python", id="btn_python", classes="sidebar-btn") 
                    yield Button("💻 r/programming", id="btn_programming", classes="sidebar-btn")
                    yield Button("🎲 r/random", id="btn_random", classes="sidebar-btn")
                    yield Button("📰 r/news", id="btn_news", classes="sidebar-btn")
                    yield Static("", classes="spacer")
                    yield Static("Current Subreddit:", classes="status-label")
                    yield Static(f"r/{self.current_subreddit}", id="current_sub", classes="status-value")
                    yield Static("Sort:", classes="status-label")
                    yield Static(self.current_sort, id="current_sort", classes="status-value")
                
                # Main content area
                with Vertical(classes="main-area"):
                    yield Input(
                        placeholder="Enter command: /r/python, /comments/abc123, /u/username, or just 'python'", 
                        id="subreddit_input"
                    )
                    yield Static("📋 Posts (Use ↑↓ arrows to navigate, Enter to view)", classes="posts-header")
                    yield ListView(id="post_list")
        
        yield Footer()
    
    def on_mount(self) -> None:
        """Load initial posts"""
        self.load_posts()
    
    def load_posts(self):
        """Load posts from current subreddit"""
        self.notify(f"Loading r/{self.current_subreddit}...")
        
        try:
            posts = self.reddit_client.get_posts(
                self.current_subreddit,
                self.current_sort,
                30
            )
            
            if not posts:
                self.notify("No posts found or error loading subreddit")
                return
            
            self.posts = posts
            self.selected_index = 0
            
            # Update the ListView
            post_list = self.query_one("#post_list", ListView)
            post_list.clear()
            
            for i, post in enumerate(posts):
                # Create post item text
                item_text = Text()
                
                # Post number and title
                item_text.append(f"{i+1:2d}. ", style="dim")
                item_text.append(post['title'], style="bold")
                
                # Tags
                if post['stickied']:
                    item_text.append(" 📌", style="green")
                if post['over_18']:
                    item_text.append(" 🔞", style="red")
                
                item_text.append("\n")
                
                # Meta info
                item_text.append(f"    👤 u/{post['author']} ", style="cyan")
                item_text.append(f"📊 {post['score']:,} ", style="yellow")
                item_text.append(f"💬 {post['num_comments']:,} ", style="blue")
                item_text.append(f"⏰ {post['time_ago']}", style="dim")
                
                if post['link_flair_text']:
                    item_text.append(f" 🏷️{post['link_flair_text']}", style="green")
                
                post_list.append(ListItem(Static(item_text)))
            
            # Update status
            self.query_one("#current_sub", Static).update(f"r/{self.current_subreddit}")
            self.query_one("#current_sort", Static).update(self.current_sort)
            
            self.notify(f"Loaded {len(posts)} posts")
            
        except Exception as e:
            self.notify(f"Error: {str(e)}")
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle sidebar button presses"""
        button_map = {
            "btn_all": "all",
            "btn_python": "python", 
            "btn_programming": "programming",
            "btn_random": "random",
            "btn_news": "news"
        }
        
        if event.button.id in button_map:
            self.current_subreddit = button_map[event.button.id]
            self.load_posts()
    
    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle subreddit input"""
        if event.input.id == "subreddit_input":
            command = event.value.strip()
            if command:
                self.parse_and_execute_command(command)
                event.input.clear()
    
    def parse_and_execute_command(self, command: str):
        """Parse and execute various Reddit command patterns"""
        command = command.strip()
        
        # Handle different command patterns
        if command.startswith('/r/'):
            # /r/subreddit[/sort[/time]]
            # /r/python+linux+commandline
            parts = command[3:].split('/')
            subreddit_part = parts[0]
            
            # Handle multi-subreddit with +
            self.current_subreddit = subreddit_part
            
            # Handle sort and time if provided
            if len(parts) > 1:
                sort_part = parts[1].lower()
                if sort_part in ['hot', 'new', 'top', 'rising', 'controversial']:
                    self.current_sort = sort_part
            
            # Handle time filter for top/controversial
            if len(parts) > 2 and self.current_sort in ['top', 'controversial']:
                time_part = parts[2].lower()
                # Store time filter for future use
                if time_part in ['hour', 'day', 'week', 'month', 'year', 'all']:
                    self.time_filter = time_part
            
            self.load_posts()
            
        elif command.startswith('/comments/'):
            # /comments/post_id - show specific post
            post_id = command[10:]  # Remove '/comments/'
            try:
                submission = self.reddit_client.reddit.submission(id=post_id)
                post_data = {
                    'title': submission.title,
                    'author': str(submission.author) if submission.author else '[deleted]',
                    'score': submission.score,
                    'created_utc': submission.created_utc,
                    'num_comments': submission.num_comments,
                    'url': submission.url,
                    'selftext': submission.selftext,
                    'permalink': submission.permalink,
                    'submission': submission
                }
                self.app.push_screen(PostDetailScreen(post_data))
            except Exception as e:
                self.notify(f"Failed to load post {post_id}: {e}")
                
        elif command.startswith('/u/'):
            # /u/username[/submitted|/comments|/upvoted|/saved]
            parts = command[3:].split('/')
            username = parts[0]
            
            if len(parts) > 1:
                content_type = parts[1].lower()
                if content_type == 'submitted':
                    self.notify(f"Loading posts by u/{username}...")
                    # This would require user-specific API calls
                    self.notify("User post history not implemented in this simple viewer")
                elif content_type in ['comments', 'upvoted', 'saved']:
                    self.notify(f"User {content_type} not implemented in this simple viewer")
            else:
                self.notify(f"User profile for u/{username} - feature not implemented")
                
        elif command.startswith('/domain/'):
            # /domain/example.com - posts from specific domain
            domain = command[8:]
            self.notify(f"Domain search for {domain} not implemented in this simple viewer")
            
        elif command.startswith('/m/'):
            # /m/multireddit_name - multireddit support
            multi_name = command[3:]
            self.notify(f"Multireddit {multi_name} not implemented in this simple viewer")
            
        elif not command.startswith('/'):
            # Plain subreddit name without /r/
            self.current_subreddit = command
            self.load_posts()
            
        else:
            # Unknown command
            self.notify(f"Unknown command: {command}")
            self.notify("Supported: /r/subreddit, /comments/id, /u/username, plain subreddit name")
    
    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle post selection"""
        if event.list_view.id == "post_list" and self.posts:
            index = event.list_view.index
            if 0 <= index < len(self.posts):
                post = self.posts[index]
                self.app.push_screen(PostDetailScreen(post))
    
    def action_refresh(self):
        """Refresh current posts"""
        self.load_posts()
    
    def action_new_subreddit(self):
        """Focus subreddit input"""
        self.query_one("#subreddit_input", Input).focus()
    
    def action_change_sort(self):
        """Change sort order"""
        sorts = ["hot", "new", "top", "rising"]
        current_index = sorts.index(self.current_sort)
        self.current_sort = sorts[(current_index + 1) % len(sorts)]
        self.load_posts()

    def _get_post_list(self) -> ListView:
        return self.query_one("#post_list", ListView)

    def action_page_down(self):
        """Move cursor down one page"""
        post_list = self._get_post_list()
        # approximate page size
        page = 10
        for _ in range(page):
            post_list.action_cursor_down()

    def action_page_up(self):
        """Move cursor up one page"""
        post_list = self._get_post_list()
        page = 10
        for _ in range(page):
            post_list.action_cursor_up()

    def action_jump_bottom(self):
        """Jump to bottom of the list"""
        post_list = self._get_post_list()
        # move down until can't
        for _ in range(len(self.posts)):
            post_list.action_cursor_down()

    def action_g_key(self):
        """Handle 'g' key - double-press for top (gg)"""
        now = time.time()
        # If previous g within 0.6s, treat as gg
        if now - self.last_g_time < 0.6:
            # jump to top
            self.action_jump_top()
            self.last_g_time = 0
        else:
            self.last_g_time = now

    def action_jump_top(self):
        """Jump to top of the list"""
        post_list = self._get_post_list()
        # move up until at top
        for _ in range(len(self.posts)):
            post_list.action_cursor_up()

    def action_sort_1(self):
        self.current_sort = 'hot'
        self.load_posts()

    def action_sort_2(self):
        self.current_sort = 'new'
        self.load_posts()

    def action_sort_3(self):
        self.current_sort = 'top'
        self.load_posts()

    def action_sort_4(self):
        self.current_sort = 'rising'
        self.load_posts()

    def action_sort_5(self):
        # controversial
        self.current_sort = 'controversial'
        self.load_posts()

    def action_sort_6(self):
        # top week
        self.current_sort = 'top'
        # we'll reuse get_posts time_filter by temporarily overriding method call
        self.load_posts()

    def action_sort_7(self):
        # top month
        self.current_sort = 'top'
        self.load_posts()

    def action_login(self):
        """Login hint - currently instructs how to enable login via config"""
        self.notify("To login: add REDDIT_USERNAME and REDDIT_PASSWORD to config.py and restart.\nFull OAuth login flow is not implemented in this simple viewer.")

    def action_copy_permalink(self):
        """Copy submission permalink to clipboard (y)"""
        post_list = self._get_post_list()
        idx = post_list.index
        if idx is None or idx >= len(self.posts):
            self.notify("No post selected to copy permalink")
            return
        post = self.posts[idx]
        permalink = post.get('permalink')
        full = permalink if permalink.startswith('http') else f"https://reddit.com{permalink}"
        if HAS_PYPERCLIP:
            try:
                pyperclip.copy(full)
                self.notify("Permalink copied to clipboard")
            except Exception as e:
                self.notify(f"Failed to copy: {e}")
        else:
            self.notify(f"Clipboard not available. Permalink:\n{full}")

    def action_copy_link(self):
        """Copy submission external link to clipboard (Y)"""
        post_list = self._get_post_list()
        idx = post_list.index
        if idx is None or idx >= len(self.posts):
            self.notify("No post selected to copy link")
            return
        post = self.posts[idx]
        url = post.get('url')
        if not url:
            self.notify("No link available for this post")
            return
        if HAS_PYPERCLIP:
            try:
                pyperclip.copy(url)
                self.notify("Link copied to clipboard")
            except Exception as e:
                self.notify(f"Failed to copy: {e}")
        else:
            self.notify(f"Clipboard not available. Link:\n{url}")

    def action_theme_prev(self):
        self.notify("Theme cycle (previous) not implemented in this simple viewer")

    def action_theme_next(self):
        self.notify("Theme cycle (next) not implemented in this simple viewer")

    def action_back(self):
        """Return to previous view if possible"""
        try:
            # only pop if there is a previous screen
            self.app.pop_screen()
        except Exception:
            # nothing to pop
            pass

    def action_force_quit(self):
        """Force quit the application immediately"""
        os._exit(0)
    
    def action_next_post(self):
        """Select next post"""
        post_list = self.query_one("#post_list", ListView)
        if post_list.index is not None:
            post_list.action_cursor_down()
    
    def action_prev_post(self):
        """Select previous post"""
        post_list = self.query_one("#post_list", ListView)
        if post_list.index is not None:
            post_list.action_cursor_up()
    
    def action_view_post(self):
        """View selected post"""
        post_list = self.query_one("#post_list", ListView)
        if post_list.index is not None and self.posts:
            index = post_list.index
            if 0 <= index < len(self.posts):
                post = self.posts[index]
                self.app.push_screen(PostDetailScreen(post))
    
    def action_help(self):
        """Show help"""
        help_text = """
🔥 Textual Reddit Browser - Help

Navigation:
• ↑/↓ or j/k    - Navigate posts
• Enter/Space   - View selected post
• Escape/q      - Go back
• Ctrl+Q        - Quit application

Features:
• Ctrl+R/F5     - Refresh posts
• Ctrl+N        - Focus subreddit input
• S             - Change sort (hot/new/top/rising)
• H             - Show this help

Sidebar buttons let you quickly switch to popular subreddits.
Type subreddit names in the input box and press Enter.
        """
        self.notify(help_text.strip())

class RedditBrowserApp(App):
    """Simple Textual Reddit Browser"""
    
    CSS = """
    .sidebar {
        width: 25%;
        background: $surface-lighten-1;
        padding: 1;
        border-right: solid $primary;
    }
    
    .main-area {
        width: 75%;
        padding: 1;
    }
    
    .sidebar-title {
        text-align: center;
        background: $primary;
        color: $text;
        padding: 1;
        margin-bottom: 1;
    }
    
    .sidebar-btn {
        width: 100%;
        margin-bottom: 1;
    }
    
    .status-label {
        color: $accent;
        margin-top: 1;
        text-style: bold;
    }
    
    .status-value {
        background: $surface;
        padding: 0 1;
        margin-bottom: 1;
    }
    
    .posts-header {
        background: $primary;
        color: $text;
        padding: 0 1;
        text-align: center;
    }
    
    ListView {
        height: 1fr;
        border: solid $secondary;
    }
    
    .spacer {
        height: 2;
    }
    """
    
    TITLE = "🔥 Textual Reddit Browser"
    SUB_TITLE = "Arrow keys to navigate • Enter to view • Ctrl+Q to quit"
    
    def __init__(self):
        super().__init__()
        self.reddit_client = None
    
    def on_mount(self) -> None:
        """Initialize and show main browser"""
        try:
            self.reddit_client = SimpleRedditClient()
            self.push_screen(MainBrowser(self.reddit_client))
            self.notify("✅ Connected to Reddit!")
            
        except Exception as e:
            self.notify(f"❌ {str(e)}")
            if "credentials not configured" in str(e):
                self.notify("Please set up your Reddit API credentials in config.py")
                self.notify("Check REDDIT_SETUP_GUIDE.md for instructions")

def main():
    """Run the Reddit browser"""
    app = RedditBrowserApp()
    try:
        app.run()
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()