"""
Google Cloud Storage Handler
"""

import os
from google.cloud import storage
from pathlib import Path
from utils.logger import get_logger

logger = get_logger()


class GCSStorage:
    """Handler for Google Cloud Storage"""
    
    def __init__(self, config):
        """
        Initialize GCS storage handler
        
        Args:
            config: Storage configuration dictionary
        """
        self.config = config
        self.bucket_name = config.get('gcs_bucket') or os.getenv('GCS_BUCKET')
        
        if not self.bucket_name:
            raise ValueError("GCS bucket name is required")
        
        # Initialize GCS client
        credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
        if credentials_path:
            self.client = storage.Client.from_service_account_json(credentials_path)
        else:
            self.client = storage.Client()
        
        self.bucket = self.client.bucket(self.bucket_name)
    
    def upload(self, source_file, destination_name):
        """
        Upload file to GCS
        
        Args:
            source_file: Path to source file
            destination_name: Destination blob name
        
        Returns:
            str: GCS URI of uploaded file
        """
        try:
            blob = self.bucket.blob(destination_name)
            blob.upload_from_filename(source_file)
            
            gcs_uri = f"gs://{self.bucket_name}/{destination_name}"
            logger.info(f"File uploaded to GCS: {gcs_uri}")
            return gcs_uri
            
        except Exception as e:
            logger.error(f"GCS upload failed: {str(e)}")
            raise
    
    def download(self, source_name, destination_file):
        """
        Download file from GCS
        
        Args:
            source_name: Source blob name
            destination_file: Destination file path
        
        Returns:
            str: Path to downloaded file
        """
        try:
            blob = self.bucket.blob(source_name)
            blob.download_to_filename(destination_file)
            
            logger.info(f"File downloaded from GCS: {destination_file}")
            return destination_file
            
        except Exception as e:
            logger.error(f"GCS download failed: {str(e)}")
            raise
    
    def list_files(self, limit=None):
        """
        List files in GCS bucket
        
        Args:
            limit: Maximum number of files to return
        
        Returns:
            list: List of file information dictionaries
        """
        try:
            blobs = list(self.bucket.list_blobs(max_results=limit))
            
            # Sort by time updated (descending)
            blobs.sort(key=lambda b: b.time_created, reverse=True)
            
            files = []
            for blob in blobs:
                files.append({
                    'name': blob.name,
                    'size': f"{blob.size / (1024 * 1024):.2f} MB",
                    'date': blob.time_created.isoformat(),
                    'location': f"gs://{self.bucket_name}/{blob.name}"
                })
                
                if limit and len(files) >= limit:
                    break
            
            return files
            
        except Exception as e:
            logger.error(f"Failed to list GCS files: {str(e)}")
            raise

    def delete(self, filename):
        """
        Delete file from GCS
        
        Args:
            filename: Name of file to delete
        """
        try:
            blob = self.bucket.blob(filename)
            blob.delete()
            logger.info(f"Deleted file from GCS: {filename}")
        except Exception as e:
            logger.error(f"Failed to delete GCS file {filename}: {str(e)}")
            raise
