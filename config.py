# Reddit API Configuration
# Fill in your Reddit API credentials below

# Reddit App Credentials (required)
CLIENT_ID = "4O-AvBsD-xtpuTgSgftJUw"          # Your Reddit app client ID (found under app name)
CLIENT_SECRET = "CorKagF1Tlz_V_zbjXVbabFe26NMiQ"      # Your Reddit app client secret (the "secret" field)

# IMPORTANT: For OAuth login to work, you must add this redirect URI to your Reddit app:
# Go to https://www.reddit.com/prefs/apps, edit your app, and add:
# http://localhost:8080/callback

# Reddit Account Credentials (optional - only needed for posting/commenting)
REDDIT_USERNAME = "greenygreenvegie"    # Your Reddit username (replace with your actual username)
REDDIT_PASSWORD = "sarthak27@"    # Your Reddit password (add your password here)

# User Agent (recommended to customize)
USER_AGENT = "RedditViewer/1.0 by u/SARTHAK_RATHOR"  # Updated with your username

# Example (DO NOT USE THESE):
# CLIENT_ID = "abcd1234efgh5678"
# CLIENT_SECRET = "your_secret_key_here_very_long_string"
# USER_AGENT = "RedditViewer/1.0 by u/your_reddit_username"