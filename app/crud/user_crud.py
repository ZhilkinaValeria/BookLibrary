from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, and_
from typing import List, Optional
from datetime import datetime
from app import models, schemas
#from app.auth.authentication import get_password_hash, verify_password


class UserCRUD:
    """Класс для операций CRUD с пользователями."""
    
    @staticmethod
    def get_user(db: Session, user_id: int) -> Optional[models.User]:
        """
        Получить пользователя по ID.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя
            
        Returns:
            Объект пользователя или None, если не найден
        """
        return db.query(models.User).filter(models.User.id == user_id).first()
    
    @staticmethod
    def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
        """
        Получить пользователя по имени пользователя.
        
        Args:
            db: Сессия базы данных
            username: Имя пользователя
            
        Returns:
            Объект пользователя или None, если не найден
        """
        return db.query(models.User).filter(models.User.username == username).first()
    
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
        """
        Получить пользователя по email.
        
        Args:
            db: Сессия базы данных
            email: Email пользователя
            
        Returns:
            Объект пользователя или None, если не найден
        """
        return db.query(models.User).filter(models.User.email == email).first()
    
    @staticmethod
    def get_users(
        db: Session, 
        skip: int = 0, 
        limit: int = 100,
        active_only: bool = False
    ) -> List[models.User]:
        """
        Получить список пользователей с пагинацией.
        
        Args:
            db: Сессия базы данных
            skip: Количество пропускаемых записей
            limit: Максимальное количество возвращаемых записей
            active_only: Только активные пользователи
            
        Returns:
            Список пользователей
        """
        query = db.query(models.User)
        
        if active_only:
            query = query.filter(models.User.is_active == True)
        
        return query.offset(skip).limit(limit).all()
    
    @staticmethod
    def search_users(
        db: Session, 
        query: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[models.User]:
        """
        Поиск пользователей по имени пользователя или email.
        
        Args:
            db: Сессия базы данных
            query: Строка поиска
            skip: Количество пропускаемых записей
            limit: Максимальное количество возвращаемых записей
            
        Returns:
            Список найденных пользователей
        """
        return (
            db.query(models.User)
            .filter(
                or_(
                    models.User.username.ilike(f"%{query}%"),
                    models.User.email.ilike(f"%{query}%")
                )
            )
            .offset(skip)
            .limit(limit)
            .all()
        )
    
    @staticmethod
    def create_user(db: Session, user: schemas.UserCreate) -> models.User:
        """
            Создать нового пользователя.
            
            Args:
                db: Сессия базы данных
                user: Данные для создания пользователя
                
            Returns:
                Созданный пользователь
                
            Raises:
                ValueError: Если пользователь с таким именем или email уже существует
        """
        from app.auth.authentication import get_password_hash

        try:
            # Проверяем, существует ли пользователь с таким именем
            db_user_by_username = UserCRUD.get_user_by_username(db, username=user.username)
            if db_user_by_username:
                raise ValueError(f"User with username '{user.username}' already exists")
            
            # Проверяем, существует ли пользователь с таким email
            db_user_by_email = UserCRUD.get_user_by_email(db, email=user.email)
            if db_user_by_email:
                raise ValueError(f"User with email '{user.email}' already registered")
            
            # Хешируем пароль
            try:
                hashed_password = get_password_hash(user.password)
            except Exception as hash_error:
                # Fallback на простой хеш если bcrypt не работает
                import hashlib
                import secrets
                salt = secrets.token_hex(8)
                hashed_password = f"sha256${salt}${hashlib.sha256((user.password + salt).encode()).hexdigest()}"
            
            # Создаем пользователя
            db_user = models.User(
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                hashed_password=hashed_password,
                is_active=getattr(user, 'is_active', True)  # Значение по умолчанию
            )
            
            if hasattr(user, 'full_name') and user.full_name:
                db_user.full_name = user.full_name
            
            db.add(db_user)
            db.commit()
            db.refresh(db_user)
            return db_user
            
        except Exception:
            db.rollback()  # Откатываем транзакцию при ошибке
            raise
    
    @staticmethod
    def update_user(
        db: Session, 
        user_id: int, 
        user_update: schemas.UserUpdate
    ) -> Optional[models.User]:
        """
        Обновить информацию о пользователе.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя для обновления
            user_update: Данные для обновления
            
        Returns:
            Обновленный пользователь или None, если не найден
        """
        db_user = db.query(models.User).filter(models.User.id == user_id).first()
        if not db_user:
            return None
        
        update_data = user_update.model_dump(exclude_unset=True)
        
        # Проверяем уникальность имени пользователя, если оно меняется
        if 'username' in update_data and update_data['username'] != db_user.username:
            existing_user = UserCRUD.get_user_by_username(db, update_data['username'])
            if existing_user:
                raise ValueError(f"Username '{update_data['username']}' is already taken")
        
        # Проверяем уникальность email, если он меняется
        if 'email' in update_data and update_data['email'] != db_user.email:
            existing_user = UserCRUD.get_user_by_email(db, update_data['email'])
            if existing_user:
                raise ValueError(f"Email '{update_data['email']}' is already registered")
        
        # Обновляем поля
        for field, value in update_data.items():
            setattr(db_user, field, value)
        
        db.commit()
        db.refresh(db_user)
        return db_user
    
    @staticmethod
    def update_user_password(
        db: Session,
        user_id: int,
        old_password: str,
        new_password: str
    ) -> bool:
        """
        Обновить пароль пользователя.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя
            old_password: Старый пароль
            new_password: Новый пароль
            
        Returns:
            True если успешно, False если пользователь не найден или старый пароль неверный
        """
        from app.auth.authentication import verify_password
        from app.auth.authentication import get_password_hash

        db_user = db.query(models.User).filter(models.User.id == user_id).first()
        if not db_user:
            return False
        
        # Проверяем старый пароль
        if not verify_password(old_password, db_user.hashed_password):
            return False
        
        # Хешируем и устанавливаем новый пароль
        db_user.hashed_password = get_password_hash(new_password)
        db.commit()
        return True
    
    @staticmethod
    def delete_user(db: Session, user_id: int) -> Optional[models.User]:
        """
        Удалить пользователя (мягкое удаление - деактивация).
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя для удаления
            
        Returns:
            Деактивированный пользователь или None, если не найден
        """
        db_user = db.query(models.User).filter(models.User.id == user_id).first()
        if not db_user:
            return None
        
        # Вместо физического удаления деактивируем пользователя
        db_user.is_active = False
        db.commit()
        db.refresh(db_user)
        return db_user
    
    @staticmethod
    def activate_user(db: Session, user_id: int) -> Optional[models.User]:
        """
        Активировать пользователя.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя
            
        Returns:
            Активированный пользователь или None, если не найден
        """
        db_user = db.query(models.User).filter(models.User.id == user_id).first()
        if not db_user:
            return None
        
        db_user.is_active = True
        db.commit()
        db.refresh(db_user)
        return db_user
    
    @staticmethod
    def deactivate_user(db: Session, user_id: int) -> Optional[models.User]:
        """
        Деактивировать пользователя.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя
            
        Returns:
            Деактивированный пользователь или None, если не найден
        """
        db_user = db.query(models.User).filter(models.User.id == user_id).first()
        if not db_user:
            return None
        
        db_user.is_active = False
        db.commit()
        db.refresh(db_user)
        return db_user
    
    @staticmethod
    def authenticate_user(
        db: Session, 
        username: str, 
        password: str
    ) -> Optional[models.User]:
        """
        Аутентифицировать пользователя.
        
        Args:
            db: Сессия базы данных
            username: Имя пользователя
            password: Пароль
            
        Returns:
            Объект пользователя если аутентификация успешна, иначе None
        """
        from app.auth.authentication import verify_password

        user = UserCRUD.get_user_by_username(db, username=username)
        if not user:
            # Попробуем найти по email
            user = UserCRUD.get_user_by_email(db, email=username)
        
        if not user or not user.is_active:
            return None
        
        if not verify_password(password, user.hashed_password):
            return None
        
        return user
    
    @staticmethod
    def get_user_with_rentals(db: Session, user_id: int) -> Optional[models.User]:
        """
        Получить пользователя с информацией об арендах.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя
            
        Returns:
            Пользователь с загруженными арендами или None, если не найден
        """
        return (
            db.query(models.User)
            .options(joinedload(models.User.rentals))  # Исправить здесь
            .filter(models.User.id == user_id)
            .first()
        )
    
    @staticmethod
    def get_user_stats(db: Session, user_id: int) -> dict:
        """
        Получить статистику пользователя.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя
            
        Returns:
            Словарь со статистикой пользователя
        """
        from sqlalchemy import func, case
        from datetime import datetime
        
        user = UserCRUD.get_user(db, user_id)
        if not user:
            return {}
        
        # Статистика по арендам
        stats = (
            db.query(
                func.count(models.Rental.id).label("total_rentals"),
                func.sum(
                    case(
                        (models.Rental.status == "borrowed", 1),
                        else_=0
                    )
                ).label("active_rentals"),
                func.sum(
                    case(
                        (models.Rental.status == "overdue", 1),
                        else_=0
                    )
                ).label("overdue_rentals"),
                func.avg(
                    func.julianday(models.Rental.return_date or datetime.now().date()) -
                    func.julianday(models.Rental.borrow_date)
                ).label("avg_rental_days")
            )
            .filter(models.Rental.user_id == user_id)
            .first()
        )
        
        return {
            "user_id": user_id,
            "username": user.username,
            "email": user.email,
            "is_active": user.is_active,
            "created_at": user.created_at,
            "total_rentals": stats.total_rentals or 0,
            "active_rentals": stats.active_rentals or 0,
            "overdue_rentals": stats.overdue_rentals or 0,
            "avg_rental_days": round(stats.avg_rental_days, 2) if stats.avg_rental_days else None
        }