# Reddit Bot with PRAW

This project contains Python scripts to interact with Reddit using the PRAW (Python Reddit API Wrapper) library.

## Files

- `reddit_bot.py` - Basic Reddit bot with core functionality
- `reddit_bot_advanced.py` - Advanced bot with interactive menu and additional features
- `reddit_viewer_enhanced.py` - Enhanced post viewer with RTV-like interface
- `reddit_post_viewer.py` - Clean post viewer focused on individual posts
- `simple_reddit_browser.py` - **NEW!** Textual-powered Reddit browser with arrow key navigation
- `textual_reddit_browser.py` - **NEW!** Full-featured Textual Reddit browser
- `launch_reddit_browser.py` - **NEW!** Easy launcher for all Reddit browsers
- `test_reddit_credentials.py` - **NEW!** Test your Reddit API setup
- `config_template.py` - Configuration template for Reddit API credentials
- `requirements.txt` - Python dependencies

## Setup

### 1. Install Dependencies

The PRAW library has been installed in your virtual environment. If you need to install it again:

```bash
pip install praw
```

### 2. Get Reddit API Credentials

1. Go to [Reddit App Preferences](https://www.reddit.com/prefs/apps)
2. Click "Create App" or "Create Another App"
3. Fill in the form:
   - **Name**: Your bot name
   - **App type**: Select "script"
   - **Description**: Brief description of your bot
   - **About URL**: Can leave blank
   - **Redirect URI**: Use `http://localhost:8080` (required but not used for scripts)
4. Click "Create app"
5. Note down:
   - **Client ID**: Found under the app name (14-character string)
   - **Client Secret**: The "secret" field (longer string)

### 3. Configure Credentials

#### Option 1: Using Configuration File (Recommended)
1. Copy `config_template.py` to `config.py`
2. Fill in your credentials in `config.py`:
   ```python
   CLIENT_ID = "your_client_id_here"
   CLIENT_SECRET = "your_client_secret_here"
   USER_AGENT = "YourBotName/1.0 by YourRedditUsername"
   ```

#### Option 2: Direct Code Modification
Edit the credentials directly in `reddit_bot.py` or `reddit_bot_advanced.py`:
```python
client_id = "your_client_id_here"
client_secret = "your_client_secret_here"
```

## Usage

### Basic Bot
```bash
python reddit_bot.py
```

### Advanced Bot (Interactive Menu)
```bash
python reddit_bot_advanced.py
```

The advanced bot provides an interactive menu with options to:
1. Get posts from subreddits
2. Search for posts
3. Get subreddit information
4. Get user information
5. Get comments from posts

### Enhanced Reddit Viewer (RTV-like Interface)
```bash
python reddit_viewer_enhanced.py
```

**NEW!** Comprehensive Reddit viewer inspired by RTV that displays:
- Full post content with title, body, media type detection
- Complete comment threads with proper indentation
- Rich formatting with emojis and visual separators
- Media type detection (images, videos, external links)
- Post metadata (score, author, timestamps, flairs)
- Interactive browsing with post selection

### Simple Post Viewer
```bash
python reddit_post_viewer.py
```

Clean and focused post viewer for:
- Viewing individual posts with full formatting
- Threaded comment display
- Post search and selection
- Subreddit browsing with post previews

### 🔥 Textual Reddit Browser (Interactive Terminal UI)
```bash
python simple_reddit_browser.py
```

**NEW!** Full-featured terminal Reddit browser with:
- ✅ **Arrow key navigation** (↑↓ to browse posts)
- ✅ **Enter to view posts** in detail
- ✅ **No forced login** (read-only by default)
- ✅ **Interactive subreddit browsing**
- ✅ **Rich terminal interface** with Textual framework
- ✅ **Quick access sidebar** for popular subreddits
- ✅ **Sort options** (hot/new/top/rising)
- ✅ **Keyboard shortcuts** (Ctrl+R refresh, S to sort, etc.)

### Easy Launcher
```bash
python launch_reddit_browser.py
```

**NEW!** One-click launcher that:
- Tests your Reddit API setup
- Lets you choose which browser to use
- Guides you through any setup issues

## Features

### Core Features (All Viewers)
- **Read-only access**: Browse subreddits, search posts, get comments
- **Subreddit browsing**: Get hot, new, top, or rising posts
- **Search functionality**: Search across Reddit or specific subreddits
- **User information**: Get details about Reddit users
- **Comment retrieval**: Fetch comments from specific posts
- **Error handling**: Graceful handling of API errors and rate limits

### Enhanced Viewer Features
- **Full Post Display**: Complete post content with title, body, and metadata
- **Media Type Detection**: Identifies images, videos, YouTube links, etc.
- **Threaded Comments**: Properly indented comment trees with author info
- **Rich Formatting**: Visual separators, emojis, and organized layout
- **Interactive Selection**: Browse posts and select for detailed viewing
- **RTV-like Interface**: Terminal-based viewer inspired by RTV design
- **Customizable Display**: Adjustable terminal width and comment limits

### 🔥 Textual Browser Features (NEW!)
- **Arrow Key Navigation**: Use ↑↓ keys to browse posts naturally
- **Interactive Terminal UI**: Modern terminal interface with Textual framework
- **No Forced Login**: Browse Reddit without authentication (read-only mode)
- **Quick Access Sidebar**: Popular subreddits at your fingertips
- **Keyboard Shortcuts**: Efficient navigation with hotkeys
- **Real-time Updates**: Refresh and sort posts on-the-fly
- **Post Detail View**: Full post content with easy navigation
- **Clean Interface**: Focused, distraction-free browsing experience

## Rate Limiting

PRAW automatically handles Reddit's rate limiting. The script will pause between requests to comply with Reddit's API rules.

## Security Notes

- Never commit your `config.py` file to version control
- Keep your client secret secure
- Use a descriptive and unique user agent
- Follow Reddit's API terms of service

## Example Usage

```python
from reddit_bot_advanced import RedditBot

# Initialize bot
bot = RedditBot()

# Get hot posts from r/python
posts = bot.get_subreddit_posts("python", limit=10, sort_type="hot")

# Search for machine learning posts
results = bot.search_posts("machine learning", limit=5)

# Get subreddit info
info = bot.get_subreddit_info("MachineLearning")
```

## Troubleshooting

- **Authentication errors**: Double-check your client ID and secret
- **403 Forbidden**: Your app might not have the right permissions
- **429 Too Many Requests**: Wait a moment, you're hitting rate limits
- **Subreddit not found**: Check the subreddit name spelling
- **Connection errors**: Check your internet connection

## Next Steps

- Add posting functionality (requires username/password authentication)
- Implement comment posting and voting
- Add data export features (CSV, JSON)
- Create scheduled tasks for monitoring subreddits
- Add sentiment analysis for comments/posts