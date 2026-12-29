import asyncio
import os
import subprocess
from datetime import datetime

from aiogram import Bot
from aiogram.types import BufferedInputFile


async def main():
    env = os.environ

    # Бэкап базы
    dump = subprocess.check_output(
        ["pg_dump", "-Fc", "-h", "db",
         "-U", env["POSTGRES_USER"], env["POSTGRES_DB"]],
        env={**env, "PGPASSWORD": env["POSTGRES_PASSWORD"]}
    )

    # Шифрование
    encrypted = subprocess.check_output(
        ["age", "-r", env["AGE_RECIPIENT"]],
        input=dump
    )

    # Отправка в Telegram
    name = datetime.now().strftime("backup_%Y-%m-%d_%H-%M.dump.age")

    async with Bot(env["BACKUP_TOKEN_BOT"]) as bot:
        await bot.send_document(
            env["CHAT_ID"],
            BufferedInputFile(encrypted, filename=name)
        )


asyncio.run(main())
