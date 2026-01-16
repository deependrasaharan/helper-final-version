"""
Application Configuration Module
Contains all configuration settings for the HR Plagiarism Checker application.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Base configuration class."""
    
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'hr-plagiarism-checker-secret-key-2024')
    
    # OpenAI settings
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o')  # Using gpt-4o for better analysis
    
    # AssemblyAI settings
    ASSEMBLYAI_API_KEY = os.getenv('ASSEMBLYAI_API_KEY')
    
    # Supabase settings
    SUPABASE_URL = os.getenv('SUPABASE_URL')
    SUPABASE_KEY = os.getenv('SUPABASE_KEY')
    
    # File upload settings
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max file size (for audio/video)
    ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
    ALLOWED_AUDIO_EXTENSIONS = {'mp4', 'mp3', 'wav', 'm4a', 'webm', 'ogg', 'flac'}
    MAX_FILES = 10
    MIN_FILES = 2
    
    # Plagiarism detection settings
    PLAGIARISM_WEIGHTS = {
        'phone': 0.35,      # Phone number match is critical
        'email': 0.35,      # Email match is critical
        'hr_name': 0.30,    # HR name match is important
    }
    
    # Threshold for flagging plagiarism (0-1 scale)
    PLAGIARISM_THRESHOLD = 0.5


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing configuration."""
    DEBUG = True
    TESTING = True


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config():
    """Get the current configuration based on environment."""
    env = os.getenv('FLASK_ENV', 'development')
    return config.get(env, config['default'])
