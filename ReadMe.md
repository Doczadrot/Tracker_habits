
# Habits API Tracker

**Habits API Tracker** — это полнофункциональное бэкенд-приложение для отслеживания привычек, созданное с использованием Django и Django Rest Framework. Проект основан на принципах книги Джеймса Клира «Атомные привычки» полностью контейнеризирован, проверяется в CI.

## Основные функции

- **Авторизация и аутентификация** пользователей с помощью JWT-токенов
- **CRUD операции** для управления привычками
- **Публичные и приватные привычки** с разграничением доступа
- **Связывание привычек** для создания системы вознаграждений
- **Telegram уведомления** через Celery для напоминаний
- **Полная контейнеризация** с Docker и Docker Compose
- **CI на GitHub Actions**: линт, тесты с PostgreSQL и Redis, сборка Docker-образа
- **nginx** для reverse proxy и статики

## Технологический стек

### Backend
- **Python 3.12**
- **Django 5.1** + **Django Rest Framework**
- **drf-spectacular** для генерации OpenAPI/Swagger документации
- **Django Simple JWT** для аутентификации
- **PostgreSQL** как основная база данных

### Асинхронные задачи
- **Celery** для обработки фоновых задач
- **Redis** как брокер сообщений и кэш

### DevOps & Deployment
- **Docker** + **Docker Compose** для контейнеризации
- **GitHub Actions** для CI
- **nginx** как reverse proxy и для статических файлов
- **Multi-stage Dockerfile** для оптимизации образов

---

### Установка и запуск

### Локальный запуск через Docker (рекомендуемый)

1.  **Клонирование репозитория:**
    ```bash
    git clone https://github.com/Doczadrot/Tracker_habits.git
    cd Tracker_habits
    ```

2. **Настройка переменных окружения:**
   ```bash
   cp env.example .env
   ```

   Отредактируйте `.env` файл:
   ```env
   SECRET_KEY=your-secret-key-here
   DEBUG=True
   DATABASE_NAME=habits_db
   DATABASE_USER=habits_user
   DATABASE_PASSWORD=your-password
   DATABASE_HOST=db
   DATABASE_PORT=5432
   CELERY_BROKER_URL=redis://redis:6379/0
   CELERY_RESULT_BACKEND=redis://redis:6379/0
   ALLOWED_HOSTS=localhost,127.0.0.1
   TELEGRAM_BOT_TOKEN=your-telegram-bot-token
   ```

3. **Запуск всех сервисов:**
   ```bash
   docker-compose up -d --build
   ```

4. **Инициализация приложения:**
   ```bash
   docker-compose exec web python manage.py migrate
   docker-compose exec web python manage.py createsuperuser
   docker-compose exec web python manage.py collectstatic --noinput
   ```

5. **Проверка работы:**
   - **API**: http://localhost/api/
   - **Swagger документация**: http://localhost/api/schema/swagger/
   - **Django Admin**: http://localhost/admin/
   - **Health Check**: http://localhost/health/

### Управление контейнерами

```bash
# Остановка всех сервисов
docker-compose down

# Остановка с удалением данных 
docker-compose down -v

# Просмотр логов
docker-compose logs -f web
docker-compose logs -f celery_worker
docker-compose logs -f nginx

# Перезапуск конкретного сервиса
docker-compose restart web

# Проверка статуса всех сервисов
docker-compose ps
```

## Локальный запуск без Docker

1.  **Создание и активация виртуального окружения:**
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # Linux/Mac
    # или
    .venv\Scripts\activate     # Windows
    ```

2.  **Установка зависимостей:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Настройка окружения:**
    Создайте файл `.env` и настройте переменные для локальной разработки.

4.  **Настройка базы данных:**
    Убедитесь, что у вас установлен и запущен **PostgreSQL**. Затем примените миграции:
    ```bash
    python manage.py migrate
    ```

5.  **Создание суперпользователя:**
    ```bash
    python manage.py createsuperuser
    ```

6.  **Запуск Redis и Celery:**
    В отдельных терминалах:
    ```bash
    # Terminal 1 - Redis
    redis-server
    
    # Terminal 2 - Celery Worker  
    celery -A config worker --loglevel=info
    
    # Terminal 3 - Celery Beat
    celery -A config beat -l info
    ```

7.  **Запуск сервера:**
    ```bash
    python manage.py runserver
    ```

---

## Деплой

В репозитории есть `Dockerfile` (multi-stage) и `docker-compose.yml` для локального запуска.
Для продакшна собирается тот же образ:

```bash
docker build -t habits-api .
docker run --rm -p 8000:8000 --env-file .env habits-api
```

Автоматического деплоя на сервер нет: параметры окружения задаются в `.env`,
запуск — средствами вашей инфраструктуры.

## CI на GitHub Actions

`.github/workflows/ci-cd.yml`:

| Job | Что делает |
|---|---|
| `lint` | flake8 по коду проекта |
| `test` | миграции и тесты на PostgreSQL 15 + Redis 7 |
| `docker` | сборка образа по `Dockerfile` |

Секреты для CI не нужны: тестовые значения переменных окружения заданы в самом workflow.

---

## API Документация

### Swagger UI
- **Локально**: http://localhost/api/schema/swagger/

### Основные эндпоинты

| Метод | URL | Описание | Авторизация |
|-------|-----|----------|-------------|
| `POST` | `/users/register/` | Регистрация пользователя | нет |
| `POST` | `/users/login/` | Получение JWT токенов | нет |
| `GET` | `/habits/` | Список своих привычек | да |
| `POST` | `/habits/new/` | Создание привычки | да |
| `GET` | `/habits/{id}/` | Детали привычки | да |
| `PUT` | `/habits/{id}/update/` | Обновление привычки | да |
| `DELETE` | `/habits/{id}/delete/` | Удаление привычки | да |
| `GET` | `/public-habits/` | Публичные привычки | нет |
| `GET` | `/health/` | Health check | нет |

### Аутентификация

Для работы с приватными эндпоинтами нужен JWT токен:

```bash
# Получение токена
curl -X POST http://localhost/users/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password"}'

# Использование токена
curl -X GET http://localhost/habits/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Локальная разработка
curl -X POST http://localhost/users/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password"}'
```

---

## Архитектура проекта

```
TRACKER/
├── Dockerfile                 # Multi-stage build
├── docker-compose.yml         # PostgreSQL, Redis, Celery, nginx, web
├── docker-entrypoint.sh
├── .github/workflows/         # CI: lint, test, docker build
│
├── nginx/                     # Reverse proxy и статика
│
├── habits/                    # Логика привычек
├── users/                     # Пользователи и авторизация
└── config/                    # Настройки проекта
```

---

## Автор

**Иван** — Backend-разработчик (Python / Django)

- **Репозиторий**: [Tracker_habits](https://github.com/Doczadrot/Tracker_habits)

---

## Лицензия

Этот проект распространяется под лицензией MIT. Подробности в файле [LICENSE](LICENSE).
