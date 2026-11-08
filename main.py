"""Точка входа: запуск сервера.

    python main.py

или напрямую через uvicorn:

    uvicorn app.main:app --reload
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )




# 1. Python открывает корневой main.py
# 2. Видит import uvicorn — загружает библиотеку
# 3. Доходит до uvicorn.run("app.main:app", ...)
#    — это пока просто строка, импорт ещё не произошёл
# 4. uvicorn читает строку и сам импортирует app.main:
#       а) открывает app/__init__.py (пустой, но обязательный)
#       б) открывает app/main.py и выполняет его сверху вниз:
#            load_dotenv()        — читает .env
#            проверка SECRET_KEY  — падает, если ключа нет
#            app = FastAPI()      — создаётся приложение
#            mount("/static")     — подключается папка static
#            add_middleware()     — сессии
#            include_router(...)  — сюда приезжают ручки
#       в) на строке include_router Python идёт в app/routers/pages.py
#          и выполняет уже его: импортирует deps, templating, объявляет router
# 5. Все ручки собраны в одном объекте app
# 6. uvicorn запускает сервер и начинает принимать запросы
