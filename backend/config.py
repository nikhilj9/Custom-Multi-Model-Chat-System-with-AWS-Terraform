# Configuration settings for the application
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # AWS configuration
    def get_aws_region(self) -> str:
        return os.getenv('AWS_REGION', 'us-east-1')
    
    def get_aws_credentials(self) -> dict:
        return {
            'access_key': os.getenv('AWS_ACCESS_KEY', ''),
            'secret_key': os.getenv('AWS_SECRET_KEY', '')
        }
    
    # Storage configuration
    def get_storage_path(self) -> str:
        return os.getenv('STORAGE_PATH', './storage')
    
    # API configuration
    def get_api_host(self) -> str:
        return os.getenv('API_HOST', 'localhost')
    
    def get_api_port(self) -> int:
        return int(os.getenv('API_PORT', '8000'))
    
config = Config()