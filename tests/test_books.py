# test_books.py
import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch, create_autospec
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app import models, schemas
from app.crud.book_crud import BookCRUD


class TestBookCRUD:
    """Тесты для класса BookCRUD."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.mock_db = create_autospec(Session)
        self.now = datetime.now()
    
    # Тесты для get_book
    def test_get_book_found(self):
        """Тест получения существующей книги."""
        # Создаем тестовую книгу
        book = models.Book(
            id=1,
            title="Test Book",
            author="Test Author",
            isbn="1234567890123",
            total_copies=5,
            available_copies=5,
            created_at=self.now
        )
        
        # Настраиваем моки
        mock_first = MagicMock(return_value=book)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Вызываем метод
        result = BookCRUD.get_book(self.mock_db, 1)
        
        # Проверяем результат
        assert result is not None
        assert result.id == 1
        assert result.title == "Test Book"
        assert result.author == "Test Author"
        assert result.isbn == "1234567890123"
        
        # Проверяем вызовы
        self.mock_db.query.assert_called_once_with(models.Book)
        mock_query.filter.assert_called_once()
        mock_filter.first.assert_called_once()
    
    def test_get_book_not_found(self):
        """Тест получения несуществующей книги."""
        # Настраиваем моки для возврата None
        mock_first = MagicMock(return_value=None)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        result = BookCRUD.get_book(self.mock_db, 999)
        assert result is None
    
    # Тесты для get_books
    def test_get_books_all(self):
        """Тест получения всех книг."""
        # Создаем тестовые книги
        books = [
            models.Book(id=1, title="Book 1", author="Author 1", isbn="1111111111111"),
            models.Book(id=2, title="Book 2", author="Author 2", isbn="2222222222222"),
            models.Book(id=3, title="Book 3", author="Author 3", isbn="3333333333333"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_limit = MagicMock()
        mock_limit.all = mock_all
        mock_offset = MagicMock()
        mock_offset.limit.return_value = mock_limit
        mock_query = MagicMock()
        mock_query.offset.return_value = mock_offset
        self.mock_db.query.return_value = mock_query
        
        # Вызываем метод
        result = BookCRUD.get_books(self.mock_db)
        
        # Проверяем результат
        assert len(result) == 3
        assert all(isinstance(book, models.Book) for book in result)
        
        # Проверяем вызовы с дефолтными параметрами
        mock_query.offset.assert_called_once_with(0)
        mock_offset.limit.assert_called_once_with(100)
    
    def test_get_books_with_filters_title(self):
        """Тест получения книг с фильтром по названию."""
        books = [
            models.Book(id=1, title="Python Programming", author="Author 1", isbn="1111111111111"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_limit = MagicMock()
        mock_limit.all = mock_all
        mock_offset = MagicMock()
        mock_offset.limit.return_value = mock_limit
        
        mock_filter = MagicMock()
        mock_filter.offset.return_value = mock_offset
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем фильтр
        filters = schemas.BookFilter(title="Python")
        
        # Вызываем метод
        result = BookCRUD.get_books(self.mock_db, filters=filters)
        
        # Проверяем результат
        assert len(result) == 1
        assert "Python" in result[0].title
    
    def test_get_books_with_filters_author(self):
        """Тест получения книг с фильтром по автору."""
        books = [
            models.Book(id=1, title="Book 1", author="John Doe", isbn="1111111111111"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_limit = MagicMock()
        mock_limit.all = mock_all
        mock_offset = MagicMock()
        mock_offset.limit.return_value = mock_limit
        
        mock_filter = MagicMock()
        mock_filter.offset.return_value = mock_offset
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем фильтр
        filters = schemas.BookFilter(author="John")
        
        # Вызываем метод
        result = BookCRUD.get_books(self.mock_db, filters=filters)
        
        # Проверяем результат
        assert len(result) == 1
        assert "John" in result[0].author
    
    def test_get_books_with_filters_genre(self):
        """Тест получения книг с фильтром по жанру."""
        books = [
            models.Book(id=1, title="Book 1", author="Author 1", genre="Fiction", isbn="1111111111111"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_limit = MagicMock()
        mock_limit.all = mock_all
        mock_offset = MagicMock()
        mock_offset.limit.return_value = mock_limit
        
        mock_filter = MagicMock()
        mock_filter.offset.return_value = mock_offset
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем фильтр
        filters = schemas.BookFilter(genre="Fiction")
        
        # Вызываем метод
        result = BookCRUD.get_books(self.mock_db, filters=filters)
        
        # Проверяем результат
        assert len(result) == 1
        assert result[0].genre == "Fiction"
    
    def test_get_books_with_filters_available_only(self):
        """Тест получения книг с фильтром только доступные."""
        books = [
            models.Book(id=1, title="Book 1", author="Author 1", available_copies=3, isbn="1111111111111"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_limit = MagicMock()
        mock_limit.all = mock_all
        mock_offset = MagicMock()
        mock_offset.limit.return_value = mock_limit
        
        mock_filter = MagicMock()
        mock_filter.offset.return_value = mock_offset
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем фильтр
        filters = schemas.BookFilter(available_only=True)
        
        # Вызываем метод
        result = BookCRUD.get_books(self.mock_db, filters=filters)
        
        # Проверяем результат
        assert len(result) == 1
        assert result[0].available_copies > 0
    
    def test_get_books_with_pagination(self):
        """Тест получения книг с пагинацией."""
        books = [
            models.Book(id=1, title="Book 1", author="Author 1", isbn="1111111111111"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_limit = MagicMock()
        mock_limit.all = mock_all
        mock_offset = MagicMock()
        mock_offset.limit.return_value = mock_limit
        mock_query = MagicMock()
        mock_query.offset.return_value = mock_offset
        self.mock_db.query.return_value = mock_query
        
        # Вызываем метод с пагинацией
        result = BookCRUD.get_books(self.mock_db, skip=10, limit=5)
        
        # Проверяем результат
        assert len(result) == 1
        mock_query.offset.assert_called_once_with(10)
        mock_offset.limit.assert_called_once_with(5)
    
    # Тесты для get_book_by_isbn
    def test_get_book_by_isbn_found(self):
        """Тест получения книги по ISBN."""
        book = models.Book(
            id=1,
            title="Test Book",
            author="Test Author",
            isbn="1234567890123",
            total_copies=5,
            available_copies=5
        )
        
        # Настраиваем моки
        mock_first = MagicMock(return_value=book)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Вызываем метод
        result = BookCRUD.get_book_by_isbn(self.mock_db, "1234567890123")
        
        # Проверяем результат
        assert result is not None
        assert result.isbn == "1234567890123"
    
    def test_get_book_by_isbn_not_found(self):
        """Тест получения книги по несуществующему ISBN."""
        # Настраиваем моки для возврата None
        mock_first = MagicMock(return_value=None)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        result = BookCRUD.get_book_by_isbn(self.mock_db, "9999999999999")
        assert result is None
    
    # Тесты для search_books
    def test_search_books_by_title(self):
        """Тест поиска книг по названию."""
        books = [
            models.Book(id=1, title="Python Programming", author="Author 1", isbn="1111111111111"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_filter = MagicMock()
        mock_filter.all = mock_all
        
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем объект поиска
        search = schemas.BookSearch(
            query="Python",
            search_in=["title"]
        )
        
        # Вызываем метод
        result = BookCRUD.search_books(self.mock_db, search)
        
        # Проверяем результат
        assert len(result) == 1
        assert "Python" in result[0].title
    
    def test_search_books_by_author(self):
        """Тест поиска книг по автору."""
        books = [
            models.Book(id=1, title="Book 1", author="John Doe", isbn="1111111111111"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_filter = MagicMock()
        mock_filter.all = mock_all
        
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем объект поиска
        search = schemas.BookSearch(
            query="John",
            search_in=["author"]
        )
        
        # Вызываем метод
        result = BookCRUD.search_books(self.mock_db, search)
        
        # Проверяем результат
        assert len(result) == 1
        assert "John" in result[0].author
    
    def test_search_books_by_description(self):
        """Тест поиска книг по описанию."""
        books = [
            models.Book(
                id=1, 
                title="Book 1", 
                author="Author 1", 
                description="A book about Python programming",
                isbn="1111111111111"
            ),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_filter = MagicMock()
        mock_filter.all = mock_all
        
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем объект поиска
        search = schemas.BookSearch(
            query="programming",
            search_in=["description"]
        )
        
        # Вызываем метод
        result = BookCRUD.search_books(self.mock_db, search)
        
        # Проверяем результат
        assert len(result) == 1
        assert "programming" in result[0].description.lower()
    
    def test_search_books_multiple_fields(self):
        """Тест поиска книг по нескольким полям."""
        books = [
            models.Book(id=1, title="Python Book", author="Author 1", isbn="1111111111111"),
            models.Book(id=2, title="Another Book", author="Python Fan", isbn="2222222222222"),
        ]
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=books)
        mock_filter = MagicMock()
        mock_filter.all = mock_all
        
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем объект поиска
        search = schemas.BookSearch(
            query="Python",
            search_in=["title", "author"]
        )
        
        # Вызываем метод
        result = BookCRUD.search_books(self.mock_db, search)
        
        # Проверяем результат
        assert len(result) == 2
    
    def test_search_books_no_results(self):
        """Тест поиска книг без результатов."""
        # Настраиваем моки для пустого результата
        mock_all = MagicMock(return_value=[])
        mock_filter = MagicMock()
        mock_filter.all = mock_all
        
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Создаем объект поиска
        search = schemas.BookSearch(
            query="Nonexistent",
            search_in=["title", "author", "description"]
        )
        
        # Вызываем метод
        result = BookCRUD.search_books(self.mock_db, search)
        
        # Проверяем результат
        assert len(result) == 0
    
    # Тесты для create_book
    def test_create_book_success(self):
        """Тест успешного создания книги."""
        # Создаем моки
        self.mock_db.add = MagicMock()
        self.mock_db.commit = MagicMock()
        self.mock_db.refresh = MagicMock()
        
        # Создаем данные для книги
        book_data = schemas.BookCreate(
            title="New Book",
            author="New Author",
            isbn="1234567890123",
            year_published=2023,
            genre="Fiction",
            description="A new book",
            total_copies=10
        )
        
        # Вызываем метод
        result = BookCRUD.create_book(self.mock_db, book_data)
        
        # Проверяем что методы были вызваны
        self.mock_db.add.assert_called_once()
        self.mock_db.commit.assert_called_once()
        self.mock_db.refresh.assert_called_once()
        
        # Проверяем что объект книги был создан с правильными данными
        book_arg = self.mock_db.add.call_args[0][0]
        assert isinstance(book_arg, models.Book)
        assert book_arg.title == "New Book"
        assert book_arg.author == "New Author"
        assert book_arg.isbn == "1234567890123"
        assert book_arg.total_copies == 10
        assert book_arg.available_copies == 10
    
    # Тесты для update_book
    def test_update_book_success(self):
        """Тест успешного обновления книги."""
        # Создаем существующую книгу
        existing_book = models.Book(
            id=1,
            title="Old Title",
            author="Old Author",
            isbn="1111111111111",
            total_copies=5,
            available_copies=3,
            created_at=self.now
        )
        
        # Настраиваем моки для получения книги
        mock_first = MagicMock(return_value=existing_book)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Моки для операций обновления
        self.mock_db.commit = MagicMock()
        self.mock_db.refresh = MagicMock()
        
        # Данные для обновления
        update_data = schemas.BookUpdate(
            title="Updated Title",
            total_copies=10
        )
        
        # Вызываем метод
        result = BookCRUD.update_book(self.mock_db, 1, update_data)
        
        # Проверяем результат
        assert result is not None
        assert result.title == "Updated Title"
        assert result.total_copies == 10
        assert result.available_copies == 8  # 3 + (10 - 5) = 8
        
        # Проверяем вызовы
        self.mock_db.commit.assert_called_once()
        self.mock_db.refresh.assert_called_once_with(existing_book)
    
    def test_update_book_increase_copies(self):
        """Тест обновления книги с увеличением количества копий."""
        existing_book = models.Book(
            id=1,
            title="Book",
            author="Author",
            isbn="1111111111111",
            total_copies=5,
            available_copies=2,  # 3 арендованы
            created_at=self.now
        )
        
        # Настраиваем моки
        mock_first = MagicMock(return_value=existing_book)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        self.mock_db.commit = MagicMock()
        self.mock_db.refresh = MagicMock()
        
        # Увеличиваем total_copies
        update_data = schemas.BookUpdate(total_copies=8)
        
        # Вызываем метод
        result = BookCRUD.update_book(self.mock_db, 1, update_data)
        
        # Проверяем результат
        assert result.total_copies == 8
        assert result.available_copies == 5  # 2 + (8 - 5) = 5
    
    def test_update_book_decrease_copies(self):
        """Тест обновления книги с уменьшением количества копий."""
        existing_book = models.Book(
            id=1,
            title="Book",
            author="Author",
            isbn="1111111111111",
            total_copies=10,
            available_copies=7,  # 3 арендованы
            created_at=self.now
        )
        
        # Настраиваем моки
        mock_first = MagicMock(return_value=existing_book)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        self.mock_db.commit = MagicMock()
        self.mock_db.refresh = MagicMock()
        
        # Уменьшаем total_copies
        update_data = schemas.BookUpdate(total_copies=6)
        
        # Вызываем метод
        result = BookCRUD.update_book(self.mock_db, 1, update_data)
        
        # Проверяем результат
        assert result.total_copies == 6
        assert result.available_copies == 3  # 7 + (6 - 10) = 3
    
    def test_update_book_not_found(self):
        """Тест обновления несуществующей книги."""
        # Настраиваем моки для возврата None
        mock_first = MagicMock(return_value=None)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        # Данные для обновления
        update_data = schemas.BookUpdate(title="New Title")
        
        # Вызываем метод
        result = BookCRUD.update_book(self.mock_db, 999, update_data)
        
        # Проверяем результат
        assert result is None
    
    def test_update_book_partial_data(self):
        """Тест обновления книги с частичными данными."""
        existing_book = models.Book(
            id=1,
            title="Old Title",
            author="Old Author",
            isbn="1111111111111",
            total_copies=5,
            available_copies=5,
            created_at=self.now
        )
        
        # Настраиваем моки
        mock_first = MagicMock(return_value=existing_book)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        self.mock_db.commit = MagicMock()
        self.mock_db.refresh = MagicMock()
        
        # Обновляем только заголовок
        update_data = schemas.BookUpdate(title="New Title")
        
        # Вызываем метод
        result = BookCRUD.update_book(self.mock_db, 1, update_data)
        
        # Проверяем результат
        assert result.title == "New Title"
        assert result.author == "Old Author"  # Не изменился
        assert result.total_copies == 5  # Не изменился
    
    # Тесты для delete_book
    def test_delete_book_success(self):
        """Тест успешного удаления книги."""
        # Создаем книгу для удаления
        book_to_delete = models.Book(
            id=1,
            title="Book to Delete",
            author="Author",
            isbn="1111111111111",
            total_copies=5,
            available_copies=5
        )
        
        # Настраиваем моки
        mock_first = MagicMock(return_value=book_to_delete)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        self.mock_db.delete = MagicMock()
        self.mock_db.commit = MagicMock()
        
        # Вызываем метод
        result = BookCRUD.delete_book(self.mock_db, 1)
        
        # Проверяем результат
        assert result is not None
        assert result.id == 1
        assert result.title == "Book to Delete"
        
        # Проверяем вызовы
        self.mock_db.delete.assert_called_once_with(book_to_delete)
        self.mock_db.commit.assert_called_once()
    
    def test_delete_book_not_found(self):
        """Тест удаления несуществующей книги."""
        # Настраиваем моки для возврата None
        mock_first = MagicMock(return_value=None)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        self.mock_db.delete = MagicMock()
        self.mock_db.commit = MagicMock()
        
        # Вызываем метод
        result = BookCRUD.delete_book(self.mock_db, 999)
        
        # Проверяем результат
        assert result is None
        self.mock_db.delete.assert_not_called()
        self.mock_db.commit.assert_not_called()
    
    def test_delete_book_with_rentals(self):
        """Тест удаления книги, которая может быть арендована."""
        # Создаем книгу с арендами (available_copies < total_copies)
        book_to_delete = models.Book(
            id=1,
            title="Book with Rentals",
            author="Author",
            isbn="1111111111111",
            total_copies=5,
            available_copies=2  # 3 арендованы
        )
        
        # Настраиваем моки
        mock_first = MagicMock(return_value=book_to_delete)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        self.mock_db.query.return_value = mock_query
        
        self.mock_db.delete = MagicMock()
        self.mock_db.commit = MagicMock()
        
        # Вызываем метод
        result = BookCRUD.delete_book(self.mock_db, 1)
        
        # Проверяем результат
        assert result is not None
        # Книга должна быть удалена даже если есть аренды
        self.mock_db.delete.assert_called_once_with(book_to_delete)


# Фикстуры для использования в других тестах
@pytest.fixture
def mock_db_session():
    """Фикстура для мока сессии базы данных."""
    return create_autospec(Session)


@pytest.fixture
def sample_book():
    """Фикстура с тестовой книгой."""
    return models.Book(
        id=1,
        title="Test Book",
        author="Test Author",
        isbn="1234567890123",
        year_published=2023,
        genre="Fiction",
        description="A test book",
        total_copies=10,
        available_copies=10,
        created_at=datetime.now()
    )


@pytest.fixture
def book_create_schema():
    """Фикстура со схемой создания книги."""
    return schemas.BookCreate(
        title="New Book",
        author="New Author",
        isbn="1234567890123",
        year_published=2023,
        genre="Science Fiction",
        description="A new book",
        total_copies=5
    )


@pytest.fixture
def book_update_schema():
    """Фикстура со схемой обновления книги."""
    return schemas.BookUpdate(
        title="Updated Title",
        total_copies=8
    )


# Пример интеграционного теста (если нужна реальная БД)
@pytest.fixture(scope="module")
def test_integration_db():
    """Фикстура для интеграционных тестов с реальной БД."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    
    # Используем БД в памяти для тестов
    engine = create_engine("sqlite:///:memory:")
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Создаем таблицы
    from app.models import Base
    Base.metadata.create_all(bind=engine)
    
    # Создаем сессию
    db = TestingSessionLocal()
    
    yield db
    
    # Очищаем после тестов
    db.rollback()
    db.close()


def test_integration_create_and_get_book(test_integration_db):
    """Интеграционный тест создания и получения книги."""
    # Создаем данные для книги
    book_data = schemas.BookCreate(
        title="Integration Test Book",
        author="Integration Author",
        isbn="9999999999999",
        total_copies=3
    )
    
    # Создаем книгу
    created_book = BookCRUD.create_book(test_integration_db, book_data)
    assert created_book is not None
    assert created_book.title == "Integration Test Book"
    assert created_book.available_copies == 3
    
    # Получаем книгу
    retrieved_book = BookCRUD.get_book(test_integration_db, created_book.id)
    assert retrieved_book is not None
    assert retrieved_book.id == created_book.id
    assert retrieved_book.title == created_book.title


if __name__ == "__main__":
    pytest.main([__file__, "-v"])