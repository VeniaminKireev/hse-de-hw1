SELECT batch_id, count(*) AS rows FROM stg.orders GROUP BY batch_id ORDER BY batch_id;
SELECT batch_id, processed_at FROM stg.batches ORDER BY as_of;
SELECT count(*) AS total, count(DISTINCT order_id) AS unique_orders FROM ods.orders;
SELECT * FROM ods.orders ORDER BY order_id LIMIT 5;
