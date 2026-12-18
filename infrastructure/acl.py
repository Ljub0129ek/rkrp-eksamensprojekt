# Anti-Corruption Layer.
# Her oversættes de andre contexts' beskeder til vores egne begreber.
# Transit Operations og Journey Context bruger andre ord og enheder end os.

from domain.journey_watch import JourneyWatch, Transfer
from domain.values import Disruption, Line

STATUS_TIL_KIND = {"DELAYED": "delay", "CANCELLED": "cancellation"}


def disruption_fra_assessed(raw: dict) -> Disruption:
    # Transit Operations: {"incident_id", "route", "status", "delay_seconds"}
    kind = STATUS_TIL_KIND.get(raw.get("status"))
    if kind is None:
        raise ValueError("ukendt status: " + str(raw.get("status")))
    sekunder = raw.get("delay_seconds", 0) or 0
    return Disruption(
        disruption_id=raw["incident_id"],
        line=Line(raw["route"]),
        kind=kind,
        delay_minutes=sekunder // 60,
    )


def watch_fra_registered(raw: dict) -> JourneyWatch:
    # Journey Context: {"trip_ref", "connections": [{"from_route", "to_route", "wait_seconds"}]}
    # Vi beholder kun linjer og skift. Ingen lokation og ingen historik.
    journey_id = raw["trip_ref"]
    transfers = []
    for nr, forbindelse in enumerate(raw.get("connections", []), start=1):
        transfers.append(Transfer(
            transfer_id=f"{journey_id}-t{nr}",
            from_line=Line(forbindelse["from_route"]),
            to_line=Line(forbindelse["to_route"]),
            buffer_minutes=forbindelse["wait_seconds"] // 60,
        ))
    return JourneyWatch(journey_id, transfers)
