from dataclasses import dataclass


@dataclass(frozen=True)
class Line:
    # en linje, fx bus 5A eller et tog
    line_id: str


@dataclass(frozen=True)
class Disruption:
    # en forstyrrelse som Transit Operations har vurderet
    # kind er "delay" eller "cancellation"
    disruption_id: str
    line: Line
    kind: str
    delay_minutes: int = 0

    def __post_init__(self):
        if self.kind not in ("delay", "cancellation"):
            raise ValueError("kind skal være delay eller cancellation")
        if self.delay_minutes < 0:
            raise ValueError("delay_minutes kan ikke være negativ")


@dataclass(frozen=True)
class ThreatThreshold:
    # grænsen for hvornår et skift er truet (min. antal minutter tilbage)
    # værdien er en antagelse (A7)
    min_buffer_minutes: int = 3


@dataclass(frozen=True)
class ImpactEvaluation:
    # resultatet af at vurdere ét skift mod én forstyrrelse
    transfer_id: str
    disruption_id: str
    threatened: bool
    # sandsynlighed for et misset skift fra modellen. None hvis modellen ikke blev brugt
    miss_probability: float | None = None


@dataclass(frozen=True)
class Cause:
    # årsagen som pendleren kan se i varslet
    kind: str
    text: str
