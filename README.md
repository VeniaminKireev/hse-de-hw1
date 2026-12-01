# ДЗ-1. ETL заказов интернет-магазина

## Источник данных

Источник - локальный REST API, который возвращает заказы интернет-магазина в JSON;
В моём API 1000 заказов, по 100 записей на странице, данные генерируются при запуске API;
Источник поднимается через Docker Compose вместе с PostgreSQL

Я выбрал этот источник, потому что было удобно продолжить пример с заказами из занятий, также чаще всего именно REST API используется в промышленной разработке;
Плюс я как системный аналитик регулярно проектирую API, такой вариант максимально приближен к реальности.
Также собственный локальный API позволяет получать одинаковый набор данных при повторных запусках и проверять идемпотентность загрузки

Адрес: `GET http://127.0.0.1:8000/orders?limit=100&offset=0`

Параметр `limit` - количество заказов (от 1 до 100), `offset` - сколько заказов пропустить

API возвращает также общее количество записей (`total`)

Документация: http://127.0.0.1:8000/docs

## Схема данных источника

| Поле | Тип в JSON | Описание |
| --- | --- | --- |
| order_id | string | UUID заказа |
| order_date | string | Дата и время в ISO-формате |
| user_id | integer | ID пользователя от 1 до 100 |
| amount | string | Сумма заказа с двумя знаками после запятой |
| status | string | new, processing, delivered или cancelled |

Пример ответа для `GET /orders?limit=1&offset=0`:

```json
{
  "total": 1000,
  "limit": 1,
  "offset": 0,
  "orders": [
    {
      "order_id": "51ac2da2-69db-576a-b8ea-a72bd5212ba1",
      "order_date": "2026-11-06T17:08:52",
      "user_id": 88,
      "amount": "1932.95",
      "status": "delivered"
    }
  ]
}
```

Генерацию я сделал как во втором занятии: `random.Random(batch_id)` и `uuid.uuid5`

Для пачки `batch_001` при каждом запуске API получаются те же данные

Даты заказов: ноябрь 2026 года, а суммы от 10 до 10000

## Целевая таблица

PostgreSQL 15, база `raw_data`, таблица `stg.orders`

DDL я взял из `init.sql` со 2 занятия, только статус заказа я сделал ENUM, чтобы БД не принимала статусы вне допустимого списка (на работе обычно так делаю)

| Поле | Тип | Описание |
| --- | --- | --- |
| id | SERIAL PRIMARY KEY | Внутренний ID |
| order_id | UUID UNIQUE NOT NULL | Уникальный ID заказа |
| order_date | TIMESTAMP NOT NULL | Дата заказа |
| user_id | INT NOT NULL | ID пользователя |
| amount | NUMERIC(10, 2) NOT NULL | Сумма заказа |
| status | stg.order_status NOT NULL (ENUM) | new, processing, delivered или cancelled |
| loaded_at | TIMESTAMP NOT NULL DEFAULT now() | Время загрузки |

## Архитектура

```mermaid
flowchart TD
    A[REST API: 1000 заказов] --> B[Extract: requests]
    B --> C[Transform: приведение типов]
    C --> D[Load: psycopg2 execute_values]
    D --> E[PostgreSQL: stg.orders]
```

API и PostgreSQL работают в Docker, ноутбук запускается локально

## Как запустить

Понадобятся Docker Desktop с Docker Compose и Python 3.11 или 3.12

1. Клонировать репозиторий (подставить адрес своего репозитория вместо `USERNAME`):

   ```bash
   git clone https://github.com/VeniaminKireev/hse-de-hw1.git
   cd hse-de-hw1
   ```

2. Создать файл с переменными окружения:

   ```bash
   cp .env.example .env
   ```

   При необходимости поменять пароль в `.env` перед первым запуском, если порт 5432 занят, поменять `POSTGRES_PORT` на 5433; 
   если занят 8000, поменять `API_PORT` на 8001


3. Запустить контейнеры:

   ```bash
   docker compose up -d --build
   docker compose ps
   ```

   У PostgreSQL должен появиться статус `healthy`

   Проверить ответ API можно командой:

   ```bash
   curl 'http://127.0.0.1:8000/orders?limit=1&offset=0'
   ```

4. Создать виртуальное окружение и установить зависимости (macOS/Linux):

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

5. Запустить ноутбук:

   ```bash
   jupyter notebook notebooks/etl.ipynb
   ```

   В Jupyter выполнить все ячейки сверху вниз (Run All)

   Повторить запуск всех ячеек ещё раз, чтобы проверить отсутствие дублей

   Если Jupyter предлагает выбрать ядро, выбрать Python 3 из созданного окружения


6. Проверить данные в PostgreSQL:

   ```bash
   docker compose exec postgres psql -U de_user -d raw_data -c 'SELECT COUNT(*) FROM stg.orders;'
   ```

   Или подключиться к базе через DBeaver (host `127.0.0.1`, порт `5432`, база `raw_data`, пользователь и пароль из `.env`) и выполнить:

   ```sql
   SELECT COUNT(*) AS total, COUNT(DISTINCT order_id) AS unique_orders
   FROM stg.orders;

   SELECT * FROM stg.orders ORDER BY id LIMIT 5;
   ```

7. После работы остановить контейнеры:

   ```bash
   docker compose down
   ```

## Результат

Первая загрузка:

```text
Read=1000 inserted=1000 skipped=0
total=1000, unique_orders=1000
Verified=1000
```

![Первая загрузка](screenshots/first_run.png)

Повторная загрузка:

```text
Read=1000 inserted=0 skipped=1000
total=1000, unique_orders=1000
Verified=1000
```

![Повторная загрузка](screenshots/second_run.png)

При повторном запуске новые записи не добавились, дубли отсутствуют.

### Проверка количества записей в PostgreSQL

![Количество записей](screenshots/postgres.png)

### Данные в таблице stg.orders

![Заказы](screenshots/orders.png)

### Проверка типа ENUM

![ENUM](screenshots/enum.png)

## Что можно улучшить

- Добавить повторные запросы к API при временных ошибках сети
- Загружать данные отдельно по новым пачкам, а не только одну пачку
- В дальнейшем перенести ETL в Airflow
