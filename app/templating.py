"""Единый объект шаблонов для всех роутеров.

Путь считается от файла, а не от текущей папки: приложение можно запустить
из любой директории, шаблоны всё равно найдутся.
"""

from pathlib import Path

from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent

templates = Jinja2Templates(directory=BASE_DIR / "templates")
