#!/usr/bin/env python3
"""
Test Angel One Smart API authentication with complete credentials
"""

import asyncio
import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.auth.angel_one_auth import AngelOneAuth
from src.utils.config_manager import ConfigManager

async def test_angel_one_auth():
    """Test complete Angel One authentication."""
    print("🔐 Testing Angel One Smart API Authentication...")
    print("=" * 60)
    
    try:
        # Initialize configuration
        config = ConfigManager()
        
        # Display loaded configuration (safely)
        angel_config = config.get('angel_one', {})
        print(f"📱 App Name: {angel_config.get('app_name', 'Not set')}")
        print(f"🔑 API Key: {angel_config.get('api_key', 'Not set')[:8]}...")
        print(f"👤 Client Code: {angel_config.get('client_code', 'Not set')}")
        print(f"🔒 TOTP Secret: {'Set' if angel_config.get('totp_secret') else 'Not set'}")
        print(f"🔑 Password: {'Set' if angel_config.get('password') else 'Not set'}")
        print()
        
        # Initialize authentication with config path instead of config object
        auth_manager = AngelOneAuth()
        
        # Test TOTP generation
        print("🔢 Generating TOTP...")
        totp_code = auth_manager.generate_totp()
        print(f"   Current TOTP: {totp_code}")
        print()
        
        # Test login
        print("🚀 Attempting login to Angel One...")
        login_result = await auth_manager.login()
        
        if login_result:
            print("✅ Login successful!")
            
            # Test getting profile
            print("\n📋 Getting user profile...")
            profile = await auth_manager.get_profile()
            
            if profile:
                print("✅ Profile retrieved successfully!")
                print(f"   Name: {profile.get('clientname', 'N/A')}")
                print(f"   Email: {profile.get('email', 'N/A')}")
                print(f"   Mobile: {profile.get('mobileno', 'N/A')}")
                print(f"   Broker: {profile.get('broker', 'N/A')}")
            else:
                print("❌ Failed to retrieve profile")
                
        else:
            print("❌ Login failed!")
            print("   Please check your credentials and try again.")
            
        return login_result
        
    except Exception as e:
        print(f"❌ Authentication test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🔐 Angel One Smart API Authentication Test")
    print("App: nagsmartapi")
    print("=" * 60)
    
    success = asyncio.run(test_angel_one_auth())
    
    if success:
        print("\n🎉 Angel One authentication is working!")
        print("   Your RSI Trading System is ready to trade.")
        print("\n💡 Next steps:")
        print("   1. Start the web application: python webapp.py")
        print("   2. Open browser: http://localhost:8000")
        print("   3. Begin trading with RSI signals")
    else:
        print("\n❌ Authentication failed.")
        print("   Please verify your credentials and try again.")
        print("\n🔧 Troubleshooting:")
        print("   1. Check Angel One login credentials")
        print("   2. Verify TOTP is working in your authenticator app")
        print("   3. Ensure API is enabled in Angel One portal")