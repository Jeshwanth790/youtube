import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'yt-clone-super-secret-key-2024')
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'database.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    THUMBNAIL_FOLDER = os.path.join(BASE_DIR, 'static', 'thumbnails')
    ALLOWED_EXTENSIONS = {'mp4', 'webm', 'ogg', 'mov'}
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500 MB
    WTF_CSRF_ENABLED = True
    VIDEOS_PER_PAGE = 12
