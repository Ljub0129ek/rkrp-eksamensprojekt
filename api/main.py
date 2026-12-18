from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

app = FastAPI(title="Journey Impact Notification")


@app.get("/health")
def health():
    # bruges til at se om API'et kører
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    # tal til overvågning (Prometheus-format)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
