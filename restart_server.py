#!/usr/bin/env python3
"""
Script để restart web server và clear cache
"""

import os
import sys
import subprocess
import time

def restart_web_server():
    """Restart web server"""
    print("🔄 Restarting web server...")
    
    try:
        # Kill existing process
        if os.name == 'nt':  # Windows
            subprocess.run(['taskkill', '/f', '/im', 'python.exe'], capture_output=True)
        else:  # Linux/Mac
            subprocess.run(['pkill', '-f', 'web_server.py'], capture_output=True)
        
        time.sleep(2)
        
        # Start new server
        print("🚀 Starting web server...")
        subprocess.Popen([sys.executable, 'web_server.py'])
        
        print("✅ Web server restarted successfully!")
        print("🌐 Server should be available at: http://localhost:5000")
        
    except Exception as e:
        print(f"❌ Error restarting server: {e}")

def clear_cache_instructions():
    """Instructions to clear browser cache"""
    print("\n🧹 Browser Cache Clearing Instructions:")
    print("1. Press Ctrl+Shift+R (Windows/Linux) or Cmd+Shift+R (Mac)")
    print("2. Or press F12 to open DevTools, then:")
    print("   - Right-click on refresh button")
    print("   - Select 'Empty Cache and Hard Reload'")
    print("3. Or clear cache manually:")
    print("   - Chrome: Settings > Privacy > Clear browsing data")
    print("   - Firefox: Options > Privacy > Clear Data")
    print("   - Edge: Settings > Privacy > Clear browsing data")

def main():
    """Main function"""
    print("🔄 Web Server Restart Tool")
    print("=" * 40)
    
    restart_web_server()
    clear_cache_instructions()
    
    print("\n" + "=" * 40)
    print("✅ Restart completed!")
    print("📝 Next steps:")
    print("   1. Clear browser cache (see instructions above)")
    print("   2. Refresh the page")
    print("   3. Test modal functionality")
    print("   4. Check for JavaScript errors")

if __name__ == "__main__":
    main() 