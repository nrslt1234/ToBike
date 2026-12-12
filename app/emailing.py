"""Отправка писем.

Это инфраструктура, а не зависимость FastAPI: здесь нет Request и Depends,
только работа с SMTP. Роутеры просто вызывают функцию.
"""

import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()


def send_verification_code(receiver_email: str, code: str) -> bool:
    """Отправляет код подтверждения. Возвращает True, если письмо ушло."""
    host = os.getenv("SMTP_HOST", "smtp.mail.ru")
    sender = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD") or os.getenv("EMAILPASSWORD")

    if not sender or not password:
        print("❌ SMTP не настроен: добавь SMTP_USER и SMTP_PASSWORD в .env")
        return False

    message = EmailMessage()
    message["Subject"] = "Код подтверждения — ToBike"
    message["From"] = sender
    message["To"] = receiver_email
    message.set_content(
        f"Ваш код подтверждения: {code}\n\n"
        f"Он действует 15 минут. Если вы не запрашивали смену пароля, "
        f"просто удалите это письмо.\n\n"
        f"— ToBike, веломастерская"
    )

    try:
        port = int(os.getenv("SMTP_PORT", "587"))

        with smtplib.SMTP(host, port, timeout=10) as server:
            server.starttls()
            server.login(sender, password)
            server.send_message(message)
    except Exception as error:
        print(f"❌ Не удалось отправить письмо на {receiver_email}: {error}")
        return False

    print(f"✅ Код отправлен на {receiver_email}")
    return True