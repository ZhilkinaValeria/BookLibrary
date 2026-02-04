from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
from datetime import date, datetime
from enum import Enum

class BookStatus(str, Enum):
    BORROWED = "borrowed"
    RETURNED = "returned"
    OVERDUE = "overdue"

# Базовые схемы
class BookBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    author: str = Field(..., min_length=1, max_length=100)
    isbn: str = Field(..., pattern=r'^\d{10}|\d{13}$')
    year_published: Optional[int] = Field(None, ge=1000, le=datetime.now().year)
    genre: Optional[str] = None
    description: Optional[str] = None
    total_copies: int = Field(1, ge=1)
    available_copies: Optional[int] = None
    
    @field_validator('available_copies')
    @classmethod
    def set_available_copies(cls, v, info):
        if v is None:
            total_copies = info.data.get('total_copies')
            if total_copies is not None:
                return total_copies
        return v

class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = None
    is_active: bool = True

class RentalBase(BaseModel):
    book_id: int
    user_id: int
    due_date: date

# Схемы для создания
class BookCreate(BookBase):
    pass

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

class RentalCreate(RentalBase):
    pass

# Схемы для обновления
class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    year_published: Optional[int] = None
    genre: Optional[str] = None
    description: Optional[str] = None
    total_copies: Optional[int] = None
    available_copies: Optional[int] = None

class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None

# Схемы для ответов
class BookResponse(BookBase):
    id: int
    available_copies: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserResponse(UserBase):
    id: int
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    is_active: bool = True
    is_superuser: bool = False
    created_at: datetime
    
    class Config:
        from_attributes = True

class RentalResponse(RentalBase):
    id: int
    borrow_date: date
    return_date: Optional[date]
    status: str
    
    class Config:
        from_attributes = True

# Детализированные схемы
class BookWithRentals(BookResponse):
    rentals: List[RentalResponse] = []

class UserWithRentals(UserResponse):
    rentals: List[RentalResponse] = []

# Схемы для фильтрации
class BookFilter(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    genre: Optional[str] = None
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    available_only: bool = False

# Схемы для поиска
class BookSearch(BaseModel):
    query: str
    search_in: List[str] = ["title", "author", "description"]

# Токены
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None