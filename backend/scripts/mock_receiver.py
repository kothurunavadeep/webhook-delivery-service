"""Tiny webhook receiver for demos. Verifies the Relay signature and prints each event.

    WEBHOOK_SECRET=whsec_xxx uvicorn scripts.mock_receiver:app --port 9000
Set FAIL_RATE=0.5 to fail half the requests and watch retries happen.
"""
import hashlib
import hmac
import os
import random
import time

from fastapi import FastAPI, HTTPException, Request

app = FastAPI()
SECRET = os.getenv("WEBHOOK_SECRET", "")
FAIL_RATE = float(os.getenv("FAIL_RATE", "0"))


@app.post("/hook")
async def hook(request: Request):
    body = (await request.body()).decode()
    ts = request.headers.get("X-Relay-Timestamp", "0")
    sig = request.headers.get("X-Relay-Signature", "")
    if SECRET:
        expected = "v1=" + hmac.new(SECRET.encode(), f"{ts}.{body}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise HTTPException(401, "bad signature")
        if abs(time.time() - int(ts)) > 300:
            raise HTTPException(400, "timestamp too old (possible replay)")
    if random.random() < FAIL_RATE:
        raise HTTPException(500, "simulated failure")
    print("received:", body, flush=True)
    return {"ok": True}
