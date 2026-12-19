-- Проверки падают с ошибкой, если данные неправильные
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM dm.orders_daily AS d
        WHERE d.order_date IS NULL
            OR d.status IS NULL
            OR d.orders_count <= 0
    ) THEN
        RAISE EXCEPTION 'Пустые поля или неправильное количество';
    END IF;

    IF EXISTS (
        SELECT d.order_date, d.status
        FROM dm.orders_daily AS d
        GROUP BY d.order_date, d.status
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'Дубли ключа витрины';
    END IF;

    IF (SELECT SUM(d.orders_count) FROM dm.orders_daily AS d)
        <> (SELECT COUNT(*) FROM ods.orders) THEN
        RAISE EXCEPTION 'Не сходится количество заказов';
    END IF;

    IF (SELECT SUM(d.orders_amount) FROM dm.orders_daily AS d)
        <> (SELECT SUM(o.amount) FROM ods.orders AS o) THEN
        RAISE EXCEPTION 'Не сходится сумма заказов';
    END IF;
END $$;

SELECT
    SUM(d.orders_count) AS orders_count,
    SUM(d.orders_amount) AS orders_amount
FROM dm.orders_daily AS d;
