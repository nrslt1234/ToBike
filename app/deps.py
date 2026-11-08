"""Зависимости, общие для роутеров."""
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from fastapi import Request

from DataBase.models import Client
from DataBase.session import SessionLocal


def get_current_user(request: Request):
    """Возвращает клиента из сессии или None, если вход не выполнен."""
    client_id = request.session.get("client_id")
    if client_id is None:
        return None

    with SessionLocal() as session:
        return session.get(Client, client_id)







def send_verification_code(receiver_email: str, code: str):
    # данные отправителя (mail.ru)
    sender_email = "ivan_ivanov_ivanovich1234@mail.ru"
    sender_password = os.getenv("EMAILPASSWORD")  # пароль приложения

    # тема и тело письма
    subject = "Код подтверждения"
    body = f"Ваш код подтверждения: {code}"

    # формирование письма
    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = receiver_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        # подключение к SMTP-серверу mail.ru
        with smtplib.SMTP("smtp.mail.ru", 587) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
            print(f"✅ Код '{code}' отправлен на {receiver_email}")
            return True
    except Exception as e:
        print(f"❌ Ошибка при отправке: {e}")
        return False
