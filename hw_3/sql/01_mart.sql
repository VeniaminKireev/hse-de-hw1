CREATE SCHEMA IF NOT EXISTS dm;

-- Один день и один статус = одна строка витрины
CREATE OR REPLACE VIEW dm.orders_daily AS
SELECT
    o.order_date::DATE AS order_date,
    o.status,
    COUNT(*) AS orders_count,
    SUM(o.amount) AS orders_amount
FROM ods.orders AS o
GROUP BY
    o.order_date::DATE,
    o.status;
