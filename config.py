import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

class Config:
    """Configuration class for the AI Code Review Assistant"""
    
    # GitHub App Configuration
    GITHUB_APP_ID = os.environ.get('GITHUB_APP_ID')
    GITHUB_PRIVATE_KEY = os.environ.get('GITHUB_PRIVATE_KEY')
    GITHUB_WEBHOOK_SECRET = os.environ.get('GITHUB_WEBHOOK_SECRET')
    
    # Gemini API Configuration
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    
    # Flask Configuration
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.environ.get('DEBUG', 'False').lower() == 'true'
    PORT = int(os.environ.get('PORT', 5000))
    HOST = os.environ.get('HOST', '0.0.0.0')
    
    # API URLs
    GITHUB_API_BASE_URL = "https://api.github.com"
    
    # Validation
    @classmethod
    def validate_required_config(cls):
        """Validate that all required configuration is present"""
        required_vars = [
            ('GITHUB_APP_ID', cls.GITHUB_APP_ID),
            ('GITHUB_PRIVATE_KEY', cls.GITHUB_PRIVATE_KEY),
            ('GITHUB_WEBHOOK_SECRET', cls.GITHUB_WEBHOOK_SECRET),
            ('GEMINI_API_KEY', cls.GEMINI_API_KEY)
        ]
        
        missing_vars = [name for name, value in required_vars if not value]
        
        if missing_vars:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing_vars)}"
            )
        
        return True

# Create a singleton instance
config = Config()