from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database import engine
from app import models
from app.api import books, users, rentals, analytics
from app.auth import authentication

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создание таблиц при старте (в продакшене используйте Alembic)
    models.Base.metadata.create_all(bind=engine)
    yield
    # Очистка при завершении
    # Можно добавить логику закрытия соединений

app = FastAPI(
    title="Book Library API",
    description="A comprehensive book library management system",
    version="1.0.0",
    lifespan=lifespan
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене укажите конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Включение роутеров
app.include_router(authentication.router)
app.include_router(books.router)
app.include_router(users.router)
app.include_router(rentals.router)
app.include_router(analytics.router)

@app.get("/")
async def root():
    return {
        "message": "Welcome to Book Library API",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": "2024-01-01T00:00:00Z"}