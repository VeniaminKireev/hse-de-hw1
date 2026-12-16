# ДЗ №2. Проектирование хранилища и оркестрация пайплайна в Apache Airflow

Я просто продолжил ДЗ №1 с заказами интернет-магазина. Источник абсолютно такой же - это локальный API `GET /orders`, данные из `sample_data`. Использовал Airflow как на втором занятии и добавил второй слой в PostgreSQL

Схема: **API → STG → ODS**

| Таблица | Что лежит | Ключ / обновление |
| --- | --- | --- |
| `stg.orders` | `batch_id`, `order_id`, `order_date`, `user_id`, `amount`, `status` — всё text | `(batch_id, order_id)`; сохраняю строки каждого пакета |
| `stg.batches` | `batch_id` text, `as_of`, `processed_at` timestamptz | `batch_id`; здесь отмечаю обработанные пакеты |
| `ods.orders` | `order_id` uuid, `order_date` timestamp, `user_id` int, `amount` numeric(10,2), `status` text | `order_id`; один заказ в текущем состоянии |

Строка STG в моём решении — это заказ в конкретном пакете;

Строка ODS — это актуальный заказ

DAG: `load_stg → check_stg → load_ods → check_ods`

Данные читаются по 100 заказов из API;
В ODS делаю `INSERT ... ON CONFLICT DO UPDATE` только для новых/изменённых заказов;

Во втором пакете у меня есть новые, изменённые и один удалённый заказ. Так как API возвращает полный срез, то отсутствующие заказы я удаляю из ODS (по дате заказа не фильтрую, поэтому поздний заказ тоже загрузится; прогресс храню в `stg.batches.processed_at`; повтор уже обработанного пакета пропускается)

## Запуск

```bash
cd hw_2
cp .env.example .env
docker compose up -d --build
```

Airflow: http://localhost:18080 (`admin` / `admin_local`)

В DAG `orders_hw2` через Trigger DAG выбрать `batch_id`: сначала `batch_001`, затем `batch_002`, затем ещё раз `batch_002`;
Запускать вручную, по очереди, неправильный пакет для проверки: `batch_bad`

Посмотреть данные (или выполнить `sql/check.sql` в DBeaver, порт 15432):

```bash
docker compose exec -T postgres psql -U de_user -d orders_hw2 < sql/check.sql
```

## Проверки

В DAG я проверяю уникальность `order_id`, заполненность полей, положительную сумму и статус, если сумма отрицательная, `check_stg` падает с ошибкой;
Плохие строки остаются только в STG, ODS не меняется, после `batch_bad` строк в STG будет больше

Результаты локального запуска:

| Пакет | STG (всего) | ODS | Дублей в ODS |
| --- | ---: | ---: | ---: |
| `batch_001` | 1000 | 1000 | 0 |
| `batch_002` | 2002 | 1002 | 0 |
| повтор `batch_002` | 2002 | 1002 | 0 |

Я проверил 4 запуска: `batch_001`, `batch_002`, повтор `batch_002` — успешно, `batch_bad` — failed на `check_stg`;
после ошибки в ODS осталось 1002 заказа, а `processed_at` у `batch_bad` пустой

Скриншоты лежат в `evidence/`

Зависимости и запуск я сделал через Docker Compose, пароли для локального стенда лежат в `.env`
