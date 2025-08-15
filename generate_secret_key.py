#!/usr/bin/env python3
"""
Generate a secure secret key for Flask applications.
Run this script to generate a new secret key.
"""

import secrets
import string

def generate_secret_key(length=64):
    """Generate a cryptographically secure secret key."""
    # Use a combination of letters, digits, and some special characters
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*(-_=+)"
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def generate_hex_key(length=32):
    """Generate a hex-based secret key."""
    return secrets.token_hex(length)

if __name__ == "__main__":
    print("🔐 Flask Secret Key Generator")
    print("=" * 50)
    
    # Generate different types of keys
    hex_key = generate_hex_key(32)  # 64 character hex string
    random_key = generate_secret_key(64)  # 64 character mixed string
    
    print(f"Hex Key (64 chars):     {hex_key}")
    print(f"Random Key (64 chars):  {random_key}")
    print()
    print("💡 Usage:")
    print("1. Copy one of the keys above")
    print("2. Add it to your .env file: SECRET_KEY=your_key_here")
    print("3. Or set as environment variable: export SECRET_KEY=your_key_here")
    print()
    print("⚠️  Keep this key secure and never commit it to version control!")