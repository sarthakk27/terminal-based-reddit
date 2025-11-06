# 🔑 REDDIT API SETUP GUIDE

## Step-by-Step Instructions to Get Your Reddit API Credentials

### 1. Create a Reddit App

1. **Log into Reddit** at https://www.reddit.com
2. **Go to Reddit App Preferences**: https://www.reddit.com/prefs/apps
3. **Scroll down** and click **"Create App"** or **"Create Another App"**

### 2. Fill Out the App Form

- **Name**: Give your app a name (e.g., "My Reddit Viewer")
- **App type**: Select **"script"** (this is important!)
- **Description**: Brief description (e.g., "Personal Reddit viewer")
- **About URL**: Leave blank or put any URL
- **Redirect URI**: Put `http://localhost:8080` (required but not used for scripts)

### 3. Get Your Credentials

After creating the app, you'll see:

```
Your App Name                          [edit] [delete]
personal use script by yourusername
abcd1234efgh5678                      <- This is your CLIENT_ID
secret: xyz789abc123def456ghi         <- This is your CLIENT_SECRET
```

### 4. Update config.py

Open `config.py` and fill in:

```python
CLIENT_ID = "abcd1234efgh5678"        # The short string under your app name
CLIENT_SECRET = "xyz789abc123def456ghi"   # The long string after "secret:"
USER_AGENT = "RedditViewer/1.0 by u/yourusername"  # Replace with your Reddit username
```

### 5. Test Your Setup

Run one of the viewers:
```bash
python reddit_viewer_enhanced.py
```

You should see "✅ Reddit connection established!" instead of authentication errors.

## Troubleshooting

### 401 Error (Current Issue)
- **Cause**: Missing or incorrect CLIENT_ID/CLIENT_SECRET
- **Fix**: Double-check your credentials from the Reddit app page

### 403 Error  
- **Cause**: App permissions issue
- **Fix**: Make sure you selected "script" type when creating the app

### Rate Limiting
- **Cause**: Too many requests too quickly
- **Fix**: Wait a few minutes, PRAW handles this automatically

### "User not found" 
- **Cause**: Authentication working but user info not accessible
- **Fix**: This is normal for read-only access, you can ignore this

## Important Notes

- ✅ **Read-only access** doesn't require username/password
- ✅ **CLIENT_ID and CLIENT_SECRET** are sufficient for browsing
- ✅ **Keep credentials private** - don't share them
- ✅ **User Agent** should be unique and descriptive

## Need Help?

If you're still having issues:
1. Double-check the app type is "script"
2. Verify you copied the credentials correctly
3. Make sure there are no extra spaces in config.py
4. Try creating a new Reddit app if the first one doesn't work