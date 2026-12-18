import secrets
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from api.config import get_settings


class RateLimiter:
    """Tæller kald pr. klient pr. minut. Ligger i hukommelsen (kun én proces)."""

    def __init__(self, limit_per_minute: int):
        self.limit = limit_per_minute
        self.kald = defaultdict(deque)

    def tjek(self, klient: str) -> bool:
        nu = time.monotonic()
        koe = self.kald[klient]
        while koe and nu - koe[0] > 60:
            koe.popleft()
        if len(koe) >= self.limit:
            return False
        koe.append(nu)
        return True


def kraev_noegle(request: Request) -> str:
    # tjekker X-API-Key og begrænser antal kald. Returnerer klientens id.
    given = request.headers.get("X-API-Key", "")
    klient = None
    for klient_id, noegle in get_settings().api_keys.items():
        # compare_digest, så svartiden ikke afslører hvor meget der passer
        if secrets.compare_digest(given.encode(), noegle.encode()):
            klient = klient_id
    if klient is None:
        raise HTTPException(status_code=401, detail="Ugyldig eller manglende API-nøgle")

    request.state.client_id = klient
    if not request.app.state.limiter.tjek(klient):
        raise HTTPException(status_code=429, detail="For mange kald", headers={"Retry-After": "60"})
    return klient
