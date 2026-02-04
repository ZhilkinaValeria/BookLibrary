from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List, Optional
from app import models, schemas

class BookCRUD:
    @staticmethod
    def get_book(db: Session, book_id: int):
        return db.query(models.Book).filter(models.Book.id == book_id).first()
    
    @staticmethod
    def get_books(
        db: Session, 
        skip: int = 0, 
        limit: int = 100,
        filters: Optional[schemas.BookFilter] = None
    ):
        query = db.query(models.Book)
        
        if filters:
            if filters.title:
                query = query.filter(models.Book.title.ilike(f"%{filters.title}%"))
            if filters.author:
                query = query.filter(models.Book.author.ilike(f"%{filters.author}%"))
            if filters.genre:
                query = query.filter(models.Book.genre == filters.genre)
            if filters.year_from:
                query = query.filter(models.Book.year_published >= filters.year_from)
            if filters.year_to:
                query = query.filter(models.Book.year_published <= filters.year_to)
            if filters.available_only:
                query = query.filter(models.Book.available_copies > 0)
        
        return query.offset(skip).limit(limit).all()
    
    @staticmethod
    def get_book_by_isbn(db: Session, isbn: str):
        """
        Получить книгу по ISBN.
        
        Args:
            db: Сессия базы данных
            isbn: ISBN книги
            
        Returns:
            Объект книги или None, если не найдена
        """
        return db.query(models.Book).filter(models.Book.isbn == isbn).first()

    @staticmethod
    def search_books(db: Session, search: schemas.BookSearch):
        query = db.query(models.Book)
        search_conditions = []
        
        if "title" in search.search_in:
            search_conditions.append(models.Book.title.ilike(f"%{search.query}%"))
        if "author" in search.search_in:
            search_conditions.append(models.Book.author.ilike(f"%{search.query}%"))
        if "description" in search.search_in:
            search_conditions.append(models.Book.description.ilike(f"%{search.query}%"))
        
        if search_conditions:
            query = query.filter(or_(*search_conditions))
        
        return query.all()
    
    @staticmethod
    def create_book(db: Session, book: schemas.BookCreate):
        db_book = models.Book(
            title=book.title,
            author=book.author,
            isbn=book.isbn,
            year_published=book.year_published,
            genre=book.genre,
            description=book.description,
            total_copies=book.total_copies,
            available_copies=book.total_copies
        )
        db.add(db_book)
        db.commit()
        db.refresh(db_book)
        return db_book
    
    @staticmethod
    def update_book(db: Session, book_id: int, book_update: schemas.BookUpdate):
        db_book = db.query(models.Book).filter(models.Book.id == book_id).first()
        if not db_book:
            return None
        
        update_data = book_update.model_dump(exclude_unset=True)
        
        # Если изменяется total_copies, обновляем available_copies
        if 'total_copies' in update_data:
            diff = update_data['total_copies'] - db_book.total_copies
            db_book.available_copies += diff
        
        for field, value in update_data.items():
            setattr(db_book, field, value)
        
        db.commit()
        db.refresh(db_book)
        return db_book
    
    @staticmethod
    def delete_book(db: Session, book_id: int):
        db_book = db.query(models.Book).filter(models.Book.id == book_id).first()
        if db_book:
            db.delete(db_book)
            db.commit()
        return db_book