#!/usr/bin/env python3
"""
Textual-Powered Reddit Browser
Interactive terminal Reddit client with arrow key navigation
"""

import asyncio
import praw
from datetime import datetime
from typing import List, Dict, Any, Optional

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.widgets import (
    Header, Footer, Button, Input, Static, ListView, ListItem, 
    Label, Tree, Placeholder, LoadingIndicator, TabbedContent, TabPane,
    DataTable, Pretty
)
from textual.binding import Binding
from textual.reactive import reactive
from textual.message import Message
from textual.screen import Screen
from rich.text import Text
from rich.panel import Panel
from rich.markdown import Markdown
from rich import box

# Try to import configuration
try:
    import config
    USE_CONFIG_FILE = True
except ImportError:
    USE_CONFIG_FILE = False

class RedditClient:
    def __init__(self):
        self.reddit = None
        self.authenticated = False
        self.setup_reddit()
    
    def setup_reddit(self):
        """Setup Reddit instance"""
        try:
            if USE_CONFIG_FILE:
                client_id = getattr(config, 'CLIENT_ID', "")
                client_secret = getattr(config, 'CLIENT_SECRET', "")
                user_agent = getattr(config, 'USER_AGENT', "RedditBrowser/1.0")
                username = getattr(config, 'REDDIT_USERNAME', "")
                password = getattr(config, 'REDDIT_PASSWORD', "")
            else:
                client_id = ""
                client_secret = ""
                user_agent = "TextualRedditBrowser/1.0 by YourUsername"
                username = ""
                password = ""
            
            self.reddit = praw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=user_agent,
                username=username if username else None,
                password=password if password else None
            )
            
            # Test authentication
            try:
                user = self.reddit.user.me()
                self.authenticated = user is not None
            except:
                self.authenticated = False
                
        except Exception as e:
            self.reddit = None
            raise Exception(f"Reddit setup failed: {e}")
    
    def clean_subreddit_name(self, name: str) -> str:
        """Clean subreddit name"""
        if name.lower().startswith('r/'):
            return name[2:]
        return name
    
    def get_posts(self, subreddit_name: str, sort_type: str = "hot", limit: int = 25) -> List[Dict]:
        """Get posts from subreddit"""
        if not self.reddit:
            return []
        
        try:
            clean_name = self.clean_subreddit_name(subreddit_name)
            subreddit = self.reddit.subreddit(clean_name)
            
            if sort_type == "hot":
                posts = subreddit.hot(limit=limit)
            elif sort_type == "new":
                posts = subreddit.new(limit=limit)
            elif sort_type == "top":
                posts = subreddit.top(limit=limit)
            elif sort_type == "rising":
                posts = subreddit.rising(limit=limit)
            else:
                posts = subreddit.hot(limit=limit)
            
            results = []
            for post in posts:
                results.append({
                    'id': post.id,
                    'title': post.title,
                    'author': str(post.author) if post.author else '[deleted]',
                    'subreddit': str(post.subreddit),
                    'score': post.score,
                    'num_comments': post.num_comments,
                    'created_utc': post.created_utc,
                    'url': post.url,
                    'selftext': post.selftext,
                    'is_self': post.is_self,
                    'over_18': post.over_18,
                    'stickied': post.stickied,
                    'link_flair_text': post.link_flair_text,
                    'permalink': f"https://reddit.com{post.permalink}",
                    'submission': post  # Keep reference for comments
                })
            
            return results
            
        except Exception as e:
            return []
    
    def get_comments(self, submission, limit: int = 50) -> List[Dict]:
        """Get comments for a submission"""
        if not submission:
            return []
        
        try:
            submission.comments.replace_more(limit=0)
            comments = []
            
            def process_comment(comment, level=0):
                if hasattr(comment, 'body') and level < 10:
                    comments.append({
                        'id': comment.id,
                        'author': str(comment.author) if comment.author else '[deleted]',
                        'body': comment.body,
                        'score': comment.score,
                        'created_utc': comment.created_utc,
                        'level': level,
                        'is_submitter': getattr(comment, 'is_submitter', False),
                        'stickied': getattr(comment, 'stickied', False),
                        'score_hidden': getattr(comment, 'score_hidden', False)
                    })
                    
                    # Process replies
                    if hasattr(comment, 'replies'):
                        for reply in comment.replies[:5]:  # Limit replies
                            process_comment(reply, level + 1)
            
            for comment in submission.comments[:limit]:
                process_comment(comment)
            
            return comments
            
        except Exception as e:
            return []

class PostListView(ListView):
    """Custom ListView for Reddit posts"""
    
    BINDINGS = [
        Binding("enter", "select_cursor", "Select Post", show=False),
        Binding("j,down", "cursor_down", "Next", show=False),
        Binding("k,up", "cursor_up", "Previous", show=False),
    ]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.posts = []
    
    def load_posts(self, posts: List[Dict]):
        """Load posts into the list view"""
        self.posts = posts
        self.clear()
        
        for i, post in enumerate(posts):
            # Create rich text for the post
            title = Text(post['title'], style="bold")
            if post['over_18']:
                title.append(" [NSFW]", style="red bold")
            if post['stickied']:
                title.append(" [PINNED]", style="green bold")
            
            meta = Text()
            meta.append(f"👤 u/{post['author']} ", style="cyan")
            meta.append(f"📊 {post['score']:,} pts ", style="yellow")
            meta.append(f"💬 {post['num_comments']:,} comments ", style="magenta")
            
            # Time formatting
            try:
                dt = datetime.fromtimestamp(post['created_utc'])
                time_ago = datetime.now() - dt
                if time_ago.days > 0:
                    time_str = f"{time_ago.days}d ago"
                else:
                    hours = time_ago.seconds // 3600
                    time_str = f"{hours}h ago" if hours > 0 else "now"
                meta.append(f"⏰ {time_str}", style="dim")
            except:
                pass
            
            # Create the list item
            item_content = Static()
            item_content.update(Panel(
                Vertical(title, meta),
                box=box.ROUNDED,
                border_style="blue"
            ))
            
            self.append(ListItem(item_content))

class CommentTree(Tree):
    """Tree widget for displaying Reddit comments"""
    
    def __init__(self, *args, **kwargs):
        super().__init__("Comments", *args, **kwargs)
        self.comments = []
    
    def load_comments(self, comments: List[Dict]):
        """Load comments into tree structure"""
        self.comments = comments
        self.clear()
        
        # Group comments by level
        comment_nodes = {}
        
        for comment in comments:
            level = comment['level']
            
            # Create comment text
            author = comment['author']
            if comment['is_submitter']:
                author += " [OP]"
            
            score_text = str(comment['score']) if not comment['score_hidden'] else "[hidden]"
            
            header = f"u/{author} • {score_text} points"
            if comment['stickied']:
                header += " • [PINNED]"
            
            # Truncate long comments
            body = comment['body']
            if len(body) > 200:
                body = body[:200] + "..."
            
            comment_text = f"{header}\n{body}"
            
            if level == 0:
                # Top level comment
                node = self.root.add(comment_text)
                comment_nodes[comment['id']] = node
            else:
                # Try to find parent (simplified - just add to root for now)
                node = self.root.add("  " * level + comment_text)
                comment_nodes[comment['id']] = node

class PostDetailScreen(Screen):
    """Screen for showing post details and comments"""
    
    BINDINGS = [
        Binding("escape,q", "back", "Back to List"),
        Binding("r", "refresh_comments", "Refresh Comments"),
    ]
    
    def __init__(self, reddit_client: RedditClient, post: Dict):
        super().__init__()
        self.reddit_client = reddit_client
        self.post = post
        self.comments = []
    
    def compose(self) -> ComposeResult:
        """Compose the post detail screen"""
        
        # Post content
        post_content = Static()
        title = Text(self.post['title'], style="bold cyan")
        
        meta_text = Text()
        meta_text.append(f"👤 u/{self.post['author']} in r/{self.post['subreddit']}\n", style="yellow")
        meta_text.append(f"📊 {self.post['score']:,} points • 💬 {self.post['num_comments']:,} comments\n", style="magenta")
        
        if self.post['link_flair_text']:
            meta_text.append(f"🏷️ {self.post['link_flair_text']}\n", style="green")
        
        content_text = Text()
        if self.post['is_self'] and self.post['selftext']:
            content_text.append(self.post['selftext'])
        elif not self.post['is_self']:
            content_text.append(f"🔗 {self.post['url']}")
        
        post_panel = Panel(
            Vertical(title, meta_text, content_text),
            title="Post Details",
            border_style="cyan"
        )
        
        post_content.update(post_panel)
        
        yield Header()
        with Container():
            yield post_content
            yield CommentTree(id="comment_tree")
        yield Footer()
    
    def on_mount(self) -> None:
        """Load comments when screen mounts"""
        self.load_comments()
    
    def load_comments(self):
        """Load comments for the post"""
        self.notify("Loading comments...")
        
        try:
            comments = self.reddit_client.get_comments(self.post['submission'])
            comment_tree = self.query_one("#comment_tree", CommentTree)
            comment_tree.load_comments(comments)
            self.notify(f"Loaded {len(comments)} comments")
        except Exception as e:
            self.notify(f"Error loading comments: {e}")
    
    def action_back(self):
        """Go back to main screen"""
        self.app.pop_screen()
    
    def action_refresh_comments(self):
        """Refresh comments"""
        self.load_comments()

class SubredditBrowser(Screen):
    """Main screen for browsing subreddits"""
    
    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit"),
        Binding("ctrl+r", "refresh", "Refresh"),
        Binding("ctrl+n", "new_subreddit", "New Subreddit"),
        Binding("s", "change_sort", "Change Sort"),
        Binding("enter", "view_post", "View Post"),
    ]
    
    current_subreddit = reactive("python")
    current_sort = reactive("hot")
    
    def __init__(self, reddit_client: RedditClient):
        super().__init__()
        self.reddit_client = reddit_client
        self.posts = []
    
    def compose(self) -> ComposeResult:
        """Compose the main browser screen"""
        yield Header()
        
        with Container():
            with Horizontal():
                with Vertical(classes="sidebar"):
                    yield Button("🏠 Front Page", id="btn_frontpage", classes="sidebar-btn")
                    yield Button("🔥 All", id="btn_all", classes="sidebar-btn")
                    yield Button("🎲 Random", id="btn_random", classes="sidebar-btn")
                    yield Button("⚙️ Settings", id="btn_settings", classes="sidebar-btn")
                    yield Static(f"Current: r/{self.current_subreddit}\nSort: {self.current_sort}", id="status")
                
                with Vertical(classes="main-content"):
                    yield Input(placeholder="Enter subreddit name...", id="subreddit_input")
                    yield PostListView(id="post_list")
        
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
                25
            )
            self.posts = posts
            
            post_list = self.query_one("#post_list", PostListView)
            post_list.load_posts(posts)
            
            # Update status
            status = self.query_one("#status", Static)
            status.update(f"Current: r/{self.current_subreddit}\nSort: {self.current_sort}\nPosts: {len(posts)}")
            
            self.notify(f"Loaded {len(posts)} posts from r/{self.current_subreddit}")
            
        except Exception as e:
            self.notify(f"Error loading posts: {e}")
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses"""
        if event.button.id == "btn_frontpage":
            self.current_subreddit = "front"
            self.load_posts()
        elif event.button.id == "btn_all":
            self.current_subreddit = "all" 
            self.load_posts()
        elif event.button.id == "btn_random":
            self.current_subreddit = "random"
            self.load_posts()
    
    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle subreddit input submission"""
        if event.input.id == "subreddit_input":
            subreddit = event.value.strip()
            if subreddit:
                self.current_subreddit = subreddit
                self.load_posts()
                event.input.clear()
    
    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle post selection"""
        if event.list_view.id == "post_list":
            if event.item and hasattr(event.item, 'index') and event.item.index is not None:
                post = self.posts[event.item.index]
                self.app.push_screen(PostDetailScreen(self.reddit_client, post))
    
    def action_view_post(self):
        """View selected post"""
        post_list = self.query_one("#post_list", PostListView)
        if post_list.index is not None and post_list.index < len(self.posts):
            post = self.posts[post_list.index]
            self.app.push_screen(PostDetailScreen(self.reddit_client, post))
    
    def action_refresh(self):
        """Refresh current view"""
        self.load_posts()
    
    def action_new_subreddit(self):
        """Focus on subreddit input"""
        self.query_one("#subreddit_input", Input).focus()
    
    def action_change_sort(self):
        """Cycle through sort types"""
        sorts = ["hot", "new", "top", "rising"]
        current_index = sorts.index(self.current_sort)
        self.current_sort = sorts[(current_index + 1) % len(sorts)]
        self.load_posts()

class RedditBrowserApp(App):
    """Main Textual Reddit Browser App"""
    
    CSS = """
    .sidebar {
        width: 25%;
        background: $surface;
        padding: 1;
    }
    
    .main-content {
        width: 75%;
        padding: 1;
    }
    
    .sidebar-btn {
        width: 100%;
        margin-bottom: 1;
    }
    
    PostListView {
        height: 1fr;
        border: solid $primary;
    }
    
    CommentTree {
        height: 1fr;
        border: solid $secondary;
    }
    
    #status {
        margin-top: 2;
        padding: 1;
        border: solid $accent;
    }
    """
    
    TITLE = "🔥 Textual Reddit Browser"
    SUB_TITLE = "Interactive Terminal Reddit Client"
    
    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", priority=True),
        Binding("ctrl+c", "quit", "Quit", priority=True),
    ]
    
    def __init__(self):
        super().__init__()
        self.reddit_client = None
    
    def on_mount(self) -> None:
        """Initialize Reddit client and show main screen"""
        try:
            self.reddit_client = RedditClient()
            if not self.reddit_client.reddit:
                self.exit(message="Failed to connect to Reddit. Check your credentials.")
                return
            
            self.push_screen(SubredditBrowser(self.reddit_client))
            
            if self.reddit_client.authenticated:
                self.notify("✅ Logged in to Reddit!")
            else:
                self.notify("ℹ️ Using Reddit in read-only mode")
                
        except Exception as e:
            self.exit(message=f"Error initializing Reddit client: {e}")

def main():
    """Run the Textual Reddit Browser"""
    app = RedditBrowserApp()
    app.run()

if __name__ == "__main__":
    main()