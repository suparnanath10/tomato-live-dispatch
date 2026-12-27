import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./tomato_live.db"
)

EVAL_MODE = os.getenv("EVAL_MODE", "false").lower() == "true"

JWT_SECRET = os.getenv(
    "JWT_SECRET",
    "local-development-secret-change-before-deployment"
)

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

REDIS_URL = os.getenv("REDIS_URL")

PAYMENT_WEBHOOK_SECRET = os.getenv(
    "PAYMENT_WEBHOOK_SECRET",
    "whsec_aiopen_r2_test"
)