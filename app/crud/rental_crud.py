from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, case
from typing import List, Optional, Tuple
from datetime import date, datetime, timedelta
from app import models, schemas
from app.crud.book_crud import BookCRUD


class RentalCRUD:
    """Класс для операций CRUD с арендой книг."""
    
    @staticmethod
    def get_rental(db: Session, rental_id: int) -> Optional[models.Rental]:
        """
        Получить аренду по ID.
        
        Args:
            db: Сессия базы данных
            rental_id: ID аренды
            
        Returns:
            Объект аренды или None, если не найден
        """
        return db.query(models.Rental).filter(models.Rental.id == rental_id).first()
    
    @staticmethod
    def get_rentals(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        user_id: Optional[int] = None,
        book_id: Optional[int] = None,
        status: Optional[str] = None,
        overdue_only: bool = False
    ) -> List[models.Rental]:
        """
        Получить список аренд с фильтрацией.
        
        Args:
            db: Сессия базы данных
            skip: Количество пропускаемых записей
            limit: Максимальное количество возвращаемых записей
            user_id: Фильтр по ID пользователя
            book_id: Фильтр по ID книги
            status: Фильтр по статусу
            overdue_only: Только просроченные аренды
            
        Returns:
            Список аренд
        """
        query = db.query(models.Rental)
        
        if user_id:
            query = query.filter(models.Rental.user_id == user_id)
        
        if book_id:
            query = query.filter(models.Rental.book_id == book_id)
        
        if status:
            query = query.filter(models.Rental.status == status)
        
        if overdue_only:
            today = date.today()
            query = query.filter(
                and_(
                    models.Rental.due_date < today,
                    models.Rental.return_date.is_(None)
                )
            )
        
        return query.offset(skip).limit(limit).all()
    
    @staticmethod
    def get_active_rentals_by_user(db: Session, user_id: int) -> List[models.Rental]:
        """
        Получить активные аренды пользователя.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя
            
        Returns:
            Список активных аренд
        """
        return (
            db.query(models.Rental)
            .filter(
                and_(
                    models.Rental.user_id == user_id,
                    models.Rental.status.in_(["borrowed", "overdue"]),
                    models.Rental.return_date.is_(None)
                )
            )
            .all()
        )
    
    @staticmethod
    def get_rental_by_book_and_user(
        db: Session,
        book_id: int,
        user_id: int,
        active_only: bool = True
    ) -> Optional[models.Rental]:
        """
        Получить аренду по книге и пользователю.
        
        Args:
            db: Сессия базы данных
            book_id: ID книги
            user_id: ID пользователя
            active_only: Только активные аренды
            
        Returns:
            Объект аренды или None, если не найден
        """
        query = db.query(models.Rental).filter(
            and_(
                models.Rental.book_id == book_id,
                models.Rental.user_id == user_id
            )
        )
        
        if active_only:
            query = query.filter(
                models.Rental.status.in_(["borrowed", "overdue"]),
                models.Rental.return_date.is_(None)
            )
        
        return query.first()
    
    @staticmethod
    def create_rental(
        db: Session,
        rental_create: schemas.RentalCreate,
        default_due_days: int = 14
    ) -> Optional[models.Rental]:
        """
        Создать новую аренду.
        
        Args:
            db: Сессия базы данных
            rental_create: Данные для создания аренды
            default_due_days: Стандартный срок аренды в днях
            
        Returns:
            Созданная аренда или None, если книга недоступна
            
        Raises:
            ValueError: Если пользователь уже арендовал эту книгу
        """
        # Проверяем, доступна ли книга
        book = BookCRUD.get_book(db, rental_create.book_id)
        if not book or book.available_copies < 1:
            raise ValueError("Book is not available for rental")
        
        # Проверяем, не арендовал ли пользователь уже эту книгу
        existing_rental = RentalCRUD.get_rental_by_book_and_user(
            db, rental_create.book_id, rental_create.user_id
        )
        if existing_rental:
            raise ValueError("User has already rented this book")
        
        # Рассчитываем дату возврата, если не указана
        if rental_create.due_date:
            due_date = rental_create.due_date
        else:
            due_date = date.today() + timedelta(days=default_due_days)
        
        # Проверяем, что дата возврата не раньше сегодня
        if due_date < date.today():
            raise ValueError("Due date cannot be in the past")
        
        # Создаем аренду
        db_rental = models.Rental(
            user_id=rental_create.user_id,
            book_id=rental_create.book_id,
            borrow_date=date.today(),
            due_date=due_date,
            return_date=None,
            status="borrowed"
        )
        
        # Уменьшаем количество доступных копий книги
        if not BookCRUD.decrement_available_copies(db, rental_create.book_id):
            raise ValueError("Failed to update book availability")
        
        db.add(db_rental)
        db.commit()
        db.refresh(db_rental)
        return db_rental
    
    @staticmethod
    def return_book(db: Session, rental_id: int) -> Optional[models.Rental]:
        """
        Вернуть книгу (завершить аренду).
        
        Args:
            db: Сессия базы данных
            rental_id: ID аренды
            
        Returns:
            Обновленная аренда или None, если не найдена
        """
        db_rental = RentalCRUD.get_rental(db, rental_id)
        if not db_rental or db_rental.return_date is not None:
            return None
        
        # Обновляем аренду
        db_rental.return_date = date.today()
        db_rental.status = "returned"
        
        # Увеличиваем количество доступных копий книги
        BookCRUD.increment_available_copies(db, db_rental.book_id)
        
        db.commit()
        db.refresh(db_rental)
        return db_rental
    
    @staticmethod
    def extend_rental(
        db: Session,
        rental_id: int,
        additional_days: int = 7
    ) -> Optional[models.Rental]:
        """
        Продлить срок аренды.
        
        Args:
            db: Сессия базы данных
            rental_id: ID аренды
            additional_days: Количество дней для продления
            
        Returns:
            Обновленная аренда или None, если не найдена
            
        Raises:
            ValueError: Если аренда уже завершена или не может быть продлена
        """
        db_rental = RentalCRUD.get_rental(db, rental_id)
        if not db_rental:
            return None
        
        if db_rental.return_date is not None:
            raise ValueError("Cannot extend a returned rental")
        
        if db_rental.status == "overdue":
            raise ValueError("Cannot extend an overdue rental without returning it first")
        
        # Проверяем, не было ли уже продлений (максимум 2 продления)
        if hasattr(db_rental, 'extension_count'):
            if db_rental.extension_count >= 2:
                raise ValueError("Maximum number of extensions reached")
            db_rental.extension_count += 1
        
        # Продлеваем срок
        db_rental.due_date = db_rental.due_date + timedelta(days=additional_days)
        
        # Проверяем, не стал ли срок просроченным
        if db_rental.due_date < date.today():
            db_rental.status = "overdue"
        
        db.commit()
        db.refresh(db_rental)
        return db_rental
    
    @staticmethod
    def update_rental_status(db: Session) -> Tuple[int, int]:
        """
        Обновить статусы аренд (пометить просроченные).
        
        Args:
            db: Сессия базы данных
            
        Returns:
            Кортеж (количество обновленных аренд, количество просроченных)
        """
        today = date.today()
        
        # Находим аренды, которые просрочены, но еще не помечены как таковые
        overdue_rentals = (
            db.query(models.Rental)
            .filter(
                and_(
                    models.Rental.due_date < today,
                    models.Rental.return_date.is_(None),
                    models.Rental.status != "overdue"
                )
            )
            .all()
        )
        
        # Находим аренды, которые больше не просрочены, но помечены как таковые
        not_overdue_rentals = (
            db.query(models.Rental)
            .filter(
                and_(
                    models.Rental.due_date >= today,
                    models.Rental.return_date.is_(None),
                    models.Rental.status == "overdue"
                )
            )
            .all()
        )
        
        # Обновляем статусы
        updated_count = 0
        
        for rental in overdue_rentals:
            rental.status = "overdue"
            updated_count += 1
        
        for rental in not_overdue_rentals:
            rental.status = "borrowed"
            updated_count += 1
        
        if updated_count > 0:
            db.commit()
        
        return updated_count, len(overdue_rentals)
    
    @staticmethod
    def delete_rental(db: Session, rental_id: int) -> Optional[models.Rental]:
        """
        Удалить аренду.
        
        Args:
            db: Сессия базы данных
            rental_id: ID аренды для удаления
            
        Returns:
            Удаленная аренда или None, если не найдена
        """
        db_rental = db.query(models.Rental).filter(models.Rental.id == rental_id).first()
        if not db_rental:
            return None
        
        # Если аренда активна, увеличиваем количество доступных копий
        if db_rental.return_date is None:
            BookCRUD.increment_available_copies(db, db_rental.book_id)
        
        db.delete(db_rental)
        db.commit()
        return db_rental
    
    @staticmethod
    def get_rental_stats(db: Session, days: int = 30) -> dict:
        """
        Получить статистику по арендам.
        
        Args:
            db: Сессия базы данных
            days: Количество дней для статистики
            
        Returns:
            Словарь со статистикой
        """
        start_date = date.today() - timedelta(days=days)
        
        # Общая статистика
        total_stats = (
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
                func.sum(
                    case(
                        (models.Rental.status == "returned", 1),
                        else_=0
                    )
                ).label("returned_rentals")
            )
            .filter(models.Rental.borrow_date >= start_date)
            .first()
        )
        
        # Статистика по дням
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
        
        # Среднее время аренды
        avg_rental_time = (
            db.query(
                func.avg(
                    func.julianday(models.Rental.return_date or date.today()) -
                    func.julianday(models.Rental.borrow_date)
                ).label("avg_days")
            )
            .filter(models.Rental.borrow_date >= start_date)
            .first()
        )
        
        return {
            "period_days": days,
            "start_date": start_date,
            "end_date": date.today(),
            "total_rentals": total_stats.total_rentals or 0,
            "active_rentals": total_stats.active_rentals or 0,
            "overdue_rentals": total_stats.overdue_rentals or 0,
            "returned_rentals": total_stats.returned_rentals or 0,
            "avg_rental_days": round(avg_rental_time.avg_days, 2) if avg_rental_time.avg_days else None,
            "daily_stats": [
                {"date": str(date), "count": count}
                for date, count in daily_stats
            ]
        }
    
    @staticmethod
    def check_overdue_for_user(db: Session, user_id: int) -> List[models.Rental]:
        """
        Проверить просроченные аренды пользователя.
        
        Args:
            db: Сессия базы данных
            user_id: ID пользователя
            
        Returns:
            Список просроченных аренд
        """
        today = date.today()
        
        return (
            db.query(models.Rental)
            .filter(
                and_(
                    models.Rental.user_id == user_id,
                    models.Rental.due_date < today,
                    models.Rental.return_date.is_(None),
                    models.Rental.status != "overdue"
                )
            )
            .all()
        )
    
    @staticmethod
    def get_rentals_with_details(
        db: Session,
        skip: int = 0,
        limit: int = 100
    ) -> List[dict]:
        """
        Получить аренды с детальной информацией о книге и пользователе.
        
        Args:
            db: Сессия базы данных
            skip: Количество пропускаемых записей
            limit: Максимальное количество возвращаемых записей
            
        Returns:
            Список аренд с деталями
        """
        rentals = (
            db.query(
                models.Rental,
                models.User.username,
                models.Book.title,
                models.Book.author
            )
            .join(models.User, models.User.id == models.Rental.user_id)
            .join(models.Book, models.Book.id == models.Rental.book_id)
            .offset(skip)
            .limit(limit)
            .all()
        )
        
        result = []
        for rental, username, book_title, book_author in rentals:
            result.append({
                "id": rental.id,
                "user_id": rental.user_id,
                "username": username,
                "book_id": rental.book_id,
                "book_title": book_title,
                "book_author": book_author,
                "borrow_date": rental.borrow_date,
                "due_date": rental.due_date,
                "return_date": rental.return_date,
                "status": rental.status,
                "is_overdue": (
                    rental.due_date < date.today() and 
                    rental.return_date is None
                )
            })
        
        return result