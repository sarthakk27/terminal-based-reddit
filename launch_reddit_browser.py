#!/usr/bin/env python3
"""
Reddit Browser Launcher
Quick launcher to test your setup and run the browser
"""

import sys
import subprocess

def check_credentials():
    """Check if Reddit credentials are configured"""
    try:
        import config
        if hasattr(config, 'CLIENT_ID') and config.CLIENT_ID:
            print("✅ Reddit credentials found")
            return True
        else:
            print("❌ Reddit credentials not configured")
            return False
    except ImportError:
        print("❌ Config file not found")
        return False

def test_connection():
    """Test Reddit connection"""
    print("🧪 Testing Reddit connection...")
    try:
        result = subprocess.run([sys.executable, "test_reddit_credentials.py"], 
                              capture_output=True, text=True, timeout=30)
        
        if "SUCCESS" in result.stdout:
            print("✅ Reddit connection working!")
            return True
        else:
            print("❌ Reddit connection failed")
            print(result.stdout)
            return False
    except Exception as e:
        print(f"❌ Error testing connection: {e}")
        return False

def launch_browser(browser_type="simple"):
    """Launch the Reddit browser"""
    browsers = {
        "simple": "simple_reddit_browser.py",
        "enhanced": "reddit_viewer_enhanced.py", 
        "textual": "textual_reddit_browser.py"
    }
    
    script = browsers.get(browser_type, browsers["simple"])
    
    print(f"🚀 Launching {browser_type} Reddit browser...")
    try:
        subprocess.run([sys.executable, script])
    except KeyboardInterrupt:
        print("\n👋 Browser closed")
    except Exception as e:
        print(f"❌ Error launching browser: {e}")

def main():
    """Main launcher function"""
    print("🔥 Reddit Browser Launcher 🔥")
    print("=" * 40)
    
    # Check setup
    if not check_credentials():
        print("\n📋 Setup needed:")
        print("1. Check REDDIT_SETUP_GUIDE.md for instructions")
        print("2. Configure your credentials in config.py")
        print("3. Run this launcher again")
        return
    
    # Test connection
    if not test_connection():
        print("\n🔧 Connection issues:")
        print("1. Double-check your Reddit API credentials")
        print("2. Make sure your app type is 'script'")
        print("3. Verify CLIENT_ID and CLIENT_SECRET are correct")
        return
    
    # Launch browser
    print("\n🎯 Choose browser type:")
    print("1. Simple Browser (recommended)")
    print("2. Enhanced Viewer")
    print("3. Full Textual Browser")
    print("0. Exit")
    
    while True:
        try:
            choice = input("\nEnter choice (0-3): ").strip()
            
            if choice == "0":
                print("👋 Goodbye!")
                break
            elif choice == "1":
                launch_browser("simple")
                break
            elif choice == "2": 
                launch_browser("enhanced")
                break
            elif choice == "3":
                launch_browser("textual")
                break
            else:
                print("❌ Invalid choice, try again")
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break

if __name__ == "__main__":
    main()