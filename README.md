# 💰 Life OS - Трекер расходов и доходов

Веб-приложение для отслеживания личных финансов с Telegram ботом.

## ✨ Возможности

### Расходы
- Добавление/редактирование/удаление расходов
- Категоризация расходов (еда, транспорт, развлечения и т.д.)
- Отслеживание кэшбека
- Фильтрация по тегам

### Доходы
- Добавление/редактирование/удаление доходов
- Источники доходов с иконками и цветами
- Отслеживание проектов/клиентов

### Статистика
- Интерактивные графики
- Фильтры по дате, категории, способу оплаты
- Ежемесячная статистика

### Telegram Бот
- Добавление расходов голосом или текстом
- Просмотр статистики
- Управление через команды

## 🚀 Быстрый старт

### Локальный запуск

```bash
cd myproject

# Создать виртуальное окружение
python -m venv .venv
source .venv/Scripts/activate  # Windows

# Установить зависимости
pip install Django>=6.0 python-telegram-bot>=20.0 aiosqlite>=0.19.0

# Запустить миграции
python manage.py migrate

# Запустить сервер
python manage.py runserver
```

### Docker

```bash
cd myproject
docker-compose up --build
```

Приложение будет доступно по адресу: http://localhost:8000

## 📁 Структура проекта

```
myproject/
├── expenses/          # Основное приложение
│   ├── models.py     # Модели данных
│   ├── views.py      # Представления
│   ├── forms.py      # Формы
│   └── templates/   # HTML шаблоны
├── telegram_bot/      # Telegram бот
├── myproject/        # Настройки Django
└── requirements.txt  # Зависимости
```

## 🔧 Переменные окружения

Создайте `.env` файл:

```env
SECRET_KEY=your-secret-key
TELEGRAM_BOT_TOKEN=your-telegram-token
DEBUG=1
```

## 📱 Команды Telegram бота

- `/start` - Начать работу
- `/add` - Добавить расход
- `/menu` - Главное меню
- `/stats` - Статистика
- `/help` - Помощь

## 🛠 Технологии

- Django 6.0
- Python 3.13
- Telegram Bot API
- Bootstrap 5
- Chart.js
- SQLite (по умолчанию)

## 📄 Лицензия

MIT
