CREATE SCHEMA stg;
CREATE SCHEMA ods;

CREATE TABLE stg.batches (
    batch_id TEXT PRIMARY KEY,
    as_of TIMESTAMPTZ NOT NULL,
    processed_at TIMESTAMPTZ
);

CREATE TABLE stg.orders (
    batch_id TEXT REFERENCES stg.batches(batch_id),
    order_id TEXT NOT NULL,
    order_date TEXT,
    user_id TEXT,
    amount TEXT,
    status TEXT,
    PRIMARY KEY (batch_id, order_id)
);

-- Актуальное состояние заказов
CREATE TABLE ods.orders (
    order_id UUID PRIMARY KEY,
    order_date TIMESTAMP NOT NULL,
    user_id INTEGER NOT NULL,
    amount NUMERIC(10, 2) NOT NULL,
    status TEXT NOT NULL
);
