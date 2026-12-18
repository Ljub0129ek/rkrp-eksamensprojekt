"""Demo: simulér en forsinkelse, så kun de berørte pendlere får varsel.

Kør efter `docker compose up --build`. Bruger de syntetiske rejser fra mysql-init.
Brug: python scripts/demo.py <API-nøgle>   (eller sæt API_KEY)
"""
import os
import sys

import httpx

BASE = os.getenv("API_URL", "http://localhost:8000")
noegle = sys.argv[1] if len(sys.argv) > 1 else os.getenv("API_KEY", "")
headers = {"X-API-Key": noegle}


def vis(tekst):
    print("\n" + tekst)


def sporg(syn_id):
    svar = httpx.get(f"{BASE}/journeys/{syn_id}/notifications", headers=headers)
    svar.raise_for_status()
    return svar.json()


vis("1. Tog TOG-A er 5 minutter forsinket (kun Transit Operations' vurdering sendes ind)")
forstyrrelse = {"incident_id": "demo-1", "route": "TOG-A", "status": "DELAYED", "delay_seconds": 300}
svar = httpx.post(f"{BASE}/disruptions", json=forstyrrelse, headers=headers)
print(svar.status_code, svar.json())

vis("2. Hvem fik varsel?")
for nr in range(1, 7):
    syn_id = f"syn-pendler-0{nr}"
    varsler = sporg(syn_id)
    print(syn_id, "->", [v["cause"] for v in varsler] or "ingen varsel")

vis("3. Samme forstyrrelse sendes igen. Der må ikke komme dubletter")
svar = httpx.post(f"{BASE}/disruptions", json=forstyrrelse, headers=headers)
print(svar.status_code, svar.json())

vis("4. En lille forsinkelse på BUS-5A (2 min). Ingen skift er truet")
lille = {"incident_id": "demo-2", "route": "BUS-5A", "status": "DELAYED", "delay_seconds": 120}
svar = httpx.post(f"{BASE}/disruptions", json=lille, headers=headers)
print(svar.status_code, svar.json())
