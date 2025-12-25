"""
AWS S3 Storage Handler
"""

import os
import boto3
from botocore.exceptions import ClientError
from pathlib import Path
from utils.logger import get_logger

logger = get_logger()


class S3Storage:
    """Handler for AWS S3 storage"""
    
    def __init__(self, config):
        """
        Initialize S3 storage handler
        
        Args:
            config: Storage configuration dictionary
        """
        self.config = config
        self.bucket_name = config.get('s3_bucket') or os.getenv('S3_BUCKET')
        self.region = config.get('s3_region') or os.getenv('AWS_REGION', 'us-east-1')
        
        if not self.bucket_name:
            raise ValueError("S3 bucket name is required")
        
        # Initialize S3 client
        self.s3_client = boto3.client(
            's3',
            region_name=self.region,
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
    
    def upload(self, source_file, destination_name):
        """
        Upload file to S3
        
        Args:
            source_file: Path to source file
            destination_name: Destination object key
        
        Returns:
            str: S3 URI of uploaded file
        """
        try:
            # Upload file
            self.s3_client.upload_file(
                source_file,
                self.bucket_name,
                destination_name,
                ExtraArgs={'ServerSideEncryption': 'AES256'}
            )
            
            s3_uri = f"s3://{self.bucket_name}/{destination_name}"
            logger.info(f"File uploaded to S3: {s3_uri}")
            return s3_uri
            
        except ClientError as e:
            logger.error(f"S3 upload failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"S3 upload failed: {str(e)}")
            raise
    
    def download(self, source_name, destination_file):
        """
        Download file from S3
        
        Args:
            source_name: Source object key
            destination_file: Destination file path
        
        Returns:
            str: Path to downloaded file
        """
        try:
            self.s3_client.download_file(
                self.bucket_name,
                source_name,
                destination_file
            )
            
            logger.info(f"File downloaded from S3: {destination_file}")
            return destination_file
            
        except ClientError as e:
            logger.error(f"S3 download failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"S3 download failed: {str(e)}")
            raise
    
    def list_files(self, limit=None):
        """
        List files in S3 bucket
        
        Args:
            limit: Maximum number of files to return
        
        Returns:
            list: List of file information dictionaries
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                MaxKeys=limit or 1000
            )
            
            files = []
            
            if 'Contents' in response:
                for obj in sorted(response['Contents'], key=lambda x: x['LastModified'], reverse=True):
                    files.append({
                        'name': obj['Key'],
                        'size': f"{obj['Size'] / (1024 * 1024):.2f} MB",
                        'date': obj['LastModified'].isoformat(),
                        'location': f"s3://{self.bucket_name}/{obj['Key']}"
                    })
                    
                    if limit and len(files) >= limit:
                        break
            
            return files
            
        except ClientError as e:
            logger.error(f"Failed to list S3 files: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Failed to list S3 files: {str(e)}")
            raise

    def delete(self, filename):
        """
        Delete file from S3
        
        Args:
            filename: Name of file to delete
        """
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=filename
            )
            logger.info(f"Deleted file from S3: {filename}")
        except Exception as e:
            logger.error(f"Failed to delete S3 file {filename}: {str(e)}")
            raise
