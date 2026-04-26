import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "change-me-in-production")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URI", "sqlite:///loyalchain.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    IROHA_HOST = os.getenv("IROHA_HOST", "localhost")
    IROHA_PORT = os.getenv("IROHA_PORT", "50051")
    ADMIN_ACCOUNT_ID = os.getenv("ADMIN_ACCOUNT_ID", "admin@test")
    ADMIN_PRIVATE_KEY = os.getenv("ADMIN_PRIVATE_KEY")

    DOMAIN_ID = "test"
    ASSET_ID = "points#test"

    # Tier thresholds
    TIER_BRONZE = 0
    TIER_SILVER = 1000
    TIER_GOLD = 5000
    TIER_PLATINUM = 10000


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
