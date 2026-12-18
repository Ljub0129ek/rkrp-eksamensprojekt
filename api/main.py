import logging

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from api.audit import MySqlAudit
from api.config import get_settings
from api.routes import router
from api.security import RateLimiter

log = logging.getLogger("api")

app = FastAPI(title="Journey Impact Notification")
app.state.limiter = RateLimiter(get_settings().rate_limit_per_minute)
app.state.audit = MySqlAudit()
app.include_router(router)


@app.middleware("http")
async def audit_log(request: Request, call_next):
    # logger hvert kald: klient, metode, sti og statuskode
    try:
        svar = await call_next(request)
        status = svar.status_code
    except Exception:
        # fejl i koden: log den, men fortæl ikke klienten hvordan systemet er bygget
        log.exception("uventet fejl")
        svar = JSONResponse(status_code=500, content={"detail": "Der skete en fejl"})
        status = 500
    klient = getattr(request.state, "client_id", "anonymous")
    request.app.state.audit.write(klient, request.method, request.url.path, status)
    return svar


@app.get("/health")
def health():
    # bruges til at se om API'et kører
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    # tal til overvågning (Prometheus-format)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
