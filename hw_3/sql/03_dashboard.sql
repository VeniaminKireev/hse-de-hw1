-- Пример строк из витрины
SELECT * FROM dm.orders_daily ORDER BY order_date, status LIMIT 10;

-- Такими же выражениями считаем показатели в Superset
SELECT
    SUM(d.orders_count) AS orders_count,
    SUM(d.orders_amount) AS orders_amount
FROM dm.orders_daily AS d;

SELECT
    d.order_date,
    SUM(d.orders_count) AS orders_count
FROM dm.orders_daily AS d
GROUP BY d.order_date
ORDER BY d.order_date;

SELECT
    d.status,
    SUM(d.orders_count) AS orders_count
FROM dm.orders_daily AS d
GROUP BY d.status
ORDER BY orders_count DESC;

-- Для проверки фильтра status = delivered.
SELECT
    SUM(d.orders_count) AS orders_count,
    SUM(d.orders_amount) AS orders_amount
FROM dm.orders_daily AS d
WHERE d.status = 'delivered';
