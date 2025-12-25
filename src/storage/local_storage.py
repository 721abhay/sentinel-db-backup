"""
Local Storage Handler
"""

import shutil
from pathlib import Path
from utils.logger import get_logger

logger = get_logger()


class LocalStorage:
    """Handler for local filesystem storage"""
    
    def __init__(self, config):
        """
        Initialize local storage handler
        
        Args:
            config: Storage configuration dictionary
        """
        self.config = config
        self.local_path = Path(config.get('local_path', './backups'))
        
        # Create directory if it doesn't exist
        self.local_path.mkdir(parents=True, exist_ok=True)
    
    def upload(self, source_file, destination_name):
        """
        Upload file to local storage
        
        Args:
            source_file: Path to source file
            destination_name: Destination filename
        
        Returns:
            str: Path to uploaded file
        """
        try:
            destination = self.local_path / destination_name
            shutil.copy2(source_file, destination)
            
            logger.info(f"File saved to local storage: {destination}")
            return str(destination)
            
        except Exception as e:
            logger.error(f"Local storage upload failed: {str(e)}")
            raise
    
    def download(self, source_name, destination_file):
        """
        Download file from local storage
        
        Args:
            source_name: Source filename
            destination_file: Destination file path
        
        Returns:
            str: Path to downloaded file
        """
        try:
            source = self.local_path / source_name
            
            if not source.exists():
                raise FileNotFoundError(f"File not found: {source}")
            
            shutil.copy2(source, destination_file)
            
            logger.info(f"File downloaded from local storage: {destination_file}")
            return str(destination_file)
            
        except Exception as e:
            logger.error(f"Local storage download failed: {str(e)}")
            raise
    
    def list_files(self, limit=None):
        """
        List files in local storage
        
        Args:
            limit: Maximum number of files to return
        
        Returns:
            list: List of file information dictionaries
        """
        try:
            files = []
            
            for file_path in sorted(self.local_path.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
                if file_path.is_file():
                    stat = file_path.stat()
                    files.append({
                        'name': file_path.name,
                        'size': f"{stat.st_size / (1024 * 1024):.2f} MB",
                        'date': Path(file_path).stat().st_mtime,
                        'location': str(file_path)
                    })
                    
                    if limit and len(files) >= limit:
                        break
            
            return files
            
        except Exception as e:
            logger.error(f"Failed to list local files: {str(e)}")
            raise

    def delete(self, filename):
        """
        Delete file from local storage
        
        Args:
            filename: Name of file to delete
        """
        try:
            file_path = self.local_path / filename
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Deleted file from local storage: {filename}")
            else:
                logger.warning(f"File not found for deletion: {filename}")
        except Exception as e:
            logger.error(f"Failed to delete local file {filename}: {str(e)}")
            raise
