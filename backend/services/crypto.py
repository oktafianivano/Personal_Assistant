import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv

load_dotenv()

# Get or derive a 32-byte key from environment
SECRET_KEY = os.getenv("VAULT_ENCRYPTION_KEY", "default-insecure-key-change-me-32b")

def get_aesgcm_key() -> bytes:
    # Ensure key is exactly 32 bytes for AES-256
    key_bytes = SECRET_KEY.encode('utf-8')
    if len(key_bytes) < 32:
        key_bytes = key_bytes.ljust(32, b'0')
    elif len(key_bytes) > 32:
        key_bytes = key_bytes[:32]
    return key_bytes

def encrypt_password(plain_password: str) -> str:
    if not plain_password:
        return ""
    aesgcm = AESGCM(get_aesgcm_key())
    nonce = os.urandom(12)  # 12 bytes nonce for GCM
    ciphertext = aesgcm.encrypt(nonce, plain_password.encode('utf-8'), None)
    # Combine nonce + ciphertext and encode as base64 string
    encrypted_blob = nonce + ciphertext
    return base64.b64encode(encrypted_blob).decode('utf-8')

def decrypt_password(encrypted_str: str) -> str:
    if not encrypted_str:
        return ""
    try:
        aesgcm = AESGCM(get_aesgcm_key())
        encrypted_blob = base64.b64decode(encrypted_str.encode('utf-8'))
        nonce = encrypted_blob[:12]
        ciphertext = encrypted_blob[12:]
        decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, None)
        return decrypted_bytes.decode('utf-8')
    except Exception as e:
        print(f"Decryption error: {e}")
        return "[Decryption Failed]"
