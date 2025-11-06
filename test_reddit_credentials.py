#!/usr/bin/env python3
"""
Reddit API Credentials Test Script
This script tests your Reddit API setup and diagnoses common issues.
"""

import praw
import sys

def test_reddit_connection():
    """Test Reddit API connection and provide detailed feedback"""
    
    print("🧪 Testing Reddit API Connection...")
    print("=" * 50)
    
    # Try to import config
    try:
        import config
        print("✅ Config file found")
        
        client_id = getattr(config, 'CLIENT_ID', '')
        client_secret = getattr(config, 'CLIENT_SECRET', '')
        user_agent = getattr(config, 'USER_AGENT', '')
        
        # Check if credentials are filled
        if not client_id:
            print("❌ CLIENT_ID is empty in config.py")
            return False
        if not client_secret:
            print("❌ CLIENT_SECRET is empty in config.py")
            return False
        if not user_agent or user_agent == "RedditViewer/1.0 by YourUsername":
            print("⚠️  USER_AGENT should be customized with your Reddit username")
        
        print(f"✅ CLIENT_ID: {client_id[:8]}...")
        print(f"✅ CLIENT_SECRET: {client_secret[:8]}...")
        print(f"✅ USER_AGENT: {user_agent}")
        
    except ImportError:
        print("❌ Config file not found. Please create config.py with your credentials.")
        return False
    
    # Test PRAW connection
    try:
        print("\n🔌 Testing PRAW connection...")
        
        reddit = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent
        )
        
        print("✅ PRAW instance created successfully")
        
        # Test basic API call
        print("\n🧪 Testing basic API access...")
        
        # Try to access a public subreddit
        subreddit = reddit.subreddit('python')
        
        # Get one post to test API access
        posts = list(subreddit.hot(limit=1))
        
        if posts:
            post = posts[0]
            print(f"✅ Successfully retrieved post: '{post.title[:50]}...'")
            print(f"✅ Author: {post.author}")
            print(f"✅ Score: {post.score}")
            print(f"✅ Subreddit: r/{post.subreddit}")
            
            print("\n🎉 SUCCESS! Your Reddit API credentials are working correctly!")
            return True
        else:
            print("❌ No posts retrieved - this shouldn't happen")
            return False
            
    except Exception as e:
        print(f"\n❌ Error testing Reddit connection: {e}")
        
        error_str = str(e).lower()
        
        if '401' in error_str or 'unauthorized' in error_str:
            print("\n💡 DIAGNOSIS: 401 Unauthorized Error")
            print("   This means your CLIENT_ID or CLIENT_SECRET is incorrect.")
            print("   Please double-check your credentials at https://www.reddit.com/prefs/apps")
            
        elif '403' in error_str or 'forbidden' in error_str:
            print("\n💡 DIAGNOSIS: 403 Forbidden Error")
            print("   This might mean:")
            print("   1. Your app type is not set to 'script'")
            print("   2. Your app doesn't have the right permissions")
            
        elif 'rate limit' in error_str or '429' in error_str:
            print("\n💡 DIAGNOSIS: Rate Limit Error")
            print("   You're making requests too quickly. Wait a few minutes and try again.")
            
        elif 'user agent' in error_str:
            print("\n💡 DIAGNOSIS: User Agent Error")
            print("   Your USER_AGENT string might be invalid or too generic.")
            
        else:
            print(f"\n💡 DIAGNOSIS: Unknown error")
            print(f"   Error details: {e}")
        
        return False

def main():
    """Main test function"""
    print("🔑 Reddit API Credentials Tester")
    print("=" * 50)
    
    success = test_reddit_connection()
    
    if success:
        print("\n🚀 You're ready to use the Reddit viewers!")
        print("   Try running: python reddit_viewer_enhanced.py")
    else:
        print("\n🔧 Please fix the issues above and run this test again.")
        print("   Check REDDIT_SETUP_GUIDE.md for detailed instructions.")
    
    print("\n" + "=" * 50)

if __name__ == "__main__":
    main()