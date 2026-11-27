import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")

    SQLALCHEMY_DATABASE_URI = "sqlite:///task_management.db"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
