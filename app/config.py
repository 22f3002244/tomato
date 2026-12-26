import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///tomato.db")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-me-please-32-bytes-min")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "whsec_aiopen_r2_test")
RADIUS_KM = float(os.getenv("RADIUS_KM", 5))
