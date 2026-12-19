# ДЗ №3. Витрина заказов

Я продолжил ДЗ №2, только теперь строю витрину по заказам. Для входа взял 1002 заказа из `batch_002` - это снимок ODS после второго пакета из прошлого ДЗ

Схема: **ODS → DM → Superset**

Потребитель - аналитик магазина

"Я хочу посмотреть, сколько заказов было по дням, сколько их в разных статусах и на какую сумму они сделаны"

| Таблица | Что лежит | Ключ |
| --- | --- | --- |
| `ods.orders` | Заказ, дата, пользователь, сумма, статус | `order_id` |
| `dm.orders_daily` | Дата, статус, количество и сумма заказов | `order_date`, `status` |

В витрине одна строка - это день и статус, `orders_count` - число заказов, `orders_amount` - их сумма в рублях.
Сумма включает все статусы, в том числе отменённые, то есть это не выручка - я использовал `GROUP BY`

Витрина сделана как `VIEW`: при повторном создании строки не копятся, а при чтении берутся актуальные данные ODS

## Запуск

```bash
cd hw_3
cp .env.example .env
docker compose up -d postgres
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U de_user -d orders_hw3 < sql/01_mart.sql
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U de_user -d orders_hw3 < sql/02_checks.sql
```

Для повтора можно ещё раз выполнить `01_mart.sql` и `02_checks.sql` - количество заказов не изменится

В DBeaver база `orders_hw3`, порт `15433`, пользователь `de_user`, пароль из `.env`

## Дашборд

Superset я взял из занятия 5:

```bash
docker compose build superset
docker compose run --rm superset-init
docker compose up -d superset
```

Открыть http://localhost:13000, войти под пользователем из `.env`, в Superset добавить подключение PostgreSQL: `postgres:5432`, 
база `orders_hw3`, `de_user` и пароль из `.env`, затем создать dataset по `dm.orders_daily`

Я сделал три карточки: **Количество заказов** (`SUM(orders_count)`), **Заказы по дням** (`SUM(orders_count)` по `order_date`), 
**Заказы по статусам** (`SUM(orders_count)` по `status`), добавил фильтр **Статус заказа** по колонке `status`, применил ко всем трём карточкам

## Проверки

SQL лежит в `sql/02_checks.sql` и `sql/03_dashboard.sql`. Я проверяю ключ и пустые поля, затем количество и сумму заказов с ODS. Результат без фильтра - **1002 заказа**, сумма **5 049 508,79 ₽**

При `status = delivered` должно быть **255 заказов** на **1 327 206,35 ₽**

Дашборд опубликован, скриншоты дашборда, фильтра и проверок лежат в `evidence/`
