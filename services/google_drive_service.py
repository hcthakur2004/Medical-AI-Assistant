"""
Google Drive Service
Handles authentication and file operations with Google Drive
"""

import os
import io
from typing import List, Dict, Optional
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from loguru import logger
import tempfile


class GoogleDriveService:
    """
    Service for interacting with Google Drive API
    Downloads and manages documents from a shared Google Drive folder
    """
    
    def __init__(self, credentials_path: Optional[str] = None, folder_id: Optional[str] = None):
        """
        Initialize Google Drive service
        
        Args:
            credentials_path: Path to service account credentials JSON
            folder_id: Google Drive folder ID to access
        """
        self.credentials_path = credentials_path or os.getenv("GOOGLE_DRIVE_CREDENTIALS_PATH")
        self.folder_id = folder_id or os.getenv("GOOGLE_DRIVE_FOLDER_ID")
        self.service = None
        self.cache_dir = "data/drive_cache"
        
        # Create cache directory
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Initialize service if credentials are available
        if self.credentials_path and os.path.exists(self.credentials_path):
            self._initialize_service()
        else:
            logger.warning("Google Drive credentials not found. Drive integration disabled.")
    
    def _initialize_service(self):
        """Initialize Google Drive API service with credentials"""
        try:
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/drive.readonly']
            )
            self.service = build('drive', 'v3', credentials=credentials)
            logger.info("Google Drive service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Google Drive service: {str(e)}")
            self.service = None
    
    def is_enabled(self) -> bool:
        """Check if Google Drive integration is enabled"""
        return self.service is not None
    
    def list_files(self, folder_id: Optional[str] = None) -> List[Dict]:
        """
        List all files in the specified Google Drive folder
        
        Args:
            folder_id: Folder ID to list files from (uses default if not provided)
            
        Returns:
            List of file metadata dictionaries
        """
        if not self.is_enabled():
            logger.warning("Google Drive service not enabled")
            return []
        
        folder_id = folder_id or self.folder_id
        if not folder_id:
            logger.error("No folder ID provided")
            return []
        
        try:
            # Query for files in the folder
            query = f"'{folder_id}' in parents and trashed=false"
            all_files = []
            page_token = None
            
            # Fetch all pages
            while True:
                results = self.service.files().list(
                    q=query,
                    fields="nextPageToken, files(id, name, mimeType, webViewLink, size, modifiedTime)",
                    pageSize=100,
                    pageToken=page_token
                ).execute()
                
                files = results.get('files', [])
                all_files.extend(files)
                
                page_token = results.get('nextPageToken')
                if not page_token:
                    break  # No more pages
            
            logger.info(f"Found {len(all_files)} files in Google Drive folder")
            return all_files
            
        except Exception as e:
            logger.error(f"Error listing Google Drive files: {str(e)}")
            return []
    
    def download_file(self, file_id: str, file_name: str) -> Optional[str]:
        """
        Download a file from Google Drive to local cache
        
        Args:
            file_id: Google Drive file ID
            file_name: Name of the file
            
        Returns:
            Local file path if successful, None otherwise
        """
        if not self.is_enabled():
            logger.warning("Google Drive service not enabled")
            return None
        
        try:
            # Check if file already cached
            cache_path = os.path.join(self.cache_dir, f"{file_id}_{file_name}")
            if os.path.exists(cache_path):
                logger.info(f"Using cached file: {file_name}")
                return cache_path
            
            # Download file
            request = self.service.files().get_media(fileId=file_id)
            file_handle = io.BytesIO()
            downloader = MediaIoBaseDownload(file_handle, request)
            
            done = False
            while not done:
                status, done = downloader.next_chunk()
                if status:
                    logger.info(f"Download progress: {int(status.progress() * 100)}%")
            
            # Save to cache
            with open(cache_path, 'wb') as f:
                f.write(file_handle.getvalue())
            
            logger.info(f"Downloaded file: {file_name} to {cache_path}")
            return cache_path
            
        except Exception as e:
            logger.error(f"Error downloading file {file_name}: {str(e)}")
            return None
    
    def download_all_files(self, folder_id: Optional[str] = None) -> List[Dict]:
        """
        Download all files from the Google Drive folder
        
        Args:
            folder_id: Folder ID to download from (uses default if not provided)
            
        Returns:
            List of dictionaries with file info and local paths
        """
        if not self.is_enabled():
            logger.warning("Google Drive service not enabled")
            return []
        
        files = self.list_files(folder_id)
        downloaded_files = []
        
        for file in files:
            # Only download supported file types
            supported_types = [
                'application/pdf',
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'image/png',
                'image/jpeg'
            ]
            
            if file['mimeType'] in supported_types:
                local_path = self.download_file(file['id'], file['name'])
                if local_path:
                    downloaded_files.append({
                        'id': file['id'],
                        'name': file['name'],
                        'local_path': local_path,
                        'drive_link': file['webViewLink'],
                        'mime_type': file['mimeType'],
                        'source': 'google_drive'
                    })
            else:
                logger.info(f"Skipping unsupported file type: {file['name']} ({file['mimeType']})")
        
        logger.info(f"Downloaded {len(downloaded_files)} files from Google Drive")
        return downloaded_files
    
    def get_file_link(self, file_id: str) -> Optional[str]:
        """
        Get the web view link for a Google Drive file
        
        Args:
            file_id: Google Drive file ID
            
        Returns:
            Web view link or None
        """
        if not self.is_enabled():
            return None
        
        try:
            file = self.service.files().get(
                fileId=file_id,
                fields='webViewLink'
            ).execute()
            return file.get('webViewLink')
        except Exception as e:
            logger.error(f"Error getting file link: {str(e)}")
            return None
    
    def clear_cache(self):
        """Clear the local cache of downloaded Drive files"""
        try:
            import shutil
            if os.path.exists(self.cache_dir):
                shutil.rmtree(self.cache_dir)
                os.makedirs(self.cache_dir, exist_ok=True)
                logger.info("Google Drive cache cleared")
        except Exception as e:
            logger.error(f"Error clearing cache: {str(e)}")
