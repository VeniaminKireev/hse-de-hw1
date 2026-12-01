import random
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from fastapi import FastAPI, Query

app = FastAPI()
STATUSES = ("new", "processing", "delivered", "cancelled")
batch_id = "batch_001"
rng = random.Random(batch_id)
anchor = datetime(2026, 11, 1)
orders = []

for index in range(1000):
    orders.append({
        "order_id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"hse-de/orders/{batch_id}/{index}")),
        "order_date": (anchor + timedelta(seconds=rng.randrange(30 * 86400))).isoformat(),
        "user_id": rng.randint(1, 100),
        "amount": f"{Decimal(rng.randint(1000, 1000000)) / 100:.2f}",
        "status": rng.choice(STATUSES),
    })

@app.get("/orders")
def get_orders(limit: int = Query(100, ge=1, le=100), offset: int = Query(0, ge=0)):
    return {
        "total": len(orders),
        "limit": limit,
        "offset": offset,
        "orders": orders[offset:offset + limit],
    }