from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ID = r"^[A-Za-z0-9_-]{1,64}$"
LINJE = r"^[A-Za-z0-9_-]{1,32}$"


class StrengtModel(BaseModel):
    # extra=forbid: ukendte felter afvises. Så kan der ikke snige sig
    # lokation eller andre persondata ind i systemet
    model_config = ConfigDict(extra="forbid")


class ConnectionIn(StrengtModel):
    from_route: str = Field(pattern=LINJE)
    to_route: str = Field(pattern=LINJE)
    wait_seconds: int = Field(ge=0, le=7200)


class JourneyRegisteredIn(StrengtModel):
    trip_ref: str = Field(pattern=ID)
    connections: list[ConnectionIn] = Field(min_length=1, max_length=10)


class DisruptionAssessedIn(StrengtModel):
    incident_id: str = Field(pattern=ID)
    route: str = Field(pattern=LINJE)
    status: Literal["DELAYED", "CANCELLED"]
    delay_seconds: int = Field(default=0, ge=0, le=86400)


class TransferOut(BaseModel):
    transfer_id: str
    from_line: str
    to_line: str
    buffer_minutes: int


class JourneyOut(BaseModel):
    journey_id: str
    status: str
    transfers: list[TransferOut]


class NotificationOut(BaseModel):
    notification_id: str
    transfer_id: str
    line: str
    cause: str
    dispatched_at: str


class DisruptionResultOut(BaseModel):
    journeys_checked: int
    notified: int
    filtered: int
