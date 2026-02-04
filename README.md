## Структура проекта:

book_library/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── crud/
│   │   ├── __init__.py
│   │   ├── book_crud.py
│   │   ├── user_crud.py
│   │   └── rental_crud.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── books.py
│   │   ├── users.py
│   │   ├── rentals.py
│   │   └── analytics.py
│   ├── auth/
│   │   ├── __init__.py
│   │   └── authentication.py
│   └── utils/
│       ├── __init__.py
│       └── visualizations.py
├── migrations/
│   ├── versions/
│   └── env.py
├── tests/
│   ├── __init__.py
│   ├── test_books.py
│   ├── test_users.py
│   └── test_rentals.py
├── alembic.ini
├── requirements.txt
└── .env

## Запуск проекта:

1. Развернуть виртуальную среду Python

```bash

    python3 -m venv venv
    source venv/bin/activate
```

2. Установить зависимости из файла requirements.txt

```bash
    pip install -r requirements.txt
```

3. Настройка PostgreSQL:

```bash
    # Подключитесь к PostgreSQL
    sudo -u postgres psql

    # В psql создайте базу данных и пользователя
    CREATE DATABASE book_library;
    CREATE USER library_user WITH PASSWORD 'library_password';
    GRANT ALL PRIVILEGES ON DATABASE book_library TO library_user;
    \q
```

4. В корне проекта создать файл .env

```env
    DATABASE_URL=postgresql://library_user:library_password@localhost/book_library
    SECRET_KEY=your-secret-key-here-change-in-production
```

5. Настройка миграций Alembic

В файле **alembic.ini** должен быть указан путь (строка 6)

```ini
    sqlalchemy.url = postgresql://library_user:library_password@localhost/book_library
```

```bash
    # Инициализация Alembic
    alembic init migrations

    # Создание миграций
    alembic revision --autogenerate -m "Initial migration"

    # Применение миграций
    alembic upgrade head
```

6. Запуск проекта через скрипт **run.py**

```bash
    python run.py
```

7. Проверка работы

После запуска откройте браузер:

- Документация Swagger UI: http://localhost:8000/docs
- Документация ReDoc: http://localhost:8000/redoc
- Проверка здоровья: http://localhost:8000/health

## Тестирование API:

1. Добавление пользователя:

```bash
    curl -X POST "http://localhost:8000/users/" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "email": "admin@library.com",
    "password": "AdminPassword123"
  }'
```

Поля username, email, password заполняются имя пользователя в системе, email, пароль.

2. Получение токена:

```bash
    curl -X POST "http://localhost:8000/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=AdminPassword123"
```

3. Добавление книги с токеном

```bash
    curl -X POST "http://localhost:8000/books/" \
  -H "Authorization: Bearer YOUR.TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Война и мир",
    "author": "Лев Толстой",
    "isbn": "9785171200557",
    "year_published": 1869,
    "genre": "Роман",
    "total_copies": 5
  }'
```

## Запуск тестов

```python

    # Все тесты
    pytest tests/ -v

    # Конкретные тесты
    pytest tests/test_users.py -v
    pytest tests/test_rentals.py -v
    pytest tests/test_books.py -v

    # С отчетом о покрытии
    pytest tests/ --cov=app --cov-report=html

    # Запуск с логами
    pytest tests/ -v --log-cli-level=INFO
```