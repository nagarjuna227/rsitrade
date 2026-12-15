"""
Angel One Smart API Authentication Module

This module handles secure authentication with Angel One Smart API using TOTP
for two-factor authentication as described in the research paper.

Key features:
- TOTP-based 2FA authentication
- Secure credential management
- Session token management
- API rate limiting compliance
"""

import os
import time
import hashlib
import logging
from typing import Dict, Optional, Any
from datetime import datetime, timedelta

import pyotp
import requests
from cryptography.fernet import Fernet

from ..utils.config_manager import ConfigManager
from ..utils.logger import get_logger


class AngelOneAuth:
    """
    Handles authentication with Angel One Smart API.
    
    Implements secure TOTP-based authentication as specified in the paper:
    - Generates Time-based One-Time Password (TOTP)
    - Manages API credentials securely
    - Handles session token lifecycle
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize authentication handler."""
        self.logger = get_logger(__name__)
        self.config = ConfigManager(config_path)
        
        # API configuration
        self.base_url = self.config.get('angel_one.base_url')
        self.login_url = self.config.get('angel_one.login_url')
        self.profile_url = self.config.get('angel_one.profile_url')
        
        # Rate limiting
        self.max_requests_per_second = self.config.get('angel_one.max_requests_per_second', 10)
        self.last_request_time = 0
        
        # Session management
        self.session_token = None
        self.refresh_token = None
        self.session_expiry = None
        self.client_session = requests.Session()
        
        # Security
        self._encryption_key = None
        
    def _rate_limit(self) -> None:
        """Enforce API rate limiting."""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        min_interval = 1.0 / self.max_requests_per_second
        
        if time_since_last_request < min_interval:
            sleep_time = min_interval - time_since_last_request
            time.sleep(sleep_time)
            
        self.last_request_time = time.time()
    
    def _get_encryption_key(self) -> bytes:
        """Get or generate encryption key for secure credential storage."""
        if self._encryption_key is None:
            key_file = os.path.join(os.path.dirname(__file__), '../../config/.encryption_key')
            
            if os.path.exists(key_file):
                with open(key_file, 'rb') as f:
                    self._encryption_key = f.read()
            else:
                self._encryption_key = Fernet.generate_key()
                os.makedirs(os.path.dirname(key_file), exist_ok=True)
                with open(key_file, 'wb') as f:
                    f.write(self._encryption_key)
                    
        return self._encryption_key
    
    def _encrypt_credentials(self, credentials: Dict[str, str]) -> str:
        """Encrypt sensitive credentials."""
        key = self._get_encryption_key()
        fernet = Fernet(key)
        
        credential_string = '|'.join([f"{k}:{v}" for k, v in credentials.items()])
        encrypted_data = fernet.encrypt(credential_string.encode())
        
        return encrypted_data.decode()
    
    def _decrypt_credentials(self, encrypted_data: str) -> Dict[str, str]:
        """Decrypt stored credentials."""
        key = self._get_encryption_key()
        fernet = Fernet(key)
        
        decrypted_data = fernet.decrypt(encrypted_data.encode()).decode()
        
        credentials = {}
        for item in decrypted_data.split('|'):
            k, v = item.split(':', 1)
            credentials[k] = v
            
        return credentials
    
    def generate_totp(self, secret: str) -> str:
        """
        Generate Time-based One-Time Password (TOTP) for 2FA.
        
        Args:
            secret: TOTP secret key from Angel One
            
        Returns:
            6-digit TOTP code
        """
        try:
            totp = pyotp.TOTP(secret)
            totp_code = totp.now()
            
            self.logger.debug(f"Generated TOTP code: {totp_code}")
            return totp_code
            
        except Exception as e:
            self.logger.error(f"Error generating TOTP: {str(e)}")
            raise
    
    def authenticate(self) -> Dict[str, Any]:
        """
        Authenticate with Angel One Smart API using TOTP.
        
        Returns:
            Authentication response with session tokens
            
        Raises:
            Exception: If authentication fails
        """
        try:
            # Get credentials from config
            api_key = self.config.get('angel_one.api_key')
            secret_key = self.config.get('angel_one.secret_key')
            client_code = self.config.get('angel_one.client_code')
            password = self.config.get('angel_one.password')
            totp_secret = self.config.get('angel_one.totp_secret')
            
            if not all([api_key, secret_key, client_code, password, totp_secret]):
                raise ValueError("Missing required Angel One API credentials")
            
            # Generate TOTP
            totp_code = self.generate_totp(totp_secret)
            
            # Prepare login payload
            login_payload = {
                "clientcode": client_code,
                "password": password,
                "totp": totp_code
            }
            
            # Prepare headers
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-UserType": "USER",
                "X-SourceID": "WEB",
                "X-ClientLocalIP": "192.168.1.1",  # Replace with actual IP
                "X-ClientPublicIP": "192.168.1.1",  # Replace with actual IP
                "X-MACAddress": self._get_mac_address(),
                "X-PrivateKey": api_key,
                "X-SecretKey": secret_key
            }
            
            # Rate limiting
            self._rate_limit()
            
            # Make authentication request
            login_url = f"{self.base_url}{self.login_url}"
            self.logger.info(f"Authenticating with Angel One API at {login_url}")
            
            response = self.client_session.post(
                login_url,
                json=login_payload,
                headers=headers,
                timeout=30
            )
            
            response.raise_for_status()
            auth_data = response.json()
            
            # Check if authentication was successful
            if auth_data.get('status') and auth_data['data']:
                self.session_token = auth_data['data'].get('jwtToken')
                self.refresh_token = auth_data['data'].get('refreshToken')
                
                # Calculate session expiry (typically 24 hours)
                self.session_expiry = datetime.now() + timedelta(hours=23)
                
                self.logger.info("Successfully authenticated with Angel One API")
                
                # Store encrypted session data
                self._store_session_data(auth_data['data'])
                
                return auth_data
            else:
                error_msg = auth_data.get('message', 'Authentication failed')
                raise Exception(f"Angel One authentication failed: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network error during authentication: {str(e)}")
            raise
        except Exception as e:
            self.logger.error(f"Authentication error: {str(e)}")
            raise
    
    def _get_mac_address(self) -> str:
        """Get MAC address for API request headers."""
        import uuid
        mac = ':'.join(['{:02x}'.format((uuid.getnode() >> elements) & 0xff) 
                       for elements in range(0, 2*6, 2)][::-1])
        return mac
    
    def _store_session_data(self, session_data: Dict[str, Any]) -> None:
        """Securely store session data."""
        try:
            session_file = os.path.join(
                os.path.dirname(__file__), 
                '../../config/.session_data'
            )
            
            # Encrypt sensitive session data
            encrypted_data = self._encrypt_credentials({
                'session_token': session_data.get('jwtToken', ''),
                'refresh_token': session_data.get('refreshToken', ''),
                'expiry': self.session_expiry.isoformat() if self.session_expiry else ''
            })
            
            os.makedirs(os.path.dirname(session_file), exist_ok=True)
            with open(session_file, 'w') as f:
                f.write(encrypted_data)
                
        except Exception as e:
            self.logger.warning(f"Could not store session data: {str(e)}")
    
    def load_session_data(self) -> bool:
        """
        Load stored session data if available and valid.
        
        Returns:
            True if valid session data was loaded, False otherwise
        """
        try:
            session_file = os.path.join(
                os.path.dirname(__file__), 
                '../../config/.session_data'
            )
            
            if not os.path.exists(session_file):
                return False
            
            with open(session_file, 'r') as f:
                encrypted_data = f.read()
            
            # Decrypt session data
            session_data = self._decrypt_credentials(encrypted_data)
            
            # Check if session is still valid
            if session_data.get('expiry'):
                expiry_time = datetime.fromisoformat(session_data['expiry'])
                if datetime.now() >= expiry_time:
                    self.logger.info("Stored session has expired")
                    return False
            
            # Load session tokens
            self.session_token = session_data.get('session_token')
            self.refresh_token = session_data.get('refresh_token')
            self.session_expiry = datetime.fromisoformat(session_data['expiry'])
            
            if self.session_token:
                self.logger.info("Loaded valid session data")
                return True
            
        except Exception as e:
            self.logger.warning(f"Could not load session data: {str(e)}")
        
        return False
    
    def is_authenticated(self) -> bool:
        """
        Check if current session is valid.
        
        Returns:
            True if authenticated with valid session, False otherwise
        """
        if not self.session_token:
            return False
        
        if self.session_expiry and datetime.now() >= self.session_expiry:
            self.logger.info("Session has expired")
            return False
        
        return True
    
    def get_headers(self) -> Dict[str, str]:
        """
        Get authenticated request headers.
        
        Returns:
            Headers with authentication token
            
        Raises:
            Exception: If not authenticated
        """
        if not self.is_authenticated():
            raise Exception("Not authenticated. Please call authenticate() first.")
        
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {self.session_token}",
            "X-UserType": "USER",
            "X-SourceID": "WEB"
        }
    
    def refresh_session(self) -> bool:
        """
        Refresh the authentication session.
        
        Returns:
            True if session refreshed successfully, False otherwise
        """
        try:
            if not self.refresh_token:
                self.logger.warning("No refresh token available")
                return False
            
            # Implement refresh token logic here
            # This depends on Angel One's specific refresh mechanism
            self.logger.info("Session refresh not implemented yet")
            return False
            
        except Exception as e:
            self.logger.error(f"Error refreshing session: {str(e)}")
            return False
    
    def logout(self) -> None:
        """Logout and clear session data."""
        try:
            # Clear session tokens
            self.session_token = None
            self.refresh_token = None
            self.session_expiry = None
            
            # Remove stored session file
            session_file = os.path.join(
                os.path.dirname(__file__), 
                '../../config/.session_data'
            )
            
            if os.path.exists(session_file):
                os.remove(session_file)
            
            self.logger.info("Successfully logged out")
            
        except Exception as e:
            self.logger.error(f"Error during logout: {str(e)}")
    
    def get_profile(self) -> Dict[str, Any]:
        """
        Get user profile information.
        
        Returns:
            User profile data
        """
        if not self.is_authenticated():
            raise Exception("Not authenticated")
        
        try:
            self._rate_limit()
            
            profile_url = f"{self.base_url}{self.profile_url}"
            headers = self.get_headers()
            
            response = self.client_session.get(
                profile_url,
                headers=headers,
                timeout=30
            )
            
            response.raise_for_status()
            profile_data = response.json()
            
            if profile_data.get('status'):
                return profile_data['data']
            else:
                raise Exception(f"Failed to get profile: {profile_data.get('message')}")
                
        except Exception as e:
            self.logger.error(f"Error getting profile: {str(e)}")
            raise