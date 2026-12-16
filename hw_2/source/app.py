import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query


app = FastAPI(title="Orders API")
DATA_DIR = Path(os.environ.get(
    "DATA_DIR", Path(__file__).resolve().parent.parent / "sample_data"
))
BATCHES = {
    batch_id: json.loads((DATA_DIR / f"{batch_id}.json").read_text(encoding="utf-8"))
    for batch_id in ("batch_001", "batch_002", "batch_bad")
}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/orders")
def get_orders(
    batch_id: str = "batch_001",
    limit: int = Query(100, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    if batch_id not in BATCHES:
        raise HTTPException(status_code=404, detail="Неизвестный batch_id")
    batch = BATCHES[batch_id]
    orders = batch["orders"]
    return {
        "batch_id": batch["batch_id"],
        "as_of": batch["as_of"],
        "mode": batch["mode"],
        "complete": batch["complete"],
        "total": len(orders),
        "limit": limit,
        "offset": offset,
        "orders": orders[offset:offset + limit],
    }
