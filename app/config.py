import os


def _database_url() -> str:
    """Build the DB URL from env vars.

    Priority:
      1. DATABASE_URL (full URL)
      2. DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD  -> PostgreSQL
      3. fallback -> local SQLite file (good for quick dev / tests)
    """
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    host = os.getenv("DB_HOST")
    if host:
        user = os.getenv("DB_USER", "quizuser")
        pwd = os.getenv("DB_PASSWORD", "quizpass")
        name = os.getenv("DB_NAME", "quizdb")
        port = os.getenv("DB_PORT", "5432")
        return f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{name}"
    return "sqlite:///" + os.path.join(os.path.dirname(os.path.dirname(__file__)), "quiz.db")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
