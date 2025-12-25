"""
Azure Blob Storage Handler
"""

import os
from azure.storage.blob import BlobServiceClient
from pathlib import Path
from utils.logger import get_logger

logger = get_logger()


class AzureStorage:
    """Handler for Azure Blob Storage"""
    
    def __init__(self, config):
        """
        Initialize Azure storage handler
        
        Args:
            config: Storage configuration dictionary
        """
        self.config = config
        self.container_name = config.get('azure_container') or os.getenv('AZURE_CONTAINER')
        
        if not self.container_name:
            raise ValueError("Azure container name is required")
        
        # Initialize Azure client
        connection_string = os.getenv('AZURE_STORAGE_CONNECTION_STRING')
        if not connection_string:
            raise ValueError("Azure storage connection string is required")
        
        self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        self.container_client = self.blob_service_client.get_container_client(self.container_name)
        
        # Create container if it doesn't exist
        try:
            self.container_client.create_container()
        except Exception:
            pass  # Container already exists
    
    def upload(self, source_file, destination_name):
        """
        Upload file to Azure Blob Storage
        
        Args:
            source_file: Path to source file
            destination_name: Destination blob name
        
        Returns:
            str: Azure URI of uploaded file
        """
        try:
            blob_client = self.container_client.get_blob_client(destination_name)
            
            with open(source_file, 'rb') as data:
                blob_client.upload_blob(data, overwrite=True)
            
            azure_uri = f"https://{self.blob_service_client.account_name}.blob.core.windows.net/{self.container_name}/{destination_name}"
            logger.info(f"File uploaded to Azure: {azure_uri}")
            return azure_uri
            
        except Exception as e:
            logger.error(f"Azure upload failed: {str(e)}")
            raise
    
    def download(self, source_name, destination_file):
        """
        Download file from Azure Blob Storage
        
        Args:
            source_name: Source blob name
            destination_file: Destination file path
        
        Returns:
            str: Path to downloaded file
        """
        try:
            blob_client = self.container_client.get_blob_client(source_name)
            
            with open(destination_file, 'wb') as download_file:
                download_file.write(blob_client.download_blob().readall())
            
            logger.info(f"File downloaded from Azure: {destination_file}")
            return destination_file
            
        except Exception as e:
            logger.error(f"Azure download failed: {str(e)}")
            raise
    
    def list_files(self, limit=None):
        """
        List files in Azure container
        
        Args:
            limit: Maximum number of files to return
        
        Returns:
            list: List of file information dictionaries
        """
        try:
            blobs = list(self.container_client.list_blobs())
            
            # Sort by last modified (descending)
            blobs.sort(key=lambda b: b.last_modified, reverse=True)
            
            files = []
            for blob in blobs:
                files.append({
                    'name': blob.name,
                    'size': f"{blob.size / (1024 * 1024):.2f} MB",
                    'date': blob.last_modified.isoformat(),
                    'location': f"https://{self.blob_service_client.account_name}.blob.core.windows.net/{self.container_name}/{blob.name}"
                })
                
                if limit and len(files) >= limit:
                    break
            
            return files
            
        except Exception as e:
            logger.error(f"Failed to list Azure files: {str(e)}")
            raise

    def delete(self, filename):
        """
        Delete file from Azure
        
        Args:
            filename: Name of file to delete
        """
        try:
            blob_client = self.container_client.get_blob_client(filename)
            blob_client.delete_blob()
            logger.info(f"Deleted file from Azure: {filename}")
        except Exception as e:
            logger.error(f"Failed to delete Azure file {filename}: {str(e)}")
            raise
