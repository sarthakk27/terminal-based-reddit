#!/usr/bin/env python3
"""
Terminal-style Reddit Browser
Clean, minimal terminal interface like Ubuntu/Kali
"""

import praw
from datetime import datetime, timedelta
import time
from typing import List, Dict, Any, Optional
import webbrowser
import subprocess
import sys

from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal, ScrollableContainer
from textual.widgets import Header, Footer, Static, ListView, ListItem, Input
from textual.binding import Binding
from textual.screen import Screen
from textual.reactive import reactive
from rich.text import Text
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

# Optional clipboard support
try:
    import pyperclip
    HAS_PYPERCLIP = True
except ImportError:
    HAS_PYPERCLIP = False

# Import config
try:
    from config import CLIENT_ID, CLIENT_SECRET, USER_AGENT
except ImportError:
    print("Error: config.py not found. Please create it from config_template.py")
    sys.exit(1)

class RedditClient:
    """Simple Reddit API client"""
    
    def __init__(self):
        self.reddit = None
        self.setup_reddit()
    
    def setup_reddit(self):
        """Initialize Reddit instance"""
        try:
            self.reddit = praw.Reddit(
                client_id=CLIENT_ID,
                client_secret=CLIENT_SECRET,
                user_agent=USER_AGENT
            )
            # Test the connection
            self.reddit.user.me()
        except Exception:
            # Continue without login for read-only access
            pass
    
    def get_posts(self, subreddit_name: str, sort_type: str = "hot", limit: int = 25) -> List[Dict]:
        """Fetch posts from a subreddit"""
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            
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
                        'title': post.title,
                        'author': str(post.author) if post.author else '[deleted]',
                        'subreddit': str(post.subreddit),
                        'score': post.score,
                        'num_comments': post.num_comments,
                        'created_utc': post.created_utc,
                        'url': post.url,
                        'permalink': post.permalink,
                        'selftext': post.selftext,
                        'is_self': post.is_self,
                        'over_18': post.over_18,
                        'stickied': post.stickied,
                        'link_flair_text': post.link_flair_text or '',
                        'submission': post
                    })
                except Exception:
                    continue
            
            return results
            
        except Exception as e:
            return []

class PostScreen(Screen):
    """Terminal-style post detail screen with scrolling"""
    
    BINDINGS = [
        Binding("escape,q", "back", "Back"),
        Binding("j,down", "scroll_down", "Down"),
        Binding("k,up", "scroll_up", "Up"),
        Binding("space", "page_down", "Page Down"),
        Binding("b", "page_up", "Page Up"),
        Binding("g", "scroll_top", "Top"),
        Binding("G", "scroll_bottom", "Bottom"),
        Binding("o", "open_link", "Open Link"),
        Binding("r", "refresh", "Refresh"),
    ]
    
    def __init__(self, post: Dict):
        super().__init__()
        self.post = post
        self.comments = []
    
    def compose(self) -> ComposeResult:
        """Create scrollable terminal-style layout"""
        yield Static("reddit-browser", classes="status-bar")
        
        with ScrollableContainer(id="main_scroll"):
            yield Static(self._format_post(), id="post_content")
        
        yield Static(
            "[ESC/q] Back  [j/k] Scroll  [Space/b] Page  [o] Open  [r] Refresh",
            classes="status-bar"
        )
    
    def on_mount(self):
        """Load comments on mount"""
        self.load_comments()
    
    def _format_post(self) -> Text:
        """Format post content in terminal style"""
        text = Text()
        
        # Header line
        text.append(f"r/{self.post['subreddit']}", style="green")
        text.append(" • ")
        text.append(f"u/{self.post['author']}", style="cyan")
        text.append(" • ")
        text.append(f"{self._time_ago(self.post['created_utc'])}")
        text.append("\n")
        
        # Title
        text.append(self.post['title'], style="bold white")
        text.append("\n")
        
        # Meta info
        text.append(f"↑ {self.post['score']} ", style="green" if self.post['score'] >= 0 else "red")
        text.append(f"💬 {self.post['num_comments']} ")
        
        if self.post['over_18']:
            text.append("[NSFW] ", style="red bold")
        if self.post['stickied']:
            text.append("[PINNED] ", style="yellow")
        if self.post['link_flair_text']:
            text.append(f"[{self.post['link_flair_text']}] ", style="blue")
        
        text.append("\n" + "─" * 80 + "\n")
        
        # Content
        if self.post['is_self'] and self.post['selftext']:
            text.append(self.post['selftext'])
            text.append("\n")
        elif not self.post['is_self']:
            text.append(f"Link: {self.post['url']}", style="blue underline")
            text.append("\n")
        
        text.append("\n" + "─" * 80 + "\n")
        text.append("COMMENTS:\n", style="bold")
        
        # Comments
        if self.comments:
            for i, comment in enumerate(self.comments[:50], 1):  # Limit to 50 comments
                if comment.get('body') and comment.get('body') != '[deleted]':
                    text.append(f"\n[{i}] u/{comment.get('author', '[deleted]')}", style="cyan")
                    text.append(f" ({comment.get('score', 0)} pts)\n", style="dim")
                    text.append(f"{comment.get('body', '')}\n")
        else:
            text.append("Loading comments...\n", style="dim")
        
        return text
    
    def load_comments(self):
        """Load comments from Reddit"""
        try:
            submission = self.post['submission']
            submission.comments.replace_more(limit=0)  # Remove "more comments"
            
            self.comments = []
            for comment in submission.comments.list()[:50]:  # Limit comments
                if hasattr(comment, 'body') and comment.body != '[deleted]':
                    self.comments.append({
                        'author': str(comment.author) if comment.author else '[deleted]',
                        'body': comment.body,
                        'score': comment.score if hasattr(comment, 'score') else 0,
                        'created_utc': comment.created_utc if hasattr(comment, 'created_utc') else 0
                    })
            
            # Refresh the content
            self.query_one("#post_content").update(self._format_post())
            
        except Exception as e:
            self.notify(f"Failed to load comments: {e}")
    
    def _time_ago(self, timestamp):
        """Convert timestamp to human readable"""
        try:
            now = datetime.utcnow()
            post_time = datetime.utcfromtimestamp(timestamp)
            diff = now - post_time
            
            if diff.days > 0:
                return f"{diff.days}d"
            elif diff.seconds > 3600:
                return f"{diff.seconds // 3600}h"
            elif diff.seconds > 60:
                return f"{diff.seconds // 60}m"
            else:
                return "now"
        except:
            return "?"
    
    def action_back(self):
        """Go back to main screen"""
        self.app.pop_screen()
    
    def action_scroll_down(self):
        """Scroll down"""
        self.query_one("#main_scroll").action_scroll_down()
    
    def action_scroll_up(self):
        """Scroll up"""
        self.query_one("#main_scroll").action_scroll_up()
    
    def action_page_down(self):
        """Page down"""
        container = self.query_one("#main_scroll")
        for _ in range(10):
            container.action_scroll_down()
    
    def action_page_up(self):
        """Page up"""
        container = self.query_one("#main_scroll")
        for _ in range(10):
            container.action_scroll_up()
    
    def action_scroll_top(self):
        """Go to top"""
        self.query_one("#main_scroll").action_scroll_home()
    
    def action_scroll_bottom(self):
        """Go to bottom"""
        self.query_one("#main_scroll").action_scroll_end()
    
    def action_open_link(self):
        """Open the post URL"""
        try:
            webbrowser.open(self.post['url'])
        except:
            self.notify("Failed to open link")
    
    def action_refresh(self):
        """Refresh comments"""
        self.load_comments()

class MainScreen(Screen):
    """Terminal-style main browser screen"""
    
    BINDINGS = [
        Binding("q,ctrl+c", "quit", "Quit"),
        Binding("r,f5", "refresh", "Refresh"),
        Binding("j,down", "cursor_down", "Down"),
        Binding("k,up", "cursor_up", "Up"),
        Binding("enter,space", "select", "View Post"),
        Binding("o", "open_link", "Open Link"),
        Binding("s", "change_sort", "Sort"),
        Binding("slash", "prompt", "Command"),
        Binding("g", "top", "Top"),
        Binding("G", "bottom", "Bottom"),
        Binding("n", "page_down", "Next Page"),
        Binding("p", "page_up", "Prev Page"),
    ]
    
    def __init__(self, reddit_client: RedditClient):
        super().__init__()
        self.reddit_client = reddit_client
        self.posts = []
        self.current_subreddit = "python"
        self.current_sort = "hot"
    
    def compose(self) -> ComposeResult:
        """Terminal-style layout"""
        # Status bar
        yield Static(f"reddit-browser @ r/{self.current_subreddit} ({self.current_sort})", 
                    classes="status-bar")
        
        # Posts list
        yield ListView(id="posts_list")
        
        # Command bar
        yield Static(
            "[q] Quit  [r] Refresh  [j/k] Navigate  [Enter] View  [/] Command  [s] Sort",
            classes="status-bar"
        )
    
    def on_mount(self):
        """Load initial posts"""
        self.load_posts()
    
    def load_posts(self):
        """Load posts from Reddit"""
        self.posts = self.reddit_client.get_posts(self.current_subreddit, self.current_sort)
        list_view = self.query_one("#posts_list")
        list_view.clear()
        
        for i, post in enumerate(self.posts, 1):
            # Terminal-style post display
            title = post['title'][:100] + "..." if len(post['title']) > 100 else post['title']
            
            post_text = Text()
            post_text.append(f"{i:2d}. ", style="dim")
            post_text.append(title, style="white")
            post_text.append(f" ({post['score']}↑)", style="green" if post['score'] >= 0 else "red")
            post_text.append(f" u/{post['author']}", style="cyan")
            post_text.append(f" {self._time_ago(post['created_utc'])}", style="dim")
            
            if post['over_18']:
                post_text.append(" [NSFW]", style="red")
            if post['stickied']:
                post_text.append(" [PIN]", style="yellow")
            
            list_view.append(ListItem(Static(post_text)))
        
        # Update status
        self.query_one(".status-bar").update(
            f"reddit-browser @ r/{self.current_subreddit} ({self.current_sort}) - {len(self.posts)} posts"
        )
    
    def _time_ago(self, timestamp):
        """Convert timestamp to human readable"""
        try:
            now = datetime.utcnow()
            post_time = datetime.utcfromtimestamp(timestamp)
            diff = now - post_time
            
            if diff.days > 0:
                return f"{diff.days}d"
            elif diff.seconds > 3600:
                return f"{diff.seconds // 3600}h"
            elif diff.seconds > 60:
                return f"{diff.seconds // 60}m"
            else:
                return "now"
        except:
            return "?"
    
    def action_cursor_down(self):
        """Move cursor down"""
        self.query_one("#posts_list").action_cursor_down()
    
    def action_cursor_up(self):
        """Move cursor up"""
        self.query_one("#posts_list").action_cursor_up()
    
    def action_select(self):
        """View selected post"""
        list_view = self.query_one("#posts_list")
        if list_view.index is not None and list_view.index < len(self.posts):
            post = self.posts[list_view.index]
            self.app.push_screen(PostScreen(post))
    
    def action_open_link(self):
        """Open selected post link"""
        list_view = self.query_one("#posts_list")
        if list_view.index is not None and list_view.index < len(self.posts):
            post = self.posts[list_view.index]
            try:
                webbrowser.open(post['url'])
            except:
                self.notify("Failed to open link")
    
    def action_refresh(self):
        """Refresh posts"""
        self.load_posts()
    
    def action_change_sort(self):
        """Cycle through sort options"""
        sorts = ["hot", "new", "top", "rising"]
        current_index = sorts.index(self.current_sort)
        self.current_sort = sorts[(current_index + 1) % len(sorts)]
        self.load_posts()
    
    def action_prompt(self):
        """Show command prompt"""
        def handle_command(command: str):
            if command.strip():
                self.parse_command(command.strip())
        
        self.app.push_screen(CommandScreen(handle_command))
    
    def parse_command(self, command: str):
        """Parse and execute commands"""
        if command.startswith('/r/'):
            subreddit = command[3:]
            self.current_subreddit = subreddit
            self.load_posts()
        elif command.startswith('/'):
            # Remove leading slash and treat as subreddit
            self.current_subreddit = command[1:]
            self.load_posts()
        else:
            # Direct subreddit name
            self.current_subreddit = command
            self.load_posts()
    
    def action_top(self):
        """Go to top"""
        list_view = self.query_one("#posts_list")
        list_view.index = 0
    
    def action_bottom(self):
        """Go to bottom"""
        list_view = self.query_one("#posts_list")
        if self.posts:
            list_view.index = len(self.posts) - 1
    
    def action_page_down(self):
        """Page down"""
        list_view = self.query_one("#posts_list")
        for _ in range(10):
            list_view.action_cursor_down()
    
    def action_page_up(self):
        """Page up"""
        list_view = self.query_one("#posts_list")
        for _ in range(10):
            list_view.action_cursor_up()

class CommandScreen(Screen):
    """Simple command input screen"""
    
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
    
    def compose(self) -> ComposeResult:
        yield Static("Enter command (subreddit name or /r/subreddit):")
        yield Input(placeholder="python", id="command_input")
    
    def on_mount(self):
        self.query_one("#command_input").focus()
    
    def on_input_submitted(self, event: Input.Submitted):
        self.callback(event.value)
        self.app.pop_screen()
    
    def on_key(self, event):
        if event.key == "escape":
            self.app.pop_screen()

class TerminalRedditApp(App):
    """Terminal-style Reddit browser application"""
    
    CSS = """
    Screen {
        background: black;
        color: white;
    }
    
    .status-bar {
        background: black;
        color: white;
        dock: top;
        height: 1;
        text-align: left;
    }
    
    ListView {
        background: black;
        color: white;
    }
    
    ListView > ListItem {
        background: black;
        color: white;
        padding: 0;
        height: 1;
    }
    
    ListView > ListItem:hover {
        background: #333333;
    }
    
    ListView:focus > .list--highlight {
        background: #444444;
        color: white;
    }
    
    Static {
        background: black;
        color: white;
    }
    
    ScrollableContainer {
        background: black;
        color: white;
    }
    
    Input {
        background: black;
        color: white;
    }
    """
    
    def __init__(self):
        super().__init__()
        self.reddit_client = RedditClient()
    
    def on_mount(self):
        """Set up the app"""
        self.push_screen(MainScreen(self.reddit_client))

if __name__ == "__main__":
    app = TerminalRedditApp()
    app.run()