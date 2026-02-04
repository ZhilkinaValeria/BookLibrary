import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional, Tuple
from io import BytesIO
import base64
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
import warnings
warnings.filterwarnings('ignore')

# Настройка стилей графиков
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 12
plt.rcParams['axes.titlesize'] = 16
plt.rcParams['axes.labelsize'] = 14


def save_chart_to_base64(fig: plt.Figure) -> str:
    """
    Сохранить график в формате base64.
    
    Args:
        fig: Объект matplotlib Figure
        
    Returns:
        Строка base64 с изображением
    """
    buffer = BytesIO()
    fig.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close(fig)
    return f"data:image/png;base64,{image_base64}"


def create_popular_books_chart(
    db: Session,
    limit: int = 10,
    days: int = 30
) -> Tuple[plt.Figure, str]:
    """
    Создать график самых популярных книг.
    
    Args:
        db: Сессия базы данных
        limit: Количество книг для отображения
        days: Период в днях для анализа
        
    Returns:
        Кортеж (Figure, base64 изображение)
    """
    from app import models
    
    start_date = date.today() - timedelta(days=days)
    
    # Получаем данные о популярных книгах
    popular_books = (
        db.query(
            models.Book.title,
            models.Book.author,
            func.count(models.Rental.id).label('rental_count'),
            models.Book.available_copies,
            models.Book.total_copies
        )
        .join(models.Rental, models.Rental.book_id == models.Book.id)
        .filter(models.Rental.borrow_date >= start_date)
        .group_by(models.Book.id)
        .order_by(func.count(models.Rental.id).desc())
        .limit(limit)
        .all()
    )
    
    if not popular_books:
        # Создаем пустой график, если нет данных
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.text(0.5, 0.5, 'Нет данных за указанный период', 
                ha='center', va='center', fontsize=14)
        ax.set_title('Самые популярные книги')
        plt.tight_layout()
        return fig, save_chart_to_base64(fig)
    
    # Создаем DataFrame
    df = pd.DataFrame([
        {
            'title': f"{title[:30]}..." if len(title) > 30 else title,
            'author': author[:20] if author else 'Неизвестен',
            'rental_count': rental_count,
            'availability': f"{available_copies}/{total_copies}"
        }
        for title, author, rental_count, available_copies, total_copies in popular_books
    ])
    
    # Создаем график
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
    
    # График 1: Количество аренд
    bars = ax1.barh(range(len(df)), df['rental_count'], 
                    color=sns.color_palette('viridis', len(df)))
    ax1.set_yticks(range(len(df)))
    ax1.set_yticklabels(df['title'])
    ax1.set_xlabel('Количество аренд')
    ax1.set_title(f'Топ-{limit} самых популярных книг (последние {days} дней)')
    ax1.invert_yaxis()  # Самые популярные сверху
    
    # Добавляем значения на столбцы
    for i, (bar, count) in enumerate(zip(bars, df['rental_count'])):
        ax1.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2,
                f'{count}', va='center')
    
    # График 2: Доступность книг
    available = [int(x.split('/')[0]) for x in df['availability']]
    total = [int(x.split('/')[1]) for x in df['availability']]
    unavailable = [t - a for a, t in zip(available, total)]
    
    x = range(len(df))
    ax2.bar(x, available, label='Доступно', color='green', alpha=0.7)
    ax2.bar(x, unavailable, bottom=available, label='Арендовано', 
            color='red', alpha=0.7)
    
    ax2.set_xticks(x)
    ax2.set_xticklabels([f'Книга {i+1}' for i in x], rotation=45)
    ax2.set_ylabel('Количество копий')
    ax2.set_title('Доступность популярных книг')
    ax2.legend()
    
    plt.tight_layout()
    
    return fig, save_chart_to_base64(fig)


def create_genre_distribution_chart(db: Session) -> Tuple[plt.Figure, str]:
    """
    Создать круговую диаграмму распределения книг по жанрам.
    
    Args:
        db: Сессия базы данных
        
    Returns:
        Кортеж (Figure, base64 изображение)
    """
    from app import models
    
    # Получаем распределение по жанрам
    genre_dist = (
        db.query(
            models.Book.genre,
            func.count(models.Book.id).label('book_count'),
            func.sum(models.Book.total_copies).label('total_copies')
        )
        .filter(models.Book.genre.isnot(None))
        .group_by(models.Book.genre)
        .order_by(func.count(models.Book.id).desc())
        .all()
    )
    
    if not genre_dist:
        fig, ax = plt.subplots(figsize=(8, 8))
        ax.text(0.5, 0.5, 'Нет данных о жанрах', 
                ha='center', va='center', fontsize=14)
        ax.set_title('Распределение книг по жанрам')
        plt.tight_layout()
        return fig, save_chart_to_base64(fig)
    
    # Создаем DataFrame
    df = pd.DataFrame([
        {'genre': genre, 'book_count': count, 'total_copies': copies}
        for genre, count, copies in genre_dist
    ])
    
    # Объединяем мелкие жанры в "Другие"
    threshold = 0.05  # 5% порог
    total_books = df['book_count'].sum()
    df['percentage'] = df['book_count'] / total_books
    
    main_genres = df[df['percentage'] >= threshold].copy()
    other_genres = df[df['percentage'] < threshold]
    
    if not other_genres.empty:
        other_row = pd.DataFrame([{
            'genre': 'Другие',
            'book_count': other_genres['book_count'].sum(),
            'total_copies': other_genres['total_copies'].sum(),
            'percentage': other_genres['percentage'].sum()
        }])
        main_genres = pd.concat([main_genres, other_row], ignore_index=True)
    
    # Создаем график
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    
    # Круговая диаграмма 1: Количество книг
    colors = sns.color_palette('Set3', len(main_genres))
    wedges1, texts1, autotexts1 = ax1.pie(
        main_genres['book_count'],
        labels=main_genres['genre'],
        autopct=lambda pct: f'{pct:.1f}%\n({int(pct/100*total_books)})',
        startangle=90,
        colors=colors,
        pctdistance=0.85
    )
    
    # Улучшаем читаемость текста
    for text in texts1:
        text.set_fontsize(10)
    for autotext in autotexts1:
        autotext.set_fontsize(9)
        autotext.set_color('black')
    
    ax1.set_title('Распределение книг по жанрам\n(количество книг)')
    
    # Круговая диаграмма 2: Количество копий
    total_copies = main_genres['total_copies'].sum()
    wedges2, texts2, autotexts2 = ax2.pie(
        main_genres['total_copies'],
        labels=main_genres['genre'],
        autopct=lambda pct: f'{pct:.1f}%\n({int(pct/100*total_copies)})',
        startangle=90,
        colors=colors,
        pctdistance=0.85
    )
    
    for text in texts2:
        text.set_fontsize(10)
    for autotext in autotexts2:
        autotext.set_fontsize(9)
        autotext.set_color('black')
    
    ax2.set_title('Распределение книг по жанрам\n(количество копий)')
    
    plt.tight_layout()
    
    return fig, save_chart_to_base64(fig)


def create_rental_trend_chart(
    db: Session,
    days: int = 30
) -> Tuple[plt.Figure, str]:
    """
    Создать график трендов аренд по дням.
    
    Args:
        db: Сессия базы данных
        days: Количество дней для анализа
        
    Returns:
        Кортеж (Figure, base64 изображение)
    """
    from app import models
    
    start_date = date.today() - timedelta(days=days)
    
    # Получаем данные по дням
    daily_stats = (
        db.query(
            func.date(models.Rental.borrow_date).label('date'),
            func.count(models.Rental.id).label('rental_count'),
            func.sum(
                func.case((models.Rental.status == 'returned', 1), else_=0)
            ).label('returned_count'),
            func.sum(
                func.case((models.Rental.status == 'overdue', 1), else_=0)
            ).label('overdue_count')
        )
        .filter(models.Rental.borrow_date >= start_date)
        .group_by(func.date(models.Rental.borrow_date))
        .order_by(func.date(models.Rental.borrow_date))
        .all()
    )
    
    if not daily_stats:
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.text(0.5, 0.5, 'Нет данных об арендах за указанный период', 
                ha='center', va='center', fontsize=14)
        ax.set_title('Тренд аренд книг')
        plt.tight_layout()
        return fig, save_chart_to_base64(fig)
    
    # Создаем DataFrame
    df = pd.DataFrame([
        {
            'date': pd.to_datetime(date),
            'rental_count': rental_count,
            'returned_count': returned_count or 0,
            'overdue_count': overdue_count or 0,
            'active_rentals': rental_count - (returned_count or 0)
        }
        for date, rental_count, returned_count, overdue_count in daily_stats
    ])
    
    # Заполняем пропущенные даты
    date_range = pd.date_range(start=start_date, end=date.today())
    df_full = pd.DataFrame({'date': date_range})
    df = pd.merge(df_full, df, on='date', how='left').fillna(0)
    
    # Создаем график
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
    
    # График 1: Общее количество аренд и возвратов
    ax1.plot(df['date'], df['rental_count'], 
             label='Новые аренды', marker='o', linewidth=2, color='blue')
    ax1.plot(df['date'], df['returned_count'], 
             label='Возвраты', marker='s', linewidth=2, color='green')
    
    ax1.fill_between(df['date'], df['rental_count'], alpha=0.3, color='blue')
    ax1.fill_between(df['date'], df['returned_count'], alpha=0.3, color='green')
    
    ax1.set_xlabel('Дата')
    ax1.set_ylabel('Количество')
    ax1.set_title(f'Динамика аренд и возвратов (последние {days} дней)')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Форматирование дат на оси X
    fig.autofmt_xdate(rotation=45)
    
    # График 2: Активные и просроченные аренды
    bar_width = 0.35
    x = range(len(df))
    
    ax2.bar(x, df['active_rentals'], bar_width, 
            label='Активные аренды', color='orange', alpha=0.7)
    ax2.bar([i + bar_width for i in x], df['overdue_count'], bar_width,
            label='Просроченные', color='red', alpha=0.7)
    
    ax2.set_xlabel('Дни')
    ax2.set_ylabel('Количество')
    ax2.set_title('Активные и просроченные аренды')
    ax2.set_xticks([i + bar_width/2 for i in x])
    ax2.set_xticklabels([d.strftime('%d.%m') for d in df['date']], rotation=45)
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Добавляем средние линии
    mean_active = df['active_rentals'].mean()
    mean_overdue = df['overdue_count'].mean()
    
    ax2.axhline(y=mean_active, color='orange', linestyle='--', alpha=0.5)
    ax2.axhline(y=mean_overdue, color='red', linestyle='--', alpha=0.5)
    
    ax2.text(len(df) - 1, mean_active, f'Среднее: {mean_active:.1f}', 
             color='orange', va='bottom')
    ax2.text(len(df) - 1, mean_overdue, f'Среднее: {mean_overdue:.1f}', 
             color='red', va='bottom')
    
    plt.tight_layout()
    
    return fig, save_chart_to_base64(fig)


def create_user_activity_chart(
    db: Session,
    top_n: int = 10,
    days: int = 30
) -> Tuple[plt.Figure, str]:
    """
    Создать график активности пользователей.
    
    Args:
        db: Сессия базы данных
        top_n: Количество пользователей для отображения
        days: Период в днях для анализа
        
    Returns:
        Кортеж (Figure, base64 изображение)
    """
    from app import models
    
    start_date = date.today() - timedelta(days=days)
    
    # Получаем данные об активности пользователей
    user_activity = (
        db.query(
            models.User.username,
            func.count(models.Rental.id).label('rental_count'),
            func.avg(
                func.julianday(models.Rental.return_date or date.today()) -
                func.julianday(models.Rental.borrow_date)
            ).label('avg_rental_days'),
            func.sum(
                func.case((models.Rental.status == 'overdue', 1), else_=0)
            ).label('overdue_count')
        )
        .join(models.Rental, models.Rental.user_id == models.User.id)
        .filter(models.Rental.borrow_date >= start_date)
        .group_by(models.User.id)
        .order_by(func.count(models.Rental.id).desc())
        .limit(top_n)
        .all()
    )
    
    if not user_activity:
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.text(0.5, 0.5, 'Нет данных об активности пользователей', 
                ha='center', va='center', fontsize=14)
        ax.set_title('Активность пользователей')
        plt.tight_layout()
        return fig, save_chart_to_base64(fig)
    
    # Создаем DataFrame
    df = pd.DataFrame([
        {
            'username': username[:15] if username else 'Неизвестен',
            'rental_count': rental_count,
            'avg_rental_days': round(avg_days, 2) if avg_days else 0,
            'overdue_count': overdue_count or 0,
            'overdue_rate': (overdue_count or 0) / rental_count if rental_count > 0 else 0
        }
        for username, rental_count, avg_days, overdue_count in user_activity
    ])
    
    # Создаем график
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    
    # График 1: Количество аренд
    colors1 = plt.cm.viridis(np.linspace(0.2, 0.8, len(df)))
    bars1 = ax1.barh(df['username'], df['rental_count'], color=colors1)
    ax1.set_xlabel('Количество аренд')
    ax1.set_title(f'Топ-{top_n} самых активных пользователей\n(последние {days} дней)')
    ax1.invert_yaxis()
    
    # Добавляем значения на столбцы
    for bar, count in zip(bars1, df['rental_count']):
        ax1.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2,
                f'{count}', va='center')
    
    # График 2: Среднее время аренды и просрочки
    x = range(len(df))
    width = 0.35
    
    bars2_avg = ax2.bar(x, df['avg_rental_days'], width, 
                        label='Ср. время аренды (дни)', color='blue', alpha=0.7)
    bars2_overdue = ax2.bar([i + width for i in x], df['overdue_count'], width,
                           label='Просрочки', color='red', alpha=0.7)
    
    ax2.set_xlabel('Пользователи')
    ax2.set_ylabel('Значения')
    ax2.set_title('Статистика по пользователям')
    ax2.set_xticks([i + width/2 for i in x])
    ax2.set_xticklabels(df['username'], rotation=45, ha='right')
    ax2.legend()
    
    # Добавляем процент просрочек
    ax2_right = ax2.twinx()
    line_overdue_rate = ax2_right.plot(x, df['overdue_rate'] * 100, 
                                       'g--', marker='o', label='% просрочек')
    ax2_right.set_ylabel('Процент просрочек (%)', color='green')
    ax2_right.tick_params(axis='y', labelcolor='green')
    
    # Объединяем легенды
    lines, labels = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_right.get_legend_handles_labels()
    ax2_right.legend(lines + lines2, labels + labels2, loc='upper left')
    
    plt.tight_layout()
    
    return fig, save_chart_to_base64(fig)


def create_monthly_rental_chart(db: Session, months: int = 12) -> Tuple[plt.Figure, str]:
    """
    Создать график аренд по месяцам.
    
    Args:
        db: Сессия базы данных
        months: Количество месяцев для анализа
        
    Returns:
        Кортеж (Figure, base64 изображение)
    """
    from app import models
    
    # Получаем данные по месяцам
    monthly_stats = (
        db.query(
            extract('year', models.Rental.borrow_date).label('year'),
            extract('month', models.Rental.borrow_date).label('month'),
            func.count(models.Rental.id).label('rental_count'),
            func.avg(
                func.julianday(models.Rental.return_date or date.today()) -
                func.julianday(models.Rental.borrow_date)
            ).label('avg_duration')
        )
        .group_by('year', 'month')
        .order_by('year', 'month')
        .limit(months)
        .all()
    )
    
    if not monthly_stats:
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.text(0.5, 0.5, 'Нет данных об арендах', 
                ha='center', va='center', fontsize=14)
        ax.set_title('Аренды по месяцам')
        plt.tight_layout()
        return fig, save_chart_to_base64(fig)
    
    # Создаем DataFrame
    df = pd.DataFrame([
        {
            'period': f"{int(year)}-{int(month):02d}",
            'rental_count': rental_count,
            'avg_duration': round(avg_duration, 2) if avg_duration else 0
        }
        for year, month, rental_count, avg_duration in monthly_stats
    ])
    
    # Создаем график
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
    
    # График 1: Количество аренд по месяцам
    bars = ax1.bar(df['period'], df['rental_count'], 
                   color=plt.cm.coolwarm(np.linspace(0, 1, len(df))))
    ax1.set_xlabel('Месяц')
    ax1.set_ylabel('Количество аренд')
    ax1.set_title('Количество аренд по месяцам')
    ax1.tick_params(axis='x', rotation=45)
    
    # Добавляем значения на столбцы
    for bar, count in zip(bars, df['rental_count']):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                f'{count}', ha='center', va='bottom')
    
    # График 2: Средняя продолжительность аренды
    ax2.plot(df['period'], df['avg_duration'], 
             marker='o', linewidth=2, color='green')
    ax2.fill_between(df['period'], df['avg_duration'], alpha=0.3, color='green')
    
    ax2.set_xlabel('Месяц')
    ax2.set_ylabel('Средняя продолжительность (дни)')
    ax2.set_title('Средняя продолжительность аренды по месяцам')
    ax2.tick_params(axis='x', rotation=45)
    ax2.grid(True, alpha=0.3)
    
    # Добавляем линию тренда
    if len(df) > 1:
        x = range(len(df))
        z = np.polyfit(x, df['avg_duration'], 1)
        p = np.poly1d(z)
        ax2.plot(df['period'], p(x), "r--", alpha=0.5, label='Тренд')
        ax2.legend()
    
    plt.tight_layout()
    
    return fig, save_chart_to_base64(fig)


def create_book_age_distribution_chart(db: Session) -> Tuple[plt.Figure, str]:
    """
    Создать гистограмму распределения книг по годам издания.
    
    Args:
        db: Сессия базы данных
        
    Returns:
        Кортеж (Figure, base64 изображение)
    """
    from app import models
    
    # Получаем годы издания книг
    book_years = (
        db.query(models.Book.year_published)
        .filter(models.Book.year_published.isnot(None))
        .all()
    )
    
    if not book_years:
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.text(0.5, 0.5, 'Нет данных о годах издания', 
                ha='center', va='center', fontsize=14)
        ax.set_title('Распределение книг по годам издания')
        plt.tight_layout()
        return fig, save_chart_to_base64(fig)
    
    years = [year for (year,) in book_years]
    current_year = datetime.now().year
    
    # Создаем DataFrame
    df = pd.DataFrame({'year': years})
    df['age'] = current_year - df['year']
    
    # Определяем интервалы
    bins = [0, 5, 10, 20, 50, 100, 500]
    labels = ['0-5 лет', '6-10 лет', '11-20 лет', '21-50 лет', '51-100 лет', '>100 лет']
    
    df['age_group'] = pd.cut(df['age'], bins=bins, labels=labels, right=False)
    
    # Создаем график
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
    
    # График 1: Гистограмма по годам
    n_bins = min(20, len(set(years)))
    ax1.hist(years, bins=n_bins, edgecolor='black', alpha=0.7, color='steelblue')
    ax1.set_xlabel('Год издания')
    ax1.set_ylabel('Количество книг')
    ax1.set_title('Распределение книг по годам издания')
    ax1.grid(True, alpha=0.3)
    
    # Добавляем вертикальную линию для медианы
    median_year = np.median(years)
    ax1.axvline(x=median_year, color='red', linestyle='--', 
                label=f'Медиана: {int(median_year)}')
    ax1.legend()
    
    # График 2: Круговая диаграмма по возрастным группам
    age_counts = df['age_group'].value_counts().sort_index()
    colors = plt.cm.PuBu(np.linspace(0.4, 0.8, len(age_counts)))
    
    wedges, texts, autotexts = ax2.pie(
        age_counts.values,
        labels=age_counts.index,
        autopct='%1.1f%%',
        startangle=90,
        colors=colors,
        pctdistance=0.85
    )
    
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')
    
    ax2.set_title('Распределение книг по возрастным группам')
    
    plt.tight_layout()
    
    return fig, save_chart_to_base64(fig)


def create_author_popularity_chart(db: Session, top_n: int = 15) -> Tuple[plt.Figure, str]:
    """
    Создать график популярности авторов.
    
    Args:
        db: Сессия базы данных
        top_n: Количество авторов для отображения
        
    Returns:
        Кортеж (Figure, base64 изображение)
    """
    from app import models
    
    # Получаем данные об авторах
    author_stats = (
        db.query(
            models.Book.author,
            func.count(models.Book.id).label('book_count'),
            func.sum(models.Book.total_copies).label('total_copies'),
            func.count(models.Rental.id).label('rental_count')
        )
        .outerjoin(models.Rental, models.Rental.book_id == models.Book.id)
        .filter(models.Book.author.isnot(None))
        .group_by(models.Book.author)
        .order_by(func.count(models.Rental.id).desc())
        .limit(top_n)
        .all()
    )
    
    if not author_stats:
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.text(0.5, 0.5, 'Нет данных об авторах', 
                ha='center', va='center', fontsize=14)
        ax.set_title('Популярность авторов')
        plt.tight_layout()
        return fig, save_chart_to_base64(fig)
    
    # Создаем DataFrame
    df = pd.DataFrame([
        {
            'author': author[:25] if author else 'Неизвестен',
            'book_count': book_count,
            'total_copies': total_copies or 0,
            'rental_count': rental_count or 0,
            'popularity_score': (rental_count or 0) / (total_copies or 1)
        }
        for author, book_count, total_copies, rental_count in author_stats
    ])
    
    # Создаем график
    fig, ax = plt.subplots(figsize=(14, 8))
    
    x = range(len(df))
    width = 0.25
    
    bars1 = ax.bar([i - width for i in x], df['book_count'], width,
                   label='Количество книг', color='blue', alpha=0.7)
    bars2 = ax.bar(x, df['total_copies'], width,
                   label='Общее количество копий', color='green', alpha=0.7)
    bars3 = ax.bar([i + width for i in x], df['rental_count'], width,
                   label='Количество аренд', color='orange', alpha=0.7)
    
    ax.set_xlabel('Авторы')
    ax.set_ylabel('Количество')
    ax.set_title(f'Топ-{top_n} самых популярных авторов')
    ax.set_xticks(x)
    ax.set_xticklabels(df['author'], rotation=45, ha='right')
    ax.legend()
    
    # Добавляем ось справа для показателя популярности
    ax2 = ax.twinx()
    line_popularity = ax2.plot(x, df['popularity_score'], 
                               'r--', marker='o', linewidth=2, label='Индекс популярности')
    ax2.set_ylabel('Индекс популярности', color='red')
    ax2.tick_params(axis='y', labelcolor='red')
    
    # Объединяем легенды
    lines, labels = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, labels + labels2, loc='upper left')
    
    plt.tight_layout()
    
    return fig, save_chart_to_base64(fig)


def create_comprehensive_dashboard(db: Session, days: int = 30) -> Dict[str, str]:
    """
    Создать комплексную панель с несколькими графиками.
    
    Args:
        db: Сессия базы данных
        days: Период в днях для анализа
        
    Returns:
        Словарь с base64 изображениями всех графиков
    """
    dashboard = {}
    
    try:
        # 1. Популярные книги
        _, popular_books_img = create_popular_books_chart(db, limit=10, days=days)
        dashboard['popular_books'] = popular_books_img
    except Exception as e:
        dashboard['popular_books'] = f"Ошибка: {str(e)}"
    
    try:
        # 2. Распределение по жанрам
        _, genre_dist_img = create_genre_distribution_chart(db)
        dashboard['genre_distribution'] = genre_dist_img
    except Exception as e:
        dashboard['genre_distribution'] = f"Ошибка: {str(e)}"
    
    try:
        # 3. Тренд аренд
        _, rental_trend_img = create_rental_trend_chart(db, days=days)
        dashboard['rental_trend'] = rental_trend_img
    except Exception as e:
        dashboard['rental_trend'] = f"Ошибка: {str(e)}"
    
    try:
        # 4. Активность пользователей
        _, user_activity_img = create_user_activity_chart(db, top_n=10, days=days)
        dashboard['user_activity'] = user_activity_img
    except Exception as e:
        dashboard['user_activity'] = f"Ошибка: {str(e)}"
    
    try:
        # 5. Популярность авторов
        _, author_popularity_img = create_author_popularity_chart(db, top_n=10)
        dashboard['author_popularity'] = author_popularity_img
    except Exception as e:
        dashboard['author_popularity'] = f"Ошибка: {str(e)}"
    
    try:
        # 6. Распределение по годам
        _, book_age_img = create_book_age_distribution_chart(db)
        dashboard['book_age_distribution'] = book_age_img
    except Exception as e:
        dashboard['book_age_distribution'] = f"Ошибка: {str(e)}"
    
    return dashboard


def generate_dataframe_report(db: Session, report_type: str = "overview") -> pd.DataFrame:
    """
    Создать отчет в виде DataFrame.
    
    Args:
        db: Сессия базы данных
        report_type: Тип отчета ("overview", "rentals", "users", "books")
        
    Returns:
        DataFrame с отчетом
    """
    from app import models
    
    if report_type == "overview":
        # Общий отчет
        reports = []
        
        # Статистика книг
        book_stats = (
            db.query(
                func.count(models.Book.id).label('total_books'),
                func.sum(models.Book.total_copies).label('total_copies'),
                func.sum(models.Book.available_copies).label('available_copies')
            ).first()
        )
        
        reports.append({
            'Показатель': 'Книги',
            'Значение': f"{book_stats.total_books} / {book_stats.total_copies}",
            'Описание': 'Всего книг / Всего копий'
        })
        
        reports.append({
            'Показатель': 'Доступность',
            'Значение': f"{book_stats.available_copies or 0}",
            'Описание': 'Доступные копии'
        })
        
        # Статистика пользователей
        user_stats = (
            db.query(
                func.count(models.User.id).label('total_users'),
                func.sum(func.cast(models.User.is_active, sa.Integer)).label('active_users')
            ).first()
        )
        
        reports.append({
            'Показатель': 'Пользователи',
            'Значение': f"{user_stats.total_users}",
            'Описание': 'Всего пользователей'
        })
        
        reports.append({
            'Показатель': 'Активные',
            'Значение': f"{user_stats.active_users or 0}",
            'Описание': 'Активные пользователи'
        })
        
        # Статистика аренд
        rental_stats = (
            db.query(
                func.count(models.Rental.id).label('total_rentals'),
                func.sum(
                    func.case((models.Rental.status == 'borrowed', 1), else_=0)
                ).label('active_rentals'),
                func.sum(
                    func.case((models.Rental.status == 'overdue', 1), else_=0)
                ).label('overdue_rentals')
            ).first()
        )
        
        reports.append({
            'Показатель': 'Аренды',
            'Значение': f"{rental_stats.total_rentals or 0}",
            'Описание': 'Всего аренд'
        })
        
        reports.append({
            'Показатель': 'Активные',
            'Значение': f"{rental_stats.active_rentals or 0}",
            'Описание': 'Активные аренды'
        })
        
        reports.append({
            'Показатель': 'Просроченные',
            'Значение': f"{rental_stats.overdue_rentals or 0}",
            'Описание': 'Просроченные аренды'
        })
        
        return pd.DataFrame(reports)
    
    elif report_type == "rentals":
        # Отчет по арендам
        import sqlalchemy as sa
        
        rentals = (
            db.query(
                models.Rental,
                models.User.username,
                models.Book.title
            )
            .join(models.User, models.User.id == models.Rental.user_id)
            .join(models.Book, models.Book.id == models.Rental.book_id)
            .order_by(models.Rental.borrow_date.desc())
            .limit(100)
            .all()
        )
        
        data = []
        for rental, username, title in rentals:
            data.append({
                'ID': rental.id,
                'Пользователь': username,
                'Книга': title[:30] + '...' if len(title) > 30 else title,
                'Дата аренды': rental.borrow_date,
                'Срок возврата': rental.due_date,
                'Дата возврата': rental.return_date,
                'Статус': rental.status,
                'Просрочено': rental.due_date < date.today() and rental.return_date is None
            })
        
        return pd.DataFrame(data)
    
    elif report_type == "books":
        # Отчет по книгам
        books = (
            db.query(models.Book)
            .order_by(models.Book.title)
            .limit(100)
            .all()
        )
        
        data = []
        for book in books:
            data.append({
                'ID': book.id,
                'Название': book.title[:30] + '...' if len(book.title) > 30 else book.title,
                'Автор': book.author[:20] if book.author else 'Неизвестен',
                'Жанр': book.genre or 'Не указан',
                'Год': book.year_published or 'Не указан',
                'Всего копий': book.total_copies,
                'Доступно': book.available_copies,
                'Процент доступности': f"{(book.available_copies / book.total_copies * 100):.1f}%" if book.total_copies > 0 else "0%"
            })
        
        return pd.DataFrame(data)
    
    else:
        return pd.DataFrame({'Сообщение': ['Неизвестный тип отчета']})