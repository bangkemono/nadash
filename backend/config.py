import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgres://postgres:supersecretpassword@db:5432/postgres")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
DB_POOL_MIN = int(os.getenv("DB_POOL_MIN", "2"))
DB_POOL_MAX = int(os.getenv("DB_POOL_MAX", "16"))
WAF_BOOTSTRAP_KEY = os.getenv("WAF_BOOTSTRAP_KEY", "")
