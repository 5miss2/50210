import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'jewelry-inventory-secret-key-2024'
    
    DB_TYPE = os.environ.get('DB_TYPE') or 'sqlite'
    
    if DB_TYPE == 'mysql':
        SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
            'mysql+pymysql://root:password@localhost/jewelry_inventory'
    else:
        SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
            'sqlite:///' + os.path.join(basedir, 'jewelry_inventory.db')
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = True
    
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    GOLD_PRICE_UPDATE_INTERVAL = 3600
    GOLD_PRICE_API_URL = os.environ.get('GOLD_PRICE_API') or \
        'https://api.example.com/gold-price'
    
    ITEM_CODE_PREFIX = 'JWL'
    ITEM_CODE_LENGTH = 8
    
    UPLOAD_FOLDER = 'static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

class DevelopmentConfig(Config):
    DEBUG = True
    
class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_ECHO = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
