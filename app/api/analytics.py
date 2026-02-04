from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO
import base64
from typing import List, Dict, Any

from app.database import get_db
from app.auth.authentication import get_current_active_user
from app import models, schemas

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/popular-books")
def get_popular_books(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """Получить самые популярные книги по количеству аренд"""
    popular_books = (
        db.query(
            models.Book,
            func.count(models.Rental.id).label("rental_count")
        )
        .join(models.Rental, models.Rental.book_id == models.Book.id)
        .group_by(models.Book.id)
        .order_by(func.count(models.Rental.id).desc())
        .limit(limit)
        .all()
    )
    
    result = []
    for book, count in popular_books:
        result.append({
            "book_id": book.id,
            "title": book.title,
            "author": book.author,
            "rental_count": count,
            "available_copies": book.available_copies
        })
    
    return result

@router.get("/rental-statistics")
def get_rental_statistics(
    days: int = 30,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """Статистика аренд за последние N дней"""
    start_date = datetime.now() - timedelta(days=days)
    
    daily_stats = (
        db.query(
            func.date(models.Rental.borrow_date).label("date"),
            func.count(models.Rental.id).label("count")
        )
        .filter(models.Rental.borrow_date >= start_date)
        .group_by(func.date(models.Rental.borrow_date))
        .order_by(func.date(models.Rental.borrow_date))
        .all()
    )
    
    return [
        {"date": str(date), "rental_count": count}
        for date, count in daily_stats
    ]

@router.get("/genre-distribution")
def get_genre_distribution(
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """Распределение книг по жанрам"""
    genre_dist = (
        db.query(
            models.Book.genre,
            func.count(models.Book.id).label("count"),
            func.sum(models.Book.total_copies).label("total_copies")
        )
        .filter(models.Book.genre.isnot(None))
        .group_by(models.Book.genre)
        .order_by(func.count(models.Book.id).desc())
        .all()
    )
    
    return [
        {"genre": genre, "book_count": count, "total_copies": total_copies}
        for genre, count, total_copies in genre_dist
    ]

@router.get("/user-activity")
def get_user_activity(
    top_n: int = 10,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """Самые активные пользователи"""
    active_users = (
        db.query(
            models.User.username,
            func.count(models.Rental.id).label("rental_count"),
            func.avg(
                func.julianday(models.Rental.return_date or datetime.now().date()) -
                func.julianday(models.Rental.borrow_date)
            ).label("avg_rental_days")
        )
        .join(models.Rental, models.Rental.user_id == models.User.id)
        .group_by(models.User.id)
        .order_by(func.count(models.Rental.id).desc())
        .limit(top_n)
        .all()
    )
    
    return [
        {
            "username": username,
            "rental_count": rental_count,
            "avg_rental_days": round(avg_rental_days, 2) if avg_rental_days else None
        }
        for username, rental_count, avg_rental_days in active_users
    ]

@router.get("/visualizations/popular-books-chart")
def get_popular_books_chart(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """Визуализация популярных книг в формате base64 PNG"""
    popular_books = get_popular_books(limit=limit, db=db, current_user=current_user)
    
    df = pd.DataFrame(popular_books)
    
    plt.figure(figsize=(12, 6))
    sns.barplot(x='rental_count', y='title', data=df, palette='viridis')
    plt.title(f'Top {limit} Most Popular Books')
    plt.xlabel('Number of Rentals')
    plt.ylabel('Book Title')
    plt.tight_layout()
    
    # Сохраняем график в буфер
    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    
    # Кодируем в base64
    image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close()
    
    return {"image": f"data:image/png;base64,{image_base64}"}

@router.get("/visualizations/genre-pie-chart")
def get_genre_pie_chart(
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """Круговая диаграмма распределения книг по жанрам"""
    genre_data = get_genre_distribution(db=db, current_user=current_user)
    
    df = pd.DataFrame(genre_data)
    
    plt.figure(figsize=(10, 10))
    plt.pie(
        df['book_count'],
        labels=df['genre'],
        autopct='%1.1f%%',
        startangle=90,
        colors=sns.color_palette('Set3', len(df))
    )
    plt.title('Book Distribution by Genre')
    plt.tight_layout()
    
    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close()
    
    return {"image": f"data:image/png;base64,{image_base64}"}