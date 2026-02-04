from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, timedelta

from app.database import get_db
from app.auth.authentication import get_current_active_user
from app.crud.rental_crud import RentalCRUD
from app import schemas

router = APIRouter(prefix="/rentals", tags=["rentals"])


@router.get("/", response_model=List[schemas.RentalResponse])
def read_rentals(
    skip: int = Query(0, ge=0, description="Количество пропускаемых записей"),
    limit: int = Query(100, ge=1, le=1000, description="Максимальное количество возвращаемых записей"),
    user_id: Optional[int] = Query(None, description="Фильтр по ID пользователя"),
    book_id: Optional[int] = Query(None, description="Фильтр по ID книги"),
    status: Optional[str] = Query(None, description="Фильтр по статусу (borrowed, returned, overdue)"),
    overdue_only: bool = Query(False, description="Только просроченные аренды"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить список аренд с фильтрацией.
    
    Доступные фильтры:
    - **user_id**: Аренды конкретного пользователя
    - **book_id**: Аренды конкретной книги
    - **status**: Статус аренды
    - **overdue_only**: Только просроченные аренды
    
    Требует аутентификации.
    """
    rentals = RentalCRUD.get_rentals(
        db, 
        skip=skip, 
        limit=limit,
        user_id=user_id,
        book_id=book_id,
        status=status,
        overdue_only=overdue_only
    )
    return rentals


@router.get("/with-details")
def read_rentals_with_details(
    skip: int = Query(0, ge=0, description="Количество пропускаемых записей"),
    limit: int = Query(100, ge=1, le=1000, description="Максимальное количество возвращаемых записей"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить список аренд с детальной информацией.
    
    Возвращает аренды с информацией о книге и пользователе.
    
    Требует аутентификации.
    """
    rentals = RentalCRUD.get_rentals_with_details(db, skip=skip, limit=limit)
    return rentals


@router.get("/active")
def get_active_rentals(
    user_id: Optional[int] = Query(None, description="ID пользователя"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить активные аренды.
    
    Если указан user_id - аренды конкретного пользователя,
    иначе - все активные аренды.
    
    Требует аутентификации.
    """
    if user_id:
        rentals = RentalCRUD.get_active_rentals_by_user(db, user_id=user_id)
    else:
        rentals = RentalCRUD.get_rentals(db, status="borrowed")
    
    return rentals


@router.get("/stats")
def get_rental_stats(
    days: int = Query(30, ge=1, le=365, description="Количество дней для статистики"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить статистику по арендам за указанный период.
    
    Возвращает:
    - Общее количество аренд
    - Активные аренды
    - Просроченные аренды
    - Возвращенные аренды
    - Среднее время аренды
    - Ежедневная статистика
    
    Требует аутентификации.
    """
    stats = RentalCRUD.get_rental_stats(db, days=days)
    return stats


@router.post("/", response_model=schemas.RentalResponse, status_code=status.HTTP_201_CREATED)
def create_rental(
    rental: schemas.RentalCreate,
    default_due_days: int = Query(14, ge=1, le=90, description="Стандартный срок аренды в днях"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Создать новую аренду.
    
    Параметры:
    - **user_id**: ID пользователя, который арендует книгу
    - **book_id**: ID арендуемой книги
    - **due_date**: Дата возврата (необязательно, по умолчанию через 14 дней)
    
    Ограничения:
    - Книга должна быть доступна (available_copies > 0)
    - Пользователь не должен уже арендовать эту книгу
    - Дата возврата не может быть в прошлом
    
    Требует аутентификации.
    """
    try:
        db_rental = RentalCRUD.create_rental(
            db=db, 
            rental_create=rental,
            default_due_days=default_due_days
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    return db_rental


@router.post("/user/{user_id}/book/{book_id}")
def create_rental_for_user(
    user_id: int,
    book_id: int,
    due_date: Optional[date] = None,
    default_due_days: int = Query(14, ge=1, le=90, description="Стандартный срок аренды в днях"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Создать аренду для указанного пользователя и книги.
    
    Упрощенный endpoint для создания аренды.
    
    Требует аутентификации.
    """
    rental_create = schemas.RentalCreate(
        user_id=user_id,
        book_id=book_id,
        due_date=due_date
    )
    
    try:
        db_rental = RentalCRUD.create_rental(
            db=db, 
            rental_create=rental_create,
            default_due_days=default_due_days
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    return db_rental


@router.get("/{rental_id}", response_model=schemas.RentalResponse)
def read_rental(
    rental_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить информацию о конкретной аренде.
    
    Требует аутентификации.
    """
    db_rental = RentalCRUD.get_rental(db, rental_id=rental_id)
    if db_rental is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental not found"
        )
    return db_rental


@router.post("/{rental_id}/return", response_model=schemas.RentalResponse)
def return_book(
    rental_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Вернуть книгу (завершить аренду).
    
    Аренда помечается как возвращенная, и книга снова становится доступной.
    
    Требует аутентификации.
    """
    db_rental = RentalCRUD.return_book(db, rental_id=rental_id)
    if db_rental is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental not found or already returned"
        )
    return db_rental


@router.post("/{rental_id}/extend")
def extend_rental(
    rental_id: int,
    additional_days: int = Query(7, ge=1, le=30, description="Количество дней для продления"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Продлить срок аренды.
    
    Ограничения:
    - Аренда не должна быть уже возвращена
    - Аренда не должна быть просроченной
    - Максимальное количество продлений: 2
    
    Требует аутентификации.
    """
    try:
        db_rental = RentalCRUD.extend_rental(
            db, rental_id=rental_id, additional_days=additional_days
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    if db_rental is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental not found"
        )
    
    return {
        "message": "Rental extended successfully",
        "new_due_date": db_rental.due_date,
        "status": db_rental.status
    }


@router.post("/update-statuses")
def update_rental_statuses(
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Обновить статусы аренд (пометить просроченные).
    
    Этот endpoint можно вызывать периодически для обновления статусов аренд.
    
    Требует аутентификации. Только администраторы.
    """
    if current_user.username != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    
    updated_count, overdue_count = RentalCRUD.update_rental_status(db)
    
    return {
        "message": "Rental statuses updated",
        "updated_count": updated_count,
        "new_overdue_rentals": overdue_count
    }


@router.get("/user/{user_id}/overdue")
def check_user_overdue_rentals(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Проверить просроченные аренды пользователя.
    
    Требует аутентификации.
    """
    # Проверяем права доступа
    if current_user.id != user_id and current_user.username != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    overdue_rentals = RentalCRUD.check_overdue_for_user(db, user_id=user_id)
    
    return {
        "user_id": user_id,
        "overdue_count": len(overdue_rentals),
        "overdue_rentals": overdue_rentals
    }


@router.delete("/{rental_id}")
def delete_rental(
    rental_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Удалить аренду.
    
    Если аренда активна, книга снова становится доступной.
    
    Требует аутентификации. Только администраторы.
    """
    if current_user.username != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    
    db_rental = RentalCRUD.delete_rental(db, rental_id=rental_id)
    if db_rental is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental not found"
        )
    
    return {"message": "Rental deleted successfully"}


@router.get("/book/{book_id}/availability")
def check_book_availability(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Проверить доступность книги для аренды.
    
    Возвращает:
    - Доступна ли книга
    - Количество доступных копий
    - Кто сейчас арендует книгу
    
    Требует аутентификации.
    """
    from app.crud.book_crud import BookCRUD
    
    book = BookCRUD.get_book(db, book_id=book_id)
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    
    # Получаем активные аренды этой книги
    active_rentals = RentalCRUD.get_rentals(
        db, book_id=book_id, status="borrowed"
    )
    
    return {
        "book_id": book_id,
        "title": book.title,
        "author": book.author,
        "total_copies": book.total_copies,
        "available_copies": book.available_copies,
        "is_available": book.available_copies > 0,
        "active_rentals_count": len(active_rentals),
        "active_rentals": [
            {
                "rental_id": rental.id,
                "user_id": rental.user_id,
                "borrow_date": rental.borrow_date,
                "due_date": rental.due_date
            }
            for rental in active_rentals
        ]
    }


@router.get("/user/{user_id}/rentals")
def get_user_rentals(
    user_id: int,
    status: Optional[str] = Query(None, description="Фильтр по статусу"),
    include_returned: bool = Query(True, description="Включать возвращенные книги"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить все аренды пользователя.
    
    Требует аутентификации. Пользователь может видеть только свои аренды,
    администраторы - любые аренды.
    """
    # Проверяем права доступа
    if current_user.id != user_id and current_user.username != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Получаем аренды пользователя
    rentals = RentalCRUD.get_rentals(db, user_id=user_id, status=status)
    
    # Фильтруем возвращенные, если нужно
    if not include_returned:
        rentals = [r for r in rentals if r.status != "returned"]
    
    return {
        "user_id": user_id,
        "total_rentals": len(rentals),
        "rentals": rentals
    }