from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.auth.authentication import (
    get_current_active_user,
    create_access_token,
    get_password_hash,
    authenticate_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

from app import schemas
from app.crud.user_crud import UserCRUD

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user: schemas.UserCreate,
    db: Session = Depends(get_db)
):
    """
    Создать нового пользователя.
    
    - **username**: Уникальное имя пользователя (3-50 символов)
    - **email**: Валидный email адрес
    - **password**: Пароль (минимум 8 символов)
    - **is_active**: Статус активности пользователя (по умолчанию True)
    """
    try:
        db_user = UserCRUD.create_user(db=db, user=user)
        return db_user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        # Для отладки
        import traceback
        print(f"Error in create_user: {e}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


@router.get("/", response_model=List[schemas.UserResponse])
def read_users(
    skip: int = Query(0, ge=0, description="Количество пропускаемых записей"),
    limit: int = Query(100, ge=1, le=1000, description="Максимальное количество возвращаемых записей"),
    active_only: bool = Query(False, description="Только активные пользователи"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить список пользователей с пагинацией.
    
    Требует аутентификации.
    """
    users = UserCRUD.get_users(
        db, skip=skip, limit=limit, active_only=active_only
    )
    return users


@router.get("/search", response_model=List[schemas.UserResponse])
def search_users(
    query: str = Query(..., min_length=1, description="Строка поиска"),
    skip: int = Query(0, ge=0, description="Количество пропускаемых записей"),
    limit: int = Query(100, ge=1, le=1000, description="Максимальное количество возвращаемых записей"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Поиск пользователей по имени пользователя или email.
    
    Требует аутентификации.
    """
    users = UserCRUD.search_users(db, query=query, skip=skip, limit=limit)
    return users


@router.get("/{user_id}", response_model=schemas.UserResponse)
def read_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить информацию о конкретном пользователе.
    
    Требует аутентификации.
    """
    db_user = UserCRUD.get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return db_user


@router.get("/{user_id}/with-rentals", response_model=schemas.UserWithRentals)
def read_user_with_rentals(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить информацию о пользователе с деталями аренд.
    
    Требует аутентификации.
    """
    db_user = UserCRUD.get_user_with_rentals(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return db_user


@router.get("/{user_id}/stats")
def get_user_stats(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить статистику пользователя.
    
    Возвращает:
    - Общее количество аренд
    - Активные аренды
    - Просроченные аренды
    - Среднее время аренды
    
    Требует аутентификации.
    """
    stats = UserCRUD.get_user_stats(db, user_id=user_id)
    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return stats


@router.put("/{user_id}", response_model=schemas.UserResponse)
def update_user(
    user_id: int,
    user_update: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Обновить информацию о пользователе.
    
    Можно обновить:
    - username (должен быть уникальным)
    - email (должен быть уникальным)
    - is_active (статус активности)
    
    Требует аутентификации.
    """
    if current_user.id != user_id and current_user.username != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to update other users"
        )
    
    try:
        db_user = UserCRUD.update_user(db, user_id=user_id, user_update=user_update)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return db_user


@router.patch("/{user_id}/password")
def update_user_password(
    user_id: int,
    password_data: dict,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Обновить пароль пользователя.
    
    Требует:
    - **old_password**: Текущий пароль
    - **new_password**: Новый пароль (минимум 8 символов)
    
    Требует аутентификации. Пользователь может менять только свой пароль.
    """
    # Проверяем права доступа
    if current_user.id != user_id and current_user.username != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    old_password = password_data.get("old_password")
    new_password = password_data.get("new_password")
    
    if not old_password or not new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both old_password and new_password are required"
        )
    
    if len(new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 8 characters long"
        )
    
    success = UserCRUD.update_user_password(
        db, user_id=user_id, 
        old_password=old_password, 
        new_password=new_password
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Old password is incorrect or user not found"
        )
    
    return {"message": "Password updated successfully"}


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Удалить пользователя (деактивировать).
    
    Вместо физического удаления пользователь деактивируется.
    Деактивированный пользователь не может войти в систему.
    
    Требует аутентификации. Администраторы могут удалять любых пользователей,
    обычные пользователи - только себя.
    """
    # Проверяем права доступа
    if current_user.id != user_id and current_user.username != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    db_user = UserCRUD.deactivate_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {"message": "User deactivated successfully"}


@router.post("/{user_id}/activate", response_model=schemas.UserResponse)
def activate_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Активировать пользователя.
    
    Требует аутентификации. Только администраторы могут активировать пользователей.
    """
    if current_user.username != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    
    db_user = UserCRUD.activate_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return db_user


@router.get("/me", response_model=schemas.UserResponse)
def read_users_me(
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Получить информацию о текущем аутентифицированном пользователе.
    
    Требует аутентификации.
    """
    return current_user


@router.put("/me", response_model=schemas.UserResponse)
def update_user_me(
    user_update: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Обновить информацию о текущем пользователе.
    
    Требует аутентификации.
    """
    try:
        db_user = UserCRUD.update_user(
            db, user_id=current_user.id, user_update=user_update
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    return db_user


@router.post("/me/change-password")
def change_password_me(
    password_data: dict,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_active_user)
):
    """
    Изменить пароль текущего пользователя.
    
    Требует:
    - **old_password**: Текущий пароль
    - **new_password**: Новый пароль (минимум 8 символов)
    
    Требует аутентификации.
    """
    old_password = password_data.get("old_password")
    new_password = password_data.get("new_password")
    
    if not old_password or not new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both old_password and new_password are required"
        )
    
    if len(new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 8 characters long"
        )
    
    success = UserCRUD.update_user_password(
        db, user_id=current_user.id, 
        old_password=old_password, 
        new_password=new_password
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Old password is incorrect"
        )
    
    return {"message": "Password changed successfully"}