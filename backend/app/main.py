from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_keys, auth, deliveries, endpoints, events, stats
from app.core.config import settings

app = FastAPI(
    title="Relay - Webhook Delivery Platform",
    description="Send events once. Relay delivers them reliably to every subscriber: signed, retried, and logged.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

PREFIX = "/api/v1"
for module in (auth, api_keys, endpoints, events, deliveries, stats):
    app.include_router(module.router, prefix=PREFIX)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
