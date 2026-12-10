import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_NAME: str = os.getenv(
        "APP_NAME", "SciConf Uzbekistan 2026 — Konferensiyaga maqola qabul qilish tizimi"
    )
    APP_ENV: str = os.getenv("APP_ENV", "development")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./konferensiya.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-change-in-prod")
    ALLOWED_ORIGINS: list[str] = [
        o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()
    ]
    NOTIFICATION_MODE: str = os.getenv("NOTIFICATION_MODE", "monolith")
    NOTIFICATION_SERVICE_URL: str = os.getenv(
        "NOTIFICATION_SERVICE_URL", "http://localhost:8001/api/notify"
    )

    # Gmail SMTP (haqiqiy email yuborish uchun)
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "465"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASS: str = os.getenv("SMTP_PASS", "")
    SMTP_FROM_EMAIL: str = os.getenv("SMTP_FROM_EMAIL", "")
    SMTP_FROM_NAME: str = os.getenv("SMTP_FROM_NAME", "SciConf Uzbekistan 2026")

    # Standart Admin kirish ma'lumotlari
    ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "azizjon2005")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "2005_2007")
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@sciconf.uz")


settings = Settings()
