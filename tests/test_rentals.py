import pytest
from datetime import date, timedelta
from unittest.mock import MagicMock, patch, create_autospec
from sqlalchemy.orm import Session

from app import models, schemas
from app.crud.rental_crud import RentalCRUD


class TestRentalCRUD:
    """Тесты для класса RentalCRUD."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.today = date.today()
    
    def test_get_rental_found(self):
        """Тест получения существующей аренды."""
        # Создаем тестовый объект
        rental = models.Rental(
            id=1,
            user_id=1,
            book_id=1,
            borrow_date=self.today,
            due_date=self.today + timedelta(days=14),
            status="borrowed"
        )
        
        # Создаем мок сессии
        mock_db = create_autospec(Session)
        
        # Настраиваем цепочку вызовов: query().filter().first()
        mock_first = MagicMock(return_value=rental)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        mock_db.query.return_value = mock_query
        
        # Вызываем метод
        result = RentalCRUD.get_rental(mock_db, 1)
        
        # Проверяем результат
        assert result is not None
        assert result.id == 1
        assert result.user_id == 1
        assert result.book_id == 1
        
        # Проверяем вызовы
        mock_db.query.assert_called_once_with(models.Rental)
        mock_query.filter.assert_called_once()
        # Проверяем что фильтр был вызван с правильным условием
        call_args = mock_query.filter.call_args[0][0]
        assert hasattr(call_args, 'left')
        assert call_args.left.key == 'id'  # Проверяем что фильтр по id
    
    def test_get_rental_not_found(self):
        """Тест получения несуществующей аренды."""
        # Создаем мок сессии
        mock_db = create_autospec(Session)
        
        # Настраиваем цепочку вызовов для возврата None
        mock_first = MagicMock(return_value=None)
        mock_filter = MagicMock()
        mock_filter.first = mock_first
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        mock_db.query.return_value = mock_query
        
        result = RentalCRUD.get_rental(mock_db, 999)
        assert result is None
    
    def test_get_rentals_all(self):
        """Тест получения всех аренд."""
        # Создаем тестовые данные
        rentals = [
            models.Rental(id=1, user_id=1, book_id=1, status="borrowed"),
            models.Rental(id=2, user_id=2, book_id=2, status="borrowed"),
            models.Rental(id=3, user_id=1, book_id=3, status="returned")
        ]
        
        # Создаем мок сессии
        mock_db = create_autospec(Session)
        
        # Настраиваем цепочку вызовов: query().offset().limit().all()
        mock_all = MagicMock(return_value=rentals)
        mock_limit = MagicMock()
        mock_limit.all = mock_all
        mock_offset = MagicMock()
        mock_offset.limit.return_value = mock_limit
        mock_query = MagicMock()
        mock_query.offset.return_value = mock_offset
        mock_db.query.return_value = mock_query
        
        # Вызываем метод
        result = RentalCRUD.get_rentals(mock_db)
        
        # Проверяем результат
        assert len(result) == 3
        assert all(isinstance(r, models.Rental) for r in result)
        
        # Проверяем вызовы с дефолтными параметрами
        mock_query.offset.assert_called_once_with(0)
        mock_offset.limit.assert_called_once_with(100)
    
    def test_get_rentals_with_filters(self):
        """Тест получения аренд с фильтрами."""
        # Создаем тестовые данные
        rentals = [
            models.Rental(id=1, user_id=1, book_id=1, status="borrowed"),
            models.Rental(id=2, user_id=1, book_id=2, status="borrowed")
        ]
        
        # Создаем мок сессии
        mock_db = create_autospec(Session)
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=rentals)
        mock_limit = MagicMock()
        mock_limit.all = mock_all
        mock_offset = MagicMock()
        mock_offset.limit.return_value = mock_limit
        
        # Для фильтра создаем отдельную цепочку
        mock_filtered = MagicMock()
        mock_filtered.offset.return_value = mock_offset
        
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filtered
        mock_db.query.return_value = mock_query
        
        # Вызываем метод с фильтрами
        result = RentalCRUD.get_rentals(
            mock_db, 
            user_id=1, 
            skip=10, 
            limit=20
        )
        
        # Проверяем результат
        assert len(result) == 2
        assert all(r.user_id == 1 for r in result)
        
        # Проверяем вызовы с параметрами
        mock_query.filter.assert_called_once()
        mock_filtered.offset.assert_called_once_with(10)
        mock_offset.limit.assert_called_once_with(20)
    
    def test_get_active_rentals_by_user(self):
        """Тест получения активных аренд пользователя."""
        # Создаем тестовые данные
        rentals = [
            models.Rental(
                id=1, 
                user_id=1, 
                book_id=1, 
                status="borrowed", 
                return_date=None
            ),
            models.Rental(
                id=2, 
                user_id=1, 
                book_id=2, 
                status="overdue", 
                return_date=None
            ),
        ]
        
        # Создаем мок сессии
        mock_db = create_autospec(Session)
        
        # Настраиваем цепочку вызовов
        mock_all = MagicMock(return_value=rentals)
        mock_filter = MagicMock()
        mock_filter.all = mock_all
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_filter
        mock_db.query.return_value = mock_query
        
        # Вызываем метод
        result = RentalCRUD.get_active_rentals_by_user(mock_db, 1)
        
        # Проверяем результат
        assert len(result) == 2
        assert all(r.status in ["borrowed", "overdue"] for r in result)
        assert all(r.return_date is None for r in result)
    
    @patch('app.crud.rental_crud.RentalCRUD.get_rental')
    def test_extend_rental_success(self, mock_get_rental):
        """Тест успешного продления аренды."""
        mock_db = create_autospec(Session)
        mock_db.commit = MagicMock()
        
        # Создаем активную аренду
        original_due_date = self.today + timedelta(days=5)
        rental = models.Rental(
            id=1,
            user_id=1,
            book_id=1,
            borrow_date=self.today - timedelta(days=10),
            due_date=original_due_date,
            return_date=None,
            status="borrowed"
        )
        
        mock_get_rental.return_value = rental
        
        # Вызываем метод
        result = RentalCRUD.extend_rental(mock_db, 1, additional_days=7)
        
        # Проверяем результат
        assert result is not None
        assert result.due_date == original_due_date + timedelta(days=7)
        mock_db.commit.assert_called_once()
    
    @patch('app.crud.rental_crud.RentalCRUD.get_rental')
    def test_extend_rental_returned(self, mock_get_rental):
        """Тест продления возвращенной аренды."""
        mock_db = create_autospec(Session)
        
        # Создаем возвращенную аренду
        rental = models.Rental(
            id=1,
            user_id=1,
            book_id=1,
            borrow_date=self.today - timedelta(days=10),
            due_date=self.today - timedelta(days=3),
            return_date=self.today,
            status="returned"
        )
        
        mock_get_rental.return_value = rental
        
        with pytest.raises(ValueError, match="Cannot extend a returned rental"):
            RentalCRUD.extend_rental(mock_db, 1)
    
    @patch('app.crud.rental_crud.RentalCRUD.get_rental')
    def test_extend_rental_overdue(self, mock_get_rental):
        """Тест продления просроченной аренды."""
        mock_db = create_autospec(Session)
        
        # Создаем просроченную аренду
        rental = models.Rental(
            id=1,
            user_id=1,
            book_id=1,
            borrow_date=self.today - timedelta(days=20),
            due_date=self.today - timedelta(days=5),
            return_date=None,
            status="overdue"
        )
        
        mock_get_rental.return_value = rental
        
        with pytest.raises(ValueError, match="Cannot extend an overdue rental"):
            RentalCRUD.extend_rental(mock_db, 1)
    
    def test_update_rental_status(self):
        """Тест обновления статусов аренд."""
        mock_db = create_autospec(Session)
        mock_db.commit = MagicMock()
        
        # Создаем просроченную аренду
        overdue_rental = models.Rental(
            id=1,
            user_id=1,
            book_id=1,
            borrow_date=self.today - timedelta(days=20),
            due_date=self.today - timedelta(days=5),
            return_date=None,
            status="borrowed"  # Еще не помечена как просроченная
        )
        
        # Настраиваем моки для двух запросов
        mock_all1 = MagicMock(return_value=[overdue_rental])
        mock_filter1 = MagicMock(all=mock_all1)
        
        mock_all2 = MagicMock(return_value=[])
        mock_filter2 = MagicMock(all=mock_all2)
        
        mock_query = MagicMock()
        
        def filter_side_effect(*args):
            # Первый вызов filter возвращает просроченные аренды
            if mock_query.filter.call_count == 1:
                return mock_filter1
            # Второй вызов filter возвращает не просроченные
            else:
                return mock_filter2
        
        mock_query.filter.side_effect = filter_side_effect
        mock_db.query.return_value = mock_query
        
        # Вызываем метод
        with patch('app.crud.rental_crud.date') as mock_date:
            mock_date.today.return_value = self.today
            updated, overdue_count = RentalCRUD.update_rental_status(mock_db)
        
        # Проверяем результат
        assert updated == 1
        assert overdue_count == 1
        mock_db.commit.assert_called_once()
    
    @patch('app.crud.rental_crud.RentalCRUD.get_rental')
    def test_check_overdue_for_user(self, mock_get_rental):
        """Тест проверки просроченных аренд пользователя."""
        mock_db = create_autospec(Session)
        
        # Создаем просроченную аренду
        overdue_rental = models.Rental(
            id=1,
            user_id=1,
            book_id=1,
            borrow_date=self.today - timedelta(days=20),
            due_date=self.today - timedelta(days=5),
            return_date=None,
            status="borrowed"
        )
        
        # Настраиваем моки
        mock_all = MagicMock(return_value=[overdue_rental])
        mock_filter = MagicMock(all=mock_all)
        mock_query = MagicMock(filter=MagicMock(return_value=mock_filter))
        mock_db.query.return_value = mock_query
        
        # Вызываем метод
        with patch('app.crud.rental_crud.date') as mock_date:
            mock_date.today.return_value = self.today
            
            result = RentalCRUD.check_overdue_for_user(mock_db, 1)
        
        # Проверяем результат
        assert len(result) == 1
        assert result[0].user_id == 1
        assert result[0].due_date < self.today


# Альтернативный стиль с фикстурами
@pytest.fixture
def mock_db():
    """Фикстура для мока сессии базы данных."""
    return create_autospec(Session)


@pytest.fixture
def sample_rental():
    """Фикстура с тестовой арендой."""
    today = date.today()
    return models.Rental(
        id=1,
        user_id=1,
        book_id=1,
        borrow_date=today,
        due_date=today + timedelta(days=14),
        status="borrowed"
    )


@pytest.fixture
def rental_create_schema():
    """Фикстура со схемой создания аренды."""
    return schemas.RentalCreate(
        user_id=1,
        book_id=1
    )


# Пример тестов с использованием фикстур
def test_get_rental_with_fixture(mock_db, sample_rental):
    """Тест получения аренды с использованием фикстур."""
    # Настраиваем моки
    mock_first = MagicMock(return_value=sample_rental)
    mock_filter = MagicMock()
    mock_filter.first = mock_first
    mock_query = MagicMock()
    mock_query.filter.return_value = mock_filter
    mock_db.query.return_value = mock_query
    
    # Вызываем метод
    result = RentalCRUD.get_rental(mock_db, 1)
    
    # Проверяем результат
    assert result is sample_rental
    assert result.id == 1