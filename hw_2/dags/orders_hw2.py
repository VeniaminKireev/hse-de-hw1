from datetime import timedelta

import pendulum
import requests
from airflow.decorators import dag, task
from airflow.models.param import Param
from airflow.operators.python import get_current_context
from airflow.providers.postgres.hooks.postgres import PostgresHook
from psycopg2.extras import execute_values


def db():
    return PostgresHook(postgres_conn_id="orders_postgres").get_conn()


@dag(
    dag_id="orders_hw2",
    start_date=pendulum.datetime(2026, 11, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    params={"batch_id": Param("batch_001", type="string",
                              enum=["batch_001", "batch_002", "batch_bad"])},
    default_args={"retries": 1, "retry_delay": timedelta(seconds=30)},
)
def orders_hw2():
    @task
    def load_stg():
        batch_id = get_current_context()["params"]["batch_id"]
        orders = []
        offset = 0
        while True:
            r = requests.get("http://api:8000/orders",
                             params={"batch_id": batch_id, "limit": 100, "offset": offset},
                             timeout=20)
            r.raise_for_status()
            data = r.json()
            if data["batch_id"] != batch_id or data["mode"] != "full" or not data["complete"]:
                raise ValueError("Не тот пакет")
            orders += data["orders"]
            offset += len(data["orders"])
            if offset >= data["total"]:
                break
            if not data["orders"]:
                raise ValueError("Пустая страница API")

        if len(orders) != data["total"] or not orders:
            raise ValueError("Не все заказы получены")
        if len(set(x["order_id"] for x in orders)) != len(orders):
            raise ValueError("Дубли order_id в API")

        conn = db()
        try:
            with conn, conn.cursor() as cur:
                cur.execute("INSERT INTO stg.batches(batch_id, as_of) VALUES (%s, %s) "
                            "ON CONFLICT (batch_id) DO NOTHING", (batch_id, data["as_of"]))
                rows = [(batch_id, x["order_id"], x["order_date"], str(x["user_id"]),
                         x["amount"], x["status"]) for x in orders]
                execute_values(cur, """
                    INSERT INTO stg.orders(batch_id, order_id, order_date, user_id, amount, status)
                    VALUES %s ON CONFLICT (batch_id, order_id) DO NOTHING
                """, rows)
        finally:
            conn.close()
        print("STG:", batch_id, len(orders))
        return batch_id

    @task
    def check_stg(batch_id):
        conn = db()
        try:
            with conn, conn.cursor() as cur:
                cur.execute("""
                    SELECT count(*), count(DISTINCT order_id),
                           count(*) FILTER (WHERE order_date IS NULL OR order_date = ''
                                OR user_id IS NULL OR user_id = ''
                                OR amount IS NULL OR amount = '' OR status IS NULL),
                           count(*) FILTER (WHERE amount::numeric <= 0
                                OR status NOT IN ('new', 'processing', 'delivered', 'cancelled'))
                    FROM stg.orders WHERE batch_id = %s
                """, (batch_id,))
                total, unique_count, empty, bad = cur.fetchone()
                if total == 0 or total != unique_count or empty or bad:
                    raise ValueError("Ошибка данных STG")
        finally:
            conn.close()
        print("Проверки STG прошли")
        return batch_id

    @task
    def load_ods(batch_id):
        conn = db()
        try:
            with conn, conn.cursor() as cur:
                cur.execute("SELECT as_of, processed_at FROM stg.batches "
                            "WHERE batch_id = %s FOR UPDATE", (batch_id,))
                as_of, processed_at = cur.fetchone()
                if processed_at:
                    print("Этот пакет уже загружен")
                    return batch_id
                cur.execute("SELECT max(as_of) FROM stg.batches WHERE processed_at IS NOT NULL")
                last_date = cur.fetchone()[0]
                if last_date and as_of <= last_date:
                    raise ValueError("Нужно загружать пакеты по порядку")

                # Добавляем новые заказы и обновляем только изменившиеся.
                cur.execute("""
                    INSERT INTO ods.orders(order_id, order_date, user_id, amount, status)
                    SELECT order_id::uuid, order_date::timestamp, user_id::int,
                           amount::numeric(10,2), status
                    FROM stg.orders WHERE batch_id = %s
                    ON CONFLICT (order_id) DO UPDATE SET
                        order_date = EXCLUDED.order_date,
                        user_id = EXCLUDED.user_id,
                        amount = EXCLUDED.amount,
                        status = EXCLUDED.status
                    WHERE (ods.orders.order_date, ods.orders.user_id,
                           ods.orders.amount, ods.orders.status) IS DISTINCT FROM
                          (EXCLUDED.order_date, EXCLUDED.user_id,
                           EXCLUDED.amount, EXCLUDED.status)
                """, (batch_id,))
                print("Новых или изменённых:", cur.rowcount)
                # API отдаёт полный срез, удаляем отсутствующие заказы.
                cur.execute("""
                    DELETE FROM ods.orders o
                    WHERE NOT EXISTS (
                        SELECT 1 FROM stg.orders s
                        WHERE s.batch_id = %s AND s.order_id::uuid = o.order_id
                    )
                """, (batch_id,))
                print("Удалённых:", cur.rowcount)
                cur.execute("UPDATE stg.batches SET processed_at = now() WHERE batch_id = %s",
                            (batch_id,))
        finally:
            conn.close()
        return batch_id

    @task
    def check_ods(batch_id):
        conn = db()
        try:
            with conn, conn.cursor() as cur:
                cur.execute("""
                    SELECT count(*), count(DISTINCT order_id),
                           count(*) FILTER (WHERE amount <= 0 OR status NOT IN
                                ('new', 'processing', 'delivered', 'cancelled'))
                    FROM ods.orders
                """)
                total, unique_count, bad = cur.fetchone()
                cur.execute("SELECT count(*) FROM stg.orders WHERE batch_id = %s", (batch_id,))
                expected = cur.fetchone()[0]
                if total != expected or total != unique_count or bad:
                    raise ValueError("Ошибка проверки ODS")
                print("ODS:", total, "заказов, дублей нет")
        finally:
            conn.close()

    batch = load_stg()
    checked = check_stg(batch)
    loaded = load_ods(checked)
    check_ods(loaded)


orders_hw2()
