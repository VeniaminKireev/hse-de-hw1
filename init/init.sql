CREATE SCHEMA IF NOT EXISTS stg;

CREATE TYPE stg.order_status AS ENUM (
    'new',
    'processing',
    'delivered',
    'cancelled'
);

CREATE TABLE IF NOT EXISTS stg.orders (
    id SERIAL PRIMARY KEY,
    order_id UUID UNIQUE NOT NULL,
    order_date TIMESTAMP NOT NULL,
    user_id INT NOT NULL,
    amount NUMERIC(10, 2) NOT NULL,
    status stg.order_status NOT NULL,
    loaded_at TIMESTAMP NOT NULL DEFAULT now()
);
