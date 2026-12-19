CREATE SCHEMA ods;

CREATE TABLE ods.orders (
    order_id UUID PRIMARY KEY,
    order_date TIMESTAMP NOT NULL,
    user_id INTEGER NOT NULL,
    amount NUMERIC(10, 2) NOT NULL,
    status TEXT NOT NULL
);

-- Снимок ODS после batch_002 из ДЗ №2
COPY ods.orders (order_id, order_date, user_id, amount, status)
FROM '/app/sample_data/ods_orders.csv'
WITH (FORMAT CSV, HEADER TRUE);
