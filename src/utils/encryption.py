"""
Encryption utility for securing large backup files using streaming
"""

import os
import secrets
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
from pathlib import Path
from utils.logger import get_logger

logger = get_logger()


class BackupEncryptor:
    """Handles streaming encryption and decryption of large backup files focus on memory efficiency"""
    
    CHUNK_SIZE = 64 * 1024  # 64KB chunks
    
    @staticmethod
    def generate_key():
        """Generate a 32-byte key for AES-256 (64 hex characters)"""
        return secrets.token_hex(32)
    
    def __init__(self, key=None):
        """
        Initialize encryptor
        
        Args:
            key: 32-byte key hex string or plain string
        """
        if not key:
            key = os.getenv('BACKUP_ENCRYPTION_KEY')
            
        if not key:
            self.key = None
        else:
            try:
                # Handle hex string (64 chars) or raw string
                if len(key) == 64:
                    self.key = bytes.fromhex(key)
                else:
                    self.key = key.encode()[:32].ljust(32, b'\0')
            except:
                self.key = key.encode()[:32].ljust(32, b'\0')
    
    def encrypt_file(self, file_path):
        """
        Encrypt a file using AES-256-CBC with streaming
        
        Args:
            file_path: Path to file to encrypt
        
        Returns:
            Path: Path to encrypted file
        """
        if not self.key:
            return Path(file_path)
            
        try:
            logger.info(f"Encrypting backup file (streaming): {file_path}")
            
            iv = os.urandom(16)
            cipher = Cipher(algorithms.AES(self.key), modes.CBC(iv), backend=default_backend())
            encryptor = cipher.encryptor()
            padder = padding.PKCS7(128).padder()
            
            encrypted_path = Path(str(file_path) + '.enc')
            
            with open(file_path, 'rb') as f_in:
                with open(encrypted_path, 'wb') as f_out:
                    # Write IV at the beginning
                    f_out.write(iv)
                    
                    while True:
                        chunk = f_in.read(self.CHUNK_SIZE)
                        if not chunk:
                            break
                        
                        # Apply padding and encrypt
                        f_out.write(encryptor.update(padder.update(chunk)))
                    
                    # Finalize padding and encryption
                    f_out.write(encryptor.update(padder.finalize()))
                    f_out.write(encryptor.finalize())
            
            return encrypted_path
            
        except Exception as e:
            logger.error(f"Streaming encryption failed: {str(e)}")
            if 'encrypted_path' in locals() and encrypted_path.exists():
                encrypted_path.unlink()
            raise
    
    def decrypt_file(self, encrypted_file_path):
        """
        Decrypt a file using AES-256-CBC with streaming
        
        Args:
            encrypted_file_path: Path to encrypted file
        
        Returns:
            Path: Path to decrypted file
        """
        if not self.key:
            return Path(encrypted_file_path)
            
        try:
            logger.info(f"Decrypting backup file (streaming): {encrypted_file_path}")
            
            with open(encrypted_file_path, 'rb') as f_in:
                # Read IV from the beginning
                iv = f_in.read(16)
                
                cipher = Cipher(algorithms.AES(self.key), modes.CBC(iv), backend=default_backend())
                decryptor = cipher.decryptor()
                unpadder = padding.PKCS7(128).unpadder()
                
                file_path_str = str(encrypted_file_path)
                if file_path_str.endswith('.enc'):
                    decrypted_path = Path(file_path_str[:-4])
                else:
                    decrypted_path = Path(file_path_str + '.dec')
                
                with open(decrypted_path, 'wb') as f_out:
                    while True:
                        chunk = f_in.read(self.CHUNK_SIZE)
                        if not chunk:
                            break
                        
                        # Decrypt and remove padding
                        f_out.write(unpadder.update(decryptor.update(chunk)))
                    
                    # Finalize decryption and padding removal
                    f_out.write(unpadder.update(decryptor.finalize()))
                    f_out.write(unpadder.finalize())
            
            return decrypted_path
            
        except Exception as e:
            logger.error(f"Streaming decryption failed: {str(e)}")
            if 'decrypted_path' in locals() and decrypted_path.exists():
                decrypted_path.unlink()
            raise
