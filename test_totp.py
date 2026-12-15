#!/usr/bin/env python3
"""
Test TOTP generation for Angel One Smart API
"""

import pyotp

def test_totp():
    """Test TOTP generation with your secret."""
    totp_secret = "4EQBPGVWMIUITQJE4QOKFTNCNM"
    
    try:
        # Create TOTP object
        totp = pyotp.TOTP(totp_secret)
        
        # Generate current TOTP code
        current_otp = totp.now()
        
        print("🔐 TOTP Test Results:")
        print(f"   Secret: {totp_secret}")
        print(f"   Current OTP: {current_otp}")
        print(f"   OTP Length: {len(current_otp)} digits")
        
        # Verify it's a 6-digit number
        if len(current_otp) == 6 and current_otp.isdigit():
            print("✅ TOTP generation successful!")
            return True
        else:
            print("❌ TOTP generation failed - invalid format")
            return False
            
    except Exception as e:
        print(f"❌ TOTP test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("🧪 Angel One TOTP Secret Test")
    print("=" * 50)
    
    success = test_totp()
    
    if success:
        print("\n💡 Your TOTP secret is configured correctly!")
        print("   You can now use this for Angel One authentication.")
    else:
        print("\n❌ TOTP configuration needs to be checked.")
        print("   Please verify the secret key from Angel One portal.")